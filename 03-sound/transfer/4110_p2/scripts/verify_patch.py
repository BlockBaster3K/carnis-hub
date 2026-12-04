#!/usr/bin/env python3
"""Независимая проверка патча Пакета 2 по эталону Пакета 1.

Проверяет то, что не проверяет сборка: состав патча, смысл правок Java и то, что
звук в пакете не тронут. Эталон — распакованный Пакет 1 (`project-4.11.0-p1.zip`),
патч — `package_patch/` поставки.

  A. Состав: ровно 11 файлов Java и `sounds.json`; 10 файлов уже есть в эталоне
     (только замена) и все отличаются от него; `HiveVoices.java` — новый. В
     пересобранном пакете (если заданы `--zip` и `--ref-zip`) изменены ровно эти
     12 файлов и пересчитанный `MANIFEST.txt`; внутренний `MANIFEST.txt` и внешний
     манифест сходятся с содержимым.
  B. Java: все 11 файлов разбираются без ошибок (tree-sitter); патч побайтово
     воспроизводится скриптом `p2_patch_code.py` из эталона и больше ничего в
     дереве Java не меняет; `HiveVoices` ссылается ровно на 29 констант
     `ModSounds`, и все они объявлены в `ModSounds.java` эталона.
  C. `sounds.json`: тот же набор событий и файлов, изменены только `volume`
     (11 записей), формат записи тот же. Сами значения сверяет с решением
     калибровки `scripts/p2_volume_check.py`.
  D. Звук: все `.ogg` пересобранного пакета побайтово равны файлам Пакета 1
     (Пакет 2 звуков не добавляет и не меняет).

Код возврата: 0 — все проверки пройдены; 1 — есть провалы. Отсутствие
tree-sitter — провал (fail-closed), а не «не проверено».

Запуск (из каталога поставки):
    PATH=/tmp/pkg0/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/verify_patch.py \
        --ref /tmp/work/p1 --patch package_patch \
        --zip /tmp/work/zip_p2/project-4.11.0-p2.zip \
        --ref-zip /tmp/work/zip_p1/project-4.11.0-p1.zip \
        --manifest /tmp/work/zip_p2/project-4.11.0-p2.manifest.txt \
        --report reports/verify_patch.txt
"""
import argparse
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
CODE_SCRIPT = os.path.join(HERE, "..", "..", "..", "scripts", "p2_patch_code.py")

REL_SJ = "src/main/resources/assets/carnis/sounds.json"
REL_OGG = "src/main/resources/assets/carnis/sounds/"
JAVA = "src/main/java/com/carnis/mod/"
PATCHED = ["entity/BiomassMaggotEntity.java", "entity/BroodLarvaEntity.java", "entity/CarnisSkystalkerEntity.java",
           "entity/CerebralNexusEntity.java", "entity/HiveSentinelEntity.java", "entity/InfectedCreeperEntity.java",
           "entity/InfectedSkeletonEntity.java", "entity/InfectedSpiderEntity.java", "entity/InfectedZombieEntity.java",
           "entity/ParasiticTendrilEntity.java"]
NEW = "entity/HiveVoices.java"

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


