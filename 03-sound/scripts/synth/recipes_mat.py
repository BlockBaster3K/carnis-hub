# -*- coding: utf-8 -*-
"""Рецепты материалов: плоть, кость, хитин, мембраны, блоки Улья, оружие, сердце.

«Мокрое» здесь — зернистый шум (grit), вязкое трение (friction), брызги (spatter) и глотка с
булькающей модуляцией (hive.character — по референсам Зергов и Ксеноморфа). Удар по телу — глухой низ +
шлёпок + треск волокон; у кости — стук, трещина и дребезг осколков. Сердце — удар массы с
реверсированным нарастанием (Гленн Стаффорд, SC2: «сердцебиение, реверсированное, пониженное и с
дисторшном»); тревога и «глаз» — слоги-зовы со стрекотом.
"""
import math

import numpy as np

from .core import (SR, TAU, body, bp, click_grain, colored, crackle, env_bell, env_exp, env_pts,
                   excite, friction, grit, hp, knock, lp, mix, modal, n_of, norm, place, rasp, reson, reverb,
                   softclip, spatter, stick_slip, sweep_sine, thud, thump, track, tv_band, wander, wander_loop,
                   whoosh)
from .hive import chitter, low_hit, rumble, syllables

# ───────────────────────────── материалы (модальный синтез) ─────────────────────────────

MATERIALS = {
    # кость: глухая, короткая, «тук»
    "bone": dict(freqs=[410, 1090, 1820, 2760, 3950], taus=[0.045, 0.028, 0.018, 0.012, 0.008],
                 amps=[1.0, 0.7, 0.5, 0.3, 0.2], contact=0.0012, lp=6000),
    # хитин: полый, высокий, сухой
    "chitin": dict(freqs=[880, 2050, 3350, 5100], taus=[0.028, 0.020, 0.013, 0.008],
                   amps=[1.0, 0.8, 0.55, 0.35], contact=0.0006, lp=9500),
    # металл: длинный негармонический звон
    "metal": dict(freqs=[530, 1215, 1930, 2760, 3580, 4890, 6240], taus=[0.34, 0.27, 0.21, 0.17, 0.13, 0.09, 0.06],
                  amps=[1.0, 0.9, 0.8, 0.6, 0.5, 0.35, 0.25], contact=0.0004, lp=11000),
    # дерево/щит: низкий глухой стук
    "wood": dict(freqs=[185, 420, 770, 1310], taus=[0.060, 0.035, 0.020, 0.012],
                 amps=[1.0, 0.7, 0.4, 0.2], contact=0.0018, lp=5000),
    # стекло: много высоких негармонических мод
    "glass": dict(freqs=[1900, 3150, 4700, 6400, 8300], taus=[0.10, 0.08, 0.06, 0.045, 0.03],
                  amps=[1.0, 0.9, 0.7, 0.5, 0.35], contact=0.0003, lp=14000),
}


def impact(rng, material, dur, scale=1.0, hardness=1.0, click=0.4, drop=None):
    """Удар по материалу: моды + импульс силы + щелчок контакта (click — его вес).

    drop — «проседание» тона в первые 10 мс (жёсткий удар): смазывает высоту, чтобы не было «ксилофона».
    """
    m = MATERIALS[material]
    k = len(m["freqs"])
    freqs = np.asarray(m["freqs"], dtype=float) * scale * (1.0 + 0.04 * rng.standard_normal(k))
    taus = np.asarray(m["taus"], dtype=float) / hardness
    if drop is None:
        drop = 0.02 * min(hardness, 3.0)
    ir = modal(freqs, taus, m["amps"], dur, rng, drop=drop)
    x = excite(ir, rng, contact=m["contact"] / max(hardness, 0.5), noise=0.5)
    x = lp(x, m["lp"])
    nb = n_of(0.006)
    c = hp(rng.standard_normal(nb + 16), 2000)[16:] * env_exp(nb, 0.0012, 0.0001)
    x[:nb] += click * norm(c)
    return norm(x)


def bone_snap(rng, f=900.0):
    """Перелом кости: щелчок + короткий шумовой всплеск в широкой полосе (без звона мод)."""
    x = knock(rng, 0.05, f * 0.8, f * 1.5, 0.005, q=1.2)
    nb = n_of(0.012)
    nz = hp(rng.standard_normal(nb + 16), 2200)[16:] * env_exp(nb, 0.0025, 0.0002)
    x[:nb] += 0.9 * norm(nz)
    return norm(x)


# ───────────────────────────── плоть ─────────────────────────────

def _bed(rng, dur, fc=420.0, hold=0.85):
    """Внутренний фон: низкий шум LP fc — файл не замолкает до конца."""
    n = n_of(dur)
    y = lp(rng.standard_normal(n), fc)
    return norm(y) * env_pts(n, [(0.0, 0.0), (0.03, 1.0), (dur * hold, 0.8), (dur, 0.0)])


def squelch(rng, dur, f0=2100.0, f1=520.0, bw=500.0):
    """«Чвак»: шум через полосовой фильтр с падающей формантой."""
    n = n_of(dur)
    f = track(n, [(0.0, f0), (dur * 0.6, f1), (dur, f1 * 0.8)])
    x = tv_band(rng.standard_normal(n), f, bw)
    return norm(x * env_pts(n, [(0.0, 0.0), (0.006, 1.0), (dur * 0.3, 0.5), (dur, 0.0)]))


def peel(rng, dur=0.12, f0=900.0, f1=3600.0, attack=None, tau=None):
    """Липкий отрыв: полоса шума с РАСТУЩЕЙ формантой и мягкой атакой.

    attack/tau (с) — атака и спад: атака 20 мс (медленная), спад 55 мс.
    """
    n = n_of(dur)
    f = track(n, [(0.0, f0), (dur, f1)])
    x = tv_band(rng.standard_normal(n), f, 700.0)
    if attack is None or tau is None:
        e = env_pts(n, [(0.0, 0.0), (dur * 0.45, 1.0), (dur * 0.7, 0.6), (dur, 0.0)])
    else:
        t = np.arange(n) / SR
        e = np.minimum(1.0, t / attack) * np.exp(-np.maximum(0.0, t - attack) / tau)
        e = e * np.clip((dur - t) / 0.01, 0.0, 1.0)
    return norm(x * e)


def burst(rng, f0=120.0, f1=62.0, tau=0.05, snap=1.0, hiss=0.4):
    """Разрыв оболочки: резкий шумовой фронт + глухое тело + сброс давления. Без тона."""
    n = n_of(max(0.12, 6.0 * tau))
    d = n / SR
    m = n_of(0.03)
    L = [(norm(bp(rng.standard_normal(m + 32), 500, 6000)[32:] * env_exp(m, 0.004, 0.0002)), 0.0, 1.0 * snap),
         (thud(rng, d, 90.0, 420.0, tau, 0.001), 0.0, 1.1),
         (lp(thump(f0 * 1.8, f1, 0.02, tau, d, attack=0.001, h2=0.3), 400.0), 0.0, 0.25),
         (norm(bp(rng.standard_normal(n), 150, 900) * env_exp(n, tau * 0.6, 0.001)), 0.0, 0.9),
         (norm(tv_band(rng.standard_normal(n), track(n, [(0.0, 3200.0), (d, 700.0)]), 900.0)
                * env_exp(n, tau * 0.8, 0.002)), 0.003, 0.45 * hiss)]
    return norm(mix(d, *L))


def hiss(rng, dur, lo=3000.0, hi=9000.0, tau=0.15, attack=0.01):
    n = n_of(dur)
    return norm(bp(rng.standard_normal(n), lo, hi) * env_exp(n, tau, attack))


def slap(rng, dur=0.3, lo=160.0, hi=750.0, tau=0.04):
    """Сухой шлепок: полосовой шум с быстрым спадом."""
    n = n_of(dur)
    return norm(bp(rng.standard_normal(n), lo, hi) * env_exp(n, tau, 0.002))


def tear(rng, dur, f_lo=400.0, f_hi=1800.0, rate0=90.0, rate1=40.0, q=6.0):
    """Рвущаяся ткань: stick-slip с падением частоты срывов + резонаторы."""
    n = n_of(dur)
    imp = stick_slip(rng, dur, [(0.0, rate0), (dur * 0.7, rate1), (dur, rate1 * 0.7)], jitter=0.25, amp_jit=0.6)
    y = body(imp, [f_lo, math.sqrt(f_lo * f_hi), f_hi], [q, q * 0.8, q * 0.6], [1.0, 0.8, 0.5])
    y = norm(y) * env_pts(n, [(0.0, 0.0), (0.01, 1.0), (dur * 0.75, 0.8), (dur, 0.0)])
    fr = tv_band(rng.standard_normal(n), track(n, [(0.0, f_hi * 1.2), (dur, f_lo * 1.5)]), 900.0)
    fr = norm(fr) * env_pts(n, [(0.0, 0.0), (0.015, 1.0), (dur, 0.0)])
    return norm(y + 0.35 * fr)


def flesh_hit(rng, dur, weight=1.0, wet=1.0, crack=0.3, splat=0.6, drip=0.3, low=1.0):
    """Удар по плоти: глухое тело 90–380 Гц (шум, не «бочка»), шлёпок 180–1100 Гц, мясо 180–260 Гц,
    хруст волокон, вязкий разрыв, зернистое «мокрое» с падающими формантами, догоняющий шлепок, брызги.
    Пузырей нет. low — вес низкого слоя (0 — без низа, для ударов по кости/хитину)."""
    L = []
    w = weight
    n = n_of(min(dur, 0.35))
    L.append((thud(rng, n / SR, 90.0, 380.0 + 40.0 * (w - 1.0), 0.045 + 0.02 * w, 0.0012), 0.0, 1.3))
    if low > 0:
        L.append((lp(thump(118.0 + 10.0 * (w - 1.0), 62.0, 0.04, 0.055 + 0.02 * w, min(dur, 0.3), attack=0.002,
                        h2=0.2), 240.0), 0.0, 0.2 * low))
    n = n_of(0.3)
    L.append((norm(bp(rng.standard_normal(n), 180, 1100) * env_exp(n, 0.05, 0.0008)), 0.0, 1.4))
    n = n_of(0.25)
    L.append((norm(reson(rng.standard_normal(n), rng.uniform(180.0, 260.0), 3.0) * env_exp(n, 0.05, 0.002)), 0.0, 0.8))
    n = n_of(0.12)
    L.append((norm(bp(rng.standard_normal(n), 300, 1500) * env_exp(n, 0.03, 0.0008)), 0.0, 0.8 * (0.5 + crack)))
    if crack > 0:
        for _ in range(int(rng.integers(2, 5))):
            g = click_grain(rng, 900, 3600, 0.004, 0.009, modes=3, noise=0.7)
            L.append((g, 0.004 + rng.uniform(0.0, 0.035), crack * rng.uniform(0.25, 0.5)))
        td = min(0.14, dur * 0.3)
        L.append((friction(rng, td, 150.0, 45.0, [520.0, 1100.0, 2100.0], q=4.0, jitter=0.55, noise=0.6)
                  * env_pts(n_of(td), [(0.0, 0.0), (0.004, 1.0), (td * 0.6, 0.6), (td, 0.0)]), 0.006, 0.7 * min(crack, 1.0)))
    if wet > 0:
        gd = min(0.3, dur * 0.5)
        L.append((norm(grit(rng, gd, int(22 + 14 * wet), 450.0, 3200.0, 0.004, 0.022, 0.0, gd * 0.8, "decay", 0.06,
                              q=2.5, sweep=-0.5, f_tilt=0.4)), 0.008, 0.65 * wet))
        L.append((squelch(rng, min(dur, 0.2), 1500.0, 480.0, 420.0), 0.012, 0.45 * wet))
        L.append((slap(rng, 0.12, 220.0, 900.0, 0.022), 0.09 + rng.uniform(0.0, 0.03), 0.35 * wet))
    if splat > 0:
        L.append((norm(spatter(rng, dur, int(8 + 14 * splat), 0.04, min(dur - 0.03, 0.5), 0.12)), 0.0, 0.3 * splat))
    if drip > 0 and dur > 0.35:
        L.append((norm(spatter(rng, dur, int(2 + 4 * drip), 0.2, min(dur - 0.06, 0.6), 0.14, 700.0, 2600.0, 0.0)),
                  0.0, 0.12 * drip))
    L.append((_bed(rng, dur, 500.0), 0.0, 0.07))
    x = softclip(mix(dur, *L), 1.3)
    return reverb(x, rng, rt=0.2 + 0.04 * (w - 1.0), wet=0.22, lp_fc=6000.0)


