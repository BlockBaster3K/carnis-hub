# -*- coding: utf-8 -*-
"""Существа: Улей, амальгам, заражённые мобы.

Звук существа собирается из пяти слоёв:
  * удар по телу (плоть, кость, хитин, гель, воздух) — реакция на ранение и гибель;
  * гортанный хрип (core.rasp): нерегулярные срывы через неподвижные резонаторы;
  * голос (hive.voice): слоги с высотой и широкими глиссандо, «мокрая глотка», слюна, шипение —
    по референсам Зергов (SC2), Ксеноморфа и Тиранидов: 3–8 всплесков по 0,1–0,4 с, атака 0,1–0,4 с;
  * дыхание: шум через неподвижные форманты;
  * «подпись» тела: костяной стук, хитиновые щелчки, стрекот, скрип, шипение.

Голос — не «гласные» и не слова: существо Улья не говорит. Но теперь оно слышно «живым»:
высота, слоги и клокотание глотки делают его похожим на рой, а не на шуршащий мешок.
"""
import math

import numpy as np

from .core import (SR, TAU, body, bp, click_grain, colored, crackle, env_bell, env_exp, env_pts, formants, friction,
                   grit, hp, knock, lp, mix, n_of, norm, rasp, reson, reverb, softclip, spatter, stick_slip, thud, thump,
                   track, tv_band, wander, whoosh)
from .hive import bed_noise, chitter, syllables
from .recipes_mat import (_bed, _creak, blow_air, blow_bone, blow_chitin, blow_gel, bone_snap, burst, flesh_hit,
                          flesh_hit_deep, impact, membrane_flap, slap, squelch, tear)


def _tracks(res, bw=(240.0, 320.0, 460.0), gains=(1.0, 0.75, 0.4)):
    return [(float(f), float(b), float(g)) for f, b, g in zip(res, bw, gains)]


def breath_env(n, dur, cycles, irregular=0.35, rng=None):
    """Огибающая дыхания: вдох (тише) → пауза → выдох (громче)."""
    k = max(1, int(round(cycles)))
    d = dur / k
    pts = [(0.0, 0.0)]
    for c in range(k):
        a = c * d
        pts += [(a + 0.02 * d, 0.0), (a + 0.36 * d, 0.75), (a + 0.47 * d, 0.12), (a + 0.68 * d, 1.0), (a + 0.97 * d, 0.0)]
    pts.append((dur, 0.0))
    e = env_pts(n, pts)
    if irregular > 0 and rng is not None:
        e = e * wander(n, rng, 7.0, 1.0 - irregular, 1.0)
    return e


def breath(rng, dur, res, bw=(450.0, 650.0, 950.0), gains=(1.0, 0.7, 0.35), cycles=2.0, irregular=0.35):
    """Дыхание: шум через неподвижные форманты (без высоты)."""
    n = n_of(dur)
    y = norm(formants(hp(rng.standard_normal(n), 220.0), _tracks(res, bw, gains)))
    return y * breath_env(n, dur, cycles, irregular, rng)


def throat(rng, dur, f0, res, env, bw=(240.0, 320.0, 460.0), gains=(1.0, 0.75, 0.4), jitter=0.8, drop=0.3,
           drift=0.3, breath_=0.3, f0_pts=None):
    """Гортанный хрип: нерегулярные срывы через неподвижные резонаторы."""
    return rasp(rng, dur, f0, _tracks(res, bw, gains), jitter=jitter, drop=drop, drift=drift, breath=breath_,
                env=env, f0_pts=f0_pts)


def rattle(rng, dur, rate0, rate1, res=(340.0, 760.0, 1500.0), q=5.0, jitter=0.3, amp_jit=0.5):
    """Сухая «трещотка»: срывы через резонаторы."""
    return body(stick_slip(rng, dur, [(0.0, rate0), (dur, rate1)], jitter, amp_jit), list(res), [q, q, q * 0.8],
                [1.0, 0.7, 0.4])


def knocks(rng, dur, count, material="bone", s_lo=1.2, s_hi=2.6, tau=None, hardness=3.0, g_dur=0.05):
    """Стук: count ударов по материалу. Кость — глухие шумовые стуки, хитин — сухие щелчки (без мод)."""
    if material == "chitin":
        def grain(r):
            return knock(r, 0.02, 1100.0 * s_lo, 4200.0 * (s_hi / 2.6), 0.0025)
    else:
        def grain(r):
            s = r.uniform(s_lo, s_hi)
            return knock(r, g_dur, 420.0 * s, 1100.0 * s, g_dur / (2.5 + hardness))
    return crackle(rng, dur, count, grain, tau=tau)


# ───────────────────────────── существо Улья ─────────────────────────────

SPAWN = [dict(f0=22.0, size=1.0), dict(f0=25.0, size=1.1), dict(f0=20.0, size=1.25), dict(f0=27.0, size=0.9)]


def _vf0(size, base=150.0):
    """Высота голоса существа: обратно размеру тела (как у Зергов: крупные — низко, мелкие — высоко)."""
    return base / size ** 0.6


def spawn_idle(rng, dur, v=0):
    """Существо Улья шевелится: тяжёлое дыхание, низкий хрип, гортанные «вздохи» с клокотанием,
    редкие сухие щелчки и скрип. Голос набирает силу медленно (атака 0,2–0,45 с)."""
    P = SPAWN[v % 4]
    n = n_of(dur)
    k = 3 if dur > 6.0 else 2
    res = (250.0 / P["size"], 560.0 / P["size"], 1200.0 / P["size"])
    e = breath_env(n, dur, k, 0.4, rng)
    br = norm(formants(hp(rng.standard_normal(n), 180.0), _tracks(res, (220.0, 300.0, 420.0)))) * e
    rt = throat(rng, dur, P["f0"], res, e, jitter=0.9, drop=0.4, drift=0.3, breath_=0.0)
    voc = syllables(rng, dur, 2 + int(dur / 2.0), _vf0(P["size"], 330.0), res, contour="arch", syl=(0.45, 1.0),
                    attack=(0.18, 0.45), t0=0.1, t1=dur - 0.1, gurgle=0.7, gullet_=0.6, wet=1.0, hiss_=0.08,
                    tone=0.55, sub=0.4, chitter_=0.15, gains=(0.7, 0.9, 0.7))
    bed = bed_noise(rng, dur, 60.0, 5000.0, 0.6, env=np.clip(0.35 + 0.65 * e, 0.0, 1.0))
    L = [(br, 0.0, 1.0), (rt, 0.0, 0.4), (norm(voc), 0.0, 0.9), (bed, 0.0, 0.12),
         (norm(knocks(rng, dur, int(5 + 1.2 * dur), "chitin", 1.0, 2.2)), 0.0, 0.3)]
    for _ in range(2):
        d = rng.uniform(0.5, 1.1)
        L.append((_creak(rng, d, 18.0, 42.0, [170.0, 380.0, 800.0]), rng.uniform(0.3, max(0.35, dur - d - 0.2)),
                  rng.uniform(0.3, 0.5)))
    L.append((norm(lp(rng.standard_normal(n), 120.0) * wander(n, rng, 1.5, 0.3, 1.0)), 0.0, 0.3))
    return lp(mix(dur, *L), 4200)


