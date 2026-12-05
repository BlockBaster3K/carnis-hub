# -*- coding: utf-8 -*-
"""Среда: детали атмосферы, распространение Улья, стингеры, эмбиент, галлюцинации.

Всё сухое: пузырей, капель и «дыхания с клокотанием» нет. Фон — гул негармонических
парциалов с независимой медленной модуляцией, «тело» Улья (шум через блуждающий
резонатор 400–1000 Гц), низкий шум, «воздух» и редкие далёкие события (скрип, стон
конструкции, шорох, глухой толчок, сухой щелчок).
"""
import math

import numpy as np

from .core import (SR, TAU, body, bp, click_grain, colored, crackle, env_bell, env_exp, env_pts, formants, friction,
                   grit, hp, knock, lp, mix, n_of, norm, place, place_circ, reverb, rms, softclip, spatter, stick_slip,
                   sweep_sine, thud, thump, track, tv_band, vowels, wander, wander_loop, whoosh)
from .recipes_mat import _creak, burst, heart_thump, membrane_flap, slap
from .recipes_voice import breath, breath_env, knocks


def _rn(x):
    """Нормировать по RMS (уровень 1)."""
    return x / (rms(x) + 1e-12)


# ───────────────────────────── детали атмосферы ─────────────────────────────

def creak(rng, dur, f_lo=420.0, f_hi=2100.0, r0=18.0, r1=48.0, r2=22.0):
    """Органический скрип: stick-slip через резонаторы, медленный вход."""
    n = n_of(dur)
    imp = stick_slip(rng, dur, [(0.0, r0), (dur * 0.45, r1), (dur, r2)], jitter=0.18, amp_jit=0.5)
    y = body(imp, [f_lo, math.sqrt(f_lo * f_hi), f_hi], [9, 7, 5], [1.0, 0.7, 0.4])
    a = min(0.25, dur * 0.3)
    return norm(y) * env_pts(n, [(0.0, 0.0), (a, 1.0), (dur * 0.8, 0.8), (dur, 0.0)])


def tissue_crackle(rng, dur):
    """Слот detail_bubbles: в Улье потрескивает ткань — сухие щелчки, скрип, шорох. Пузырей нет."""
    L = [(norm(grit(rng, dur, 30, 900.0, 5500.0, 0.001, 0.005, 0.0, dur * 0.85, "decay", 0.22, q=2.2)), 0.0, 0.9),
         (norm(knocks(rng, dur, 5, "chitin", 0.8, 1.8)), 0.02, 0.6)]
    for _ in range(2):
        d = rng.uniform(0.15, 0.3)
        L.append((_creak(rng, d, 30.0, 70.0, [300.0, 700.0, 1500.0]), rng.uniform(0.05, max(0.1, dur - d - 0.05)), 0.5))
    L.append((thud(rng, 0.2, 140.0, 600.0, 0.03, 0.004), dur * 0.3, 0.25))
    return reverb(mix(dur, *L), rng, rt=0.2, wet=0.15, lp_fc=5000.0)


def flow(rng, dur):
    """Слот detail_flow: воздух движется в порах Улья — турбулентный шум с бегущей полосой. Не жидкость."""
    n = n_of(dur)
    fc = track(n, [(0.0, 700.0), (dur * 0.4, 2100.0), (dur * 0.75, 1300.0), (dur, 800.0)])
    fc = fc * (1.0 + 0.2 * wander(n, rng, 6.0, -1.0, 1.0))
    a = tv_band(rng.standard_normal(n), fc, 1100.0)
    b = bp(rng.standard_normal(n), 2500, 9000)
    am = wander(n, rng, 14.0, 0.15, 1.0) * wander(n, rng, 2.5, 0.5, 1.0)
    y = (norm(a) + 0.5 * norm(b)) * am * env_pts(n, [(0.0, 0.0), (0.09, 1.0), (dur * 0.75, 0.8), (dur, 0.0)])
    g = norm(grit(rng, dur, int(16 * dur), 1200.0, 6000.0, 0.001, 0.005, 0.02, dur * 0.9, "flat", q=2.0))
    return norm(norm(y) + 0.35 * g)