def blow_bone(rng, dur, weight=1.0, crack=1.0, rattle=1.0, low=1.0):
    """Удар по кости: глухой стук, трещина, дребезг осколков. Стук шумовой (без мод) — не «ксилофон»."""
    L = []
    k = 1.0 / (0.75 + 0.25 * weight)
    L.append((knock(rng, min(dur, 0.12), 380.0 * k, 900.0 * k, 0.014), 0.0, 0.8))
    L.append((knock(rng, 0.2, 170.0, 330.0, 0.028, q=0.8, attack=0.001), 0.0, 0.7))
    n = n_of(0.08)
    L.append((norm(bp(rng.standard_normal(n), 250, 2400) * env_exp(n, 0.014, 0.0006)), 0.0, 1.0))
    if low > 0:
        L.append((thud(rng, min(dur, 0.2), 100.0, 360.0, 0.03, 0.001), 0.0, 0.6 * low))
    for i in range(1 + int(rng.integers(0, 3))):
        L.append((bone_snap(rng, rng.uniform(700.0, 1700.0)), 0.003 + 0.024 * i + rng.uniform(0.0, 0.012),
                  crack * rng.uniform(0.6, 1.0)))
    if rattle > 0:
        L.append((norm(crackle(rng, min(dur, 0.42), int(6 + 9 * rattle),
                               lambda r: knock(r, 0.03, 700.0, 2600.0, r.uniform(0.003, 0.006)),
                               tau=0.09)), 0.012, 0.55 * rattle))
    L.append((_bed(rng, dur, 500.0), 0.0, 0.05))
    x = softclip(mix(dur, *L), 1.25)
    return reverb(x, rng, rt=0.16, wet=0.15, lp_fc=6500.0)


def blow_chitin(rng, dur, weight=1.0, crack=1.0, rattle=1.0):
    """Удар по хитину: щелчок, трещина, сухой дребезг."""
    L = []
    k = 1.0 / (0.75 + 0.25 * weight)
    L.append((knock(rng, min(dur, 0.06), 1100.0 * k, 2600.0 * k, 0.006), 0.0, 0.8))
    n = n_of(0.06)
    L.append((norm(bp(rng.standard_normal(n), 600, 5000) * env_exp(n, 0.010, 0.0005)), 0.0, 1.0))
    L.append((thud(rng, min(dur, 0.15), 140.0, 520.0, 0.02, 0.001), 0.0, 0.5))
    for i in range(1 + int(rng.integers(0, 3))):
        L.append((knock(rng, 0.02, 1500.0, 5000.0, rng.uniform(0.002, 0.004)),
                  0.004 + 0.02 * i + rng.uniform(0.0, 0.01), crack * rng.uniform(0.5, 0.9)))
    if rattle > 0:
        L.append((norm(crackle(rng, min(dur, 0.4), int(6 + 10 * rattle),
                               lambda r: knock(r, 0.02, 1300.0, 4500.0, r.uniform(0.002, 0.004)),
                               tau=0.08)), 0.01, 0.5 * rattle))
    L.append((_bed(rng, dur, 600.0), 0.0, 0.05))
    x = softclip(mix(dur, *L), 1.25)
    return reverb(x, rng, rt=0.14, wet=0.14, lp_fc=7000.0)


def blow_gel(rng, dur, weight=1.0, ooze=1.0):
    """Удар по гелю (слизь, магма): глухой «шлёп» + вязкое трение. Без пузырей."""
    L = []
    L.append((thud(rng, min(dur, 0.4), 80.0, 360.0, 0.07 + 0.02 * (weight - 1.0), 0.002), 0.0, 1.1))
    L.append((lp(thump(100.0 + 15.0 * (weight - 1.0), 52.0, 0.05, 0.08, min(dur, 0.3), attack=0.003, h2=0.2), 230.0),
              0.0, 0.2))
    n = n_of(min(dur, 0.35))
    L.append((norm(bp(rng.standard_normal(n), 120, 700) * wander(n, rng, 28.0, 0.25, 1.0) * env_exp(n, 0.09, 0.003)),
              0.0, 1.3))
    od = min(0.3, dur * 0.6)
    L.append((friction(rng, od, 45.0, 14.0, [190.0, 430.0, 900.0], q=3.0, jitter=0.6, noise=0.7)
              * env_pts(n_of(od), [(0.0, 0.0), (0.01, 1.0), (od * 0.5, 0.6), (od, 0.0)]), 0.01, 0.8 * ooze))
    L.append((norm(grit(rng, min(dur, 0.3), 14, 300.0, 1800.0, 0.005, 0.02, 0.0, min(dur, 0.3) * 0.8, "decay", 0.07,
                          q=2.5, sweep=-0.5)), 0.008, 0.45 * ooze))
    L.append((_bed(rng, dur, 400.0), 0.0, 0.08))
    x = softclip(mix(dur, *L), 1.3)
    return reverb(x, rng, rt=0.2, wet=0.2, lp_fc=4500.0)


def blow_air(rng, dur, weight=1.0, tone=1.0):
    """Удар по «воздушному» телу (бриз, гаст, векс): глухой «вомп» + выдох. Без высоты."""
    n = n_of(min(dur, 0.4))
    d = n / SR
    wh = tv_band(rng.standard_normal(n), track(n, [(0.0, 900.0 * tone), (d * 0.3, 420.0 * tone), (d, 180.0 * tone)]),
                 700.0)
    wh = wh * env_exp(n, 0.07 + 0.03 * weight, 0.004)
    f = rng.uniform(120.0, 210.0) / (0.6 + 0.4 * weight) * tone
    n2 = n_of(min(dur, 0.35))
    hol = reson(rng.standard_normal(n2), f, 2.0) * env_exp(n2, 0.08, 0.004)
    n3 = n_of(min(dur, 0.25))
    hs = bp(rng.standard_normal(n3), 1800, 7000) * env_exp(n3, 0.05, 0.004)
    L = [(norm(wh), 0.0, 1.0), (norm(hol), 0.0, 0.5), (thud(rng, min(dur, 0.3), 100.0, 420.0, 0.05, 0.003), 0.0, 0.5),
         (norm(hs), 0.004, 0.35), (_bed(rng, dur, 500.0), 0.0, 0.05)]
    return reverb(mix(dur, *L), rng, rt=0.25, wet=0.25, lp_fc=5000.0)


