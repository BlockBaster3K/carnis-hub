# -*- coding: utf-8 -*-
"""Среда: детали атмосферы, распространение Улья, стингеры, эмбиент, галлюцинации.

Баланс фона — по референсу зданий Зергов (72 % энергии ниже 150 Гц, 6 % выше 400 Гц, плотный
шум до 10 кГц без пауз, медленные набухания) и по спеце Task01 (широкие дрейфующие полосы,
пустой центр 1–3 кГц, никакого ритма). «Мокрое» здесь — не капли: глотка с булькающей модуляцией
(широкая полоса 250–650 Гц), редкие влажные события с плавной атакой, низкие пузыри в гуще.
"""
import math

import numpy as np

from .core import (SR, TAU, body, bp, click_grain, colored, crackle, env_bell, env_exp, env_pts, formants, friction,
                   grit, hp, knock, lp, mix, n_of, norm, place, place_circ, reverb, rms, softclip, spatter, stick_slip,
                   sweep_sine, thud, thump, track, tv_band, vowels, wander, wander_loop, whoosh)
from .hive import bubbles, chitter, gullet, gurgle_env, low_hit, rumble, swarm, syllables, voice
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
    """Слот detail_bubbles: ткань Улья клокочет — глотка с бульканьем, низкие пузыри, сухие щелчки, скрип."""
    n = n_of(dur)
    e = env_pts(n, [(0.0, 0.0), (0.08, 1.0), (dur * 0.7, 0.7), (dur, 0.0)])
    L = [(gullet(rng, dur, fc=(380.0, 640.0), bw=300.0, rate=(6.0, 14.0), depth=0.85, env=e), 0.0, 0.9),
         (norm(bubbles(rng, dur, int(3 + 3 * dur), 180.0, 700.0, 0.03, 0.09, t1=dur * 0.9)), 0.0, 0.4),
         (norm(grit(rng, dur, 30, 900.0, 5500.0, 0.001, 0.005, 0.0, dur * 0.85, "decay", 0.22, q=2.2)), 0.0, 0.6),
         (norm(knocks(rng, dur, 5, "chitin", 0.8, 1.8)), 0.02, 0.5)]
    for _ in range(2):
        d = rng.uniform(0.15, 0.3)
        L.append((_creak(rng, d, 30.0, 70.0, [300.0, 700.0, 1500.0]), rng.uniform(0.05, max(0.1, dur - d - 0.05)), 0.4))
    L.append((thud(rng, 0.2, 140.0, 600.0, 0.03, 0.004), dur * 0.3, 0.25))
    return reverb(mix(dur, *L), rng, rt=0.2, wet=0.15, lp_fc=5000.0)


