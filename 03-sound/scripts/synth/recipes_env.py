# -*- coding: utf-8 -*-
"""Среда: детали атмосферы, распространение Улья, стингеры, эмбиент, галлюцинации."""
import math

import numpy as np

from .core import (SR, TAU, body, bp, bubbles, click_grain, colored, crackle, env_bell, env_exp, env_pts,
                   formants, hp, lp, mix, n_of, norm, place, reverb, softclip, stick_slip, sweep_sine, thump,
                   track, tv_band, whoosh)
from .recipes_mat import heart_thump, impact, membrane_wobble, pop, squelch, wet_slap
from .recipes_voice import vowel_track, voice


# ───────────────────────────── детали атмосферы ─────────────────────────────

def creak(rng, dur, f_lo=280.0, f_hi=1100.0, r0=28.0, r1=85.0, r2=35.0):
    """Органический скрип: stick-slip через резонаторы."""
    n = n_of(dur)
    imp = stick_slip(rng, dur, [(0.0, r0), (dur * 0.45, r1), (dur, r2)], jitter=0.18, amp_jit=0.5)
    y = body(imp, [f_lo, math.sqrt(f_lo * f_hi), f_hi], [9, 7, 5], [1.0, 0.7, 0.4])
    return norm(y) * env_pts(n, [(0.0, 0.0), (0.05, 1.0), (dur * 0.8, 0.8), (dur, 0.0)])


def bubbles_detail(rng, dur):
    """В Улье поднимаются пузыри."""
    n = n_of(dur)
    b = bubbles(rng, dur, 26, 260, 2600, 0.0, dur * 0.85, "decay", 0.25, visc=1.0, f_tilt=0.3)
    g = lp(rng.standard_normal(n), 500) * env_bell(n, dur * 0.4, dur * 0.45)
    return norm(norm(b) + 0.15 * norm(g))


def flow(rng, dur):
    """Жидкость течёт внутри Улья: журчание + струя пузырьков."""
    n = n_of(dur)
    t = np.arange(n) / SR
    g = bp(colored(n, rng, 1.0), 300, 2400) * (0.55 + 0.45 * np.sin(TAU * (7.0 + 3.0 * np.sin(TAU * 1.3 * t)) * t))
    g = g * env_pts(n, [(0.0, 0.0), (0.04, 1.0), (dur * 0.8, 0.9), (dur, 0.0)])
    b = bubbles(rng, dur, int(18 * dur) + 4, 350, 1900, 0.0, dur * 0.9, "flat", visc=1.3)
    return norm(0.6 * norm(g) + 0.8 * norm(b))


def membrane_detail(rng, dur):
    """Мембрана натягивается: тон с вибрато + резиновый скрип."""
    n = n_of(dur)
    t = np.arange(n) / SR
    f = track(n, [(0.0, 150.0), (dur * 0.7, 240.0), (dur, 190.0)])
    wob = (sweep_sine(f * (1.0 + 0.08 * np.sin(TAU * 13.0 * t)))
           + 0.5 * sweep_sine(2.0 * f * (1.0 + 0.08 * np.sin(TAU * 13.0 * t)))) * env_bell(n, dur * 0.55, dur * 0.6)
    imp = stick_slip(rng, dur, [(0.0, 40.0), (dur * 0.7, 75.0), (dur, 30.0)], 0.2, 0.5)
    cr = norm(body(imp, [520, 1250], [7, 6], [1.0, 0.6])) * env_bell(n, dur * 0.5, dur * 0.5)
    return norm(norm(wob) + 0.6 * cr)


def scuttle(rng, dur):
    """В Улье кто-то шуршит: частые хитиновые шажки."""
    n = n_of(dur)
    ticks = np.zeros(n)
    t = 0.0
    while t < dur * 0.92:
        g = impact(rng, "chitin", 0.03, scale=rng.uniform(2.2, 3.4), hardness=4.0)
        place(ticks, g, t, rng.uniform(0.4, 1.0))
        rate = 22.0 + 14.0 * math.sin(math.pi * t / dur)
        t += (1.0 / rate) * (1.0 + 0.2 * rng.standard_normal())
    sk = bp(rng.standard_normal(n), 3000, 8000) * env_bell(n, dur * 0.5, dur * 0.55)
    return norm(norm(ticks) + 0.2 * norm(sk))


