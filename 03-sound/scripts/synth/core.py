# -*- coding: utf-8 -*-
"""Ядро синтеза CARNIS: примитивы и физические модели.

Всё считается в numpy/scipy на 44,1 кГц, моно. Модели подобраны так, чтобы
материал читался на слух без фоли-записей:

  * плоть, мембраны, гель — зернистый шум (grit), вязкое трение (friction) и
    брызги (spatter): короткие полосовые всплески с падающими формантами.
    Пузырьков (затухающих синусов с растущим тоном) в банке нет: они дают
    «подводный» мультяшный оттенок, а Улей растёт на поверхности и в пещерах;
  * кость, хитин, металл, стекло — модальный синтез (сумма затухающих синусоид
    с негармоническими отношениями), возбуждаемый коротким импульсом силы;
  * скрип, разрыв, треск — трение «stick-slip» (импульсная последовательность с
    переменной частотой) через резонаторы тела;
  * гортань существ — нерегулярные срывы (rasp) через неподвижные резонаторы:
    без гласных, без «аоаоао».

Никаких «просто шумов»: шум используется как возбуждение, воздух или зерно.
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


# ───────────────────────────── нерегулярные процессы ─────────────────────────────

def wander(n, rng, fc, lo=0.0, hi=1.0):
    """Плавный случайный сигнал управления в [lo, hi] с полосой fc Гц.

    Не синус: медленное блуждание вместо «тремоло» и «вибрато».
    """
    m = n + int(4.0 * SR / max(fc, 0.5)) + 64
    x = lp(rng.standard_normal(m), fc, order=2)[m - n:]
    x = x / (np.std(x) + 1e-12)
    u = 0.5 + 0.5 * np.tanh(0.7 * x)
    return lo + (hi - lo) * u


def wander_loop(n, rng, period, f_lo, f_hi, lo=0.0, hi=1.0, tilt=0.5):
    """То же, но периодично: период period (отсчётов) → петля бесшовна.

    Сумма синусов с частотами k/T (k целое) через обратное БПФ.
    """
    T = period / SR
    X = np.zeros(period // 2 + 1, dtype=complex)
    k0 = max(1, int(round(f_lo * T)))
    k1 = max(k0 + 1, min(int(round(f_hi * T)), period // 2))
    ks = np.arange(k0, k1 + 1)
    X[ks] = (rng.uniform(0.5, 1.0, len(ks)) * ks ** -tilt) * np.exp(1j * rng.uniform(0.0, TAU, len(ks)))
    x = np.fft.irfft(X, period)
    x = x / (np.std(x) + 1e-12)
    u = 0.5 + 0.5 * np.tanh(0.7 * x)
    u = lo + (hi - lo) * u
    if n <= period:
        return u[:n]
    return np.tile(u, int(math.ceil(n / period)))[:n]


def _times(rng, count, t0, t1, shape, tau):
    u = rng.uniform(0.0, 1.0, count)
    t0 = float(t0)
    t1 = max(float(t1), t0 + 1e-3)      # иначе логарифм от отрицательного → NaN
    tau = max(float(tau), 1e-4)
    if shape == "decay":
        return t0 + (-tau * np.log(1.0 - u * (1.0 - math.exp(-(t1 - t0) / tau))))
    if shape == "rise":
        return t1 - (-tau * np.log(1.0 - u * (1.0 - math.exp(-(t1 - t0) / tau))))
    if shape == "bell":
        return t0 + (t1 - t0) * 0.5 * (1.0 + np.sin(np.pi * (u - 0.5)))
    return t0 + (t1 - t0) * u


def grit(rng, dur, count, f_lo=300.0, f_hi=3000.0, d_lo=0.002, d_hi=0.02, t0=0.0, t1=None,
         shape="decay", tau=0.1, amp_jit=0.6, q=3.0, sweep=0.0, attack=0.0004, f_tilt=0.0):
    """Зернистый шум: count коротких полосовых всплесков — основа «мокрого».

    sweep < 0 — форманта зерна падает (чавканье), > 0 — растёт (отрыв).
    """
    n = n_of(dur)
    out = np.zeros(n)
    t1 = dur if t1 is None else t1
    for tm in _times(rng, int(count), t0, t1, shape, tau):
        d = d_lo * (d_hi / d_lo) ** rng.uniform()
        m = n_of(d) + 32
        fc = f_lo * (f_hi / f_lo) ** (rng.uniform() ** (1.0 + f_tilt))
        g = rng.standard_normal(m) * env_exp(m, d * 0.35, attack)
        if abs(sweep) > 1e-6:
            f = fc * (1.0 + sweep * np.linspace(0.0, 1.0, m))
            g = tv_band(g, f, max(1.5 * fc / q, 60.0))
        else:
            g = reson(g, fc, q)
        g = g[32:]
        i = int(tm * SR)
        k = min(len(g), n - i)
        if k > 0:
            out[i:i + k] += (1.0 - amp_jit * rng.uniform()) * g[:k] / (np.max(np.abs(g[:k])) + 1e-12)
    return out


def spatter(rng, dur, count, t0=0.0, t1=None, tau=0.12, f_lo=500.0, f_hi=4000.0, heavy=0.3):
    """Брызги и капли на поверхности: короткие глухие «шлепки» с затухающей плотностью."""
    x = grit(rng, dur, count, f_lo, f_hi, 0.0015, 0.007, t0, t1, "decay", tau, amp_jit=0.7, q=1.6)
    k = int(count * heavy * 0.3) + 1
    for tm in _times(rng, k, t0, dur if t1 is None else t1, "decay", tau):
        m = n_of(0.03)
        g = bp(rng.standard_normal(m + 32), 140, 600)[32:] * env_exp(m, 0.008, 0.0008)
        place(x, norm(g), float(tm), rng.uniform(0.3, 0.8))
    return x


def friction(rng, dur, rate0, rate1, res, q=4.0, jitter=0.5, amp_jit=0.6, noise=0.5, noise_band=None):
    """Вязкое трение: нерегулярные срывы через резонаторы + шум, промодулированный срывами."""
    n = n_of(dur)
    imp = stick_slip(rng, dur, [(0.0, rate0), (dur, rate1)], jitter=jitter, amp_jit=amp_jit)
    y = norm(body(imp, list(res), [q] * len(res), [1.0 / (1.0 + 0.4 * i) for i in range(len(res))]))
    if noise > 0:
        lo, hi = noise_band or (res[0] * 0.7, res[-1] * 1.6)
        env = lp(np.abs(imp), 180.0)
        env = np.sqrt(np.maximum(env, 0.0) / (env.max() + 1e-12))   # ФНЧ может дать выброс ниже нуля
        y = y + noise * norm(bp(rng.standard_normal(n), lo, hi) * env)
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


def thud(rng, dur, lo=90.0, hi=380.0, tau=0.05, attack=0.0012):
    """Глухое «тело» удара: полосовой шум с быстрым спадом. Не синус — нет «бочки» и высоты."""
    n = n_of(dur)
    return norm(bp(rng.standard_normal(n + 64), lo, hi)[64:] * env_exp(n, tau, attack))


def knock(rng, dur, f_lo, f_hi, tau, q=1.4, attack=0.0006):
    """Стук без высоты: шумовой всплеск через широкую полосу со случайным центром f_lo…f_hi.

    В отличие от modal() не даёт узких пиков в спектре — «тук», а не «ксилофон».
    """
    n = n_of(dur)
    fc = math.exp(rng.uniform(math.log(f_lo), math.log(f_hi)))
    h = 0.5 / q
    x = bp(rng.standard_normal(n + 64), fc / (1.0 + h), fc * (1.0 + h))[64:]
    return norm(x * env_exp(n, tau, attack))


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


# ───────────────────────────── гортань ─────────────────────────────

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


def rasp(rng, dur, f0, tracks, jitter=0.8, drop=0.3, drift=0.3, drift_hz=5.0, breath=0.3,
         pulse=0.0007, env=None, f0_pts=None, alt=0.45):
    """Гортанный хрип без гласных: нерегулярные срывы через неподвижные резонаторы.

    f0 — средняя частота срывов (Гц) или траектория f0_pts; jitter — дрожание
    периода (доля); drop — доля пропущенных срывов; drift — глубина медленного
    блуждания частоты; tracks — форманты [(F, полоса, усиление), ...];
    breath — доля шумового дыхания через те же форманты.
    """
    n = n_of(dur)
    if f0_pts is not None:
        rate = track(n, f0_pts)
        fm = float(np.mean(rate))
    else:
        rate = np.full(n, float(f0))
        fm = float(f0)
    rate = rate * (1.0 + drift * wander(n, rng, drift_hz, -1.0, 1.0))
    ph = np.cumsum(np.maximum(rate, 1.0)) / SR
    idx = np.nonzero(np.diff(np.floor(ph)) > 0)[0]
    imp = np.zeros(n)
    per = SR / max(fm, 1.0)
    for k, i in enumerate(idx):
        if rng.uniform() < drop:
            continue
        j = i + int(rng.normal(0.0, 0.5 * jitter * per))
        if 0 <= j < n:
            a = 1.0 - 0.7 * rng.uniform()
            if alt > 0.0 and (k % 2):
                a *= 1.0 - alt                      # диплофония: слабый срыв через раз
            imp[j] += a
    m = max(3, int(pulse * SR))
    k = np.exp(-np.arange(m) / (0.3 * m))
    src = signal.fftconvolve(imp, k)[:n]
    y = formants(src, tracks)
    y = y / (np.max(np.abs(y)) + 1e-12)
    if breath > 0:
        br = formants(rng.standard_normal(n), [(f, bw * 2.0, g) for f, bw, g in tracks])
        br = br / (np.max(np.abs(br)) + 1e-12)
        dens = lp(np.abs(imp), max(4.0, fm * 0.5))
        dens = np.maximum(dens, 0.0) / (dens.max() + 1e-12)
        y = y + breath * br * (0.4 + 0.6 * dens)
    if env is not None:
        y = y * env
    return y


def vowels(base=1.0):
    """Гласные-мишени (F1, F2, F3) — только для шёпота (шум без высоты)."""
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


def place_circ(buf, x, t, gain=1.0):
    """Добавить x в круговой буфер (петля): хвост заворачивается в начало."""
    n = len(buf)
    i = int(round(t * SR)) % n
    k = 0
    while k < len(x):
        c = min(n - i, len(x) - k)
        buf[i:i + c] += gain * x[k:k + c]
        k += c
        i = 0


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
