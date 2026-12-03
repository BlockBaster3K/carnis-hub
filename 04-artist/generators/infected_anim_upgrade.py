#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Апгрейд анимаций инфицированных мобов (idle / walk / удары) — без изменения моделей.

Директива: анимации прошлого художника «халтурные», руки скелета утоплены в торс.
Здесь — процедурные, eased-анимации с дыханием, противовесами, вторичкой (плоть,
шипы, усики), корректной походкой и ударами с замахом/ударом/восстановлением.

Принципы:
  * Модели (geo) НЕ меняются. Правка поз — только через animation-каналы.
  * Руки гуманоидов разводятся наружу (Z), чтобы не утопать в торсе/наросте.
  * Плотные ключи (≈12/с) из гладких кривых ⇒ плавность без зависимости от lerp_mode.
  * Длины и loop-флаги анимаций СОХРАНЯются (тайминги урона в Java не ломаем).
  * Прочие анимации (death/hurt/assimilate/...) не трогаем.
  * Конвенция GeckoLib: forward = −Z; рука/нога вперёд = rotX<0; наружу:
    правая (−X) rotZ>0, левая (+X) rotZ<0.

Текстуры: правится ТОЛЬКО глоумаска zombie_b (снять свечение с ткани рубахи —
ошибка прошлого художника; сама текстура уже ванильная). Узлы/глаза (0,255,255) горят.
"""
import json, os, sys, math, zipfile
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import infected_patch as P
from PIL import Image

MODELS = f'{ROOT}/models'; ANIMS = f'{ROOT}/animations'
TEXDIR = f'{ROOT}/textures'
A = ['infected_zombie','infected_skeleton','infected_spider','infected_creeper']
ALL = A + [n+'_b' for n in A]
PI2 = 2*math.pi

# ───────────────────────── helpers ─────────────────────────
def sw(t, T, k=1.0, ph=0.0):
    return math.sin(PI2*k*t/T + ph)

def kf(fn, T, n=None):
    """Плотные ключи {t:[x,y,z]} из fn(t). Замыкание цикла гарантировано fn."""
    if n is None: n = max(8, int(round(T*12)))
    out = {}
    for i in range(n+1):
        t = T*i/n
        out[f'{t:.4f}'] = [round(v,4) for v in fn(t)]
    return out

def stages(T, pts):
    """Ключи по фазам: pts=[(frac,[x,y,z]),...] → {frac*T: vec}."""
    return {f'{frac*T:.4f}': [round(v,4) for v in vec] for frac, vec in pts}

def ease(fn, T, n=None):
    return kf(fn, T, n)

def merge(anim, name, bones):
    anim[name] = {'animation_length': anim.get(name,{}).get('animation_length'),
                  'loop': anim.get(name,{}).get('loop', False), 'bones': bones}

def rot(bone, keys): return {bone: {'rotation': keys}}
def put(bones, bone, channel, keys):
    bones.setdefault(bone, {})[channel] = keys

# ───────────────────────── ZOMBIE ─────────────────────────
def zombie_idle(m, T=3.0):
    b = {}
    put(b, m['body'], 'rotation', kf(lambda t: [2.0+1.3*sw(t,T,1,0.4), 0.8*sw(t,T,1,1.2), 0.7*sw(t,T,1,2.0)], T))
    put(b, m['body'], 'position', kf(lambda t: [0, 0.12*sw(t,T,1,0.4), 0], T))
    put(b, m['head'], 'rotation', kf(lambda t: [-3.0+2.2*sw(t,T,1,0.9), 3.5*sw(t,T,1,0.2), 2.5*sw(t,T,1,2.4)], T))
    # правая рука: развод наружу + покачивание, лёгкий reach вперёд
    put(b, m['armR'], 'rotation', kf(lambda t: [-8+3*sw(t,T,1,0.7), 1.5*sw(t,T,1,1.5), 4.5+1.5*sw(t,T,1,1.0)], T))
    if 'scytheU' in m:
        put(b, m['scytheU'], 'rotation', kf(lambda t: [6*sw(t,T,1,0.3), 0, -3+1.2*sw(t,T,1,1.1)], T))
        put(b, m['scytheB'], 'rotation', kf(lambda t: [4*sw(t,T,1,1.2), 0, 0], T))
    if 'armL' in m:  # zombie_b talon arm
        put(b, m['armL'], 'rotation', kf(lambda t: [-6+2.5*sw(t,T,1,1.3), 0, -4.5+1.2*sw(t,T,1,0.5)], T))
        put(b, m['armLlow'], 'rotation', kf(lambda t: [3*sw(t,T,1,1.8), 0, 0], T))
    for i,sp in enumerate(m.get('spikes', [])):
        put(b, sp, 'scale', kf(lambda t: [1+0.05*sw(t,T,2,i*0.9)]*3, T))
    for fl in m.get('flaps', []):
        put(b, fl, 'rotation', kf(lambda t: [3*sw(t,T,1,0.6), 2*sw(t,T,1,1.4), 2*sw(t,T,1,2.1)], T))
    for nd in m.get('mandibles', []):
        put(b, nd, 'rotation', kf(lambda t: [4*sw(t,T,2,0.3), 3*sw(t,T,2,1.1), 0], T))
    return b

def zombie_walk(m, T=1.0):
    # ANIM-FIX: амплитуды как у ванильного гуманоидного шага (ноги ~±40°, руки ~±30°),
    # прежние ±24°/±20° давали «зажатую» походку. Фаза/противовес сохранены.
    b = {}
    put(b, m['legR'], 'rotation', kf(lambda t: [-40*sw(t,T), 0, 0], T))
    put(b, m['legL'], 'rotation', kf(lambda t: [40*sw(t,T), 0, 0], T))
    put(b, m['body'], 'rotation', kf(lambda t: [3.5, 1.5*sw(t,T), 2.0*sw(t,T,1,0.5)], T))
    put(b, m['body'], 'position', kf(lambda t: [0, 0.28*(0.5-0.5*math.cos(PI2*2*t/T)), 0], T))
    put(b, m['head'], 'rotation', kf(lambda t: [-3.5+1.5*sw(t,T,2), 2*sw(t,T), 0], T))
    put(b, m['armR'], 'rotation', kf(lambda t: [30*sw(t,T), 0, 4.5], T))
    if 'scytheU' in m:
        put(b, m['scytheU'], 'rotation', kf(lambda t: [22+12*sw(t,T,1,math.pi), 0, -3], T))
        put(b, m['scytheB'], 'rotation', kf(lambda t: [8*sw(t,T,1,math.pi), 0, 0], T))
    if 'armL' in m:
        put(b, m['armL'], 'rotation', kf(lambda t: [-30*sw(t,T), 0, -4.5], T))
        put(b, m['armLlow'], 'rotation', kf(lambda t: [10+8*sw(t,T,1,math.pi), 0, 0], T))
    for fl in m.get('flaps', []):
        put(b, fl, 'rotation', kf(lambda t: [6*sw(t,T,1,0.4), 3*sw(t,T), 0], T))
    return b

def zombie_attack(m, T=0.6):
    b = {}
    put(b, m['body'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[2,-14,0]),(0.5,[3,20,0]),(0.75,[1,8,0]),(1,[0,0,0])]))
    put(b, m['head'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-8,-6,0]),(0.5,[10,10,0]),(1,[0,0,0])]))
    put(b, m['armR'], 'rotation', stages(T, [(0,[0,0,4.5]),(0.3,[25,0,6]),(0.5,[-45,0,4]),(0.75,[-15,0,4.5]),(1,[0,0,4.5])]))
    if 'scytheU' in m:
        put(b, m['scytheU'], 'rotation', stages(T, [(0,[0,0,-3]),(0.3,[-38,0,-10]),(0.5,[58,0,8]),(0.72,[28,0,2]),(1,[0,0,-3])]))
        put(b, m['scytheB'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-28,0,0]),(0.5,[34,0,0]),(0.72,[12,0,0]),(1,[0,0,0])]))
        if 'scytheT' in m:
            put(b, m['scytheT'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-15,0,0]),(0.5,[22,0,0]),(1,[0,0,0])]))
    if 'armL' in m:
        put(b, m['armL'], 'rotation', stages(T, [(0,[0,0,-4.5]),(0.3,[-30,0,-8]),(0.5,[40,0,-2]),(1,[0,0,-4.5])]))
        put(b, m['armLlow'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-25,0,0]),(0.5,[30,0,0]),(1,[0,0,0])]))
    return b

def zombie_cleave(m, T=0.8):
    b = {}
    put(b, m['body'], 'rotation', stages(T, [(0,[0,0,0]),(0.35,[-6,0,0]),(0.55,[14,0,0]),(0.8,[6,0,0]),(1,[0,0,0])]))
    put(b, m['armR'], 'rotation', stages(T, [(0,[0,0,4.5]),(0.35,[30,0,6]),(0.55,[-50,0,4]),(1,[0,0,4.5])]))
    if 'scytheU' in m:
        put(b, m['scytheU'], 'rotation', stages(T, [(0,[0,0,-3]),(0.35,[-65,0,-6]),(0.55,[72,0,4]),(0.8,[30,0,0]),(1,[0,0,-3])]))
        put(b, m['scytheB'], 'rotation', stages(T, [(0,[0,0,0]),(0.35,[-40,0,0]),(0.55,[45,0,0]),(1,[0,0,0])]))
    return b

# ───────────────────────── SKELETON ─────────────────────────
def skeleton_idle(m, T=3.0):
    b = {}
    put(b, m['body'], 'rotation', kf(lambda t: [1.0+0.9*sw(t,T,1,0.3), 0.6*sw(t,T,1,1.0), 0], T))
    put(b, m['body'], 'position', kf(lambda t: [0, 0.08*sw(t,T,1,0.3), 0], T))
    put(b, m['head'], 'rotation', kf(lambda t: [1.5*sw(t,T,1,1.0), 6*sw(t,T,1,0.0), 1.2*sw(t,T,1,2.0)], T))
    # развод рук наружу — правая +Z, левая −Z (лечит «руки в торсе»)
    put(b, m['armR'], 'rotation', kf(lambda t: [-5+2*sw(t,T,1,0.8), 0, m['splayR']+1.0*sw(t,T,1,1.2)], T))
    put(b, m['armL'], 'rotation', kf(lambda t: [-12+2*sw(t,T,1,1.4), 0, m['splayL']+1.0*sw(t,T,1,0.6)], T))
    if 'bowU' in m:
        put(b, m['bowU'], 'rotation', kf(lambda t: [2*sw(t,T,1,0.5), 0, 0], T))
        put(b, m['bowL'], 'rotation', kf(lambda t: [-2*sw(t,T,1,0.5), 0, 0], T))
    if 'eyeTip' in m:
        put(b, m['eyeTip'], 'rotation', kf(lambda t: [8*sw(t,T,2,0.2), 0, 6*sw(t,T,2,1.3)], T))
    if 'lance' in m:
        put(b, m['lance'], 'rotation', kf(lambda t: [2*sw(t,T,1,1.0), 0, 0], T))
    for sb in m.get('sinew', []):
        put(b, sb, 'scale', kf(lambda t: [1+0.03*sw(t,T,2,0.7)]*3, T))
    return b

def skeleton_walk(m, T=1.0):
    # ANIM-FIX: ноги ±40°, ОБЕ руки ±28° в противофазе (левая была ±6° — почти заморожена,
    # из-за чего шаг выглядел зажатым/асимметричным). Развод Z (splay) сохранён от утопания в торсе.
    b = {}
    put(b, m['legR'], 'rotation', kf(lambda t: [-40*sw(t,T), 0, 0], T))
    put(b, m['legL'], 'rotation', kf(lambda t: [40*sw(t,T), 0, 0], T))
    put(b, m['body'], 'rotation', kf(lambda t: [3.0, 1.2*sw(t,T), 1.5*sw(t,T,1,0.5)], T))
    put(b, m['body'], 'position', kf(lambda t: [0, 0.24*(0.5-0.5*math.cos(PI2*2*t/T)), 0], T))
    put(b, m['head'], 'rotation', kf(lambda t: [-3+1.2*sw(t,T,2), 1.5*sw(t,T), 0], T))
    put(b, m['armR'], 'rotation', kf(lambda t: [28*sw(t,T), 0, m['splayR']], T))
    put(b, m['armL'], 'rotation', kf(lambda t: [-28*sw(t,T), 0, m['splayL']], T))
    if 'lance' in m:
        put(b, m['lance'], 'rotation', kf(lambda t: [8*sw(t,T,1,math.pi), 0, 0], T))
    return b

def skeleton_attack(m, T=0.65):
    b = {}
    put(b, m['body'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[1,-10,0]),(0.5,[2,16,0]),(0.75,[1,6,0]),(1,[0,0,0])]))
    put(b, m['head'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-5,-5,0]),(0.5,[8,8,0]),(1,[0,0,0])]))
    put(b, m['armR'], 'rotation', stages(T, [(0,[0,0,m['splayR']]),(0.3,[45,-18,m['splayR']+2]),(0.5,[-75,22,m['splayR']]),(0.75,[-30,8,m['splayR']]),(1,[0,0,m['splayR']])]))
    put(b, m['armL'], 'rotation', stages(T, [(0,[0,0,m['splayL']]),(0.5,[-10,0,m['splayL']-2]),(1,[0,0,m['splayL']])]))
    return b

def skeleton_sniper(m, T=1.1):
    b = {}
    put(b, m['armL'], 'rotation', stages(T, [(0,[0,0,m['splayL']]),(0.25,[-80,0,m['splayL']]),(0.7,[-82,0,m['splayL']]),(0.85,[-70,0,m['splayL']]),(1,[0,0,m['splayL']])]))
    put(b, m['armR'], 'rotation', stages(T, [(0,[0,0,m['splayR']]),(0.25,[-20,10,m['splayR']]),(0.7,[-22,12,m['splayR']]),(1,[0,0,m['splayR']])]))
    put(b, m['body'], 'rotation', stages(T, [(0,[0,0,0]),(0.25,[0,-8,0]),(0.7,[0,-9,0]),(1,[0,0,0])]))
    put(b, m['head'], 'rotation', stages(T, [(0,[0,0,0]),(0.25,[0,-6,0]),(0.7,[0,-6,0]),(1,[0,0,0])]))
    if 'bowU' in m:
        put(b, m['bowU'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-18,0,0]),(0.7,[-22,0,0]),(0.82,[6,0,0]),(1,[0,0,0])]))
        put(b, m['bowL'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[18,0,0]),(0.7,[22,0,0]),(0.82,[-6,0,0]),(1,[0,0,0])]))
    return b

def skeleton_thrust(m, T=0.6):
    b = {}
    put(b, m['body'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-4,0,0]),(0.5,[10,0,0]),(1,[0,0,0])]))
    put(b, m['body'], 'position', stages(T, [(0,[0,0,0]),(0.5,[0,-0.5,-1.5]),(1,[0,0,0])]))
    put(b, m['armR'], 'rotation', stages(T, [(0,[0,0,m['splayR']]),(0.3,[35,0,m['splayR']]),(0.5,[-80,0,m['splayR']]),(1,[0,0,m['splayR']])]))
    put(b, m['armL'], 'rotation', stages(T, [(0,[0,0,m['splayL']]),(0.3,[30,0,m['splayL']]),(0.5,[-78,0,m['splayL']]),(1,[0,0,m['splayL']])]))
    if 'lance' in m:
        put(b, m['lance'], 'rotation', stages(T, [(0,[0,0,0]),(0.5,[-15,0,0]),(1,[0,0,0])]))
    return b

def skeleton_whip(m, T=0.65):
    b = {}
    put(b, m['body'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[0,-16,0]),(0.5,[0,22,0]),(1,[0,0,0])]))
    put(b, m['armR'], 'rotation', stages(T, [(0,[0,0,m['splayR']]),(0.3,[-20,-40,m['splayR']+8]),(0.5,[-30,45,m['splayR']+4]),(1,[0,0,m['splayR']])]))
    return b

# ───────────────────────── SPIDER ─────────────────────────
# ANIM-FIX: ВСЕ 8 ног в естественной диагональной походке (alternating tetrapod).
# Прежние карты теряли передние ноги (A: leg_front_left; B: обе передние) → они были заморожены.
SPIDER_A_PHASE = {'leg_front_right':0.0,'leg_mid_front_right':0.5,'leg_mid_back_right':0.0,'leg_back_right':0.5,
                  'leg_front_left':0.5,'leg_mid_left':0.0,'leg_mid_back_left':0.5,'leg_back_left':0.0}
SPIDER_B_PHASE = dict(SPIDER_A_PHASE)  # те же 8 костей ног

def spider_idle(m, T=3.0):
    b = {}
    put(b, m['abdomen'], 'rotation', kf(lambda t: [2.2*sw(t,T,1,0.3), 0.6*sw(t,T,1,1.0), 0], T))
    put(b, m['abdomen'], 'scale', kf(lambda t: [1+0.02*sw(t,T,1,0.3)]*3, T))
    put(b, m['body'], 'position', kf(lambda t: [0, 0.1*sw(t,T,1,0.3), 0], T))
    put(b, m['body'], 'rotation', kf(lambda t: [0.6*sw(t,T,1,1.2), 0.8*sw(t,T,1,0.5), 0], T))
    if 'mandible' in m:
        put(b, m['mandible'], 'rotation', kf(lambda t: [5*sw(t,T,2,0.2), 0, 4*sw(t,T,2,1.0)], T))
    for nd in m.get('mandibles', []):
        put(b, nd, 'rotation', kf(lambda t: [4*sw(t,T,2,0.4), 3*sw(t,T,2,1.2), 0], T))
    # микро-подстройка ног (едва заметно, кончики у земли)
    for i,lg in enumerate(m['legs']):
        put(b, lg, 'rotation', kf(lambda t: [0, 1.2*sw(t,T,1,i*0.7), 0.6*sw(t,T,1,i*0.7+1.0)], T))
    if 'ovip' in m:
        put(b, m['ovip'], 'rotation', kf(lambda t: [3*sw(t,T,1,1.5), 2*sw(t,T,1,0.8), 0], T))
    if 'tail' in m:
        put(b, m['tail'], 'rotation', kf(lambda t: [2*sw(t,T,1,0.6), 1.5*sw(t,T,1,1.3), 0], T))
    return b

def spider_walk(m, T=1.0):
    b = {}
    phases = m['phase']
    bind = m['bindrot']
    for lg in m['legs']:
        ph = phases.get(lg, 0.0)
        bz = bind[lg][2]
        lift_sign = -1.0 if bz > 0 else 1.0   # уменьшаем |Z| → подъём стопы
        def fn(t, ph=ph, ls=lift_sign):
            # ANIM-FIX: offset к bind — рыскание ±22° (было ±9° = «зажатый» шаг) + подъём стопы ±5°.
            # Мах/опора по фазе, как у ванильного паука; все 8 ног участвуют.
            yaw = 22.0*sw(t,T,1,PI2*ph)
            lift = ls*5.0*(0.5+0.5*math.sin(PI2*t/T + PI2*ph))
            return [0, yaw, lift]
        put(b, lg, 'rotation', kf(fn, T))
    put(b, m['body'], 'position', kf(lambda t: [0, 0.2*(0.5+0.5*math.sin(PI2*2*t/T)), 0], T))
    put(b, m['body'], 'rotation', kf(lambda t: [0.8*sw(t,T,2), 1.5*sw(t,T), 0.6*sw(t,T,1,0.5)], T))
    put(b, m['abdomen'], 'rotation', kf(lambda t: [1.5*sw(t,T,2,0.5), 1.0*sw(t,T), 0], T))
    if 'mandible' in m:
        put(b, m['mandible'], 'rotation', kf(lambda t: [3*sw(t,T,2), 0, 0], T))
    return b

def spider_attack(m, T=0.55):
    b = {}
    put(b, m['body'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-7,0,0]),(0.5,[11,0,0]),(0.75,[4,0,0]),(1,[0,0,0])]))
    put(b, m['body'], 'position', stages(T, [(0,[0,0,0]),(0.3,[0,0.5,0.5]),(0.5,[0,-0.8,-1.5]),(1,[0,0,0])]))
    if 'femur' in m:  # spider A scythe
        put(b, m['femur'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-38,0,0]),(0.5,[48,0,0]),(0.75,[18,0,0]),(1,[0,0,0])]))
        put(b, m['blade'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-32,0,0]),(0.5,[58,0,0]),(0.75,[20,0,0]),(1,[0,0,0])]))
        put(b, m['tip'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-20,0,0]),(0.5,[32,0,0]),(1,[0,0,0])]))
    if 'crushR' in m:  # spider_b crushers slam
        put(b, m['crushR'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-30,0,6]),(0.5,[35,0,-4]),(1,[0,0,0])]))
        put(b, m['crushL'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-30,0,-6]),(0.5,[35,0,4]),(1,[0,0,0])]))
        put(b, m['shieldR'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-20,0,0]),(0.5,[28,0,0]),(1,[0,0,0])]))
        put(b, m['shieldL'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-20,0,0]),(0.5,[28,0,0]),(1,[0,0,0])]))
    if 'mandible' in m:
        put(b, m['mandible'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-15,0,12]),(0.5,[20,0,-8]),(1,[0,0,0])]))
    for nd in m.get('mandibles', []):
        put(b, nd, 'rotation', stages(T, [(0,[0,0,0]),(0.5,[15,0,0]),(1,[0,0,0])]))
    if 'tail' in m:
        put(b, m['tail'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-25,0,0]),(0.5,[35,0,0]),(1,[0,0,0])]))
    return b

def spider_pounce(m, T=0.9):
    b = {}
    put(b, m['body'], 'position', stages(T, [(0,[0,0,0]),(0.25,[0,-1.0,0]),(0.5,[0,3.5,-3]),(0.75,[0,-0.5,-1]),(1,[0,0,0])]))
    put(b, m['body'], 'rotation', stages(T, [(0,[0,0,0]),(0.25,[8,0,0]),(0.5,[-12,0,0]),(0.75,[6,0,0]),(1,[0,0,0])]))
    for lg in m['legs']:
        put(b, lg, 'rotation', stages(T, [(0,[0,0,0]),(0.25,[0,0,0]),(0.5,[0,0,0]),(1,[0,0,0])]))
    if 'femur' in m:
        put(b, m['femur'], 'rotation', stages(T, [(0,[0,0,0]),(0.5,[-30,0,0]),(0.75,[40,0,0]),(1,[0,0,0])]))
    if 'crushR' in m:
        put(b, m['crushR'], 'rotation', stages(T, [(0,[0,0,0]),(0.5,[-25,0,0]),(0.75,[30,0,0]),(1,[0,0,0])]))
        put(b, m['crushL'], 'rotation', stages(T, [(0,[0,0,0]),(0.5,[-25,0,0]),(0.75,[30,0,0]),(1,[0,0,0])]))
    return b

# ───────────────────────── CREEPER ─────────────────────────
def creeper_idle(m, T=3.0):
    b = {}
    put(b, m['body'], 'scale', kf(lambda t: [1+0.025*sw(t,T,1,0.3)]*3, T))
    put(b, m['body'], 'rotation', kf(lambda t: [1.0*sw(t,T,1,0.5), 0.8*sw(t,T,1,1.2), 0], T))
    put(b, m['head'], 'rotation', kf(lambda t: [2*sw(t,T,1,1.0), 5*sw(t,T,1,0.0), 1.5*sw(t,T,1,2.0)], T))
    if 'vent' in m:
        put(b, m['vent'], 'rotation', kf(lambda t: [6*sw(t,T,1,0.3), 0, 2*sw(t,T,1,1.0)], T))
        put(b, m['ventMin'], 'rotation', kf(lambda t: [4*sw(t,T,1,1.2), 0, 0], T))
    if 'tendril' in m:
        put(b, m['tendril'], 'rotation', kf(lambda t: [7*sw(t,T,2,0.4), 0, 5*sw(t,T,2,1.5)], T))
    if 'hornBase' in m:
        put(b, m['hornBase'], 'rotation', kf(lambda t: [2*sw(t,T,1,0.7), 1.5*sw(t,T,1,1.4), 0], T))
    for lb in m.get('lobes', []):
        put(b, lb, 'scale', kf(lambda t: [1+0.04*sw(t,T,1,0.8)]*3, T))
    if 'hump' in m:
        put(b, m['hump'], 'rotation', kf(lambda t: [1.5*sw(t,T,1,1.0), 0, 1.2*sw(t,T,1,0.4)], T))
    return b

def creeper_walk(m, T=1.0):
    b = {}
    legs = m['legs']  # [FR, FL, BR, BL]; диагональная походка + подъём стопы в фазе маха
    ph = {legs[0]:0.0, legs[3]:0.0, legs[1]:0.5, legs[2]:0.5}
    for lg in legs:
        p = ph[lg]
        # ANIM-FIX: ±22° (было ±12°) + более заметный подъём стопы в фазе маха.
        put(b, lg, 'rotation', kf(lambda t, p=p: [-22*sw(t,T,1,PI2*p), 0, 0], T))
        put(b, lg, 'position', kf(lambda t, p=p: [0, 1.1*abs(sw(t,T,1,PI2*p)), 0], T))
    put(b, m['body'], 'position', kf(lambda t: [0, 0.2*(0.5-0.5*math.cos(PI2*2*t/T)), 0], T))
    put(b, m['body'], 'rotation', kf(lambda t: [2.0, 1.2*sw(t,T), 1.5*sw(t,T,1,0.5)], T))
    put(b, m['head'], 'rotation', kf(lambda t: [-2+1.2*sw(t,T,2), 2*sw(t,T), 0], T))
    if 'hump' in m:
        put(b, m['hump'], 'rotation', kf(lambda t: [2*sw(t,T,2), 0, 2*sw(t,T)], T))
    if 'shoulder' in m:
        put(b, m['shoulder'], 'rotation', kf(lambda t: [2*sw(t,T,2,0.5), 0, 1.5*sw(t,T)], T))
    return b

def creeper_attack(m, T=0.6):
    b = {}
    put(b, m['body'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-8,0,0]),(0.5,[16,0,0]),(0.75,[6,0,0]),(1,[0,0,0])]))
    put(b, m['body'], 'position', stages(T, [(0,[0,0,0]),(0.3,[0,0.3,0.5]),(0.5,[0,-0.4,-1.5]),(1,[0,0,0])]))
    put(b, m['head'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-16,0,0]),(0.5,[26,0,0]),(0.75,[8,0,0]),(1,[0,0,0])]))
    if 'vent' in m:
        put(b, m['vent'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[10,0,0]),(0.5,[24,0,0]),(1,[0,0,0])]))
    if 'hornBase' in m:
        put(b, m['hornBase'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-15,0,0]),(0.5,[20,0,0]),(1,[0,0,0])]))
        put(b, m['hornMid'], 'rotation', stages(T, [(0,[0,0,0]),(0.5,[15,0,0]),(1,[0,0,0])]))
    for lg in m['legs']:
        put(b, lg, 'rotation', stages(T, [(0,[0,0,0]),(0.3,[8,0,0]),(0.5,[-6,0,0]),(1,[0,0,0])]))
    return b

def creeper_fuse(m, T=0.4):
    b = {}
    put(b, m['body'], 'scale', kf(lambda t: [1+0.12*(0.5+0.5*sw(t,T,1,-math.pi/2))]*3, T))
    put(b, m['body'], 'rotation', kf(lambda t: [0, 0, 2.5*sw(t,T,2)], T))
    put(b, m['head'], 'rotation', kf(lambda t: [3*sw(t,T,2), 0, 2*sw(t,T,2,1.0)], T))
    return b

def creeper_detonate(m, T=0.5):
    b = {}
    put(b, m['body'], 'scale', stages(T, [(0,[1,1,1]),(0.4,[1.25,1.3,1.25]),(0.7,[1.4,1.45,1.4]),(1,[1.5,1.5,1.5])]))
    put(b, m['body'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[0,0,4]),(0.6,[0,0,-4]),(1,[0,0,0])]))
    put(b, m['head'], 'rotation', stages(T, [(0,[0,0,0]),(0.5,[-10,0,0]),(1,[-15,0,0])]))
    return b

def creeper_mortar(m, T=0.9):
    b = {}
    put(b, m['body'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-12,0,0]),(0.5,[-20,0,0]),(0.7,[-8,0,0]),(1,[0,0,0])]))
    put(b, m['head'], 'rotation', stages(T, [(0,[0,0,0]),(0.3,[-20,0,0]),(0.5,[-30,0,0]),(1,[0,0,0])]))
    if 'vent' in m:
        put(b, m['vent'], 'rotation', stages(T, [(0,[0,0,0]),(0.5,[30,0,0]),(0.7,[10,0,0]),(1,[0,0,0])]))
    return b

# ───────────────────────── bone maps ─────────────────────────
def maps(geo):
    names = {b['name'] for b in geo['bones']}
    def has(*ns): return all(n in names for n in ns)
    return names

def build_for(n, geo, anim):
    names = {b['name'] for b in geo['bones']}
    bindrot = {b['name']: b.get('rotation',[0,0,0]) for b in geo['bones']}
    arch = n.replace('infected_','').replace('_b','')
    is_b = n.endswith('_b')
    out = {}
    if arch == 'zombie':
        m = dict(body='body', head='head', armR='arm_right', legR='leg_right', legL='leg_left')
        if not is_b:
            m.update(scytheU='scythe_upper', scytheB='scythe_blade', scytheT='scythe_tip',
                     spikes=['hive_spike_1','hive_spike_2','hive_spike_3'],
                     flaps=['chest_rip_flap','back_rip_flap','pant_rip_flap'])
        else:
            m.update(armL='arm_left_upper', armLlow='arm_left_lower',
                     mandibles=['mandible_left','mandible_right'])
        out['idle'] = zombie_idle(m, anim['idle']['animation_length'])
        out['walk'] = zombie_walk(m, anim['walk']['animation_length'])
        out['attack'] = zombie_attack(m, anim['attack']['animation_length'])
        if 'scythe_cleave' in anim: out['scythe_cleave'] = zombie_cleave(m, anim['scythe_cleave']['animation_length'])
    elif arch == 'skeleton':
        if not is_b:
            m = dict(body='body', head='head', armR='arm_right', armL='arm_left',
                     legR='leg_right', legL='leg_left', bowU='bow_upper_limb', bowL='bow_lower_limb',
                     eyeTip='eye_tendril_tip', sinew=['sinew_band_1','sinew_band_2'],
                     splayR=5.0, splayL=-7.0)
        else:
            m = dict(body='body', head='head', armR='right_arm', armL='left_arm',
                     legR='leg_right', legL='leg_left', lance='lance_muscle_forearm',
                     sinew=['sinew_diagonal_strap'], splayR=16.0, splayL=-14.0)
        out['idle'] = skeleton_idle(m, anim['idle']['animation_length'])
        out['walk'] = skeleton_walk(m, anim['walk']['animation_length'])
        out['attack'] = skeleton_attack(m, anim['attack']['animation_length'])
        for k,fn in (('sniper_shot',skeleton_sniper),('attack_thrust',skeleton_thrust),
                     ('attack_whip',skeleton_whip),('attack_scythe',skeleton_attack)):
            if k in anim: out[k] = fn(m, anim[k]['animation_length'])
    elif arch == 'spider':
        if not is_b:
            legs = list(SPIDER_A_PHASE.keys())  # все 8 ног, включая переднюю левую
            m = dict(body='body', head='head', abdomen='abdomen', legs=legs,
                     phase=SPIDER_A_PHASE, bindrot=bindrot, mandible='mandible_carnis',
                     femur='flesh_femur', blade='scythe_blade', tip='scythe_tip', ovip='ovipositor_base')
        else:
            legs = list(SPIDER_B_PHASE.keys())  # все 8 ног, включая обе передние (несут крашеры)
            m = dict(body='body', head='head', abdomen='abdomen', legs=legs,
                     phase=SPIDER_B_PHASE, bindrot=bindrot,
                     mandibles=['mandible_base_left','mandible_base_right'],
                     crushR='crusher_femur_right', crushL='crusher_femur_left',
                     shieldR='shield_crusher_right', shieldL='shield_crusher_left',
                     tail='tail_flesh_engine')
        out['idle'] = spider_idle(m, anim['idle']['animation_length'])
        out['walk'] = spider_walk(m, anim['walk']['animation_length'])
        out['attack'] = spider_attack(m, anim['attack']['animation_length'])
        if 'pounce' in anim: out['pounce'] = spider_pounce(m, anim['pounce']['animation_length'])
        if 'attack_strike' in anim: out['attack_strike'] = spider_attack(m, anim['attack_strike']['animation_length'])
    elif arch == 'creeper':
        if not is_b:
            m = dict(body='body', head='head', legs=['leg_front_right','leg_front_left','leg_back_right','leg_back_left'],
                     vent='vent_major', ventMin='vent_minor', tendril='creeper_tendril_tip',
                     hump='flesh_hump_core', lobes=['flesh_lobe_upper','flesh_lobe_dorsal','flesh_bulb_lateral'])
        else:
            m = dict(body='body', head='head', legs=['leg0','leg1','leg2','leg3'],
                     hornBase='horn_base', hornMid='horn_mid', shoulder='flesh_shoulder_mass')
        out['idle'] = creeper_idle(m, anim['idle']['animation_length'])
        out['walk'] = creeper_walk(m, anim['walk']['animation_length'])
        out['attack'] = creeper_attack(m, anim['attack']['animation_length'])
        for k,fn in (('fuse',creeper_fuse),('detonate',creeper_detonate),('mortar_fire',creeper_mortar)):
            if k in anim: out[k] = fn(m, anim[k]['animation_length'])
    # ── позиционный развод рук наружу (лечит «рука в торсе», включая плечо выше pivot) ──
    if arch in ('zombie','skeleton'):
        clear = [(m['armR'], -0.6)]
        if 'armL' in m: clear.append((m['armL'], 0.6))
        # scythe_upper намеренно врастает в торс (анатомия инфекции) — не разводим
        for name, bones in out.items():
            for bn, px in clear:
                if bn in bones:
                    bones[bn]['position'] = {'0.0': [px, 0, 0]}
    return out

# ───────────────────────── zombie_b glowmask fix ─────────────────────────
def fix_zombie_b_glow():
    os.makedirs(TEXDIR, exist_ok=True)
    tex = Image.open('/tmp/infected_tex/infected_zombie_b.png').convert('RGBA')
    gm = Image.open('/tmp/infected_tex/infected_zombie_b_glowmask.png').convert('RGBA')
    px = gm.load(); removed = 0
    for y in range(64):
        for x in range(64):
            if px[x,y][3] > 0:
                t = tex.getpixel((x,y))
                # ткань рубахи: бирюза g<230; ярко-циановые узлы (0,255,255) оставляем
                if t[0] < 60 and 90 < t[1] < 230 and abs(t[1]-t[2]) < 25:
                    px[x,y] = (0,0,0,0); removed += 1
    gm.save(f'{TEXDIR}/infected_zombie_b_glowmask.png')
    # сама текстура не меняется — кладём как есть для комплектности
    tex.save(f'{TEXDIR}/infected_zombie_b.png')
    return removed

# ───────────────────────── main ─────────────────────────
def main(walk_only=False):
    summary = {}
    for n in ALL:
        geo = json.load(open(f'{MODELS}/{n}.geo.json'))['minecraft:geometry'][0]
        path = f'{ANIMS}/{n}.animation.json'
        doc = json.load(open(path))
        anim = doc['animations']
        short = {k.split('.')[-1]: v for k, v in anim.items()}
        new = build_for(n, geo, short)
        prefix = f'animation.{n}.'
        # ANIM-FIX walk-only: перегенерируем ТОЛЬКО walk (idle/attack/death/... принятые не трогаем).
        items = {'walk': new['walk']} if walk_only else new
        for name, bones in items.items():
            key = prefix + name
            old = anim.get(key, {})
            anim[key] = {'animation_length': old.get('animation_length'),
                         'loop': old.get('loop', False), 'bones': bones}
        json.dump(doc, open(path, 'w'), ensure_ascii=False, indent=2)
        summary[n] = list(items.keys())
        print(f"{n}: {'walk-only' if walk_only else 'upgraded'} {list(items.keys())}")
    if not walk_only:
        removed = fix_zombie_b_glow()
        print(f"\nzombie_b glowmask: removed {removed} shirt-glow px (узлы/глаза сохранены)")
    return 0

if __name__ == '__main__':
    sys.exit(main(walk_only='--walk-only' in sys.argv))