def spawn_alert(rng, dur, v=0):
    """Существо Улья подаёт сигнал: глухой «вомп» + ускоряющаяся сухая трещотка + шипение + зов
    (2–3 слога с восходящим глиссандо). Не лай."""
    P = SPAWN[v % 4]
    n = n_of(dur)
    L = []
    m = n_of(min(dur, 0.35))
    wh = tv_band(rng.standard_normal(m), track(m, [(0.0, 700.0), (m / SR, 220.0)]), 400.0) * env_exp(m, 0.07, 0.004)
    L.append((norm(wh), 0.0, 0.9))
    L.append((thud(rng, min(dur, 0.3), 100.0, 450.0, 0.05, 0.003), 0.0, 0.6))
    L.append((lp(thump(95.0, 55.0, 0.04, 0.07, min(dur, 0.25), attack=0.004, h2=0.2), 260.0), 0.0, 0.18))
    d = dur * 0.92
    rt = rattle(rng, d, 20.0, 95.0, (340.0 / P["size"], 760.0 / P["size"], 1500.0 / P["size"]), q=3.0, jitter=0.45)
    rt = norm(rt) * env_pts(n_of(d), [(0.0, 0.0), (0.03, 0.7), (d * 0.8, 1.0), (d, 0.0)])
    L.append((rt, 0.0, 0.8))
    hs = bp(rng.standard_normal(n), 2000, 7500) * wander(n, rng, 16.0, 0.2, 1.0)
    hs = hs * env_pts(n, [(0.0, 0.0), (0.02, 0.8), (dur * 0.6, 0.5), (dur, 0.0)])
    L.append((norm(hs), 0.0, 0.4))
    e = env_pts(n, [(0.0, 0.0), (0.03, 1.0), (dur * 0.7, 0.7), (dur, 0.0)])
    L.append((throat(rng, dur, P["f0"] * 1.3, (300.0, 700.0, 1500.0), e, jitter=0.9, drop=0.3, breath_=0.2), 0.0, 0.4))
    voc = syllables(rng, dur, 2 if dur < 0.8 else 3, _vf0(P["size"], 400.0),
                    (340.0 / P["size"], 900.0 / P["size"], 1900.0 / P["size"]), contour="call", syl=(0.14, 0.3),
                    attack=(0.06, 0.14), t0=0.02, t1=dur * 0.95, gurgle=0.55, gullet_=0.45, wet=0.5, hiss_=0.25,
                    chitter_=0.35, tone=0.6, sub=0.3, gains=(0.4, 1.0, 0.9), ramp=(0.6, 1.0))
    L.append((norm(voc), 0.0, 0.9))
    L.append((bed_noise(rng, dur, 80.0, 6000.0, 0.5), 0.0, 0.07))
    return reverb(mix(dur, *L), rng, rt=0.22, wet=0.18, lp_fc=5000.0)


def spawn_attack(rng, dur, v=0):
    """Существо Улья атакует: резкое шипение + низкий хрип + бросок + два слога-зова с клокотанием."""
    P = SPAWN[v % 4]
    n = n_of(dur)
    e = env_pts(n, [(0.0, 0.0), (0.012, 1.0), (dur * 0.6, 0.75), (dur, 0.0)])
    f = P["f0"]
    L = [(throat(rng, dur, f * 1.8, (380.0, 900.0, 1900.0), e, jitter=0.9, drop=0.25, drift=0.3, breath_=0.45,
                 f0_pts=[(0.0, f * 2.4), (dur * 0.3, f * 1.9), (dur, f * 1.2)]), 0.0, 1.0)]
    hs = bp(rng.standard_normal(n), 2200, 8000) * wander(n, rng, 18.0, 0.25, 1.0) * e
    L.append((norm(hs), 0.0, 0.5))
    c = dur * 0.45
    w = whoosh(rng, dur, [(0.0, 300.0), (c, 1300.0), (dur, 450.0)], 700.0) * env_bell(n, c, c)
    L.append((norm(w), 0.0, 0.5))
    L.append((flesh_hit(rng, 0.3, weight=1.2, wet=0.5, crack=0.6, splat=0.4, drip=0.0), dur * 0.62, 0.5))
    voc = syllables(rng, dur, 2, _vf0(P["size"], 380.0), (420.0, 1100.0, 2300.0), contour="call", syl=(0.12, 0.26),
                    attack=(0.06, 0.14), t0=0.0, t1=dur * 0.8, gurgle=0.65, gullet_=0.5, wet=0.5, hiss_=0.3,
                    chitter_=0.25, tone=0.6, sub=0.3, gains=(0.4, 1.0, 0.9), ramp=(0.6, 1.0))
    L.append((norm(voc), 0.0, 0.9))
    L.append((bed_noise(rng, dur, 80.0, 6000.0, 0.5), 0.0, 0.07))
    return softclip(mix(dur, *L), 1.3)


def spawn_hurt(rng, dur, v=0):
    """Существо Улья получает удар: глухой удар по плоти + короткий гортанный выкрик."""
    P = SPAWN[v % 4]
    x = flesh_hit(rng, dur, weight=1.3 + 0.1 * v, wet=0.6, crack=0.8, splat=0.5, drip=0.0)
    voc = syllables(rng, dur, 1, _vf0(P["size"], 420.0), (420.0, 1100.0, 2300.0), contour="arch",
                    syl=(min(0.2, dur * 0.6), min(0.26, dur * 0.75)), attack=(0.008, 0.02), t0=0.0, t1=dur * 0.9,
                    gurgle=0.7, gullet_=0.5, wet=0.5, hiss_=0.2, tone=0.6, sub=0.3, gains=(0.4, 1.0, 0.9))
    return softclip(mix(dur, (norm(x), 0.0, 1.0), (norm(voc), 0.0, 0.75)), 1.3)


def spawn_hurt_critical(rng, dur, v=0):
    """Тяжёлый удар по существу Улья: удар + долгий разрыв + треск + сброс давления + три падающих слога."""
    P = SPAWN[v % 4]
    n = n_of(dur)
    L = [(flesh_hit(rng, min(dur, 0.6), weight=1.6, wet=0.8, crack=1.0, splat=0.7, drip=0.3), 0.0, 1.0)]
    td = min(0.5, dur * 0.5)
    L.append((tear(rng, td, 320.0, 1700.0, 120.0, 38.0), 0.01, 0.8))
    for k in range(4):
        L.append((bone_snap(rng, rng.uniform(600.0, 1500.0)), 0.02 + 0.05 * k + rng.uniform(0.0, 0.03), 0.6 - 0.08 * k))
    hs = bp(rng.standard_normal(n), 2500, 9000) * wander(n, rng, 12.0, 0.2, 1.0)
    hs = hs * env_pts(n, [(0.0, 0.0), (0.05, 1.0), (dur * 0.5, 0.5), (dur, 0.0)])
    L.append((norm(hs), 0.02, 0.35))
    L.append((norm(spatter(rng, dur, 30, 0.1, dur - 0.08, 0.3)), 0.0, 0.4))
    L.append((_creak(rng, max(0.2, dur - 0.3), 60.0, 20.0, [220.0, 500.0, 1000.0]), 0.2, 0.35))
    voc = syllables(rng, dur, 3, _vf0(P["size"], 380.0), (420.0, 1100.0, 2300.0), contour="fall", syl=(0.16, 0.3),
                    attack=(0.02, 0.06), t0=0.02, t1=dur * 0.9, gurgle=0.9, gullet_=0.6, wet=1.0, hiss_=0.25,
                    tone=0.6, sub=0.4, chitter_=0.15, gains=(0.4, 1.0, 0.9))
    L.append((norm(voc), 0.0, 0.9))
    L.append((bed_noise(rng, dur, 70.0, 6000.0, 0.6), 0.0, 0.07))
    L.append((_bed(rng, dur, 400.0), 0.0, 0.1))
    return reverb(softclip(mix(dur, *L), 1.3), rng, rt=0.25, wet=0.2, lp_fc=5000.0)


