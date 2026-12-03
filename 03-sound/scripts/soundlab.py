#!/usr/bin/env python3
"""soundlab.py — измерительная лаборатория Звука.

Приборы, которым можно верить: каждый метод проверен в `validate` против
эталонных значений ITU-R BS.1770 / EBU Tech 3341, против опубликованных
коэффициентов фильтра и против ffmpeg `ebur128`. Ничего не «подставляется по
умолчанию»: нет декодера — код 1 с инструкцией, нет данных — прочерк, а не ноль.

Зачем отдельный прибор, если есть ffmpeg:
  * ffmpeg `ebur128` не даёт «громкость короткого звука» (файл короче 400 мс
    не содержит ни одного блока стробирования — I = -70 LUFS);
  * нужны истинный пик ИМЕННО ДЕКОДИРОВАННОГО ogg (кодек добавляет выбросы),
    крест-фактор, DC, края, потери на малом динамике и гребёнка при наложении;
  * всё это должно считаться одним кодом, чтобы числа из разных отчётов
    сравнивались между собой (правило Э. Уайнера: «измеряй, а не вспоминай»).

Методы
------
K-взвешивание — два биквада по ITU-R BS.1770, пересчитанные на частоту файла
по аналиговому прототипу (формулы и константы libebur128 — референсной
реализации): полка f0 = 1681,974450955533 Гц, G = 3,999843853973347 дБ,
Q = 0,7071752369554196; RLB-ФВЧ f0 = 38,13547087602444 Гц, Q = 0,5003270373238773.
На 48 кГц эти формулы обязаны совпасть с коэффициентами из текста стандарта —
это проверяется в `validate` (расхождение > 1e-6 → прибор неверен).
Константа −0,691 дБ — часть метода.

Громкость
  * LUFS-M max — максимум по окнам 400 мс (шаг 100 мс). Для файлов короче
    400 мс окно дополняется нулями до 400 мс (ОТСТУПЛЕНИЕ от BS.1770, где
    неполный блок отбрасывается): короткий щелчок получает ровно ту оценку,
    которую даёт слух — энергия, размазанная по ~200 мс интеграции
    (Florentine et al. 1996: 5 мс и 200 мс равной громкости различаются на
    10–19 дБ). Это делает короткие и длинные звуки сопоставимыми.
  * LUFS-I — интегральная по BS.1770 (блоки 400 мс, перекрытие 75 %,
    абсолютный порог −70 LUFS, относительный −10 LU). Для файлов короче
    400 мс не определена — печатается «—».
  * PLR = истинный пик − LUFS-I (Katz): «запас динамики» файла.

Истинный пик — 4× передискретизация (resample_poly, окно Кайзера) декодированного
сигнала в float32: выбросы выше 0 dBFS не срезаются и видны. Краевые
переходные процессы фильтра (по 40 сэмплов с каждой стороны) из измерения
исключаются — иначе синус, начинающийся с нуля, даёт ложные +0,4…+0,9 дБ.

Переносимость (translate)
  * «малый динамик» — ФВЧ Баттерворта 2-го порядка 150 Гц; потеря Δsmall =
    LUFS − LUFS(после ФВЧ). Δsmall > 6 дБ — звук почти исчезает на ноутбуке.
  * A-взвешивание (IEC 61672) на том же окне: ΔA = L_K − L_A. ΔA > 6 дБ —
    громкость «сидит» на басу, который ухо почти не слышит при тихой игре.
  Обе метрики — не замена слуху, а дешёвый страж: они ловят класс ошибок
  «в наушниках было слышно, на ноутбуке пропало».

Наложение (overlap) — что происходит, когда движок играет две копии файла
почти одновременно (два моба получили урон в один тик, шаг + удар):
  * пик суммы и «когерентный выигрыш» (дБ) — риск клиппинга микшера;
  * отклонение уровней в 1/3-октавных полосах (200 Гц…8 кГц) от
    некогерентной суммы (+3,01 дБ): глубокая «вырезка» = гребёнка и
    металлический призвук, сильный «горб» = сложение тональной части.
    Задержки 0/2/5/20/50/150/400 мс. При задержках ≥ 20 мс шаг гребёнки
    (≤ 50 Гц) уже полосы слуха, и полосные уровни её усредняют — поэтому
    «металл» ловится только на 2–5 мс;
  * тональность (спектральная плоскостность 200 Гц…8 кГц) и «длительность
    тела» — сами по себе не приговор, но показывают, кому гребёнка опасна:
    у шумовых звуков вырезка не глубже ≈ −6…−9 дБ, у тональных уходит ниже.

CLI
---
  python3 soundlab.py meter     <файл…> [--json out.json]
  python3 soundlab.py translate <файл…> [--json out.json]
  python3 soundlab.py overlap   <файл…> [--volume V] [--json out.json]
  python3 soundlab.py stack     <файл…> [--gain G] [--ks 2,3,4,6,8] [--repeats N] [--json out.json]
  python3 soundlab.py validate [--workdir DIR]   # самопроверка прибора
Коды: 0 — измерено; 1 — ошибка запуска/декодера; 2 — прибор не прошёл
самопроверку. Вердиктов по звукам здесь нет: это прибор, а не гейт. Пороги и
решения — в стандарте и в гейтах пакетов.
"""
import argparse
import json
import math
import os
import struct
import subprocess
import sys

import numpy as np
from scipy import signal

FF = os.environ.get("FFMPEG", "ffmpeg")
OFFSET = -0.691  # дБ, константа метода BS.1770
TP_TRIM = 64     # сэмплов исходной частоты, отбрасываемых с каждого края при 4× передискретизации

# Опубликованные коэффициенты K-взвешивания для 48 кГц (ITU-R BS.1770, таблица 1)
ITU_SHELF_B = (1.53512485958697, -2.69169618940638, 1.19839281085285)
ITU_SHELF_A = (1.0, -1.69065929318241, 0.73248077421585)
ITU_HP_B = (1.0, -2.0, 1.0)
ITU_HP_A = (1.0, -1.99004745483398, 0.99007225036621)


