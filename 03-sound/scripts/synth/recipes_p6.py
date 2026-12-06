# -*- coding: utf-8 -*-
"""Пакет 6 «Игрок»: три новых рецепта из существующего материала.

  * `player_heartbeat` — один цикл «тук-тук» из тех же ударов (`heart_thump`, `heart_knock`),
    что и `heartbeat_loop`, но без реверберации и гула тела: сухой и близкий. Темп задаёт
    код (`PlayerHallucinationHandler`), поэтому в файле ровно один удар сердца.
  * `stage_stinger` — короткая «внутри головы» версия зонального стингера
    (`recipes_env._stinger_core`): тот же кластер, но без зала, глуше и с ударом сердца в начале.
  * `spore_puff` — мягкий выход спор: разрыв оболочки (`burst`) + воздух + крупинки.
"""
from .core import SR, bp, env_exp, env_pts, lp, mix, n_of, norm, reverb, spatter, wander
from .hive import low_hit
from .recipes_env import _stinger_core
from .recipes_mat import burst, heart_knock, heart_thump, hiss


def player_heartbeat(rng, dur):
    """Сердцебиение игрока: «луб-дуб» — два удара на один цикл, сухо и близко.

    Из материала `heartbeat_loop` (те же `heart_thump` и `heart_knock`), но без реверберации,
    без гула тела и без третьего «стук»: один цикл, который код повторяет с нужным темпом.
    Низ (46 Гц) — давление в груди, верх срезан на 2,4 кГц: звук «внутри», а не в комнате.
    """
    L = [(heart_thump(rng, 78.0, 0.085, 0.30), 0.010, 1.0),          # S1 «луб»
         (heart_knock(rng, 470.0, 0.030), 0.046, 0.50),
         (low_hit(rng, 46.0, min(0.30, dur * 0.5)), 0.010, 0.30),    # давление
         (heart_thump(rng, 90.0, 0.060, 0.24), 0.265, 0.62),          # S2 «дуб»
         (heart_knock(rng, 545.0, 0.026), 0.293, 0.40)]
    return lp(mix(dur, *L), 2400.0)


def stage_stinger(rng, dur, kind="release"):
    """Стингер стадии заражения: короткий, сухой, «внутри головы».

    Стержень — зональный стингер (`kind`: release / deep / intensify) без реверберации зала;
    вместо неё — короткая ранняя реверберация (0,2 с, 10 %) и срез верха на 3,2 кГц.
    В начало добавлен удар сердца: стадия меняется — сердце «пропускает» удар.
    """
    x = _stinger_core(rng, dur, kind)
    th = heart_thump(rng, 76.0, 0.10, min(0.36, dur * 0.4))
    # у «deep» свой удар в глубине с нуля, «intensify» нарастает медленно — ему удар нужнее
    w = {"release": 0.45, "deep": 0.25, "intensify": 0.60}[kind]
    y = mix(dur, (x, 0.0, 1.0), (th, 0.0, w))
    return lp(reverb(y, rng, rt=0.2, wet=0.10, lp_fc=3200.0), 3200.0)


def spore_puff(rng, dur):
    """Споры выходят наружу: мягкий воздушный «пфф» с лёгким телом и сухими крупинками.

    Из материала `pustule_burst` и `acid_splash`: разрыв оболочки (`burst`) с мягким фронтом,
    полосовой воздух 400–2800 Гц с дрожанием (споры кружатся), тёплое тело 120–450 Гц, редкие
    крупинки (`spatter`) и тихое шипение (`hiss`). Хвост длиннее, чем у всплеска: облако расходится.
    """
    n = n_of(dur)
    air = norm(bp(rng.standard_normal(n), 400.0, 2800.0) * wander(n, rng, 14.0, 0.5, 1.0)
               * env_pts(n, [(0.0, 0.0), (0.02, 1.0), (dur * 0.24, 0.72), (dur * 0.56, 0.32), (dur, 0.0)]))
    body = norm(bp(rng.standard_normal(n), 120.0, 450.0) * env_exp(n, 0.070, 0.004))
    L = [(burst(rng, 150.0, 84.0, 0.035, snap=0.30, hiss=0.10), 0.0, 0.40),
         (air, 0.004, 0.80),
         (body, 0.0, 1.00),
         (norm(spatter(rng, dur, 12, 0.03, min(0.38, dur - 0.1), 0.12, 900.0, 3500.0, 0.0)), 0.03, 0.15),
         (hiss(rng, dur, 1500.0, 4500.0, 0.14, 0.015), 0.006, 0.08)]
    return lp(reverb(mix(dur, *L), rng, rt=0.18, wet=0.12, lp_fc=3800.0), 3800.0)