def membrane_detail(rng, dur):
    """Мембрана натягивается: скрип с высокими резонаторами + колыхание. Без тона."""
    L = [(_creak(rng, dur, 35.0, 80.0, [320.0, 760.0, 1700.0], q=4.0), 0.0, 0.9),
         (membrane_flap(rng, min(dur, 0.4), 200.0, 1100.0, 20.0, 0.11), 0.02, 0.6),
         (norm(grit(rng, dur, 8, 900.0, 4000.0, 0.002, 0.008, 0.02, dur * 0.8, "decay", 0.1, q=2.2, sweep=-0.4)),
          0.02, 0.3)]
    return mix(dur, *L)


def scuttle(rng, dur):
    """В Улье кто-то шуршит: частые сухие шажки."""
    n = n_of(dur)
    ticks = np.zeros(n)
    t = 0.0
    while t < dur * 0.92:
        g = knock(rng, 0.02, 1100.0, 4200.0, 0.0025)
        place(ticks, g, t, rng.uniform(0.4, 1.0))
        rate = 11.0 + 9.0 * math.sin(math.pi * t / dur)
        t += (1.0 / rate) * (1.0 + 0.25 * rng.standard_normal())
    sk = bp(rng.standard_normal(n), 2000, 7000) * env_bell(n, dur * 0.5, dur * 0.55)
    return norm(norm(ticks) + 0.3 * norm(sk))


# ───────────────────────────── распространение, переваривание, киста ─────────────────────────────

def spread(rng, dur, kind="creep"):
    """Улей распространяется: creep (сухой шорох с медленным входом), pulse (низко-средний толчок),
    swell (набухание и разрыв)."""
    n = n_of(dur)
    if kind == "creep":
        e = env_pts(n, [(0.0, 0.0), (min(0.4, dur * 0.45), 1.0), (dur * 0.7, 0.7), (dur, 0.0)])
        sh = bp(rng.standard_normal(n), 250, 3200) * wander(n, rng, 9.0, 0.2, 1.0) * e
        L = [(norm(sh), 0.0, 1.0),
             (norm(grit(rng, dur, 40, 700.0, 5000.0, 0.001, 0.006, 0.05, dur * 0.9, "bell", q=2.0)), 0.0, 0.6),
             (_creak(rng, dur, 12.0, 30.0, [200.0, 460.0, 1000.0]), 0.05, 0.4),
             (thud(rng, 0.2, 140.0, 600.0, 0.03, 0.004), dur * 0.55, 0.3)]
        return mix(dur, *L)
    if kind == "pulse":
        L = []
        m = n_of(0.12)
        for t0, g in ((0.0, 1.0), (dur * 0.45, 0.75)):
            L.append((thud(rng, min(0.4, dur * 0.5), 110.0, 480.0, 0.06, 0.006), t0, 0.9 * g))
            L.append((membrane_flap(rng, min(0.5, dur * 0.5), 180.0, 900.0, 24.0, 0.12), t0 + 0.01, 0.7 * g))
            L.append((norm(bp(rng.standard_normal(m), 500, 2400) * env_exp(m, 0.025, 0.002)), t0, 0.5 * g))
        return reverb(mix(dur, *L), rng, rt=0.2, wet=0.15, lp_fc=4500.0)
    tp = min(0.32, dur * 0.35)
    e = env_pts(n, [(0.0, 0.0), (tp, 1.0), (dur * 0.8, 0.85), (dur * 0.88, 0.3), (dur, 0.0)])
    sw = bp(colored(n, rng, 1.0), 180, 900) * e
    d = dur * 0.82
    cr = friction(rng, d, 20.0, 90.0, [260.0, 600.0, 1300.0], q=3.0, jitter=0.6, noise=0.6)
    cr = norm(cr) * env_pts(n_of(d), [(0.0, 0.0), (d * 0.6, 1.0), (d, 0.0)])
    L = [(norm(sw), 0.0, 0.8), (cr, 0.0, 0.6),
         (burst(rng, 200.0, 110.0, 0.045), dur * 0.82, 0.9),
         (norm(spatter(rng, dur * 0.2, 12, 0.0, dur * 0.15, 0.05)), dur * 0.82, 0.5),
         (norm(knocks(rng, dur * 0.2, 4, "chitin", 0.8, 1.8)), dur * 0.84, 0.4)]
    return mix(dur, *L)


