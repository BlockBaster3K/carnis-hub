# -*- coding: utf-8 -*-
"""Голоса: существо Улья, амальгам, заражённые мобы.

Голос = глоттальный источник (периодические импульсы с джиттером, шиммером,
субгармониками и «хрипом») через три формантных резонатора, которые движутся
между гласными. Поверх — «подпись» существа: клокотание (пузырьки), стрекот
(хитиновые щелчки), костяной грохот, скрип, шипение.
"""
import math

import numpy as np

from .core import (SR, TAU, body, bp, bubbles, click_grain, colored, crackle, env_bell, env_exp, env_pts,
                   formants, glottal, hp, lp, mix, n_of, norm, reverb, softclip, stick_slip, sweep_sine, thump,
                   track, vowels)
from .recipes_mat import (bone_snap, flesh_hit, flesh_hit_deep, hiss, impact, membrane_wobble, pop, squelch,
                          wet_slap)

VOW = vowels()
VOW["h"] = VOW["uh"]      # «uh» одной буквой


def vowel_track(dur, seq, scale=1.0, glide=0.4):
    """Последовательность гласных → траектории F1, F2, F3 [(t, Гц), ...]."""
    k = len(seq)
    pts = [[], [], []]
    for i, ch in enumerate(seq):
        t0 = dur * i / k
        t1 = dur * (i + 1) / k
        f = VOW[ch]
        for j in range(3):
            pts[j].append((t0 + (t1 - t0) * (0.5 - glide / 2.0), f[j] * scale))
            pts[j].append((t0 + (t1 - t0) * (0.5 + glide / 2.0), f[j] * scale))
    for j in range(3):
        pts[j] = [(0.0, pts[j][0][1])] + pts[j] + [(dur, pts[j][-1][1])]
    return pts


def voice(rng, dur, f0_pts, seq, scale=1.0, amp_pts=None, alpha=1.0, jitter=0.03, shimmer=0.15, sub=0.3,
          fry=0.0, breath=0.15, vib=(0.0, 5.0), bw=(110.0, 140.0, 200.0), fg=(1.0, 0.8, 0.45), rough=0.0,
          rough_hz=35.0, chest=0.4, fmax=5500.0, tracks=None, lowcut=110.0):
    """Голосовой тракт (аддитивный источник + форманты).

    Суммируются гармоники f0(t) с наклоном k^(-alpha) (α=1 — «сжатый» рык),
    каждая умножается на формантную огибающую H(f, t) — три резонанса Лоренца,
    движущиеся между гласными, и «грудной» резонанс 140 Гц. Джиттер, шиммер,
    субгармоническая модуляция (период удваивается), «хрип» и шум дыхания
    добавляются поверх. tracks — свои траектории формант [(t, F), ...] × 3.
    lowcut — срез самого низа (ФВЧ 2-го порядка): у низких голосов основной
    тон и субгармоника иначе съедают до половины энергии, и на малом динамике
    голос превращается в гул.
    """
    n = n_of(dur)
    t = np.arange(n) / SR
    f = track(n, f0_pts)
    jn = lp(rng.standard_normal(n), 30.0)
    jn /= np.std(jn) + 1e-12
    f = f * (1.0 + jitter * jn)
    if vib[0] > 0:
        f = f * (1.0 + vib[0] * np.sin(TAU * vib[1] * t))
    if fry > 0:
        fn = lp(rng.standard_normal(n), 9.0)
        fn /= np.std(fn) + 1e-12
        f = f * (1.0 + fry * np.clip(fn, -2.5, 2.5))
    f = np.clip(f, 8.0, 4000.0)
    ph = np.cumsum(f) / SR
    if tracks is None:
        tr = vowel_track(dur, seq, scale)
    else:
        tr = tracks
    F = [track(n, tr[j]) for j in range(3)]
    K = int(min(150, fmax / max(8.0, float(f.min()))))
    y = np.zeros(n)
    for k in range(1, K + 1):
        fk = k * f
        H = np.full(n, 0.03)
        for j in range(3):
            H += fg[j] / np.sqrt(1.0 + np.square((fk - F[j]) / bw[j]))
        if chest > 0:
            H += chest / np.sqrt(1.0 + np.square((fk - 140.0) / 80.0))
        y += (k ** -alpha) * H * np.sin(TAU * k * ph)
    if sub > 0:      # каждый второй цикл слабее → субгармоника f0/2
        y *= 1.0 - sub * (0.5 + 0.5 * np.cos(np.pi * ph))
    if shimmer > 0:
        sn = lp(rng.standard_normal(n), 25.0)
        sn /= np.std(sn) + 1e-12
        y *= 1.0 + shimmer * sn
    y /= np.std(y) + 1e-12
    if breath > 0:
        br = formants(hp(rng.standard_normal(n), 900.0), [(tr[0], bw[0] * 2.0, fg[0]), (tr[1], bw[1] * 2.0, fg[1]),
                                                          (tr[2], bw[2] * 2.0, fg[2])])
        br /= np.std(br) + 1e-12
        y = y + breath * 0.6 * br
    if rough > 0:
        r = lp(rng.standard_normal(n), rough_hz)
        r /= np.std(r) + 1e-12
        y = y * (1.0 + rough * np.clip(r, -2.0, 2.0))
    if amp_pts:
        y = y * env_pts(n, amp_pts)
    if lowcut > 0:
        y = hp(y, lowcut, 2)
    return y


