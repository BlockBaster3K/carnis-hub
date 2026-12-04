# -*- coding: utf-8 -*-
"""Рецепты материалов: плоть, кость, хитин, металл, стекло, жидкость, мембраны.

Каждый рецепт возвращает массив (любой длины); build.py подгоняет длительность,
громкость и пик под паспорт прежнего файла.
"""
import math

import numpy as np

from .core import (SR, TAU, body, bp, bubbles, click_grain, colored, crackle, env_bell, env_exp, env_pts,
                   excite, formants, glottal, hp, lp, mix, modal, n_of, norm, reson, reverb, softclip,
                   stick_slip, sweep_sine, thump, track, tv_band, whoosh)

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


def impact(rng, material, dur, scale=1.0, hardness=1.0):
    """Удар по материалу: моды + импульс силы + щелчок контакта."""
    m = MATERIALS[material]
    k = len(m["freqs"])
    freqs = np.asarray(m["freqs"], dtype=float) * scale * (1.0 + 0.04 * rng.standard_normal(k))
    taus = np.asarray(m["taus"], dtype=float) / hardness
    ir = modal(freqs, taus, m["amps"], dur, rng, drop=0.02 * min(hardness, 3.0))
    x = excite(ir, rng, contact=m["contact"] / max(hardness, 0.5), noise=0.5)
    x = lp(x, m["lp"])
    nb = n_of(0.006)
    c = hp(rng.standard_normal(nb + 16), 2000)[16:] * env_exp(nb, 0.0012, 0.0001)
    x[:nb] += 0.4 * norm(c)
    return norm(x)


def bone_snap(rng, f=900.0):
    """Перелом кости: щелчок + три моды."""
    freqs = np.array([f, f * 2.3, f * 3.9]) * (1.0 + 0.08 * rng.standard_normal(3))
    ir = modal(freqs, [0.012, 0.007, 0.004], [1.0, 0.6, 0.35], 0.09, rng, drop=0.03)
    x = excite(ir, rng, contact=0.0006, noise=0.8)
    nb = n_of(0.02)
    nz = hp(rng.standard_normal(nb + 16), 2500)[16:] * env_exp(nb, 0.003, 0.0002)
    x[:nb] += 0.5 * norm(nz)
    return norm(x)


# ───────────────────────────── плоть ─────────────────────────────

def _bed(rng, dur, fc=420.0, hold=0.85):
    """Внутренний фон («Волна 8», слой 8): низкий шум LP fc — файл не замолкает до конца."""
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

    attack/tau (с) — атака и спад по «Волне 2»: атака 20 мс (медленная!), спад 55 мс.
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


def pop(rng, f0=260.0, f1=700.0, tau=0.04):
    """Лопание пузыря/пустулы: крупный пузырёк с ростом тона + хлопок."""
    n = n_of(max(0.08, 6.0 * tau))
    t = np.arange(n) / SR
    f = f0 + (f1 - f0) * (1.0 - np.exp(-t / (tau * 0.6)))
    x = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / tau)
    a = max(2, int(0.001 * SR))
    x[:a] *= np.linspace(0.0, 1.0, a)
    nb = n_of(0.012)
    c = bp(rng.standard_normal(nb + 16), 800, 5000)[16:] * env_exp(nb, 0.002, 0.0002)
    x[:nb] += 0.6 * norm(c)
    return norm(x)


def hiss(rng, dur, lo=3000.0, hi=9000.0, tau=0.15, attack=0.01):
    n = n_of(dur)
    return norm(bp(rng.standard_normal(n), lo, hi) * env_exp(n, tau, attack))



def wet_slap(rng, dur=0.3):
    """Влажный шлепок: низко-средний шлепок + короткое скопление пузырьков."""
    n = n_of(dur)
    s = bp(rng.standard_normal(n), 160, 700) * env_exp(n, 0.035, 0.002)
    b = bubbles(rng, dur, 14, 250, 1300, 0.0, min(dur, 0.14), "decay", 0.04, visc=2.0, f_tilt=0.6)
    return norm(norm(s) + 0.7 * norm(b))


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
    """Удар по плоти («Волна 2»): низ 110→58 Гц, шлёпок 180–800 Гц, хруст, всплеск через 12 мс,
    «догоняющий» влажный шлепок через 100 мс, влажный хвост и внутренний фон до конца файла.
    low — вес низкого слоя (0 — без низа, для ударов по кости/хитину)."""
    L = []
    # 1. низ: 110→58 Гц, спад 130 мс, LP 240 Гц (медленный уход частоты: энергия в 60–125 Гц)
    if low > 0:
        L.append((lp(thump(110.0 + 10.0 * (weight - 1.0), 58.0, 0.07, 0.13, min(dur, 0.55), attack=0.002, h2=0.4, h3=0.15),
                    240.0), 0.0, (0.3 + 0.15 * weight) * low))
    # 2. шлёпок 180–800 Гц, спад 70 мс
    n = n_of(0.3)
    L.append((norm(bp(rng.standard_normal(n), 180, 800) * env_exp(n, 0.07, 0.001)), 0.0, 1.6))
    # 3а. хруст 300–1400 Гц, 35 мс
    n = n_of(0.12)
    L.append((norm(bp(rng.standard_normal(n), 300, 1400) * env_exp(n, 0.035, 0.001)), 0.0, 0.9))
    # 3б. всплеск 700–6000 Гц через 12 мс, спад 60 мс
    n = n_of(0.25)
    L.append((norm(bp(rng.standard_normal(n), 700, 6000) * env_exp(n, 0.06, 0.003)), 0.012, 0.45 * splat))
    if crack > 0:
        for _ in range(int(rng.integers(2, 5))):
            g = click_grain(rng, 900, 3600, 0.004, 0.009, modes=3, noise=0.6)
            L.append((g, 0.004 + rng.uniform(0.0, 0.035), crack * rng.uniform(0.25, 0.5)))
    if wet > 0:
        # 3в. «догоняющий» влажный шлепок через 100 мс, −8 дБ
        L.append((wet_slap(rng, 0.25), 0.10, 0.4 * wet))
        L.append((norm(bubbles(rng, min(dur, 0.4), int(30 + 15 * wet), 240, 1500, 0.004, 0.2, "decay", 0.07,
                                  visc=1.8, f_tilt=0.6)), 0.0, 0.6 * wet))
        L.append((squelch(rng, min(dur, 0.2), 1500.0, 480.0, 420.0), 0.012, 0.45 * wet))
        if dur > 0.4:
            tail = bubbles(rng, dur - 0.1, 14, 240, 1300, 0.15, dur - 0.04, "decay", 0.28, visc=2.4, f_tilt=0.6)
            L.append((norm(tail), 0.0, 0.35 * wet))
    if drip > 0 and dur > 0.35:
        d = bubbles(rng, dur - 0.1, int(1 + 2 * drip), 700, 2200, 0.2, min(dur - 0.06, 0.45), "decay", 0.12,
                    visc=3.0, amp_jit=0.7)
        L.append((norm(d), 0.0, 0.12 * drip))
    L.append((_bed(rng, dur, 500.0), 0.0, 0.08))
    x = softclip(mix(dur, *L), 1.3)
    return reverb(x, rng, rt=0.22 + 0.04 * (weight - 1.0), wet=0.28, lp_fc=6000.0)