def flow(rng, dur):
    """Слот detail_flow: воздух движется в порах Улья — турбулентный шум с бегущей полосой и влажная глотка."""
    n = n_of(dur)
    fc = track(n, [(0.0, 700.0), (dur * 0.4, 2100.0), (dur * 0.75, 1300.0), (dur, 800.0)])
    fc = fc * (1.0 + 0.2 * wander(n, rng, 6.0, -1.0, 1.0))
    a = tv_band(rng.standard_normal(n), fc, 1100.0)
    b = bp(rng.standard_normal(n), 2500, 9000)
    am = wander(n, rng, 14.0, 0.15, 1.0) * wander(n, rng, 2.5, 0.5, 1.0)
    e = env_pts(n, [(0.0, 0.0), (0.09, 1.0), (dur * 0.75, 0.8), (dur, 0.0)])
    y = (norm(a) + 0.5 * norm(b)) * am * e
    g = norm(grit(rng, dur, int(16 * dur), 1200.0, 6000.0, 0.001, 0.005, 0.02, dur * 0.9, "flat", q=2.0))
    th = gullet(rng, dur, fc=(350.0, 600.0), bw=320.0, rate=(5.0, 12.0), depth=0.8, env=e)
    return norm(norm(y) + 0.35 * g + 0.55 * th)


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
    """Улей распространяется: creep (шорох с медленным входом и влажной глоткой), pulse (низко-средний толчок
    с ударом массы), swell (набухание глотки и разрыв)."""
    n = n_of(dur)
    if kind == "creep":
        e = env_pts(n, [(0.0, 0.0), (min(0.4, dur * 0.45), 1.0), (dur * 0.7, 0.7), (dur, 0.0)])
        sh = bp(rng.standard_normal(n), 250, 3200) * wander(n, rng, 9.0, 0.2, 1.0) * e
        L = [(norm(sh), 0.0, 1.0),
             (gullet(rng, dur, fc=(300.0, 520.0), bw=320.0, rate=(5.0, 12.0), depth=0.8, env=e), 0.0, 0.6),
             (rumble(rng, dur, env=e), 0.0, 0.2),
             (norm(grit(rng, dur, 40, 700.0, 5000.0, 0.001, 0.006, 0.05, dur * 0.9, "bell", q=2.0)), 0.0, 0.6),
             (_creak(rng, dur, 12.0, 30.0, [200.0, 460.0, 1000.0]), 0.05, 0.4),
             (thud(rng, 0.2, 140.0, 600.0, 0.03, 0.004), dur * 0.55, 0.3)]
        return mix(dur, *L)
    if kind == "pulse":
        L = [(low_hit(rng, 55.0, min(0.6, dur * 0.8)), 0.0, 0.35)]
        m = n_of(0.12)
        for t0, g in ((0.0, 1.0), (dur * 0.45, 0.75)):
            L.append((thud(rng, min(0.4, dur * 0.5), 110.0, 480.0, 0.06, 0.006), t0, 0.9 * g))
            L.append((membrane_flap(rng, min(0.5, dur * 0.5), 180.0, 900.0, 24.0, 0.12), t0 + 0.01, 0.7 * g))
            L.append((norm(bp(rng.standard_normal(m), 500, 2400) * env_exp(m, 0.025, 0.002)), t0, 0.5 * g))
            dg = min(0.45, dur * 0.5)
            L.append((gullet(rng, dg, fc=(320.0, 560.0), bw=300.0, rate=(8.0, 18.0), depth=0.8,
                             env=env_exp(n_of(dg), 0.12, 0.02)), t0, 0.5 * g))
        return reverb(mix(dur, *L), rng, rt=0.2, wet=0.15, lp_fc=4500.0)
    tp = min(0.32, dur * 0.35)
    e = env_pts(n, [(0.0, 0.0), (tp, 1.0), (dur * 0.8, 0.85), (dur * 0.88, 0.3), (dur, 0.0)])
    sw = bp(colored(n, rng, 1.0), 180, 900) * e
    d = dur * 0.82
    cr = friction(rng, d, 20.0, 90.0, [260.0, 600.0, 1300.0], q=3.0, jitter=0.6, noise=0.6)
    cr = norm(cr) * env_pts(n_of(d), [(0.0, 0.0), (d * 0.6, 1.0), (d, 0.0)])
    L = [(norm(sw), 0.0, 0.8), (cr, 0.0, 0.6),
         (gullet(rng, dur, fc=(280.0, 620.0), bw=340.0, rate=(5.0, 14.0), depth=0.85, env=e), 0.0, 0.7),
         (rumble(rng, dur, env=e), 0.0, 0.2),
         (burst(rng, 200.0, 110.0, 0.045), dur * 0.82, 0.9),
         (norm(spatter(rng, dur * 0.2, 12, 0.0, dur * 0.15, 0.05)), dur * 0.82, 0.5),
         (norm(knocks(rng, dur * 0.2, 4, "chitin", 0.8, 1.8)), dur * 0.84, 0.4)]
    return mix(dur, *L)


