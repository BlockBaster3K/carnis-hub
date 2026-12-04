# -*- coding: utf-8 -*-
"""Ядро синтеза CARNIS: примитивы и физические модели.

Всё считается в numpy/scipy на 44,1 кГц, моно. Модели подобраны так, чтобы
материал читался на слух без фоли-записей:

  * жидкость и плоть — пузырьки Миннарта с падением/ростом тона (van den Doel,
    «Physically based models for liquid sounds», 2005): именно они дают «мокрое»;
  * кость, хитин, металл, стекло — модальный синтез (сумма затухающих синусоид
    с негармоническими отношениями), возбуждаемый коротким импульсом силы;
  * скрип, разрыв, треск — трение «stick-slip» (импульсная последовательность с
    переменной частотой) через резонаторы тела;
  * голоса — глоттальный источник (пульс потока) с джиттером, шиммером и
    субгармониками через формантные резонаторы.

Никаких «просто шумов»: шум используется только как возбуждение или воздух.
"""
import math
import zlib

import numpy as np
from scipy import signal
from scipy.ndimage import maximum_filter1d, uniform_filter1d

SR = 44100
TAU = 2.0 * math.pi


# ───────────────────────────── базовые утилиты ─────────────────────────────

def n_of(dur):
    return max(1, int(round(dur * SR)))


def tt(dur):
    return np.arange(n_of(dur)) / SR


def rng_for(name, salt=0):
    """Детерминированный генератор по имени файла: пересборка даёт тот же звук."""
    return np.random.default_rng((zlib.crc32(name.encode("utf-8")) + 7919 * salt) & 0xFFFFFFFF)


def db2lin(d):
    return 10.0 ** (d / 20.0)


def norm(x, peak=1.0):
    m = float(np.max(np.abs(x))) if len(x) else 0.0
    return x * (peak / m) if m > 1e-12 else x


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0


# ───────────────────────────── шум ─────────────────────────────

def colored(n, rng, alpha=0.0):
    """Шум со спектром 1/f^alpha: 0 — белый, 1 — розовый, 2 — коричневый."""
    x = rng.standard_normal(n)
    if alpha == 0.0:
        return x
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    f[0] = f[1] if n > 1 else 1.0
    y = np.fft.irfft(X / np.power(f, alpha / 2.0), n)
    return y / (np.std(y) + 1e-12)


# ───────────────────────────── фильтры ─────────────────────────────