def digestor_churn(rng, dur):
    """Перевариватель сокращается: непрерывное вязкое трение, три мышечных сокращения, треск. Без бульканья."""
    n = n_of(dur)
    L = []
    bed = bp(colored(n, rng, 2.0), 150, 800) * wander(n, rng, 2.0, 0.4, 1.0)
    bed = bed * env_pts(n, [(0.0, 0.0), (0.06, 1.0), (dur - 0.1, 1.0), (dur, 0.0)])
    L.append((norm(bed), 0.0, 0.45))
    fr0 = friction(rng, dur, 8.0, 20.0, [190.0, 430.0, 900.0], q=3.0, jitter=0.8, noise=0.6)
    fr0 = norm(fr0) * env_pts(n, [(0.0, 0.0), (0.08, 1.0), (dur - 0.1, 1.0), (dur, 0.0)])
    L.append((fr0, 0.0, 0.55))
    for k in range(3):
        t0 = 0.04 + k * dur / 3.0 + rng.uniform(0.0, 0.06)
        d = min(0.6, dur - t0 - 0.02)
        L.append((thud(rng, min(0.4, d), 100.0, 420.0, 0.07, 0.012), t0, 0.7))
        fr = friction(rng, d, 30.0, 75.0, [180.0, 420.0, 900.0], q=3.0, jitter=0.7, noise=0.7)
        fr = norm(fr) * env_bell(n_of(d), d * 0.45, d * 0.5)
        L.append((fr, t0, 0.7))
        L.append((norm(grit(rng, d, 12, 400.0, 2600.0, 0.002, 0.008, 0.0, d * 0.8, "decay", 0.15, q=2.2)), t0 + 0.03, 0.4))
        for _ in range(3):
            L.append((click_grain(rng, 700, 3200, 0.002, 0.007, 3, 0.8), t0 + rng.uniform(0.02, d * 0.8),
                      rng.uniform(0.2, 0.4)))
    return norm(mix(dur, *L))


def cyst_ambient(rng, dur):
    """Инкубационная киста дышит: низкое дыхание, удары сердца, скрип мембраны."""
    n = n_of(dur)
    e = breath_env(n, dur, 2.0, 0.35, rng)
    br = norm(formants(hp(rng.standard_normal(n), 250.0),
                       [(track(n, [(0.0, 380.0), (dur * 0.45, 560.0), (dur, 340.0)]), 260.0, 1.0),
                        (1000.0, 380.0, 0.5)])) * e
    low = lp(colored(n, rng, 2.0), 160.0) * (0.3 + 0.7 * e)
    th = heart_thump(rng, 96.0, 0.07, 0.3)
    L = [(br, 0.0, 0.8), (norm(low), 0.0, 0.5),
         (th, dur * 0.15, 0.7), (th, dur * 0.15 + 0.28, 0.5), (th, dur * 0.62, 0.6), (th, dur * 0.62 + 0.28, 0.4),
         (membrane_flap(rng, dur * 0.9, 150.0, 800.0, 14.0, dur * 0.4), 0.0, 0.35),
         (_creak(rng, dur * 0.6, 20.0, 45.0, [200.0, 450.0, 900.0]), dur * 0.2, 0.3)]
    return mix(dur, *L)


# ───────────────────────────── стингеры и тон Улья ─────────────────────────────