# ───────────────────────────── декодирование ─────────────────────────────

def _vorbis_info(path):
    """(каналы, частота, битрейт кбит/с) из заголовка Ogg Vorbis; None, если не ogg."""
    with open(path, "rb") as f:
        head = f.read(65536)
    i = head.find(b"\x01vorbis")
    if i < 0 or i + 28 > len(head):
        return None
    ch = head[i + 11]
    sr = struct.unpack("<i", head[i + 12:i + 16])[0]
    br = struct.unpack("<i", head[i + 20:i + 24])[0] // 1000
    return ch, sr, br


def _wav_info(path):
    import wave
    try:
        with wave.open(path, "rb") as w:
            return w.getnchannels(), w.getframerate(), None
    except Exception:  # noqa: BLE001
        return None


def decode(path):
    """Декодировать в float64 [n, ch] без клиппинга (float32-тракт ffmpeg).

    Возвращает (x, sr, meta), где meta = {channels, sample_rate, bitrate_kbps, codec}.
    """
    info = _vorbis_info(path)
    codec = "vorbis"
    if info is None:
        info = _wav_info(path)
        codec = "wav"
    if info is None:
        raise ValueError("не ogg и не wav: %s" % path)
    ch, sr, br = info
    cmd = [FF, "-v", "error", "-nostdin", "-i", path, "-f", "f32le", "-acodec", "pcm_f32le",
           "-ac", str(ch), "-ar", str(sr), "-"]
    p = subprocess.run(cmd, capture_output=True)
    if p.returncode != 0 or not p.stdout:
        raise ValueError("ffmpeg не декодировал %s: %s" % (path, p.stderr.decode("utf-8", "replace")[:200]))
    x = np.frombuffer(p.stdout, dtype=np.float32).astype(np.float64)
    n = len(x) // ch
    x = x[: n * ch].reshape(n, ch)
    return x, sr, {"channels": ch, "sample_rate": sr, "bitrate_kbps": br, "codec": codec}


# ───────────────────────────── фильтры ─────────────────────────────

def k_coeffs(fs):
    """Коэффициенты K-взвешивания для частоты fs: ((b1, a1), (b2, a2)).

    Аналиговый прототип + билинейное преобразование с предыскажением — те же
    формулы, что в libebur128; на 48 кГц совпадают с текстом BS.1770.
    """
    f0, g, q = 1681.974450955533, 3.999843853973347, 0.7071752369554196
    k = math.tan(math.pi * f0 / fs)
    vh = 10.0 ** (g / 20.0)
    vb = vh ** 0.4996667741545416
    a0 = 1.0 + k / q + k * k
    b1 = np.array([(vh + vb * k / q + k * k) / a0, 2.0 * (k * k - vh) / a0, (vh - vb * k / q + k * k) / a0])
    a1 = np.array([1.0, 2.0 * (k * k - 1.0) / a0, (1.0 - k / q + k * k) / a0])
    f0, q = 38.13547087602444, 0.5003270373238773
    k = math.tan(math.pi * f0 / fs)
    a0 = 1.0 + k / q + k * k
    b2 = np.array([1.0, -2.0, 1.0])
    a2 = np.array([1.0, 2.0 * (k * k - 1.0) / a0, (1.0 - k / q + k * k) / a0])
    return (b1, a1), (b2, a2)


def k_weight(x, sr):
    """K-взвешивание BS.1770 для частоты sr (не только 48 кГц)."""
    (b1, a1), (b2, a2) = k_coeffs(sr)
    y = signal.lfilter(b1, a1, x, axis=0)
    return signal.lfilter(b2, a2, y, axis=0)


def k_gain_db(freq, sr):
    """Усиление K-взвешивания (дБ) на частоте freq."""
    (b1, a1), (b2, a2) = k_coeffs(sr)
    _, h1 = signal.freqz(b1, a1, worN=[freq], fs=sr)
    _, h2 = signal.freqz(b2, a2, worN=[freq], fs=sr)
    return 20.0 * math.log10(abs(h1[0] * h2[0]))


def a_response_db(f):
    """Аналитическая АЧХ A-взвешивания (IEC 61672), дБ; 0 дБ на 1 кГц."""
    f = np.asarray(f, dtype=float)
    f2 = f ** 2
    ra = (12194.0 ** 2) * f2 ** 2 / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2))
                                   * (f2 + 12194.0 ** 2))
    ra1000 = (12194.0 ** 2) * 1000.0 ** 4 / ((1000.0 ** 2 + 20.6 ** 2)
                                             * math.sqrt((1000.0 ** 2 + 107.7 ** 2) * (1000.0 ** 2 + 737.9 ** 2))
                                             * (1000.0 ** 2 + 12194.0 ** 2))
    with np.errstate(divide="ignore"):
        return 20.0 * np.log10(np.maximum(ra / ra1000, 1e-30))


def a_weighted_ms(seg, sr):
    """Средний квадрат A-взвешенного сигнала по каналам (сумма каналов, веса 1.0).

    Считается в частотной области (Парсеваль): точная аналитическая АЧХ без
    билинейных искажений, которые у фильтра 44,1 кГц дают −1,5 дБ ошибки на 10 кГц.
    """
    n = len(seg)
    f = np.fft.rfftfreq(n, 1.0 / sr)
    w = 10.0 ** (a_response_db(f) / 10.0)
    w[0] = 0.0  # постоянная составляющая в A-взвешивании отсутствует
    total = 0.0
    for c in range(seg.shape[1]):
        p = np.abs(np.fft.rfft(seg[:, c])) ** 2
        s_ = p[0] * w[0] + 2.0 * float((p[1:-1] * w[1:-1]).sum())
        if n % 2 == 0:
            s_ += p[-1] * w[-1]
        total += s_ / (n * n)
    return total