def flesh_hit_deep(rng, dur, kind="axe"):
    """Тяжёлый удар («Волна 8», 8 слоёв): фронт → тон внутрь → мясо → вибрация → всасывание →
    сквозь → грудь → внутренний фон (файл не замолкает до конца)."""
    f0, f1, am_hz, vib_tau = {"axe": (104.0, 76.0, 2.4, 0.17), "crit": (118.0, 80.0, 2.9, 0.15),
                              "blast": (98.0, 80.0, 2.0, 0.20)}[kind]
    mid_w = 1.0 if kind == "blast" else 0.8      # подрыв: больше середины — иначе теряется на малом динамике
    L = []
    # 1 фронт: глухой удар 120–3600 Гц, фронт 2.5 мс, LP 3.0–4.6 к
    n = n_of(0.12)
    L.append((norm(lp(bp(rng.standard_normal(n), 120, 3600), 3000.0) * env_exp(n, 0.018, 0.0025)), 0.0, 1.0))
    # 2 тон внутрь: падение f0→f1 Гц, дрейф ±2 %
    n = n_of(min(dur, 0.75))
    t = np.arange(n) / SR
    fr = (f1 + (f0 - f1) * np.exp(-t / 0.13)) * (1.0 + 0.02 * np.sin(TAU * 3.1 * t + rng.uniform(0, TAU)))
    L.append((norm(sweep_sine(fr) * np.exp(-t / vib_tau)), 0.001, 1.0))
    # 2b низ-середина 85–210 Гц — «тело приняло вес»
    n = n_of(0.35)
    L.append((norm(bp(rng.standard_normal(n), 85, 210) * env_exp(n, 0.09, 0.004)), 0.0, 0.9))
    # 3 мясо 180–1000 Гц, короткий глухой всплеск
    n = n_of(0.2)
    L.append((norm(bp(rng.standard_normal(n), 180, 1000) * env_exp(n, 0.04, 0.003)), 0.006, 0.6))
    # 3b плотное мясо 120–560 Гц, гаснет за 0.30 с
    n = n_of(min(dur, 0.5))
    L.append((norm(bp(rng.standard_normal(n), 120, 560) * env_exp(n, 0.13, 0.006)), 0.006, mid_w))
    # 4 вибрация 75–300 Гц, AM 2.0–2.9 Гц, гаснет последней
    n = n_of(min(dur, 0.7))
    t = np.arange(n) / SR
    vib = bp(rng.standard_normal(n), 75, 300) * (0.55 + 0.45 * np.sin(TAU * am_hz * t + rng.uniform(0, TAU))) \
        * np.exp(-t / (vib_tau * 1.3))
    L.append((norm(vib), 0.02, 0.7))
    # 4b мокрый верх 1400–3800 Гц, 100 мс
    n = n_of(0.2)
    L.append((norm(bp(rng.standard_normal(n), 1400, 3800) * env_exp(n, 0.035, 0.004)), 0.014, 0.2))
    # 5 всасывание 280–1500 Гц, полоса ползёт вверх-вниз
    n = n_of(max(0.1, min(dur - 0.1, 0.4)))
    d = n / SR
    L.append((norm(tv_band(rng.standard_normal(n), track(n, [(0.0, 500.0), (d * 0.5, 1300.0), (d, 380.0)]), 400.0)
                   * env_pts(n, [(0.0, 0.0), (0.04, 1.0), (d, 0.0)])), 0.09, 0.25))
    # 6 сквозь 1700–3400 Гц, 40 мс
    n = n_of(0.08)
    L.append((norm(bp(rng.standard_normal(n), 1700, 3400) * env_exp(n, 0.014, 0.002)), 0.008,
              0.4 if kind == "crit" else 0.25))
    # 7 грудь 120–330 Гц
    n = n_of(0.3)
    L.append((norm(bp(rng.standard_normal(n), 120, 330) * env_exp(n, 0.08, 0.003)), 0.0,
              0.9 if kind == "blast" else 0.7))
    # 8 внутренний фон: LP 420 — файл не замолкает до конца
    L.append((_bed(rng, dur, 420.0, hold=0.88), 0.0, 0.14))
    if kind == "axe":      # кость под лезвием
        L.append((bone_snap(rng, rng.uniform(650, 900)), 0.018, 0.5))
        L.append((bone_snap(rng, rng.uniform(1100, 1500)), 0.05 + rng.uniform(0.0, 0.02), 0.3))
        L.append((tear(rng, min(0.3, dur - 0.1), 500, 2200, 110, 50), 0.03, 0.35))
    elif kind == "crit":   # хруст кости + визг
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
        L.append((norm(bubbles(rng, dur - 0.3, 18, 400, 2400, 0.2, dur - 0.06, "decay", 0.3, visc=1.8, f_tilt=0.6)),
                  0.0, 0.3))
    x = softclip(mix(dur, *L), 1.4)
    return reverb(x, rng, rt=0.28, wet=0.2, lp_fc=4200.0)