def digestor_churn(rng, dur):
    """Перевариватель сокращается: непрерывное вязкое трение, три мышечных сокращения, треск,
    клокотание глотки и низкие пузыри (гидрофон на урчании желудка — Alien: Earth)."""
    n = n_of(dur)
    L = []
    e = env_pts(n, [(0.0, 0.0), (0.06, 1.0), (dur - 0.1, 1.0), (dur, 0.0)])
    bed = bp(colored(n, rng, 2.0), 150, 800) * wander(n, rng, 2.0, 0.4, 1.0)
    bed = bed * e
    L.append((norm(bed), 0.0, 0.45))
    fr0 = friction(rng, dur, 8.0, 20.0, [190.0, 430.0, 900.0], q=3.0, jitter=0.8, noise=0.6)
    fr0 = norm(fr0) * e
    L.append((fr0, 0.0, 0.55))
    L.append((gullet(rng, dur, fc=(260.0, 520.0), bw=300.0, rate=(6.0, 16.0), depth=0.9, env=e), 0.0, 0.6))
    L.append((norm(bubbles(rng, dur, int(4 + 5 * dur), 150.0, 620.0, 0.04, 0.12, t1=dur * 0.95)), 0.0, 0.45))
    L.append((rumble(rng, dur, env=e), 0.0, 0.35))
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
    """Инкубационная киста дышит: низкое дыхание, удары сердца, скрип мембраны, влажная глотка и тихий стон."""
    n = n_of(dur)
    e = breath_env(n, dur, 2.0, 0.35, rng)
    br = norm(formants(hp(rng.standard_normal(n), 250.0),
                       [(track(n, [(0.0, 380.0), (dur * 0.45, 560.0), (dur, 340.0)]), 260.0, 1.0),
                        (1000.0, 380.0, 0.5)])) * e
    low = lp(colored(n, rng, 2.0), 160.0) * (0.3 + 0.7 * e)
    th = heart_thump(rng, 96.0, 0.07, 0.3)
    gul = gullet(rng, dur, fc=(300.0, 560.0), bw=320.0, rate=(5.0, 12.0), depth=0.85, env=0.25 + 0.75 * e)
    moan = syllables(rng, dur, 2, 108.0, (300.0, 700.0, 1500.0), contour="fall", syl=(0.4, 0.8),
                     attack=(0.15, 0.35), t0=0.1, t1=dur - 0.1, gurgle=0.9, gullet_=0.7, wet=1.0, hiss_=0.05,
                     tone=0.5, sub=0.4, jitter=0.3)
    L = [(br, 0.0, 0.8), (norm(low), 0.0, 0.5), (gul, 0.0, 0.5), (norm(moan), 0.0, 0.5),
         (th, dur * 0.15, 0.7), (th, dur * 0.15 + 0.28, 0.5), (th, dur * 0.62, 0.6), (th, dur * 0.62 + 0.28, 0.4),
         (membrane_flap(rng, dur * 0.9, 150.0, 800.0, 14.0, dur * 0.4), 0.0, 0.35),
         (_creak(rng, dur * 0.6, 20.0, 45.0, [200.0, 450.0, 900.0]), dur * 0.2, 0.3)]
    return mix(dur, *L)


# ───────────────────────────── стингеры и тон Улья ─────────────────────────────

def _stinger_core(rng, dur, kind="deep"):
    """Сухой стингер (без реверберации): негармонический кластер с биением + гул тела + глотка +
    скрежет. Не «синт-пэд». Общая основа зональных стингеров (`stinger`) и стингеров стадий
    заражения (`recipes_p6.stage_stinger`)."""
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
    rum = bp(colored(n, rng, 2.0), 35.0, 150.0) * wander(n, rng, 3.0, 0.3, 1.0) * env_pts(n, env)
    cr = friction(rng, dur, 14.0, 40.0, [180.0, 400.0, 900.0], q=4.0, jitter=0.6, noise=0.5) * env_pts(n, env)
    th = gullet(rng, dur, fc=(300.0, 520.0), bw=320.0, rate=(4.0, 10.0), depth=0.75, env=env_pts(n, env))
    L = [(y, 0.0, 1.0), (norm(rum), 0.0, 0.5), (norm(cr), 0.0, 0.5), (th, 0.0, 0.45)]
    if kind == "deep":
        L.append((thud(rng, min(dur, 0.6), 80.0, 360.0, 0.12, 0.01), 0.0, 0.5))
        L.append((low_hit(rng, 52.0, min(0.9, dur * 0.5)), 0.0, 0.45))
    elif kind == "intensify":
        tk = grit(rng, dur, int(30 * dur), 500.0, 3000.0, 0.002, 0.008, 0.0, dur * 0.95, "rise", 0.4, q=2.5)
        L.append((norm(tk) * env_pts(n, env), 0.0, 0.45))
    else:
        L.append((breath(rng, dur, (300.0, 700.0, 1500.0), cycles=1.0, irregular=0.3), 0.0, 0.6))
    return mix(dur, *L)


def stinger(rng, dur, kind="deep"):
    """Звук смены зоны: негармонический кластер с биением + гул тела + глотка + скрежет. Не «синт-пэд».
    Зона — «зал»: реверберация 0,5 с. Тот же сухой стержень без зала — `recipes_p6.stage_stinger`."""
    return reverb(_stinger_core(rng, dur, kind), rng, rt=0.5, wet=0.3, lp_fc=3500.0)