def flesh_hit_deep(rng, dur, kind="axe"):
    """Тяжёлый удар (8 слоёв): фронт → тон внутрь → мясо → вибрация → всасывание →
    сквозь → грудь → внутренний фон (файл не замолкает до конца)."""
    f0, f1, am_hz, vib_tau = {"axe": (104.0, 76.0, 2.4, 0.17), "crit": (118.0, 80.0, 2.9, 0.15),
                              "blast": (98.0, 80.0, 2.0, 0.20)}[kind]
    mid_w = 1.0 if kind == "blast" else 0.85     # подрыв: больше середины — иначе теряется на малом динамике
    L = []
    # 1 фронт: глухой удар 120–3600 Гц, фронт 2.5 мс, LP 3.0–4.6 к
    n = n_of(0.12)
    L.append((norm(lp(bp(rng.standard_normal(n), 120, 3600), 3000.0) * env_exp(n, 0.018, 0.0025)), 0.0, 1.0))
    # 2 тон внутрь: падение f0→f1 Гц, дрейф ±2 %
    n = n_of(min(dur, 0.75))
    t = np.arange(n) / SR
    fr = (f1 + (f0 - f1) * np.exp(-t / 0.13)) * (1.0 + 0.02 * np.sin(TAU * 3.1 * t + rng.uniform(0, TAU)))
    L.append((norm(sweep_sine(fr) * np.exp(-t / vib_tau)), 0.001, 0.55))
    # 2b низ-середина 85–210 Гц — «тело приняло вес»
    n = n_of(0.35)
    L.append((norm(bp(rng.standard_normal(n), 85, 210) * env_exp(n, 0.09, 0.004)), 0.0, 0.7))
    # 3 мясо 180–1000 Гц, короткий глухой всплеск
    n = n_of(0.2)
    L.append((norm(bp(rng.standard_normal(n), 180, 1000) * env_exp(n, 0.04, 0.003)), 0.006, 0.85))
    # 3b плотное мясо 120–560 Гц, гаснет за 0.30 с
    n = n_of(min(dur, 0.5))
    L.append((norm(bp(rng.standard_normal(n), 120, 560) * env_exp(n, 0.13, 0.006)), 0.006, mid_w))
    # 4 вибрация 75–300 Гц, AM 2.0–2.9 Гц, гаснет последней
    n = n_of(min(dur, 0.7))
    t = np.arange(n) / SR
    vib = bp(rng.standard_normal(n), 75, 300) * (0.55 + 0.45 * np.sin(TAU * am_hz * t + rng.uniform(0, TAU))) \
        * np.exp(-t / (vib_tau * 1.3))
    L.append((norm(vib), 0.02, 0.6))
    # 4b мокрый верх 1400–3800 Гц, 100 мс
    n = n_of(0.2)
    L.append((norm(bp(rng.standard_normal(n), 1400, 3800) * env_exp(n, 0.035, 0.004)), 0.014, 0.3))
    # 5 всасывание 280–1500 Гц, полоса ползёт вверх-вниз
    n = n_of(max(0.1, min(dur - 0.1, 0.4)))
    d = n / SR
    L.append((norm(tv_band(rng.standard_normal(n), track(n, [(0.0, 500.0), (d * 0.5, 1300.0), (d, 380.0)]), 400.0)
                   * env_pts(n, [(0.0, 0.0), (0.04, 1.0), (d, 0.0)])), 0.09, 0.3))
    # 6 сквозь 1700–3400 Гц, 40 мс
    n = n_of(0.08)
    L.append((norm(bp(rng.standard_normal(n), 1700, 3400) * env_exp(n, 0.014, 0.002)), 0.008,
              0.45 if kind == "crit" else 0.3))
    # 7 грудь 120–330 Гц
    n = n_of(0.3)
    L.append((norm(bp(rng.standard_normal(n), 120, 330) * env_exp(n, 0.08, 0.003)), 0.0,
              0.8 if kind == "blast" else 0.6))
    # вторичные события: догоняющие шлепки и хруст волокон (файл не «замирает» после первого удара)
    for _ in range(3):
        L.append((slap(rng, 0.14, 220.0, 1100.0, 0.03), 0.07 + rng.uniform(0.0, 0.22), rng.uniform(0.3, 0.5)))
    for _ in range(int(rng.integers(4, 8))):
        L.append((click_grain(rng, 900, 4200, 0.003, 0.009, 3, 0.8), 0.03 + rng.uniform(0.0, 0.3), rng.uniform(0.2, 0.45)))
    # 8 внутренний фон: LP 420 — файл не замолкает до конца
    L.append((_bed(rng, dur, 420.0, hold=0.88), 0.0, 0.14))
    if kind == "axe":      # кость под лезвием
        L.append((bone_snap(rng, rng.uniform(650, 900)), 0.018, 0.5))
        L.append((bone_snap(rng, rng.uniform(1100, 1500)), 0.05 + rng.uniform(0.0, 0.02), 0.3))
        L.append((tear(rng, min(0.3, dur - 0.1), 500, 2200, 110, 50), 0.03, 0.35))
    elif kind == "crit":   # хруст кости + разрыв
        for k in range(3):
            L.append((bone_snap(rng, rng.uniform(700, 1600)), 0.012 + 0.03 * k, 0.5 - 0.1 * k))
        L.append((squelch(rng, 0.3, 2600, 480, 600), 0.02, 0.4))
    else:                  # подрыв: низкий «бум» + разлёт
        n = n_of(min(dur, 0.7))
        L.append((norm(bp(rng.standard_normal(n), 110, 380) * env_exp(n, 0.14, 0.004)), 0.0, 0.35))
        n2 = n_of(min(dur, 0.6))
        L.append((norm(bp(rng.standard_normal(n2), 220, 700) * env_exp(n2, 0.12, 0.004)), 0.0, 0.7))
        L.append((norm(crackle(rng, min(dur, 0.6), 26, lambda r: click_grain(r, 500, 3000, 0.004, 0.012, 3, 0.7),
                               tau=0.14)), 0.0, 0.3))
    if dur > 0.5:
        L.append((norm(spatter(rng, dur, 22, 0.2, dur - 0.06, 0.25)), 0.0, 0.3))
    x = softclip(mix(dur, *L), 1.4)
    return reverb(x, rng, rt=0.28, wet=0.2, lp_fc=4200.0)


def dismember(rng, dur, kind="limb"):
    """Отсечение: напряжение → пик на 60–140 мс → разрыв и каскад трещин → падение
    частей → вытекание до конца файла. Занимает 400–4000 Гц."""
    from .recipes_env import creak
    t0 = 0.025 + rng.uniform(0.0, 0.03)         # пик стоит на 25–55 мс от начала: удар не «вязнет»
    L = []
    # Ф0 напряжение: скрип 300–1300 Гц + суб
    L.append((creak(rng, t0 + 0.01, 300.0, 1300.0, 40.0, 95.0, 30.0), 0.0, 0.22))
    n = n_of(t0 + 0.06)
    L.append((norm(sweep_sine(track(n, [(0.0, 45.0), (t0, 78.0)]))
                   * env_pts(n, [(0.0, 0.0), (t0 * 0.8, 1.0), (n / SR, 0.0)])), 0.0, 0.08))
    # Ф1 пик: удар + шумовое тело 100–520 Гц (масса осыпается)
    L.append((flesh_hit(rng, 0.5, weight=1.3, wet=0.9, crack=0.5, splat=0.7, drip=0.0, low=0.35), t0, 1.0))
    n = n_of(min(0.45, dur - t0))
    L.append((norm(bp(rng.standard_normal(n), 100, 520) * env_exp(n, 0.14, 0.004)), t0, 0.7))
    # Ф2 первый разрыв: рвущаяся мембрана 700–8000 Гц, AM 68→13 Гц
    n = n_of(min(0.35, dur * 0.3))
    d = n / SR
    am = 0.5 + 0.5 * np.sign(np.sin(TAU * np.cumsum(track(n, [(0.0, 68.0), (d, 13.0)])) / SR))
    am = lp(am, 400.0)
    L.append((norm(lp(bp(rng.standard_normal(n), 700, 8000), 6000.0) * am
                   * env_pts(n, [(0.0, 0.0), (0.004, 1.0), (d, 0.0)])), t0 + 0.005, 0.75))
    if kind == "ribs":        # рёбра: три перелома + разрыв
        for k in range(3):
            L.append((bone_snap(rng, rng.uniform(600, 1500)), t0 + 0.05 + 0.11 * k + rng.uniform(0.0, 0.03), 0.9))
        L.append((tear(rng, min(0.4, dur * 0.35), 350, 1500, 95, 38), t0 + 0.10, 0.9))
    elif kind == "pustule":   # пустула: разрыв оболочки + шипение + брызги
        L.append((burst(rng, 150.0, 70.0, 0.045), t0 + 0.03, 0.8))
        L.append((hiss(rng, min(0.6, dur * 0.5), 3000, 9000, 0.16), t0 + 0.04, 0.4))
        L.append((norm(spatter(rng, 0.7, 30, 0.05, 0.55, 0.14, 500.0, 3500.0)), t0 + 0.05, 0.6))
    elif kind == "sinew":     # сухожилие: тягучий разрыв без отрыва
        L.append((tear(rng, min(0.8, dur * 0.6), 500, 2600, 150, 45), t0 + 0.04, 1.0))
        L.append((squelch(rng, 0.5, 1700, 380, 420), t0 + 0.10, 0.6))
        L.append((norm(grit(rng, 0.6, 26, 350.0, 2200.0, 0.004, 0.02, 0.1, 0.55, "decay", 0.2, q=2.5, sweep=-0.5)),
                  t0 + 0.10, 0.6))
    elif kind == "plate":     # пластина: хитиновый треск + удар
        L.append((impact(rng, "chitin", 0.2, scale=1.1, hardness=1.4), t0 + 0.02, 0.8))
        L.append((norm(crackle(rng, 0.35, 12, lambda r: click_grain(r, 1500, 5500, 0.003, 0.008, 3, 0.7), tau=0.1)),
                  t0 + 0.02, 0.7))
        L.append((tear(rng, min(0.3, dur * 0.3), 600, 2400, 120, 60), t0 + 0.08, 0.6))
    else:                     # конечность: тяжёлый удар + хруст + долгий сухой хвост
        L.append((bone_snap(rng, rng.uniform(500, 800)), t0 + 0.02, 0.9))
        L.append((bone_snap(rng, rng.uniform(900, 1400)), t0 + 0.07, 0.7))
        L.append((tear(rng, min(0.45, dur * 0.4), 380, 1700, 100, 42), t0 + 0.06, 0.9))
        L.append((norm(spatter(rng, 0.8, 34, 0.1, 0.7, 0.2, 400.0, 3000.0)), t0 + 0.08, 0.6))
    # Ф2b каскад: 8–20 микротрещин (амплитуда падает по Гутенбергу–Рихтеру)
    k = int(rng.integers(8, 21))
    for i in range(k):
        L.append((click_grain(rng, 950, 6000, 0.0012, 0.0034, 3, 0.6, 2.0, 1100.0),
                  t0 + 0.02 + rng.exponential(0.035), 0.7 * (1.0 + i) ** -1.1))
    # Ф2c падение частей: 2–4 сухих приземления 105–215 Гц
    for _ in range(int(rng.integers(2, 5))):
        m = n_of(0.12)
        L.append((norm(reson(rng.standard_normal(m), rng.uniform(105.0, 215.0), 2.0) * env_exp(m, 0.03, 0.002)),
                  t0 + 0.16 + rng.uniform(0.0, 0.25), rng.uniform(0.25, 0.5)))
    # Ф3 вытекание: мокрый шум до 1100 Гц, пульсация 7→2 Гц + зернистые «чавки» — до конца файла
    n = n_of(max(0.2, dur - t0 - 0.12))
    d = n / SR
    puls = 0.6 + 0.4 * np.sin(TAU * np.cumsum(track(n, [(0.0, 7.0), (d, 2.0)])) / SR)
    L.append((norm(lp(rng.standard_normal(n), 1100.0) * puls
                   * env_pts(n, [(0.0, 0.0), (0.08, 1.0), (d * 0.8, 0.7), (d, 0.0)])), t0 + 0.12, 0.3))
    L.append((norm(grit(rng, d, 12, 300.0, 1500.0, 0.006, 0.025, 0.06, max(0.1, d - 0.05), "flat", q=2.5, sweep=-0.5)),
              t0 + 0.18, 0.3))
    L.append((_bed(rng, dur, 420.0, hold=0.9), 0.0, 0.12))
    x = softclip(mix(dur, *L), 1.3)
    return reverb(x, rng, rt=0.32, wet=0.24, lp_fc=4800.0)