def collapse_flesh(rng, dur, weight=1.4, t0=0.12, exhale=0.0, settle=2, tear_len=0.6):
    """Опадение плоти: тяжёлый удар, разрыв, оседание, брызги. Без голоса."""
    L = []
    L.append((flesh_hit(rng, min(0.8, dur - t0), weight=weight, wet=0.9, crack=0.8, splat=0.7, drip=0.4), t0, 1.0))
    td = min(tear_len, dur - t0 - 0.1)
    if td > 0.15:
        L.append((tear(rng, td, 300.0, 1600.0, 110.0, 34.0), t0 + 0.01, 0.7))
    for i in range(settle):
        ts = t0 + 0.3 + (dur - t0 - 0.6) * (i + 1) / (settle + 1) + rng.uniform(-0.05, 0.05)
        if ts < dur - 0.25:
            L.append((flesh_hit(rng, 0.4, weight=weight * 0.8, wet=0.5, crack=0.4, splat=0.5, drip=0.0), ts,
                      0.6 - 0.1 * i))
            L.append((thud(rng, 0.3, 90.0, 380.0, 0.05, 0.002), ts, 0.35))
            L.append((slap(rng, 0.14, 220.0, 1100.0, 0.03), ts + 0.004, 0.4))
    for _ in range(3):
        L.append((slap(rng, 0.12, 250.0, 1300.0, 0.025), t0 + 0.25 + rng.uniform(0.0, max(0.1, dur - t0 - 0.5)),
                  rng.uniform(0.2, 0.35)))
    if exhale > 0:
        d = min(0.9, dur - t0 - 0.2)
        L.append((breath(rng, d, (380.0, 900.0, 1900.0), cycles=1.0, irregular=0.3), t0 + 0.15, exhale))
    L.append((norm(spatter(rng, dur, 30, t0 + 0.1, dur - 0.06, 0.4)), 0.0, 0.35))
    L.append((_creak(rng, max(0.3, dur - t0 - 0.3), 50.0, 14.0, [200.0, 450.0, 900.0]), t0 + 0.2, 0.3))
    L.append((_bed(rng, dur, 380.0, hold=0.9), 0.0, 0.1))
    return reverb(softclip(mix(dur, *L), 1.35), rng, rt=0.3, wet=0.22, lp_fc=4500.0)


def spawn_death(rng, dur, v=0):
    """Существо Улья погибает: тело оседает (тяжёлый удар, разрыв, опадение), а голос падает —
    длинное нисходящее глиссандо с клокотанием, мокрым спадом и сухой предсмертной трещоткой."""
    P = SPAWN[v % 4]
    x = collapse_flesh(rng, dur, weight=1.6 + 0.1 * v, t0=0.10, exhale=0.0, settle=2)
    res = (250.0 / P["size"], 560.0 / P["size"], 1200.0 / P["size"])
    d = min(dur * 0.7, 1.5)
    voc = syllables(rng, dur, 2, _vf0(P["size"], 360.0), res, contour="fall", syl=(d * 0.45, d * 0.6),
                    attack=(0.03, 0.08), t0=0.02, t1=d + 0.02, gurgle=1.0, gullet_=0.8, wet=2.0, hiss_=0.2,
                    tone=0.6, sub=0.5, chitter_=0.2, gains=(0.7, 0.9, 0.7))
    dr = dur * 0.5
    rat = chitter(rng, dr, rate=(7.0, 15.0), res=(420.0, 950.0, 1900.0), q=2.5, jitter=0.4,
                  env=env_pts(n_of(dr), [(0.0, 0.0), (0.05, 1.0), (dr, 0.0)]))
    L = [(norm(x), 0.0, 1.0), (norm(voc), 0.0, 0.95), (rat, dur * 0.45, 0.35),
         (bed_noise(rng, dur, 60.0, 5000.0, 0.6), 0.0, 0.08)]
    return softclip(mix(dur, *L), 1.35)


# ───────────────────────────── амальгам ─────────────────────────────

def amalgam_roar(rng, dur):
    """Амальгам рычит: низкий хрип с нерегулярными срывами + голос с высотой (2–3 слога «аркой»),
    мокрая глотка, плотная подложка. Без гласных."""
    n = n_of(dur)
    e = env_pts(n, [(0.0, 0.0), (0.06, 1.0), (dur * 0.7, 0.85), (dur, 0.0)])
    y = throat(rng, dur, 26.0, (260.0, 600.0, 1300.0), e, bw=(220.0, 300.0, 420.0), gains=(1.0, 0.7, 0.35),
               jitter=0.9, drop=0.2, drift=0.3, breath_=0.5,
               f0_pts=[(0.0, 20.0), (dur * 0.2, 34.0), (dur * 0.6, 27.0), (dur, 18.0)])
    voc = syllables(rng, dur, 2 if dur < 1.5 else 3, 140.0, (260.0, 600.0, 1300.0), contour="arch", syl=(0.3, 0.6),
                    attack=(0.05, 0.14), t0=0.0, t1=dur * 0.95, gurgle=0.8, gullet_=0.6, wet=1.0, hiss_=0.12,
                    tone=0.6, sub=0.6, jitter=0.35)
    L = [(y, 0.0, 1.0), (norm(voc), 0.0, 0.95), (bed_noise(rng, dur, 50.0, 5000.0, 0.6), 0.0, 0.08),
         (thud(rng, min(dur, 0.5), 80.0, 360.0, 0.09, 0.006), 0.0, 0.4),
         (_creak(rng, min(0.8, dur * 0.5), 30.0, 70.0, [180.0, 400.0, 850.0]), dur * 0.15, 0.3),
         (norm(knocks(rng, dur, int(10 * dur), "chitin", 1.0, 2.4)), 0.0, 0.15)]
    return reverb(softclip(mix(dur, *L), 1.4), rng, rt=0.35, wet=0.22, lp_fc=4200.0)


def amalgam_step(rng, dur):
    """Тяжёлый шаг амальгамы: глухой удар + чавканье."""
    n = n_of(dur)
    L = [(thud(rng, min(dur, 0.5), 90.0, 400.0, 0.07, 0.003), 0.0, 0.8),
         (lp(thump(125.0, 66.0, 0.04, 0.08, min(dur, 0.4), attack=0.006, h2=0.3), 240.0), 0.0, 0.18),
         (flesh_hit(rng, min(dur, 0.6), weight=1.4, wet=1.0, crack=0.3, splat=0.6, drip=0.4), 0.0, 1.0),
         (norm(grit(rng, dur, int(22 * dur), 250.0, 1800.0, 0.006, 0.03, 0.03, dur * 0.85, "decay", 0.25, q=2.5,
                       sweep=-0.5, f_tilt=0.5)), 0.03, 0.5),
         (norm(lp(rng.standard_normal(n), 400) * env_bell(n, dur * 0.4, dur * 0.4)), 0.0, 0.25)]
    for _ in range(4):
        L.append((squelch(rng, 0.12, rng.uniform(1200.0, 2200.0), rng.uniform(380.0, 600.0), 400.0),
                  0.15 + rng.uniform(0.0, max(0.05, dur - 0.4)), rng.uniform(0.2, 0.4)))
    return reverb(softclip(mix(dur, *L), 1.3), rng, rt=0.3, wet=0.2, lp_fc=4000.0)


def amalgam_smash(rng, dur, slam=False):
    """Амальгам бьёт/обрушивается: массивный удар + треск + обломки. Без голоса."""
    L = [(flesh_hit_deep(rng, min(dur, 0.9), kind="blast"), 0.0, 1.0),
         (norm(crackle(rng, min(dur, 0.7), 40, lambda r: click_grain(r, 400, 3200, 0.004, 0.014, 3, 0.7), tau=0.16)),
          0.0, 0.7),
         (bone_snap(rng, rng.uniform(450, 800)), 0.03, 0.7),
         (norm(spatter(rng, dur, 36, 0.03, dur * 0.9, 0.25, 300.0, 2600.0)), 0.02, 0.5)]
    for _ in range(3):
        m = n_of(0.15)
        L.append((norm(reson(rng.standard_normal(m), rng.uniform(90.0, 190.0), 2.0) * env_exp(m, 0.04, 0.003)),
                  0.18 + rng.uniform(0.0, 0.3), rng.uniform(0.2, 0.4)))
    return reverb(softclip(mix(dur, *L), 1.4), rng, rt=0.4, wet=0.26, lp_fc=4200.0)


