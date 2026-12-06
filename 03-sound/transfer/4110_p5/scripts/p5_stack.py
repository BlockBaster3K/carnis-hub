#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Запас и сцены (Г7) на Пакете 5 + «толпа» голосов: банк Пакета 4 против Пакета 5.

Модель — `03-sound/calibration/scripts/scene_model.py` (движок 1.20.1: усиление источника
clamp(v_json × v_code, 0, 1), OpenAL складывает источники в float, клиппирование выше 0 dBFS),
окно задержек 0…50 мс, 4× передискретизация. Множитель кода `v_code` берётся из калибровки
Пакета 2 (`heard_events.tsv`).

Три раздела:
  1. «Толпа» k=2 по событиям, у которых больше одного файла, кроме голосов `HiveVoices`, — гейт Г7:
     ни одного розыгрыша выше 0 dBTP. k=3 — отчёт.
  2. Сцены в режиме «по одному файлу каждого события» — гейт «сцена»: ни одного розыгрыша выше 0 dBTP.
  3. Голоса Пакета 2 (29 событий `HiveVoices`) — отчёт, не гейт: перегруз голосов снимается
     вариантами, а не громкостью (решение Пакета 2, п. 4). В Пакете 5 у 20 из них по два файла,
     поэтому они исключены из гейта «толпы» явно, а не по числу файлов.

Записи `sounds.json` Пакета 5 повторяют один файл с разной высотой (три записи на файл), поэтому
в модели берутся уникальные файлы события — так же, как в калибровке.

Запуск (из каталога поставки):
    PATH=/tmp/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/p5_stack.py \
        --p4 /tmp/work/p4/src/main/resources/assets/carnis \
        --p5 /tmp/work/p5/src/main/resources/assets/carnis \
        --src /tmp/work/p5/src/main/java \
        --calib ../4110_p2/reports/calibration_after/heard_events.tsv \
        --repeats 2000 --out reports/p5_stack.txt