# ───────────────────────────── существо Улья ─────────────────────────────

SPAWN_F0 = [54.0, 60.0, 66.0, 72.0]


def spawn_idle(rng, dur, v=0):
    """Существо Улья шевелится: 2–4 фразы урчания с влажным клокотанием."""
    f = SPAWN_F0[v % 4]
    k = 4 if dur > 7.5 else (3 if dur > 5.5 else 2)
    seg = dur / k
    L = []
    for i in range(k):
        t0 = 0.0 if i == 0 else i * seg + rng.uniform(0.0, 0.08)
        d = seg * rng.uniform(0.6, 0.82)
        pts = [(0.0, f * rng.uniform(0.85, 1.0)), (d * 0.4, f * rng.uniform(1.1, 1.35)), (d, f * rng.uniform(0.8, 0.95))]
        seq = ["ou", "uo", "uhu", "oo", "ouu"][int(rng.integers(0, 5))]
        y = voice(rng, d, pts, seq, jitter=0.04, shimmer=0.2, sub=0.45, fry=0.1, breath=0.2, chest=0.1,
                  rough=0.3, rough_hz=22.0,
                  amp_pts=[(0.0, 0.0), (0.03 if i == 0 else d * 0.2, 1.0), (d * 0.7, 0.75), (d, 0.0)])
        L.append((norm(y), t0, rng.uniform(0.7, 1.0)))
        L.append((norm(bubbles(rng, d, int(20 * d), 170, 900, 0.04, d * 0.9, "flat", visc=2.6)), t0, 0.4))
    L.append((norm(bubbles(rng, dur, int(10 * dur), 250, 1500, 0.0, dur * 0.95, "flat", visc=2.2)), 0.0, 0.18))
    return lp(mix(dur, *L), 5500)


def spawn_alert(rng, dur, v=0):
    """Существо Улья подаёт сигнал: восходящий лай-вой."""
    f = SPAWN_F0[v % 4]
    pts = [(0.0, f * 1.6), (dur * 0.3, f * 3.3), (dur * 0.75, f * 3.0), (dur, f * 2.1)]
    y = voice(rng, dur, pts, "oa", scale=1.05, jitter=0.04, shimmer=0.2, sub=0.4, fry=0.04, breath=0.25,
              amp_pts=[(0.0, 0.0), (0.03, 1.0), (dur * 0.8, 0.85), (dur, 0.0)])
    g = norm(bubbles(rng, dur, int(14 * dur), 220, 1100, 0.05, dur * 0.9, "flat", visc=2.4))
    return norm(y + 0.25 * g)


def spawn_attack(rng, dur, v=0):
    """Существо Улья атакует: резкий рык с шумом."""
    f = SPAWN_F0[v % 4]
    pts = [(0.0, f * 2.8), (dur * 0.15, f * 3.5), (dur * 0.6, f * 2.5), (dur, f * 1.6)]
    y = voice(rng, dur, pts, "aa", scale=1.1, jitter=0.06, shimmer=0.3, sub=0.55, fry=0.1, breath=0.45,
              rough=0.35, amp_pts=[(0.0, 0.0), (0.015, 1.0), (dur * 0.7, 0.8), (dur, 0.0)])
    n = n_of(dur)
    h = norm(bp(rng.standard_normal(n), 2000, 7000) * env_pts(n, [(0.0, 0.0), (0.02, 1.0), (dur * 0.5, 0.4), (dur, 0.0)]))
    g = norm(bubbles(rng, dur, int(16 * dur), 220, 1200, 0.03, dur * 0.9, "flat", visc=2.4))
    return norm(y + 0.2 * h + 0.25 * g)


