#!/usr/bin/env python3
"""Независимая проверка патча Пакета 1 по эталону Пакета 0.

Проверяет то, что не проверяет сборка: состав патча, смысл правок Java, звук
каждого файла и согласованность оверлея банка. Эталон — распакованный Пакет 0
(`project-4.11.0-p0.zip`), патч — `package_patch/` поставки.

  A. Состав: ровно 4 файла Java, `sounds.json` и 31 `.ogg`; все файлы уже есть
     в эталоне (только замена) и все отличаются от него; в пересобранном пакете
     (если заданы `--zip` и `--ref-zip`) изменены ровно эти 36 файлов, а
     внутренний `MANIFEST.txt` сходится с содержимым.
  B. Java: четыре файла разбираются без ошибок (tree-sitter); в них есть ровно
     ожидаемые правки, а старых строк нет; число добавленных/удалённых строк
     совпадает с ожидаемым.
  C. `sounds.json`: тот же набор событий и файлов, изменены только `volume`
     (132 записи) и один `stream`; формат записи тот же.
  D. Звук: каждый из 31 файлов декодируется, 44,1 кГц моно; длина потока
     (granulepos последней страницы Ogg — её и играет клиент) равна эталонной,
     кроме петли очистителя (5,000 с по плану); пик не выше −1,20 dBFS.
  E. Оверлей: файлы банка, файлы пакета и мастера совпадают с `overlay.json`;
     исходные sha — это sha файлов Пакета 0; записи `baseline_master.json`
     указывают на новые файлы.

Код возврата: 0 — все проверки пройдены; 1 — есть провалы. Отсутствие
tree-sitter, numpy или декодера — провал (fail-closed), а не «не проверено».

Запуск (из каталога поставки):
    PATH=/tmp/pkg0/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/verify_patch.py \
        --ref /tmp/work/p0 --patch package_patch --overlay bank_overlay/overlay.json \
        --zip /tmp/work/zip_p1/project-4.11.0-p1.zip --ref-zip /tmp/pkg0/out/project-4.11.0-p0.zip \
        --report reports/verify_patch.txt
"""
import argparse
import difflib
import hashlib
import json
import os
import re
import struct
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))

REL_SJ = "src/main/resources/assets/carnis/sounds.json"
REL_OGG = "src/main/resources/assets/carnis/sounds/"
JAVA = "src/main/java/com/carnis/mod/"
LOOP = "item/purifier_loop.ogg"
LOOP_GRANULE = 220500  # 5,000 с при 44,1 кГц
PEAK_MAX_DBFS = -1.20

# файл -> (добавлено строк, удалено строк, [(что должно быть, регулярное выражение)],
#          [чего быть не должно])
JAVA_EDITS = {
    "client/sound/HiveAmbientSoundHandler.java": (
        12, 4,
        [("стингер зон играется на клиенте",
          r"level\.playLocalSound\(player\.getX\(\), player\.getEyeY\(\), player\.getZ\(\), stinger, "
          r"SoundSource\.AMBIENT, 1\.0F, 1\.0F, false\);"),
         ("пульс Улья 0,21F", r"playOneShot\(client, ModSounds\.HIVE_PULSE\.get\(\), 0\.21F\);"),
         ("сердце в фоновом пульсе 0,15F",
          r"heartbeatSound = SimpleSoundInstance\.forLocalAmbience\(heartbeat, 1\.0F, 0\.15F\);"),
         ("перегрузка playOneShot с громкостью",
          r"private static void playOneShot\(Minecraft client, SoundEvent event, float volume\) \{"),
         ("громкость на вызове",
          r"client\.getSoundManager\(\)\.play\(SimpleSoundInstance\.forLocalAmbience\(event, 1\.0F, volume\)\);")],
        [("старый вызов стингера через playSound(null, …)",
          r"level\.playSound\(null, player\.blockPosition\(\), stinger,"),
         ("пульс без громкости", r"playOneShot\(client, ModSounds\.HIVE_PULSE\.get\(\)\);"),
         ("forAmbientAddition", r"forAmbientAddition")]),
    "entity/HiveEntity.java": (
        8, 4,
        [("критический звук заменяет обычный",
          r"protected void playHurtSound\(DamageSource source\) \{"),
         ("после критического звука — выход",
          r"SoundSource\.HOSTILE, 1\.0F, 1\.0F\);\s*\n\s*return;"),
         ("обычный звук — только если критического не было", r"super\.playHurtSound\(source\);")],
        [("переопределение hurt", r"public boolean hurt\(DamageSource source, float amount\) \{")]),
    "item/BioPurifierItem.java": (
        3, 1,
        [("период петли 80 тиков", r"private static final int PURIFIER_LOOP_TICKS = 80;"),
         ("перезапуск раз в 80 тиков",
          r"if \(elapsed % PURIFIER_LOOP_TICKS == 0\) server\.playSound\(")],
        [("перезапуск раз в 10 тиков", r"if \(elapsed % 10 == 0\) server\.playSound\(")]),
    "entity/InfectedSkeletonEntity.java": (
        2, 1,
        [("шаг скелета 0,15F",
          r"ModSounds\.FLESH_BLOCK_STEP\.get\(\), SoundSource\.HOSTILE, 0\.15F, 1\.0F\);")],
        [("шаг скелета 1,0F",
          r"ModSounds\.FLESH_BLOCK_STEP\.get\(\), SoundSource\.HOSTILE, 1\.0F, 1\.0F\);")]),
}