def norm(rec):
    return {"name": rec} if isinstance(rec, str) else dict(rec)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--patch", required=True)
    ap.add_argument("--zip")
    ap.add_argument("--ref-zip")
    ap.add_argument("--manifest")
    ap.add_argument("--code-script", default=CODE_SCRIPT)
    ap.add_argument("--report")
    a = ap.parse_args()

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

    expected = {JAVA + k for k in PATCHED} | {JAVA + NEW, REL_SJ}

    # ── A. Состав ────────────────────────────────────────────────────────────
    say("A. Состав патча")
    patch = {}
    for dp, _dirs, fs in os.walk(a.patch):
        for f in fs:
            full = os.path.join(dp, f)
            patch[os.path.relpath(full, a.patch).replace(os.sep, "/")] = full
    check(set(patch) == expected, "файлов в патче %d (ожидалось %d: 11 Java, sounds.json)" % (len(patch), len(expected)))
    for rel in sorted(set(patch) - expected):
        say("      лишний: %s" % rel)
    for rel in sorted(expected - set(patch)):
        say("      нет: %s" % rel)
    missing = [rel for rel in patch if not os.path.isfile(os.path.join(a.ref, rel))]
    check(missing == [JAVA + NEW], "новый файл ровно один — %s" % (missing or "нет"))
    same = [rel for rel in patch if rel not in missing and sha_file(patch[rel]) == sha_file(os.path.join(a.ref, rel))]
    check(not same, "все 10 заменяемых файлов отличаются от эталона")
    for rel in same:
        say("      не изменился: %s" % rel)

    if a.zip and a.ref_zip:
        with zipfile.ZipFile(a.zip) as z, zipfile.ZipFile(a.ref_zip) as z0:
            names = {i.filename for i in z.infolist() if not i.is_dir()}
            names0 = {i.filename for i in z0.infolist() if not i.is_dir()}
            check(names == names0 | {JAVA + NEW},
                  "набор файлов пакета: %d — эталон %d плюс %s" % (len(names), len(names0), NEW))
            changed = sorted(n for n in names & names0 if z.read(n) != z0.read(n))
            # MANIFEST.txt пересчитывается при сборке пакета — это часть пересборки, а не правка
            added = sorted(names - names0)
            check(set(changed) | set(added) == expected | {"MANIFEST.txt"} and added == [JAVA + NEW],
                  "в пакете заменено файлов %d (из них MANIFEST.txt — пересчитан), добавлен %d — ровно патч (12)"
                  % (len(changed), len(added)))
            for rel in sorted((set(changed) | set(added)) ^ (expected | {"MANIFEST.txt"})):
                say("      расхождение: %s" % rel)
            for rel in sorted(expected):
                if z.read(rel) != open(patch[rel], "rb").read():
                    say("      в пакете не тот файл: %s" % rel)
            man = z.read("MANIFEST.txt").decode("utf-8").split("\n")
            first = next(n for n, ln in enumerate(man) if re.fullmatch(r"[0-9a-f]{64}  .+", ln))
            rows = {ln[66:]: ln[:64] for ln in man[first:] if ln.strip()}
            bad = [n for n in names - {"MANIFEST.txt"} if rows.get(n) != sha(z.read(n))]
            check(len(rows) == len(names) - 1 and not bad,
                  "внутренний MANIFEST.txt сходится с содержимым (%d строк)" % len(rows))
            if a.manifest:
                ext = {ln[66:]: ln[:64] for ln in open(a.manifest, encoding="utf-8").read().split("\n") if ln.strip()}
                bad = [n for n in names if ext.get(n) != sha(z.read(n))]
                check(len(ext) == len(names) and not bad,
                      "внешний манифест сходится с содержимым (%d строк)" % len(ext))
            ogg = sorted(n for n in names if n.startswith(REL_OGG) and n.endswith(".ogg"))
            diff_ogg = [n for n in ogg if n not in names0 or z.read(n) != z0.read(n)]
            check(len(ogg) == 276 and not diff_ogg,
                  "звук не тронут: %d файлов .ogg побайтово равны Пакету 1" % len(ogg))
            for n in diff_ogg[:10]:
                say("      изменён звук: %s" % n)

    # ── B. Java ──────────────────────────────────────────────────────────────
    say("B. Правки Java")
    n_err_total = 0
    for rel in sorted(expected - {REL_SJ}):
        tree = parser.parse(open(os.path.join(a.patch, rel), encoding="utf-8").read().encode("utf-8"))
        n_err = 0

        def count(node):
            nonlocal n_err
            if node.type == "ERROR" or node.is_missing:
                n_err += 1
            for ch in node.children:
                count(ch)
        count(tree.root_node)
        n_err_total += n_err
    check(n_err_total == 0, "11 файлов Java разбираются без ошибок (tree-sitter)")

    with tempfile.TemporaryDirectory(prefix="p2-verify-") as tmp:
        root = os.path.join(tmp, "pkg")
        shutil.copytree(os.path.join(a.ref, "src", "main", "java"), os.path.join(root, "src", "main", "java"))
        before = {}
        for dp, _dirs, fs in os.walk(os.path.join(root, "src", "main", "java")):
            for f in fs:
                full = os.path.join(dp, f)
                before[os.path.relpath(full, os.path.join(root, "src", "main", "java"))] = sha_file(full)
        proc = subprocess.run([sys.executable, a.code_script, root], capture_output=True, text=True, check=False)
        after, diffs = {}, []
        for dp, _dirs, fs in os.walk(os.path.join(root, "src", "main", "java")):
            for f in fs:
                full = os.path.join(dp, f)
                rel = os.path.relpath(full, os.path.join(root, "src", "main", "java")).replace(os.sep, "/")
                after[rel] = sha_file(full)
                if before.get(rel) != after[rel]:
                    diffs.append(rel)
        want = sorted(os.path.relpath(r, "src/main/java") for r in expected - {REL_SJ})
        ok = proc.returncode == 0 and sorted(diffs) == want and all(
            after[os.path.relpath(r, "src/main/java")] == sha_file(patch[r]) for r in expected - {REL_SJ})
        check(ok, "патч побайтово воспроизводится scripts/p2_patch_code.py из Пакета 1; изменено файлов %d %s"
              % (len(diffs), sorted(diffs)))
        if proc.returncode != 0:
            say("      p2_patch_code.py: %s" % (proc.stdout + proc.stderr).strip()[:300])

    hv = open(os.path.join(a.patch, JAVA + NEW), encoding="utf-8").read()
    ms = open(os.path.join(a.ref, JAVA + "init/ModSounds.java"), encoding="utf-8").read()
    consts = re.findall(r"ModSounds\.([A-Z0-9_]+)", hv)
    declared = set(re.findall(r"RegistryObject<SoundEvent>\s+([A-Z0-9_]+)\s*=", ms))
    rows = re.findall(r"^\s*([A-Z][A-Z0-9_]*)\s*\(([^)]*)\)\s*,", hv, re.M)
    check(len(rows) == 10 and len(set(consts)) == 29 and len(consts) == 29 and set(consts) <= declared,
          "HiveVoices: строк %d, ссылок на ModSounds %d (уникальных %d), все объявлены в ModSounds"
          % (len(rows), len(consts), len(set(consts))))
    for name in sorted(set(consts) - declared):
        say("      нет в ModSounds: %s" % name)
    check(all(re.search(r"public SoundEvent %s\(\)" % role, hv) for role in ("ambient", "attack", "hurt", "death")),
          "у HiveVoices четыре метода ролей: ambient(), attack(), hurt(), death()")

    # ── C. sounds.json ───────────────────────────────────────────────────────
    say("C. sounds.json")
    text = open(os.path.join(a.patch, REL_SJ), encoding="utf-8").read()
    sj = json.loads(text)
    sj0 = json.load(open(os.path.join(a.ref, REL_SJ), encoding="utf-8"))
    check(text == json.dumps(sj, indent=2, ensure_ascii=False),
          "формат записи тот же (2 пробела, без завершающего перевода)")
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
                other.append("%s: stream" % ev)
            if [(k, v) for k, v in d1.items() if k not in ("volume", "stream")] != \
                    [(k, v) for k, v in d0.items() if k not in ("volume", "stream")]:
                other.append("%s/%s: другие ключи" % (ev, d1["name"]))
    check(not other and (n_vol, n_stream) == (11, 0),
          "изменено записей volume: %d, stream: %d; изменённого сверх этого нет" % (n_vol, n_stream))
    for x in other:
        say("      x %s" % x)
    if a.zip and a.ref_zip:
        with zipfile.ZipFile(a.zip) as z:
            check(z.read(REL_SJ) == text.encode("utf-8"), "в пакете лежит тот же sounds.json, что в патче")

    text = "\n".join(lines) + "\n"
    if a.report:
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
