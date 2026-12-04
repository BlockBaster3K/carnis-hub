#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Признаки звука для проверки «материальности» банка.

  flat   — спектральная плоскостность 300–6000 Гц (1 = белый шум, 0 = тон);
  tonal  — доля энергии в узких пиках (> 12 дБ над локальной медианой);
  cent   — спектральный центроид, Гц;
  sub    — доля энергии ниже 150 Гц, %;
  att    — время до 50 % огибающей, мс;
  onsets — число «событий» в секунду (пики спектрального потока);
  pitch  — выраженность высоты (макс. норм. автокорреляции 80–2500 Гц);
  mod    — глубина амплитудной модуляции, дБ (std уровня в окнах 20 мс);
  zcr    — пересечений нуля в секунду;
  crest  — пик/RMS, дБ.
"""
import math
import os
import sys

import numpy as np
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import soundlab  # noqa: E402


def _mono(path):
    x, sr, _ = soundlab.decode(path)
    return x.mean(axis=1), sr


def features(path):
    x, sr = _mono(path)
    n = len(x)
    nper = 1024
    f, t, S = signal.spectrogram(x, fs=sr, nperseg=nper, noverlap=nper // 2, window="hann", mode="psd")
    band = (f >= 300) & (f <= 6000)
    P = S[band] + 1e-18
    fb = f[band]
    flat = float(np.median(np.exp(np.mean(np.log(P), axis=0)) / np.mean(P, axis=0)))
    P2 = S[(f >= 80) & (f <= 8000)] + 1e-18
    L = 10 * np.log10(P2)
    med = signal.medfilt(L, kernel_size=(31, 1))
    prom = L - med
    tonal = float(np.sum(P2 * (prom > 12.0)) / np.sum(P2))
    mag = np.sqrt(P)
    cent = float(np.sum(fb[:, None] * mag, axis=0).sum() / max(1e-18, mag.sum()))
    tot = S.sum(axis=0)
    sub = float(100.0 * S[f < 150].sum() / max(1e-18, tot.sum()))
    env = np.abs(signal.hilbert(x)) if n < sr * 20 else np.abs(x)
    env = np.convolve(env, np.ones(64) / 64.0, mode="same")
    pk = float(env.max())
    att = 1000.0 * int(np.argmax(env >= 0.5 * pk)) / sr
    # события: спектральный поток
    M = np.log1p(1000.0 * S[(f >= 100) & (f <= 8000)])
    flux = np.maximum(0.0, np.diff(M, axis=1)).sum(axis=0)
    thr = 0.25 * float(np.max(flux)) if len(flux) else 0.0
    pk_idx, _ = signal.find_peaks(flux, height=thr, distance=max(1, int(0.03 * sr / (nper // 2))))
    onsets = float(len(pk_idx) / (n / sr))
    # высота: нормированная автокорреляция
    fr = 2048
    hop = 1024
    sal = []
    if n >= fr:
        for i in range(0, n - fr, hop):
            seg = x[i:i + fr]
            e = float(np.sum(seg ** 2))
            if e < 1e-4 * float(np.sum(x ** 2)):
                continue
            seg = seg - seg.mean()
            ac = signal.fftconvolve(seg, seg[::-1], mode="full")[fr - 1:]
            ac = ac / (ac[0] + 1e-18)
            lo, hi = int(sr / 2500.0), int(sr / 80.0)
            sal.append(float(np.max(ac[lo:hi])))
    pitch = float(np.median(sal)) if sal else 0.0
    # модуляция
    w = int(0.02 * sr)
    k = n // w
    if k > 2:
        r = np.sqrt(np.mean(x[:k * w].reshape(k, w) ** 2, axis=1) + 1e-18)
        keep = r > r.max() * 10 ** (-40 / 20.0)
        mod = float(np.std(20 * np.log10(r[keep]))) if keep.sum() > 2 else 0.0
    else:
        mod = 0.0
    zcr = float(np.mean(np.abs(np.diff(np.signbit(x)))) * sr / 2.0)
    crest = float(20 * math.log10(max(1e-9, float(np.abs(x).max())) / max(1e-9, float(np.sqrt(np.mean(x ** 2))))))
    return dict(dur=round(n / sr, 3), flat=round(flat, 3), tonal=round(tonal, 3), cent=round(cent), sub=round(sub, 1),
                att=round(att, 1), onsets=round(onsets, 2), pitch=round(pitch, 3), mod=round(mod, 2),
                zcr=round(zcr), crest=round(crest, 1))


def noise_like(r):
    """Прежний критерий «шумоподобности»: плоский спектр или нет выраженных пиков."""
    return r["flat"] > 0.25 or (r["tonal"] < 0.10 and r["cent"] > 0)