# ───────────────────────────── распространение, переваривание, киста ─────────────────────────────

def spread(rng, dur, kind="creep"):
    """Улей распространяется: creep / pulse / swell."""
    n = n_of(dur)
    if kind == "creep":
        cr = body(stick_slip(rng, dur, [(0.0, 18.0), (dur * 0.6, 45.0), (dur, 22.0)], 0.3, 0.6),
                  [320, 780, 1500], [5, 5, 4], [1.0, 0.7, 0.4])
        cr = norm(cr) * env_bell(n, dur * 0.5, dur * 0.55)
        b = bubbles(rng, dur, 22, 250, 1600, 0.0, dur * 0.9, "rise", 0.3, visc=2.2)
        sw = lp(rng.standard_normal(n), 260) * env_bell(n, dur * 0.5, dur * 0.55)
        return norm(cr + 0.8 * norm(b) + 0.4 * norm(sw))
    if kind == "pulse":
        L = [(heart_thump(rng, 88.0, 0.09, min(dur, 0.4)), 0.0, 1.0),
             (membrane_wobble(rng, min(dur, 0.6), 160.0, 0.25, 13.0, 0.16), 0.01, 0.6),
             (norm(bubbles(rng, dur, 14, 280, 1500, 0.03, dur * 0.8, "decay", 0.15, visc=2.4)), 0.03, 0.5)]
        return mix(dur, *L)
    f = track(n, [(0.0, 120.0), (dur * 0.8, 250.0), (dur, 270.0)])
    tone = (sweep_sine(f) + 0.5 * sweep_sine(2.0 * f) + 0.25 * sweep_sine(3.0 * f))
    tone = tone * env_pts(n, [(0.0, 0.0), (dur * 0.75, 1.0), (dur * 0.85, 0.4), (dur, 0.0)])
    d = dur * 0.8
    cr = body(stick_slip(rng, d, [(0.0, 25.0), (d, 80.0)], 0.2, 0.5), [500, 1300, 2400], [6, 5, 4], [1.0, 0.7, 0.4])
    cr = norm(cr) * env_pts(n_of(d), [(0.0, 0.0), (d * 0.6, 1.0), (d, 0.0)])
    L = [(norm(tone), 0.0, 0.7), (cr, 0.0, 0.5), (pop(rng, 260.0, 720.0, 0.04), dur * 0.8, 0.9),
         (norm(bubbles(rng, dur * 0.3, 12, 400, 2400, 0.0, dur * 0.25, "decay", 0.07, visc=1.8)), dur * 0.8, 0.5)]
    return mix(dur, *L)


def digestor_churn(rng, dur):
    """Перевариватель урчит: три «сокращения» с низким бульканьем."""
    n = n_of(dur)
    t = np.arange(n) / SR
    L = []
    for k in range(3):
        t0 = 0.04 + k * dur / 3.0 + rng.uniform(0.0, 0.06)
        L.append((norm(bubbles(rng, 0.6, 16, 140, 560, 0.0, 0.5, "decay", 0.16, visc=1.6, f_tilt=1.0)), t0, 0.9))
        L.append((norm(bubbles(rng, 0.4, 10, 400, 1500, 0.03, 0.3, "decay", 0.08, visc=1.8)), t0 + 0.04, 0.5))
        L.append((thump(110.0, 78.0, 0.06, 0.12, 0.5, attack=0.03, h2=0.4), t0, 0.3))
    gr = lp(colored(n, rng, 2.0), 260) * (0.6 + 0.4 * np.sin(TAU * 0.9 * t))
    gr = gr * env_pts(n, [(0.0, 0.0), (0.1, 1.0), (dur - 0.1, 1.0), (dur, 0.0)])
    return norm(mix(dur, *L) + 0.35 * norm(gr))