def lp(x, fc, order=2):
    sos = signal.butter(order, min(fc, SR * 0.49), "low", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def hp(x, fc, order=2):
    sos = signal.butter(order, fc, "high", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, min(hi, SR * 0.49)], "band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def reson(x, f, q):
    """Резонатор (пик АЧХ) с добротностью q."""
    b, a = signal.iirpeak(min(f, SR * 0.45), max(q, 0.3), fs=SR)
    return signal.lfilter(b, a, x)


def tv_band(x, fc, bw, order=2):
    """Полосовой фильтр с переменной центральной частотой.

    Гетеродинный приём: сигнал переносится в базовую полосу, фильтруется ФНЧ с
    частотой bw/2 и возвращается обратно. Центральная частота fc может быть
    массивом (Гц, по отсчётам).
    """
    n = len(x)
    fc = np.broadcast_to(np.asarray(fc, dtype=float), (n,))
    ph = TAU * np.cumsum(fc) / SR
    z = x * np.exp(-1j * ph)
    sos = signal.butter(order, min(max(bw / 2.0, 5.0), SR * 0.45), "low", fs=SR, output="sos")
    zl = signal.sosfilt(sos, z.real) + 1j * signal.sosfilt(sos, z.imag)
    return (zl * np.exp(1j * ph)).real


def track(n, pts):
    """Кусочно-линейная траектория [(t, v), ...] → массив по отсчётам."""
    t = np.arange(n) / SR
    return np.interp(t, [p[0] for p in pts], [p[1] for p in pts])


# ───────────────────────────── огибающие ─────────────────────────────

def env_exp(n, tau, attack=0.0005):
    """Экспоненциальный спад с коротким линейным входом."""
    t = np.arange(n) / SR
    e = np.exp(-t / max(tau, 1e-5))
    a = min(n, max(1, int(attack * SR)))
    e[:a] *= np.linspace(0.0, 1.0, a)
    return e


def env_pts(n, pts, power=1.0):
    v = track(n, pts)
    return np.power(np.clip(v, 0.0, None), power) if power != 1.0 else np.clip(v, 0.0, None)


def env_bell(n, center, width):
    """Плавный «холм» (косинус) вокруг center шириной ±width."""
    t = np.arange(n) / SR
    return 0.5 * (1.0 + np.cos(np.pi * np.clip((t - center) / width, -1.0, 1.0)))


def fade(x, fin=0.0, fout=0.0):
    y = x.copy()
    a = min(len(y), int(fin * SR))
    b = min(len(y), int(fout * SR))
    if a > 1:
        y[:a] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    if b > 1:
        y[-b:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(b) / b)
    return y


# ───────────────────────────── тональные модели ─────────────────────────────

def sweep_sine(f_t, phase=0.0):
    """Синус с заданной траекторией частоты (Гц, по отсчётам)."""
    return np.sin(TAU * np.cumsum(f_t) / SR + phase)


def thump(f0, f1, tau_f, tau_a, dur, attack=0.002, h2=0.0, h3=0.0):
    """Низкий удар: синус с падением частоты f0 → f1 и экспоненциальным спадом."""
    n = n_of(dur)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / max(tau_f, 1e-4))
    ph = TAU * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t / max(tau_a, 1e-4))
    if h2:
        x += h2 * np.sin(2.0 * ph + 0.4) * np.exp(-t / max(tau_a * 0.6, 1e-4))
    if h3:
        x += h3 * np.sin(3.0 * ph + 0.9) * np.exp(-t / max(tau_a * 0.4, 1e-4))
    a = min(n, max(1, int(attack * SR)))
    x[:a] *= np.linspace(0.0, 1.0, a)
    return x


def modal(freqs, taus, amps, dur, rng, drop=0.0, rand_phase=True):
    """Модальный синтез: сумма затухающих синусоид.

    drop — относительное «проседание» тона в первые 10 мс (жёсткий удар).
    """
    n = n_of(dur)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f, tau, a in zip(freqs, taus, amps):
        if f >= SR * 0.47 or f <= 0:
            continue
        fi = f * (1.0 + drop * np.exp(-t / 0.010))
        ph = rng.uniform(0.0, TAU) if rand_phase else 0.0
        out += a * np.sin(TAU * np.cumsum(fi) / SR + ph) * np.exp(-t / max(tau, 1e-4))
    a0 = min(n, max(1, int(0.0004 * SR)))
    out[:a0] *= np.linspace(0.0, 1.0, a0)
    return out


def excite(ir, rng, contact=0.001, noise=0.3, lp_fc=None):
    """Возбудить модель коротким импульсом силы (полусинус + шум контакта)."""
    m = max(4, int(contact * SR))
    w = np.hanning(m + 2)[1:-1]
    f = w * (1.0 + noise * rng.standard_normal(m))
    if lp_fc:
        f = lp(f, lp_fc)
    f = f / (np.sqrt(np.sum(f ** 2)) + 1e-12)
    return signal.fftconvolve(ir, f)[:len(ir)]


# ───────────────────────────── жидкость: пузырьки ─────────────────────────────

def bubble(rng, f0, visc=1.0, xi=None, amp_pow=1.0):
    """Один пузырёк Миннарта: затухающий синус с РАСТУЩЕЙ частотой.

    r = 3/f0 (м) — радиус; d = 0.13/r + 0.0072·r^(-3/2) — затухание (1/с);
    f(t) = f0·(1 + ξ·d·t); вязкость visc>1 укорачивает звук (плоть гуще воды).
    """
    r = 3.0 / f0
    d = (0.13 / r + 0.0072 * r ** -1.5) * visc
    if xi is None:
        xi = rng.uniform(0.05, 0.45)
    tau = 1.0 / d
    dur = min(max(6.0 * tau, 0.004), 0.30)
    n = n_of(dur)
    t = np.arange(n) / SR
    f = f0 * (1.0 + xi * d * t)
    x = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-d * t)
    a = min(n, max(2, int(0.0006 * SR)))
    x[:a] *= np.linspace(0.0, 1.0, a) ** 2
    return x * (r ** amp_pow)