def flesh_step(rng, dur, kind="soft"):
    """Шаг по биомассе: низ 108→80 Гц, «чвак» 220–900 Гц, микро-хруст 0.8–2.8 кГц,
    липкий отрыв через 65–110 мс (атака 20 мс); у «wet» — зернистое чавканье."""
    L = []
    if kind == "ossified":     # засохшая корка: низ 150→95 Гц короче, сухой треск 4–6 событий
        L.append((lp(thump(150.0, 95.0, 0.02, 0.04, min(dur, 0.2), attack=0.003), 240.0), 0.0, 0.7))
        n = n_of(0.24)
        L.append((norm(bp(rng.standard_normal(n), 150, 600) * env_exp(n, 0.07, 0.003)), 0.0, 1.2))
        t = 0.004
        for _ in range(int(rng.integers(5, 8))):
            L.append((click_grain(rng, 800, 2800, 0.002, 0.005, 3, 0.7, 1.5, 800.0), t, rng.uniform(0.3, 0.6)))
            t += rng.uniform(0.02, 0.05)
        rt, wet = 0.12, 0.15
    else:
        w = 1.25 if kind == "wet" else 1.0
        L.append((lp(thump(108.0, 80.0, 0.08, 0.07 * (1.0 if kind == "soft" else 1.1), min(dur, 0.32), attack=0.004,
                        h2=0.3), 240.0), 0.0, 0.45))
        n = n_of(0.22)
        L.append((norm(bp(rng.standard_normal(n), 200, 900) * env_exp(n, 0.06, 0.003)), 0.0, 0.9))
        n = n_of(0.2)
        L.append((norm(bp(rng.standard_normal(n), 150, 420) * env_exp(n, 0.05, 0.004)), 0.0, 0.9))
        n = n_of(0.03)
        L.append((norm(bp(rng.standard_normal(n), 800, 2800) * env_exp(n, 0.006, 0.0005)), 0.002, 0.5))
        if kind == "wet":
            L.append((norm(grit(rng, min(0.2, dur * 0.5), 16, 350.0, 2400.0, 0.004, 0.018, 0.0, min(0.2, dur * 0.5) * 0.8,
                                  "decay", 0.05, q=2.5, sweep=-0.5)), 0.006, 0.45))
        t_peel = 0.065 + rng.uniform(0.0, 0.045)
        L.append((peel(rng, min(0.12, dur - t_peel - 0.01), 900.0, 3800.0 * (1.0 if kind == "soft" else 1.25),
                       attack=0.02, tau=0.055), t_peel, 0.25 * w))
        rt, wet = 0.16, 0.22
    x = softclip(mix(dur, *L), 1.2)
    return reverb(x, rng, rt=rt, wet=wet, lp_fc=5200.0)


# ───────────────────────────── мембраны, пустулы, синапсы ─────────────────────────────

def membrane_flap(rng, dur, lo=140.0, hi=800.0, rate=24.0, tau=0.14):
    """Колыхание мембраны: полосовой шум с нерегулярной затухающей модуляцией. Без тона."""
    n = n_of(dur)
    t = np.arange(n) / SR
    am = 0.5 + 0.5 * np.sin(TAU * np.cumsum(rate * (1.0 + 0.35 * wander(n, rng, 9.0, -1.0, 1.0))) / SR)
    am = lp(am ** 2, 400.0)
    x = bp(rng.standard_normal(n), lo, hi) * am * np.exp(-t / tau)
    low = reson(rng.standard_normal(n), rng.uniform(85.0, 130.0), 2.0) * np.exp(-t / (tau * 0.8))
    return norm(norm(x) + 0.35 * norm(low))


def _creak(rng, dur, rate0, rate1, res, q=5.0, jitter=0.3):
    """Скрип ткани: срывы через резонаторы, с огибающей «холм»."""
    n = n_of(dur)
    y = friction(rng, dur, rate0, rate1, res, q=q, jitter=jitter, noise=0.35)
    return norm(y) * env_bell(n, dur * 0.5, dur * 0.55)


def membrane_place(rng, dur):
    """Мембрана натягивается: низкое колыхание + скрип + чавканье."""
    L = [(thud(rng, min(dur, 0.3), 100.0, 420.0, 0.04, 0.002), 0.0, 0.5),
         (membrane_flap(rng, min(dur, 0.45), 120.0, 700.0, 21.0, 0.12), 0.0, 0.9),
         (_creak(rng, min(dur, 0.3), 40.0, 85.0, [210.0, 480.0, 980.0]), 0.01, 0.5),
         (norm(grit(rng, dur, 14, 400.0, 2400.0, 0.004, 0.016, 0.01, min(0.16, dur * 0.7), "decay", 0.05, q=2.5,
                       sweep=-0.5)), 0.0, 0.5),
         (squelch(rng, min(dur, 0.15), 1400.0, 480.0, 380.0), 0.012, 0.6)]
    return reverb(mix(dur, *L), rng, rt=0.16, wet=0.12, lp_fc=4500.0)


def membrane_step(rng, dur):
    """Шаг по мембране: низкое колыхание + «чвак» + скрип."""
    L = [(thud(rng, min(dur, 0.35), 95.0, 400.0, 0.045, 0.003), 0.0, 0.5),
         (membrane_flap(rng, min(dur, 0.5), 110.0, 650.0, 17.0, 0.14), 0.0, 0.9),
         (_creak(rng, min(dur, 0.3), 35.0, 70.0, [190.0, 430.0, 900.0]), 0.015, 0.45),
         (norm(grit(rng, dur, 16, 400.0, 2400.0, 0.004, 0.016, 0.01, min(0.18, dur * 0.7), "decay", 0.06, q=2.5,
                       sweep=-0.5)), 0.0, 0.5),
         (squelch(rng, min(dur, 0.16), 1500.0, 460.0, 380.0), 0.015, 0.6)]
    return reverb(mix(dur, *L), rng, rt=0.16, wet=0.12, lp_fc=4500.0)


def pustule_burst(rng, dur):
    """Пустула: короткое натяжение (скрип) → разрыв → брызги → шипение."""
    L = [(_creak(rng, 0.035, 80.0, 160.0, [420.0, 950.0, 1900.0], q=4.0), 0.0, 0.25),
         (burst(rng, 130.0, 68.0, 0.05), 0.03, 1.0),
         (thud(rng, 0.25, 110.0, 480.0, 0.05, 0.001), 0.03, 0.5),
         (norm(spatter(rng, dur - 0.04, 40, 0.0, min(0.5, dur - 0.1), 0.13, 500.0, 3600.0)), 0.035, 0.8),
         (hiss(rng, dur - 0.04, 3200, 10000, 0.18, 0.02), 0.035, 0.45),
         (norm(crackle(rng, dur, 14, lambda r: click_grain(r, 900, 4000, 0.002, 0.006, 3, 0.8), tau=0.12)), 0.04, 0.5)]
    return reverb(softclip(mix(dur, *L), 1.2), rng, rt=0.2, wet=0.16, lp_fc=5500.0)


def creeper_rupture(rng, dur):
    """Крипер разрывается: большой разрыв + удар + разлёт + газ."""
    n = n_of(0.3)
    L = [(burst(rng, 110.0, 58.0, 0.06, snap=1.2), 0.0, 1.0),
         (thud(rng, min(dur, 0.45), 90.0, 420.0, 0.07, 0.0015), 0.0, 0.6),
         (norm(bp(rng.standard_normal(n), 150, 500) * env_exp(n, 0.06, 0.002)), 0.0, 0.7),
         (norm(bp(rng.standard_normal(n), 500, 4500) * env_exp(n, 0.05, 0.002)), 0.004, 0.7),
         (norm(spatter(rng, dur, 40, 0.01, min(0.55, dur - 0.1), 0.15, 400.0, 3500.0)), 0.01, 0.6),
         (hiss(rng, dur, 2600, 9000, 0.2, 0.02), 0.01, 0.45)]
    return reverb(softclip(mix(dur, *L), 1.3), rng, rt=0.26, wet=0.2, lp_fc=5000.0)


def cyst_rupture(rng, dur):
    """Киста лопается: колыхание → разрыв → брызги → шипение."""
    L = [(membrane_flap(rng, 0.07, 150.0, 900.0, 30.0, 0.03), 0.0, 0.3),
         (burst(rng, 140.0, 70.0, 0.05), 0.06, 1.0),
         (thud(rng, 0.3, 100.0, 450.0, 0.06, 0.001), 0.06, 0.7),
         (norm(spatter(rng, dur - 0.07, 40, 0.0, min(0.5, dur - 0.13), 0.14, 500.0, 3600.0)), 0.07, 0.8),
         (hiss(rng, dur - 0.07, 3000, 9000, 0.16), 0.07, 0.35),
         (norm(crackle(rng, dur, 16, lambda r: click_grain(r, 800, 3600, 0.002, 0.007, 3, 0.8), tau=0.14)), 0.08, 0.5)]
    return reverb(softclip(mix(dur, *L), 1.2), rng, rt=0.22, wet=0.18, lp_fc=5000.0)


def synapse_rupture(rng, dur):
    """Синапс разрывается: сухой разряд-треск + щелчок + короткое глухое тело."""
    cr = crackle(rng, dur, 50, lambda r: click_grain(r, 900, 5000, 0.0008, 0.003, 2, 0.9, hp_fc=1500), tau=0.10)
    m = n_of(0.05)
    fr = norm(bp(rng.standard_normal(m), 700, 4500) * env_exp(m, 0.010, 0.0004))
    m2 = n_of(0.09)
    bd = norm(bp(rng.standard_normal(m2), 350, 1800) * env_exp(m2, 0.02, 0.0008))
    L = [(norm(cr), 0.0, 0.8), (fr, 0.0, 0.8), (bd, 0.0, 0.9),
         (impact(rng, "chitin", 0.12, scale=1.2, hardness=3.0, click=0.9), 0.0, 0.4),
         (thud(rng, 0.15, 150.0, 520.0, 0.025, 0.001), 0.0, 0.5),
         (norm(grit(rng, dur, 10, 600.0, 3000.0, 0.002, 0.008, 0.03, dur - 0.05, "decay", 0.08, q=2.0)), 0.03, 0.3)]
    return mix(dur, *L)


def synapse_shock(rng, dur):
    """Разряд синапса: короткий сухой треск."""
    cr = crackle(rng, dur, 44, lambda r: click_grain(r, 1500, 7000, 0.0005, 0.0016, 2, 0.9, hp_fc=2500), tau=0.13)
    m = n_of(min(dur, 0.04))
    fr = norm(bp(rng.standard_normal(m), 1200, 7000) * env_exp(m, 0.008, 0.0003))
    m2 = n_of(min(dur, 0.08))
    bd = norm(bp(rng.standard_normal(m2), 400, 2200) * env_exp(m2, 0.016, 0.0006))
    th = thud(rng, min(dur, 0.12), 160.0, 600.0, 0.02, 0.0008)
    return mix(dur, (norm(cr), 0.0, 0.8), (fr, 0.0, 0.7), (bd, 0.0, 0.8), (th, 0.0, 0.4))


def synapse_pulse(rng, dur):
    """Синаптический узел: медленное нарастание низкого тремора и треска → глухой толчок."""
    n = n_of(dur)
    tp = dur * 0.42
    e = env_pts(n, [(0.0, 0.0), (tp, 1.0), (dur * 0.8, 0.7), (dur, 0.0)])
    tr = bp(rng.standard_normal(n), 90, 420) * wander(n, rng, 24.0, 0.15, 1.0) * e
    low = lp(colored(n, rng, 2.0), 140.0) * e
    cr = crackle(rng, dur, 30, lambda r: click_grain(r, 1200, 5500, 0.0006, 0.002, 2, 0.9, hp_fc=2500))
    cr = cr * e
    th = thud(rng, 0.3, 110.0, 420.0, 0.07, 0.004)
    return mix(dur, (norm(tr), 0.0, 1.0), (norm(low), 0.0, 0.45), (norm(cr), 0.0, 0.5), (th, tp, 0.8))