def spawn_hurt(rng, dur, v=0):
    """Существо Улья ранено: короткий вскрик."""
    f = SPAWN_F0[v % 4]
    pts = [(0.0, f * 3.0), (dur * 0.25, f * 4.5), (dur, f * 2.6)]
    y = voice(rng, dur, pts, "ea", scale=1.1, jitter=0.05, shimmer=0.25, sub=0.35, fry=0.06, breath=0.35,
              amp_pts=[(0.0, 0.0), (0.012, 1.0), (dur * 0.6, 0.7), (dur, 0.0)])
    g = norm(bubbles(rng, dur, int(18 * dur), 250, 1300, 0.02, dur * 0.9, "decay", 0.1, visc=2.4))
    return norm(y + 0.25 * g)


def spawn_hurt_critical(rng, dur, v=0):
    """Критическое ранение: визг с нарастающим клокотанием."""
    f = SPAWN_F0[v % 4]
    pts = [(0.0, f * 3.4), (dur * 0.2, f * 6.0), (dur * 0.6, f * 4.6), (dur, f * 2.4)]
    y = voice(rng, dur, pts, "aea", scale=1.15, jitter=0.07, shimmer=0.35, sub=0.6, fry=0.12, breath=0.4,
              rough=0.4, rough_hz=28.0, amp_pts=[(0.0, 0.0), (0.02, 1.0), (dur * 0.7, 0.8), (dur, 0.0)])
    g = bubbles(rng, dur, int(40 * dur), 200, 1200, 0.1, dur * 0.95, "rise", 0.3, visc=2.2)
    return norm(y + 0.4 * norm(g))


def spawn_death(rng, dur, v=0):
    """Существо Улья погибает: нисходящий вой, клокотание, падение тела."""
    f = SPAWN_F0[v % 4]
    pts = [(0.0, f * 3.2), (dur * 0.15, f * 3.9), (dur * 0.7, f * 1.6), (dur, f * 0.9)]
    y = voice(rng, dur, pts, "aou", jitter=0.06, shimmer=0.3, sub=0.5, fry=0.15, breath=0.35, rough=0.4,
              amp_pts=[(0.0, 0.0), (0.04, 1.0), (dur * 0.5, 0.8), (dur * 0.85, 0.3), (dur, 0.0)])
    g = norm(bubbles(rng, dur, int(45 * dur), 160, 1000, dur * 0.2, dur * 0.95, "rise", 0.5, visc=2.4))
    th = flesh_hit(rng, min(0.5, dur * 0.25), weight=1.2, wet=1.0, crack=0.2, splat=0.5, drip=0.3)
    return norm(mix(dur, (norm(y), 0.0, 1.0), (g, 0.0, 0.45), (th, dur * 0.72, 0.5)))


# ───────────────────────────── амальгам ─────────────────────────────

def amalgam_roar(rng, dur):
    """Амальгам рычит: низкий голос с субгармониками и клокотанием."""
    f = 58.0
    pts = [(0.0, f * 0.8), (dur * 0.2, f * 1.4), (dur * 0.6, f * 1.15), (dur, f * 0.6)]
    y = voice(rng, dur, pts, "oau", scale=0.82, jitter=0.05, shimmer=0.3, sub=0.55, fry=0.12, breath=0.3,
              rough=0.45, rough_hz=40.0, bw=(140.0, 180.0, 260.0), chest=0.2,
              amp_pts=[(0.0, 0.0), (0.06, 1.0), (dur * 0.7, 0.85), (dur, 0.0)])
    g = norm(bubbles(rng, dur, int(22 * dur), 180, 900, 0.0, dur * 0.9, "flat", visc=2.6))
    return norm(y + 0.3 * g)


