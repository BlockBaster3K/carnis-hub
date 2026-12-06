#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Слышимый уровень Пакета 6: новые события, существующие события в новых местах, сердцебиение
по стадиям, шёпот со случайным положением.

Модель тракта 1.20.1 — та же, что в гейте Г5 (`scripts/g5_recheck.py`) и калибровке
Пакета 2 (`03-sound/calibration/scripts/final_tables.py`):

    f      = v_json × v_code
    radius = max(f, 1) × attenuation_distance
    gain   = clamp(f, 0, 1)                       (громкость категории = 1)
    dist   = 20·lg(max(1 − d / radius, 0))         (NONPOS — без затухания)
    слышимо = метрика файла + 20·lg(gain) + dist + панорама

Разделы отчёта:
  1. Новые события (5): метрика файлов, громкость, слышимый уровень в каждой ситуации и
     отклонение от цели роли. `--check` пересчитывает громкости `p6_plan.NEW_EVENTS` по файлам.
  2. Существующие события в новых местах (10 вызовов): уровень источника против цели роли.
  3. Сердцебиение игрока по стадиям 1–4: темп, высота, громкость, слышимый уровень; проверка,
     что интервал между ударами больше длины файла.
  4. Шёпот: диапазон слышимого уровня при случайном положении (азимут, расстояние, высота).

Запуск (из каталога поставки):
    PATH=/tmp/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/levels.py \
        --bank /tmp/work/p6/src/main/resources/assets/carnis \
        --calib ../4110_p2/reports/calibration_after/heard_events.tsv \
        --check --report reports/levels.txt