def amalgam_shuffle(rng, dur):
    """Амальгам шаркает: волочение массы + вязкое трение + низкий скрип."""
    n = n_of(dur)
    drag = lp(colored(n, rng, 2.0), 500) * wander(n, rng, 2.3, 0.35, 1.0) * env_bell(n, dur * 0.5, dur * 0.55)
    fr = friction(rng, dur, 30.0, 75.0, [190.0, 430.0, 900.0], q=3.5, jitter=0.6, noise=0.7) * env_bell(n, dur * 0.5, dur * 0.5)
    cr = _creak(rng, dur, 14.0, 32.0, [150.0, 330.0, 700.0])
    g = grit(rng, dur, int(18 * dur), 300.0, 1700.0, 0.005, 0.02, 0.0, dur * 0.95, "bell", q=2.5, sweep=-0.5)
    return norm(0.6 * norm(drag) + 0.8 * norm(fr) + 0.5 * cr + 0.4 * norm(g))


def amalgam_breath(rng, dur):
    """Амальгам дышит: тяжёлое дыхание, урчащее трение, низкий хрип, два гортанных «вздоха», скрип."""
    n = n_of(dur)
    e = breath_env(n, dur, 2.0, 0.4, rng)
    br = norm(formants(hp(rng.standard_normal(n), 200.0), _tracks((240.0, 560.0, 1200.0), (220.0, 300.0, 420.0)))) \
        * (0.35 + 0.65 * e)
    gur = friction(rng, dur, 6.0, 16.0, [210.0, 460.0, 820.0], q=2.5, jitter=0.8, noise=0.6) * (0.4 + 0.6 * e)
    rt = throat(rng, dur, 22.0, (240.0, 560.0, 1200.0), e, jitter=0.9, drop=0.35, breath_=0.0)
    voc = syllables(rng, dur, 2, 130.0, (240.0, 560.0, 1200.0), contour="fall", syl=(0.4, 0.8),
                    attack=(0.15, 0.35), t0=0.1, t1=dur - 0.1, gurgle=0.9, gullet_=0.7, wet=1.0, hiss_=0.05,
                    tone=0.45, sub=0.5)
    L = [(br, 0.0, 0.8), (norm(gur), 0.0, 0.7), (rt, 0.0, 0.4), (norm(voc), 0.0, 0.8),
         (bed_noise(rng, dur, 50.0, 4500.0, 0.6), 0.0, 0.08),
         (norm(knocks(rng, dur, int(14 * dur), "chitin", 1.0, 2.2)), 0.0, 0.25)]
    for _ in range(2):
        d = rng.uniform(0.4, 0.8)
        L.append((_creak(rng, d, 16.0, 38.0, [160.0, 360.0, 760.0]), rng.uniform(0.1, max(0.15, dur - d - 0.1)),
                  rng.uniform(0.3, 0.5)))
    return mix(dur, *L)


def amalgam_hurt(rng, dur):
    """Амальгам получает удар: тяжёлый удар по массе + разрыв + два низких выкрика."""
    voc = syllables(rng, dur, 2, 150.0, (260.0, 600.0, 1300.0), contour="arch", syl=(0.18, 0.35),
                    attack=(0.01, 0.03), t0=0.0, t1=dur * 0.9, gurgle=0.8, gullet_=0.6, wet=1.0, hiss_=0.12,
                    tone=0.55, sub=0.5, jitter=0.35)
    L = [(flesh_hit(rng, min(dur, 0.7), weight=1.6, wet=0.9, crack=0.9, splat=0.7, drip=0.3), 0.0, 1.0),
         (tear(rng, min(0.45, dur * 0.45), 300.0, 1500.0, 100.0, 36.0), 0.015, 0.7),
         (norm(voc), 0.0, 0.8), (bed_noise(rng, dur, 50.0, 4500.0, 0.6), 0.0, 0.07),
         (norm(spatter(rng, dur, 26, 0.08, dur - 0.06, 0.25)), 0.0, 0.4)]
    return reverb(softclip(mix(dur, *L), 1.35), rng, rt=0.3, wet=0.22, lp_fc=4500.0)


def amalgam_death(rng, dur):
    """Плотский амальгам погибает: масса оседает (удар, долгий разрыв, опадение), голос падает и
    переходит в клокотание."""
    x = collapse_flesh(rng, dur, weight=1.8, t0=0.12, exhale=0.0, settle=3, tear_len=0.9)
    d = min(dur * 0.65, 1.7)
    voc = syllables(rng, dur, 2, 135.0, (260.0, 600.0, 1300.0), contour="fall", syl=(d * 0.45, d * 0.6),
                    attack=(0.04, 0.1), t0=0.02, t1=d + 0.02, gurgle=1.0, gullet_=0.8, wet=2.0, hiss_=0.15,
                    tone=0.55, sub=0.6, jitter=0.35)
    L = [(norm(x), 0.0, 1.0), (norm(voc), 0.0, 0.9), (bed_noise(rng, dur, 50.0, 4500.0, 0.6), 0.0, 0.08)]
    return softclip(mix(dur, *L), 1.35)


def amalgamation_fuse(rng, dur):
    """Слияние начинается: нарастающее вязкое трение и треск, низкий гул, разрыв."""
    n = n_of(dur)
    tp = dur * 0.25
    e = env_pts(n, [(0.0, 0.6), (tp, 1.0), (dur * 0.8, 1.0), (dur, 0.0)])
    fr = friction(rng, dur, 14.0, 90.0, [200.0, 460.0, 950.0, 1700.0], q=3.0, jitter=0.7, noise=0.7) * e
    gur = friction(rng, dur, 6.0, 22.0, [210.0, 480.0, 900.0], q=2.5, jitter=0.85, noise=0.5) * e
    cr = grit(rng, dur, int(50 * dur), 700.0, 4500.0, 0.001, 0.004, 0.0, dur * 0.82, "rise", 0.3, q=2.5)
    cr = norm(cr) * env_pts(n, [(0.0, 0.2), (dur * 0.5, 0.7), (dur * 0.82, 1.0), (dur * 0.86, 0.2), (dur, 0.0)])
    rum = lp(colored(n, rng, 2.0), 180.0) * e
    L = [(norm(fr), 0.0, 1.0), (norm(gur), 0.0, 0.8), (cr, 0.0, 0.7), (norm(rum), 0.0, 0.25),
         (burst(rng, 120.0, 60.0, 0.06), dur * 0.82, 0.4),
         (flesh_hit(rng, 0.4, weight=1.4, wet=0.8, crack=0.5, splat=0.7, drip=0.0), dur * 0.84, 0.3)]
    return reverb(mix(dur, *L), rng, rt=0.3, wet=0.2, lp_fc=4500.0)


# ───────────────────────────── заражённый крипер ─────────────────────────────

def creeper_crawl(rng, dur):
    """Заражённый крипер ползёт: сухой скрип + хитиновые шажки + липкость."""
    n = n_of(dur)
    cr = body(stick_slip(rng, dur, [(0.0, 22.0), (dur * 0.5, 48.0), (dur, 26.0)], 0.4, 0.7), [420, 980, 1900],
              [2.0, 1.6, 1.3], [1.0, 0.7, 0.4])
    cr = norm(cr) * env_bell(n, dur * 0.5, dur * 0.55)
    ticks = crackle(rng, dur, int(9 + 8 * dur), lambda r: knock(r, 0.02, 1100.0, 4200.0, 0.0025),
                    t0=0.0, t1=dur * 0.9)
    peel_ = norm(bp(rng.standard_normal(n), 1500, 5000) * env_bell(n, dur * 0.6, dur * 0.35))
    g = norm(grit(rng, dur, int(14 * dur), 500.0, 2600.0, 0.002, 0.008, 0.0, dur * 0.9, "bell", q=2.0))
    return norm(cr + 0.8 * norm(ticks) + 0.25 * peel_ + 0.3 * g)


