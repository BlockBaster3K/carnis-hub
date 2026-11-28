#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CARNIS FLESH RAMP — собственная органическая палитра плоти/биохоррора.

Директива Директора (2026-11-28): 7-цветная BASELINE-квантизация «слишком простая».
Воссоздана непрерывная hue-shift палитра по РЕАЛЬНЫМ блокам плоти мода (carnis 3.9.0):
  living_flesh (3000+ цветов, сухожильные тяжи, влажные блики), flesh_veins/flesh_bulb
  (артериальная кровь #A42E3C/#8C2B36), hive_membrane (коричневая плоть #78403D),
  stomach_pool (жёлчно-бурый #743B28), ossified_flesh (минеральная кость).
Тени — чёрно-бордовые/пурпурные, средние — кроваво-красные, света — лососево-кремовые.
ЦИАН (0,255,255) остаётся ТОЛЬКО на нервных узлах/синапсах (директива, GENESIS §6).
Палитра непрерывная (сотни цветов), НЕ квантуется в 7. Тексель 1:1, альфа {0,255}.
"""
from __future__ import annotations
import math
import numpy as np
from PIL import Image

GLOW = (0, 255, 255)

# Контрольные точки ramp: (t, (R,G,B)). Непрерывная кусочно-линейная интерполяция.
RAMPS = {
    # основная плоть/мышца: пурпурно-бордовая тень → кровь → лосось → кремовый жир
    "flesh": [
        (0.00,(12,6,9)),(0.08,(28,11,17)),(0.18,(48,16,24)),(0.30,(78,18,28)),
        (0.42,(106,31,43)),(0.54,(140,43,54)),(0.66,(168,52,62)),(0.76,(186,92,94)),
        (0.86,(206,126,126)),(0.94,(220,158,150)),(1.00,(232,190,176)),
    ],
    # коричневая плоть/мембрана (hive_membrane)
    "brown": [
        (0.00,(22,13,11)),(0.25,(58,32,28)),(0.50,(100,50,47)),(0.70,(124,66,62)),
        (0.85,(158,104,86)),(1.00,(200,160,128)),
    ],
    # кость/оссификация — БЕЛАЯ слоновая кость (Директор: больше белого, меньше коричневого).
    # Тени холодно-серые, средние костяно-белые, света почти белые. Без тёплого бурого.
    "bone": [
        (0.00,(54,50,44)),(0.30,(112,106,94)),(0.55,(170,164,150)),(0.78,(216,212,200)),
        (1.00,(246,244,236)),
    ],
    # гниющее лицо зомби (челюсть): родной зелёный зомби + тёмные карманы гнили + бледная гниль.
    # Директор: челюсть как собственное лицо зомби, раздробленное, с заражением/гниением внутри.
    "rot": [
        (0.00,(16,22,12)),(0.25,(36,48,24)),(0.50,(62,105,45)),(0.72,(98,128,64)),
        (1.00,(150,160,94)),
    ],
    # артериальная кровь/вены (flesh_veins, flesh_bulb)
    "blood": [
        (0.00,(40,8,16)),(0.30,(96,18,30)),(0.55,(140,30,44)),(0.80,(180,46,60)),
        (1.00,(210,80,86)),
    ],
    # жёлчно-бурый пищеварительный (stomach_pool)
    "bile": [
        (0.00,(30,16,6)),(0.35,(66,36,18)),(0.60,(116,59,40)),(0.80,(150,92,58)),
        (1.00,(190,140,92)),
    ],
    # молочно-лососевая склера/жировая ткань (светлая плоть)
    "sclera": [
        (0.00,(120,70,72)),(0.30,(176,110,108)),(0.55,(206,150,142)),(0.78,(224,184,172)),
        (1.00,(238,214,200)),
    ],
}
RAMP_NAMES = list(RAMPS.keys())

def ramp_color(name, t):
    """Непрерывный цвет ramp по тону t∈[0,1]. Возвращает (r,g,b) float."""
    pts = RAMPS[name]
    t = max(0.0, min(1.0, t))
    for i in range(len(pts)-1):
        t0,c0 = pts[i]; t1,c1 = pts[i+1]
        if t <= t1:
            f = (t-t0)/max(t1-t0,1e-6)
            return (c0[0]+(c1[0]-c0[0])*f, c0[1]+(c1[1]-c0[1])*f, c0[2]+(c1[2]-c0[2])*f)
    return tuple(float(v) for v in pts[-1][1])

def _hash(x, y, salt=0):
    h = (int(x)*73856093) ^ (int(y)*19349663) ^ (int(salt)*83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0

def _smooth(t): return t*t*(3-2*t)

def value_noise(x, y, salt=0):
    """Гладкий интерполированный шум (билинейный + smoothstep), НЕ шахматка."""
    xi,yi = math.floor(x), math.floor(y); xf,yf = x-xi, y-yi
    u,v = _smooth(xf), _smooth(yf)
    a=_hash(xi,yi,salt); b=_hash(xi+1,yi,salt); c=_hash(xi,yi+1,salt); d=_hash(xi+1,yi+1,salt)
    return (a*(1-u)+b*u)*(1-v) + (c*(1-u)+d*u)*v

def fbm(x, y, salt=0, octaves=3):
    s=0.0; amp=0.5; freq=1.0; norm=0.0
    for o in range(octaves):
        s += amp*value_noise(x*freq, y*freq, salt+o*17); norm+=amp
        amp*=0.5; freq*=2.0
    return s/norm

def sinew(x, y, salt=0, freq=0.85, warp=2.4):
    """Сухожильные мышечные тяжи: искривлённые продольные волокна (bundling)."""
    w = fbm(x*0.12, y*0.12, salt)*warp
    strand = math.sin(x*freq + w + y*0.18)
    bundle = math.sin(x*freq*0.45 + w*0.6 - y*0.1 + 1.3)
    return 0.5 + 0.34*strand + 0.16*bundle   # ~[0,1]

def vein(x, y, salt=0, scale=0.18, width=0.06):
    """Ветвящиеся вены: гребни fbm → тонкие тёмные линии. Возвращает 0..1 (1=вена)."""
    r = abs(fbm(x*scale, y*scale, salt, 3) - 0.5)
    return max(0.0, 1.0 - r/width)

def flesh_tex(tone, rampid, W, H, alpha=None, grain=2.2, names=None):
    """tone HxW float (nan=пусто), rampid HxW int (индекс в names). Непрерывный meat-маппинг.
    grain: лёгкое per-pixel зерно (органика, не шахматка). alpha: HxW bool (cutout)."""
    names = names or RAMP_NAMES
    mask = ~np.isnan(tone)
    if alpha is not None: mask = mask & alpha
    tex = Image.new("RGBA",(W,H),(0,0,0,0)); tp = tex.load()
    for y in range(H):
        for x in range(W):
            if not mask[y,x]: continue
            rname = names[int(rampid[y,x])]
            r,g,b = ramp_color(rname, float(tone[y,x]))
            gn = (_hash(x,y,7)-0.5)*grain
            # лёгкий hue-дрейф: тени чуть пурпурнее, света теплее
            t = float(tone[y,x])
            r += gn + (t-0.5)*1.5
            g += gn*0.8
            b += gn*0.9 - (t-0.5)*1.2
            tp[x,y] = (max(0,min(255,int(round(r)))), max(0,min(255,int(round(g)))),
                       max(0,min(255,int(round(b)))), 255)
    return tex

def new_glow(W,H): return Image.new("RGBA",(W,H),(0,0,0,0))