def tonal_stinger(rng, dur):
    """Звучит тон Улья: медленный негармонический кластер с независимыми биениями, гул тела,
    глотка с клокотанием, воздух, редкие щелчки."""
    n = n_of(dur)
    base = 98.0
    y = np.zeros(n)
    for i, r in enumerate([1.0, 1.06, 1.414, 1.89, 2.52, 3.36, 4.5, 6.0]):
        f = base * r * (1.0 + 0.004 * wander(n, rng, 0.2, -1.0, 1.0))
        am = wander(n, rng, 0.15 + 0.05 * i, 0.25, 1.0)
        a = 0.3 if i == 0 else 1.0 / (1.0 + 0.06 * i)
        y += a * am * (sweep_sine(f) + 0.3 * sweep_sine(2.0 * f))
    y = norm(y) * env_pts(n, [(0.0, 0.0), (0.12, 0.55), (dur * 0.35, 1.0), (dur * 0.65, 0.9), (dur, 0.0)])
    air = bp(colored(n, rng, 1.0), 400, 2800) * wander(n, rng, 0.5, 0.3, 1.0)
    air = air * env_pts(n, [(0.0, 0.0), (0.1, 0.6), (dur * 0.4, 1.0), (dur, 0.0)])
    rum = lp(colored(n, rng, 2.0), 130.0) * wander(n, rng, 0.3, 0.4, 1.0)
    rum = rum * env_pts(n, [(0.0, 0.0), (1.0, 1.0), (dur - 1.0, 1.0), (dur, 0.0)])
    hi = hp(rng.standard_normal(n), 5000.0) * wander(n, rng, 1.0, 0.3, 1.0)
    hi = hi * env_pts(n, [(0.0, 0.0), (0.3, 1.0), (dur - 0.5, 1.0), (dur, 0.0)])
    L = [(y, 0.0, 1.0), (norm(air), 0.0, 0.6), (norm(rum), 0.0, 0.22), (norm(hi), 0.0, 0.10),
         (gullet(rng, dur, fc=(300.0, 560.0), bw=340.0, rate=(3.0, 8.0), depth=0.7,
                 env=env_pts(n, [(0.0, 0.0), (0.12, 0.55), (dur * 0.35, 1.0), (dur * 0.65, 0.9), (dur, 0.0)])), 0.0, 0.55),
         (norm(knocks(rng, dur, int(1.2 * dur), "chitin", 0.8, 1.8)), 0.0, 0.2)]
    for _ in range(2):
        d = rng.uniform(0.8, 1.6)
        L.append((_creak(rng, d, 14.0, 34.0, [150.0, 340.0, 720.0]), rng.uniform(0.5, max(0.6, dur - d - 0.5)), 0.3))
    return norm(mix(dur, *L))