def creeper_detonate(rng, dur):
    """Заражённый крипер взрывается: мгновенный разрыв + глухой удар + шипение с треском. Без свиста."""
    n = n_of(dur)
    L = [(burst(rng, 120.0, 62.0, 0.06, snap=1.3), 0.0, 1.0),
         (thud(rng, min(dur, 0.4), 100.0, 450.0, 0.08, 0.001), 0.0, 0.9),
         (norm(spatter(rng, dur, 40, 0.01, min(0.5, dur - 0.06), 0.16, 400.0, 3500.0)), 0.01, 0.6),
         (norm(bp(rng.standard_normal(n), 1500, 8000) * wander(n, rng, 22.0, 0.25, 1.0)
                * env_pts(n, [(0.0, 0.0), (0.01, 1.0), (dur * 0.3, 0.5), (dur, 0.0)])), 0.0, 0.6),
         (norm(crackle(rng, dur, 40, lambda r: click_grain(r, 1200, 6500, 0.0008, 0.003, 2, 0.9, hp_fc=2000), tau=0.3)),
          0.01, 0.4)]
    return reverb(softclip(mix(dur, *L), 1.3), rng, rt=0.3, wet=0.2, lp_fc=5000.0)


def creeper_sac(rng, dur):
    """Мешок заражённого крипера: колыхание мембраны + чавканье + скрип."""
    L = [(membrane_flap(rng, min(dur, 0.6), 140.0, 800.0, 22.0, 0.16), 0.0, 1.0),
         (membrane_flap(rng, min(dur, 0.5), 160.0, 900.0, 26.0, 0.13), min(0.3, dur * 0.4), 0.7),
         (norm(grit(rng, dur, int(20 * dur), 400.0, 2400.0, 0.004, 0.018, 0.02, dur * 0.9, "decay", 0.2, q=2.5,
                       sweep=-0.5)), 0.02, 0.6),
         (squelch(rng, min(dur, 0.25), 1500.0, 500.0, 420.0), 0.05, 0.5),
         (_creak(rng, min(0.3, dur * 0.5), 40.0, 80.0, [220.0, 500.0, 1000.0]), 0.05, 0.3)]
    return mix(dur, *L)


# ───────────────────────────── заражённые мобы ─────────────────────────────

# body — материал тела: bone (скелеты), flesh (зомби, млекопитающие, люди), chitin (членистоногие,
# панцири), gel (слизь, магма), air (бриз, гаст, векс). size — размер тела; f0 — частота срывов
# хрипа; ex — дополнительные слои: crackle (тление), rustle (сухой шорох), creak (дерево),
# hiss (шипение), plate (пластины), flap (перепонки), sizzle (шипение магмы),
# muffle (глухо, как под водой).
MOBS = {
    "blaze":            dict(body="bone", size=0.9, f0=38.0, ex=("crackle", "hiss")),
    "bogged":           dict(body="bone", size=0.95, f0=34.0, ex=("rustle",)),
    "breeze":           dict(body="air", size=0.9, f0=0.0, ex=(), tone=1.0),
    "cave_spider":      dict(body="chitin", size=0.8, f0=60.0, ex=("hiss",)),
    "creaking":         dict(body="bone", size=1.0, f0=32.0, ex=("creak",)),
    "drowned":          dict(body="flesh", size=1.0, f0=40.0, ex=("muffle",)),
    "elder_guardian":   dict(body="chitin", size=1.5, f0=46.0, ex=("plate",)),
    "enderman":         dict(body="bone", size=1.3, f0=30.0, ex=("hiss",)),
    "endermite":        dict(body="chitin", size=0.5, f0=75.0, ex=()),
    "evoker":           dict(body="flesh", size=1.0, f0=44.0, ex=()),
    "ghast":            dict(body="air", size=1.6, f0=0.0, ex=(), tone=0.75),
    "guardian":         dict(body="chitin", size=1.1, f0=58.0, ex=("plate",)),
    "hoglin":           dict(body="flesh", size=1.4, f0=36.0, ex=()),
    "husk":             dict(body="flesh", size=1.0, f0=46.0, ex=()),
    "illusioner":       dict(body="flesh", size=1.0, f0=48.0, ex=()),
    "magma_cube":       dict(body="gel", size=1.1, f0=0.0, ex=("sizzle",)),
    "phantom":          dict(body="bone", size=0.9, f0=42.0, ex=("flap", "hiss")),
    "piglin":           dict(body="flesh", size=1.0, f0=50.0, ex=()),
    "piglin_brute":     dict(body="flesh", size=1.2, f0=42.0, ex=()),
    "pillager":         dict(body="flesh", size=1.0, f0=52.0, ex=()),
    "ravager":          dict(body="flesh", size=1.6, f0=32.0, ex=()),
    "shulker":          dict(body="chitin", size=1.0, f0=56.0, ex=("plate",)),
    "silverfish":       dict(body="chitin", size=0.5, f0=80.0, ex=()),
    "slime":            dict(body="gel", size=1.0, f0=0.0, ex=()),
    "stray":            dict(body="bone", size=0.95, f0=36.0, ex=("rustle",)),
    "vex":              dict(body="air", size=0.6, f0=0.0, ex=(), tone=1.4),
    "vindicator":       dict(body="flesh", size=1.05, f0=48.0, ex=()),
    "warden":           dict(body="flesh", size=1.7, f0=28.0, ex=("plate",)),
    "witch":            dict(body="flesh", size=0.95, f0=60.0, ex=()),
    "wither":           dict(body="bone", size=1.5, f0=28.0, ex=("crackle",)),
    "wither_skeleton":  dict(body="bone", size=1.05, f0=34.0, ex=("crackle",)),
    "zoglin":           dict(body="flesh", size=1.3, f0=36.0, ex=()),
    "zombie_villager":  dict(body="flesh", size=1.0, f0=44.0, ex=()),
}


def _res_for(body, size, rng):
    base = {"bone": (420.0, 950.0, 2100.0), "flesh": (480.0, 1150.0, 2300.0), "chitin": (700.0, 1600.0, 3200.0),
            "gel": (260.0, 600.0, 1300.0), "air": (300.0, 800.0, 1800.0)}[body]
    k = rng.uniform(0.93, 1.07) / (0.6 + 0.4 * size)
    return tuple(f * k for f in base)


def _extras(rng, dur, x, spec, level=0.25):
    """Дополнительные слои тела (тление, шорох, дерево, шипение, пластины…)."""
    ex = spec.get("ex", ())
    n = n_of(dur)
    L = [(x, 0.0, 1.0)]
    if "crackle" in ex:
        L.append((norm(crackle(rng, dur, int(18 * dur), lambda r: click_grain(r, 1500, 7000, 0.0008, 0.003, 2, 0.8,
                                    hp_fc=2500))), 0.0, level))
    if "rustle" in ex:
        L.append((norm(grit(rng, dur, int(22 * dur), 1200.0, 5000.0, 0.001, 0.006, 0.0, dur * 0.9, "bell", q=2.0)),
                  0.0, level))
    if "creak" in ex:
        L.append((_creak(rng, dur, 20.0, 55.0, [200.0, 480.0, 950.0]), 0.0, level * 1.5))
    if "hiss" in ex:
        L.append((norm(bp(rng.standard_normal(n), 2500, 9000) * env_exp(n, dur * 0.25, 0.004)), 0.0, level))
    if "plate" in ex:
        L.append((norm(knocks(rng, dur, int(5 + 6 * dur), "chitin", 0.7, 1.3, tau=0.12, hardness=2.0, g_dur=0.08)),
                  0.01, level * 1.5))
    if "flap" in ex:
        L.append((membrane_flap(rng, min(dur, 0.4), 150.0, 900.0, 26.0, 0.10), 0.01, level * 1.5))
    if "sizzle" in ex:
        L.append((norm(bp(rng.standard_normal(n), 4000, 11000) * wander(n, rng, 30.0, 0.2, 1.0)
                        * env_exp(n, dur * 0.3, 0.005)), 0.0, level))
    y = mix(dur, *L)
    if "muffle" in ex:
        y = lp(y, 1500.0)
    return y


# ── ранение: удар по телу