def cyst_ambient(rng, dur):
    """Инкубационная киста дышит: дыхание + два удара сердца + колыхание + пузырьки."""
    n = n_of(dur)
    br = formants(hp(rng.standard_normal(n), 300.0),
                  [(track(n, [(0.0, 420.0), (dur * 0.45, 620.0), (dur, 380.0)]), 200.0, 1.0), (1100.0, 300.0, 0.5)])
    br = br * env_pts(n, [(0.0, 0.0), (dur * 0.4, 1.0), (dur * 0.5, 0.2), (dur * 0.65, 0.7), (dur, 0.0)])
    th = heart_thump(rng, 96.0, 0.07, 0.3)
    wob = membrane_wobble(rng, dur * 0.9, 140.0, 0.12, 6.0, dur * 0.4)
    g = bubbles(rng, dur, int(14 * dur), 250, 1300, 0.0, dur * 0.95, "flat", visc=2.4)
    return norm(mix(dur, (norm(br), 0.0, 0.8), (th, dur * 0.15, 0.6), (th, dur * 0.15 + 0.28, 0.4),
                    (wob, 0.0, 0.5), (norm(g), 0.0, 0.4)))


# ───────────────────────────── стингеры и тон Улья ─────────────────────────────

def stinger(rng, dur, kind="deep"):
    """Звук смены зоны: тональный кластер + скрип мембраны + влажный хвост."""
    n = n_of(dur)
    t = np.arange(n) / SR
    if kind == "deep":          # погружение: нисходящий минорный кластер
        base, ratios = 110.0, [1.0, 1.06, 1.5, 2.0, 2.52]
        bend = track(n, [(0.0, 1.12), (dur * 0.5, 1.0), (dur, 0.94)])
        env = [(0.0, 0.0), (0.25, 1.0), (dur * 0.6, 0.7), (dur, 0.0)]
    elif kind == "intensify":   # нарастание: восходящий диссонанс с тремоло
        base, ratios = 147.0, [1.0, 1.07, 1.41, 2.12, 2.83]
        bend = track(n, [(0.0, 0.9), (dur, 1.18)])
        env = [(0.0, 0.0), (dur * 0.7, 1.0), (dur * 0.9, 0.8), (dur, 0.0)]
    else:                       # ослабление: спадающее разрешение
        base, ratios = 131.0, [1.0, 1.5, 2.0, 2.52, 3.0]
        bend = track(n, [(0.0, 1.15), (dur, 0.85)])
        env = [(0.0, 0.0), (0.08, 1.0), (dur * 0.5, 0.5), (dur, 0.0)]
    y = np.zeros(n)
    for i, r in enumerate(ratios):
        f = base * r * bend * (1.0 + 0.004 * np.sin(TAU * (0.7 + 0.3 * i) * t + i))
        w = 1.0 / (1.0 + 0.25 * i)
        if kind == "deep" and i < 2:
            w *= 0.45        # два нижних тона (110 и 117 Гц) приглушены: биение остаётся, инфраниз — нет
        y += w * (sweep_sine(f) + 0.3 * sweep_sine(2.0 * f))
    y = y * env_pts(n, env)
    if kind == "intensify":
        y = y * (1.0 + 0.3 * np.sin(TAU * 9.0 * t))
    cr = body(stick_slip(rng, dur, [(0.0, 20.0), (dur, 55.0)], 0.25, 0.5), [420, 950, 1700], [6, 5, 4], [1.0, 0.7, 0.4])
    cr = norm(cr) * env_pts(n, env)
    gr = bp(rng.standard_normal(n), 400, 3000) * (0.55 + 0.45 * np.sin(TAU * 31.0 * t + rng.uniform(0, TAU)))
    gr = norm(gr) * env_pts(n, env)
    L = [(norm(y), 0.0, 1.0), (cr, 0.0, 0.55), (gr, 0.0, 0.5),
         (norm(bubbles(rng, dur, int(14 * dur), 250, 1500, 0.0, dur * 0.9, "flat", visc=2.2)), 0.0, 0.4)]
    if kind == "deep":
        L.append((heart_thump(rng, 80.0, 0.12, 0.5), 0.0, 0.3))
        sub = sweep_sine(track(n, [(0.0, 62.0), (dur, 44.0)])) * env_pts(n, env)
        L.append((norm(sub), 0.0, 0.22))
    return reverb(mix(dur, *L), rng, rt=0.5, wet=0.3, lp_fc=3500.0)