# ───────────────────────────── блоки Улья ─────────────────────────────

def block_break(rng, dur, kind="tear"):
    """Ткань Улья разрывается: tear / pop / crunch. Сухо, без пузырей."""
    L = []
    n = n_of(0.2)
    bd = norm(bp(rng.standard_normal(n), 150, 450) * env_exp(n, 0.05, 0.002))
    if kind == "tear":
        L.append((thud(rng, 0.25, 110.0, 420.0, 0.04, 0.002), 0.0, 0.3))
        L.append((bd, 0.0, 0.7))
        L.append((tear(rng, min(0.42, dur * 0.65), 380, 1900, 105, 42), 0.0, 0.9))
        L.append((norm(grit(rng, dur, 16, 500.0, 3200.0, 0.003, 0.012, 0.02, dur * 0.7, "decay", 0.10, q=2.2,
                              sweep=-0.4)), 0.02, 0.35))
        L.append((norm(spatter(rng, dur, 12, 0.12, dur * 0.8, 0.10)), 0.0, 0.3))
    elif kind == "pop":
        L.append((burst(rng, 125.0, 66.0, 0.055), 0.0, 1.0))
        L.append((bd, 0.0, 0.8))
        L.append((norm(grit(rng, dur, 22, 500.0, 3000.0, 0.003, 0.014, 0.01, dur * 0.7, "decay", 0.10, q=2.2,
                              sweep=-0.4)), 0.01, 0.4))
        L.append((_creak(rng, min(0.25, dur * 0.4), 70.0, 30.0, [380.0, 850.0, 1700.0]), 0.02, 0.4))
        L.append((norm(spatter(rng, dur, 16, 0.05, dur * 0.8, 0.12)), 0.0, 0.35))
    else:  # crunch
        L.append((thud(rng, 0.2, 120.0, 480.0, 0.035, 0.0015), 0.0, 0.35))
        L.append((bd, 0.0, 0.8))
        L.append((norm(crackle(rng, min(0.45, dur * 0.6), 30, lambda r: click_grain(r, 500, 2800, 0.003, 0.010, 3, 0.8,
                                    2.0, 500.0), tau=0.12)), 0.0, 0.5))
        L.append((bone_snap(rng, rng.uniform(800, 1300)), 0.02, 0.45))
        L.append((norm(spatter(rng, dur, 10, 0.1, dur * 0.8, 0.12, 600.0, 3000.0)), 0.0, 0.25))
    return reverb(softclip(mix(dur, *L), 1.25), rng, rt=0.2, wet=0.16, lp_fc=4800.0)


def block_place(rng, dur, kind="soft"):
    """Ткань Улья разрастается: soft / dense / wet."""
    L = []
    if kind == "soft":
        L.append((thud(rng, min(dur, 0.28), 110.0, 440.0, 0.04, 0.003), 0.0, 0.35))
        L.append((norm(bp(rng.standard_normal(n_of(0.2)), 200, 700) * env_exp(n_of(0.2), 0.04, 0.003)), 0.0, 1.2))
        L.append((norm(grit(rng, dur, 16, 400.0, 2200.0, 0.004, 0.016, 0.005, min(0.14, dur * 0.7), "decay", 0.05, q=2.5,
                              sweep=-0.5)), 0.0, 0.9))
        L.append((squelch(rng, min(dur, 0.14), 1300.0, 520.0, 380.0), 0.01, 0.6))
        L.append((_creak(rng, min(0.2, dur * 0.5), 45.0, 90.0, [230.0, 520.0, 1050.0]), 0.02, 0.35))
    elif kind == "dense":
        L.append((impact(rng, "wood", min(dur, 0.3), scale=1.2, hardness=1.4), 0.0, 0.8))
        L.append((thud(rng, min(dur, 0.22), 120.0, 460.0, 0.03, 0.0015), 0.0, 0.25))
        n = n_of(0.15)
        L.append((norm(bp(rng.standard_normal(n), 180, 600) * env_exp(n, 0.03, 0.002)), 0.0, 0.9))
        L.append((norm(crackle(rng, dur, 8, lambda r: click_grain(r, 900, 3200, 0.003, 0.007, 3, 0.7), tau=0.05)), 0.0, 0.3))
        L.append((_creak(rng, min(0.2, dur * 0.5), 40.0, 80.0, [260.0, 600.0, 1200.0]), 0.01, 0.35))
    else:  # wet: низкий «шлёп» 150–400 Гц + короткий отрыв + чавканье
        L.append((slap(rng, dur, 150.0, 650.0, 0.04), 0.0, 1.0))
        L.append((thud(rng, min(dur, 0.2), 120.0, 480.0, 0.03, 0.002), 0.0, 0.3))
        L.append((peel(rng, min(0.1, dur * 0.4), 700.0, 2400.0, attack=0.02, tau=0.04), 0.07, 0.25))
        L.append((norm(grit(rng, dur, 12, 350.0, 2000.0, 0.004, 0.016, 0.0, min(0.15, dur * 0.7), "decay", 0.05, q=2.5,
                              sweep=-0.5)), 0.005, 0.5))
    return reverb(mix(dur, *L), rng, rt=0.20, wet=0.16, lp_fc=4800.0)


# ───────────────────────────── оружие и броня ─────────────────────────────

def _plate(rng, f_lo, f_hi, tau_lo, tau_hi, k=3):
    """Моды пластины: k синусов в f_lo…f_hi, затухание tau_lo…tau_hi, jitter ±1 %."""
    freqs = np.sort(rng.uniform(f_lo, f_hi, k))
    taus = rng.uniform(tau_lo, tau_hi, k)
    return norm(modal(freqs, taus, [1.0, 0.8, 0.6][:k], 0.06, rng))


def deflect(rng, dur, material="bone", long=False):
    """Броня отражает удар: контакт → моды пластины (3.5–10 мс) → скольжение вниз по
    частоте и уровню → тело 300–800 Гц → спад. Звона нет: пластина демпфирована.
    Спектральный пик — 1.6–2.5 кГц (у металла 2.5 кГц, у длинного костяного 2.5–4 кГц)."""
    P = {
        # modes — моды пластины (Гц); tau — их затухание (с); cw/sw — вес щелчка/искры;
        # band — полоса скольжения (от→до, Гц); bf — резонаторы скольжения; bw — вес тела;
        # mid — заполнение 1.2–2.6 кГц; slide — частота срывов (Гц); sd — длительность скольжения (с)
        "chitin": dict(modes=(1400.0, 3600.0), tau=(0.004, 0.007), cw=1.0, sw=0.40, band=(4000.0, 1100.0),
                       bf=(1200.0, 2100.0, 3400.0), body=(320.0, 700.0), bw=0.45, mid=0.5,
                       slide=(420.0, 200.0), sd=0.045),
        "bone":   dict(modes=(1300.0, 3000.0), tau=(0.005, 0.009), cw=0.8, sw=0.30, band=(3200.0, 900.0),
                       bf=(1100.0, 1900.0, 3000.0), body=(300.0, 800.0), bw=0.35, mid=0.5,
                       slide=(360.0, 170.0), sd=0.060),
        "metal":  dict(modes=(2100.0, 6100.0), tau=(0.0035, 0.006), cw=1.2, sw=0.60, band=(6500.0, 2200.0),
                       bf=(1900.0, 3200.0, 5200.0), body=(380.0, 760.0), bw=0.20, mid=0.6,
                       slide=(300.0, 150.0), sd=0.035),
        "glance": dict(modes=(1500.0, 3600.0), tau=(0.004, 0.008), cw=0.8, sw=0.30, band=(3200.0, 800.0),
                       bf=(900.0, 1600.0, 2600.0), body=(300.0, 780.0), bw=0.60, mid=0.4,
                       slide=(300.0, 95.0), sd=0.150),
        "parry":  dict(modes=(1800.0, 4800.0), tau=(0.004, 0.008), cw=0.9, sw=0.35, band=(4200.0, 1200.0),
                       bf=(1200.0, 2200.0, 3600.0), body=(330.0, 760.0), bw=0.50, mid=0.4,
                       slide=(380.0, 190.0), sd=0.070),
    }[material]
    m0, m1 = P["modes"]
    b0, b1 = P["band"]
    bf = list(P["bf"])
    bw, mid, cw, sw = P["bw"], P["mid"], P["cw"], P["sw"]
    if long:      # длинный костяной (блок): ярче и суше, как в прежнем банке
        m0, m1, b0, b1 = m0 * 1.15, m1 * 1.2, b0 * 1.35, b1 * 1.2
        bf = [f * 1.3 for f in bf]
        bw, mid, cw, sw = bw * 0.35, mid * 0.5, cw * 1.2, sw * 1.3
    sd = P["sd"] * (2.0 if long else 1.0)
    L = []
    # 0 мс: контакт — щелчок 2.2–7 кГц, фронт 0.25 мс, спад 1.2–3.4 мс
    n = n_of(0.012)
    L.append((norm(bp(rng.standard_normal(n + 32), 2200, 7000)[32:] * env_exp(n, rng.uniform(0.0012, 0.0034), 0.00025)),
              0.0, cw))
    # 0–1 мс: моды пластины 1.2–6.1 кГц, затухание 3.5–10 мс
    L.append((_plate(rng, m0, m1, P["tau"][0], P["tau"][1]), 0.0005, 0.9))
    # шумовая искра 3.5–9 кГц, 10 мс — поверх мод, глушит тональность
    n = n_of(0.012)
    L.append((norm(bp(rng.standard_normal(n + 32), 3500, 9000)[32:] * env_exp(n, 0.004, 0.0003)), 0.0005, sw))
    # 4 мс: заполнение 1.2–2.6 кГц — «твёрдое» тело пластины
    n = n_of(0.06)
    L.append((norm(bp(rng.standard_normal(n + 32), 1200, 2600)[32:] * env_exp(n, 0.012, 0.001)), 0.004, mid))
    # 2–4 мс: начало скольжения (частая грануляция) → уходит вниз по частоте и уровню
    n = n_of(sd)
    imp = stick_slip(rng, sd, [(0.0, P["slide"][0]), (sd, P["slide"][1])], jitter=0.65, amp_jit=0.6)
    slide = body(imp, bf, [2.0, 2.0, 1.5], [0.6, 1.0, 0.7])
    band = tv_band(rng.standard_normal(n), track(n, [(0.0, b0), (sd, b1)]), 1500.0)
    sl = (0.8 * norm(slide) + 0.5 * norm(band)) * env_pts(n, [(0.0, 0.0), (0.003, 1.0), (sd * 0.5, 0.6), (sd, 0.0)])
    L.append((norm(sl), 0.003, 1.2 if material == "glance" else 1.0))
    # хвост: тихий скрежет до конца файла (как в прежнем банке): срывы 170→95 Гц, полоса уходит вниз
    td = max(0.08, dur - 0.06)
    n = n_of(td)
    imp = stick_slip(rng, td, [(0.0, P["slide"][1]), (td, 95.0)], jitter=0.5, amp_jit=0.7)
    tf = [900.0, 1700.0, 3000.0] if long else [700.0, 1300.0, 2200.0]
    tail = norm(body(imp, tf, [1.5, 1.5, 1.2], [0.7, 1.0, 0.6]))
    tail = tail * env_exp(n, 0.16 if long else 0.11, 0.01) * env_pts(n, [(0.0, 1.0), (td * 0.8, 1.0), (td, 0.0)])
    L.append((tail, 0.02, 0.4 if long else 0.14))
    # 12–40 мс: тело 300–800 Гц — масса за пластиной
    n = n_of(0.12 if not long else 0.2)
    b = bp(rng.standard_normal(n), P["body"][0], P["body"][1])
    b = b + 0.6 * reson(rng.standard_normal(n), 0.5 * (P["body"][0] + P["body"][1]), 3.0) \
        + 0.4 * reson(rng.standard_normal(n), P["body"][0] * 1.6, 3.0)
    L.append((norm(b * env_exp(n, rng.uniform(0.016, 0.03) * (1.8 if long else 1.0), 0.002)), 0.012, bw))
    if material == "bone":      # кость: крошка
        L.append((norm(crackle(rng, 0.25 if long else 0.12, 14 if long else 9,
                               lambda r: click_grain(r, 1500, 4500, 0.0008, 0.003, 3, 0.7, 1.5, 2000),
                               tau=0.08 if long else 0.04)), 0.006, 0.5))
    if material == "glance":      # второй тихий «тюк» на 118 мс: лезвие ушло в сторону
        n = n_of(0.09)
        L.append((norm(bp(rng.standard_normal(n), 250, 520) * env_exp(n, 0.022, 0.002)), 0.118, 0.4))
    if material == "parry":       # два контакта + плоский скрип
        n = n_of(0.01)
        L.append((norm(bp(rng.standard_normal(n + 32), 2200, 7000)[32:] * env_exp(n, 0.002, 0.00025)), 0.031, 0.5))
        n = n_of(0.07)
        L.append((norm(bp(rng.standard_normal(n), 1400, 4200) * env_pts(n, [(0.0, 0.0), (0.004, 1.0), (0.07, 0.0)])),
                  0.034, 0.6))
    # короткий тёмный хвост помещения (не звон): файл звучит до конца, как в прежнем банке
    return reverb(softclip(mix(dur, *L), 1.6), rng, rt=0.10, wet=0.12, lp_fc=3200.0)