def hive_pulse(rng, dur, v=0):
    """Улей набирает воздух: вдох (полоса уезжает вверх) → горло (стон без рыка) → выдох (темнеет) → хвост.

    По спеке Task01 (вдох 3,4 с → горло 2,3 с → выдох 3,5 с → хвост 4,2 с; суб-толчок давления на пике
    вдоха; горло — 168 Гц с изгибом вниз) и по референсу зданий Зергов (медленная атака, 70 % энергии
    ниже 150 Гц, плотный шум без пауз). v=1 — «задержка» (пауза 1,2 с перед выдохом), v=2 — «обрыв»
    (выдох не завершается). Не петля.
    """
    n = n_of(dur)
    s = dur / 13.4
    t_in, t_th = 3.4 * s, 5.7 * s
    t_ex0 = t_th + (1.2 * s if v == 1 else 0.0)          # «задержка»: пауза перед выдохом
    t_ex1 = min(dur - 0.6 * s, t_ex0 + 3.5 * s)
    e_in = env_pts(n, [(0.0, 0.0), (t_in * 0.85, 1.0), (t_in, 0.7), (t_th, 0.0), (dur, 0.0)])
    e_th = env_pts(n, [(0.0, 0.0), (t_in * 0.8, 0.0), (t_in + 0.5 * s, 1.0), (t_th - 0.2 * s, 0.8),
                       (t_th + 0.4 * s, 0.0), (dur, 0.0)])
    if v == 2:      # «обрыв»: выдох не завершается
        e_ex = env_pts(n, [(0.0, 0.0), (t_ex0 - 0.2 * s, 0.0), (t_ex0 + 1.0 * s, 1.0), (t_ex1 - 1.6 * s, 0.75),
                           (t_ex1 - 1.2 * s, 0.0), (dur, 0.0)])
    else:
        e_ex = env_pts(n, [(0.0, 0.0), (t_ex0 - 0.2 * s, 0.0), (t_ex0 + 1.0 * s, 1.0), (t_ex1, 0.5), (dur, 0.0)])
    L = []
    # 1) низ: гул 28–100 Гц с набуханием + суб-толчок давления на пике вдоха
    sw = np.clip(0.3 + 0.7 * np.maximum(e_in, e_ex), 0.0, 1.0)
    low = hp(bp(colored(n, rng, 2.0), 45.0, 130.0), 40.0) * sw * wander(n, rng, 0.4, 0.5, 1.0)
    L.append((norm(low), 0.0, 0.7))
    L.append((thump(60.0, 46.0, 0.2, 0.7, min(dur, 2.2 * s), attack=0.25 * s, h2=0.3), t_in * 0.85 - 0.25 * s, 0.55))
    # 2) вдох: полоса 200→600 Гц, верх «открывается» к концу
    m = n_of(t_th)
    inh = tv_band(rng.standard_normal(m), track(m, [(0.0, 200.0), (t_th * 0.9, 600.0), (t_th, 640.0)]), 260.0)
    L.append((norm(inh * e_in[:m]), 0.0, 0.55))
    op = bp(rng.standard_normal(n), 1400.0, 8000.0) * e_in * track(n, [(0.0, 0.3), (t_in, 1.0), (t_th, 0.5), (dur, 0.3)])
    L.append((norm(op), 0.0, 0.22))
    # 3) горло: стон 168 Гц с изгибом вниз, без рыка
    t0 = t_in * 0.8
    dth = t_th + 0.4 * s - t0
    e = env_pts(n_of(dth), [(0.0, 0.0), (dth * 0.3, 1.0), (dth * 0.75, 0.8), (dth, 0.0)])
    moan = voice(rng, dth, 168.0, (340.0, 760.0, 1500.0), env=e, bw=(260.0, 380.0, 560.0), gains=(1.0, 0.6, 0.35),
                 f0_pts=[(0.0, 190.0), (dth * 0.5, 168.0), (dth, 150.0)], jitter=0.3, drop=0.1, drift=0.03,
                 breath_=0.5, tone=0.7, sub=0.5, gurgle=0.5, gullet_=0.4, wet=1.0, hiss_=0.04, drive=1.3)
    L.append((moan, t0, 0.5))
    # 4) выдох: полоса 600→250 Гц темнеет, клокотание
    i0 = n_of(t_ex0)
    dex = max(0.5, dur - t_ex0)
    mex = n_of(dex)
    exh = tv_band(rng.standard_normal(mex), track(mex, [(0.0, 600.0), (dex, 250.0)]), 300.0)
    exh = exh * (0.4 + 0.6 * gurgle_env(mex, rng, (3.0, 9.0), 0.7))
    seg = e_ex[i0:i0 + mex]
    if len(seg) < mex:
        seg = np.concatenate([seg, np.zeros(mex - len(seg))])
    L.append((norm(exh * seg), t_ex0, 0.55))
    dk = bp(rng.standard_normal(n), 700.0, 3000.0) * e_ex * track(n, [(0.0, 1.0), (t_ex0, 1.0), (dur, 0.2)])
    L.append((norm(dk), 0.0, 0.18))
    return reverb(mix(dur, *L), rng, rt=min(5.0, dur * 0.4), wet=0.55, lp_fc=2900.0, pre=0.02)


# ───────────────────────────── эмбиент (петли 120 с) ─────────────────────────────