def small_speaker(x, sr, fc=150.0):
    """Модель «малого динамика»: ФВЧ Баттерворта 2-го порядка."""
    sos = signal.butter(2, fc, btype="highpass", fs=sr, output="sos")
    return signal.sosfilt(sos, x, axis=0)


# ───────────────────────────── метрики ─────────────────────────────

def db(v):
    return 20.0 * math.log10(v) if v > 0 else float("-inf")


def block_ms(z, sr, block=0.4, hop=0.1, pad=False):
    """Средний квадрат по каналам для блоков 400 мс с шагом 100 мс. z — взвешенный сигнал."""
    n = int(round(block * sr))
    h = int(round(hop * sr))
    ch = z.shape[1]
    if len(z) < n:
        if not pad:
            return np.zeros((0, ch))
        z = np.vstack([z, np.zeros((n - len(z), ch))])
    cs = np.vstack([np.zeros((1, ch)), np.cumsum(z ** 2, axis=0)])
    starts = np.arange(0, len(z) - n + 1, h)
    return (cs[starts + n] - cs[starts]) / n


def _loud(ms):
    """ms — средние квадраты (блоки × каналы); сумма по каналам с весами 1.0."""
    s = ms.sum(axis=1) if ms.size else np.zeros(0)
    return OFFSET + 10.0 * np.log10(np.maximum(s, 1e-30))


def loudness(x, sr):
    """dict: lufs_i (или None), lufs_m_max, lufs_m_blocks (массив)."""
    z = k_weight(x, sr)
    ms = block_ms(z, sr, pad=False)
    l = _loud(ms)
    lufs_i = None
    if len(l):
        keep = l > -70.0
        if keep.any():
            z_abs = ms[keep].sum(axis=1).mean()
            l_abs = OFFSET + 10.0 * math.log10(max(z_abs, 1e-30))
            rel = l_abs - 10.0
            keep2 = keep & (l > rel)
            if keep2.any():
                lufs_i = OFFSET + 10.0 * math.log10(max(ms[keep2].sum(axis=1).mean(), 1e-30))
    ms_pad = block_ms(z, sr, pad=True)
    l_pad = _loud(ms_pad)
    lufs_m = float(l_pad.max()) if len(l_pad) else float("-inf")
    return {"lufs_i": lufs_i, "lufs_m_max": lufs_m, "lufs_m_blocks": l_pad}


def true_peak(x):
    """Истинный пик (дБTP) по 4× передискретизации; float-тракт сохраняет выбросы > 0 dBFS.

    Считается по кускам с перекрытием, чтобы 120-секундный файл не требовал
    сотен мегабайт. Края файла (по TP_TRIM сэмплов) из измерения исключаются:
    там переходный процесс фильтра, и синус, начинающийся с нуля, даёт ложные
    +0,4…+0,9 дБ.
    """
    n = len(x)
    if n == 0:
        return float("-inf")
    if n <= 2 * TP_TRIM:
        up = signal.resample_poly(x, 4, 1, axis=0)
        return db(float(np.abs(up).max()))
    chunk = 1 << 20
    peak = 0.0
    for start in range(0, n, chunk):
        a = max(0, start - TP_TRIM)
        b = min(n, start + chunk + TP_TRIM)
        up = signal.resample_poly(x[a:b], 4, 1, axis=0)
        lo = (max(start, TP_TRIM) - a) * 4
        hi = (min(start + chunk, n - TP_TRIM) - a) * 4
        seg = up[lo:hi]
        if seg.size:
            peak = max(peak, float(np.abs(seg).max()))
    return db(peak)


def edges(x, sr, rel_db=-40.0, abs_db=-60.0):
    """Задержка атаки и хвост: мс до первого / после последнего сэмпла выше порога."""
    a = np.abs(x).max(axis=1)
    pk = float(a.max())
    if pk <= 0:
        return {"lead_rel_ms": float("inf"), "tail_rel_ms": float("inf"),
                "lead_abs_ms": float("inf"), "tail_abs_ms": float("inf")}
    thr_rel = pk * 10 ** (rel_db / 20.0)
    thr_abs = 10 ** (abs_db / 20.0)
    idx = np.nonzero(a > thr_rel)[0]
    idx2 = np.nonzero(a > thr_abs)[0]
    n = len(a)
    return {
        "lead_rel_ms": 1000.0 * idx[0] / sr, "tail_rel_ms": 1000.0 * (n - 1 - idx[-1]) / sr,
        "lead_abs_ms": 1000.0 * idx2[0] / sr, "tail_abs_ms": 1000.0 * (n - 1 - idx2[-1]) / sr,
    }


def end_levels(x, sr, win_ms=2.0):
    """Уровни на самом краю файла — щёлчки включения и обрыва хвоста.

    start_dbfs/end_dbfs — модуль первого/последнего сэмпла; head_rms/end_rms —
    RMS первых/последних win_ms. У обрезанного хвоста end_rms высокое.
    """
    n = int(round(win_ms * sr / 1000.0))
    m = np.abs(x).max(axis=1)
    head = x[:n]
    tail = x[-n:]
    return {
        "start_dbfs": db(float(m[0])), "end_dbfs": db(float(m[-1])),
        "head_rms_dbfs": db(math.sqrt(float((head ** 2).mean()))),
        "end_rms_dbfs": db(math.sqrt(float((tail ** 2).mean()))),
    }


def measure(path):
    """Полный паспорт файла."""
    x, sr, meta = decode(path)
    a = np.abs(x).max(axis=1)
    peak = db(float(a.max()))
    rms = db(math.sqrt(float((x ** 2).mean())))
    ld = loudness(x, sr)
    tp = true_peak(x)
    e = edges(x, sr)
    return {
        "file": os.path.basename(path), "path": path,
        "duration_s": len(x) / sr, **meta,
        "peak_dbfs": peak, "true_peak_dbtp": tp, "rms_dbfs": rms,
        "crest_db": peak - rms, "dc": float(x.mean()),
        "lufs_i": ld["lufs_i"], "lufs_m_max": ld["lufs_m_max"],
        "plr_db": (tp - ld["lufs_i"]) if ld["lufs_i"] is not None else None,
        **e, **end_levels(x, sr),
    }