def amalgam_step(rng, dur):
    """Тяжёлый шаг амальгамы: низкий мокрый удар + чавканье."""
    n = n_of(dur)
    L = [(thump(125.0, 66.0, 0.04, 0.10, min(dur, 0.5), attack=0.006, h2=0.5, h3=0.2), 0.0, 0.45),
         (flesh_hit(rng, min(dur, 0.6), weight=1.4, wet=1.3, crack=0.3, splat=0.6, drip=0.5), 0.0, 1.0),
         (norm(bubbles(rng, dur, int(30 * dur), 150, 700, 0.05, dur * 0.9, "decay", 0.3, visc=2.6, f_tilt=0.8)),
          0.03, 0.6),
         (norm(lp(rng.standard_normal(n), 400) * env_bell(n, dur * 0.4, dur * 0.4)), 0.0, 0.25)]
    return reverb(softclip(mix(dur, *L), 1.3), rng, rt=0.3, wet=0.2, lp_fc=4000.0)


def amalgam_smash(rng, dur, slam=False):
    """Амальгам бьёт/обрушивается: массивный удар + треск + брызги + рык."""
    L = [(flesh_hit_deep(rng, min(dur, 0.9), kind="blast"), 0.0, 1.0),
         (norm(crackle(rng, min(dur, 0.7), 40, lambda r: click_grain(r, 400, 3200, 0.004, 0.014, 3, 0.7), tau=0.16)),
          0.0, 0.7),
         (bone_snap(rng, rng.uniform(450, 800)), 0.03, 0.7),
         (norm(bubbles(rng, dur, int(50 * dur), 200, 2600, 0.03, dur * 0.9, "decay", 0.3, visc=1.8)), 0.02, 0.6)]
    d = min(dur, 0.6)
    g = voice(rng, d, [(0.0, 70.0), (0.15, 110.0), (d, 60.0)], "oa", scale=0.85, sub=0.6, fry=0.15, rough=0.5,
              breath=0.4, amp_pts=[(0.0, 0.0), (0.03, 1.0), (d * 0.6, 0.7), (d, 0.0)])
    L.append((norm(g), 0.02, 0.6 if slam else 0.45))
    return reverb(softclip(mix(dur, *L), 1.4), rng, rt=0.4, wet=0.26, lp_fc=4200.0)


def amalgam_shuffle(rng, dur):
    """Амальгам шаркает: волочение массы + чавканье + низкий скрип."""
    n = n_of(dur)
    t = np.arange(n) / SR
    drag = lp(colored(n, rng, 2.0), 500) * (0.6 + 0.4 * np.sin(TAU * 2.3 * t)) * env_bell(n, dur * 0.5, dur * 0.55)
    b = bubbles(rng, dur, int(35 * dur), 180, 1400, 0.0, dur * 0.95, "bell", visc=2.4)
    cr = body(stick_slip(rng, dur, [(0.0, 14.0), (dur * 0.5, 32.0), (dur, 12.0)], 0.3, 0.6), [260, 620, 1100],
              [5, 5, 4], [1.0, 0.7, 0.4])
    cr = norm(cr) * env_bell(n, dur * 0.5, dur * 0.5)
    return norm(0.6 * norm(drag) + 0.8 * norm(b) + 0.5 * cr)


def amalgam_breath(rng, dur):
    """Амальгам дышит: вдох/выдох через форманты + хрип + клокотание."""
    n = n_of(dur)
    f1 = track(n, [(0.0, 500.0), (dur * 0.45, 800.0), (dur * 0.55, 650.0), (dur, 380.0)])
    f2 = track(n, [(0.0, 1100.0), (dur * 0.45, 1500.0), (dur * 0.55, 1200.0), (dur, 900.0)])
    y = formants(hp(rng.standard_normal(n), 300), [(f1, 220.0, 1.0), (f2, 320.0, 0.7), (2400.0, 500.0, 0.25)])
    y = y * env_pts(n, [(0.0, 0.0), (dur * 0.4, 1.0), (dur * 0.5, 0.15), (dur * 0.62, 0.8), (dur, 0.0)])
    rattle = crackle(rng, dur, int(26 * dur), lambda r: click_grain(r, 500, 2200, 0.003, 0.008, 3, 0.6))
    g = bubbles(rng, dur, int(24 * dur), 180, 900, 0.0, dur * 0.95, "flat", visc=2.6)
    low = voice(rng, dur, [(0.0, 48.0), (dur * 0.45, 60.0), (dur, 44.0)], "uu", scale=0.8, sub=0.6, fry=0.2,
                breath=0.0, amp_pts=[(0.0, 0.0), (dur * 0.4, 0.6), (dur * 0.5, 0.1), (dur * 0.65, 0.5), (dur, 0.0)])
    return norm(0.8 * norm(y) + 0.35 * norm(rattle) + 0.35 * norm(g) + 0.5 * norm(low))