def stab(rng, dur, material="bone"):
    """Оружие втыкается в щит: стоп-импульс → тело 110–900 Гц → «зажим» → микро-треск
    1.3–3.8 кГц (горб, которого нет у плоти) → заклинивание. Низ 110–160 Гц — масса за ударом."""
    P = {"bone": dict(body=(110.0, 900.0), q=2.0, low=150.0, crack=(1300.0, 3800.0), jam=(180.0, 520.0)),
         "chitin": dict(body=(140.0, 1000.0), q=2.2, low=165.0, crack=(1600.0, 3800.0), jam=(220.0, 520.0)),
         "shield": dict(body=(110.0, 700.0), q=1.8, low=140.0, crack=(1300.0, 3000.0), jam=(150.0, 420.0))}[material]
    L = []
    # 0 мс: стоп-импульс — шум 110–2600 Гц, фронт 0.6–1.1 мс, tau 2.2–4.0 мс
    n = n_of(0.02)
    L.append((norm(bp(rng.standard_normal(n + 64), 110, 2600)[64:]
                   * env_exp(n, rng.uniform(0.0022, 0.004), rng.uniform(0.0006, 0.0011))), 0.0, 0.9))
    # 0 мс: тело 110–900 Гц + широкая 300–950 Гц, tau 20–50 мс
    n = n_of(0.18)
    b = bp(rng.standard_normal(n), P["body"][0], P["body"][1]) + 0.7 * bp(rng.standard_normal(n), 300, 950)
    b = b + P["q"] * reson(b, 0.5 * (P["body"][0] + 500.0), P["q"])
    L.append((norm(b * env_exp(n, rng.uniform(0.02, 0.05), 0.001)), 0.0, 0.6))
    # глубокий низ 110–160 Гц — масса за ударом
    n = n_of(0.2)
    L.append((norm(sweep_sine(track(n, [(0.0, P["low"] * 1.15), (0.05, P["low"])])) * env_exp(n, 0.045, 0.002)), 0.0, 0.35))
    # 1–3 мс: упор — короткий «зажим» 140–1100 Гц, 20–32 мс
    n = n_of(0.035)
    L.append((norm(bp(rng.standard_normal(n), 140, 1100) * env_exp(n, 0.012, 0.001)), 0.002, 0.6))
    # 5–30 мс: микро-треск — 5–7 зёрен 1.3–3.8 кГц, 0.4–3 мс, неравномерно
    for _ in range(int(rng.integers(5, 8))):
        L.append((click_grain(rng, P["crack"][0], P["crack"][1], 0.0004, 0.003, modes=2, noise=0.8, hp_fc=1300.0),
                  0.005 + rng.uniform(0.0, 0.025), rng.uniform(0.7, 1.1)))
    n = n_of(0.09)
    L.append((norm(bp(rng.standard_normal(n), 1300, 2500) * env_exp(n, 0.025, 0.002)), 0.004, 0.9))
    n = n_of(0.05)
    L.append((norm(bp(rng.standard_normal(n), 2500, 6000) * env_exp(n, 0.012, 0.001)), 0.004, 0.35))
    # 40–70 мс: доворот/заклинивание — тихий тик
    n = n_of(0.06)
    L.append((norm(bp(rng.standard_normal(n), P["jam"][0], P["jam"][1]) * env_exp(n, 0.014, 0.001)),
              rng.uniform(0.04, 0.07), 0.35))
    return softclip(mix(dur, *L), 1.5)


def scythe_hit(rng, dur, material="bone"):
    """Костяная/окостелая коса наносит удар: плоть (без низа) + стук лезвия."""
    f = hp(flesh_hit(rng, dur, weight=0.9, wet=0.8, crack=0.5, splat=0.7, drip=0.2, low=0.0),
           180.0 if material == "bone" else 120.0)
    ring = (impact(rng, "bone", dur, scale=1.0, hardness=4.0, click=0.9, drop=0.22) if material == "bone"
            else impact(rng, "chitin", dur, scale=0.9, hardness=3.6, click=0.9, drop=0.22))
    return mix(dur, (norm(f), 0.0, 0.75), (ring, 0.0, 0.45))


def scythe_swing(rng, dur, material="bone"):
    """Коса рассекает воздух: резкий взмах с быстрым подъёмом и долгим шуршащим спадом. Без «пения»."""
    n = n_of(dur)
    c = min(0.045, dur * 0.2)
    top = 3200.0 if material == "bone" else 4200.0
    e = env_pts(n, [(0.0, 0.0), (c * 0.5, 0.6), (c, 1.0), (dur * 0.45, 0.45), (dur, 0.0)])
    w = norm(whoosh(rng, dur, [(0.0, 700.0), (c, top), (dur * 0.5, 1800.0), (dur, 600.0)], 1600.0)) * e
    w2 = norm(whoosh(rng, dur, [(0.0, 300.0), (c, 1200.0), (dur, 400.0)], 700.0)) \
        * env_pts(n, [(0.0, 0.0), (c, 1.0), (dur * 0.6, 0.5), (dur, 0.0)])
    air = norm(tv_band(rng.standard_normal(n), track(n, [(0.0, 2000.0), (c, top * 1.2), (dur, 1500.0)]), 500.0)) \
        * env_pts(n, [(0.0, 0.0), (c, 1.0), (dur * 0.3, 0.3), (dur, 0.0)])
    g = norm(grit(rng, dur, int(30 * dur), 1500.0, 6000.0, 0.001, 0.004, c, dur * 0.9, "decay", dur * 0.3, q=2.0))
    return mix(dur, (w, 0.0, 0.9), (w2, 0.0, 0.5), (air, 0.0, 0.25), (g, 0.0, 0.3))


def whip(rng, dur):
    """Хлёст: короткий свист с ускорением → резкий щелчок → сухой шуршащий хвост."""
    n = n_of(dur)
    c = min(0.07, dur * 0.25)
    w = whoosh(rng, dur, [(0.0, 700.0), (c, 5200.0), (dur, 1200.0)], 1600.0)
    w = norm(w) * env_pts(n, [(0.0, 0.0), (c * 0.4, 0.3), (c, 1.0), (c + 0.015, 0.15), (dur * 0.6, 0.08), (dur, 0.0)])
    m = n_of(0.03)
    crack = norm(hp(rng.standard_normal(m + 16), 1500)[16:] * env_exp(m, 0.003, 0.0001))
    m2 = n_of(0.08)
    bd = norm(bp(rng.standard_normal(m2), 500, 3500) * env_exp(m2, 0.012, 0.0003))
    snap = impact(rng, "chitin", 0.1, scale=1.8, hardness=3.5, click=0.9)
    tail = norm(grit(rng, dur, int(26 * dur), 1200.0, 5500.0, 0.001, 0.005, c + 0.01, dur * 0.9, "decay", dur * 0.3, q=2.0))
    return mix(dur, (w, 0.0, 0.7), (crack, c, 1.0), (bd, c, 0.8), (snap, c, 0.4), (tail, 0.0, 0.3))


def blade(rng, dur):
    """Клинок скелета: резкий взмах + скрежет + костяной удар. Без звона."""
    n = n_of(dur)
    c = min(0.05, dur * 0.14)
    w = whoosh(rng, dur, [(0.0, 900.0), (c, 4500.0), (dur, 1200.0)], 1800.0) \
        * env_pts(n, [(0.0, 0.0), (c * 0.5, 0.7), (c, 1.0), (dur * 0.5, 0.4), (dur, 0.0)])
    w2 = whoosh(rng, dur, [(0.0, 500.0), (c, 2200.0), (dur, 700.0)], 900.0) \
        * env_pts(n, [(0.0, 0.0), (c, 1.0), (dur * 0.6, 0.4), (dur, 0.0)])
    sc = tv_band(rng.standard_normal(n), track(n, [(0.0, 5200.0), (c, 2600.0), (dur, 1500.0)]), 1500.0)
    sc = sc * env_pts(n, [(0.0, 0.0), (c * 0.5, 1.0), (c * 1.5, 0.5), (dur * 0.7, 0.25), (dur, 0.0)])
    tick = impact(rng, "metal", min(dur, 0.12), scale=2.2, hardness=3.5, click=0.9)
    bone = impact(rng, "bone", 0.2, scale=1.0, hardness=2.5, click=0.8)
    g = norm(grit(rng, dur, int(26 * dur), 1500.0, 6500.0, 0.001, 0.004, c, dur * 0.85, "decay", dur * 0.25, q=2.0))
    return softclip(mix(dur, (norm(w), 0.0, 0.8), (norm(w2), 0.0, 0.6), (norm(sc), 0.0, 0.6), (tick, c, 0.2),
                        (bone, c + 0.008, 0.8), (g, 0.0, 0.3)), 1.3)