def dismember(rng, dur, kind="limb"):
    """Отсечение («Волна 8»): напряжение → пик на 60–140 мс → разрыв и каскад трещин → падение
    частей → вытекание до конца файла. Занимает 400–4000 Гц."""
    from .recipes_env import creak
    t0 = 0.06 + rng.uniform(0.0, 0.03)          # пик стоит на 60–140 мс от начала: сначала причина
    L = []
    # Ф0 напряжение: скрип 300–1300 Гц + суб
    L.append((creak(rng, t0 + 0.02, 300.0, 1300.0, 40.0, 95.0, 30.0), 0.0, 0.45))
    n = n_of(t0 + 0.06)
    L.append((norm(sweep_sine(track(n, [(0.0, 45.0), (t0, 78.0)]))
                   * env_pts(n, [(0.0, 0.0), (t0 * 0.8, 1.0), (n / SR, 0.0)])), 0.0, 0.2))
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
    elif kind == "pustule":   # пустула: хлопок + шипение + брызги
        L.append((pop(rng, 240.0, 620.0, 0.045), t0 + 0.03, 0.8))
        L.append((hiss(rng, min(0.6, dur * 0.5), 3000, 9000, 0.16), t0 + 0.04, 0.4))
        L.append((norm(bubbles(rng, 0.7, 40, 500, 3500, 0.05, 0.55, "decay", 0.14, visc=1.4)), t0 + 0.05, 0.7))
    elif kind == "sinew":     # сухожилие: тягучий разрыв без отрыва
        L.append((tear(rng, min(0.8, dur * 0.6), 500, 2600, 150, 45), t0 + 0.04, 1.0))
        L.append((squelch(rng, 0.5, 1700, 380, 420), t0 + 0.10, 0.6))
        L.append((norm(bubbles(rng, 0.6, 30, 300, 1700, 0.1, 0.55, "decay", 0.2, visc=2.6)), t0 + 0.10, 0.6))
    elif kind == "plate":     # пластина: хитиновый треск + удар
        L.append((impact(rng, "chitin", 0.2, scale=1.1, hardness=1.4), t0 + 0.02, 0.8))
        L.append((norm(crackle(rng, 0.35, 12, lambda r: click_grain(r, 1500, 5500, 0.003, 0.008, 3, 0.7), tau=0.1)),
                  t0 + 0.02, 0.7))
        L.append((tear(rng, min(0.3, dur * 0.3), 600, 2400, 120, 60), t0 + 0.08, 0.6))
    else:                     # конечность: тяжёлый удар + хруст + долгий мокрый хвост
        L.append((bone_snap(rng, rng.uniform(500, 800)), t0 + 0.02, 0.9))
        L.append((bone_snap(rng, rng.uniform(900, 1400)), t0 + 0.07, 0.7))
        L.append((tear(rng, min(0.45, dur * 0.4), 380, 1700, 100, 42), t0 + 0.06, 0.9))
        L.append((norm(bubbles(rng, 0.8, 45, 280, 2200, 0.1, 0.7, "decay", 0.2, visc=2.0, f_tilt=0.4)), t0 + 0.08, 0.7))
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
    # Ф3 вытекание: мокрый шум до 1100 Гц, пульсация 7→2 Гц + гурглы 240→115 Гц — до конца файла
    n = n_of(max(0.2, dur - t0 - 0.12))
    d = n / SR
    puls = 0.6 + 0.4 * np.sin(TAU * np.cumsum(track(n, [(0.0, 7.0), (d, 2.0)])) / SR)
    L.append((norm(lp(rng.standard_normal(n), 1100.0) * puls
                   * env_pts(n, [(0.0, 0.0), (0.08, 1.0), (d * 0.8, 0.7), (d, 0.0)])), t0 + 0.12, 0.3))
    for _ in range(int(rng.integers(3, 8))):
        m = n_of(0.06)
        g = sweep_sine(track(m, [(0.0, 240.0), (0.06, 115.0)])) * env_bell(m, 0.02, 0.03)
        L.append((norm(g), t0 + 0.18 + rng.uniform(0.0, max(0.05, dur - t0 - 0.3)), rng.uniform(0.15, 0.35)))
    L.append((_bed(rng, dur, 420.0, hold=0.9), 0.0, 0.12))
    x = softclip(mix(dur, *L), 1.3)
    return reverb(x, rng, rt=0.32, wet=0.24, lp_fc=4800.0)




def flesh_step(rng, dur, kind="soft"):
    """Шаг по биомассе («Волна 2»): низ (95→62 Гц по ТЗ; в банке П2 основная энергия 80–150 Гц),
    «чвак» 220–900 Гц, микро-хруст 0.8–2.8 кГц, липкий отрыв через 65–110 мс (атака 20 мс)."""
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
        t_peel = 0.065 + rng.uniform(0.0, 0.045)
        L.append((peel(rng, min(0.12, dur - t_peel - 0.01), 900.0, 3800.0 * (1.0 if kind == "soft" else 1.25),
                       attack=0.02, tau=0.055), t_peel, 0.25 * w))
        rt, wet = 0.16, 0.22
    x = softclip(mix(dur, *L), 1.2)
    return reverb(x, rng, rt=rt, wet=wet, lp_fc=5200.0)


# ───────────────────────────── мембраны, пустулы, синапсы ─────────────────────────────

def membrane_wobble(rng, dur, f=110.0, depth=0.2, rate=17.0, tau=0.15):
    """Колыхание мембраны: затухающий тон с вибрато."""
    n = n_of(dur)
    t = np.arange(n) / SR
    fr = f * (1.0 + depth * np.sin(TAU * rate * t) * np.exp(-t / (tau * 1.5)))
    x = (sweep_sine(fr) * np.exp(-t / tau) + 0.6 * sweep_sine(2.0 * fr) * np.exp(-t / (tau * 0.7))
         + 0.3 * sweep_sine(3.0 * fr) * np.exp(-t / (tau * 0.5)))
    a = max(2, int(0.003 * SR))
    x[:a] *= np.linspace(0.0, 1.0, a)
    return norm(x)