BEDS = {
    # drone — опорные частоты (Гц); harm — множители парциалов; tilt — наклон амплитуд (k^-tilt);
    # shape — (центр Гц, ширина в октавах) — «форманта» гула; dr — уровень гула; sub_w — вес парциалов ниже 150 Гц;
    # rum — инфрагул 35–110 Гц; press — «давление полости» 95–165 Гц с дрейфующим центром;
    # body — «чаша» 150–700 Гц: (центр Гц, полоса Гц, глубина блуждания, уровень);
    # throat — глотка с булькающей модуляцией (широкая полоса 300–600 Гц);
    # air — (полоса «воздуха» Гц, уровень); hi — «шёлк» выше 6 кГц; ev — события; rate — событий в секунду;
    # ev_lvl — пиковый уровень событий (относительно RMS фона).
    #
    # Уровни подобраны под приёмку тембра T-3106 (tools/timbre_check.py): доля энергии ниже 80 Гц ≤ 25 %
    # (цель ≈ 15–18 %), спектральный центр ≥ 400 Гц (цель ≈ 450–600 Гц), шов петли ≤ 1 дБ. Низ при этом
    # плотнее прежнего (≈ 40 % энергии ниже 150 Гц против ≈ 27 % в итерации 3) — «по-зерговски»,
    # насколько позволяет гейт: сам референс (здания SC2, 72 % ниже 150 Гц) гейт не проходит.
    "hive_ambient_01": dict(drone=[73.4, 110.0, 146.8], harm=(1.0, 2.03, 2.97, 4.21), dr=0.50, sub_w=1.0, rum=0.25,
                            press=0.50, body=(420.0, 380.0, 0.35, 0.55), throat=0.45, air=(1200, 3200, 0.30), hi=0.07,
                            ev=("throat", "creak", "groan", "rustle"), rate=0.075, ev_lvl=1.5),
    "hive_ambient_02": dict(drone=[69.3, 103.8, 138.6], harm=(1.0, 2.03, 2.97, 4.21), dr=0.50, sub_w=1.0, rum=0.25,
                            press=0.50, body=(380.0, 340.0, 0.35, 0.58), throat=0.42, air=(1100, 3000, 0.30), hi=0.07,
                            ev=("throat", "groan", "settle", "rustle"), rate=0.075, ev_lvl=1.5),
    "hive_ambient_03": dict(drone=[77.8, 116.5, 155.6], harm=(1.0, 2.03, 2.97, 4.21), dr=0.50, sub_w=1.0, rum=0.28,
                            press=0.48, body=(460.0, 420.0, 0.35, 0.55), throat=0.50, air=(1300, 3400, 0.28), hi=0.065,
                            ev=("gurgle", "throat", "creak", "scuttle", "groan"), rate=0.085, ev_lvl=1.5),
    "hive_ambient_close_01": dict(drone=[82.4, 123.5, 164.8], harm=(1.0, 2.03, 2.97, 4.21), dr=0.48, sub_w=1.0, rum=0.24,
                                  press=0.45, body=(520.0, 480.0, 0.40, 0.60), throat=0.50, air=(1400, 4200, 0.34),
                                  hi=0.09, ev=("throat", "creak", "rustle", "snap", "scuttle"), rate=0.11, ev_lvl=1.7),
    "hive_ambient_close_02": dict(drone=[87.3, 130.8, 174.6], harm=(1.0, 2.03, 2.97, 4.21), dr=0.48, sub_w=1.0, rum=0.24,
                                  press=0.45, body=(560.0, 520.0, 0.40, 0.60), throat=0.55, air=(1500, 4500, 0.36),
                                  hi=0.10, ev=("gurgle", "throat", "rustle", "snap", "scuttle", "creak"), rate=0.12,
                                  ev_lvl=1.7),
    "amb_core": dict(drone=[55.0, 82.4, 110.0], harm=tuple(range(1, 15)), tilt=0.55, shape=(700.0, 1.2), dr=0.55,
                     sub_w=1.0, rum=0.25, press=0.50, body=(420.0, 320.0, 0.25, 0.50), throat=0.42, air=(1500, 5000, 0.36),
                     hi=0.0, ev=("gurgle", "throat", "pulse", "groan", "settle"), rate=0.08, ev_lvl=1.4),
    "amb_deep": dict(drone=[49.0, 73.4, 98.0], harm=(1.0, 2.03, 2.97, 4.21, 5.4), dr=0.40, sub_w=0.8, rum=0.22, press=0.42,
                     body=(380.0, 300.0, 0.30, 0.66), throat=0.52, air=(900, 2400, 0.38), hi=0.0,
                     ev=("gurgle", "throat", "groan", "groan", "settle"), rate=0.07, ev_lvl=1.5),
    "amb_surface": dict(drone=[196.0, 293.7, 392.0], harm=(1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0), tilt=0.3,
                        shape=(1600.0, 1.0), dr=0.45, sub_w=0.3, rum=0.22, press=0.45, body=(900.0, 800.0, 0.30, 0.50),
                        throat=0.45, air=(2500, 7000, 0.30), hi=0.05, ev=("throat", "creak", "rustle", "snap"),
                        rate=0.07, ev_lvl=1.4),
    "amb_threshold": dict(drone=[65.4, 98.0, 130.8], harm=(1.0, 2.03, 2.97, 4.21), dr=0.45, sub_w=0.9, rum=0.25, press=0.50,
                          body=(460.0, 560.0, 0.45, 0.55), throat=0.48, air=(1200, 5000, 0.42), hi=0.07,
                          ev=("throat", "creak", "groan", "scuttle", "settle"), rate=0.09, ev_lvl=1.5),
}


