#!/usr/bin/env python3
"""Собирает markdown-фрагменты таблиц для CARNIS_Mastery_Research.md из артефактов калибровки.

Входы (CARNIS_CALIB_DATA, по умолчанию ../data): heard_all.json, infected_targets.json,
roles_summary.json, proposed_volumes.json, p0_meter.json, p0_stack_proposed.txt.
Выход: frag_<ИМЯ>.md в CARNIS_CALIB_OUT (по умолчанию CARNIS_CALIB_DATA).
"""
import json
import math
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("CARNIS_CALIB_DATA", os.path.join(HERE, "..", "data"))
OUT = os.environ.get("CARNIS_CALIB_OUT", DATA)
H = json.load(open(os.path.join(DATA, "heard_all.json"), encoding="utf-8"))
M, V, SIT = H["mod"], H["van"], H["sit"]
D = json.load(open(os.path.join(DATA, "infected_targets.json"), encoding="utf-8"))
E = json.load(open(os.path.join(DATA, "roles_summary.json"), encoding="utf-8"))
P = json.load(open(os.path.join(DATA, "proposed_volumes.json"), encoding="utf-8"))
meter = json.load(open(os.path.join(DATA, "p0_meter.json"), encoding="utf-8"))
frag = {}


def f1(x, w=6):
    return ("%*.*f" % (w, 1, x)) if x is not None and x > -900 else "%*s" % (w, "—")


# 0. Ситуации
rows = ["| ситуация | d, бл. | азимут | элевация | панорама, дБ | L | R | расстояние, дБ | сумма, дБ | что это |",
        "|---|---|---|---|---|---|---|---|---|---|"]
notes = {"NONPOS": "непозиционный звук (`relative`, `Attenuation.NONE`)",
         "FEET": "источник в ногах игрока (свои шаги, детали, взмахи)",
         "BLOCK": "блок под рукой (ломание, установка)",
         "MELEE": "цель удара в 2 блоках (бой)",
         "FRONT4": "моб в 4 блоках перед игроком",
         "SIDE4": "моб в 4 блоках сбоку", "BACK4": "моб в 4 блоках позади",
         "BEHIND": "галлюцинация: 2,5 блока позади, +0,6 от ног"}
for k, s in SIT.items():
    rows.append("| %s | %s | %.0f° | %.1f° | %+.2f | %.4f | %.4f | %+.2f | %+.2f | %s |" % (
        k, ("%.2f" % s["d"]) if s["d"] else "—", s["az"], s["el"], s["pan"], s["l"], s["r"], s["dist"], s["pan"] + s["dist"], notes[k]))
frag["SIT"] = "\n".join(rows)