def membrane_place(rng, dur):
    """Мембрана натягивается: низкое колыхание + средний «вом» + пузырьки."""
    L = [(thump(120.0, 72.0, 0.03, 0.06, min(dur, 0.3), attack=0.004, h2=0.4), 0.0, 0.5),
         (membrane_wobble(rng, min(dur, 0.45), 96.0, 0.22, 19.0, 0.12), 0.0, 0.8),
         (membrane_wobble(rng, min(dur, 0.35), 192.0, 0.18, 23.0, 0.09), 0.004, 0.4),
         (norm(bubbles(rng, dur, 16, 300, 2000, 0.01, 0.16, "decay", 0.05, visc=1.8, f_tilt=0.4)), 0.0, 0.8),
         (squelch(rng, min(dur, 0.15), 1400.0, 480.0, 380.0), 0.012, 0.8)]
    return reverb(mix(dur, *L), rng, rt=0.16, wet=0.12, lp_fc=4500.0)



def membrane_step(rng, dur):
    """Шаг по мембране: низкое колыхание + «чвак»."""
    L = [(thump(112.0, 66.0, 0.035, 0.065, min(dur, 0.35), attack=0.005, h2=0.4), 0.0, 0.5),
         (membrane_wobble(rng, min(dur, 0.5), 88.0, 0.26, 15.0, 0.14), 0.0, 0.8),
         (membrane_wobble(rng, min(dur, 0.4), 176.0, 0.2, 19.0, 0.10), 0.005, 0.45),
         (norm(bubbles(rng, dur, 18, 320, 2000, 0.01, 0.18, "decay", 0.06, visc=1.8, f_tilt=0.4)), 0.0, 0.8),
         (squelch(rng, min(dur, 0.16), 1500.0, 460.0, 380.0), 0.015, 0.8)]
    return reverb(mix(dur, *L), rng, rt=0.16, wet=0.12, lp_fc=4500.0)


def pustule_burst(rng, dur):
    """Пустула: натяжение → хлопок → брызги → шипение."""
    n = n_of(dur)
    st = sweep_sine(track(n, [(0.0, 260.0), (0.07, 620.0), (0.09, 500.0)])) * env_pts(n, [(0.0, 0.0), (0.05, 0.5), (0.085, 0.0)])
    L = [(norm(st), 0.0, 0.3),
         (pop(rng, 210.0, 640.0, 0.05), 0.085, 1.0),
         (thump(130.0, 75.0, 0.03, 0.06, 0.25, attack=0.003), 0.085, 0.4),
         (norm(bubbles(rng, dur - 0.1, 38, 450, 3600, 0.0, min(0.5, dur - 0.15), "decay", 0.13, visc=1.4)), 0.09, 0.7),
         (hiss(rng, dur - 0.1, 3200, 10000, 0.18, 0.02), 0.09, 0.3)]
    return reverb(softclip(mix(dur, *L), 1.2), rng, rt=0.2, wet=0.16, lp_fc=5500.0)





def creeper_rupture(rng, dur):
    """Крипер разрывается: большой хлопок + удар + разлёт + газ."""
    n = n_of(0.3)
    L = [(pop(rng, 120.0, 300.0, 0.06), 0.0, 1.0),
         (thump(130.0, 80.0, 0.05, 0.10, min(dur, 0.45), attack=0.003, h2=0.3), 0.0, 0.4),
         (norm(bp(rng.standard_normal(n), 150, 500) * env_exp(n, 0.06, 0.002)), 0.0, 0.7),
         (norm(bp(rng.standard_normal(n), 700, 5000) * env_exp(n, 0.05, 0.002)), 0.004, 0.4),
         (norm(bubbles(rng, dur, 46, 250, 3200, 0.01, min(0.55, dur - 0.1), "decay", 0.15, visc=1.5, f_tilt=0.4)),
          0.01, 0.8),
         (hiss(rng, dur, 2600, 9000, 0.2, 0.02), 0.01, 0.45)]
    return reverb(softclip(mix(dur, *L), 1.3), rng, rt=0.26, wet=0.2, lp_fc=5000.0)


def cyst_rupture(rng, dur):
    L = [(membrane_wobble(rng, 0.16, 150.0, 0.25, 24.0, 0.05), 0.0, 0.5),
         (pop(rng, 230.0, 680.0, 0.05), 0.12, 1.0),
         (thump(120.0, 70.0, 0.03, 0.07, 0.3), 0.12, 0.6),
         (norm(bubbles(rng, dur - 0.13, 40, 420, 3200, 0.0, min(0.5, dur - 0.18), "decay", 0.14, visc=1.4)), 0.13, 0.8),
         (hiss(rng, dur - 0.13, 3000, 9000, 0.16), 0.13, 0.25)]
    return reverb(softclip(mix(dur, *L), 1.2), rng, rt=0.22, wet=0.18, lp_fc=5000.0)


def synapse_rupture(rng, dur):
    """Синапс разрывается: разряд + щелчок + влажный хвост."""
    n = n_of(dur)
    t = np.arange(n) / SR
    f = track(n, [(0.0, 2400.0), (0.05, 900.0), (dur, 300.0)])
    zap = np.sign(np.sin(TAU * np.cumsum(f) / SR)) * (0.5 + 0.5 * np.sign(np.sin(TAU * 83.0 * t)))
    zap = lp(zap, 5000) * env_exp(n, 0.05, 0.0005)
    cr = crackle(rng, dur, 34, lambda r: click_grain(r, 2500, 9000, 0.0006, 0.002, 2, 0.9, hp_fc=3500), tau=0.12)
    L = [(norm(zap), 0.0, 0.7), (norm(cr), 0.0, 0.6),
         (impact(rng, "chitin", 0.12, scale=1.7, hardness=2.5), 0.0, 0.6),
         (thump(150.0, 90.0, 0.02, 0.04, 0.15), 0.0, 0.5),
         (norm(bubbles(rng, dur, 16, 500, 2600, 0.03, dur - 0.06, "decay", 0.1, visc=2.0)), 0.03, 0.4)]
    return mix(dur, *L)