def amalgam_hurt(rng, dur):
    """Амальгам ранен: короткий низкий рык."""
    y = voice(rng, dur, [(0.0, 105.0), (dur * 0.2, 150.0), (dur, 80.0)], "oa", scale=0.85, sub=0.6, fry=0.15,
              rough=0.5, breath=0.4, bw=(140.0, 180.0, 260.0), chest=0.25,
              amp_pts=[(0.0, 0.0), (0.02, 1.0), (dur * 0.6, 0.7), (dur, 0.0)])
    g = norm(bubbles(rng, dur, int(20 * dur), 180, 900, 0.03, dur * 0.9, "decay", 0.2, visc=2.6))
    return norm(y + 0.3 * g)


def amalgam_death(rng, dur):
    """Плотский амальгам погибает: долгий нисходящий рёв, опадение, бульканье."""
    f = 60.0
    pts = [(0.0, f * 1.5), (dur * 0.12, f * 2.1), (dur * 0.55, f * 1.0), (dur, f * 0.55)]
    y = voice(rng, dur, pts, "oauu", scale=0.82, jitter=0.06, shimmer=0.3, sub=0.6, fry=0.18, breath=0.35,
              rough=0.5, rough_hz=38.0, bw=(140.0, 180.0, 260.0), chest=0.2,
              amp_pts=[(0.0, 0.0), (0.05, 1.0), (dur * 0.45, 0.8), (dur * 0.8, 0.25), (dur, 0.0)])
    g = norm(bubbles(rng, dur, int(40 * dur), 150, 1000, dur * 0.15, dur * 0.95, "rise", 0.6, visc=2.4))
    th = flesh_hit(rng, 0.7, weight=1.5, wet=1.3, crack=0.4, splat=0.6, drip=0.5)
    return norm(mix(dur, (norm(y), 0.0, 1.0), (g, 0.0, 0.5), (th, dur * 0.58, 0.75)))


def amalgamation_fuse(rng, dur):
    """Слияние начинается: нарастающее бульканье + восходящий вой + хлопок."""
    n = n_of(dur)
    pts = [(0.0, 70.0), (dur * 0.7, 150.0), (dur, 190.0)]
    y = voice(rng, dur, pts, "uoa", scale=0.9, sub=0.5, fry=0.1, rough=0.4, breath=0.3, vib=(0.03, 7.0),
              amp_pts=[(0.0, 0.15), (dur * 0.3, 0.45), (dur * 0.8, 1.0), (dur, 0.0)])
    g = bubbles(rng, dur, int(55 * dur), 180, 1600, 0.0, dur * 0.9, "rise", 0.5, visc=2.0)
    L = [(norm(y), 0.0, 0.7), (norm(g), 0.0, 0.8),
         (pop(rng, 180.0, 560.0, 0.06), dur * 0.82, 0.9),
         (wet_slap(rng, 0.3), dur * 0.84, 0.6)]
    return reverb(mix(dur, *L), rng, rt=0.3, wet=0.2, lp_fc=4500.0)


# ───────────────────────────── заражённый крипер ─────────────────────────────

def creeper_crawl(rng, dur):
    """Заражённый крипер ползёт: сухой скрип + хитиновые шажки + липкость."""
    n = n_of(dur)
    cr = body(stick_slip(rng, dur, [(0.0, 30.0), (dur * 0.5, 70.0), (dur, 34.0)], 0.25, 0.6), [420, 980, 1900],
              [6, 5, 4], [1.0, 0.7, 0.4])
    cr = norm(cr) * env_bell(n, dur * 0.5, dur * 0.55)
    t = 0.0
    ticks = np.zeros(n)
    rate = 20.0
    while t < dur * 0.9:
        g = impact(rng, "chitin", 0.03, scale=rng.uniform(2.0, 3.0), hardness=4.0)
        i = int(t * SR)
        m = min(len(g), n - i)
        if m > 0:
            ticks[i:i + m] += rng.uniform(0.4, 1.0) * g[:m]
        t += (1.0 / rate) * (1.0 + 0.2 * rng.standard_normal())
    peel = norm(bp(rng.standard_normal(n), 1500, 5000) * env_bell(n, dur * 0.6, dur * 0.35))
    return norm(cr + 0.7 * norm(ticks) + 0.25 * peel)