def _bed_event(rng, kind):
    """Одно далёкое событие для эмбиента. Влажные — с плавной атакой (не «капля»), редкие, не в такт."""
    if kind == "throat":         # мокрое микрособытие: глотка с плавной атакой
        d = rng.uniform(0.8, 1.6)
        e = env_bell(n_of(d), d * 0.45, d * 0.5)
        y = gullet(rng, d, fc=(rng.uniform(320.0, 460.0), rng.uniform(520.0, 700.0)), bw=rng.uniform(260.0, 380.0),
                   rate=(rng.uniform(5.0, 8.0), rng.uniform(12.0, 18.0)), depth=0.8, env=e)
        return lp(y, 2200.0)
    if kind == "gurgle":         # глубокое клокотание: низкие пузыри + глотка
        d = rng.uniform(1.0, 2.0)
        e = env_bell(n_of(d), d * 0.5, d * 0.55)
        y = gullet(rng, d, fc=(260.0, 420.0), bw=300.0, rate=(4.0, 10.0), depth=0.9, env=e)
        b = norm(bubbles(rng, d, int(3 + 3 * d), 140.0, 520.0, 0.04, 0.12, t1=d * 0.9)) * e
        return lp(norm(y) + 0.5 * b, 1800.0)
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
    """Фоновая петля зоны: давление полости + гул парциалов + «чаша» 150–700 Гц + глотка с клокотанием
    + «воздух» + редкие далёкие события.

    Баланс — по референсу зданий Зергов (плотный низ, шум без пауз, медленные набухания) в рамках приёмки
    T-3106 (≤ 25 % энергии ниже 80 Гц, центр ≥ 400 Гц) и спеки Task01 (широкие дрейфующие полосы, пустой
    центр 1–3 кГц, никакого ритма). Модуляции периодичны по loop_len; события не подходят к стыку; уровень
    первых и последних 100 мс выравнивается плавной поправкой — шов без ступеньки. Хвост длиной loop (4 с)
    вмешивается в начало (см. core.loop_xfade).
    """
    P = BEDS[profile]
    L0 = loop_len or dur
    n = n_of(dur)
    T = float(L0)                      # период петли, с
    nl = n_of(L0)
    ng = n + n_of(4.0) if n > nl else n    # запас 4 с: точка стыка ищется в продолжении за концом петли

    def wl(f_lo, f_hi, lo, hi):        # периодическое медленное блуждание
        return wander_loop(ng, rng, nl, f_lo, f_hi, lo, hi)

    # 1) давление полости: инфрагул 35–110 Гц + «тело» 95–165 Гц с дрейфующим центром (срез ниже 78 Гц)
    rum = _rn(bp(colored(ng, rng, 2.0), 35.0, 110.0) * wl(0.02, 0.3, 0.35, 1.0))
    press = _rn(hp(tv_band(colored(ng, rng, 1.0), wl(0.02, 0.1, 95.0, 165.0), 90.0), 78.0)
                * wl(0.02, 0.25, 0.3, 1.0))
    # 2) гул: негармонические парциалы с независимой медленной модуляцией (частоты кратны 1/T)
    dr = np.zeros(ng)
    if P["dr"] > 0:
        tilt = P.get("tilt", 0.8)
        shape = P.get("shape")
        for i, f0 in enumerate(P["drone"]):
            am = wl(0.02, 0.3, 0.25, 1.0)
            for k in P["harm"]:
                fk = round(f0 * k * T) / T
                if fk > 9000.0:
                    continue
                wk = k ** -tilt
                if shape:
                    wk /= 1.0 + (math.log2(fk / shape[0]) / shape[1]) ** 2
                if fk < 150.0:
                    wk *= P["sub_w"]
                dr += (wk / (1.0 + 0.5 * i)) * am * sweep_sine(np.full(ng, fk))
        dr = _rn(dr)
    # 3) «чаша» 150–700 Гц: широкая полоса с дрейфующим центром (срез ниже 110 Гц)
    fc0, bw, depth, lvl = P["body"]
    fc = fc0 * (1.0 + depth * wl(0.02, 0.15, -1.0, 1.0))
    bd = _rn(hp(tv_band(rng.standard_normal(ng), fc, bw), 110.0) * wl(0.02, 0.4, 0.3, 1.0))
    # 4) глотка: булькающая модуляция широкой полосы 300–600 Гц (нерегулярная, 2,5–7 Гц)
    th = _rn(gullet(rng, ng / SR, fc=(300.0, 600.0), bw=380.0, rate=(2.5, 7.0), depth=0.5, period=nl, h2=0.15, h3=0.0)
              * wl(0.02, 0.2, 0.2, 1.0))
    # 5) воздух, «шёлк»
    a0, a1, al = P["air"]
    air = _rn(bp(colored(ng, rng, 1.0), a0, a1) * wl(0.03, 0.45, 0.3, 1.0))
    hi = _rn(hp(rng.standard_normal(ng), 6000.0) * wl(0.05, 1.5, 0.3, 1.0)) if P["hi"] > 0 else 0.0
    # 6) редкие далёкие события: не ближе 1 с к началу и 3,5 с к концу петли (событие ≤ 2 с + реверберация 1,8 с)
    ev = np.zeros(nl)
    cnt = int(P["rate"] * T)
    for tm in np.sort(rng.uniform(1.0, max(1.5, T - 3.5), cnt)):
        kind = P["ev"][int(rng.integers(0, len(P["ev"])))]
        place_circ(ev, _bed_event(rng, kind), float(tm), rng.uniform(0.4, 1.0))
    if ng > nl:
        ev = np.concatenate([ev, ev[:ng - nl]])
    else:
        ev = ev[:ng]
    ev = reverb(ev, rng, rt=1.8, wet=0.5, lp_fc=2500.0, pre=0.02)
    y = (dr * P["dr"] + rum * P["rum"] + press * P["press"] + bd * lvl + th * P["throat"] + air * al
         + hi * P["hi"] + norm(ev) * P["ev_lvl"])
    if ng == n:
        return y
    # 7) точка стыка: петля начинается там, где уровень ровный. В готовом файле первые 100 мс — это
    #    продолжение за концом петли (core.loop_xfade), последние 100 мс — конец петли. Ищем в запасе
    #    (0,2…3,8 с за концом петли) точку, где RMS соседних 100 мс отличается меньше всего: при
    #    булькающей модуляции глотки уровень гуляет на several дБ за 100 мс, и стык надо ставить в «тихий» момент.
    w = int(0.1 * SR)
    e = np.sqrt(np.convolve(hp(y, 25.0) ** 2, np.ones(w) / w, mode="valid"))    # e[i] — RMS на [i, i+w)
    idx = np.arange(nl + n_of(0.2), nl + n_of(3.8), int(0.005 * SR))
    step = np.abs(20.0 * np.log10((e[idx] + 1e-12) / (e[idx - w] + 1e-12)))
    j = int(idx[int(np.argmin(step))])
    return y[j - nl:j + n]