def synapse_shock(rng, dur):
    """Разряд синапса: короткое «дзыр»."""
    n = n_of(dur)
    t = np.arange(n) / SR
    f = track(n, [(0.0, 3200.0), (0.03, 1500.0), (dur, 700.0)])
    zap = np.sign(np.sin(TAU * np.cumsum(f) / SR)) * (0.5 + 0.5 * np.sign(np.sin(TAU * 127.0 * t)))
    zap = lp(zap, 6000) * env_exp(n, 0.07, 0.0005)
    cr = crackle(rng, dur, 40, lambda r: click_grain(r, 3000, 10000, 0.0005, 0.0015, 2, 0.9, hp_fc=4000), tau=0.15)
    hum = sweep_sine(np.full(n, 100.0)) * env_exp(n, 0.08, 0.002)
    return mix(dur, (norm(zap), 0.0, 0.7), (norm(cr), 0.0, 0.7), (hum, 0.0, 0.3))


def synapse_pulse(rng, dur):
    """Синаптический узел: низкий «вомп» + тремор + слабый разряд."""
    n = n_of(dur)
    t = np.arange(n) / SR
    f = track(n, [(0.0, 118.0), (0.18, 176.0), (dur, 96.0)])
    w = (sweep_sine(f) + 0.7 * sweep_sine(2.0 * f) + 0.4 * sweep_sine(3.0 * f) + 0.2 * sweep_sine(5.0 * f))
    w = w * env_bell(n, 0.3 * dur, 0.42 * dur)
    w *= 1.0 + 0.3 * np.sin(TAU * 27.0 * t)
    cr = crackle(rng, dur, 18, lambda r: click_grain(r, 2500, 8000, 0.0006, 0.002, 2, 0.9, hp_fc=3500))
    cr *= env_bell(n, 0.3 * dur, 0.4 * dur)
    return mix(dur, (norm(w), 0.0, 1.0), (norm(cr), 0.0, 0.5))


# ───────────────────────────── блоки Улья ─────────────────────────────


def block_break(rng, dur, kind="tear"):
    """Ткань Улья разрывается: tear / pop / crunch."""
    L = []
    n = n_of(0.2)
    body = norm(bp(rng.standard_normal(n), 150, 450) * env_exp(n, 0.05, 0.002))
    if kind == "tear":
        L.append((thump(120.0, 70.0, 0.03, 0.06, 0.25, attack=0.003), 0.0, 0.3))
        L.append((body, 0.0, 0.7))
        L.append((tear(rng, min(0.42, dur * 0.65), 380, 1900, 105, 42), 0.0, 0.9))
        L.append((norm(bubbles(rng, dur, 22, 280, 1500, 0.03, dur * 0.7, "decay", 0.12, visc=2.2, f_tilt=0.6)), 0.03, 0.5))
        L.append((wet_slap(rng, min(0.25, dur * 0.35)), min(0.3, dur * 0.45), 0.4))
    elif kind == "pop":
        L.append((pop(rng, 150.0, 420.0, 0.055), 0.0, 1.0))
        L.append((thump(125.0, 68.0, 0.03, 0.06, 0.25, attack=0.003), 0.0, 0.3))
        L.append((body, 0.0, 0.8))
        L.append((norm(bubbles(rng, dur, 34, 300, 2000, 0.01, dur * 0.7, "decay", 0.12, visc=1.6, f_tilt=0.6)), 0.01, 0.6))
        L.append((squelch(rng, min(0.25, dur * 0.35), 1500.0, 420.0, 420.0), 0.012, 0.4))
    else:  # crunch
        L.append((thump(140.0, 82.0, 0.025, 0.05, 0.2, attack=0.002), 0.0, 0.4))
        L.append((body, 0.0, 0.8))
        L.append((norm(crackle(rng, min(0.45, dur * 0.6), 30, lambda r: click_grain(r, 500, 2800, 0.003, 0.010, 3, 0.8,
                                    2.0, 500.0), tau=0.12)), 0.0, 0.5))
        L.append((bone_snap(rng, rng.uniform(800, 1300)), 0.02, 0.45))
        L.append((norm(bubbles(rng, dur, 18, 300, 1600, 0.03, dur * 0.7, "decay", 0.12, visc=2.2, f_tilt=0.6)), 0.03, 0.45))
    return reverb(softclip(mix(dur, *L), 1.25), rng, rt=0.2, wet=0.16, lp_fc=4800.0)



def block_place(rng, dur, kind="soft"):
    """Ткань Улья разрастается: soft / dense / wet."""
    L = []
    if kind == "soft":
        L.append((thump(130.0, 90.0, 0.035, 0.055, min(dur, 0.28), attack=0.005, h2=0.4), 0.0, 0.4))
        L.append((norm(bp(rng.standard_normal(n_of(0.2)), 200, 700) * env_exp(n_of(0.2), 0.04, 0.003)), 0.0, 1.2))
        L.append((norm(bubbles(rng, dur, 16, 300, 1500, 0.005, 0.14, "decay", 0.05, visc=1.8)), 0.0, 1.2))
        L.append((squelch(rng, min(dur, 0.14), 1300.0, 520.0, 380.0), 0.01, 0.8))
    elif kind == "dense":
        L.append((impact(rng, "wood", min(dur, 0.3), scale=1.2, hardness=1.4), 0.0, 0.8))
        L.append((thump(140.0, 95.0, 0.025, 0.045, min(dur, 0.22), attack=0.002, h2=0.4), 0.0, 0.35))
        n = n_of(0.15)
        L.append((norm(bp(rng.standard_normal(n), 180, 600) * env_exp(n, 0.03, 0.002)), 0.0, 0.9))
        L.append((norm(crackle(rng, dur, 8, lambda r: click_grain(r, 900, 3200, 0.003, 0.007, 3, 0.7), tau=0.05)), 0.0, 0.3))
        L.append((norm(bubbles(rng, dur, 8, 350, 1600, 0.01, 0.15, "decay", 0.05, visc=2.6)), 0.01, 0.4))
    else:  # wet: низкий «шлёп» 150–400 Гц + короткий отрыв
        L.append((wet_slap(rng, dur), 0.0, 1.0))
        L.append((thump(130.0, 80.0, 0.025, 0.045, min(dur, 0.2), attack=0.003, h2=0.4), 0.0, 0.5))
        L.append((peel(rng, min(0.1, dur * 0.4), 700.0, 2400.0, attack=0.02, tau=0.04), 0.07, 0.25))
    return reverb(mix(dur, *L), rng, rt=0.20, wet=0.16, lp_fc=4800.0)


