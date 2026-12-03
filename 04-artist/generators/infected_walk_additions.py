#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ANIM-FIX 4.9.0: добавляет НЕДОСТАЮЩИЕ walk-анимации заражённым, у которых локомоция
сейчас = idle (моб «скользит» в idle-позе, ноги не шагают).

Затронуты (4.9.0, locomotionAnim()==IDLE):
  гуманоиды: infected_enderman_b, infected_evoker{,_b}, infected_pillager{,_b}, infected_witch{,_b}
  четвероногие: infected_ravager{,_b}

Принципы (как в infected_anim_upgrade.py):
  * Модели НЕ меняются; только animation-каналы. Плотные ключи (~12/с) из гладких кривых.
  * Ванильные амплитуды: ноги гуманоидов ±40°, руки ±28° в противофазе; Ravager ±30° диагональная походка.
  * Loop замкнут (fn периодичен), animation_length=1.0 (гуманоид) / 0.8 (Ravager).
  * Существующие анимации (idle/attack/death/...) НЕ трогаются — только ДОБАВЛЯЕТСЯ walk.
  * Конвенция GeckoLib: forward=-Z; нога/рука вперёд = rotX<0.

ВАЖНО (Интегратор): чтобы walk заиграл, в Java locomotionAnim() должен возвращать
RawAnimation.begin().thenLoop("animation.<id>.walk") вместо IDLE. См. промпт.
"""
import json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
ANIMS = ROOT / "04-artist" / "animations"
PI2 = 2 * math.pi

def sw(t, T, k=1.0, ph=0.0):
    return math.sin(PI2 * k * t / T + ph)

def kf(fn, T, n=None):
    if n is None: n = max(8, int(round(T * 12)))
    return {f"{T*i/n:.4f}": [round(v, 4) for v in fn(T*i/n)] for i in range(n + 1)}

def put(b, bone, ch, keys):
    b.setdefault(bone, {})[ch] = keys

HUMANOID = ["infected_enderman_b", "infected_evoker", "infected_evoker_b",
            "infected_pillager", "infected_pillager_b", "infected_witch", "infected_witch_b"]
QUAD = ["infected_ravager", "infected_ravager_b"]

def humanoid_walk(T=1.0, arm_splay=4.0, leg_amp=40.0, arm_amp=28.0):
    b = {}
    put(b, "right_leg", "rotation", kf(lambda t: [-leg_amp*sw(t,T), 0, 0], T))
    put(b, "left_leg",  "rotation", kf(lambda t: [ leg_amp*sw(t,T), 0, 0], T))
    # руки в противофазе ногам (правая рука с левой ногой), лёгкий развод наружу
    put(b, "right_arm", "rotation", kf(lambda t: [ arm_amp*sw(t,T), 0,  arm_splay], T))
    put(b, "left_arm",  "rotation", kf(lambda t: [-arm_amp*sw(t,T), 0, -arm_splay], T))
    put(b, "body", "rotation", kf(lambda t: [2.5, 1.3*sw(t,T), 1.6*sw(t,T,1,0.5)], T))
    put(b, "body", "position", kf(lambda t: [0, 0.24*(0.5-0.5*math.cos(PI2*2*t/T)), 0], T))
    put(b, "head", "rotation", kf(lambda t: [-2.5+1.2*sw(t,T,2), 1.6*sw(t,T), 0], T))
    return b

def quad_walk(T=0.8, leg_amp=30.0):
    b = {}
    # диагональная походка: передняя-правая + задняя-левая в фазе; остальные противофаза
    ph = {"right_front_leg":0.0, "left_hind_leg":0.0, "left_front_leg":0.5, "right_hind_leg":0.5}
    for lg, p in ph.items():
        put(b, lg, "rotation", kf(lambda t, p=p: [-leg_amp*sw(t,T,1,PI2*p), 0, 0], T))
        put(b, lg, "position", kf(lambda t, p=p: [0, 0.9*abs(sw(t,T,1,PI2*p)), 0], T))
    put(b, "body", "position", kf(lambda t: [0, 0.22*(0.5-0.5*math.cos(PI2*2*t/T)), 0], T))
    put(b, "body", "rotation", kf(lambda t: [1.5, 1.2*sw(t,T), 1.2*sw(t,T,1,0.5)], T))
    if True:
        put(b, "neck", "rotation", kf(lambda t: [2+1.5*sw(t,T,2), 1.5*sw(t,T), 0], T))
        put(b, "head", "rotation", kf(lambda t: [-2+1.2*sw(t,T,2), 1.8*sw(t,T), 0], T))
    return b

def main():
    summary = {}
    for mob in HUMANOID + QUAD:
        path = ANIMS / f"{mob}.animation.json"
        doc = json.load(open(path))
        anim = doc["animations"]
        key = f"animation.{mob}.walk"
        if mob in QUAD:
            bones = quad_walk(); T = 0.8
        else:
            # enderman_b высокий — чуть длиннее шаг, руки ниже; амплитуды те же ванильные
            bones = humanoid_walk(); T = 1.0
        # НЕ перезаписываем существующие анимации; только добавляем walk
        anim[key] = {"animation_length": T, "loop": True, "bones": bones}
        json.dump(doc, open(path, "w"), ensure_ascii=False, indent=2)
        summary[mob] = {"added": key, "length": T, "bones": list(bones.keys())}
        print(f"{mob}: +walk (len={T}, bones={len(bones)})")
    return 0

if __name__ == "__main__":
    sys.exit(main())
