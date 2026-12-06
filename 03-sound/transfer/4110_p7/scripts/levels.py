#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Слышимый уровень Пакета 7: слой охоты и двенадцать событий четырёх типов ткани.

Модель тракта 1.20.1 — та же, что в гейте Г5 (`scripts/g5_recheck.py`) и калибровке
Пакета 2 (`03-sound/calibration/scripts/final_tables.py`):

    f      = v_json × v_code
    radius = max(f, 1) × attenuation_distance
    gain   = clamp(f, 0, 1)                       (громкость категории = 1)
    dist   = 20·lg(max(1 − d / radius, 0))         (NONPOS — без затухания)
    слышимо = метрика файла + 20·lg(gain) + dist + панорама

Разделы отчёта:
  1. Модель против калибровки Пакета 2: `t_heard_now` каждого события с целью пересчитан по
     метрике, громкости и ситуации — расхождение не больше 0,10 дБ (округление таблицы).
  2. Новые события (13): метрика файлов, громкость, слышимый уровень, отклонение от цели роли.
     `--check` пересчитывает громкости `p7_plan` по файлам и сверяет с таблицей.
  3. Шаги: у событий шага нет ключа `volume` — до цели роли не дотянуть, как и эталон.
  4. Слой охоты: громкость по расстоянию до охотника, запас сигнала, длина петли.

Цель роли — `t_heard_target` события-эталона плюс запас: break −22,8 дБ, place −22,2 дБ,
step −31,3 дБ; слой охоты — −34,4 дБ (как `hive.ambient_close` в игре) и −40,4 дБ вдали.

Запуск (из каталога поставки):
    PATH=/tmp/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/levels.py \
        --bank /tmp/work/p7_tree/src/main/resources/assets/carnis \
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
import p7_plan as P  # noqa: E402

_spec = importlib.util.spec_from_file_location("g5_recheck", os.path.join(HERE, "g5_recheck.py"))
G5 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G5)

