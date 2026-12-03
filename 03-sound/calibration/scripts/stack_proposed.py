#!/usr/bin/env python3
"""«Толпа» после предложенных громкостей: пик суммы k одновременных копий.

Читает proposed_volumes.json (вывод final_tables.py) и p0_stack.json (текущие громкости),
считает звукlab.stack для k=2,3 с новыми усилениями и печатает сравнение.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, "..", "..", "scripts"), os.environ.get("CARNIS_SOUNDLAB_DIR", ""),
           "/home/user/carnis-hub/03-sound/scripts"):
    if _p and os.path.isdir(_p):
        sys.path.insert(0, _p)
        break
import soundlab as S  # noqa: E402

MROOT = os.environ.get("CARNIS_P0", "/tmp/pkg0/p0src/src/main/resources/assets/carnis")
OUT = os.environ.get("CARNIS_CALIB_OUT", "/tmp/pkg0")
DATA = os.environ.get("CARNIS_CALIB_DATA", OUT)

P = json.load(open(os.path.join(DATA, "proposed_volumes.json"), encoding="utf-8"))
old = {m["event"]: m for m in json.load(open(os.path.join(DATA, "p0_stack.json"), encoding="utf-8"))}
STEP_FILES = ["flesh/flesh_block_step_01.ogg", "flesh/flesh_block_step_02.ogg", "flesh/flesh_block_step_03.ogg"]

rows = []
print("%-34s %2s | %-22s | %-22s | %s" % ("событие", "k", "сейчас med/p95/max", "предложено med/p95/max", "доля >0: сейчас → предложено"))
for ev, d in sorted(P.items()):
    fs = d["files"]
    if len(fs) < 2:
        continue
    if any(x["file"].startswith(("amb/", "hive/amb_")) for x in fs):
        continue                      # подложки 120 с: для «толпы» не используются
    paths = [os.path.join(MROOT, "sounds", x["file"]) for x in fs]
    gains = [min(max(x["v_new"] * d["v_code"], 0.0), 1.0) for x in fs]
    m = S.stack(paths, ks=(2, 3), repeats=200, spread_ms=50.0, gains=gains)
    r = {x["k"]: x for x in m["rows"]}
    o = {x["k"]: x for x in old[ev]["rows"]} if ev in old else {}
    for k in (2, 3):
        a = o.get(k)
        print("%-34s %2d | %+6.2f/%+6.2f/%+6.2f | %+6.2f/%+6.2f/%+6.2f | %5.1f%% → %5.1f%%" % (
            ev if k == 2 else "", k,
            a["median_dbtp"] if a else float("nan"), a["p95_dbtp"] if a else float("nan"), a["max_dbtp"] if a else float("nan"),
            r[k]["median_dbtp"], r[k]["p95_dbtp"], r[k]["max_dbtp"],
            100 * a["share_over_0"] if a else float("nan"), 100 * r[k]["share_over_0"]))
    rows.append({"event": ev, "gains": gains, "rows": m["rows"]})

# Шаг игрока по блоку плоти: SoundType ×0,15 (в p0_stack посчитан случай скелета с 1.0F)
paths = [os.path.join(MROOT, "sounds", f) for f in STEP_FILES if os.path.exists(os.path.join(MROOT, "sounds", f))]
if paths:
    m = S.stack(paths, ks=(2, 3), repeats=200, spread_ms=50.0, gains=[0.15] * len(paths))
    r = {x["k"]: x for x in m["rows"]}
    print("%-34s %2d | %-22s | %+6.2f/%+6.2f/%+6.2f | %5.1f%%" % (
        "flesh_block_step (игрок, ×0,15)", 2, "—", r[2]["median_dbtp"], r[2]["p95_dbtp"], r[2]["max_dbtp"], 100 * r[2]["share_over_0"]))
    rows.append({"event": "flesh_block_step@0.15", "gains": [0.15] * len(paths), "rows": m["rows"]})

json.dump(rows, open(os.path.join(OUT, "p0_stack_proposed.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("банков:", len(rows))