def stinger(rng, dur, kind="deep"):
    """Звук смены зоны: негармонический кластер с биением + гул + скрежет. Не «синт-пэд»."""
    n = n_of(dur)
    if kind == "deep":          # погружение: нисходящий кластер, удар в глубине
        base, ratios, bend = 98.0, [1.0, 1.059, 1.414, 1.88, 2.37, 3.16, 4.2], [(0.0, 1.10), (dur * 0.5, 1.0), (dur, 0.92)]
        env = [(0.0, 0.0), (0.25, 1.0), (dur * 0.6, 0.7), (dur, 0.0)]
    elif kind == "intensify":   # нарастание: восходящий диссонанс, ускоряющийся треск
        base, ratios, bend = 92.5, [1.0, 1.07, 1.34, 1.79, 2.26, 3.02, 4.05], [(0.0, 0.90), (dur, 1.14)]
        env = [(0.0, 0.0), (dur * 0.7, 1.0), (dur * 0.9, 0.8), (dur, 0.0)]
    else:                       # ослабление: спадающий кластер и выдох
        base, ratios, bend = 98.0, [1.0, 1.12, 1.5, 2.02, 2.7, 3.6], [(0.0, 1.12), (dur, 0.86)]
        env = [(0.0, 0.0), (0.08, 1.0), (dur * 0.5, 0.5), (dur, 0.0)]
    y = np.zeros(n)
    bd = track(n, bend)
    for i, r in enumerate(ratios):
        f = base * r * bd
        am = wander(n, rng, 0.8 + 0.3 * i, 0.35, 1.0)
        w = 1.0 / (1.0 + 0.25 * i)
        y += w * am * (sweep_sine(f) + 0.35 * sweep_sine(2.0 * f) + 0.15 * sweep_sine(3.01 * f))
    y = norm(y) * env_pts(n, env)
    rum = bp(colored(n, rng, 1.0), 120, 900) * wander(n, rng, 3.0, 0.3, 1.0) * env_pts(n, env)
    cr = friction(rng, dur, 14.0, 40.0, [180.0, 400.0, 900.0], q=4.0, jitter=0.6, noise=0.5) * env_pts(n, env)
    L = [(y, 0.0, 1.0), (norm(rum), 0.0, 0.5), (norm(cr), 0.0, 0.5)]
    if kind == "deep":
        L.append((thud(rng, min(dur, 0.6), 80.0, 360.0, 0.12, 0.01), 0.0, 0.5))
    elif kind == "intensify":
        tk = grit(rng, dur, int(30 * dur), 500.0, 3000.0, 0.002, 0.008, 0.0, dur * 0.95, "rise", 0.4, q=2.5)
        L.append((norm(tk) * env_pts(n, env), 0.0, 0.45))
    else:
        L.append((breath(rng, dur, (300.0, 700.0, 1500.0), cycles=1.0, irregular=0.3), 0.0, 0.6))
    return reverb(mix(dur, *L), rng, rt=0.5, wet=0.3, lp_fc=3500.0)


def tonal_stinger(rng, dur):
    """Звучит тон Улья: медленный негармонический кластер с независимыми биениями, воздух, редкие щелчки."""
    n = n_of(dur)
    base = 98.0
    y = np.zeros(n)
    for i, r in enumerate([1.0, 1.06, 1.414, 1.89, 2.52, 3.36, 4.5, 6.0]):
        f = base * r * (1.0 + 0.004 * wander(n, rng, 0.2, -1.0, 1.0))
        am = wander(n, rng, 0.15 + 0.05 * i, 0.25, 1.0)
        a = 0.5 if i == 0 else 1.0 / (1.0 + 0.2 * i)
        y += a * am * (sweep_sine(f) + 0.3 * sweep_sine(2.0 * f))
    y = norm(y) * env_pts(n, [(0.0, 0.0), (0.12, 0.55), (dur * 0.35, 1.0), (dur * 0.65, 0.9), (dur, 0.0)])
    air = bp(colored(n, rng, 1.0), 300, 2400) * wander(n, rng, 0.5, 0.3, 1.0)
    air = air * env_pts(n, [(0.0, 0.0), (0.1, 0.6), (dur * 0.4, 1.0), (dur, 0.0)])
    rum = lp(colored(n, rng, 2.0), 130.0) * wander(n, rng, 0.3, 0.4, 1.0)
    rum = rum * env_pts(n, [(0.0, 0.0), (1.0, 1.0), (dur - 1.0, 1.0), (dur, 0.0)])
    hi = hp(rng.standard_normal(n), 5000.0) * wander(n, rng, 1.0, 0.3, 1.0)
    hi = hi * env_pts(n, [(0.0, 0.0), (0.3, 1.0), (dur - 0.5, 1.0), (dur, 0.0)])
    L = [(y, 0.0, 1.0), (norm(air), 0.0, 0.5), (norm(rum), 0.0, 0.3), (norm(hi), 0.0, 0.06),
         (norm(knocks(rng, dur, int(1.2 * dur), "chitin", 0.8, 1.8)), 0.0, 0.2)]
    for _ in range(2):
        d = rng.uniform(0.8, 1.6)
        L.append((_creak(rng, d, 14.0, 34.0, [150.0, 340.0, 720.0]), rng.uniform(0.5, max(0.6, dur - d - 0.5)), 0.3))
    return norm(mix(dur, *L))