def bubbles(rng, dur, count, f_lo, f_hi, t0=0.0, t1=None, shape="decay", tau=0.08,
            visc=1.0, amp_pow=1.0, xi=None, f_tilt=0.0, amp_jit=0.5):
    """Скопление пузырьков — «мокрое», «хлюпанье», «бульканье».

    shape: decay (плотность спадает), rise (нарастает), flat, bell.
    f_tilt > 0 смещает распределение к низким частотам.
    """
    n = n_of(dur)
    out = np.zeros(n)
    t1 = dur if t1 is None else t1
    u = rng.uniform(0.0, 1.0, count)
    if shape == "decay":
        times = t0 + (-tau * np.log(1.0 - u * (1.0 - math.exp(-(t1 - t0) / tau))))
    elif shape == "rise":
        times = t1 - (-tau * np.log(1.0 - u * (1.0 - math.exp(-(t1 - t0) / tau))))
    elif shape == "bell":
        times = t0 + (t1 - t0) * 0.5 * (1.0 + np.sin(np.pi * (u - 0.5)))
    else:
        times = t0 + (t1 - t0) * u
    for tm in times:
        f0 = f_lo * (f_hi / f_lo) ** (rng.uniform() ** (1.0 + f_tilt))
        b = bubble(rng, f0, visc=visc, xi=xi, amp_pow=amp_pow)
        i = int(tm * SR)
        m = min(len(b), n - i)
        if m > 0:
            out[i:i + m] += (1.0 - amp_jit * rng.uniform()) * b[:m]
    return out


# ───────────────────────────── трение: stick-slip ─────────────────────────────

def stick_slip(rng, dur, rate_pts, jitter=0.12, amp_jit=0.5, start=0.0):
    """Импульсная последовательность с переменной частотой — «скрип», «разрыв».

    rate_pts — [(t, Гц), ...]: частота следования «срывов».
    """
    n = n_of(dur)
    imp = np.zeros(n)
    ts = [p[0] for p in rate_pts]
    rs = [p[1] for p in rate_pts]
    t = start
    guard = 0
    while t < dur and guard < 400000:
        guard += 1
        r = float(np.interp(t, ts, rs))
        if r <= 0.5:
            t += 0.004
            continue
        per = (1.0 / r) * (1.0 + jitter * rng.standard_normal())
        per = max(per, 4.0 / SR)
        i = int(t * SR)
        if i < n:
            imp[i] += 1.0 - amp_jit * rng.uniform()
        t += per
    return imp


def body(imp, freqs, qs, gains):
    """Резонаторы тела: импульсы → «материальный» звук."""
    y = np.zeros(len(imp))
    for f, q, g in zip(freqs, qs, gains):
        y += g * reson(imp, f, q)
    return y


# ───────────────────────────── зёрна: треск, хруст ─────────────────────────────

def crackle(rng, dur, count, grain, t0=0.0, t1=None, tau=None, amp_jit=0.6):
    """count зёрен заданного материала. tau — экспоненциальный спад плотности."""
    n = n_of(dur)
    out = np.zeros(n)
    t1 = dur if t1 is None else t1
    u = rng.uniform(0.0, 1.0, count)
    if tau:
        times = t0 + (-tau * np.log(1.0 - u * (1.0 - math.exp(-(t1 - t0) / tau))))
    else:
        times = t0 + (t1 - t0) * u
    for tm in times:
        g = grain(rng)
        i = int(tm * SR)
        m = min(len(g), n - i)
        if m > 0:
            out[i:i + m] += (1.0 - amp_jit * rng.uniform()) * g[:m]
    return out


