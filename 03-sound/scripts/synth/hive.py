# -*- coding: utf-8 -*-
"""«Улейный» характер банка: слои по референсам Зергов (StarCraft II), Ксеноморфа, Тиранидов, «Многих».

Зачем. Прежний банк собирался «сухим»: зернистый шум, трение, узкие полосовые всплески,
никаких пузырей и голосов. Референсы устроены иначе (измерено на 667 файлах Зергов —
здания, голоса, атаки, смерть, музыка; см. .work/zerg/summary.md):

  * «мокрая глотка» — резонанс 450–750 Гц с булькающей (срывной) модуляцией 6–30 Гц;
    у зданий Зергов это 500–700 Гц с резким нижним краем, поверх гула 30–100 Гц;
  * плотный широкополосный шум до 16 кГц (сатурация), пауз почти нет;
  * низкий гул тела 30–100 Гц с медленными набуханиями (у зданий — до 70 % энергии);
  * стрекот — пачки щелчков 18–40 Гц через «щёчные» резонаторы 1–2,5 кГц;
  * шипение 3,5–11 кГц с набуханием;
  * голоса — слоговые всплески 100–300 мс, грубые (гармоничность ~0,3), форманта 150–700 Гц,
    высота с широкими глиссандо, 9–13 событий в секунду, медленная атака (медиана 364 мс).

Слои здесь — не копии референсов, а синтез по их признакам. Всё детерминировано.
"""
import math

import numpy as np
from scipy import signal

from .core import (SR, TAU, body, bp, colored, env_bell, env_exp, env_pts, formants, hp, lp, mix, n_of, norm, place,
                   rasp, rms, softclip, stick_slip, thump, track, tv_band, wander, wander_loop)


def _rn(x):
    """Нормировать по RMS (уровень 1)."""
    return x / (rms(x) + 1e-12)


def follow(x, win=0.008, smooth=0.02):
    """Огибающая сигнала 0…1: RMS в окнах win, сглаживание smooth. Слои идут за телом звука."""
    n = len(x)
    w = max(1, int(win * SR))
    k = n // w
    if k < 1:
        return np.ones(n)
    e = np.sqrt(np.mean(x[:k * w].reshape(k, w) ** 2, axis=1))
    e = np.repeat(e, w)
    e = np.concatenate([e, np.full(n - len(e), e[-1])])
    m = max(1, min(int(smooth * SR), n))
    h = m // 2
    p = np.concatenate([np.full(h, e[0]), e, np.full(m - h, e[-1])])
    c = np.cumsum(np.concatenate([[0.0], p]))
    e = (c[m:] - c[:-m])[:n] / m
    return e / (e.max() + 1e-12)


def active_time(e, rng, lo=0.15):
    """Случайный момент внутри звука (там, где огибающая выше lo)."""
    idx = np.nonzero(e > lo)[0]
    if len(idx) == 0:
        return 0.0
    return float(idx[int(rng.integers(0, len(idx)))]) / SR


# ───────────────────────────── бульканье ─────────────────────────────

def gurgle_env(n, rng, rate=(8.0, 22.0), depth=0.9, jitter=0.45, tau=0.022, floor=0.06, period=None):
    """Булькающая огибающая 0…1: срывы с частотой rate Гц, каждый — всплеск со спадом tau.

    period (отсчётов) — круговой вариант для петель: хвосты всплесков заворачиваются в начало.
    """
    r0, r1 = rate
    m = max(8, int(5.0 * tau * SR))
    k = np.exp(-np.arange(m) / (tau * SR))
    if period is None:
        dur = n / SR
        imp = stick_slip(rng, dur, [(0.0, r0), (dur * 0.6, r1), (dur, r0)], jitter=jitter, amp_jit=0.6)
        env = signal.fftconvolve(imp, k)[:n]
    else:
        T = period / SR
        wr = wander_loop(period, rng, period, 0.05, 0.5, -1.0, 1.0)
        imp = np.zeros(period)
        t = 0.0
        guard = 0
        while t < T and guard < 2000000:
            guard += 1
            i = int(t * SR) % period
            r = 0.5 * (r0 + r1) * (1.0 + 0.45 * wr[i])
            imp[i] += 1.0 - 0.6 * rng.uniform()
            t += max(0.004, (1.0 / max(r, 1.0)) * (1.0 + jitter * rng.standard_normal()))
        env = np.real(np.fft.ifft(np.fft.fft(imp) * np.fft.fft(k, period)))
        if n > period:
            env = np.tile(env, int(math.ceil(n / period)))[:n]
        else:
            env = env[:n]
    e = np.maximum(env, 0.0)
    e = e / (e.max() + 1e-12)
    return floor + (1.0 - floor) * np.power(e, depth)