def hive_pulse(rng, dur, v=0):
    """Улей пульсирует: медленные низкие «вздохи» массы — четыре набухания с глухим толчком в вершине. Не петля."""
    n = n_of(dur)
    L = []
    f = 123.0 + 6.0 * v
    rum = bp(colored(n, rng, 1.0), 90.0, 260.0) * wander(n, rng, 0.4, 0.4, 1.0)
    rum = rum * env_pts(n, [(0.0, 0.0), (0.4, 1.0), (dur - 0.6, 1.0), (dur, 0.0)])
    L.append((norm(rum), 0.0, 0.25))
    step = (dur - 1.2) / 4.0
    for i, g in enumerate((0.8, 1.0, 0.9, 0.7)):
        t0 = 0.3 + i * step + rng.uniform(-0.15, 0.15)
        rise = rng.uniform(0.5, 0.8)
        d = min(dur - t0 - 0.05, rise + 1.9)
        m = n_of(d)
        e = env_pts(m, [(0.0, 0.0), (rise, 1.0), (rise + 0.5, 0.45), (d, 0.0)])
        sw = bp(colored(m, rng, 1.0), 140, 620) * e
        part = sum(a * sweep_sine(np.full(m, f * r)) for r, a in ((1.0, 1.0), (1.5, 0.6), (2.02, 0.4)))
        part = part * e * wander(m, rng, 2.0, 0.4, 1.0)
        L.append((norm(sw), t0, 0.9 * g))
        L.append((norm(part), t0, 0.35 * g))
        L.append((thud(rng, 0.5, 110.0, 420.0, 0.10, 0.02), t0 + rise * 0.8, 0.6 * g))
        L.append((_creak(rng, rng.uniform(0.6, 1.2), 12.0, 30.0, [140.0, 320.0, 700.0]), t0 + rise, 0.12 * g))
    return lp(mix(dur, *L), 3000)


# ───────────────────────────── эмбиент (петли 120 с) ─────────────────────────────

BEDS = {
    # drone — опорные частоты (Гц); harm — множители парциалов; tilt — наклон амплитуд (k^-tilt);
    # shape — (центр Гц, ширина в октавах) — «форманта» гула; dr — уровень гула; sub_w — вес парциалов ниже 150 Гц;
    # rum — низкий шум (<120 Гц); body — «тело» Улья: (центр Гц, полоса Гц, глубина блуждания, уровень);
    # air — (полоса «воздуха» Гц, уровень); hi — «иней» выше 6 кГц; ev — события; rate — событий в секунду;
    # ev_lvl — пиковый уровень событий (относительно RMS фона)
    "hive_ambient_01": dict(drone=[73.4, 110.0, 146.8], harm=(1.0, 2.03, 2.97, 4.21), dr=0.55, sub_w=0.8, rum=0.45,
                            body=(600.0, 380.0, 0.35, 0.60), air=(1200, 3200, 0.16), hi=0.06,
                            ev=("creak", "groan", "rustle"), rate=0.05, ev_lvl=1.3),
    "hive_ambient_02": dict(drone=[69.3, 103.8, 138.6], harm=(1.0, 2.03, 2.97, 4.21), dr=0.60, sub_w=0.8, rum=0.42,
                            body=(520.0, 340.0, 0.35, 0.60), air=(1100, 3000, 0.15), hi=0.06,
                            ev=("groan", "settle", "rustle"), rate=0.05, ev_lvl=1.3),
    "hive_ambient_03": dict(drone=[77.8, 116.5, 155.6], harm=(1.0, 2.03, 2.97, 4.21), dr=0.50, sub_w=1.0, rum=0.50,
                            body=(680.0, 420.0, 0.35, 0.60), air=(1300, 3400, 0.14), hi=0.05,
                            ev=("creak", "scuttle", "groan"), rate=0.05, ev_lvl=1.3),
    "hive_ambient_close_01": dict(drone=[82.4, 123.5, 164.8], harm=(1.0, 2.03, 2.97, 4.21), dr=0.50, sub_w=1.0, rum=0.40,
                                  body=(760.0, 480.0, 0.40, 0.60), air=(1400, 4200, 0.18), hi=0.08,
                                  ev=("creak", "rustle", "snap", "scuttle"), rate=0.10, ev_lvl=1.6),
    "hive_ambient_close_02": dict(drone=[87.3, 130.8, 174.6], harm=(1.0, 2.03, 2.97, 4.21), dr=0.50, sub_w=1.0, rum=0.40,
                                  body=(840.0, 520.0, 0.40, 0.60), air=(1500, 4500, 0.20), hi=0.10,
                                  ev=("rustle", "snap", "scuttle", "creak"), rate=0.10, ev_lvl=1.6),
    "amb_core": dict(drone=[55.0, 82.4, 110.0], harm=tuple(range(1, 15)), tilt=0.55, shape=(700.0, 1.2), dr=0.85,
                     sub_w=0.9, rum=0.20, body=(620.0, 300.0, 0.25, 0.45), air=(1500, 5000, 0.35), hi=0.0,
                     ev=("pulse", "groan", "settle"), rate=0.06, ev_lvl=1.0),
    "amb_deep": dict(drone=[49.0, 73.4, 98.0], harm=(1.0, 2.03, 2.97, 4.21, 5.4), dr=0.45, sub_w=0.5, rum=0.30,
                     body=(520.0, 300.0, 0.30, 0.70), air=(900, 2400, 0.22), hi=0.0,
                     ev=("groan", "groan", "settle"), rate=0.05, ev_lvl=1.2),
    "amb_surface": dict(drone=[196.0, 293.7, 392.0], harm=(1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0), tilt=0.3, shape=(1600.0, 1.0), dr=0.75,
                        sub_w=0.3, rum=0.10, body=(1700.0, 900.0, 0.30, 0.70), air=(2500, 7000, 0.12), hi=0.03,
                        ev=("creak", "rustle", "snap"), rate=0.05, ev_lvl=1.0),
    "amb_threshold": dict(drone=[65.4, 98.0, 130.8], harm=(1.0, 2.03, 2.97, 4.21), dr=0.40, sub_w=0.6, rum=0.35,
                          body=(700.0, 600.0, 0.45, 0.65), air=(1200, 5000, 0.45), hi=0.08,
                          ev=("creak", "groan", "scuttle", "settle"), rate=0.07, ev_lvl=1.3),
}