def click_grain(rng, f_lo, f_hi, tau_lo, tau_hi, modes=3, noise=0.5, noise_ms=1.5, hp_fc=1500.0):
    """Короткий «щелчок» материала: несколько мод + шумовой всплеск."""
    freqs = np.exp(rng.uniform(math.log(f_lo), math.log(f_hi), modes))
    taus = rng.uniform(tau_lo, tau_hi, modes) * np.power(freqs / freqs.min(), -0.5)
    amps = rng.uniform(0.5, 1.0, modes)
    x = modal(freqs, taus, amps, min(0.09, 7.0 * float(taus.max())), rng)
    if noise > 0:
        m = max(6, int(noise_ms * 0.001 * SR))
        nb = rng.standard_normal(m + 32) * env_exp(m + 32, noise_ms * 0.001 / 3.0, attack=0.0002)
        nb = hp(nb, hp_fc)[32:]
        x[:min(m, len(x))] += noise * norm(nb)[:min(m, len(x))]
    return norm(x)


# ───────────────────────────── голос ─────────────────────────────

def glottal(rng, dur, f0_pts, oq=0.55, jitter=0.02, shimmer=0.1, sub=0.0, fry=0.0, tilt_fc=2600.0,
            vib_depth=0.0, vib_rate=5.0):
    """Глоттальный источник: пульс потока с джиттером, шиммером и субгармониками.

    oq — доля открытой фазы; sub — глубина субгармонической модуляции (рык);
    fry — нерегулярность (вокальный фрай, «хрип»); vib_* — вибрато.
    """
    n = n_of(dur)
    f0 = track(n, f0_pts)
    jn = lp(rng.standard_normal(n), 30.0)
    jn /= np.std(jn) + 1e-12
    f = f0 * (1.0 + jitter * jn)
    if vib_depth > 0:
        f = f * (1.0 + vib_depth * np.sin(TAU * vib_rate * np.arange(n) / SR))
    if fry > 0:
        fn = lp(rng.standard_normal(n), 9.0)
        fn /= np.std(fn) + 1e-12
        f = f * (1.0 + fry * np.clip(fn, -2.5, 2.5))
    ph = np.cumsum(np.clip(f, 8.0, 4000.0)) / SR
    p = ph % 1.0
    g = np.zeros(n)
    op = p < oq
    g[op] = np.sin(0.5 * np.pi * p[op] / oq) ** 2
    cl = (p >= oq) & (p < oq + 0.14)
    g[cl] = np.cos(0.5 * np.pi * (p[cl] - oq) / 0.14) ** 2
    src = np.diff(g, prepend=0.0)
    if sub > 0:
        cyc = np.floor(ph).astype(np.int64)
        src *= np.where(cyc % 2 == 0, 1.0, 1.0 - sub)
    if shimmer > 0:
        sn = lp(rng.standard_normal(n), 25.0)
        sn /= np.std(sn) + 1e-12
        src *= 1.0 + shimmer * sn
    return lp(src, tilt_fc, order=1)


def formants(x, tracks):
    """Формантный фильтр. tracks — [(F или [(t, F), ...], полоса Гц, усиление), ...]."""
    n = len(x)
    y = np.zeros(n)
    for pts, bw, g in tracks:
        if np.ndim(pts) == 0:
            y += g * reson(x, float(pts), max(0.5, float(pts) / bw))
        elif isinstance(pts, np.ndarray):
            y += g * tv_band(x, pts, bw)
        else:
            y += g * tv_band(x, track(n, pts), bw)
    return y


def vowels(base=1.0):
    """Гласные-мишени (F1, F2, F3) для «ротовой» артикуляции."""
    return {
        "a": (730 * base, 1090 * base, 2440 * base),
        "o": (570 * base, 840 * base, 2410 * base),
        "u": (300 * base, 870 * base, 2240 * base),
        "e": (530 * base, 1840 * base, 2480 * base),
        "i": (270 * base, 2290 * base, 3010 * base),
        "y": (440 * base, 1020 * base, 2240 * base),
        "ae": (660 * base, 1720 * base, 2410 * base),
        "uh": (520 * base, 1190 * base, 2390 * base),
    }