def creeper_detonate(rng, dur):
    """Заражённый крипер взрывается: нарастающий свист с тоном."""
    n = n_of(dur)
    t = np.arange(n) / SR
    w = whoosh_band(rng, dur, [(0.0, 1800.0), (dur, 6500.0)], 2500.0)
    w = w * env_pts(n, [(0.0, 0.0), (0.03, 0.3), (dur * 0.9, 1.0), (dur, 0.0)])
    f = track(n, [(0.0, 420.0), (dur, 1500.0)])
    tone = (sweep_sine(f) + 0.4 * sweep_sine(2.0 * f)) * env_pts(n, [(0.0, 0.0), (dur * 0.5, 0.5), (dur, 1.0)])
    tone *= 1.0 + 0.4 * np.sin(TAU * 38.0 * t)
    return norm(norm(w) + 0.35 * norm(tone))


def creeper_sac(rng, dur):
    """Мешок заражённого крипера: пульсация мембраны + хлюпанье."""
    n = n_of(dur)
    L = [(membrane_wobble(rng, min(dur, 0.6), 150.0, 0.25, 12.0, 0.16), 0.0, 1.0),
         (membrane_wobble(rng, min(dur, 0.5), 172.0, 0.25, 12.0, 0.13), min(0.3, dur * 0.4), 0.7),
         (norm(bubbles(rng, dur, int(26 * dur), 250, 1500, 0.02, dur * 0.9, "decay", 0.25, visc=2.4)), 0.02, 0.7),
         (squelch(rng, min(dur, 0.25), 1500.0, 500.0, 420.0), 0.05, 0.5)]
    return mix(dur, *L)


def whoosh_band(rng, dur, f_pts, bw):
    from .core import tv_band
    n = n_of(dur)
    return tv_band(rng.standard_normal(n), track(n, f_pts), bw)


# ───────────────────────────── заражённые мобы ─────────────────────────────