# ───────────────────────────── оружие и броня ─────────────────────────────


def _plate(rng, f_lo, f_hi, tau_lo, tau_hi, k=3):
    """Моды пластины: k синусов в f_lo…f_hi, затухание tau_lo…tau_hi, jitter ±1 %."""
    freqs = np.sort(rng.uniform(f_lo, f_hi, k))
    taus = rng.uniform(tau_lo, tau_hi, k)
    return norm(modal(freqs, taus, [1.0, 0.8, 0.6][:k], 0.06, rng))



def deflect(rng, dur, material="bone", long=False):
    """Броня отражает удар («Волна 10»): контакт → моды пластины (3.5–10 мс) → скольжение вниз по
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
    """Оружие втыкается в щит («Волна 10»): стоп-импульс → тело 110–900 Гц → «зажим» → микро-треск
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
    f = hp(flesh_hit(rng, dur, weight=0.9, wet=0.8, crack=0.5, splat=0.7, drip=0.2, low=0.0), 180.0 if material == "bone" else 120.0)
    ring = (impact(rng, "bone", dur, scale=1.0, hardness=1.5) if material == "bone"
            else impact(rng, "chitin", dur, scale=0.9, hardness=1.2))
    return mix(dur, (norm(f), 0.0, 0.5), (ring, 0.0, 0.7))


def scythe_swing(rng, dur, material="bone"):
    """Коса рассекает воздух: взмах + «пение» лезвия."""
    n = n_of(dur)
    c = 0.45 * dur
    w = whoosh(rng, dur, [(0.0, 500.0), (c, 3200.0 if material == "bone" else 4200.0), (dur, 700.0)], 1400.0)
    w = w * env_bell(n, c, c)
    f = track(n, [(0.0, 2400.0), (c, 3900.0), (dur, 2600.0)])
    sing = sweep_sine(f) * env_bell(n, c, c * 0.8) * (0.12 if material == "bone" else 0.22)
    return norm(w + sing)


def whip(rng, dur):
    """Хлёст: свист с ускорением → резкий щелчок."""
    n = n_of(dur)
    c = dur * 0.55
    w = whoosh(rng, dur, [(0.0, 600.0), (c, 5200.0), (dur, 1500.0)], 1600.0)
    w = norm(w) * env_pts(n, [(0.0, 0.0), (c * 0.8, 0.25), (c, 1.0), (c + 0.02, 0.15), (dur, 0.0)])
    m = n_of(0.03)
    crack = norm(hp(rng.standard_normal(m + 16), 1800)[16:] * env_exp(m, 0.003, 0.0001))
    snap = impact(rng, "chitin", 0.12, scale=2.2, hardness=3.0)
    return mix(dur, (w, 0.0, 0.8), (crack, c, 1.0), (snap, c, 0.5))




def blade(rng, dur):
    """Клинок скелета: взмах + скрежет + костяной удар + короткий «дзынь»."""
    n = n_of(dur)
    c = dur * 0.14
    w = whoosh(rng, dur, [(0.0, 900.0), (c, 4500.0), (dur, 1200.0)], 1800.0) * env_bell(n, c, c * 1.3)
    w2 = whoosh(rng, dur, [(0.0, 500.0), (c, 2200.0), (dur, 700.0)], 900.0) * env_bell(n, c, c * 1.3)
    sc = tv_band(rng.standard_normal(n), track(n, [(0.0, 5200.0), (c, 2600.0), (dur, 1500.0)]), 1500.0)
    sc = sc * env_pts(n, [(0.0, 0.0), (c * 0.5, 1.0), (c * 1.5, 0.5), (dur * 0.7, 0.25), (dur, 0.0)])
    shing = impact(rng, "metal", dur, scale=2.9, hardness=0.9)
    bone = impact(rng, "bone", 0.2, scale=1.0, hardness=1.5)
    return softclip(mix(dur, (norm(w), 0.0, 0.8), (norm(w2), 0.0, 0.6), (norm(sc), 0.0, 0.6), (shing, c, 0.3),
                        (bone, c + 0.008, 0.9)), 1.3)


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


def sinew_shield(rng, dur):
    """Сухожильный щит: низкая «тягучая» струна + удар + скрип."""
    f0 = rng.uniform(150.0, 185.0)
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
    """Кислота: шлепок + пузырьки + шипение с потрескиванием."""
    n = n_of(dur)
    slap = norm(lp(rng.standard_normal(n), 2200) * env_exp(n, 0.02, 0.001))
    b = norm(bubbles(rng, dur, 55, 420, 3600, 0.0, min(dur * 0.6, 0.35), "decay", 0.07, visc=1.1))
    siz = norm(bp(rng.standard_normal(n), 3500, 11000) * env_pts(n, [(0.0, 0.0), (0.02, 1.0), (dur * 0.5, 0.45), (dur, 0.0)]))
    cr = norm(crackle(rng, dur, 30, lambda r: click_grain(r, 3000, 9000, 0.0008, 0.002, 2, 0.8, hp_fc=4000), tau=0.2))
    return mix(dur, (slap, 0.0, 0.7), (b, 0.004, 0.9), (siz, 0.01, 0.4), (cr, 0.02, 0.25))


def vial_break(rng, dur):
    """Флакон: стекло + осколки + жидкость."""
    shards = norm(crackle(rng, dur, 22, lambda r: click_grain(r, 2200, 9500, 0.012, 0.06, 4, 0.3, 0.8, 3000), tau=0.12))
    crack0 = impact(rng, "glass", min(dur, 0.25), scale=1.0, hardness=1.5)
    liq = norm(bubbles(rng, dur, 25, 600, 3200, 0.03, min(dur, 0.4), "decay", 0.1, visc=1.0))
    return mix(dur, (crack0, 0.0, 1.0), (shards, 0.004, 0.8), (liq, 0.03, 0.4))


def grenade_throw(rng, dur):
    """Брошена пустульная граната: влажный взмах + хлюпанье."""
    n = n_of(dur)
    c = dur * 0.45
    w = whoosh(rng, dur, [(0.0, 300.0), (c, 1300.0), (dur, 400.0)], 700.0) * env_bell(n, c, c)
    b = bubbles(rng, dur, 14, 300, 1500, 0.0, dur * 0.8, "flat", visc=2.5)
    return mix(dur, (norm(w), 0.0, 0.8), (norm(b), 0.0, 0.6))