# ───────────────────────────── воздух ─────────────────────────────

def whoosh(rng, dur, f_pts, bw=1200.0, alpha=1.0):
    """Свист/взмах: шум через полосовой фильтр с бегущей центральной частотой."""
    n = n_of(dur)
    return tv_band(colored(n, rng, alpha), track(n, f_pts), bw)


# ───────────────────────────── пространство ─────────────────────────────

def reverb(x, rng, rt=0.25, wet=0.2, lp_fc=5000.0, pre=0.004, hp_fc=150.0):
    """Короткая «комната»: экспоненциально затухающий отфильтрованный шум."""
    n = int(rt * 1.3 * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-6.91 * t / rt)
    ir = hp(lp(ir, lp_fc), hp_fc)
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-12
    ir = np.concatenate([np.zeros(int(pre * SR)), ir])
    w = signal.fftconvolve(x, ir)[:len(x)]
    return x + wet * w


# ───────────────────────────── сборка и финализация ─────────────────────────────

def place(buf, x, t, gain=1.0):
    i = int(round(t * SR))
    if i >= len(buf) or i < 0:
        return
    m = min(len(x), len(buf) - i)
    if m > 0:
        buf[i:i + m] += gain * x[:m]


def mix(dur, *layers):
    """layers — (сигнал, время, усиление)."""
    buf = np.zeros(n_of(dur))
    for x, t, g in layers:
        place(buf, x, t, g)
    return buf


def softclip(x, drive=1.0):
    return np.tanh(x * drive) / math.tanh(drive)


def fit(x, dur):
    n = n_of(dur)
    if len(x) >= n:
        return x[:n].copy()
    return np.concatenate([x, np.zeros(n - len(x))])


def seg_corr(a, b):
    """Корреляция двух отрезков (0…1): 1 — отрезки совпадают (периодический гул), 0 — независимы."""
    a = a - np.mean(a)
    b = b - np.mean(b)
    return float(np.clip(np.dot(a, b) / (np.sqrt(np.dot(a, a) * np.dot(b, b)) + 1e-20), 0.0, 1.0))


def xfade_weights(m, rho):
    """Веса кроссфейда равной мощности (wa растёт, wb гаснет). Если края скоррелированы (rho > 0),
    сумма нормируется по мощности — нет «горба» +3 дБ; при rho = 1 получается линейный кроссфейд."""
    w = np.linspace(0.0, 1.0, m)
    wa, wb = np.sin(0.5 * np.pi * w), np.cos(0.5 * np.pi * w)
    g = 1.0 / np.sqrt(wa * wa + wb * wb + 2.0 * rho * wa * wb)
    return wa * g, wb * g


def loop_xfade(x, n, xf):
    """Бесшовная петля: хвост длиной xf вмешивается в начало (равная мощность)."""
    xf = min(xf, len(x) - n)
    y = x[:n].copy()
    wa, wb = xfade_weights(xf, seg_corr(y[:xf], x[n:n + xf]))
    y[:xf] = y[:xf] * wa + x[n:n + xf] * wb
    return y


def limiter(x, ceiling, look=0.004, release=0.06):
    """Чистый лимитер с упреждением: пик не выше ceiling (линейная величина)."""
    a = np.abs(x)
    win = max(3, int(look * SR) | 1)
    env = maximum_filter1d(a, size=win)
    env = uniform_filter1d(env, size=win)
    g = np.minimum(1.0, ceiling / np.maximum(env, 1e-9))
    rel = max(3, int(release * SR) | 1)
    g = np.minimum(g, uniform_filter1d(g, size=rel))
    # сглаживание вниз: берём минимум с исходной огибающей, чтобы не было «дыр»
    g = np.minimum(g, 1.0)
    return x * g


def dc_block(x):
    return x - float(np.mean(x))