def bonecrack(rng, dur):
    """Кости трещат: серия переломов (5–6) с низким телом и крошкой."""
    L = []
    k = int(rng.integers(5, 7))
    step = (dur * 0.62) / k
    t = 0.006
    for _ in range(k):
        L.append((bone_snap(rng, rng.uniform(700, 1700)), t, rng.uniform(0.8, 1.0)))
        n = n_of(0.09)
        L.append((norm(bp(rng.standard_normal(n), 150, 520) * env_exp(n, 0.02, 0.001)), t, 0.9))
        L.append((norm(crackle(rng, 0.07, 6, lambda r: click_grain(r, 1500, 9000, 0.0008, 0.004, 3, 0.9, 2.0, 1500),
                               tau=0.02)), t + 0.002, 0.8))
        t += step * rng.uniform(0.7, 1.3)
    return softclip(mix(dur, *L), 1.3)


def sinew_shield(rng, dur, f0=None):
    """Сухожильный щит: низкая «тягучая» струна + удар + скрип.

    f0 — высота струны; None — случайная из диапазона 150–185 Гц (как в Пакетах 3–4).
    Параметр добавлен для варианта Пакета 5: рецепт почти детерминирован, и одна смена
    зерна даёт копию, поэтому вариант берёт другую высоту струны явно.
    """
    f0 = rng.uniform(150.0, 185.0) if f0 is None else f0
    freqs = f0 * np.array([1.0, 2.02, 3.05, 4.1, 5.2])
    ir = modal(freqs, [0.22, 0.15, 0.10, 0.07, 0.05], [0.7, 0.8, 0.6, 0.4, 0.25], dur, rng, drop=0.06)
    x = excite(ir, rng, contact=0.004, noise=0.4, lp_fc=1500.0)
    th = thump(110.0, 70.0, 0.03, 0.06, min(dur, 0.3))
    m = n_of(min(dur, 0.25))
    cr = norm(body(stick_slip(rng, m / SR, [(0.0, 70.0), (m / SR, 30.0)], 0.2), [600, 1300], [5, 5], [1.0, 0.6]))
    cr = cr * env_pts(m, [(0.0, 0.0), (0.02, 1.0), (m / SR, 0.0)])
    return mix(dur, (norm(x), 0.0, 1.0), (th, 0.0, 0.35), (cr, 0.03, 0.3))


# ───────────────────────────── жидкости, стекло, предметы ─────────────────────────────

def acid_splash(rng, dur):
    """Кислота: шлепок + шипение с потрескиванием + брызги. Без пузырей."""
    n = n_of(dur)
    sl = norm(lp(rng.standard_normal(n), 2200) * env_exp(n, 0.02, 0.001))
    siz = norm(bp(rng.standard_normal(n), 3500, 11000) * wander(n, rng, 30.0, 0.5, 1.0)
               * env_pts(n, [(0.0, 0.0), (0.02, 1.0), (dur * 0.5, 0.45), (dur, 0.0)]))
    cr = norm(crackle(rng, dur, 40, lambda r: click_grain(r, 3000, 9000, 0.0008, 0.002, 2, 0.8, hp_fc=4000), tau=0.2))
    sp = norm(spatter(rng, dur, 30, 0.004, min(dur * 0.6, 0.4), 0.09, 500.0, 3500.0))
    return mix(dur, (sl, 0.0, 0.8), (siz, 0.01, 0.5), (cr, 0.02, 0.3), (sp, 0.004, 0.6))


def vial_break(rng, dur):
    """Флакон: стекло + осколки + шипение (реакция). Без пузырей."""
    shards = norm(crackle(rng, dur, 32, lambda r: click_grain(r, 1800, 8000, 0.002, 0.007, 3, 1.0, 1.5, 2500),
                              tau=0.12))
    crack0 = impact(rng, "glass", min(dur, 0.2), scale=1.0, hardness=7.0, click=0.9, drop=0.12)
    n = n_of(dur)
    fz = norm(bp(rng.standard_normal(n), 5000, 12000) * wander(n, rng, 40.0, 0.3, 1.0)
              * env_pts(n, [(0.0, 0.0), (0.03, 1.0), (dur * 0.5, 0.4), (dur, 0.0)]))
    m = n_of(0.06)
    bd = norm(bp(rng.standard_normal(m), 900, 5000) * env_exp(m, 0.012, 0.0005))
    return mix(dur, (crack0, 0.0, 0.45), (bd, 0.0, 0.9), (shards, 0.004, 0.8), (fz, 0.03, 0.6))


def grenade_throw(rng, dur):
    """Брошена пустульная граната: влажный взмах + вязкое хлюпанье."""
    n = n_of(dur)
    c = dur * 0.45
    w = whoosh(rng, dur, [(0.0, 300.0), (c, 1300.0), (dur, 400.0)], 700.0) * env_bell(n, c, c)
    fr = friction(rng, dur, 28.0, 70.0, [250.0, 560.0, 1150.0], q=3.5, jitter=0.6, noise=0.6)
    fr = norm(fr) * env_bell(n, c, c)
    return mix(dur, (norm(w), 0.0, 0.8), (fr, 0.0, 0.6))


def grenade_impact(rng, dur):
    """Пустульная граната лопается: разрыв + брызги + шипение."""
    L = [(burst(rng, 210.0, 120.0, 0.05), 0.0, 1.0),
         (thud(rng, min(dur, 0.25), 140.0, 560.0, 0.045, 0.001), 0.0, 0.6),
         (norm(spatter(rng, dur, 40, 0.01, min(0.6, dur - 0.1), 0.15, 500.0, 3600.0)), 0.01, 0.7),
         (hiss(rng, dur, 3000, 9500, 0.22, 0.02), 0.01, 0.3)]
    return reverb(hp(softclip(mix(dur, *L), 1.2), 110.0), rng, rt=0.22, wet=0.18, lp_fc=5000.0)


def dart_hit(rng, dur):
    """Дротик попал: лёгкий удар по плоти + щелчок."""
    f = flesh_hit(rng, dur, weight=0.3, wet=0.6, crack=0.1, splat=0.5, drip=0.2, low=0.0)
    tick = impact(rng, "chitin", min(dur, 0.15), scale=1.8, hardness=3.5, click=0.9)
    return mix(dur, (f, 0.0, 0.9), (tick, 0.0, 0.6))


def inoculator_fire(rng, dur):
    """Инокулятор: глухой механический «тук» + короткий выхлоп воздуха + щелчок клапана."""
    bd = thud(rng, min(dur, 0.18), 140.0, 650.0, 0.03, 0.001)
    m = n_of(min(dur, 0.22))
    air = norm(lp(hp(rng.standard_normal(m), 1200), 8000) * env_exp(m, 0.05, 0.003))
    click = impact(rng, "metal", 0.08, scale=2.4, hardness=3.5, click=0.9)
    m2 = n_of(min(dur, 0.3))
    jet = norm(tv_band(rng.standard_normal(m2), track(m2, [(0.0, 2200.0), (m2 / SR, 800.0)]), 1200.0)
               * env_exp(m2, 0.06, 0.004))
    th = thump(180.0, 110.0, 0.02, 0.03, 0.12)
    return mix(dur, (bd, 0.0, 1.0), (air, 0.004, 0.5), (click, 0.0, 0.35), (jet, 0.02, 0.4), (th, 0.0, 0.2))


def purifier_ignite(rng, dur, lamp=False):
    """Очиститель/лампа зажигается: «фух» + слабый гул + трепет пламени с треском."""
    n = n_of(dur)
    t = np.arange(n) / SR
    th = thud(rng, min(dur, 0.3), 110.0, 450.0, 0.05, 0.004)
    wh = norm(lp(rng.standard_normal(n), 2600) * env_pts(n, [(0.0, 0.0), (0.03, 1.0), (dur * 0.4, 0.5), (dur, 0.0)]))
    f0 = 110.0 * (1.0 + 0.25 * np.exp(-t / 0.15))
    hum = sum(a * np.sin(TAU * np.cumsum(f0 * k) / SR + p)
              for k, a, p in [(1, 0.6, 0.0), (2, 1.0, 0.7), (3, 0.7, 1.9), (4, 0.35, 2.6), (5, 0.2, 0.4)])
    hum = norm(hum * (1.0 + 0.5 * wander(n, rng, 14.0, -1.0, 1.0))) \
        * env_pts(n, [(0.0, 0.0), (0.08, 0.6), (dur * 0.5, 1.0), (dur, 0.0)])
    flut = norm(bp(rng.standard_normal(n), 2500, 8000) * wander(n, rng, 23.0, 0.2, 1.0)
                * env_pts(n, [(0.0, 0.0), (0.1, 1.0), (dur, 0.0)]))
    roar = norm(bp(colored(n, rng, 1.0), 180, 900) * wander(n, rng, 9.0, 0.3, 1.0)
                * env_pts(n, [(0.0, 0.0), (0.04, 1.0), (dur * 0.6, 0.6), (dur, 0.0)]))
    cr = norm(crackle(rng, dur, int(30 * dur), lambda r: click_grain(r, 1500, 7000, 0.0008, 0.003, 2, 0.8, hp_fc=2500)))
    click = impact(rng, "metal", 0.08, scale=3.0, hardness=3.5, click=0.9)
    ting = impact(rng, "glass", min(dur, 0.3), scale=1.2, hardness=2.0)
    L = [(th, 0.0, 0.3), (wh, 0.0, 1.0), (roar, 0.0, 0.8), (hum, 0.02, 0.22), (flut, 0.03, 0.5), (cr, 0.03, 0.3),
         (click, 0.0, 0.4)]
    if lamp:
        L.append((ting, 0.01, 0.3))
    return mix(dur, *L)


