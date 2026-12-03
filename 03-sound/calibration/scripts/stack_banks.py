#!/usr/bin/env python3
"""«Толпа» по всем многofайловым банкам Пакета 0: пик суммы k одновременных копий.

Входы: CARNIS_P0 (банк), CARNIS_CALIB_DATA (callsites.json, p0_meter.json),
выход: CARNIS_CALIB_OUT/p0_stack.json; таблица печатается в stdout (её сохраняют
перенаправлением в p0_stack.txt).
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, "..", "..", "scripts"), os.environ.get("CARNIS_SOUNDLAB_DIR", ""),
           "/home/user/carnis-hub/03-sound/scripts"):
    if _p and os.path.isdir(_p):
        sys.path.insert(0, _p)
        break
import soundlab as S  # noqa: E402

ROOT = os.environ.get("CARNIS_P0", "/tmp/pkg0/p0src/src/main/resources/assets/carnis")
DATA = os.environ.get("CARNIS_CALIB_DATA", "/tmp/pkg0")
OUT = os.environ.get("CARNIS_CALIB_OUT", DATA)
ROOT = "/tmp/pkg0/p0src/src/main/resources/assets/carnis"
sj = json.load(open(os.path.join(ROOT, "sounds.json"), encoding="utf-8"))
calls = {e["event"]: e for e in json.load(open(os.path.join(DATA, "callsites.json"), encoding="utf-8"))["events"]}
meter = {m["path"].split("assets/carnis/sounds/")[-1][:-4]: m for m in json.load(open(os.path.join(DATA, "p0_meter.json"), encoding="utf-8"))}

out = []
t0 = time.time()
for ev in sorted(sj):
    sounds = sj[ev]["sounds"]
    if len(sounds) < 2:
        continue
    paths, gains, vj = [], [], []
    for s in sounds:
        if isinstance(s, str):
            s = {"name": s}
        rel = s["name"].split(":", 1)[-1]
        dur = meter.get(rel, {}).get("duration_s", 0)
        if dur > 30:
            paths = None
            break
        v = s.get("volume", 1.0)
        if isinstance(v, list):
            v = sum(v) / len(v)
        vc = calls.get(ev, {}).get("v_code_max")
        vc = 1.0 if vc is None else vc
        paths.append(os.path.join(ROOT, "sounds", rel + ".ogg"))
        gains.append(min(max(v * vc, 0.0), 1.0))
        vj.append(v)
    if paths is None:
        print("пропуск (длиннее 30 с): %s" % ev, flush=True)
        continue
    m = S.stack(paths, ks=(2, 3, 4), repeats=200, spread_ms=50.0, gains=gains)
    m["event"] = ev
    m["v_json"] = vj
    m["v_code"] = calls.get(ev, {}).get("v_code_max")
    out.append(m)
    r = {x["k"]: x for x in m["rows"]}
    print("%-34s n=%d g=%s | k=2 med %+5.2f p95 %+5.2f max %+5.2f >0 %5.1f%% | k=3 p95 %+5.2f max %+5.2f | k=4 max %+5.2f  (%.0f с)" % (
        ev, len(paths), "/".join("%.2f" % g for g in gains),
        r[2]["median_dbtp"], r[2]["p95_dbtp"], r[2]["max_dbtp"], 100 * r[2]["share_over_0"],
        r[3]["p95_dbtp"], r[3]["max_dbtp"], r[4]["max_dbtp"], time.time() - t0), flush=True)

json.dump(out, open(os.path.join(OUT, "p0_stack.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("готово: %d банков, %.0f с" % (len(out), time.time() - t0))
