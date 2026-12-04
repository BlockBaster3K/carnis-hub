#!/usr/bin/env python3
"""Проверка громкостей Пакета 1 вне того, что умеет гейт `volume_effective_check.py`.

Гейт релиза проверяет 40 событий новой спеки (у него должен быть либо вызов
`playSound/playLocalSound` с литералом громкости, либо доказуемое отсутствие
множителя в коде). Здесь — полная сверка:

  1. `sounds.json` пакета против решений калибровки: каждая запись `volume`
     обязана совпадать с `proposed_volumes.json` (события предложения) или с
     правилом для поднятых файлов `round(clamp(v_need, 0.05, 1.0), 2)`, и
     больше ничего в `sounds.json` не меняется (набор событий, файлов, `pitch`,
     `weight`, `subtitle`, порядок остальных ключей); `stream` меняется только у
     `item.purifier.loop`;
  2. код против множителей, которые калибровка считала своими: четыре
     пропатченных файла и константы громкости в них;
  3. Java пакета отличается от Пакета 0 ровно в этих четырёх файлах;
  4. отчёт: события, которые гейт не проверяет, с их множителем и режимом вызова.

Запуск (из каталога поставки):
    PYTHONPATH=/tmp/pylibs python3 scripts/p1_volume_check.py \
        --pkg /tmp/work/p1 --p0 /tmp/work/p0 --heard /tmp/work/calib_p1/heard_all.json \
        --proposed /tmp/work/calib_p1/proposed_volumes.json --build /tmp/work/files_a.json \
        --callsites /tmp/work/calib_p1/callsites.json --spec spec/volume_spec_4110_p1.json \
        --report reports/p1_volume_check.txt
"""
import argparse
import json
import os
import re
import sys

PATCHED = ["com/carnis/mod/client/sound/HiveAmbientSoundHandler.java", "com/carnis/mod/entity/HiveEntity.java",
           "com/carnis/mod/item/BioPurifierItem.java", "com/carnis/mod/entity/InfectedSkeletonEntity.java"]
JAVA = "src/main/java/"
# (файл, регулярное выражение, что это значит)
CONTRACT = [
    ("client/sound/HiveAmbientSoundHandler.java",
     r"playOneShot\(client, ModSounds\.HIVE_PULSE\.get\(\), 0\.21F\)", "hive.pulse: 0,21F на вызове"),
    ("client/sound/HiveAmbientSoundHandler.java",
     r"forLocalAmbience\(heartbeat, 1\.0F, 0\.15F\)", "heartbeat_loop: 0,15F на вызове"),
    ("client/sound/HiveAmbientSoundHandler.java",
     r"playOneShot\(client, heartbeat\)", "hive.heartbeat: 1,0F на вызове"),
    ("client/sound/HiveAmbientSoundHandler.java",
     r"forLocalAmbience\(event, 1\.0F, volume\)", "playOneShot: громкость на вызове"),
    ("client/sound/HiveAmbientSoundHandler.java",
     r"stinger, SoundSource\.AMBIENT, 1\.0F, 1\.0F, false\)", "стингеры зон: 1,0F"),
    ("client/sound/HiveAmbientSoundHandler.java",
     r"detail, SoundSource\.AMBIENT, 0\.30F, 1\.0F, false\)", "детали атмосферы: 0,30F"),
    ("client/sound/HiveAmbientSoundHandler.java",
     r"Mth\.clamp\(targetVolume, 0\.0F, 0\.45F\)", "подложка зоны: до 0,45F"),
    ("client/sound/HiveAmbientSoundHandler.java",
     r"Mth\.clamp\(targetVolume \* 0\.55F, 0\.0F, 0\.25F\)", "hive.ambient_close: до 0,2475F"),
    ("entity/InfectedSkeletonEntity.java",
     r"ModSounds\.FLESH_BLOCK_STEP\.get\(\), SoundSource\.HOSTILE, 0\.15F, 1\.0F\)", "шаг скелета: 0,15F"),
    ("item/BioPurifierItem.java",
     r"ModSounds\.PURIFIER_LOOP\.get\(\),\s*SoundSource\.PLAYERS, 1\.0F, 1\.0F\)", "петля очистителя: 1,0F"),
]