"""
import argparse
import csv
import importlib.util
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
sys.path.insert(0, HERE)
import p6_plan as P  # noqa: E402

_spec = importlib.util.spec_from_file_location("g5_recheck", os.path.join(HERE, "g5_recheck.py"))
G5 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G5)

EYE = 1.62
SQ3 = math.sqrt(3.0)
C_Y = 0.288675135
C_X = 0.0552305643
COL = {"imp": "impact", "rms": "rms", "lufs": "lufs_m"}
IDX = {"imp": 1, "rms": 0, "lufs": 2}
# ситуация → (расстояние, азимут°, возвышение°) — как `SIT` в final_tables.py
SIT = {
    "NONPOS": (None, 0.0, 0.0),
    "FEET": (EYE, 0.0, -90.0),
    "FRONT4": (math.hypot(4.0, EYE), 0.0, -math.degrees(math.atan2(EYE, 4.0))),
    "BEHIND": (math.hypot(2.5, EYE - 0.6), 180.0, -math.degrees(math.atan2(EYE - 0.6, 2.5))),
}


def pan(az_deg=0.0, el_deg=0.0):
    """Сумма мощностей L+R (дБ) относительно моно-сигнала — `final_tables.pan`."""
    az, el = math.radians(az_deg), math.radians(el_deg)
    if abs(az) < math.pi / 2:
        az = math.copysign(min(abs(az) * 1.5, math.pi / 2), az)
    ce = math.cos(el)
    acn1 = -SQ3 * math.sin(az) * ce
    acn3 = SQ3 * math.cos(az) * ce
    l = 0.5 + C_Y * acn1 + C_X * acn3
    r = 0.5 - C_Y * acn1 + C_X * acn3
    return 10.0 * math.log10(l * l + r * r)


def heard(metric, f, radius, sit):
    """Слышимый уровень: метрика + усиление + расстояние + панорама. Возвращает (уровень, dist)."""
    d, az, el = SIT[sit]
    dist = G5.dist_db(sit, f, radius)
    return metric + G5.gain_db(f) + dist + pan(az, el), dist


def event_info(bank, sj, ev, cache):
    """Средняя метрика по уникальным файлам события, громкость и дальность."""
    seen, metrics, vols, radii = set(), [], [], set()
    for e in sj[ev]["sounds"]:
        rel = e["name"].split(":", 1)[-1] + ".ogg"
        radii.add(int(e.get("attenuation_distance", 16)))
        if rel in seen:
            continue
        seen.add(rel)
        metrics.append(G5.file_metrics(os.path.join(bank, "sounds", rel), cache))
        vols.append(float(e.get("volume", 1.0)))
    if len(radii) != 1:
        raise SystemExit("%s: разная дальность у записей одного события" % ev)
    return metrics, G5.gmean(vols), radii.pop()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", required=True, help="assets/carnis Пакета 6 (sounds.json + sounds/)")
    ap.add_argument("--calib", required=True, help="heard_events.tsv калибровки Пакета 2")
    ap.add_argument("--check", action="store_true", help="сверить громкости p6_plan.NEW_EVENTS с расчётом")
    ap.add_argument("--report")
    a = ap.parse_args()

    sj = json.load(open(os.path.join(a.bank, "sounds.json"), encoding="utf-8"))
    calib = {r["event"]: r for r in csv.DictReader(open(a.calib, encoding="utf-8"), delimiter="\t")}
    cache, lines, fails = {}, [], []

    def say(t=""):
        lines.append(t)

    # ── 1. Новые события ─────────────────────────────────────────────────────
    say("1. Новые события (цель роли — уровень источника, как t_level в калибровке Пакета 2)")
    say("%-18s %-5s %-6s %-4s %-7s %-6s %-6s %-6s %-7s %-7s %-7s %-7s %s"
        % ("событие", "метр", "файл", "R", "сит", "v_json", "v_code", "f", "метрика", "источник", "цель", "слышимо", "Δ"))
    for spec in P.NEW_EVENTS:
        ev = spec["event"]
        metrics, v_json, radius = event_info(a.bank, sj, ev, cache)
        idx = IDX[spec["metric"]]
        m = sum(x[idx] for x in metrics) / len(metrics)
        need = 10.0 ** ((spec["level"] - m) / 20.0)
        want = round(need / spec["sites"][0][1], 3)
        if abs(want - spec["volume"]) > 1e-9:
            fails.append("%s: громкость %s, по файлам %s" % (ev, spec["volume"], want))
        for sit, v_code in spec["sites"]:
            f = v_json * v_code
            h, dist = heard(m, f, radius, sit)
            say("%-18s %-5s %-6d %-4d %-7s %-6.3f %-6.4f %-6.4f %-7.2f %-7.2f %-7.2f %-7.2f %+.2f"
                % (ev, spec["metric"], len(metrics), radius, sit, v_json, v_code, f, m, m + G5.gain_db(f),
                   spec["level"], h, m + G5.gain_db(f) - spec["level"]))
    say("слышимо = метрика + усиление + расстояние + панорама; Δ = уровень источника − цель роли")

    # ── 2. Существующие события в новых местах ───────────────────────────────
    say()
    say("2. Существующие события в новых местах: слышимый уровень против цели роли в той же ситуации")
    say("%-34s %-20s %-4s %-6s %-6s %-3s %-7s %-8s %-8s %-8s %-7s %s"
        % ("вызов", "событие", "метр", "v_json", "v_code", "R", "метрика", "источник", "слышимо", "цель", "Δ", "цель"))
    for cs in P.CALL_SITES:
        ev, sit, ref = cs["event"], cs["sit"], cs["ref"]
        if ref == "hallucination":
            metric = "lufs"
        else:
            metric = (P.ROLE_REF.get(ref) or P.ROLE_NEW[ref])[0]
        metrics, v_json, radius = event_info(a.bank, sj, ev, cache)
        idx = IDX[metric]
        m = sum(x[idx] for x in metrics) / len(metrics)
        f = v_json * cs["v_code"]
        src = m + G5.gain_db(f)
        h, _dist = heard(m, f, radius, sit)
        if ref == "hallucination":
            target, kind = float(calib[ev]["t_heard_target"]), "t_heard_target"
        elif ref in P.ROLE_REF:
            _metric, level, ref_ev = P.ROLE_REF[ref]
            need = float(calib[ref_ev]["t_need_eff"])
            # уровень источника роли (метрика + усиление при t_need_eff) + расстояние + панорама
            target = level + G5.dist_db(sit, need, 16) + pan(SIT[sit][1], SIT[sit][2])
            kind = "%s %.1f" % (ref, level)
        else:
            level = P.ROLE_NEW[ref][1]
            target = level + G5.dist_db(sit, f, radius) + pan(SIT[sit][1], SIT[sit][2])
            kind = "%s %.1f" % (ref, level)
        say("%-34s %-20s %-4s %-6.3f %-6.2f %-3d %-7.2f %-8.2f %-8.2f %-8.2f %+7.2f %s"
            % (cs["what"], ev, metric, v_json, cs["v_code"], radius, m, src, h, target, h - target, kind))
        if abs(h - target) > 3.0:
            fails.append("%s (%s): слышимо %.2f, цель %.2f" % (cs["what"], ev, h, target))
    say("цель: projectile/burst — уровень источника роли в ситуации вызова (дальность 16, как в калибровке);")
    say("      hallucination — t_heard_target события; projectile.soft — источник −18,0 с дальностью события")

    # ── 3. Сердцебиение по стадиям ───────────────────────────────────────────
    say()
    say("3. Сердцебиение игрока по стадиям (не позиционное; громкость галлюцинаций %.2f)" % P.CONFIG_VOLUME)
    ev = "player_heartbeat"
    metrics, v_json, radius = event_info(a.bank, sj, ev, cache)
    imp = metrics[0][IDX["imp"]]
    dur = None
    try:
        import soundlab as S
        x, sr, _ = S.decode(os.path.join(a.bank, "sounds", sj[ev]["sounds"][0]["name"].split(":", 1)[-1] + ".ogg"))
        dur = len(x) / sr
    except Exception as exc:  # noqa: BLE001
        fails.append("длительность файла сердцебиения не измерить (%s)" % exc)
    say("%-7s %-6s %-7s %-7s %-7s %-6s %-7s %-8s %-8s %s"
        % ("стадия", "тиков", "сек", "уд/мин", "высота", "громк", "f", "слышимо", "файл, с", "запас, с"))
    for s in range(1, 5):
        ticks, pitch, vol = P.HEARTBEAT["ticks"][s], P.HEARTBEAT["pitch"][s], P.HEARTBEAT["volume"][s]
        f = v_json * vol * P.CONFIG_VOLUME
        h, _ = heard(imp, f, radius, "NONPOS")
        eff = dur / pitch if dur else float("nan")
        gap = ticks / 20.0 - eff
        say("%-7d %-6d %-7.2f %-7.0f %-7.2f %-6.2f %-7.4f %-8.2f %-8.3f %+.3f%s"
            % (s, ticks, ticks / 20.0, 1200.0 / ticks, pitch, vol, f, h, eff, gap,
               "" if gap > 0 else "  ← удары перекрываются!"))
        if dur and gap <= 0:
            fails.append("стадия %d: интервал %.2f с не больше длины файла %.3f с" % (s, ticks / 20.0, eff))

    # ── 4. Шёпот: случайное положение ────────────────────────────────────────
    say()
    say("4. Шёпот со случайным положением (v_code = %.2f)" % P.CONFIG_VOLUME)
    ev = "phantom_whisper"
    metrics, v_json, radius = event_info(a.bank, sj, ev, cache)
    lufs = sum(x[IDX["lufs"]] for x in metrics) / len(metrics)
    f = v_json * P.CONFIG_VOLUME
    target = float(calib[ev]["t_heard_target"])
    r0, r1 = P.WHISPER["distance"]
    h0, h1 = P.WHISPER["height"]
    best, worst = None, None
    for ai in range(0, 360, 5):
        for ri in range(0, 21):
            r = r0 + (r1 - r0) * ri / 20.0
            for hi in range(0, 11):
                hgt = h0 + (h1 - h0) * hi / 10.0
                d = math.hypot(r, EYE - hgt)
                dist = 20.0 * math.log10(max(1.0 - d / (radius * max(f, 1.0)), 1e-9))
                h = lufs + G5.gain_db(f) + dist + pan(float(ai), -math.degrees(math.atan2(EYE - hgt, r)))
                if best is None or h > best[0]:
                    best = (h, ai, r, hgt)
                if worst is None or h < worst[0]:
                    worst = (h, ai, r, hgt)
    hb, _ = heard(lufs, f, radius, "BEHIND")
    say("метрика LUFS-M (3 файла): %.2f; v_json %.3f; f %.4f; R %d; цель t_heard_target %.2f"
        % (lufs, v_json, f, radius, target))
    say("калибровка Пакета 2 (2,5 блока за спиной, +0,6): слышимо %.2f, отклонение %+.2f дБ" % (hb, hb - target))
    say("новое положение: расстояние %.1f…%.1f блока, высота +%.1f…+%.1f над ногами, азимут 0…360°"
        % (r0, r1, h0, h1))
    say("  громче всего: %.2f (Δ %+.2f) — азимут %d°, %.2f блока, +%.2f"
        % (best[0], best[0] - target, best[1], best[2], best[3]))
    say("  тише всего:  %.2f (Δ %+.2f) — азимут %d°, %.2f блока, +%.2f"
        % (worst[0], worst[0] - target, worst[1], worst[2], worst[3]))
    if worst[0] - target < -3.0 or best[0] - target > 3.0:
        fails.append("шёпот: диапазон Δ %.2f…%+.2f дБ выходит за ±3 дБ" % (worst[0] - target, best[0] - target))

    say()
    say("ИТОГ: %s" % ("ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ" if not fails else "ПРОВАЛОВ %d" % len(fails)))
    for x in fails:
        say("  x " + x)
    text = "\n".join(lines) + "\n"
    if a.report:
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