def tonal_stinger(rng, dur):
    """Звучит тон Улья: медленный кластер с биением."""
    n = n_of(dur)
    t = np.arange(n) / SR
    base = 73.4
    y = np.zeros(n)
    for i, r in enumerate([1.0, 1.498, 2.0, 2.119, 2.997, 4.0]):
        f = base * r * (1.0 + 0.003 * np.sin(TAU * (0.11 + 0.07 * i) * t + i * 1.3))
        a = 0.35 if i == 0 else 1.0 / (1.0 + 0.2 * i)     # основной тон (73 Гц) приглушён
        if i >= 2:
            a *= 0.6                                     # верхние тоны тише: меньше «коробки» 150–400 Гц
        y += a * (sweep_sine(f) + 0.25 * sweep_sine(2.0 * f))
    y = y * env_pts(n, [(0.0, 0.0), (0.12, 0.55), (dur * 0.35, 1.0), (dur * 0.65, 0.9), (dur, 0.0)])
    y = y * (0.8 + 0.2 * np.sin(TAU * 22.0 * t))
    air = bp(colored(n, rng, 1.0), 400, 2500) * env_pts(n, [(0.0, 0.0), (0.1, 0.6), (dur * 0.4, 1.0), (dur, 0.0)])
    air = air * (0.7 + 0.3 * np.sin(TAU * 22.0 * t + 1.0))
    g = bubbles(rng, dur, int(5 * dur), 250, 1400, 0.0, dur * 0.95, "flat", visc=2.2)
    return norm(norm(y) + 0.45 * norm(air) + 0.30 * norm(g))


def hive_pulse(rng, dur, v=0, loop_len=None):
    """Улей пульсирует: «тук-тук» каждые loop_len/9 с + гул (петля)."""
    L0 = loop_len or dur
    n = n_of(dur)
    t = np.arange(n) / SR
    beats = 9
    per = L0 / beats
    L = []
    for k in range(beats + 1):
        t0 = k * per + 0.05
        if t0 + 0.9 > dur:
            break
        L.append((heart_thump(rng, 84.0 + 4.0 * v, 0.10, 0.45), t0, 1.0))
        L.append((heart_thump(rng, 100.0 + 4.0 * v, 0.08, 0.4), t0 + 0.3, 0.7))
        L.append((norm(bubbles(rng, 0.6, 8, 240, 1200, 0.05, 0.5, "decay", 0.15, visc=2.4)), t0 + 0.02, 0.4))
    dr = np.zeros(n)
    for i, (ft, a) in enumerate([(73.4, 0.6), (110.0, 0.7), (146.8, 0.6), (220.0, 0.45), (293.7, 0.3)]):
        f = round(ft * L0) / L0
        dr += a * sweep_sine(np.full(n, f) * (1.0 + 0.002 * np.sin(TAU * (0.07 + 0.05 * i) * t + i)))
    dr = dr * (0.7 + 0.3 * np.sin(TAU * round(0.15 * L0) / L0 * t))
    x = mix(dur, *L) + 0.2 * norm(dr)
    return lp(x, 2500)


# ───────────────────────────── эмбиент (петли 120 с) ─────────────────────────────

BEDS = {
    # drone — опорные частоты; air — полоса «воздуха»; ev — события; rate — событий в секунду
    "hive_ambient_01": dict(sub_w=0.50, drone=[73.4, 110.0, 146.8], air=(250, 1800), air_lvl=0.30, breath=0.11, ev=("bubbles", "creak", "groan"), rate=0.09, wet=0.30),
    "hive_ambient_02": dict(sub_w=0.42, drone=[69.3, 103.8, 138.6], air=(200, 1500), air_lvl=0.30, breath=0.13, ev=("bubbles", "groan", "drip"), rate=0.09, wet=0.30),
    "hive_ambient_03": dict(sub_w=1.00, drone=[77.8, 116.5, 155.6], air=(300, 2200), air_lvl=0.30, breath=0.09, ev=("creak", "bubbles", "groan"), rate=0.09, wet=0.30),
    "hive_ambient_close_01": dict(sub_w=1.00, drone=[82.4, 123.5, 164.8], air=(300, 2500), air_lvl=0.22, breath=0.17, ev=("bubbles", "squelch", "creak"), rate=0.20, wet=0.55),
    "hive_ambient_close_02": dict(sub_w=1.00, drone=[87.3, 130.8, 174.6], air=(350, 2800), air_lvl=0.22, breath=0.19, ev=("squelch", "bubbles", "drip"), rate=0.20, wet=0.55),
    "amb_core": dict(sub_w=0.12, drone=[55.0, 82.4, 110.0], air=(200, 1200), air_lvl=0.22, breath=0.08, ev=("pulse", "bubbles", "groan"), rate=0.10, wet=0.35),
    "amb_deep": dict(sub_w=0.20, drone=[49.0, 73.4, 98.0], air=(150, 900), air_lvl=0.28, breath=0.07, ev=("groan", "groan", "bubbles"), rate=0.10, wet=0.30),
    "amb_surface": dict(sub_w=0.12, drone=[98.0, 146.8, 196.0], air=(400, 3500), air_lvl=0.40, breath=0.21, ev=("creak", "bubbles", "drip"), rate=0.06, wet=0.20),
    "amb_threshold": dict(sub_w=0.25, drone=[65.4, 98.0, 130.8], air=(250, 2000), air_lvl=0.32, breath=0.15, ev=("bubbles", "creak", "drip"), rate=0.10, wet=0.30),
}