"""
import argparse
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(HUB, "03-sound", "calibration", "scripts"))
import scene_model as M  # noqa: E402


def unique_entries(root, ev, sj=None):
    """[(файл, volume)] — уникальные файлы события в порядке записей sounds.json."""
    if sj is None:
        sj = json.load(open(os.path.join(root, "sounds.json"), encoding="utf-8"))
    seen, out = set(), []
    for s in sj[ev]["sounds"]:
        if isinstance(s, str):
            s = {"name": s}
        rel = s["name"].split(":", 1)[-1] + ".ogg"
        if rel in seen:
            continue
        seen.add(rel)
        v = s.get("volume", 1.0)
        if isinstance(v, list):
            v = sum(v) / len(v)
        out.append((rel, float(v)))
    return out


def load(root, events):
    """({событие: [x4, …]}, {событие: [gain, …]}, [пропущенные]) — уникальные файлы событий.

    Усиление — clamp(v_json × v_code, 0, 1). События с файлом длиннее 30 с пропускаются
    (как в `scene_model.load_bank`).
    """
    import soundlab as S
    bank, gains, skipped = {}, {}, []
    for ev in events:
        rows, gs = [], []
        for rel, v in unique_entries(root, ev):
            x, sr, _ = S.decode(os.path.join(root, "sounds", rel))
            if sr != M.SR:
                raise ValueError("частота %d Гц у %s" % (sr, rel))
            if len(x) / sr > M.MAX_LEN_S:
                skipped.append((ev, "файл длиннее %.0f с: %s" % (M.MAX_LEN_S, rel)))
                rows = None
                break
            rows.append(S._oversample(x.mean(axis=1), 1.0))
            gs.append(min(max(v * VC.get(ev, 1.0), 0.0), 1.0))
        if rows:
            bank[ev], gains[ev] = rows, gs
    return bank, gains, skipped


def voices(src):
    """{существо: {роль: событие}} из HiveVoices.java + ModSounds.java."""
    ms = open(os.path.join(src, "com", "carnis", "mod", "init", "ModSounds.java"), encoding="utf-8").read()
    const2ev = dict(re.findall(
        r"RegistryObject<SoundEvent>\s+([A-Z0-9_]+)\s*=\s*\n?\s*registerVariableRangeSound\(\"([^\"]+)\"\)", ms))
    hv = open(os.path.join(src, "com", "carnis", "mod", "entity", "HiveVoices.java"), encoding="utf-8").read()
    out = {}
    for m in re.finditer(r"^\s*([A-Z][A-Z0-9_]*)\s*\(([^)]*)\)\s*,", hv, re.M):
        row = {}
        for role, arg in zip(("ambient", "attack", "hurt", "death"), [x.strip() for x in m.group(2).split(",")]):
            mm = re.fullmatch(r"ModSounds\.([A-Z0-9_]+)", arg)
            if mm:
                row[role] = const2ev[mm.group(1)]
        out[m.group(1)] = row
    return out


def row(s):
    return "%+7.2f %+7.2f %+7.2f %6d" % (s["median_dbtp"], s["p95_dbtp"], s["max_dbtp"], s["over_0"])


VC = {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--p4", required=True)
    ap.add_argument("--p5", required=True)
    ap.add_argument("--src", required=True)
    ap.add_argument("--calib", required=True)
    ap.add_argument("--repeats", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261205)
    ap.add_argument("--out")
    a = ap.parse_args()

    for r in csv.DictReader(open(a.calib, encoding="utf-8"), delimiter="\t"):
        if r["source"] == "mod":
            VC[r["event"]] = float(r["v_code"])

    sj5 = json.load(open(os.path.join(a.p5, "sounds.json"), encoding="utf-8"))
    voice_ev = sorted({ev for row_ in voices(a.src).values() for ev in row_.values()})
    voice_set = set(voice_ev)
    crowd_ev = sorted(ev for ev in sj5 if len({e["name"] for e in sj5[ev]["sounds"]}) >= 2 and ev not in voice_set)
    scene_ev = sorted({ev for _, evs, _ in M.SCENES for ev in evs})

    lines, bad = [], []

    def say(t=""):
        lines.append(t)
        print(t, flush=True)

    say("Запас и сцены на Пакете 5: «толпа» k одновременных копий, задержки 0…%d мс, %d розыгрышей, seed %d"
        % (M.SPREAD_MS, a.repeats, a.seed))
    say("усиление источника — clamp(v_json × v_code, 0, 1); пик суммы в dBTP; П4 — банк Пакета 4 с sounds.json Пакета 2")
    say("голоса HiveVoices в гейт «толпы» не входят: %d событий, из них с ≥ 2 файлами — %d (отчёт, раздел 3)"
        % (len(voice_ev), sum(1 for ev in voice_ev if len({e["name"] for e in sj5[ev]["sounds"]}) >= 2)))
    say("")

    # ── 1. «Толпа» по событиям с несколькими файлами ─────────────────────────────
    skipped, res = [], {}
    for tag, root in (("П4", a.p4), ("П5", a.p5)):
        bank, gains, sk = load(root, crowd_ev)
        skipped = sk
        res[tag] = {ev: {k: M.stats(M.crowd(bank, gains, ev, k, a.repeats, a.seed)) for k in (2, 3)} for ev in bank}
        say("банк %s: событий «толпы» загружено %d" % (tag, len(bank)))
    say("")
    for k in (2, 3):
        say("«Толпа», k = %d%s" % (k, " — ГЕЙТ Г7" if k == 2 else " — отчёт"))
        say("%-38s %2s | %-27s | %-27s" % ("событие", "ф", "П4: мед    p95   макс   >0", "П5: мед    p95   макс   >0"))
        n4 = n5 = 0
        for ev in crowd_ev:
            if ev not in res["П5"]:
                continue
            s4, s5 = res["П4"][ev][k], res["П5"][ev][k]
            n4 += s4["over_0"] > 0
            n5 += s5["over_0"] > 0
            say("%-38s %2d | %s | %s" % (ev, len(unique_entries(a.p5, ev)), row(s4), row(s5)))
            if k == 2 and s5["over_0"] > 0:
                bad.append("толпа k=2: %s (макс %+.2f dBTP, %d из %d)" % (ev, s5["max_dbtp"], s5["over_0"], a.repeats))
        say("событий с перегрузом: П4 — %d, П5 — %d из %d" % (n4, n5, len(res["П5"])))
        say("")
    for ev, why in skipped:
        say("пропущено (П4 и П5): %s — %s" % (ev, why))
    if skipped:
        say("")

    # ── 2. Сцены ────────────────────────────────────────────────────────────────
    say("Сцены, режим «по одному файлу каждого события» — ГЕЙТ «сцена»")
    banks = {}
    for tag, root in (("П4", a.p4), ("П5", a.p5)):
        bank, gains, sk = load(root, scene_ev)
        if sk:
            raise SystemExit("в сцене пропущено событие: %s" % sk)
        banks[tag] = (bank, gains)
    for name, evs, _ks in M.SCENES:
        say("%s — событий %d, файлов П5 %d" % (name, len(evs), sum(len(unique_entries(a.p5, ev)) for ev in evs)))
        for tag in ("П4", "П5"):
            bank, gains = banks[tag]
            s = M.stats(M.each(bank, gains, evs, a.repeats, a.seed))
            say("   %s: мед %+6.2f  p95 %+6.2f  макс %+6.2f  выше 0 dBTP: %d из %d" % (
                tag, s["median_dbtp"], s["p95_dbtp"], s["max_dbtp"], s["over_0"], a.repeats))
            if tag == "П5" and s["over_0"] > 0:
                bad.append("сцена «%s»: макс %+.2f dBTP, %d из %d" % (name, s["max_dbtp"], s["over_0"], a.repeats))
    say("")

    # ── 3. Голоса Пакета 2 ──────────────────────────────────────────────────────
    say("Голоса Пакета 2 (29 событий HiveVoices) — отчёт, не гейт")
    vres = {}
    for tag, root in (("П4", a.p4), ("П5", a.p5)):
        bank, gains, sk = load(root, voice_ev)
        if sk:
            raise SystemExit("у голоса пропущен файл: %s" % sk)
        vres[tag] = {ev: {k: M.stats(M.crowd(bank, gains, ev, k, a.repeats, a.seed)) for k in (2, 3)} for ev in voice_ev}
    for k in (2, 3):
        say("k = %d" % k)
        say("%-38s %2s | %-27s | %-27s" % ("событие", "ф", "П4: мед    p95   макс   >0", "П5: мед    p95   макс   >0"))
        n4 = n5 = 0
        for ev in voice_ev:
            s4, s5 = vres["П4"][ev][k], vres["П5"][ev][k]
            n4 += s4["over_0"] > 0
            n5 += s5["over_0"] > 0
            say("%-38s %2d | %s | %s" % (ev, len(unique_entries(a.p5, ev)), row(s4), row(s5)))
        say("голосов с перегрузом (хотя бы один розыгрыш выше 0 dBTP): П4 — %d из %d, П5 — %d из %d"
            % (n4, len(voice_ev), n5, len(voice_ev)))
        say("")

    say("ИТОГ: %s" % ("Г7 и «сцена» выполнены — перегруза нет" if not bad else "ПРОВАЛОВ %d" % len(bad)))
    for b in bad:
        say("  x " + b)
    text = "\n".join(lines) + "\n"
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