EYE = 1.62
SQ3 = math.sqrt(3.0)
C_Y = 0.288675135
C_X = 0.0552305643
COL = {"imp": "impact", "rms": "rms", "lufs": "lufs_m"}
IDX = {"imp": 1, "rms": 0, "lufs": 2}
V_MIN, V_MAX = 0.05, 1.00     # правило Пакета 5: запись volume лежит в 0,05…1,00
# ситуация → (расстояние, азимут°, возвышение°) — как `SIT` в final_tables.py
SIT = {
    "NONPOS": (None, 0.0, 0.0),
    "FEET": (EYE, 0.0, -90.0),
    "BLOCK": (math.hypot(1.5, 1.0), 0.0, -math.degrees(math.atan2(1.0, 1.5))),
    "MELEE": (math.hypot(2.0, EYE), 0.0, -math.degrees(math.atan2(EYE, 2.0))),
    "FRONT4": (math.hypot(4.0, EYE), 0.0, -math.degrees(math.atan2(EYE, 4.0))),
    "SIDE4": (math.hypot(4.0, EYE), 90.0, -math.degrees(math.atan2(EYE, 4.0))),
    "BACK4": (math.hypot(4.0, EYE), 180.0, -math.degrees(math.atan2(EYE, 4.0))),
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


def need_f(metric, target, radius, sit):
    """f, при котором слышимый уровень равен цели (для f ≤ 1: радиус = attenuation_distance)."""
    d, az, el = SIT[sit]
    dist = 0.0 if d is None else 20.0 * math.log10(max(1.0 - d / radius, 1e-9))
    f = 10.0 ** ((target - metric - dist - pan(az, el)) / 20.0)
    if f > 1.0:
        raise SystemExit("цель %.2f требует f = %.3f > 1 — модель неприменима" % (target, f))
    return f


def event_info(bank, sj, ev, cache):
    """Средняя метрика по уникальным файлам события, громкость, дальность и наличие ключа volume."""
    seen, metrics, vols, radii = set(), [], [], set()
    has_key = False
    for e in sj[ev]["sounds"]:
        rel = e["name"].split(":", 1)[-1] + ".ogg"
        radii.add(int(e.get("attenuation_distance", 16)))
        has_key = has_key or "volume" in e
        if rel in seen:
            continue
        seen.add(rel)
        metrics.append(G5.file_metrics(os.path.join(bank, "sounds", rel), cache))
        vols.append(float(e.get("volume", 1.0)))
    if len(radii) != 1:
        raise SystemExit("%s: разная дальность у записей одного события" % ev)
    return metrics, G5.gmean(vols), radii.pop(), has_key


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", required=True, help="assets/carnis Пакета 7 (sounds.json + sounds/)")
    ap.add_argument("--calib", required=True, help="heard_events.tsv калибровки Пакета 2")
    ap.add_argument("--check", action="store_true", help="сверить громкости p7_plan с расчётом по файлам")
    ap.add_argument("--report")
    a = ap.parse_args()

    sj = json.load(open(os.path.join(a.bank, "sounds.json"), encoding="utf-8"))
    calib_rows = list(csv.DictReader(open(a.calib, encoding="utf-8"), delimiter="\t"))
    calib = {r["event"]: r for r in calib_rows}
    cache, lines, fails, notes = {}, [], [], []

    def say(t=""):
        lines.append(t)

    def fail(text):
        fails.append(text)
        say("  x " + text)

    H = P.HUNT
    if H["event"] not in sj:
        raise SystemExit("в sounds.json нет события %s" % H["event"])

    # ── 1. Модель против калибровки ──────────────────────────────────────────
    say("1. Модель против калибровки Пакета 2 (%s)" % a.calib)
    worst, n_rows = (0.0, ""), 0
    for r in calib_rows:
        if not r["t_metric"] or not r["t_heard_now"]:
            continue
        m = float(r[COL[r["t_metric"]]])
        f = float(r["t_v_json_final"]) * float(r["v_code"])
        h, _dist = heard(m, f, G5.DEFAULT_RADIUS, r["sit"])
        d = abs(h - float(r["t_heard_now"]))
        n_rows += 1
        if d > worst[0]:
            worst = (d, r["event"])
    say("событий с целью: %d; расхождение с t_heard_now не больше %.2f дБ (%s) — округление таблицы"
        % (n_rows, worst[0], worst[1]))
    if worst[0] > 0.10:
        fail("модель расходится с калибровкой на %.2f дБ (%s)" % worst)

    # ── 2. Новые события ─────────────────────────────────────────────────────
    say()
    say("2. Новые события: слышимый уровень против цели роли")
    say("%-28s %-4s %-6s %-3s %-6s %-6s %-6s %-7s %-8s %-8s %-7s %-7s %s"
        % ("событие", "метр", "файлов", "R", "сит", "v_json", "v_code", "f", "метрика", "слышимо", "цель", "Δ", "по файлам"))
    targets = {}
    for m in P.MATERIAL_EVENTS:
        ev, slot = m["event"], m["slot"]
        role = P.ROLE_REF[slot]
        target = float(calib[role["ref"]]["t_heard_target"]) + role["headroom"]
        targets[slot] = target
        metrics, v_json, radius, has_key = event_info(a.bank, sj, ev, cache)
        if len(metrics) != 1:
            raise SystemExit("%s: файлов %d, ожидался один" % (ev, len(metrics)))
        x = metrics[0][IDX["imp"]]
        v_code = role["v_code"]
        f = v_json * v_code
        h, _dist = heard(x, f, radius, role["sit"])
        want = round(need_f(x, target, radius, role["sit"]) / v_code, 3)
        if m["volume"] is None:
            note = "v = 1,0; нужно %.2f" % want
            notes.append("%s: до цели роли не хватает %.2f дБ (потребовался бы volume %.2f)"
                         % (ev, target - h, want))
            if has_key or v_json != 1.0:
                fail("%s: у шага не должно быть ключа volume" % ev)
            if abs(h - target) > 3.0:
                fail("%s: слышимо %.2f, цель роли %.2f — дальше 3 дБ" % (ev, h, target))
        else:
            note = "%.3f" % want
            if abs(want - m["volume"]) > 1e-9:
                fail("%s: громкость %s, по файлам %s" % (ev, m["volume"], want))
            if not (V_MIN <= m["volume"] <= V_MAX):
                fail("%s: громкость %s вне 0,05…1,00" % (ev, m["volume"]))
            if not has_key or abs(v_json - m["volume"]) > 1e-9:
                fail("%s: в sounds.json громкость %.3f, в плане %.3f" % (ev, v_json, m["volume"]))
        say("%-28s %-4s %-6d %-3d %-6s %-6.3f %-6.2f %-7.4f %-8.2f %-8.2f %-7.2f %+7.2f %s"
            % (ev, "imp", len(metrics), radius, role["sit"], v_json, v_code, f, x, h, target, h - target, note))

    # слой охоты
    metrics, v_json, radius, has_key = event_info(a.bank, sj, H["event"], cache)
    hunt_x = sum(t[IDX["rms"]] for t in metrics) / len(metrics)
    hunt_v = v_json
    want = round(need_f(hunt_x, H["level"], radius, "NONPOS") / H["v_code"], 3)
    if len(metrics) != len(P.hunt_files()) or radius != H["atten"]:
        fail("%s: файлов %d, дальность %d" % (H["event"], len(metrics), radius))
    if abs(want - H["volume"]) > 1e-9:
        fail("%s: громкость %s, по файлам %s" % (H["event"], H["volume"], want))
    if not has_key or abs(v_json - H["volume"]) > 1e-9:
        fail("%s: в sounds.json громкость %.3f, в плане %.3f" % (H["event"], v_json, H["volume"]))
    for label, v_code, target in (("ближе %d бл." % H["near_distance"], H["v_code"], H["level"]),
                                  ("дальше %d бл." % H["far_distance"], H["v_code_far"], H["level_far"])):
        f = v_json * v_code
        h, _dist = heard(hunt_x, f, radius, "NONPOS")
        say("%-28s %-4s %-6d %-3d %-6s %-6.3f %-6.3f %-7.4f %-8.2f %-8.2f %-7.2f %+7.2f %s"
            % (H["event"], "rms", len(metrics), radius, "NONPOS", v_json, v_code, f, hunt_x, h, target, h - target,
               "%.3f" % want if label.startswith("ближе") else "×%.1f" % H["far_factor"]))
        if abs(h - target) > 0.05:
            fail("%s (%s): слышимо %.2f, цель %.2f" % (H["event"], label, h, target))
    if abs(H["v_code_far"] - H["v_code"] * H["far_factor"]) > 1e-9:
        fail("v_code_far != v_code × far_factor")
    say("слышимо = метрика + усиление + расстояние + панорама; Δ = слышимо − цель;")
    say("«по файлам» — громкость, при которой слышимый уровень равен цели (пересчёт по метрике файла)")

    # ── 3. Шаги ──────────────────────────────────────────────────────────────
    say()
    say("3. Шаги: почему у событий шага нет ключа volume")
    role = P.ROLE_REF["step"]
    ref_metrics, ref_v, ref_radius, _key = event_info(a.bank, sj, role["ref"], cache)
    ref_x = sum(t[IDX["imp"]] for t in ref_metrics) / len(ref_metrics)
    ref_h, _dist = heard(ref_x, ref_v * role["v_code"], ref_radius, role["sit"])
    say("эталон %s в текущем банке: %d файла, imp %.2f, v_json %.3f × %.2f, R %d → слышимо %.2f дБ"
        % (role["ref"], len(ref_metrics), ref_x, ref_v, role["v_code"], ref_radius, ref_h))
    say("цель роли block.step — %.2f дБ; эталон стоит на %+.2f дБ от неё (в Пакете 5 файлы стали тише на 1,1 дБ, "
        "дальность 16 → 8 — ещё на 1,0 дБ)" % (targets["step"], ref_h - targets["step"]))
    say("у событий шага множитель кода 0,15 (Entity.playStepSound), а запись volume не может быть больше 1,00")
    say("(правило Пакета 5), поэтому до цели роли не дотянуть — как и эталон. Новые шаги стоят рядом с эталоном:")
    say("%-28s %-8s %-8s %-9s %-9s %-9s" % ("событие", "метрика", "слышимо", "Δ роли", "Δ эталона", "нужен v"))
    for m in P.MATERIAL_EVENTS:
        if m["slot"] != "step":
            continue
        metrics, v_json, radius, _key = event_info(a.bank, sj, m["event"], cache)
        x = metrics[0][IDX["imp"]]
        h, _dist = heard(x, v_json * role["v_code"], radius, role["sit"])
        need = need_f(x, targets["step"], radius, role["sit"]) / role["v_code"]
        say("%-28s %-8.2f %-8.2f %+9.2f %+9.2f %9.2f"
            % (m["event"], x, h, h - targets["step"], h - ref_h, need))
        if abs(h - ref_h) > 1.0:
            fail("%s: слышимо %.2f, эталон %.2f — дальше 1 дБ" % (m["event"], h, ref_h))

    # ── 4. Слой охоты ────────────────────────────────────────────────────────
    say()
    say("4. Слой охоты: громкость по расстоянию до ближайшего охотника")
    say("сервер: радиус %.0f бл., окно %d тика, пакет не чаще раза в %d тиков; клиент: сигнал живёт %d тика, "
        "запас — %d пакета"
        % (H["server_radius"], H["server_hold_ticks"], H["server_refresh_ticks"], H["client_signal_ticks"],
           H["client_signal_ticks"] // H["server_refresh_ticks"]))
    say("потолок экземпляра %.2f, ближе %.0f бл. — полная громкость, дальше %.0f бл. — ×%.1f; панорама NONPOS %.2f дБ"
        % (H["v_code"], H["near_distance"], H["far_distance"], H["far_factor"], pan(0.0, 0.0)))
    say("%-12s %-8s %-8s" % ("блоков", "v_code", "слышимо"))
    span = H["far_distance"] - H["near_distance"]
    for dist in (0.0, H["near_distance"], H["near_distance"] + span / 2.0, H["far_distance"], H["server_radius"]):
        prox = min(max((H["far_distance"] - dist) / span, 0.0), 1.0)
        v_code = H["v_code"] * (H["far_factor"] + (1.0 - H["far_factor"]) * prox)
        h, _dist = heard(hunt_x, hunt_v * v_code, radius, "NONPOS")
        say("%-12.0f %-8.3f %-8.2f" % (dist, v_code, h))
    try:
        import soundlab as S
        from variants_p7 import targets
        passports = targets()
        durs = []
        for rel in P.hunt_files():
            y, sr, _meta = S.decode(os.path.join(a.bank, "sounds", rel))
            durs.append(len(y) / sr)
            if abs(len(y) / sr - passports[rel]["duration_s"]) > 0.001:
                fail("%s: длительность %.3f с, паспорт %.3f с" % (rel, len(y) / sr, passports[rel]["duration_s"]))
        say("петля: %d файла по %.2f с; шов — reports/loop_seam.txt" % (len(durs), durs[0]))
        if max(durs) - min(durs) > 0.001:
            fail("длительности файлов петли разные: %s" % durs)
    except Exception as exc:  # noqa: BLE001
        fail("длительность петли не измерить (%s)" % exc)

    say()
    say("Замечания:")
    for n in notes:
        say("  - " + n)
    say()
    say("ИТОГ: %s" % ("ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ" if not fails else "ПРОВАЛОВ %d" % len(fails)))
    for t in fails:
        say("  x " + t)
    text = "\n".join(lines) + "\n"
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    if not a.check:
        return 0
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