def translate(path):
    """Потери на малом динамике и при тихом прослушивании (A-взвешивание)."""
    x, sr, meta = decode(path)
    full = loudness(x, sr)
    zk = k_weight(x, sr)
    ms = block_ms(zk, sr, pad=True)
    l = _loud(ms)
    i = int(l.argmax())
    n = int(round(0.4 * sr))
    h = int(round(0.1 * sr))
    start = i * h
    seg = x[start:start + n]
    if len(seg) < n:
        seg = np.vstack([seg, np.zeros((n - len(seg), x.shape[1]))])
    l_a = OFFSET + 10.0 * math.log10(max(a_weighted_ms(seg, sr), 1e-30))
    zs = k_weight(small_speaker(seg, sr), sr)  # K-взвешивание ПОСЛЕ фильтра динамика
    l_s = OFFSET + 10.0 * math.log10(max(float((zs ** 2).sum(axis=1).mean()), 1e-30))
    f, p = signal.welch(x.mean(axis=1), fs=sr, nperseg=min(8192, max(256, len(x))), window="hann")
    tot = float(p.sum())
    low = float(p[f < 150.0].sum())
    return {
        "file": os.path.basename(path), "duration_s": len(x) / sr,
        "lufs_m_max": full["lufs_m_max"], "lufs_i": full["lufs_i"],
        "l_small": l_s, "delta_small_db": full["lufs_m_max"] - l_s,
        "l_a": l_a, "delta_a_db": full["lufs_m_max"] - l_a,
        "energy_below_150_pct": 100.0 * low / tot if tot > 0 else 0.0,
    }


# ───────────────────────────── наложение ─────────────────────────────

THIRD_BANDS = [200.0 * 2 ** (k / 3.0) for k in range(0, 17)]  # 200 Гц … 8 кГц