def _bed_event(rng, kind):
    """Одно далёкое событие для эмбиента (всё сухое, без пузырей и голосов)."""
    if kind == "creak":
        d = rng.uniform(0.8, 1.8)
        y = _creak(rng, d, rng.uniform(16, 30), rng.uniform(45, 80),
                   [rng.uniform(200, 330), rng.uniform(450, 700), rng.uniform(900, 1400)])
        return lp(y, 2600.0)
    if kind == "groan":          # конструкция стонет: редкие срывы через низко-средние резонаторы
        d = rng.uniform(1.4, 2.8)
        n = n_of(d)
        y = friction(rng, d, rng.uniform(7, 11), rng.uniform(13, 20),
                     [rng.uniform(140, 190), rng.uniform(260, 340), rng.uniform(420, 560)], q=5.0, jitter=0.35,
                     noise=0.25, noise_band=(120.0, 600.0))
        return lp(norm(y) * env_bell(n, d * 0.5, d * 0.55), 1200.0)
    if kind == "scuttle":        # кто-то мелкий пробежал
        d = rng.uniform(0.5, 1.2)
        n = n_of(d)
        imp = stick_slip(rng, d, [(0.0, 14.0), (d * 0.5, 26.0), (d, 12.0)], 0.3, 0.6)
        y = body(imp, [900.0, 2000.0, 3400.0], [3.0, 2.5, 2.0], [1.0, 0.8, 0.5]) * env_bell(n, d * 0.5, d * 0.6)
        return lp(norm(y), 3500.0)
    if kind == "settle":         # глухой толчок в глубине
        x = thud(rng, 0.7, rng.uniform(70, 100), rng.uniform(260, 340), 0.14, 0.012)
        m = n_of(0.5)
        b = lp(rng.standard_normal(m), 260.0) * env_exp(m, 0.12, 0.01)
        return norm(mix(0.7, (norm(x), 0.0, 1.0), (norm(b), 0.0, 0.5)))
    if kind == "rustle":         # сухой шорох мембран
        d = rng.uniform(0.5, 1.2)
        return lp(norm(grit(rng, d, int(30 * d), 900.0, 4500.0, 0.001, 0.006, 0.0, d * 0.9, "bell", q=2.0)), 3500.0)
    if kind == "snap":           # ткань лопнула: два-три сухих щелчка
        return norm(crackle(rng, 0.4, int(rng.integers(2, 4)), lambda r: click_grain(r, 700, 3000, 0.003, 0.010, 3, 0.8),
                            tau=0.06))
    if kind == "air":            # ветер в порах
        d = rng.uniform(1.5, 3.0)
        n = n_of(d)
        fc = track(n, [(0.0, rng.uniform(280, 400)), (d * 0.5, rng.uniform(600, 900)), (d, rng.uniform(300, 450))])
        return lp(norm(tv_band(rng.standard_normal(n), fc, 180.0) * env_bell(n, d * 0.5, d * 0.55)), 2500.0)
    # pulse: далёкое сердцебиение
    x = mix(0.9, (heart_thump(rng, 84.0, 0.10, 0.45), 0.0, 1.0), (heart_thump(rng, 100.0, 0.08, 0.4), 0.3, 0.7))
    return lp(x, 1200.0)