# A. Мод: что слышно сейчас
rows = ["| роль | событие | файлов | сит. | v_json | v_код | v_эфф | impact | RMS | dBTP | слыш. impact | слыш. LUFS-M | длит., с |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for role in sorted({m["role"] for m in M.values()}):
    if role.startswith("infected."):
        continue
    for ev, m in M.items():
        if m["role"] != role:
            continue
        rows.append("| %s | `%s` | %d | %s | %.2f | %.2f | %.3f | %.1f | %.1f | %+.1f | %.1f | %.1f | %.2f |" % (
            role, ev, m["n"], m["sit"], m["v_json"], m["v_code"], min(m["f"], 1.0), m["imp"], m["rms"], m["tp"],
            m["h"]["imp"], m["h"]["lufs"], m["dur"]))
frag["A"] = "\n".join(rows)

# B. Цели
rows = ["| роль | событие | метр. | файл | цель | v_эфф | v_json нужен | v_json сейчас | слышно | цель слыш. | Δ | действие | источник |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
order = sorted(((ev, m, m["t"]) for ev, m in M.items() if m["t"].get("metric") is not None), key=lambda r: (r[2]["role"], r[0]))
for ev, m, t in order:
    if m["role"].startswith("infected.") and not t.get("used"):
        continue
    key = {"imp": m["imp"], "rms": m["rms"], "lufs": m["lufs_m"]}[t["metric"]]
    lvl = t["level"] if t.get("level") is not None else (key + 20 * math.log10(t["need_eff"]))
    rows.append("| %s | `%s` | %s | %.1f | %.1f | %.3f | %.2f | %.2f | %.1f | %.1f | %+.1f | %s | %s |" % (
        t["role"], ev, t["metric"], key, lvl, min(t["need_eff"], 9.9), t["v_json"], m["v_json"],
        t["heard_now"], t["heard_target"], t["delta"], t["action"], t["why"]))
frag["B"] = "\n".join(rows)

# C. Ванильные якоря
rows = ["| событие | файлов | сит. | LUFS-M | impact | dBTP | слыш. LUFS-M | слыш. impact | длит., с |", "|---|---|---|---|---|---|---|---|---|"]
for ev in ["entity.zombie.ambient", "entity.zombie.hurt", "entity.zombie.death", "entity.skeleton.ambient", "entity.skeleton.hurt",
           "entity.skeleton.death", "entity.creeper.hurt", "entity.creeper.death", "entity.spider.ambient", "entity.enderman.ambient",
           "entity.enderman.hurt", "entity.enderman.death", "entity.enderman.scream", "entity.player.hurt", "entity.player.attack.crit",
           "entity.player.attack.strong", "entity.player.attack.weak", "entity.generic.explode", "entity.warden.heartbeat",
           "entity.warden.ambient", "entity.warden.roar", "entity.warden.step", "entity.ravager.roar", "entity.wither.spawn",
           "entity.ender_dragon.growl", "ambient.cave", "block.sculk_sensor.clicking", "block.sculk_shrieker.shriek", "block.bell.use",
           "entity.zombie.step", "entity.skeleton.step", "entity.spider.step", "entity.iron_golem.step", "entity.arrow.hit",
           "block.glass.break", "entity.item.break", "entity.item.pickup", "ui.button.click", "entity.ghast.hurt", "entity.wither.ambient",
           "entity.vex.hurt", "entity.guardian.attack", "entity.slime.squish"]:
    if ev not in V:
        continue
    v = V[ev]
    rows.append("| `%s` | %d | %s | %.1f | %.1f | %+.1f | %.1f | %.1f | %.2f |" % (
        ev, v["n"], v["sit"], v["lufs_m"], v["imp"], v["tp"], v["h"]["lufs"], v["h"]["imp"], v["dur"]))
frag["C"] = "\n".join(rows)

# D. Заражённые в игре
rows = ["| событие | ванильный аналог | слышно | ваниль | цель | Δ к цели | v_json сейчас → нужен | действие |", "|---|---|---|---|---|---|---|---|"]
for x in D:
    if not x["used"]:
        continue
    rows.append("| `%s` | %s | %.1f | %s | %.1f | %+.1f | %.2f → %.2f | %s |" % (
        x["event"], ("`%s`" % x["vanilla"]) if x["vanilla"] else "—", x["mod"],
        ("%.1f" % x["van"]) if x["van"] is not None else "—", x["target"], x["delta"], x["v_now"], x["v_json"], x["action"]))
frag["D"] = "\n".join(rows)

# E. Сводка по ролям
rows = ["| роль | событий | слыш. LUFS min | медиана | max | цель min | цель max | v_json нужен |", "|---|---|---|---|---|---|---|---|"]
for role in sorted(E):
    e = E[role]
    vj = ("%.2f…%.2f" % (e["v_json_min"], e["v_json_max"])) if e["v_json_min"] is not None else "—"
    rows.append("| %s | %d | %.1f | %.1f | %.1f | %s | %s | %s |" % (
        role, e["n"], e["heard_min"], e["heard_med"], e["heard_max"], f1(e["target_min"], 1), f1(e["target_max"], 1), vj))
frag["E"] = "\n".join(rows)

# H. Пофайловые предложения
rows = ["| событие | файл | v сейчас | v предложено | файл, дБ | Δ слыш. |", "|---|---|---|---|---|---|"]
for ev in sorted(P):
    for i, x in enumerate(P[ev]["files"]):
        rows.append("| %s | `%s` | %.2f | %.2f | %s | %+.1f |" % (
            ("`%s`" % ev) if i == 0 else "", x["file"], x["v_now"], x["v_new"],
            ("+%.1f" % x["file_gain_db"]) if x["file_gain_db"] > 0 else "—", x["h_now"] - x["h_tgt"]))
frag["H"] = "\n".join(rows)

# Хвосты one-shot
tails = sorted(meter, key=lambda m: -m["end_rms_dbfs"])
rows = ["| файл | RMS последних 2 мс, дБFS | длит., с |", "|---|---|---|"]
for m in tails[:12]:
    rows.append("| `%s` | %.1f | %.2f |" % (m["path"].split("assets/carnis/sounds/")[-1], m["end_rms_dbfs"], m["duration_s"]))
frag["TAILS"] = "\n".join(rows)
frag["TAILS_N"] = "%d файлов выше −40 дБFS, %d выше −30 дБFS" % (
    sum(m["end_rms_dbfs"] > -40 for m in meter), sum(m["end_rms_dbfs"] > -30 for m in meter))

# Пики
peaks = sorted(meter, key=lambda m: -m["true_peak_dbtp"])
rows = ["| файл | dBTP | пик dBFS | LUFS-M |", "|---|---|---|---|"]
for m in peaks[:6]:
    rows.append("| `%s` | %+.2f | %+.2f | %.1f |" % (m["path"].split("assets/carnis/sounds/")[-1], m["true_peak_dbtp"], m["peak_dbfs"], m["lufs_m_max"]))
frag["PEAKS"] = "\n".join(rows)

# Толпа: текущее и предложенное
def stack_rows(path_txt, only_events=None):
    out = []
    for line in open(path_txt, encoding="utf-8"):
        if "|" not in line or line.startswith("событие") or "банков" in line:
            continue
        out.append(line.rstrip("\n"))
    return out


rows = ["| событие | k | сейчас: медиана / p95 / max dBTP | предложено: медиана / p95 / max dBTP | доля > 0: сейчас → предложено |",
        "|---|---|---|---|---|"]
ev = None
for line in open(os.path.join(DATA, "p0_stack_proposed.txt"), encoding="utf-8"):
    if "|" not in line or line.startswith("событие") or "банков" in line:
        continue
    head, a, b, share = [x.strip() for x in line.split("|")]
    k = line.split("|")[0].split()[-1]
    if not line[0].isspace():
        ev = head.split()[0]
    if ev == "flesh_block_step":
        rows.append("| `flesh_block_step` (игрок, ×0,15) | %s | — | %s | — |" % (k, b))
        continue
    rows.append("| %s | %s | %s | %s | %s |" % (("`%s`" % ev) if k == "2" else "", k, a, b, share))
frag["STACK"] = "\n".join(rows)

for k, v in frag.items():
    open(os.path.join(OUT, "frag_%s.md" % k), "w", encoding="utf-8").write(v + "\n")
print("фрагменты:", ", ".join("%s=%d" % (k, len(v.splitlines())) for k, v in frag.items()))