def _bed_event(rng, kind):
    """Одно далёкое событие для эмбиента."""
    if kind == "bubbles":
        d = rng.uniform(0.6, 1.4)
        return lp(norm(bubbles(rng, d, int(18 * d), 220, 1500, 0.0, d * 0.9, "decay", 0.3, visc=1.8)), 1800.0)
    if kind == "squelch":
        d = rng.uniform(0.4, 0.8)
        x = squelch(rng, d, rng.uniform(1400, 2200), rng.uniform(380, 600), 420.0)
        return lp(x + 0.6 * norm(bubbles(rng, d, int(16 * d), 260, 1500, 0.02, d * 0.8, "decay", 0.15, visc=2.2)), 2600.0)
    if kind == "creak":
        d = rng.uniform(0.7, 1.5)
        return lp(creak(rng, d, rng.uniform(220, 320), rng.uniform(800, 1300), rng.uniform(18, 30), rng.uniform(50, 85), 25.0), 2200.0)
    if kind == "groan":
        d = rng.uniform(1.2, 2.4)
        f = rng.uniform(46.0, 64.0)
        y = voice(rng, d, [(0.0, f), (d * 0.4, f * 1.25), (d, f * 0.8)], "ou", scale=0.85, jitter=0.05, shimmer=0.25,
                  sub=0.5, fry=0.12, breath=0.1, rough=0.35, chest=0.3,
                  amp_pts=[(0.0, 0.0), (d * 0.3, 1.0), (d * 0.7, 0.7), (d, 0.0)])
        return lp(norm(y), 900.0)
    if kind == "drip":
        d = 0.35
        return norm(bubbles(rng, d, 3, 900, 2600, 0.0, 0.2, "decay", 0.08, visc=1.2))
    # pulse: далёкое сердцебиение
    x = mix(0.9, (heart_thump(rng, 84.0, 0.10, 0.45), 0.0, 1.0), (heart_thump(rng, 100.0, 0.08, 0.4), 0.3, 0.7))
    return lp(x, 1200.0)


def ambient_bed(rng, dur, profile="hive_ambient_01", loop_len=None):
    """Фоновая петля зоны: гул + «воздух» + редкие далёкие события.

    Все медленные модуляции кратны 1/dur, поэтому петля бесшовна; хвост
    длиной 4 с вмешивается в начало (см. core.loop_xfade).
    """
    P = BEDS[profile]
    L0 = loop_len or dur
    n = n_of(dur)
    t = np.arange(n) / SR
    # 1. гул: опорные частоты с медленными биениями; верхние гармоники (3–5-я)
    #    дают «хор» в середине, чтобы фон не был одним инфранизом
    dr = np.zeros(n)
    for i, f0 in enumerate(P["drone"]):
        f = round(f0 * L0) / L0
        lfo = 0.6 + 0.4 * np.sin(TAU * round((0.03 + 0.02 * i) * L0) / L0 * t + i * 2.1)
        for k, a in ((1.0, 1.0), (2.0, 0.5), (3.0, 0.33), (4.0, 0.22), (5.0, 0.15)):
            wk = a * P["sub_w"] if k * f < 150.0 else a      # нижние гармоники — по весу профиля
            dr += (1.0 / (1.0 + 0.5 * i)) * lfo * wk * sweep_sine(np.full(n, k * f))
    # 2. «воздух»: полосовой шум с дыханием
    air = bp(colored(n, rng, 1.0), P["air"][0], P["air"][1])
    br = round(P["breath"] * L0) / L0
    air = air * (0.55 + 0.45 * np.sin(TAU * br * t + rng.uniform(0, TAU)))
    air = air * (0.8 + 0.2 * np.sin(TAU * round(br * 0.37 * L0) / L0 * t + 1.0))
    # 3. события
    ev = np.zeros(n)
    cnt = int(P["rate"] * L0)
    times = np.sort(rng.uniform(0.5, dur - 2.5, cnt))
    for tm in times:
        kind = P["ev"][int(rng.integers(0, len(P["ev"])))]
        e = _bed_event(rng, kind)
        place(ev, e, float(tm), rng.uniform(0.25, 0.7))
    ev = reverb(ev, rng, rt=1.8, wet=0.5, lp_fc=2500.0, pre=0.02)
    x = norm(dr) * 0.30 + norm(air) * P["air_lvl"] * 1.3 + norm(ev) * P["wet"] * 1.6
    return x