# ───────────────────────────── галлюцинации и прочее ─────────────────────────────

def whisper(rng, dur):
    """Фантом шепчет: «Многие» — три голоса (низкий угрожающий, хриплый, высокий бесстрастный) говорят
    как один, с опережением и отставанием; под ними — тихое дыхание и влажная глотка."""
    n = n_of(dur)
    y = swarm(rng, dur, voices=3)
    br = breath(rng, dur, (300.0, 700.0, 1500.0), cycles=2.0, irregular=0.4)
    th = gullet(rng, dur, fc=(380.0, 620.0), bw=300.0, rate=(5.0, 12.0), depth=0.8,
                env=env_pts(n, [(0.0, 0.0), (0.15, 1.0), (dur * 0.7, 0.7), (dur, 0.0)]))
    return norm(norm(y) + 0.3 * norm(br) + 0.22 * th)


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
    """Фантомный крипер шипит: нарастающее шипение с треском, стрекот, низкий гул и восходящий визг."""
    n = n_of(dur)
    e = env_pts(n, [(0.0, 0.0), (dur * 0.55, 0.4), (dur * 0.9, 1.0), (dur, 0.0)])
    w = bp(rng.standard_normal(n), 1800, 8000) * wander(n, rng, 22.0, 0.25, 1.0) * e
    cr = grit(rng, dur, int(36 * dur), 1200.0, 6500.0, 0.001, 0.004, 0.0, dur * 0.95, "rise", 0.4, q=2.5) * e
    rum = lp(rng.standard_normal(n), 220) * e
    ck = chitter(rng, dur, rate=(16.0, 38.0), env=e)
    voc = syllables(rng, dur, 2, 330.0, (700.0, 1700.0, 3100.0), contour="rise", syl=(0.3, 0.55),
                    attack=(0.05, 0.15), t0=dur * 0.25, t1=dur * 0.95, gurgle=0.3, gullet_=0.2, wet=0.0, hiss_=0.5,
                    chitter_=0.6, tone=0.3, sub=0.15)
    return norm(norm(w) + 0.5 * norm(cr) + 0.3 * norm(rum) + 0.6 * ck + 0.7 * norm(voc))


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