def gullet(rng, dur, fc=(520.0, 700.0), bw=180.0, rate=(8.0, 22.0), depth=0.9, env=None, period=None,
           h2=0.35, h3=0.15, lift=0.35):
    """«Мокрая глотка»: шум через резонатор 450–750 Гц с булькающей модуляцией.

    Каждый «бульк» приподнимает форманту (lift) — так звучит вязкая жидкость в гортани.
    """
    n = n_of(dur)
    g = gurgle_env(n, rng, rate, depth, period=period)
    if period is None:
        base = wander(n, rng, 2.5, fc[0], fc[1])
    else:
        base = wander_loop(n, rng, period, 0.05, 1.2, fc[0], fc[1])
    f = base * (1.0 + lift * g)
    src = rng.standard_normal(n)
    y = tv_band(src, f, bw)
    if h2:
        y = y + h2 * tv_band(src, 2.0 * f, 2.2 * bw)
    if h3:
        y = y + h3 * tv_band(src, 4.1 * f, 4.0 * bw)
    y = y * g
    if env is not None:
        y = y * env
    return norm(y)


def bubbles(rng, dur, count, f_lo=240.0, f_hi=1300.0, d_lo=0.025, d_hi=0.09, t0=0.0, t1=None, tau=None,
            rise=0.8, pop=0.25):
    """Пузыри вязкой слизи: короткие синусы с РАСТУЩИМ тоном и мягкой атакой.

    Низкие и короткие, в гуще глотки — «слизь», а не капли и не «буль-буль» из мультфильма.
    """
    n = n_of(dur)
    out = np.zeros(n)
    t1 = dur if t1 is None else t1
    t1 = max(t1, t0 + 1e-3)
    u = rng.uniform(0.0, 1.0, int(count))
    if tau:
        times = t0 + (-tau * np.log(1.0 - u * (1.0 - math.exp(-(t1 - t0) / tau))))
    else:
        times = t0 + (t1 - t0) * u
    for tm in times:
        d = d_lo * (d_hi / d_lo) ** rng.uniform()
        m = n_of(d)
        f0 = f_lo * (f_hi / f_lo) ** rng.uniform()
        t = np.arange(m) / SR
        f = f0 * (1.0 + rise * rng.uniform(0.4, 1.2) * (t / d) ** 1.5)
        g = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / (d * 0.33))
        a = min(m, n_of(0.004))
        g[:a] *= np.linspace(0.0, 1.0, a)
        if pop > 0:
            p = min(m, n_of(0.003))
            g[:p] += pop * hp(rng.standard_normal(p + 16), 1800.0)[16:] * np.linspace(1.0, 0.0, p)
        i = int(tm * SR)
        k = min(m, n - i)
        if k > 0:
            out[i:i + k] += g[:k] * (1.0 - 0.6 * rng.uniform())
    return out


# ───────────────────────────── стрекот, шипение, гул ─────────────────────────────

def chitter(rng, dur, rate=(18.0, 40.0), res=(950.0, 1900.0, 3300.0), q=3.0, jitter=0.25, amp_jit=0.6,
            env=None, snap=0.5):
    """Стрекот: пачка щелчков через «щёчные» резонаторы (ускорение к середине)."""
    n = n_of(dur)
    imp = stick_slip(rng, dur, [(0.0, rate[0]), (dur * 0.5, rate[1]), (dur, rate[0] * 0.8)], jitter, amp_jit)
    y = norm(body(imp, list(res), [q, q * 0.9, q * 0.7], [1.0, 0.8, 0.5]))
    if snap > 0:
        m = n_of(0.004)
        k = np.exp(-np.arange(m) / (0.0008 * SR))
        y = y + snap * norm(hp(signal.fftconvolve(imp, k)[:n], 2500.0))
    if env is not None:
        y = y * env
    return norm(y)