def grenade_impact(rng, dur):
    """Пустульная граната лопается: хлопок + брызги + шипение."""
    L = [(pop(rng, 200.0, 560.0, 0.055), 0.0, 1.0),
         (thump(135.0, 72.0, 0.03, 0.08, 0.3), 0.0, 0.7),
         (norm(bubbles(rng, dur, 44, 420, 3400, 0.01, min(0.6, dur - 0.1), "decay", 0.15, visc=1.4)), 0.01, 0.8),
         (hiss(rng, dur, 3000, 9500, 0.22, 0.02), 0.01, 0.3)]
    return reverb(softclip(mix(dur, *L), 1.2), rng, rt=0.22, wet=0.18, lp_fc=5000.0)


def dart_hit(rng, dur):
    """Дротик попал: лёгкий удар по плоти + щелчок."""
    f = flesh_hit(rng, dur, weight=0.3, wet=0.6, crack=0.1, splat=0.5, drip=0.2)
    tick = impact(rng, "chitin", min(dur, 0.15), scale=1.8, hardness=3.0)
    return mix(dur, (f, 0.0, 0.9), (tick, 0.0, 0.45))


def inoculator_fire(rng, dur):
    """Инокулятор: пневматический «пфф» + клапан + пружина + струя."""
    n = n_of(dur)
    air = norm(lp(hp(rng.standard_normal(n), 1400), 9000) * env_exp(n, 0.045, 0.002))
    click = impact(rng, "metal", 0.1, scale=2.6, hardness=3.0)
    spring = norm(modal([330.0, 665.0, 1010.0], [0.09, 0.05, 0.03], [1.0, 0.5, 0.25], min(dur, 0.3), rng))
    sq = norm(bubbles(rng, dur, 10, 700, 2600, 0.03, min(dur - 0.05, 0.3), "decay", 0.07, visc=1.5))
    th = thump(180.0, 110.0, 0.02, 0.03, 0.12)
    return mix(dur, (air, 0.0, 0.8), (click, 0.0, 0.6), (spring, 0.004, 0.3), (sq, 0.02, 0.5), (th, 0.0, 0.5))


def purifier_ignite(rng, dur, lamp=False):
    """Очиститель/лампа зажигается: «фух» + гул + трепет пламени."""
    n = n_of(dur)
    t = np.arange(n) / SR
    th = thump(120.0, 70.0, 0.05, 0.09, min(dur, 0.4), h2=0.3)
    wh = norm(lp(rng.standard_normal(n), 1800) * env_pts(n, [(0.0, 0.0), (0.03, 1.0), (dur * 0.4, 0.5), (dur, 0.0)]))
    f0 = 110.0 * (1.0 + 0.25 * np.exp(-t / 0.15))
    hum = sum(a * np.sin(TAU * np.cumsum(f0 * k) / SR + p)
              for k, a, p in [(1, 0.6, 0.0), (2, 1.0, 0.7), (3, 0.7, 1.9), (4, 0.35, 2.6), (5, 0.2, 0.4)])
    hum = norm(hum) * env_pts(n, [(0.0, 0.0), (0.08, 0.6), (dur * 0.5, 1.0), (dur, 0.0)])
    flut = norm(bp(rng.standard_normal(n), 2500, 8000) * (0.6 + 0.4 * np.sin(TAU * 23.0 * t))
                * env_pts(n, [(0.0, 0.0), (0.1, 1.0), (dur, 0.0)]))
    click = impact(rng, "metal", 0.08, scale=3.0, hardness=3.5)
    ting = impact(rng, "glass", min(dur, 0.4), scale=1.2, hardness=0.8)
    L = [(th, 0.0, 0.3), (wh, 0.0, 0.8), (hum, 0.02, 0.8), (flut, 0.03, 0.3), (click, 0.0, 0.5)]
    if lamp:
        L.append((ting, 0.01, 0.6))
    return mix(dur, *L)


def purifier_loop(rng, dur, loop_len=None):
    """Очиститель работает: ровный гул + шипение (круговая петля длиной loop_len)."""
    n = n_of(dur)
    t = np.arange(n) / SR
    L0 = loop_len or dur

    def q(f):          # частота кратна 1/L0 → гул периодичен и петля бесшовна
        return round(f * L0) / L0

    hum = sum(a * np.sin(TAU * q(100.0 * k) * t + p)
              for k, a, p in [(1, 0.6, 0.0), (2, 1.0, 0.7), (3, 0.7, 1.9), (4, 0.35, 2.6), (5, 0.2, 0.4)])
    hum *= 1.0 + 0.12 * np.sin(TAU * q(0.8) * t)
    air = bp(colored(n, rng, 1.0), 1800, 7000) * (0.75 + 0.25 * np.sin(TAU * q(11.0) * t))
    tick = crackle(rng, dur, 14, lambda r: click_grain(r, 2500, 7000, 0.0008, 0.002, 2, 0.8, hp_fc=3000))
    return norm(hum) * 0.6 + norm(air) * 0.3 + norm(tick) * 0.12


# ───────────────────────────── сердце ─────────────────────────────


def heart_thump(rng, f=96.0, tau=0.06, dur=0.32):
    """Один удар сердца: низ + «стук» в середине (чтобы слышать на малом динамике)."""
    x = thump(f * 1.5, f, 0.02, tau, dur, attack=0.005, h2=0.6, h3=0.3)
    n = n_of(dur)
    b = norm(bp(rng.standard_normal(n), 150, 600) * env_exp(n, tau * 0.7, 0.004))
    k = norm(modal([f * 2.1, f * 3.3, f * 4.6], [0.03, 0.02, 0.012], [1.0, 0.6, 0.3], dur, rng))
    return norm(0.7 * x + 1.3 * b + 0.8 * k)