MOBS = {
    #            f0   scale rough fry breath gargle chitter rattle creak hiss vib
    "blaze":            (112, 1.00, 0.50, 0.10, 0.40, 0.00, 0.25, 0.00, 0.00, 0.60, (0.00, 5.0), "ae"),
    "bogged":           (86, 1.00, 0.30, 0.30, 0.50, 0.00, 0.15, 0.70, 0.20, 0.50, (0.00, 5.0), "eu"),
    "breeze":           (185, 1.10, 0.15, 0.00, 1.60, 0.00, 0.00, 0.00, 0.00, 0.90, (0.06, 9.0), "uoe"),
    "cave_spider":      (104, 1.25, 0.25, 0.25, 0.90, 0.00, 1.00, 0.00, 0.00, 0.80, (0.00, 5.0), "ie"),
    "creaking":         (72, 0.95, 0.30, 0.15, 0.25, 0.10, 0.00, 0.20, 1.00, 0.00, (0.02, 3.0), "ou"),
    "drowned":          (62, 0.90, 0.35, 0.20, 0.30, 1.00, 0.00, 0.00, 0.00, 0.00, (0.03, 4.0), "uu"),
    "elder_guardian":   (56, 0.85, 0.50, 0.20, 0.30, 0.30, 0.40, 0.30, 0.00, 0.00, (0.02, 3.0), "oo"),
    "enderman":         (142, 1.15, 0.30, 0.05, 0.80, 0.00, 0.00, 0.00, 0.00, 0.70, (0.09, 9.0), "iu"),
    "endermite":        (225, 1.40, 0.20, 0.10, 0.90, 0.00, 1.00, 0.00, 0.00, 0.80, (0.00, 5.0), "ie"),
    "evoker":           (76, 0.95, 0.20, 0.05, 0.20, 0.00, 0.00, 0.00, 0.00, 0.00, (0.04, 5.0), "ouu"),
    "ghast":            (262, 1.20, 0.15, 0.00, 1.20, 0.00, 0.00, 0.00, 0.00, 0.60, (0.05, 6.0), "aoe"),
    "guardian":         (82, 0.95, 0.45, 0.20, 0.30, 0.20, 0.60, 0.20, 0.00, 0.00, (0.02, 4.0), "oo"),
    "hoglin":           (66, 0.85, 0.60, 0.20, 0.40, 0.10, 0.00, 0.00, 0.00, 0.10, (0.00, 5.0), "oa"),
    "husk":             (82, 0.95, 0.40, 0.40, 0.60, 0.00, 0.00, 0.00, 0.00, 0.20, (0.00, 5.0), "ua"),
    "illusioner":       (92, 1.00, 0.20, 0.05, 0.30, 0.00, 0.00, 0.00, 0.00, 0.10, (0.05, 4.0), "uio"),
    "magma_cube":       (72, 0.90, 0.20, 0.10, 0.20, 1.00, 0.00, 0.00, 0.00, 0.00, (0.00, 5.0), "uu"),
    "phantom":          (322, 1.30, 0.40, 0.05, 1.10, 0.00, 0.00, 0.00, 0.00, 1.00, (0.04, 11.0), "iea"),
    "piglin":           (112, 1.00, 0.40, 0.10, 0.70, 0.00, 0.00, 0.00, 0.00, 0.35, (0.00, 5.0), "aeu"),
    "piglin_brute":     (86, 0.92, 0.50, 0.15, 0.60, 0.00, 0.00, 0.00, 0.00, 0.30, (0.00, 5.0), "aeu"),
    "pillager":         (106, 1.00, 0.45, 0.10, 0.65, 0.00, 0.00, 0.00, 0.00, 0.35, (0.00, 5.0), "aeu"),
    "ravager":          (56, 0.82, 0.65, 0.15, 0.40, 0.15, 0.00, 0.00, 0.00, 0.10, (0.00, 5.0), "oau"),
    "shulker":          (92, 0.90, 0.25, 0.10, 0.50, 0.00, 0.00, 0.50, 0.30, 0.30, (0.03, 3.0), "uu"),
    "silverfish":       (242, 1.40, 0.20, 0.10, 0.90, 0.00, 1.00, 0.00, 0.00, 0.90, (0.00, 5.0), "ie"),
    "slime":            (86, 0.95, 0.20, 0.10, 0.25, 1.00, 0.00, 0.00, 0.00, 0.00, (0.00, 5.0), "uoe"),
    "stray":            (92, 1.00, 0.30, 0.25, 0.80, 0.00, 0.10, 0.90, 0.10, 0.60, (0.00, 5.0), "euh"),
    "vex":              (382, 1.35, 0.20, 0.00, 1.00, 0.00, 0.00, 0.00, 0.00, 0.90, (0.07, 12.0), "iea"),
    "vindicator":       (96, 0.98, 0.50, 0.12, 0.65, 0.00, 0.00, 0.00, 0.00, 0.35, (0.00, 5.0), "aeu"),
    "warden":           (58, 0.85, 0.50, 0.15, 0.30, 0.20, 0.00, 0.00, 0.00, 0.00, (0.03, 3.0), "ouu"),
    "witch":            (192, 1.15, 0.20, 0.05, 0.80, 0.00, 0.00, 0.00, 0.00, 0.60, (0.06, 8.0), "aei"),
    "wither":           (62, 0.85, 0.60, 0.20, 0.35, 0.00, 0.00, 0.30, 0.00, 0.30, (0.02, 4.0), "oau"),
    "wither_skeleton":  (72, 0.92, 0.40, 0.20, 0.35, 0.00, 0.10, 0.80, 0.10, 0.10, (0.00, 5.0), "uha"),
    "zoglin":           (62, 0.84, 0.60, 0.20, 0.40, 0.10, 0.00, 0.00, 0.00, 0.10, (0.00, 5.0), "oa"),
    "zombie_villager":  (86, 0.98, 0.40, 0.30, 0.70, 0.00, 0.00, 0.00, 0.00, 0.35, (0.00, 5.0), "uo"),
}


def _chitter(rng, dur, rate=24.0, lo=1800.0, hi=5200.0):
    """Стрекот: частые хитиновые щелчки."""
    n = n_of(dur)
    out = np.zeros(n)
    t = 0.0
    while t < dur * 0.95:
        g = impact(rng, "chitin", 0.03, scale=rng.uniform(1.8, 3.0), hardness=4.0)
        i = int(t * SR)
        m = min(len(g), n - i)
        if m > 0:
            out[i:i + m] += rng.uniform(0.4, 1.0) * g[:m]
        t += (1.0 / rate) * (1.0 + 0.25 * rng.standard_normal())
    return out