def acid_hiss(rng, dur, lo=3500.0, hi=11000.0, swell=0.6, env=None, period=None):
    """Кислотное шипение: высокочастотный шум с медленным набуханием."""
    n = n_of(dur)
    x = bp(rng.standard_normal(n), lo, hi)
    if period is None:
        am = wander(n, rng, 1.5, 1.0 - swell, 1.0)
    else:
        am = wander_loop(n, rng, period, 0.03, 0.6, 1.0 - swell, 1.0)
    y = x * am
    if env is not None:
        y = y * env
    return norm(y)


def rumble(rng, dur, lo=32.0, hi=95.0, swell=0.7, env=None, period=None):
    """Гул тела: низкий шум 30–100 Гц с медленными набуханиями."""
    n = n_of(dur)
    x = bp(colored(n, rng, 2.0), lo, hi)
    if period is None:
        am = wander(n, rng, 0.35, 1.0 - swell, 1.0)
    else:
        am = wander_loop(n, rng, period, 0.04, 0.35, 1.0 - swell, 1.0)
    y = x * am
    if env is not None:
        y = y * env
    return norm(y)


def bed_noise(rng, dur, lo=70.0, hi=7000.0, swell=0.6, env=None, period=None):
    """Плотная широкополосная подложка: между событиями файл не «дырявит»."""
    n = n_of(dur)
    x = bp(colored(n, rng, 0.6), lo, hi)
    if period is None:
        am = wander(n, rng, 1.2, 1.0 - swell, 1.0)
    else:
        am = wander_loop(n, rng, period, 0.03, 0.8, 1.0 - swell, 1.0)
    y = x * am
    if env is not None:
        y = y * env
    return norm(y)


def low_hit(rng, f=58.0, dur=0.7):
    """Низкий «удар массы» (замедленное насекомое как перкуссия): вход 30 мс, спад 0,3 с."""
    n = n_of(dur)
    x = thump(f * 1.6, f, 0.05, dur * 0.35, dur, attack=0.03, h2=0.25)
    x = x + 0.5 * norm(bp(rng.standard_normal(n), 40.0, 160.0) * env_exp(n, dur * 0.3, 0.03))
    return norm(x)


# ───────────────────────────── голоса ─────────────────────────────