def hurt(rng, dur, spec):
    b, s = spec["body"], spec["size"]
    if b == "bone":
        x = blow_bone(rng, dur, weight=s)
    elif b == "flesh":
        x = flesh_hit(rng, dur, weight=s, wet=0.7, crack=0.6, splat=0.6, drip=0.3)
    elif b == "chitin":
        x = blow_chitin(rng, dur, weight=s)
    elif b == "gel":
        x = blow_gel(rng, dur, weight=s)
    else:
        x = blow_air(rng, dur, weight=s, tone=spec.get("tone", 1.0))
    return _extras(rng, dur, x, spec, 0.25)


# ── гибель: тело оседает

def death_bone(rng, dur, spec):
    """Скелет рассыпается: трещина, каскад костей, глухие удары о землю."""
    s = spec["size"]
    L = [(blow_bone(rng, 0.35, weight=s, rattle=0.0), 0.0, 0.9)]
    k = int(7 + 3 * s)
    t = 0.05
    for i in range(k):
        k = rng.uniform(0.6, 2.4) / (0.7 + 0.3 * s)
        g = knock(rng, 0.06, 380.0 * k, 1000.0 * k, rng.uniform(0.005, 0.012))
        L.append((g, t, 0.9 * (1.0 + i) ** -0.7 * rng.uniform(0.5, 1.0)))
        t += rng.uniform(0.03, 0.13)
        if t > dur * 0.7:
            break
    for _ in range(2 + int(s)):
        m = n_of(0.14)
        L.append((norm(reson(rng.standard_normal(m), rng.uniform(110.0, 210.0), 2.0) * env_exp(m, 0.035, 0.002)),
                  rng.uniform(0.15, dur * 0.6), rng.uniform(0.3, 0.55)))
    L.append((norm(knocks(rng, dur, int(10 * dur), "bone", 1.6, 3.4, tau=0.35, hardness=3.5)), 0.05, 0.35))
    L.append((_bed(rng, dur, 450.0, hold=0.8), 0.0, 0.05))
    x = reverb(softclip(mix(dur, *L), 1.25), rng, rt=0.2, wet=0.18, lp_fc=6000.0)
    return _extras(rng, dur, x, spec, 0.2)


def death_flesh(rng, dur, spec):
    """Тело оседает: тяжёлый удар, разрыв, последний выдох, брызги."""
    x = collapse_flesh(rng, dur, weight=1.2 * spec["size"], t0=0.10, exhale=0.5, settle=1 + int(spec["size"]))
    return _extras(rng, dur, x, spec, 0.2)


def death_chitin(rng, dur, spec):
    """Хитин ломается: каскад трещин, замедляющиеся щелчки, глухой удар."""
    s = spec["size"]
    L = [(blow_chitin(rng, 0.3, weight=s, rattle=0.0), 0.0, 0.9),
         (norm(crackle(rng, min(0.6, dur * 0.4), int(12 + 8 * s),
                       lambda r: click_grain(r, 1200, 5500, 0.002, 0.007, 3, 0.7), tau=0.15)), 0.01, 0.8)]
    d = dur * 0.85
    imp = stick_slip(rng, d, [(0.0, 34.0), (d, 4.0)], 0.3, 0.5)
    k = s ** 0.5
    ck = body(imp, [520.0 / k, 1150.0 / k, 2300.0 / k], [3.0, 2.5, 2.0], [1.0, 0.7, 0.4])
    ck = norm(ck) * env_pts(n_of(d), [(0.0, 0.0), (0.02, 1.0), (d * 0.7, 0.5), (d, 0.0)])
    L.append((ck, 0.08, 0.55))
    L.append((thud(rng, 0.35, 100.0 / s ** 0.3, 420.0, 0.06, 0.003), 0.16, 0.6))
    L.append((_bed(rng, dur, 500.0, hold=0.8), 0.0, 0.05))
    x = reverb(softclip(mix(dur, *L), 1.25), rng, rt=0.2, wet=0.18, lp_fc=6500.0)
    return _extras(rng, dur, x, spec, 0.2)


def death_gel(rng, dur, spec):
    """Гель расплёскивается: тяжёлый шлёп + долгое вязкое оседание."""
    s = spec["size"]
    L = [(blow_gel(rng, min(0.6, dur * 0.4), weight=1.3 * s), 0.08, 1.0)]
    d = max(0.4, dur - 0.3)
    ooze = friction(rng, d, 50.0, 10.0, [170.0, 390.0, 820.0], q=3.0, jitter=0.65, noise=0.7)
    ooze = norm(ooze) * env_pts(n_of(d), [(0.0, 0.0), (0.05, 1.0), (d * 0.5, 0.5), (d, 0.0)])
    L.append((ooze, 0.15, 0.7))
    for i in range(2):
        L.append((thud(rng, 0.4, 80.0, 360.0, 0.08, 0.01),
                  0.3 + 0.45 * i + rng.uniform(0.0, 0.15), 0.5 - 0.15 * i))
    L.append((norm(grit(rng, dur, int(10 * dur), 300.0, 1500.0, 0.006, 0.025, 0.1, dur * 0.9, "decay", 0.4, q=2.5,
                          sweep=-0.5)), 0.1, 0.35))
    L.append((_bed(rng, dur, 380.0, hold=0.9), 0.0, 0.08))
    return _extras(rng, dur, softclip(mix(dur, *L), 1.3), spec, 0.2)


def death_air(rng, dur, spec):
    """Воздушное тело рассеивается: полый выдох и шипение, затихают."""
    s, tone = spec["size"], spec.get("tone", 1.0)
    n = n_of(dur)
    e = env_pts(n, [(0.0, 0.0), (0.03, 1.0), (dur * 0.4, 0.55), (dur, 0.0)])
    w = tv_band(rng.standard_normal(n), track(n, [(0.0, 900.0 * tone), (dur * 0.3, 480.0 * tone), (dur, 200.0 * tone)]),
                420.0)
    hs = bp(rng.standard_normal(n), 2000, 8000) * wander(n, rng, 10.0, 0.2, 1.0)
    low = reson(rng.standard_normal(n), rng.uniform(110.0, 170.0) / s ** 0.5 * tone, 4.0)
    y = (norm(w) + 0.5 * norm(hs) + 0.6 * norm(low)) * e
    L = [(y, 0.0, 1.0), (blow_air(rng, 0.35, weight=s, tone=tone), 0.0, 0.7)]
    return _extras(rng, dur, reverb(mix(dur, *L), rng, rt=0.5, wet=0.35, lp_fc=4500.0), spec, 0.2)


# ── атака: бросок

def attack_bone(rng, dur, spec):
    """Скелет бросается: сухой костяной лязг, низкий хрип, шипение."""
    s, f0 = spec["size"], spec["f0"]
    n = n_of(dur)
    res = _res_for("bone", s, rng)
    e = env_pts(n, [(0.0, 0.0), (0.012, 1.0), (dur * 0.6, 0.7), (dur, 0.0)])
    L = [(throat(rng, dur, f0, res, e, jitter=0.9, drop=0.3, breath_=0.25), 0.0, 0.8),
         (norm(knocks(rng, min(dur, 0.3), int(5 + 3 * s), "bone", 0.8, 2.2, tau=0.09, hardness=2.5, g_dur=0.07)),
          0.0, 0.9)]
    hs = bp(rng.standard_normal(n), 2200, 8000) * wander(n, rng, 18.0, 0.25, 1.0) * env_exp(n, dur * 0.25, 0.003)
    L.append((norm(hs), 0.0, 0.35))
    c = dur * 0.5
    L.append((norm(whoosh(rng, dur, [(0.0, 350.0), (c, 1400.0), (dur, 500.0)], 700.0) * env_bell(n, c, c)), 0.0, 0.4))
    L.append((blow_bone(rng, 0.3, weight=s * 0.8, crack=0.6, rattle=0.6), dur * 0.6, 0.45))
    return _extras(rng, dur, softclip(mix(dur, *L), 1.3), spec, 0.25)