def _rattle(rng, dur, count):
    """Костяной грохот: редкие костяные щелчки."""
    return crackle(rng, dur, count, lambda r: impact(r, "bone", 0.06, scale=r.uniform(1.2, 2.6), hardness=3.0))


def _creak(rng, dur, f_lo=300.0, f_hi=1200.0):
    n = n_of(dur)
    imp = stick_slip(rng, dur, [(0.0, 22.0), (dur * 0.5, 60.0), (dur, 26.0)], 0.2, 0.5)
    y = body(imp, [f_lo, math.sqrt(f_lo * f_hi), f_hi], [8, 6, 5], [1.0, 0.7, 0.4])
    return norm(y) * env_bell(n, dur * 0.5, dur * 0.55)


def creature_voice(rng, dur, mob, role):
    """Голос заражённого моба: ambient / attack / hurt / death."""
    f, scale, rough, fry, breath, gargle, chit, rattle, creak, hss, vib, seq = MOBS[mob]
    n = n_of(dur)
    if role == "ambient":       # урчание: 2 фразы
        pts = [(0.0, f * 0.9), (dur * 0.3, f * 1.2), (dur * 0.55, f * 0.95), (dur * 0.8, f * 1.15), (dur, f * 0.8)]
        amp = [(0.0, 0.0), (0.12, 1.0), (dur * 0.42, 0.6), (dur * 0.5, 0.25), (dur * 0.62, 0.9), (dur * 0.9, 0.5), (dur, 0.0)]
        sub, r2, br = rough * 0.8, rough * 0.6, breath
        seq2 = seq
    elif role == "attack":      # резкий выпад
        pts = [(0.0, f * 1.9), (dur * 0.2, f * 2.5), (dur * 0.65, f * 1.8), (dur, f * 1.2)]
        amp = [(0.0, 0.0), (0.015, 1.0), (dur * 0.7, 0.8), (dur, 0.0)]
        sub, r2, br = min(0.7, rough * 1.2), rough * 1.2, breath * 1.4
        seq2 = seq[0] + seq[1]
    elif role == "hurt":        # короткий вскрик
        pts = [(0.0, f * 2.0), (dur * 0.25, f * 3.0), (dur, f * 1.7)]
        amp = [(0.0, 0.0), (0.01, 1.0), (dur * 0.6, 0.7), (dur, 0.0)]
        sub, r2, br = rough, rough, breath * 1.2
        seq2 = seq[1] + seq[0]
    else:                       # death: нисходящий вой
        pts = [(0.0, f * 2.1), (dur * 0.15, f * 2.6), (dur * 0.65, f * 1.1), (dur, f * 0.6)]
        amp = [(0.0, 0.0), (0.03, 1.0), (dur * 0.5, 0.8), (dur * 0.85, 0.3), (dur, 0.0)]
        sub, r2, br = min(0.7, rough * 1.1), rough * 1.1, breath * 1.2
        seq2 = seq[0] + seq[1] + seq[-1]
    y = voice(rng, dur, pts, seq2, scale=scale, amp_pts=amp, jitter=0.05, shimmer=0.25, sub=sub,
              fry=fry, breath=br, rough=r2, rough_hz=30.0, vib=vib, chest=0.15)
    y = norm(y)
    env = env_pts(n, amp)
    if gargle > 0:
        g = bubbles(rng, dur, int(45 * gargle * dur), 150, 1000, 0.0, dur * 0.95, "flat", visc=2.4)
        y = y + 0.55 * gargle * norm(g) * env
    if chit > 0:
        rate = 30.0 if role in ("attack", "hurt") else 20.0
        y = y + 0.5 * chit * norm(_chitter(rng, dur, rate * (scale / 1.25))) * env
    if rattle > 0:
        y = y + 0.45 * rattle * norm(_rattle(rng, dur, int(7 * rattle * dur) + 2)) * env
    if creak > 0:
        y = y + 0.5 * creak * _creak(rng, dur)
    if hss > 0:
        h = norm(bp(rng.standard_normal(n), 2500, 9000) * env)
        y = y + 0.45 * hss * h
    if role == "death" and dur > 1.2:      # тело падает
        th = flesh_hit(rng, 0.4, weight=0.8, wet=0.8, crack=0.2, splat=0.4, drip=0.2)
        return norm(mix(dur, (y, 0.0, 1.0), (th, dur * 0.74, 0.4)))
    return norm(y)