fails = []
lines = []


def say(text=""):
    lines.append(text)


def check(ok, text):
    say("  %s %s" % ("ok  " if ok else "FAIL", text))
    if not ok:
        fails.append(text)
    return ok


def sha(data):
    return hashlib.sha256(data).hexdigest()


def sha_file(path):
    with open(path, "rb") as fh:
        return sha(fh.read())


def last_granule(path):
    """granulepos последней страницы Ogg — длина потока в отсчётах."""
    with open(path, "rb") as fh:
        data = fh.read()
    pos, last = 0, None
    while pos + 27 <= len(data):
        if data[pos:pos + 4] != b"OggS":
            raise ValueError("не OggS на смещении %d" % pos)
        gp = struct.unpack_from("<q", data, pos + 6)[0]
        nseg = data[pos + 26]
        pos += 27 + nseg + sum(data[pos + 27:pos + 27 + nseg])
        last = gp
    return last


def norm(rec):
    return {"name": rec} if isinstance(rec, str) else dict(rec)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--patch", required=True)
    ap.add_argument("--overlay", required=True)
    ap.add_argument("--zip")
    ap.add_argument("--ref-zip")
    ap.add_argument("--report")
    a = ap.parse_args()

    try:
        import numpy as np
        import soundlab
    except Exception as exc:  # noqa: BLE001
        print("FAIL: нет numpy/soundlab (%s)" % exc)
        return 1
    try:
        import tree_sitter_java as tsjava
        from tree_sitter import Language, Parser
        lang = Language(tsjava.language())
        try:
            parser = Parser(lang)
        except TypeError:
            parser = Parser()
            parser.set_language(lang)
    except Exception as exc:  # noqa: BLE001
        print("FAIL: нет tree-sitter/tree-sitter-java (%s)" % exc)
        return 1

    ov = json.load(open(a.overlay, encoding="utf-8"))
    base = {f["rel"]: f for f in ov["files"]}
    expected = {JAVA + k for k in JAVA_EDITS} | {REL_SJ} | {REL_OGG + rel for rel in base}

    # ── A. Состав ────────────────────────────────────────────────────────────
    say("A. Состав патча")
    patch = {}
    for dp, _dirs, fs in os.walk(a.patch):
        for f in fs:
            full = os.path.join(dp, f)
            patch[os.path.relpath(full, a.patch).replace(os.sep, "/")] = full
    check(set(patch) == expected, "файлов в патче %d (ожидалось %d: 4 Java, sounds.json, 31 .ogg)"
          % (len(patch), len(expected)))
    for rel in sorted(set(patch) - expected):
        say("      лишний: %s" % rel)
    for rel in sorted(expected - set(patch)):
        say("      нет: %s" % rel)
    missing = [rel for rel in patch if not os.path.isfile(os.path.join(a.ref, rel))]
    check(not missing, "все файлы патча есть в эталоне (только замена)")
    same = [rel for rel in patch if rel not in missing and sha_file(patch[rel]) == sha_file(os.path.join(a.ref, rel))]
    check(not same, "все файлы патча отличаются от эталона")
    for rel in same:
        say("      не изменился: %s" % rel)

    if a.zip and a.ref_zip:
        with zipfile.ZipFile(a.zip) as z, zipfile.ZipFile(a.ref_zip) as z0:
            names = {i.filename for i in z.infolist() if not i.is_dir()}
            names0 = {i.filename for i in z0.infolist() if not i.is_dir()}
            check(names == names0, "набор файлов пакета тот же (%d)" % len(names))
            changed = sorted(n for n in names & names0 if z.read(n) != z0.read(n))
            # MANIFEST.txt пересчитывается при сборке пакета — это часть пересборки, а не правка
            check(set(changed) == expected | {"MANIFEST.txt"},
                  "в пакете изменено файлов %d — ровно патч (36) и пересчитанный MANIFEST.txt" % len(changed))
            for rel in sorted(set(changed) ^ (expected | {"MANIFEST.txt"})):
                say("      расхождение: %s" % rel)
            man = z.read("MANIFEST.txt").decode("utf-8").split("\n")
            first = next(n for n, ln in enumerate(man) if re.fullmatch(r"[0-9a-f]{64}  .+", ln))
            rows = {ln[66:]: ln[:64] for ln in man[first:] if ln.strip()}
            bad = [n for n in names - {"MANIFEST.txt"} if rows.get(n) != sha(z.read(n))]
            check(len(rows) == len(names) - 1 and not bad, "внутренний MANIFEST.txt сходится с содержимым (%d строк)" % len(rows))

    # ── B. Java ──────────────────────────────────────────────────────────────
    say("B. Правки Java")
    for rel, (n_add, n_del, present, absent) in JAVA_EDITS.items():
        new = open(os.path.join(a.patch, JAVA + rel), encoding="utf-8").read()
        old = open(os.path.join(a.ref, JAVA + rel), encoding="utf-8").read()
        tree = parser.parse(new.encode("utf-8"))
        n_err = 0

        def count(node):
            nonlocal n_err
            if node.type == "ERROR" or node.is_missing:
                n_err += 1
            for ch in node.children:
                count(ch)
        count(tree.root_node)
        check(n_err == 0, "%s: разбор без ошибок" % rel)
        for what, pat in present:
            check(re.search(pat, new) is not None, "%s: %s" % (rel, what))
        for what, pat in absent:
            check(re.search(pat, new) is None, "%s: нет — %s" % (rel, what))
        diff = [ln for ln in difflib.unified_diff(old.split("\n"), new.split("\n"), lineterm="", n=0)
                if ln[:1] in "+-" and ln[:3] not in ("+++", "---")]
        add, dele = sum(ln[0] == "+" for ln in diff), sum(ln[0] == "-" for ln in diff)
        check((add, dele) == (n_add, n_del), "%s: строк +%d −%d (ожидалось +%d −%d)" % (rel, add, dele, n_add, n_del))

    # ── C. sounds.json ───────────────────────────────────────────────────────
    say("C. sounds.json")
    text = open(os.path.join(a.patch, REL_SJ), encoding="utf-8").read()
    sj = json.loads(text)
    sj0 = json.load(open(os.path.join(a.ref, REL_SJ), encoding="utf-8"))
    check(text == json.dumps(sj, indent=2, ensure_ascii=False), "формат записи тот же (2 пробела, без завершающего перевода)")
    check(set(sj) == set(sj0), "набор событий тот же (%d)" % len(sj))
    n_vol = n_stream = 0
    other = []
    for ev in sj:
        s1, s0 = sj[ev]["sounds"], sj0[ev]["sounds"]
        if {k: v for k, v in sj[ev].items() if k != "sounds"} != {k: v for k, v in sj0[ev].items() if k != "sounds"} \
                or len(s1) != len(s0):
            other.append(ev)
            continue
        for r1, r0 in zip(s1, s0):
            d1, d0 = norm(r1), norm(r0)
            if d1["name"] != d0["name"]:
                other.append("%s/%s" % (ev, d1["name"]))
            if float(d1.get("volume", 1.0)) != float(d0.get("volume", 1.0)):
                n_vol += 1
            if d1.get("stream") != d0.get("stream"):
                n_stream += 1
                if not (ev == "item.purifier.loop" and d1.get("stream") is False):
                    other.append("%s: stream" % ev)
            if [(k, v) for k, v in d1.items() if k not in ("volume", "stream")] != \
                    [(k, v) for k, v in d0.items() if k not in ("volume", "stream")]:
                other.append("%s/%s: другие ключи" % (ev, d1["name"]))
    check(not other and (n_vol, n_stream) == (132, 1),
          "изменено записей volume: %d, stream: %d; изменённого сверх этого нет" % (n_vol, n_stream))
    for x in other:
        say("      x %s" % x)

    # ── D. Звук ──────────────────────────────────────────────────────────────
    say("D. Звук (31 файл)")
    bad_fmt, bad_len, bad_peak, worst = [], [], [], -99.0
    for rel, f in sorted(base.items()):
        path = os.path.join(a.patch, REL_OGG + rel)
        try:
            x, sr, _meta = soundlab.decode(path)
        except Exception as exc:  # noqa: BLE001
            bad_fmt.append("%s: не декодируется (%s)" % (rel, exc))
            continue
        if sr != 44100 or x.shape[1] != 1:
            bad_fmt.append("%s: %d Гц, %d каналов" % (rel, sr, x.shape[1]))
        g1, g0 = last_granule(path), last_granule(os.path.join(a.ref, REL_OGG + rel))
        if (rel == LOOP and g1 != LOOP_GRANULE) or (rel != LOOP and g1 != g0):
            bad_len.append("%s: %d → %d отсчётов" % (rel, g0, g1))
        peak = 20.0 * np.log10(max(float(np.abs(x).max()), 1e-12))
        worst = max(worst, peak)
        if peak > PEAK_MAX_DBFS + 1e-6:
            bad_peak.append("%s: %.2f dBFS" % (rel, peak))
    check(not bad_fmt, "все 31 файл декодируются, 44,1 кГц, моно")
    for x in bad_fmt:
        say("      x %s" % x)
    check(not bad_len, "длина потока (granulepos) равна эталонной у 30 файлов; петля очистителя — %d отсчётов (5,000 с)"
          % LOOP_GRANULE)
    for x in bad_len:
        say("      x %s" % x)
    check(not bad_peak, "пик не выше %.2f dBFS (худший %.2f)" % (PEAK_MAX_DBFS, worst))
    for x in bad_peak:
        say("      x %s" % x)

    # ── E. Оверлей ───────────────────────────────────────────────────────────
    say("E. Оверлей банка")
    ov_dir = os.path.join(os.path.dirname(a.overlay))
    bad = []
    for rel, f in sorted(base.items()):
        bank = os.path.join(ov_dir, f["root"], rel)
        m = f["master"]
        master = os.path.join(os.path.dirname(ov_dir), "masters", m["root"], m["rel"])
        ref = os.path.join(a.ref, REL_OGG + rel)
        if sha_file(bank) != f["new_sha256"] or os.path.getsize(bank) != f["new_bytes"]:
            bad.append("%s: файл оверлея" % rel)
        if sha_file(os.path.join(a.patch, REL_OGG + rel)) != f["new_sha256"]:
            bad.append("%s: файл пакета" % rel)
        if sha_file(master) != m["sha256"] or os.path.getsize(master) != m["bytes"]:
            bad.append("%s: мастер" % rel)
        if sha_file(ref) != f["source_sha256"] or os.path.getsize(ref) != f["source_bytes"]:
            bad.append("%s: исходный sha не совпадает с Пакетом 0" % rel)
    check(not bad, "31 файл оверлея, 31 файл пакета, 31 мастер и исходные sha сходятся с overlay.json")
    for x in bad:
        say("      x %s" % x)
    bl = {e["file"]: e for e in json.load(open(os.path.join(ov_dir, "baseline_master.json"), encoding="utf-8"))["files"]}
    bad = []
    for u in ov["baseline_updates"]:
        e = bl.get(u["file"])
        if e is None:
            bad.append("%s: нет записи" % u["file"])
            continue
        if u["kind"] == "p1":
            f = next(v for k, v in base.items() if "%s/%s" % (v["root"], k) == u["file"])
            if e["file_sha256"] != f["new_sha256"] or e["file_size"] != f["new_bytes"]:
                bad.append("%s: запись указывает не на новый файл" % u["file"])
        elif u["kind"] == "refresh":
            # файл Пакета 1 не меняет: запись должна указывать на файл банка (он же — файл Пакета 0)
            root, rel = u["file"].split("/", 1)
            ref = os.path.join(a.ref, REL_OGG + rel)
            if e["file_sha256"] != sha_file(ref) or e["file_size"] != os.path.getsize(ref):
                bad.append("%s: запись указывает не на файл банка" % u["file"])
        else:
            bad.append("%s: неизвестный вид обновления %r" % (u["file"], u["kind"]))
    check(not bad and len(ov["baseline_updates"]) == 7, "7 записей baseline_master.json указывают на файлы банка после оверлея")
    for x in bad:
        say("      x %s" % x)

    say()
    say("ИТОГ: %s" % ("ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ" if not fails else "ПРОВАЛОВ %d" % len(fails)))
    text = "\n".join(lines) + "\n"
    if a.report:
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