def heart_knock(rng, f=520.0, tau=0.03, dur=0.16):
    """Короткий «стук» в середине (400–1200 Гц) — вторая фаза удара сердца."""
    n = n_of(dur)
    b = norm(bp(rng.standard_normal(n), 380, 1100) * env_exp(n, tau, 0.003))
    k = norm(modal([f, f * 1.62, f * 2.4], [tau * 0.9, tau * 0.6, tau * 0.4], [1.0, 0.6, 0.3], dur, rng))
    return norm(0.8 * b + 0.7 * k)



def heartbeat_loop(rng, dur):
    """Сердцебиение: «тук-стук-стук» … «тук-стук-стук» (как в прежнем банке)."""
    L = [(heart_thump(rng, 84.0, 0.075), 0.022, 1.0),
         (heart_knock(rng, 520.0, 0.028), 0.088, 0.55),
         (heart_knock(rng, 430.0, 0.03), 0.139, 0.33),
         (heart_thump(rng, 92.0, 0.07), 0.385, 0.55),
         (heart_knock(rng, 560.0, 0.028), 0.443, 0.40),
         (heart_knock(rng, 450.0, 0.03), 0.474, 0.28)]
    return lp(reverb(mix(dur, *L), rng, rt=0.7, wet=0.25, lp_fc=1400.0), 1600)


def heart_pulse(rng, dur):
    """Пульсирующее сердце бьёт: один сильный удар со «стуком» и влажным откликом."""
    L = [(heart_thump(rng, 90.0, 0.08, min(dur, 0.4)), 0.0, 1.0),
         (heart_knock(rng, 470.0, 0.035, 0.2), 0.035, 0.65),
         (membrane_wobble(rng, min(dur, 0.4), 150.0, 0.18, 14.0, 0.10), 0.01, 0.4),
         (norm(bubbles(rng, dur, 8, 300, 1300, 0.03, min(dur - 0.05, 0.3), "decay", 0.08, visc=2.6)), 0.03, 0.3)]
    return lp(mix(dur, *L), 2500)





def hive_heartbeat(rng, dur):
    """Сердцебиение Улья: нарастающий гул → два удара → долгий влажный отклик."""
    n = n_of(dur)
    t = np.arange(n) / SR
    drone = (0.7 * np.sin(TAU * 49.0 * t) + 0.8 * np.sin(TAU * 73.5 * t + 0.8) + 0.6 * np.sin(TAU * 147.0 * t + 1.7)
             + 0.3 * np.sin(TAU * 220.5 * t + 2.6) + 0.45 * np.sin(TAU * 441.0 * t + 0.5))
    drone = drone * env_pts(n, [(0.0, 0.3), (dur * 0.2, 0.7), (dur * 0.3, 1.0), (dur, 0.0)])
    m = n_of(min(dur - 0.55, 1.0))
    wet = norm(bp(rng.standard_normal(m), 700, 3200) * env_exp(m, 0.18, 0.01))
    L = [(heart_thump(rng, 86.0, 0.09, 0.45), 0.5, 1.0), (heart_thump(rng, 104.0, 0.075, 0.4), 0.54, 0.8),
         (heart_knock(rng, 480.0, 0.04, 0.25), 0.505, 1.2), (heart_knock(rng, 560.0, 0.035, 0.25), 0.545, 1.1),
         (wet, 0.55, 0.5),
         (norm(bubbles(rng, dur - 0.55, 44, 300, 2400, 0.02, dur - 0.6, "decay", 0.7, visc=2.0, f_tilt=0.3)), 0.55, 0.7),
         (norm(bubbles(rng, 0.5, 16, 300, 1800, 0.0, 0.45, "rise", 0.2, visc=2.2)), 0.0, 0.35),
         (norm(drone), 0.0, 0.22)]
    return lp(mix(dur, *L), 5000)


# ───────────────────────────── тревога, крик глаза ─────────────────────────────

def hive_alarm(rng, dur):
    """Тревога Улья: пульсирующий восходящий «вой» с формантами."""
    from .recipes_voice import voice
    n = n_of(dur)
    t = np.arange(n) / SR
    pts = [(0.0, 170.0), (dur * 0.35, 330.0), (dur * 0.7, 300.0), (dur, 210.0)]
    tracks = [[(0.0, 650.0), (dur * 0.5, 1100.0), (dur, 800.0)],
              [(0.0, 1500.0), (dur * 0.5, 2300.0), (dur, 1700.0)],
              [(0.0, 3100.0), (dur, 3300.0), (dur, 3000.0)]]
    y = voice(rng, dur, pts, None, tracks=tracks, bw=(120.0, 180.0, 260.0), fg=(1.0, 0.9, 0.6), alpha=0.8,
              jitter=0.04, shimmer=0.25, sub=0.45, fry=0.05, breath=0.25, chest=0.0,
              amp_pts=[(0.0, 0.0), (0.04, 1.0), (dur * 0.8, 0.9), (dur, 0.0)])
    y = y * (1.0 + 0.35 * np.sin(TAU * 11.0 * t))
    return norm(y)


def eye_screech(rng, dur):
    """Улей-глаз визжит: высокий голос с «булькающей» модуляцией."""
    from .recipes_voice import voice
    n = n_of(dur)
    t = np.arange(n) / SR
    pts = [(0.0, 520.0), (dur * 0.25, 1250.0), (dur * 0.6, 980.0), (dur, 640.0)]
    tracks = [[(0.0, 1500.0), (dur * 0.3, 2400.0), (dur, 1700.0)],
              [(0.0, 3000.0), (dur * 0.3, 3800.0), (dur, 3100.0)],
              [(0.0, 5200.0), (dur * 0.3, 5600.0), (dur, 5000.0)]]
    y = voice(rng, dur, pts, None, tracks=tracks, bw=(220.0, 300.0, 420.0), fg=(1.0, 0.9, 0.6), alpha=0.7,
              jitter=0.06, shimmer=0.3, sub=0.5, fry=0.08, breath=0.3, chest=0.0, fmax=9000.0,
              amp_pts=[(0.0, 0.0), (0.06, 1.0), (dur * 0.75, 0.8), (dur, 0.0)])
    y = y * (1.0 + 0.5 * np.sin(TAU * 31.0 * t))
    br = norm(hp(rng.standard_normal(n), 2500) * env_pts(n, [(0.0, 0.0), (0.1, 1.0), (dur, 0.0)]))
    return norm(y + 0.12 * br)