def voice(rng, dur, f0, res, env=None, bw=(240.0, 320.0, 460.0), gains=(1.0, 0.75, 0.4), jitter=0.45, drop=0.2,
          drift=0.06, breath_=0.45, f0_pts=None, tone=0.35, sub=0.3, gurgle=0.6, gullet_=0.5, wet=0.5,
          hiss_=0.15, chitter_=0.0, bubbles_=0.0, drive=1.6):
    """Голос существа «по-улейному»: хрип с высотой + глотка с бульканьем + слюна + шипение + сатурация.

    f0 — высота (Гц) или траектория f0_pts; tone — вес гармонической подложки («высота» поверх хрипа),
    sub — субгармоника f0/2 (грубость); gurgle — глубина булькающей модуляции (0 — ровный хрип,
    1 — сплошное клокотание); gullet_ — шумовая «мокрая глотка»; wet — число «чваков» слюны;
    hiss_ — доля шипения; chitter_ — стрекот; bubbles_ — пузыри; drive — сатурация (плотность до 16 кГц).
    """
    n = n_of(dur)
    if f0_pts is None:
        f0_pts = [(0.0, f0), (dur, f0)]
    f = np.maximum(track(n, f0_pts) * (1.0 + drift * wander(n, rng, 7.0, -1.0, 1.0)), 20.0)
    k = 24
    pts = [(i * dur / (k - 1.0), float(f[min(n - 1, int(i * (n - 1) / (k - 1.0)))])) for i in range(k)]
    tr = [(float(a), float(b), float(g)) for a, b, g in zip(res, bw, gains)]
    y = norm(rasp(rng, dur, float(np.mean(f)), tr, jitter=jitter, drop=drop, drift=0.0, breath=breath_, env=None,
                  f0_pts=pts))
    if tone > 0:
        ph = TAU * np.cumsum(f) / SR
        t = np.sin(ph) + 0.5 * np.sin(2.0 * ph + 0.6) + 0.25 * np.sin(3.0 * ph + 1.3)
        if sub > 0:
            t = t + sub * np.sin(0.5 * ph + 0.9)
        t = t * (1.0 + 0.5 * wander(n, rng, 22.0, -1.0, 1.0))
        y = y + tone * norm(formants(t, tr))
    if gullet_ > 0:
        # глотка звучит выше «форманты горла» (620–900 Гц): у Зергов основная энергия голоса — 1–2,5 кГц
        y = y + gullet_ * gullet(rng, dur, fc=(620.0, 900.0), bw=260.0, rate=(7.0, 20.0), depth=0.85,
                                 env=follow(y) ** 0.7)
    if gurgle > 0:
        g = gurgle_env(n, rng, (7.0, 20.0), 0.85)
        th = tv_band(y, wander(n, rng, 3.0, 620.0, 920.0) * (1.0 + 0.3 * g), 280.0)
        y = (y + 0.35 * norm(th)) * (1.0 - gurgle + gurgle * (0.3 + 0.7 * g))
    if chitter_ > 0:
        y = y + chitter_ * chitter(rng, dur, env=follow(y))
    if bubbles_ > 0:
        y = y + bubbles_ * norm(bubbles(rng, dur, int(4 + 6 * dur)))
    if wet > 0:
        from .recipes_mat import squelch as _sq
        cnt = int(wet) + (1 if rng.uniform() < wet - int(wet) else 0)
        for _ in range(cnt):
            d = min(dur * 0.6, rng.uniform(0.06, 0.14))
            place(y, _sq(rng, d, rng.uniform(1300.0, 2400.0), rng.uniform(380.0, 620.0), 380.0),
                  rng.uniform(0.0, max(0.0, dur - d)), rng.uniform(0.2, 0.4))
    if hiss_ > 0:
        y = y + hiss_ * norm(bp(rng.standard_normal(n), 3500.0, 10000.0) * follow(y))
    if env is not None:
        y = y * env
    return softclip(norm(y), drive) if drive > 1.0 else norm(y)


def syllables(rng, dur, count, f0, res, contour="fall", syl=(0.1, 0.3), attack=(0.02, 0.06), t0=0.0, t1=None,
              gain=(0.6, 1.0), ramp=None, **kw):
    """Слоговая структура: count всплесков голоса с паузами; contour — рисунок высоты.

    fall — нисходящее глиссандо, rise — восходящее, arch — «арка», call — зов (вверх и чуть вниз),
    flat — ровно. Высота каждого слога гуляет на ±3 %, длительности — в syl, атака — в attack.
    ramp=(g0, g1) — сила слогов нарастает от первого к последнему (медленная атака, как у Зергов).
    """
    n = n_of(dur)
    out = np.zeros(n)
    t1 = dur - 0.01 if t1 is None else min(t1, dur - 0.01)
    count = max(1, int(count))
    span = max(t1 - t0, 0.02)
    step = span / count
    for i in range(count):
        d = min(rng.uniform(syl[0], syl[1]), max(0.03, step * 1.6), dur - (t0 + i * step) - 0.005)
        if d <= 0.02:
            continue
        ts = t0 + i * step + rng.uniform(0.0, max(0.0, step - d))
        m = n_of(d)
        f = f0 * (1.0 + 0.03 * rng.standard_normal())
        if contour == "fall":
            pts = [(0.0, f * rng.uniform(1.15, 1.5)), (d * 0.4, f * rng.uniform(0.95, 1.15)),
                   (d, f * rng.uniform(0.55, 0.8))]
        elif contour == "rise":
            pts = [(0.0, f * rng.uniform(0.7, 0.9)), (d, f * rng.uniform(1.25, 1.7))]
        elif contour == "arch":
            pts = [(0.0, f * rng.uniform(0.8, 0.95)), (d * 0.35, f * rng.uniform(1.25, 1.55)),
                   (d, f * rng.uniform(0.65, 0.85))]
        elif contour == "call":
            pts = [(0.0, f * rng.uniform(0.75, 0.9)), (d * 0.5, f * rng.uniform(1.45, 1.8)),
                   (d, f * rng.uniform(1.0, 1.2))]
        else:
            pts = [(0.0, f * rng.uniform(0.95, 1.05)), (d, f * rng.uniform(0.9, 1.05))]
        a = min(d * 0.4, rng.uniform(attack[0], attack[1]))
        e = env_pts(m, [(0.0, 0.0), (a, 1.0), (d * 0.65, 0.75), (d, 0.0)])
        g = rng.uniform(gain[0], gain[1]) if ramp is None else ramp[0] + (ramp[1] - ramp[0]) * i / max(1, count - 1)
        place(out, voice(rng, d, f, res, env=e, f0_pts=pts, **kw), ts, g)
    return out