def attack_flesh(rng, dur, spec):
    """Заражённый бросается: низкий хрип, шипение, бросок, шлепок."""
    s, f0 = spec["size"], spec["f0"]
    n = n_of(dur)
    res = _res_for("flesh", s, rng)
    e = env_pts(n, [(0.0, 0.0), (0.012, 1.0), (dur * 0.6, 0.75), (dur, 0.0)])
    L = [(throat(rng, dur, f0, res, e, jitter=0.9, drop=0.2, drift=0.3, breath_=0.4,
                 f0_pts=[(0.0, f0 * 1.5), (dur * 0.3, f0 * 1.2), (dur, f0 * 0.8)]), 0.0, 1.0)]
    hs = bp(rng.standard_normal(n), 2200, 8000) * wander(n, rng, 18.0, 0.25, 1.0) * env_exp(n, dur * 0.25, 0.003)
    L.append((norm(hs), 0.0, 0.35))
    c = dur * 0.5
    L.append((norm(whoosh(rng, dur, [(0.0, 300.0), (c, 1300.0), (dur, 450.0)], 700.0) * env_bell(n, c, c)), 0.0, 0.4))
    L.append((flesh_hit(rng, 0.3, weight=s, wet=0.4, crack=0.4, splat=0.3, drip=0.0), dur * 0.62, 0.4))
    return _extras(rng, dur, softclip(mix(dur, *L), 1.3), spec, 0.25)


def attack_chitin(rng, dur, spec):
    """Членистоногое бросается: резкое шипение, стрекот, короткий зудящий хрип."""
    s, f0 = spec["size"], spec["f0"]
    n = n_of(dur)
    res = _res_for("chitin", s, rng)
    e = env_pts(n, [(0.0, 0.0), (0.008, 1.0), (dur * 0.5, 0.6), (dur, 0.0)])
    L = [(throat(rng, dur, f0, res, e, bw=(200.0, 300.0, 420.0), jitter=0.9, drop=0.35, breath_=0.3), 0.0, 0.6)]
    d = dur * 0.7
    k = s ** 0.5
    imp = stick_slip(rng, d, [(0.0, 55.0 / k), (d * 0.5, 80.0 / k), (d, 30.0 / k)], 0.25, 0.5)
    ck = body(imp, [900.0 / s ** 0.4, 2000.0 / s ** 0.4, 3600.0 / s ** 0.4], [3.0, 2.5, 2.0], [1.0, 0.8, 0.5])
    ck = norm(ck) * env_pts(n_of(d), [(0.0, 0.0), (0.01, 1.0), (d * 0.6, 0.6), (d, 0.0)])
    L.append((ck, 0.0, 0.9))
    hs = bp(rng.standard_normal(n), 2500, 9000) * wander(n, rng, 20.0, 0.25, 1.0) * env_exp(n, dur * 0.3, 0.003)
    L.append((norm(hs), 0.0, 0.5))
    L.append((blow_chitin(rng, 0.25, weight=s, crack=0.5, rattle=0.5), dur * 0.6, 0.4))
    return _extras(rng, dur, softclip(mix(dur, *L), 1.3), spec, 0.25)


def attack_gel(rng, dur, spec):
    """Гель бросается: низкий вязкий рывок и шлёп."""
    s = spec["size"]
    n = n_of(dur)
    L = [(blow_gel(rng, min(0.45, dur * 0.6), weight=1.1 * s), dur * 0.35, 1.0)]
    d = dur * 0.6
    fr = friction(rng, d, 30.0, 95.0, [190.0, 430.0, 900.0], q=3.0, jitter=0.6, noise=0.7)
    fr = norm(fr) * env_pts(n_of(d), [(0.0, 0.0), (0.02, 0.7), (d * 0.7, 1.0), (d, 0.0)])
    L.append((fr, 0.0, 0.8))
    c = dur * 0.35
    L.append((norm(whoosh(rng, dur, [(0.0, 250.0), (c, 900.0), (dur, 350.0)], 500.0) * env_bell(n, c, c)), 0.0, 0.5))
    return _extras(rng, dur, softclip(mix(dur, *L), 1.3), spec, 0.25)


def attack_air(rng, dur, spec):
    """Воздушное тело бросается: резкий выдох-шипение и полый «вомп»."""
    s, tone = spec["size"], spec.get("tone", 1.0)
    n = n_of(dur)
    e = env_pts(n, [(0.0, 0.0), (0.01, 1.0), (dur * 0.5, 0.6), (dur, 0.0)])
    hs = bp(rng.standard_normal(n), 1800 * tone, 8000) * wander(n, rng, 16.0, 0.3, 1.0) * e
    w = tv_band(rng.standard_normal(n), track(n, [(0.0, 500.0 * tone), (dur * 0.4, 1500.0 * tone), (dur, 400.0 * tone)]),
                500.0) * e
    L = [(norm(hs), 0.0, 0.7), (norm(w), 0.0, 0.8),
         (blow_air(rng, min(0.4, dur * 0.6), weight=s, tone=tone), dur * 0.45, 0.9)]
    return _extras(rng, dur, reverb(mix(dur, *L), rng, rt=0.3, wet=0.25, lp_fc=5000.0), spec, 0.25)


# ── покой: тело дышит и шевелится

def ambient_bone(rng, dur, spec):
    """Скелет стоит: редкие костяные стуки, полое дыхание, тихий хрип."""
    s, f0 = spec["size"], spec["f0"]
    n = n_of(dur)
    res = _res_for("bone", s, rng)
    e = breath_env(n, dur, 2.0, 0.4, rng)
    br = norm(formants(hp(rng.standard_normal(n), 250.0), _tracks(res, (380.0, 560.0, 840.0)))) * e
    rt = throat(rng, dur, f0 * 0.8, res, e * wander(n, rng, 3.0, 0.2, 1.0), jitter=0.9, drop=0.5, breath_=0.0)
    L = [(br, 0.0, 0.7), (rt, 0.0, 0.35),
         (norm(knocks(rng, dur, int(3 + 2.5 * dur), "bone", 1.0, 2.6, hardness=3.5, g_dur=0.06)), 0.0, 0.55)]
    return _extras(rng, dur, mix(dur, *L), spec, 0.3)


def ambient_flesh(rng, dur, spec):
    """Заражённый стоит: хриплое дыхание, низкий хрип, скрип плоти."""
    s, f0 = spec["size"], spec["f0"]
    n = n_of(dur)
    res = _res_for("flesh", s, rng)
    e = breath_env(n, dur, 2.0, 0.4, rng)
    br = norm(formants(hp(rng.standard_normal(n), 250.0), _tracks(res, (420.0, 600.0, 900.0)))) * e
    rt = throat(rng, dur, f0 * 0.8, res, e * wander(n, rng, 3.0, 0.2, 1.0), jitter=0.9, drop=0.4, breath_=0.0)
    L = [(br, 0.0, 0.9), (rt, 0.0, 0.45)]
    for _ in range(2):
        d = rng.uniform(0.25, 0.5)
        L.append((_creak(rng, d, 25.0, 60.0, [240.0, 540.0, 1100.0]), rng.uniform(0.1, max(0.15, dur - d - 0.1)),
                  rng.uniform(0.25, 0.45)))
    L.append((norm(grit(rng, dur, int(6 * dur), 500.0, 2600.0, 0.003, 0.012, 0.0, dur * 0.9, "flat", q=2.2, sweep=-0.4)),
              0.0, 0.15))
    return _extras(rng, dur, mix(dur, *L), spec, 0.3)