def ambient_bed(rng, dur, profile="hive_ambient_01", loop_len=None):
    """Фоновая петля зоны: гул парциалов + «тело» Улья + низкий шум + «воздух» + редкие далёкие события.

    Модуляции периодичны по loop_len, события ставятся по кругу — петля бесшовна; хвост длиной
    loop (4 с) вмешивается в начало (см. core.loop_xfade).
    """
    P = BEDS[profile]
    L0 = loop_len or dur
    n = n_of(dur)
    T = float(L0)                      # период петли, с
    nl = n_of(L0)
    # 1) гул: негармонические парциалы с независимой медленной модуляцией (частоты кратны 1/T)
    dr = np.zeros(n)
    if P["dr"] > 0:
        tilt = P.get("tilt", 0.8)
        shape = P.get("shape")
        for i, f0 in enumerate(P["drone"]):
            am = wander_loop(n, rng, nl, 0.02, 0.3, 0.25, 1.0)
            for k in P["harm"]:
                fk = round(f0 * k * T) / T
                if fk > 9000.0:
                    continue
                wk = k ** -tilt
                if shape:
                    wk /= 1.0 + (math.log2(fk / shape[0]) / shape[1]) ** 2
                if fk < 150.0:
                    wk *= P["sub_w"]
                dr += (wk / (1.0 + 0.5 * i)) * am * sweep_sine(np.full(n, fk))
        dr = _rn(dr)
    # 2) «тело» Улья: шум через блуждающий резонатор
    fc0, bw, depth, lvl = P["body"]
    fc = fc0 * (1.0 + depth * wander_loop(n, rng, nl, 0.02, 0.15, -1.0, 1.0))
    bd = _rn(tv_band(colored(n, rng, 1.0), fc, bw) * wander_loop(n, rng, nl, 0.03, 0.5, 0.3, 1.0))
    # 3) низ, воздух, «иней»
    rum = _rn(lp(colored(n, rng, 2.0), 120.0) * wander_loop(n, rng, nl, 0.03, 0.5, 0.3, 1.0))
    a0, a1, al = P["air"]
    air = _rn(bp(colored(n, rng, 1.0), a0, a1) * wander_loop(n, rng, nl, 0.03, 0.45, 0.3, 1.0))
    hi = _rn(hp(rng.standard_normal(n), 6000.0) * wander_loop(n, rng, nl, 0.05, 1.5, 0.3, 1.0)) if P["hi"] > 0 else 0.0
    # 4) редкие далёкие события: круговая расстановка с периодом L0, хвост — продолжение начала
    ev = np.zeros(nl)
    cnt = int(P["rate"] * T)
    for tm in np.sort(rng.uniform(0.0, T, cnt)):
        kind = P["ev"][int(rng.integers(0, len(P["ev"])))]
        place_circ(ev, _bed_event(rng, kind), float(tm), rng.uniform(0.4, 1.0))
    if n > nl:
        ev = np.concatenate([ev, ev[:n - nl]])
    else:
        ev = ev[:n]
    ev = reverb(ev, rng, rt=1.8, wet=0.5, lp_fc=2500.0, pre=0.02)
    return dr * P["dr"] + rum * P["rum"] + bd * lvl + air * al + hi * P["hi"] + norm(ev) * P["ev_lvl"]


# ───────────────────────────── галлюцинации и прочее ─────────────────────────────