def norm(rec):
    """Запись-строка «carnis:hive/x» — это {"name": …} без volume."""
    return {"name": rec} if isinstance(rec, str) else dict(rec)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg", required=True)
    ap.add_argument("--p0", required=True)
    ap.add_argument("--heard", required=True)
    ap.add_argument("--proposed", required=True)
    ap.add_argument("--build", required=True)
    ap.add_argument("--callsites", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--report", required=True)
    a = ap.parse_args()

    rel_sj = "src/main/resources/assets/carnis/sounds.json"
    sj = json.load(open(os.path.join(a.pkg, rel_sj), encoding="utf-8"))
    sj0 = json.load(open(os.path.join(a.p0, rel_sj), encoding="utf-8"))
    heard = json.load(open(a.heard, encoding="utf-8"))["mod"]
    proposed = json.load(open(a.proposed, encoding="utf-8"))
    calls = {e["event"]: e for e in json.load(open(a.callsites, encoding="utf-8"))["events"]}
    gained = {r["file"]: sum(o["db"] for o in r["ops"] if o["op"] == "gain")
              for r in json.load(open(a.build, encoding="utf-8")) if any(o["op"] == "gain" for o in r["ops"])}
    spec_events = {e["event"] for e in json.load(open(a.spec, encoding="utf-8"))["events"]}

    out, bad = [], []

    def say(line=""):
        out.append(line)

    def check(ok, text):
        say("  [%s] %s" % ("ок" if ok else "ПРОВАЛ", text))
        if not ok:
            bad.append(text)

    # ── 1. sounds.json против решений ────────────────────────────────────────
    say("1. sounds.json Пакета 1 против решений калибровки")
    check(set(sj) == set(sj0), "набор событий тот же (%d)" % len(sj))
    want = {}
    for ev, d in proposed.items():
        for f in d["files"]:
            want[(ev, f["file"][:-4])] = f["v_new"]
    for ev, m in heard.items():
        for f in m.get("files", []):
            if f["file"] in gained:
                want[(ev, f["file"][:-4])] = round(min(max(f["v_need"], 0.05), 1.0), 2)

    changed_events, other, n_vol, n_stream = set(), [], 0, 0
    for ev in sj:
        s1, s0 = sj[ev]["sounds"], sj0[ev]["sounds"]
        if len(s1) != len(s0) or {k: v for k, v in sj[ev].items() if k != "sounds"} != \
                {k: v for k, v in sj0[ev].items() if k != "sounds"}:
            other.append("%s: изменился состав записи или её поля" % ev)
            continue
        for r1, r0 in zip(s1, s0):
            d1, d0 = norm(r1), norm(r0)
            rel = d1["name"].split(":", 1)[-1]
            if d1["name"] != d0["name"]:
                other.append("%s/%s: имя изменилось" % (ev, rel))
                continue
            v1, v0 = float(d1.get("volume", 1.0)), float(d0.get("volume", 1.0))
            if v1 != v0:
                n_vol += 1
                changed_events.add(ev)
                w = want.get((ev, rel))
                if w is None or abs(w - v1) > 1e-9:
                    other.append("%s/%s: volume %s → %s, решения нет (ожидалось %s)" % (ev, rel, v0, v1, w))
            # остальные ключи и их порядок (volume разрешено вставить после name)
            if [(k, v) for k, v in d1.items() if k not in ("volume", "stream")] != \
                    [(k, v) for k, v in d0.items() if k not in ("volume", "stream")]:
                other.append("%s/%s: изменились другие ключи или их порядок" % (ev, rel))
            if d1.get("stream") != d0.get("stream"):
                n_stream += 1
                changed_events.add(ev)
                if not (ev == "item.purifier.loop" and d1.get("stream") is False):
                    other.append("%s/%s: stream %s → %s" % (ev, rel, d0.get("stream"), d1.get("stream")))

    def volume_of(ev, rel):
        for r in sj[ev]["sounds"]:
            if norm(r)["name"].split(":", 1)[-1] == rel:
                return float(norm(r).get("volume", 1.0))
        return None

    missing = ["%s/%s: решение не применено (в пакете %s, решение %s)" % (ev, rel, volume_of(ev, rel), v)
               for (ev, rel), v in sorted(want.items())
               if volume_of(ev, rel) is None or abs(volume_of(ev, rel) - v) > 1e-9]
    check(not other and not missing, "изменено записей volume: %d, stream: %d, событий: %d; расхождений с решением: %d"
          % (n_vol, n_stream, len(changed_events), len(other) + len(missing)))
    for x in other + missing:
        say("      x " + x)

    # ── 2. код против множителей калибровки ──────────────────────────────────
    say("2. Множители громкости в коде Пакета 1 — те, что считала калибровка")
    for rel, pat, what in CONTRACT:
        src = open(os.path.join(a.pkg, JAVA + "com/carnis/mod/" + rel), encoding="utf-8").read()
        check(re.search(pat, src) is not None, "%s (%s)" % (what, rel))

    # ── 3. Java отличается от Пакета 0 ровно в четырёх файлах ────────────────
    say("3. Java Пакета 1 против Пакета 0")
    changed = []
    for dp, _, fs in os.walk(os.path.join(a.pkg, "src/main/java")):
        for f in fs:
            if not f.endswith(".java"):
                continue
            rel = os.path.relpath(os.path.join(dp, f), os.path.join(a.pkg, "src/main/java")).replace(os.sep, "/")
            p0 = os.path.join(a.p0, "src/main/java", rel)
            if not os.path.isfile(p0) or open(p0, "rb").read() != open(os.path.join(dp, f), "rb").read():
                changed.append(rel)
    check(sorted(changed) == sorted(PATCHED), "изменено файлов Java: %d %s" % (len(changed), sorted(changed)))

    # ── 4. события вне спеки гейта ───────────────────────────────────────────
    say("4. События с изменённой громкостью, которые гейт не проверяет (множитель — из калибровки)")
    outside = sorted(ev for ev in changed_events if ev not in spec_events)
    for ev in outside:
        c = calls.get(ev, {})
        say("   %-34s v_code %-6s режимы %-52s вызовов %d" % (
            ev, heard[ev]["v_code"], ",".join(sorted(c.get("modes", []))) or "—", len(c.get("calls", []))))
    say("   всего вне спеки: %d из %d событий с изменённой громкостью" % (len(outside), len(changed_events)))

    text = "\n".join(out) + "\n"
    with open(a.report, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