def whisper_voice(rng, dur, res, rate=4.2, bw=(180.0, 260.0, 380.0)):
    """Шёпот: шум через форманты, «слоговая» ритмика, сибилянты."""
    n = n_of(dur)
    k = max(3, int(rate * dur))
    seg = dur / k
    y = np.zeros(n)
    for i in range(k):
        d = seg * rng.uniform(0.5, 0.92)
        m = n_of(d)
        j = rng.uniform(0.85, 1.12)
        tr = [(res[0] * j, bw[0], 1.0), (res[1] * j, bw[1], 0.9), (res[2] * j, bw[2], 0.55), (4600.0, 900.0, 0.15)]
        s = formants(hp(rng.standard_normal(m), 350.0), tr) * wander(m, rng, 11.0, 0.4, 1.0)
        s = s * env_pts(m, [(0.0, 0.0), (d * 0.2, 1.0), (d * 0.65, 0.7), (d, 0.0)])
        place(y, s, i * seg + rng.uniform(0.0, seg * 0.15), rng.uniform(0.5, 1.0))
        if rng.uniform() < 0.5:
            m2 = n_of(0.07)
            sib = bp(rng.standard_normal(m2), 4500, 9500) * env_bell(m2, 0.035, 0.035)
            place(y, sib, i * seg + seg * 0.8, 0.25)
    return norm(y)


def swarm(rng, dur, voices=3, res=(320.0, 760.0, 1700.0), scales=(0.78, 1.0, 1.28), lag=(0.0, 0.045, 0.085),
          level=(1.0, 0.8, 0.6), lp_fc=4200.0):
    """«Многие» (System Shock 2): несколько голосов говорят как один — разные форманты, сдвиг во времени."""
    n = n_of(dur)
    out = np.zeros(n)
    for i in range(int(voices)):
        sc = scales[i % len(scales)]
        lg = lag[i % len(lag)] * dur / 1.6
        d = dur - lg - 0.01
        if d < 0.2:
            continue
        place(out, whisper_voice(rng, d, tuple(f * sc for f in res), rate=rng.uniform(3.6, 4.8)), lg,
              level[i % len(level)])
    return norm(lp(out, lp_fc))


# ───────────────────────────── характер поверх рецепта ─────────────────────────────

