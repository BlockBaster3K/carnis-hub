# -*- coding: utf-8 -*-
"""Пакет 7 «Дальнее»: слой охоты и три недостающих материала блоков.

  * `hunt_pulse` — низкий пульсирующий слой, который включается, когда рой преследует игрока.
    Бесшовная петля 8 с: удары массы по сетке 3+3+2 (два раза за петлю), тихие «призрачные»
    пульсы между ними, гул малой секунды с медленным набуханием, полоса «дыхания» в такт
    сетке и редкий стрекот. Всё строится в круговом буфере, поэтому хвост петли равен её началу.
  * `block_break_wet` — мокрый разрыв ткани: тот же разрыв, что у `hive_block_break_01_tear`,
    но с двумя «чваками», каплями и липким отрывом.
  * `block_place_crunch` — постановка окостеневшего блока: сухой костяной стук, треск, щелчок.
  * `flesh_step_dense` — шаг по плотной ткани: низ тяжелее и короче, отрыва почти нет.
"""
import math

import numpy as np

from .core import (SR, TAU, bp, click_grain, crackle, env_bell, env_exp, grit, knock, lp, mix, n_of, norm,
                   place_circ, reverb, rms, softclip, spatter, thump, thud, wander_loop)
from .hive import chitter, low_hit
from .recipes_mat import bone_snap, impact, peel, squelch, tear

# Сетка петли охоты: шаг 0,5 с, 16 шагов. Удары — 3+3+2 (tresillo), два раза за петлю.
HITS = ((0, 1.00), (3, 0.82), (6, 0.72), (8, 0.95), (11, 0.80), (13, 0.70))
GHOSTS = (1, 2, 4, 5, 7, 9, 10, 12, 14, 15)
SKITTER = ((2, 0.9), (5, 0.7), (10, 1.0), (14, 0.6))
# Гул: малая секунда (55 / 58,25 Гц и 110 / 116,5 Гц) и квинта; частоты округляются до кратных 1/T —
# петля бесшовна. Верхние парциалы держат слой слышимым на малом динамике.
DRONE = ((55.0, 0.55), (58.25, 0.35), (82.375, 0.45), (110.0, 0.60), (116.5, 0.45), (164.75, 0.40),
         (220.0, 0.30), (233.125, 0.22))


def _rn(x):
    """Нормировать по RMS (уровень 1)."""
    return x / (rms(x) + 1e-12)


def _circ(fn, x, *args, warm=0.5):
    """Фильтр кругового буфера: прогреть хвостом буфера — стык петли непрерывен.

    Обычный причинный фильтр стартует с нулевым состоянием, поэтому начало буфера отличается от
    его продолжения и на шве петли получается ступенька. Здесь фильтр сначала пропускает
    последние `warm` секунд буфера и только потом сам буфер: выход периодичен.
    """
    k = n_of(warm)
    return fn(np.concatenate([x[-k:], x]), *args)[k:]


def _drum(rng, f, d):
    """Удар массы: низ с двумя гармониками + шумовое тело 40–160 Гц (как `hive.low_hit`, но громче верх)."""
    n = n_of(d)
    x = thump(f * 1.6, f, 0.05, d * 0.35, d, attack=0.03, h2=0.5, h3=0.25)
    return norm(x + 0.5 * norm(bp(rng.standard_normal(n), 40.0, 160.0) * env_exp(n, d * 0.3, 0.03)))


def hunt_pulse(rng, dur, loop_len=None):
    """Слой охоты: низкий пульсирующий слой погони роя (бесшовная петля).

    Строится в круговом буфере длиной `loop_len`: удары ставятся по кругу (`place_circ`), частоты
    гула кратны 1/T, модуляции периодичны (`wander_loop`), шум фильтруется по кругу (`_circ`).
    Хвост файла — копия начала, поэтому `core.loop_xfade` вмешивает идентичный сигнал и шва нет.

    Низ (50–55 Гц) даёт давление, «стук» 150–430 Гц и вторая гармоника делают пульс слышимым
    на малом динамике; верх срезан на 3,6 кГц — слой остаётся низким и не спорит с голосами.
    """
    L0 = float(loop_len or dur)
    nl = n_of(L0)
    step = 0.5
    steps = int(round(L0 / step))
    buf = np.zeros(nl)

    nb = n_of(0.30)
    for s, g in HITS:
        place_circ(buf, _drum(rng, 50.0 if g >= 0.9 else 55.0, 0.80), s * step, g)
        # «стук» без высоты и полоса тела — пульс слышен и на малом динамике
        place_circ(buf, knock(rng, 0.18, 150.0, 430.0, 0.032), s * step + 0.004, 0.70 * g)
        place_circ(buf, norm(bp(rng.standard_normal(nb), 160.0, 520.0) * env_exp(nb, 0.10, 0.006)), s * step, 0.45 * g)
    for s in GHOSTS:
        place_circ(buf, _drum(rng, 82.0, 0.30), s * step, 0.20)
        place_circ(buf, knock(rng, 0.10, 220.0, 520.0, 0.022), s * step + 0.003, 0.14)
    hits = norm(buf)

    t = np.arange(nl) / SR
    T = nl / SR
    dr = np.zeros(nl)
    for f0, a in DRONE:
        fk = round(f0 * T) / T
        dr += a * wander_loop(nl, rng, nl, 0.05, 0.4, 0.35, 1.0) * np.sin(TAU * fk * t + rng.uniform(0.0, TAU))
    dr = _rn(dr) * wander_loop(nl, rng, nl, 0.08, 0.25, 0.55, 1.0)

    air = _rn(_circ(bp, rng.standard_normal(nl), 180.0, 900.0) * wander_loop(nl, rng, nl, 0.1, 0.8, 0.4, 1.0))
    pulse = np.zeros(nl)
    e = env_exp(n_of(step), 0.11, 0.012)
    for s in range(steps):
        place_circ(pulse, e, s * step, 1.0)
    air = air * (0.25 + 0.75 * pulse / pulse.max())

    sk = np.zeros(nl)
    d = 0.36
    for s, g in SKITTER:
        place_circ(sk, chitter(rng, d, rate=(16.0, 34.0), res=(700.0, 1500.0, 2600.0), q=3.0, jitter=0.3,
                               env=env_bell(n_of(d), d * 0.5, d * 0.6)), s * step, g)

    y = hits + 0.26 * dr + 0.34 * air + 0.16 * norm(sk)
    y = _circ(lp, softclip(norm(y), 1.15), 3600.0)
    tail = n_of(dur) - nl
    if tail <= 0:
        return y[:n_of(dur)]
    return np.concatenate([y, y[:tail]])