# ───────────────────────────── галлюцинации и прочее ─────────────────────────────

def whisper(rng, dur):
    """Фантом шепчет: шум через форманты с «слоговой» ритмикой и сибилянтами."""
    n = n_of(dur)
    k = int(5 + dur * 1.5)
    seg = dur / k
    y = np.zeros(n)
    for i in range(k):
        d = seg * rng.uniform(0.7, 0.95)
        ch = "aoeiu"[int(rng.integers(0, 5))] if rng.uniform() > 0.3 else "aeuh"[int(rng.integers(0, 4))]
        tr = vowel_track(d, ch, 1.05)
        m = n_of(d)
        s = formants(hp(rng.standard_normal(m), 500.0), [(tr[0], 160.0, 1.0), (tr[1], 240.0, 0.9), (tr[2], 350.0, 0.6),
                                                         (4500.0, 900.0, 0.15)])
        s = s * env_pts(m, [(0.0, 0.0), (d * 0.15, 1.0), (d * 0.7, 0.7), (d, 0.0)])
        place(y, s, i * seg, rng.uniform(0.6, 1.0))
        if rng.uniform() < 0.6:
            m2 = n_of(0.06)
            sib = bp(rng.standard_normal(m2), 4500, 9500) * env_bell(m2, 0.03, 0.03)
            place(y, sib, i * seg + seg * 0.85, 0.3)
    return norm(y)


def phantom_footsteps(rng, dur):
    """Призрачные шаги: пять шагов по мокрому вдалеке."""
    L = []
    t = 0.012
    while t < dur - 0.5:
        st = wet_slap(rng, 0.3)
        th = thump(130.0, 88.0, 0.03, 0.05, 0.2, attack=0.004, h2=0.4)
        L.append((st, t, 0.8))
        L.append((th, t, 0.4))
        t += rng.uniform(0.38, 0.52)
    x = lp(mix(dur, *L), 1600.0)
    return reverb(x, rng, rt=0.7, wet=0.5, lp_fc=2000.0, pre=0.02)


def phantom_creeper(rng, dur):
    """Фантомный крипер шипит: нарастающее шипение с тоном и пульсацией."""
    n = n_of(dur)
    t = np.arange(n) / SR
    w = tv_band(rng.standard_normal(n), track(n, [(0.0, 1500.0), (dur * 0.8, 5200.0), (dur, 6000.0)]), 2600.0)
    w = norm(w) * env_pts(n, [(0.0, 0.0), (0.08, 0.3), (dur * 0.85, 1.0), (dur, 0.0)])
    f = track(n, [(0.0, 380.0), (dur * 0.85, 1350.0), (dur, 1500.0)])
    tone = (sweep_sine(f) + 0.4 * sweep_sine(2.0 * f)) * env_pts(n, [(0.0, 0.0), (dur * 0.5, 0.4), (dur * 0.9, 1.0), (dur, 0.0)])
    tone = tone * (1.0 + 0.45 * np.sin(TAU * 33.0 * t))
    rum = norm(lp(rng.standard_normal(n), 220) * env_pts(n, [(0.0, 0.0), (dur * 0.5, 1.0), (dur, 0.0)]))
    return norm(w + 0.3 * norm(tone) + 0.25 * rum)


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