PRESETS = {
    # плоть: мокрая глотка и чваканье
    "flesh":      dict(gullet=0.45, gurgle=0.85, rumble=0.16, hiss=0.12, drive=1.5, squelch=2, bubbles=0),
    # кость: слизь на кости, стрекот
    "bone":       dict(gullet=0.22, gurgle=0.7, rumble=0.08, hiss=0.08, drive=1.35, squelch=1, chitter=1),
    # хитин: стрекот и шипение
    "chitin":     dict(gullet=0.22, gurgle=0.7, rumble=0.06, hiss=0.16, drive=1.35, squelch=1, chitter=2),
    # гель: бульканье и глотка
    "gel":        dict(gullet=0.40, gurgle=0.9, rumble=0.16, hiss=0.08, drive=1.4, squelch=1, bubbles=5),
    # воздух: шипение и глотка
    "air":        dict(gullet=0.30, gurgle=0.8, rumble=0.08, hiss=0.22, drive=1.4, squelch=0, bubbles=0),
    # удар по плоти
    "hit":        dict(gullet=0.35, gurgle=0.85, rumble=0.18, hiss=0.10, drive=1.5, squelch=2, bubbles=2),
    # блок Улья
    "block":      dict(gullet=0.40, gurgle=0.9, rumble=0.15, hiss=0.08, drive=1.4, squelch=2, bubbles=3),
    # оружие по заражённому: слизь на клинке
    "weapon":     dict(gullet=0.12, gurgle=0.6, rumble=0.04, hiss=0.05, drive=1.25, squelch=1, bubbles=0),
    # предметы игрока: слабый след
    "item":       dict(gullet=0.0, gurgle=0.0, rumble=0.0, hiss=0.05, drive=1.2, squelch=0, bubbles=0),
}

_gullet, _rumble, _acid_hiss, _chitter, _bubbles = gullet, rumble, acid_hiss, chitter, bubbles


def character(x, rng, dur, gullet=0.0, gurgle=0.8, rumble=0.0, hiss=0.0, drive=1.0, squelch=0, chitter=0,
              bubbles=0):
    """Добавить «улейный» характер к готовому звуку рецепта.

    Слои идут за огибающей тела: глотка и гул звучат там, где звучит сам звук, и не тянут файл.
    """
    from .recipes_mat import squelch as _sq
    n = n_of(dur)
    if len(x) >= n:
        x = x[:n]
    else:
        x = np.concatenate([x, np.zeros(n - len(x))])
    x = norm(x)
    e = follow(x)
    L = [(x, 0.0, 1.0)]
    rate = (max(8.0, 3.5 / max(dur, 0.05)), max(22.0, 7.0 / max(dur, 0.05)))
    if gullet > 0:
        L.append((_gullet(rng, dur, rate=rate, depth=gurgle, env=e ** 0.7), 0.0, gullet))
    if rumble > 0:
        L.append((_rumble(rng, dur, env=e ** 0.75), 0.0, rumble))
    if hiss > 0:
        L.append((_acid_hiss(rng, dur, env=e), 0.0, hiss))
    for _ in range(int(squelch)):
        d = min(dur * 0.5, rng.uniform(0.07, 0.16))
        L.append((_sq(rng, d, rng.uniform(1300.0, 2400.0), rng.uniform(380.0, 620.0), 380.0),
                  min(active_time(e, rng), max(0.0, dur - d)), rng.uniform(0.25, 0.45)))
    for _ in range(int(chitter)):
        d = min(dur * 0.6, rng.uniform(0.12, 0.3))
        L.append((_chitter(rng, d, rate=(max(18.0, 5.0 / d), max(34.0, 9.0 / d)),
                           env=env_bell(n_of(d), d * 0.5, d * 0.6)),
                  min(active_time(e, rng), max(0.0, dur - d)), rng.uniform(0.2, 0.35)))
    if bubbles > 0:
        L.append((norm(_bubbles(rng, dur, int(bubbles), t1=max(0.05, dur * 0.9))), 0.0, 0.3))
    y = mix(dur, *L)
    return softclip(norm(y), drive) if drive > 1.0 else norm(y)


def wrap(fn, preset=None, **over):
    """Обернуть рецепт характером: preset — имя из PRESETS, over — переопределения."""
    p = dict(PRESETS[preset]) if preset else {}
    p.update(over)

    def g(rng, dur, **kw):
        return character(fn(rng, dur, **kw), rng, dur, **p)

    g.__name__ = getattr(fn, "__name__", "recipe")
    return g