def block_break_wet(rng, dur):
    """Мокрый разрыв ткани Улья: разрыв + два «чвака» + капли + липкий отрыв. Сухо, без пузырей."""
    n = n_of(0.2)
    bd = norm(bp(rng.standard_normal(n), 150, 450) * env_exp(n, 0.05, 0.002))
    L = [(thud(rng, 0.25, 110.0, 420.0, 0.04, 0.002), 0.0, 0.3),
         (bd, 0.0, 0.7),
         (tear(rng, min(0.40, dur * 0.6), 340, 1700, 95, 38), 0.0, 0.85),
         (squelch(rng, min(0.18, dur * 0.3), 1900.0, 480.0, 420.0), 0.03, 0.75),
         (squelch(rng, min(0.14, dur * 0.22), 1500.0, 420.0, 380.0), min(0.16, dur * 0.25), 0.5),
         (norm(grit(rng, dur, 20, 420.0, 2600.0, 0.004, 0.016, 0.02, dur * 0.7, "decay", 0.10, q=2.2,
                   sweep=-0.4)), 0.02, 0.4),
         (norm(spatter(rng, dur, 22, 0.08, dur * 0.85, 0.10, 700.0, 4200.0, 0.5)), 0.0, 0.5),
         (peel(rng, min(0.12, dur * 0.2), 800.0, 3000.0, attack=0.02, tau=0.05), 0.09, 0.3)]
    return reverb(softclip(mix(dur, *L), 1.25), rng, rt=0.2, wet=0.18, lp_fc=4800.0)


def block_place_crunch(rng, dur):
    """Постановка окостеневшего блока: сухой костяной стук + треск + щелчок перелома."""
    L = [(impact(rng, "bone", min(dur, 0.28), scale=1.1, hardness=1.3), 0.0, 0.8),
         (thud(rng, min(dur, 0.2), 130.0, 520.0, 0.028, 0.0012), 0.0, 0.5),
         (norm(crackle(rng, dur, 12, lambda r: click_grain(r, 700, 3200, 0.003, 0.008, 3, 0.8, 1.5, 600.0),
                       tau=0.06)), 0.004, 0.5),
         (bone_snap(rng, rng.uniform(700.0, 1100.0)), 0.012, 0.4),
         (norm(grit(rng, dur, 10, 600.0, 3000.0, 0.003, 0.012, 0.0, min(0.16, dur * 0.7), "decay", 0.05,
                   q=2.4, sweep=-0.4)), 0.004, 0.3)]
    return reverb(mix(dur, *L), rng, rt=0.14, wet=0.10, lp_fc=5200.0)


def flesh_step_dense(rng, dur):
    """Шаг по плотной ткани: низ 96→68 Гц тяжелее и короче, «чвак» 180–700 Гц, сухой микро-хруст."""
    n1, n2, n3 = n_of(0.2), n_of(0.18), n_of(0.03)
    L = [(lp(thump(96.0, 68.0, 0.07, 0.085, min(dur, 0.34), attack=0.004, h2=0.35), 260.0), 0.0, 0.45),
         (norm(bp(rng.standard_normal(n1), 180, 700) * env_exp(n1, 0.05, 0.003)), 0.0, 1.0),
         (norm(bp(rng.standard_normal(n2), 120, 380) * env_exp(n2, 0.06, 0.004)), 0.0, 0.9),
         (norm(bp(rng.standard_normal(n3), 900, 3000) * env_exp(n3, 0.006, 0.0005)), 0.002, 0.4),
         (norm(grit(rng, min(0.14, dur * 0.4), 9, 500.0, 2600.0, 0.003, 0.012, 0.0, min(0.14, dur * 0.4) * 0.8,
                   "decay", 0.04, q=2.6, sweep=-0.4)), 0.005, 0.3)]
    return reverb(softclip(mix(dur, *L), 1.3), rng, rt=0.12, wet=0.14, lp_fc=4600.0)