def purifier_loop(rng, dur, loop_len=None):
    """Очиститель работает: слабый гул + рёв и шипение пламени с треском (круговая петля длиной loop_len)."""
    n = n_of(dur)
    t = np.arange(n) / SR
    L0 = loop_len or dur
    nl = n_of(L0)

    def q(f):          # частота кратна 1/L0 → гул периодичен и петля бесшовна
        return round(f * L0) / L0

    hum = sum(a * np.sin(TAU * q(100.0 * k) * t + p)
              for k, a, p in [(1, 0.6, 0.0), (2, 1.0, 0.7), (3, 0.7, 1.9), (4, 0.35, 2.6), (5, 0.2, 0.4)])
    hum *= 1.0 + 0.35 * np.sin(TAU * q(0.8) * t)
    roar = bp(colored(n, rng, 1.0), 160, 900) * wander_loop(n, rng, nl, 2.0, 14.0, 0.35, 1.0)
    air = bp(colored(n, rng, 1.0), 1800, 7000) * wander_loop(n, rng, nl, 4.0, 30.0, 0.3, 1.0)
    tick = crackle(rng, dur, int(14 * dur), lambda r: click_grain(r, 2000, 7000, 0.0008, 0.002, 2, 0.8, hp_fc=3000))
    return norm(hum) * 0.18 + norm(roar) * 0.7 + norm(air) * 0.4 + norm(tick) * 0.2


# ───────────────────────────── сердце ─────────────────────────────

def heart_thump(rng, f=96.0, tau=0.06, dur=0.32):
    """Один удар сердца: низ + «стук» в середине (чтобы слышать на малом динамике), сатурация."""
    x = thump(f * 1.5, f, 0.02, tau, dur, attack=0.005, h2=0.6, h3=0.3)
    n = n_of(dur)
    b = norm(bp(rng.standard_normal(n), 150, 600) * env_exp(n, tau * 0.7, 0.004))
    k = norm(modal([f * 2.1, f * 3.3, f * 4.6], [0.03, 0.02, 0.012], [1.0, 0.6, 0.3], dur, rng))
    return softclip(norm(0.7 * x + 1.3 * b + 0.8 * k), 1.6)


def rev_swell(rng, dur, f=70.0):
    """Реверсированное сердцебиение (Гленн Стаффорд, SC2): удар, пущенный наоборот, — нарастание перед ударом."""
    x = heart_thump(rng, f, 0.09, dur)[::-1]
    d = len(x) / SR
    return lp(x, 420.0) * env_pts(len(x), [(0.0, 0.0), (d * 0.5, 0.6), (d, 1.0)])


def heart_knock(rng, f=520.0, tau=0.03, dur=0.16):
    """Короткий «стук» в середине (400–1200 Гц) — вторая фаза удара сердца."""
    n = n_of(dur)
    b = norm(bp(rng.standard_normal(n), 380, 1100) * env_exp(n, tau, 0.003))
    k = norm(modal([f, f * 1.62, f * 2.4], [tau * 0.9, tau * 0.6, tau * 0.4], [1.0, 0.6, 0.3], dur, rng))
    return norm(0.8 * b + 0.7 * k)


def heartbeat_loop(rng, dur):
    """Сердцебиение: «тук-стук-стук» … «тук-стук-стук» (как в прежнем банке), под ним — гул тела."""
    n = n_of(dur)
    L = [(heart_thump(rng, 84.0, 0.075), 0.022, 1.0),
         (heart_knock(rng, 520.0, 0.028), 0.088, 0.55),
         (heart_knock(rng, 430.0, 0.03), 0.139, 0.33),
         (heart_thump(rng, 92.0, 0.07), 0.385, 0.55),
         (heart_knock(rng, 560.0, 0.028), 0.443, 0.40),
         (heart_knock(rng, 450.0, 0.03), 0.474, 0.28),
         (rumble(rng, dur, env=env_pts(n, [(0.0, 0.4), (dur * 0.5, 1.0), (dur, 0.4)])), 0.0, 0.15)]
    return lp(reverb(mix(dur, *L), rng, rt=0.7, wet=0.25, lp_fc=1400.0), 1600)


def heart_pulse(rng, dur):
    """Пульсирующее сердце бьёт: короткое реверсированное нарастание → сильный удар со «стуком»,
    ударом массы и сухим откликом ткани."""
    t0 = min(0.07, dur * 0.15)
    L = [(rev_swell(rng, t0 + 0.02), 0.0, 0.45),
         (heart_thump(rng, 90.0, 0.08, min(dur, 0.4)), t0, 1.0),
         (low_hit(rng, 48.0, min(0.5, dur * 0.8)), t0, 0.3),
         (heart_knock(rng, 470.0, 0.035, 0.2), t0 + 0.035, 0.65),
         (membrane_flap(rng, min(dur, 0.4), 140.0, 700.0, 22.0, 0.10), t0 + 0.01, 0.4),
         (_creak(rng, min(0.25, dur * 0.5), 50.0, 25.0, [260.0, 600.0, 1200.0]), t0 + 0.03, 0.25)]
    return lp(mix(dur, *L), 2500)


def hive_heartbeat(rng, dur):
    """Сердцебиение Улья: реверсированное нарастание и гул тела → два удара → долгий сухой отклик."""
    n = n_of(dur)
    sw = rev_swell(rng, 0.5, 64.0)
    m = n_of(min(dur - 0.55, 1.0))
    wet = norm(bp(rng.standard_normal(m), 500, 2600) * env_exp(m, 0.16, 0.01))
    td = max(0.3, dur - 0.6)
    tail = _creak(rng, td, 55.0, 14.0, [210.0, 480.0, 980.0])
    L = [(heart_thump(rng, 86.0, 0.09, 0.45), 0.5, 1.0), (heart_thump(rng, 104.0, 0.075, 0.4), 0.54, 0.8),
         (heart_knock(rng, 480.0, 0.04, 0.25), 0.505, 1.2), (heart_knock(rng, 560.0, 0.035, 0.25), 0.545, 1.1),
         (wet, 0.55, 0.4), (tail, 0.58, 0.6),
         (norm(spatter(rng, td, 16, 0.05, td - 0.05, 0.5, 500.0, 2600.0)), 0.58, 0.3),
         (sw, 0.0, 0.45),
         (rumble(rng, dur, env=env_pts(n, [(0.0, 0.3), (0.5, 1.0), (dur, 0.0)])), 0.0, 0.25)]
    return lp(mix(dur, *L), 5000)


# ───────────────────────────── тревога, «глаз» ─────────────────────────────

def hive_alarm(rng, dur):
    """Тревога Улья: пять слогов-зовов с восходящим глиссандо (как «крик» Зергов), ускоряющаяся сухая
    трещотка с шипением, гул тела."""
    n = n_of(dur)
    L = []
    voc = syllables(rng, dur, 5, 210.0, (380.0, 820.0, 1700.0), contour="rise", syl=(0.16, 0.26),
                    attack=(0.02, 0.06), t0=0.01, t1=dur * 0.96, gurgle=0.5, gullet_=0.35, wet=0.5, hiss_=0.35,
                    chitter_=0.5, tone=0.45, sub=0.25)
    L.append((norm(voc), 0.0, 1.0))
    t0 = 0.004
    gap = dur * 0.16
    k = 0
    while t0 < dur - 0.08 and k < 9:
        d = min(gap * 0.62, dur - t0 - 0.01)
        m = n_of(d)
        e = env_pts(m, [(0.0, 0.0), (0.006, 1.0), (d * 0.6, 0.7), (d, 0.0)])
        imp = stick_slip(rng, d, [(0.0, 90.0), (d, 55.0)], 0.35, 0.6)
        rt = body(imp, [380.0, 820.0, 1700.0], [3.0, 2.5, 2.0], [1.0, 0.8, 0.5]) * e
        L.append((norm(rt), t0, 0.9))
        h = bp(rng.standard_normal(m), 1800, 7500) * e * wander(m, rng, 26.0, 0.3, 1.0)
        L.append((norm(h), t0, 0.5))
        tr = rasp(rng, d, 38.0, [(300.0, 240.0, 1.0), (700.0, 320.0, 0.8), (1500.0, 460.0, 0.45)], jitter=0.9, drop=0.3,
                  drift=0.3, breath=0.3, env=e)
        L.append((tr, t0, 0.5))
        t0 += gap
        gap *= 0.93
        k += 1
    cr = norm(crackle(rng, dur, int(40 * dur), lambda r: click_grain(r, 1500, 6500, 0.0008, 0.003, 2, 0.9, hp_fc=2500)))
    L.append((cr, 0.0, 0.25))
    L.append((rumble(rng, dur, env=env_pts(n, [(0.0, 0.4), (dur * 0.5, 1.0), (dur, 0.0)])), 0.0, 0.2))
    return reverb(mix(dur, *L), rng, rt=0.3, wet=0.2, lp_fc=4500.0)


def eye_screech(rng, dur):
    """Улей-глаз: ускоряющийся стрекот, нарастающий визг с восходящим глиссандо, шипение, толчки, глотка."""
    n = n_of(dur)
    L = []
    d = dur * 0.85
    ck = chitter(rng, d, rate=(18.0, 95.0), res=(520.0, 1150.0, 2300.0), q=3.0, jitter=0.3,
                 env=env_pts(n_of(d), [(0.0, 0.0), (0.03, 0.6), (d * 0.7, 1.0), (d, 0.0)]))
    L.append((ck, 0.0, 0.9))
    ck2 = chitter(rng, d, rate=(9.0, 33.0), res=(310.0, 700.0, 1500.0), q=2.5, jitter=0.45,
                  env=env_pts(n_of(d), [(0.0, 0.0), (0.05, 0.5), (d * 0.75, 1.0), (d, 0.0)]))
    L.append((ck2, 0.0, 0.6))
    voc = syllables(rng, dur, 3, 260.0, (520.0, 1150.0, 2300.0), contour="rise", syl=(0.3, 0.5),
                    attack=(0.05, 0.15), t0=0.05, t1=dur * 0.92, gurgle=0.6, gullet_=0.5, wet=1.0, hiss_=0.4,
                    chitter_=0.4, tone=0.45, sub=0.3)
    L.append((norm(voc), 0.0, 0.9))
    hs = bp(rng.standard_normal(n), 2000, 9000) * wander(n, rng, 14.0, 0.15, 1.0)
    hs = hs * env_pts(n, [(0.0, 0.0), (0.04, 0.5), (d * 0.8, 1.0), (dur, 0.0)])
    L.append((norm(hs), 0.0, 0.7))
    for i, tq in enumerate((0.02, 0.38, 0.86, 1.25)):
        if tq < dur - 0.3:
            L.append((thud(rng, 0.3, 120.0, 520.0, 0.05, 0.003), tq, 0.45 - 0.07 * i))
    td = min(0.35, dur * 0.2)
    L.append((friction(rng, td, 110.0, 40.0, [420.0, 950.0, 1900.0], q=3.0, jitter=0.6, noise=0.7)
              * env_pts(n_of(td), [(0.0, 0.0), (0.01, 1.0), (td, 0.0)]), d * 0.85, 0.6))
    L.append((rumble(rng, dur, env=env_pts(n, [(0.0, 0.3), (d * 0.8, 1.0), (dur, 0.0)])), 0.0, 0.2))
    return reverb(softclip(mix(dur, *L), 1.3), rng, rt=0.3, wet=0.2, lp_fc=6000.0)