def whisper(rng, dur):
    """Фантом шепчет: шум через форманты с нерегулярной «слоговой» ритмикой, сибилянтами и низким дыханием."""
    n = n_of(dur)
    k = int(4 + dur * 1.2)
    seg = dur / k
    y = np.zeros(n)
    V = vowels()
    keys = sorted(V)
    for i in range(k):
        d = seg * rng.uniform(0.55, 0.95)
        f = V[keys[int(rng.integers(0, len(keys)))]]
        sc = rng.uniform(0.82, 1.05)
        m = n_of(d)
        tr = [(f[0] * sc, 170.0, 1.0), (f[1] * sc, 250.0, 0.9), (f[2] * sc, 360.0, 0.6), (4600.0, 900.0, 0.15)]
        s = formants(hp(rng.standard_normal(m), 450.0), tr) * wander(m, rng, 11.0, 0.4, 1.0)
        s = s * env_pts(m, [(0.0, 0.0), (d * 0.2, 1.0), (d * 0.65, 0.7), (d, 0.0)])
        place(y, s, i * seg + rng.uniform(0.0, seg * 0.15), rng.uniform(0.5, 1.0))
        if rng.uniform() < 0.5:
            m2 = n_of(0.07)
            sib = bp(rng.standard_normal(m2), 4500, 9500) * env_bell(m2, 0.035, 0.035)
            place(y, sib, i * seg + seg * 0.8, 0.25)
    br = breath(rng, dur, (300.0, 700.0, 1500.0), cycles=2.0, irregular=0.4)
    return norm(norm(y) + 0.35 * norm(br))


def phantom_footsteps(rng, dur):
    """Призрачные шаги: пять шагов по сухому вдалеке."""
    L = []
    t = 0.012
    while t < dur - 0.5:
        st = slap(rng, 0.2, 150.0, 600.0, 0.03)
        th = thump(130.0, 88.0, 0.03, 0.05, 0.2, attack=0.004, h2=0.4)
        gr = norm(grit(rng, 0.15, 6, 500.0, 2500.0, 0.002, 0.008, 0.0, 0.1, "decay", 0.04, q=2.0))
        L.append((st, t, 0.8))
        L.append((th, t, 0.4))
        L.append((gr, t + 0.01, 0.3))
        t += rng.uniform(0.38, 0.52)
    x = lp(mix(dur, *L), 1600.0)
    return reverb(x, rng, rt=0.7, wet=0.5, lp_fc=2000.0, pre=0.02)


def phantom_creeper(rng, dur):
    """Фантомный крипер шипит: нарастающее сухое шипение с треском и низким гулом. Без тона."""
    n = n_of(dur)
    e = env_pts(n, [(0.0, 0.0), (dur * 0.55, 0.4), (dur * 0.9, 1.0), (dur, 0.0)])
    w = bp(rng.standard_normal(n), 1800, 8000) * wander(n, rng, 22.0, 0.25, 1.0) * e
    cr = grit(rng, dur, int(36 * dur), 1200.0, 6500.0, 0.001, 0.004, 0.0, dur * 0.95, "rise", 0.4, q=2.5) * e
    rum = lp(rng.standard_normal(n), 220) * e
    return norm(norm(w) + 0.5 * norm(cr) + 0.3 * norm(rum))


def flamethrower(rng, dur):
    """Огнемёт (резерв): «фух» + рёв пламени с треском."""
    n = n_of(dur)
    t = np.arange(n) / SR
    flut = 0.6 + 0.4 * np.sin(TAU * 17.0 * t + 2.0 * np.sin(TAU * 3.1 * t))
    roar = norm(bp(colored(n, rng, 1.0), 160, 1500) * flut * env_pts(n, [(0.0, 0.0), (0.04, 1.0), (dur * 0.7, 0.8), (dur, 0.0)]))
    w = norm(whoosh(rng, dur, [(0.0, 600.0), (0.12, 2600.0), (dur, 1200.0)], 1500.0)
             * env_pts(n, [(0.0, 0.0), (0.03, 1.0), (0.3, 0.4), (dur, 0.0)]))
    cr = norm(crackle(rng, dur, int(30 * dur), lambda r: click_grain(r, 1500, 7000, 0.0008, 0.003, 2, 0.8, hp_fc=2500)))
    th = thump(120.0, 75.0, 0.05, 0.10, min(dur, 0.4), attack=0.01, h2=0.4)
    return norm(mix(dur, (roar, 0.0, 1.0), (w, 0.0, 0.6), (cr, 0.0, 0.3), (th, 0.0, 0.3)))