def _band_levels(x1d, sr):
    nper = min(4096, max(256, len(x1d)))
    f, p = signal.welch(x1d, fs=sr, nperseg=nper, window="hann", noverlap=nper // 2)
    out = []
    for fc in THIRD_BANDS:
        lo, hi = fc * 2 ** (-1 / 6), fc * 2 ** (1 / 6)
        m = (f >= lo) & (f < hi)
        out.append(float(p[m].sum()) if m.any() else 0.0)
    return np.array(out), f, p


def tonality(x1d, sr):
    """Спектральная плоскостность 200 Гц…8 кГц: 1 — шум, → 0 — тональный звук."""
    f, p = signal.welch(x1d, fs=sr, nperseg=min(4096, max(256, len(x1d))), window="hann")
    m = (f >= 200.0) & (f <= 8000.0) & (p > 0)
    if not m.any():
        return 0.0
    pp = p[m]
    return float(np.exp(np.mean(np.log(pp))) / np.mean(pp))


def body_seconds(x1d, sr, rel_db=-20.0):
    """Длительность «тела»: секунды, в течение которых уровень выше −20 дБ от пика."""
    a = np.abs(x1d)
    pk = float(a.max())
    if pk <= 0:
        return 0.0
    n = int(0.01 * sr)
    if len(a) < n:
        return len(a) / sr
    env = np.sqrt(np.convolve(a ** 2, np.ones(n) / n, mode="same"))
    return float((env > pk * 10 ** (rel_db / 20.0)).sum()) / sr


def overlap(path, delays_ms=(0, 2, 5, 20, 50, 150, 400)):
    """Наложение копий файла: пик суммы и гребёнка в 1/3-октавных полосах."""
    x, sr, meta = decode(path)
    x1 = x.mean(axis=1)
    pk = db(float(np.abs(x1).max()))
    base, _, _ = _band_levels(x1, sr)
    bmax = float(base.max())
    rows = []
    for d_ms in delays_ms:
        d = int(round(d_ms * sr / 1000.0))
        if d >= len(x1):
            rows.append({"delay_ms": d_ms, "overlap": False})
            continue
        y = x1.copy()
        y[d:] += x1[: len(x1) - d]
        pk_sum = db(float(np.abs(y).max()))
        row = {"delay_ms": d_ms, "overlap": True, "peak_sum_dbfs": pk_sum,
               "coherent_gain_db": pk_sum - pk}
        if d > 0:
            bl, _, _ = _band_levels(y, sr)
            ok = base > bmax * 10 ** (-50.0 / 10.0)  # только полосы, где есть энергия
            dev = 10.0 * np.log10(np.maximum(bl[ok], 1e-30) / base[ok]) - 3.0103
            fc = np.array(THIRD_BANDS)[ok]
            j = int(dev.argmin())
            k = int(dev.argmax())
            row.update({"notch_db": float(dev[j]), "notch_hz": float(fc[j]),
                        "bump_db": float(dev[k]), "bump_hz": float(fc[k])})
        rows.append(row)
    return {"file": os.path.basename(path), "duration_s": len(x1) / sr,
            "peak_dbfs": pk, "tonality": tonality(x1, sr), "body_s": body_seconds(x1, sr),
            "rows": rows}


# ───────────────────────────── «толпа» (stack) ─────────────────────────────

def _oversample(x1d, gain=1.0):
    """4× передискретизация с усилением gain (float32 — суммы считаются быстро)."""
    return signal.resample_poly(x1d * gain, 4, 1).astype(np.float32)


def _sum4(xs4, delays):
    """Истинный пик суммы уже передискретизированных сигналов с целыми задержками (в 1/4 сэмпла)."""
    n = max(len(x) for x in xs4) + max(delays) + 1
    y = np.zeros(n, dtype=np.float32)
    for x4, d in zip(xs4, delays):
        y[d:d + len(x4)] += x4
    return db(float(np.abs(y).max()))


def stack(paths, gain=1.0, ks=(2, 3, 4, 6, 8), repeats=200, spread_ms=50.0, seed=20261203,
          max_len_s=30.0, gains=None):
    """Сколько одновременных копий выдерживает микшер без клиппинга.

    Модель движка (1.20.1, проверено по исходникам клиента): каждый источник
    получает усиление clamp(json_volume × code_volume × category, 0, 1), OpenAL
    складывает источники в float, а выход устройства клиппируется выше 0 dBFS.
    Поэтому «громкость толпы» — не сумма LUFS, а пик суммы.

    В каждом розыгрыше берётся k файлов из банка события (равновероятно) и
    задержки 0…spread_ms с точностью 1/4 сэмпла (мобы получают урон в разные
    тики одного удара). Пик суммы считается точно: файлы передискретизируются
    один раз, сумма складывается уже в 4× (передискретизация линейна).
    `gains` — усиление каждого файла банка (когда у записей sounds.json разные
    `volume`); если не задано, ко всем применяется `gain`.
    Возвращает по каждому k: медиану, 95-й перцентиль и максимум истинного пика
    суммы и долю розыгрышей выше 0 dBTP.
    """
    if gains is None:
        gains = [gain] * len(paths)
    if len(gains) != len(paths):
        raise ValueError("gains: %d значений на %d файлов" % (len(gains), len(paths)))
    if any(g > 1.0 for g in gains):
        raise ValueError("усиление источника в движке зажимается до 1,0")
    xs4 = []
    sr = None
    for p, g in zip(paths, gains):
        x, s_, _ = decode(p)
        if s_ != sr and sr is not None:
            raise ValueError("разные частоты дискретизации в банке")
        sr = s_
        if len(x) / s_ > max_len_s:
            raise ValueError("файл длиннее %.0f с — для «толпы» не используется: %s" % (max_len_s, p))
        xs4.append(_oversample(x.mean(axis=1), g))
    if sr is None:
        raise ValueError("нет файлов")
    rng = np.random.default_rng(seed)
    max_delay = int(round(spread_ms * sr / 1000.0)) * 4
    rows = []
    for k in ks:
        peaks = np.empty(repeats)
        for r in range(repeats):
            picks = [int(rng.integers(len(xs4))) for _ in range(k)]
            delays = [int(rng.integers(0, max_delay + 1)) for _ in range(k)]
            peaks[r] = _sum4([xs4[i] for i in picks], delays)
        rows.append({
            "k": k, "median_dbtp": float(np.median(peaks)),
            "p95_dbtp": float(np.percentile(peaks, 95)), "max_dbtp": float(peaks.max()),
            "share_over_0": float((peaks > 0.0).mean()),
        })
    return {"files": [os.path.basename(p) for p in paths], "gain": gain, "gains": list(gains),
            "repeats": repeats, "spread_ms": spread_ms, "rows": rows}


# ───────────────────────────── самопроверка ─────────────────────────────

def _write_wav(path, x, sr):
    import wave
    x = np.clip(x, -1.0, 1.0)
    pcm = np.round(x * 32767.0).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def _ffmpeg_ebur128(path):
    p = subprocess.run([FF, "-nostdin", "-hide_banner", "-i", path, "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True)
    txt = p.stderr.decode("utf-8", "replace")
    tail = txt[txt.rfind("Summary:"):]
    i_val = tp_val = None
    for line in tail.splitlines():
        s = line.strip()
        if s.startswith("I:"):
            i_val = float(s.split()[1])
        if s.startswith("Peak:"):
            tp_val = float(s.split()[1])
    return i_val, tp_val


def _analytic_i(segs, total_s, sr, ch=1):
    """Независимая «теория»: блоки 400 мс по аналитическим энергиям сегментов.

    segs — список (начало_с, конец_с, амплитуда_дБFS, частота_Гц). Ни фильтрации,
    ни декодирования: только доли покрытия блока и усиление K-взвешивания на частоте.
    """
    n = int(round(0.4 * sr))
    h = int(round(0.1 * sr))
    total = int(round(total_s * sr))
    starts = np.arange(0, total - n + 1, h)
    ms = np.zeros(len(starts))
    for a_s, b_s, a_db, f in segs:
        a, b = int(round(a_s * sr)), int(round(b_s * sr))
        e = (10 ** (a_db / 20.0)) ** 2 / 2.0 * 10 ** (k_gain_db(f, sr) / 10.0) * ch
        ov = np.clip(np.minimum(starts + n, b) - np.maximum(starts, a), 0, None) / n
        ms += e * ov
    l = OFFSET + 10.0 * np.log10(np.maximum(ms, 1e-30))
    keep = l > -70.0
    if not keep.any():
        return None
    l_abs = OFFSET + 10.0 * math.log10(ms[keep].mean())
    keep2 = keep & (l > l_abs - 10.0)
    return OFFSET + 10.0 * math.log10(ms[keep2].mean())


def validate(workdir=None, tol_theory=0.02, tol_ff=0.15, tol_tp=0.1):
    """Самопроверка прибора.

    1) K-взвешивание на 48 кГц против коэффициентов из текста BS.1770;
    2) синусы с известной амплитудой против независимой аналитической модели
       блоков (см. _analytic_i): файлы окружены тишиной по 0,1 с, поэтому
       «частичные» блоки на границах сигнала учитываются точно;
    3) сверка с ffmpeg ebur128 (у ffmpeg свой ресемплер 44,1→48 кГц — допуск 0,15 LU);
    4) истинный пик: против амплитуды (только 100 Гц и 1 кГц — у ВЧ-синуса
       включение даёт настоящий выброс восстановленного сигнала) и против ffmpeg;
    5) A-взвешивание против таблицы IEC 61672;
    6) короткий звук: LUFS-I не определена, LUFS-M max — через дополнение нулями.
    """
    import tempfile
    sr = 44100
    tmp = workdir or tempfile.mkdtemp(prefix="soundlab_")
    os.makedirs(tmp, exist_ok=True)
    pad = np.zeros((int(0.1 * sr), 1))
    cases = []

    def sine(f, dur=4.8):
        t = np.arange(int(round(dur * sr))) / sr
        return np.sin(2 * np.pi * f * t)[:, None]

    def add(name, x, segs, ch=1, exp_tp=None, i_defined=True):
        """segs=None — аналитической модели нет (шум); i_defined=False — I не должна существовать."""
        p = os.path.join(tmp, name + ".wav")
        _write_wav(p, x, sr)
        exp = _analytic_i(segs, len(x) / sr, sr, ch) if segs else None
        cases.append((name, p, exp, exp_tp, i_defined))

    d = 4.8
    s1 = sine(1000.0)
    add("sine1k_mono_m23", np.vstack([pad, s1 * 10 ** (-23 / 20.0), pad]), [(0.1, 0.1 + d, -23.0, 1000.0)], 1, -23.0)
    add("sine1k_stereo_m23", np.vstack([np.hstack([pad, pad]), np.hstack([s1, s1]) * 10 ** (-23 / 20.0),
                                        np.hstack([pad, pad])]), [(0.1, 0.1 + d, -23.0, 1000.0)], 2, -23.0)
    add("sine1k_m23_plus_4s_silence",
        np.vstack([pad, s1 * 10 ** (-23 / 20.0), np.zeros((int(4 * sr), 1))]),
        [(0.1, 0.1 + d, -23.0, 1000.0)], 1, -23.0)
    add("sine1k_m40_then_m20",
        np.vstack([pad, sine(1000.0) * 10 ** (-40 / 20.0), sine(1000.0) * 10 ** (-20 / 20.0), pad]),
        [(0.1, 0.1 + d, -40.0, 1000.0), (0.1 + d, 0.1 + 2 * d, -20.0, 1000.0)], 1, -20.0)
    add("sine100_m23", np.vstack([pad, sine(100.0) * 10 ** (-23 / 20.0), pad]), [(0.1, 0.1 + d, -23.0, 100.0)], 1, -23.0)
    add("sine8k_m23", np.vstack([pad, sine(8000.0) * 10 ** (-23 / 20.0), pad]), [(0.1, 0.1 + d, -23.0, 8000.0)], 1, None)
    rng = np.random.default_rng(20261203)
    add("noise_4p8s", np.vstack([pad, rng.uniform(-1, 1, (int(d * sr), 1)) * 10 ** (-12 / 20.0), pad]), None, 1, None)
    add("click_50ms", np.vstack([pad, sine(1000.0, 0.05) * 10 ** (-6 / 20.0), pad]), None, 1, -6.0, False)

    ok = True
    print("1) K-взвешивание, 48 кГц: расчёт против коэффициентов BS.1770")
    (b1, a1), (b2, a2) = k_coeffs(48000)
    for nm, got, want in (("полка b", b1, ITU_SHELF_B), ("полка a", a1, ITU_SHELF_A),
                          ("ФВЧ b", b2, ITU_HP_B), ("ФВЧ a", a2, ITU_HP_A)):
        err = float(np.abs(np.asarray(got) - np.asarray(want)).max())
        good = err <= 1e-6
        ok = ok and good
        print("   %-8s max|Δ| = %.2e  %s" % (nm, err, "ok" if good else "РАСХОЖДЕНИЕ"))
    # 0 dBFS, 1 кГц, один канал → по тексту BS.1770 «−3,01 LKFS»; точное значение
    # по опубликованным коэффициентам: −0,691 + 10·lg(0,5) + G_K(1 кГц).
    g1k = k_gain_db(1000.0, 48000)
    l0 = OFFSET + 10 * math.log10(0.5) + g1k
    good = abs(l0 + 3.01) <= 0.01
    ok = ok and good
    print("   0 dBFS, 1 кГц, один канал: %.4f LKFS (в стандарте −3,01)  %s"
          % (l0, "ok" if good else "РАСХОЖДЕНИЕ"))

    print("\n2–4) Эталонные сигналы 44,1 кГц, 16 бит (I: моя / аналитика / ffmpeg; TP: моя / амплитуда / ffmpeg)")
    print("%-30s %9s %9s %9s | %9s %9s %9s  %s" % ("сигнал", "I моя", "I анал.", "I ffmpeg", "TP моя", "TP ампл.", "TP ffmpeg", "вердикт"))
    for name, p, exp, exp_tp, i_defined in cases:
        x, s_, _ = decode(p)
        ld = loudness(x, s_)
        tp = true_peak(x)
        fi, ftp = _ffmpeg_ebur128(p)
        i_my = ld["lufs_i"]
        bad = []
        if exp is not None and (i_my is None or abs(i_my - exp) > tol_theory):
            bad.append("I≠аналитика")
        if not i_defined and i_my is not None:
            bad.append("I определена, хотя не должна")
        # ffmpeg для файлов короче 400 мс печатает I = −70: это «не определено», а не число
        if fi is not None and fi > -69.9 and (i_my is None or abs(i_my - fi) > tol_ff):
            bad.append("I≠ffmpeg")
        if exp_tp is not None and abs(tp - exp_tp) > tol_tp:
            bad.append("TP≠амплитуда")
        if ftp is not None and abs(tp - ftp) > 0.3:
            bad.append("TP≠ffmpeg")
        if bad:
            ok = False
        print("%-30s %9s %9s %9s | %9s %9s %9s  %s" % (
            name, "—" if i_my is None else "%.3f" % i_my, "—" if exp is None else "%.3f" % exp,
            "—" if fi is None else "%.2f" % fi, "%.3f" % tp, "—" if exp_tp is None else "%.2f" % exp_tp,
            "—" if ftp is None else "%.2f" % ftp, "; ".join(bad) or "ok"))

    print("\n5) A-взвешивание")
    print("   5а) аналитическая АЧХ против таблицы IEC 61672")
    for f0, want in ((31.5, -39.4), (63.0, -26.2), (100.0, -19.1), (1000.0, 0.0), (4000.0, 1.0), (10000.0, -2.5)):
        got = float(a_response_db(f0))
        good = abs(got - want) <= 0.3
        ok = ok and good
        print("      %8.1f Гц: %7.2f дБ (таблица %6.1f)  %s" % (f0, got, want, "ok" if good else "РАСХОЖДЕНИЕ"))
    print("   5б) применение к сигналу (Парсеваль): синус 1 кГц, 0,4 с — целое число периодов")
    seg = sine(1000.0, 0.4)
    got = 10.0 * math.log10(a_weighted_ms(seg, sr) / float((seg ** 2).sum(axis=1).mean()))
    good = abs(got - float(a_response_db(1000.0))) <= 0.01
    ok = ok and good
    print("      измерено %.4f дБ, АЧХ %.4f дБ  %s" % (got, float(a_response_db(1000.0)), "ok" if good else "РАСХОЖДЕНИЕ"))

    print("\n6) Короткий звук (50 мс, 1 кГц, −6 дБFS, тишина по 0,1 с по краям)")
    x, s_, _ = decode(os.path.join(tmp, "click_50ms.wav"))
    ld = loudness(x, s_)
    exp_m = OFFSET + 10 * math.log10((10 ** (-6 / 20.0)) ** 2 / 2.0 * 0.05 / 0.4) + k_gain_db(1000.0, sr)
    good = abs(ld["lufs_m_max"] - exp_m) <= 0.02 and ld["lufs_i"] is None
    ok = ok and good
    print("   LUFS-I = %s (ожидается «—»), LUFS-M max = %.3f (ожидается %.3f)  %s"
          % ("—" if ld["lufs_i"] is None else "%.3f" % ld["lufs_i"], ld["lufs_m_max"], exp_m,
             "ok" if good else "РАСХОЖДЕНИЕ"))

    print("\n7) Сумма передискретизированных сигналов (метод «толпы») против полного расчёта")
    rng2 = np.random.default_rng(7)
    na = rng2.uniform(-1, 1, int(1.5 * sr)) * 10 ** (-9 / 20.0)
    nb = rng2.uniform(-1, 1, int(1.2 * sr)) * 10 ** (-12 / 20.0)
    d = int(0.0073 * sr)
    y = np.zeros(max(len(na), len(nb) + d))
    y[:len(na)] += na
    y[d:d + len(nb)] += nb
    exact = true_peak(y[:, None])
    fast = _sum4([_oversample(na), _oversample(nb)], [0, d * 4])
    good = abs(exact - fast) <= 0.05
    ok = ok and good
    print("   шум 1,5 с + шум 1,2 с через 7,3 мс: полный %.3f, быстрый %.3f dBTP  %s"
          % (exact, fast, "ok" if good else "РАСХОЖДЕНИЕ"))
    # две копии синуса с задержкой 20 мс — когерентная сумма: ровно +6,02 дБ
    one = np.vstack([pad, s1 * 10 ** (-23 / 20.0), pad])[:, 0]
    g = _sum4([_oversample(one), _oversample(one)], [0, int(0.020 * sr) * 4]) - _sum4([_oversample(one)], [0])
    good = abs(g - 6.0206) <= 0.05
    ok = ok and good
    print("   две копии синуса с задержкой 20 мс: %+.3f дБ (когерентная сумма +6,021)  %s"
          % (g, "ok" if good else "РАСХОЖДЕНИЕ"))

    print("\nИТОГ: %s" % ("ПРИБОР ВЕРЕН" if ok else "ПРИБОР НЕ ПРОШЁЛ САМОПРОВЕРКУ"))
    return 0 if ok else 2


# ───────────────────────────── CLI ─────────────────────────────

def _fmt(v, nd=2, dash="—"):
    if v is None:
        return dash
    if isinstance(v, float) and (math.isinf(v) or math.isnan(v)):
        return "inf" if v > 0 else "-inf"
    return ("%." + str(nd) + "f") % v


def cmd_meter(args):
    rows = []
    print("%-44s %7s %2s %7s %7s %7s %6s %8s %8s %6s %7s %7s %8s %8s" % (
        "файл", "длит,с", "ch", "пик", "TP", "RMS", "крест", "LUFS-I", "LUFS-M", "PLR", "атака", "хвост", "нач.RMS", "кон.RMS"))
    for p in args.files:
        try:
            m = measure(p)
        except Exception as e:  # noqa: BLE001
            print("ОШИБКА декодирования %s: %s" % (p, e), file=sys.stderr)
            return 1
        rows.append(m)
        print("%-44s %7.2f %2d %7.2f %7.2f %7.2f %6.2f %8s %8s %6s %7.1f %7.1f %8s %8s" % (
            m["file"][:44], m["duration_s"], m["channels"], m["peak_dbfs"], m["true_peak_dbtp"],
            m["rms_dbfs"], m["crest_db"], _fmt(m["lufs_i"]), _fmt(m["lufs_m_max"]), _fmt(m["plr_db"]),
            m["lead_rel_ms"], m["tail_rel_ms"], _fmt(m["head_rms_dbfs"], 1), _fmt(m["end_rms_dbfs"], 1)))
    print("\nпик — сэмпловый максимум декода, дБFS; TP — истинный пик (4×), дБTP; LUFS-M — максимум окна 400 мс;")
    print("PLR = TP − LUFS-I; атака/хвост — мс до первого/после последнего сэмпла выше −40 дБ от пика;")
    print("нач.RMS/кон.RMS — RMS первых/последних 2 мс: высокий кон.RMS у one-shot = обрезанный хвост (щелчок).")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
        print("JSON: %s" % args.json)
    return 0


def cmd_translate(args):
    rows = []
    print("%-44s %7s %8s %8s %8s %8s %8s %9s" % (
        "файл", "длит,с", "LUFS-M", "малый", "Δsmall", "L(A)", "ΔA", "<150 Гц%"))
    for p in args.files:
        try:
            m = translate(p)
        except Exception as e:  # noqa: BLE001
            print("ОШИБКА декодирования %s: %s" % (p, e), file=sys.stderr)
            return 1
        rows.append(m)
        print("%-44s %7.2f %8s %8s %8s %8s %8s %9.1f" % (
            m["file"][:44], m["duration_s"], _fmt(m["lufs_m_max"]), _fmt(m["l_small"]),
            _fmt(m["delta_small_db"]), _fmt(m["l_a"]), _fmt(m["delta_a_db"]), m["energy_below_150_pct"]))
    print("\nΔsmall = LUFS-M − уровень после ФВЧ 150 Гц (2-й порядок): сколько громкости теряет звук на малом динамике.")
    print("ΔA = L_K − L_A на том же окне 400 мс: > 0 — громкость «сидит» на басу, который ухо теряет при тихой игре.")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
        print("JSON: %s" % args.json)
    return 0


def cmd_overlap(args):
    out = []
    print("%-44s %6s | %s" % ("файл", "задерж", "пик суммы / когерентный выигрыш / вырезка / горб (полоса)"))
    for p in args.files:
        try:
            m = overlap(p)
        except Exception as e:  # noqa: BLE001
            print("ОШИБКА декодирования %s: %s" % (p, e), file=sys.stderr)
            return 1
        if args.volume is not None:
            m["volume"] = args.volume
        out.append(m)
        print("%-44s  тональность %.3f, тело %.3f с, пик %.2f dBFS" % (
            m["file"][:44], m["tonality"], m["body_s"], m["peak_dbfs"]))
        for r in m["rows"]:
            if not r["overlap"]:
                print("%-44s %6d | нет наложения (файл короче задержки)" % ("", r["delay_ms"]))
                continue
            extra = ""
            if args.volume is not None:
                extra = "  → с громкостью %.3f: %+.2f dBFS" % (args.volume, r["peak_sum_dbfs"] + 20 * math.log10(args.volume))
            notch = ("вырезка %6.1f дБ @ %5.0f Гц; горб %+5.1f дБ @ %5.0f Гц" % (
                r["notch_db"], r["notch_hz"], r["bump_db"], r["bump_hz"])) if "notch_db" in r else "когерентное сложение"
            print("%-44s %6d | %7.2f dBFS / %+5.2f дБ / %s%s" % (
                "", r["delay_ms"], r["peak_sum_dbfs"], r["coherent_gain_db"], notch, extra))
    print("\nВырезка/горб — отклонение уровня 1/3-октавной полосы от некогерентной суммы (+3,01 дБ).")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        print("JSON: %s" % args.json)
    return 0


def cmd_stack(args):
    if args.gain > 1.0:
        print("Усиление источника в движке зажимается до 1,0 (calculateVolume → clamp) — gain > 1 недопустим.",
              file=sys.stderr)
        return 1
    ks = tuple(int(v) for v in args.ks.split(",") if v.strip())
    gains = None
    if args.gains:
        try:
            gains = [float(v) for v in args.gains.split(",") if v.strip()]
        except ValueError:
            print("--gains: ожидается список чисел через запятую", file=sys.stderr)
            return 1
    try:
        m = stack(args.files, args.gain, ks, args.repeats, args.spread_ms, args.seed, gains=gains)
    except Exception as e:  # noqa: BLE001
        print("ОШИБКА: %s" % e, file=sys.stderr)
        return 1
    print("«Толпа»: %d файл(ов), усиление %s, %d розыгрышей, разброс задержек 0…%.0f мс"
          % (len(m["files"]), ", ".join("%.3f" % g for g in m["gains"]), m["repeats"], m["spread_ms"]))
    print("%4s %12s %12s %12s %10s" % ("k", "медиана", "p95", "макс", ">0 dBTP"))
    for r in m["rows"]:
        print("%4d %12s %12s %12s %9.1f%%" % (
            r["k"], _fmt(r["median_dbtp"]), _fmt(r["p95_dbtp"]), _fmt(r["max_dbtp"]), 100.0 * r["share_over_0"]))
    print("\nЗначения — истинный пик суммы k копий, дБTP. Выше 0 dBTP микшер клиппирует на выходе устройства.")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(m, f, ensure_ascii=False, indent=1)
        print("JSON: %s" % args.json)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Измерительная лаборатория Звука (BS.1770 / true peak / переносимость / наложение)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("meter", "translate"):
        s = sub.add_parser(name)
        s.add_argument("files", nargs="+")
        s.add_argument("--json")
    s = sub.add_parser("overlap")
    s.add_argument("files", nargs="+")
    s.add_argument("--volume", type=float, default=None, help="громкость события (sounds.json × код) для оценки клиппинга")
    s.add_argument("--json")
    s = sub.add_parser("stack")
    s.add_argument("files", nargs="+")
    s.add_argument("--gain", type=float, default=1.0, help="усиление источника после зажима движка (≤ 1)")
    s.add_argument("--gains", default=None,
                   help="усиление каждого файла банка через запятую (разные volume в sounds.json)")
    s.add_argument("--ks", default="2,3,4,6,8")
    s.add_argument("--repeats", type=int, default=200)
    s.add_argument("--spread-ms", type=float, default=50.0)
    s.add_argument("--seed", type=int, default=20261203)
    s.add_argument("--json")
    s = sub.add_parser("validate")
    s.add_argument("--workdir", default=None)
    s.add_argument("--tol-theory", type=float, default=0.02)
    s.add_argument("--tol-ff", type=float, default=0.15)
    s.add_argument("--tol-tp", type=float, default=0.1)
    args = ap.parse_args(argv)
    try:
        if args.cmd == "validate":
            return validate(args.workdir, args.tol_theory, args.tol_ff, args.tol_tp)
        if args.cmd == "meter":
            return cmd_meter(args)
        if args.cmd == "translate":
            return cmd_translate(args)
        if args.cmd == "overlap":
            return cmd_overlap(args)
        if args.cmd == "stack":
            return cmd_stack(args)
    except FileNotFoundError as e:
        print("Не найден декодер ffmpeg (%s). Укажи FFMPEG=/путь/к/ffmpeg или поставь imageio_ffmpeg." % e, file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