def ambient_chitin(rng, dur, spec):
    """Членистоногое затаилось: редкие хитиновые шажки, слабое шипение."""
    s = spec["size"]
    n = n_of(dur)
    k = s ** 0.5
    imp = stick_slip(rng, dur * 0.95, [(0.0, 8.0 / k), (dur * 0.4, 22.0 / k), (dur * 0.7, 6.0 / k), (dur, 14.0 / k)],
                     0.35, 0.6)
    ck = body(imp, [900.0 / s ** 0.4, 2000.0 / s ** 0.4, 3600.0 / s ** 0.4], [3.0, 2.5, 2.0], [1.0, 0.8, 0.5])
    ck = norm(ck) * env_bell(len(ck), dur * 0.5, dur * 0.6)
    hs = bp(rng.standard_normal(n), 2500, 8500) * wander(n, rng, 5.0, 0.05, 1.0) * env_bell(n, dur * 0.5, dur * 0.55)
    L = [(ck, 0.0, 0.9), (norm(hs), 0.0, 0.3)]
    return _extras(rng, dur, mix(dur, *L), spec, 0.3)


def ambient_gel(rng, dur, spec):
    """Гель: медленное вязкое перетекание, глухие толчки."""
    n = n_of(dur)
    d = dur * 0.9
    fr = friction(rng, d, 14.0, 34.0, [170.0, 390.0, 820.0], q=3.0, jitter=0.65, noise=0.7)
    fr = norm(fr) * env_bell(n_of(d), d * 0.5, d * 0.55)
    L = [(fr, 0.05, 0.9)]
    for i in range(2):
        L.append((thud(rng, 0.4, 80.0, 360.0, 0.08, 0.01),
                  0.15 + i * dur * 0.42 + rng.uniform(0.0, 0.1), 0.6 - 0.15 * i))
    L.append((norm(grit(rng, dur, int(5 * dur), 300.0, 1400.0, 0.006, 0.025, 0.0, dur * 0.9, "bell", q=2.5, sweep=-0.5)),
              0.0, 0.3))
    return _extras(rng, dur, mix(dur, *L), spec, 0.3)


def ambient_air(rng, dur, spec):
    """Воздушное тело: полое дыхание с блуждающей полосой, слабое шипение."""
    tone = spec.get("tone", 1.0)
    n = n_of(dur)
    e = breath_env(n, dur, 2.0, 0.45, rng)
    fc = track(n, [(0.0, 320.0 * tone), (dur * 0.35, 760.0 * tone), (dur * 0.6, 420.0 * tone), (dur, 300.0 * tone)])
    fc = fc * (1.0 + 0.12 * wander(n, rng, 4.0, -1.0, 1.0))
    w = tv_band(rng.standard_normal(n), fc, 800.0) * e
    hs = bp(rng.standard_normal(n), 2500, 8000) * e * wander(n, rng, 9.0, 0.2, 1.0)
    L = [(norm(w), 0.0, 1.0), (norm(hs), 0.0, 0.25)]
    return _extras(rng, dur, reverb(mix(dur, *L), rng, rt=0.4, wet=0.3, lp_fc=5000.0), spec, 0.25)


HURT = {"bone": hurt, "flesh": hurt, "chitin": hurt, "gel": hurt, "air": hurt}
DEATH = {"bone": death_bone, "flesh": death_flesh, "chitin": death_chitin, "gel": death_gel, "air": death_air}
ATTACK = {"bone": attack_bone, "flesh": attack_flesh, "chitin": attack_chitin, "gel": attack_gel, "air": attack_air}
AMBIENT = {"bone": ambient_bone, "flesh": ambient_flesh, "chitin": ambient_chitin, "gel": ambient_gel,
           "air": ambient_air}


# Голос по материалу тела: f0 — высота (Гц) для size=1; res/bw — форманты и их ширина;
# gurgle/gullet_ — клокотание глотки; wet — слюна; hiss_ — шипение; tone/sub — высота и субгармоника;
# chitter_ — стрекот; bubbles_ — пузыри. Высота обратна размеру тела (0,5 → ~700 Гц, 1,7 → ~150 Гц).
VOICE = {
    # f0 — высота (Гц) для тела размера 1; res — форманты; gains — веса формант (F2/F3 вперёд, как у Зергов:
    # основная энергия голоса 1–2,5 кГц); gurgle/gullet_/wet — «мокрая глотка»; chitter_ — стрекот
    "flesh":  dict(f0=230.0, res=(450.0, 1300.0, 2500.0), bw=(220.0, 320.0, 460.0), gurgle=0.65, gullet_=0.55,
                   wet=1.0, hiss_=0.14, tone=0.55, sub=0.35),
    "bone":   dict(f0=280.0, res=(560.0, 1400.0, 2700.0), bw=(180.0, 280.0, 420.0), gurgle=0.3, gullet_=0.2,
                   wet=0.0, hiss_=0.22, tone=0.4, sub=0.2, chitter_=0.45),
    "chitin": dict(f0=420.0, res=(800.0, 1900.0, 3400.0), bw=(240.0, 360.0, 520.0), gurgle=0.3, gullet_=0.15,
                   wet=0.0, hiss_=0.35, tone=0.45, sub=0.15, chitter_=0.6),
    "gel":    dict(f0=120.0, res=(300.0, 760.0, 1500.0), bw=(200.0, 280.0, 400.0), gurgle=1.0, gullet_=0.8,
                   wet=2.0, hiss_=0.05, tone=0.4, sub=0.4, bubbles_=0.35),
    "air":    dict(f0=330.0, res=(380.0, 1100.0, 2300.0), bw=(300.0, 420.0, 600.0), gurgle=0.5, gullet_=0.35,
                   wet=0.0, hiss_=0.5, tone=0.35, sub=0.1),
}


def _vocal(rng, dur, spec, role, x, level=1.0):
    """Голос заражённого поверх тела: слоги по роли (покой / атака / ранение / гибель)."""
    V = dict(VOICE[spec["body"]])
    V.setdefault("gains", (0.45, 1.0, 0.9))
    s = spec["size"]
    f0 = V.pop("f0") / s ** 0.8
    res = tuple(f / (0.6 + 0.4 * s) for f in V.pop("res"))
    if role == "ambient":       # 5–7 неспешных слогов, атака 0,1–0,25 с
        voc = syllables(rng, dur, 3 + int(dur * 1.3), f0, res, contour="arch" if rng.uniform() < 0.5 else "fall",
                        syl=(0.16, 0.4), attack=(0.08, 0.25), t0=0.05, t1=dur - 0.05, ramp=(0.65, 1.0), **V)
        g = 0.8
    elif role == "attack":      # 2–3 быстрых слога-зова
        voc = syllables(rng, dur, 2 if dur < 0.7 else 3, f0 * 1.25, res, contour="call", syl=(0.12, 0.28),
                        attack=(0.07, 0.16), t0=0.0, t1=dur * 0.85, ramp=(0.55, 1.0), **V)
        g = 1.0
    elif role == "hurt":        # 1–2 коротких выкрика
        voc = syllables(rng, dur, 1 if dur < 0.5 else 2, f0 * 1.35, res, contour="arch", syl=(0.14, 0.26),
                        attack=(0.008, 0.025), t0=0.0, t1=dur * 0.9, **V)
        g = 0.85
    else:                       # гибель: длинное нисходящее глиссандо с клокотанием
        d = min(dur * 0.8, 1.4)
        V["gurgle"] = max(V.get("gurgle", 0.0), 0.9)
        voc = syllables(rng, dur, 1, f0 * 1.1, res, contour="fall", syl=(d, d), attack=(0.06, 0.14), t0=0.0,
                        t1=d + 0.02, **V)
        g = 1.0
    if "muffle" in spec.get("ex", ()):
        voc = lp(voc, 1500.0)
    L = [(norm(x), 0.0, 1.0), (norm(voc), 0.0, g * level),
         (bed_noise(rng, dur, 70.0, 6000.0, 0.6), 0.0, 0.07)]
    return softclip(norm(mix(dur, *L)), 1.4)


def creature_voice(rng, dur, mob, role):
    """Звук заражённого моба: ambient / attack / hurt / death — тело по материалу + голос."""
    spec = MOBS[mob]
    x = {"hurt": HURT, "death": DEATH, "attack": ATTACK, "ambient": AMBIENT}[role][spec["body"]](rng, dur, spec)
    return _vocal(rng, dur, spec, role, x)
