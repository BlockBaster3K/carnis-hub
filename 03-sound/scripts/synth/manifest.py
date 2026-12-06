# -*- coding: utf-8 -*-
"""Манифест: 276 файлов банка → рецепт и параметры.

Имена файлов и их длительности не меняются (этого требует Ревизор и калибровка
громкости Пакета 2). loop — длина вмешиваемого хвоста для бесшовных петель.

«Улейный» характер (hive.character) добавляется поверх рецептов материалов: глотка с бульканьем,
гул тела, шипение, стрекот, пузыри — по референсам Зергов (SC2), Ксеноморфа и Тиранидов.
Голоса, эмбиент, пульс и стингеры переделаны внутри своих рецептов.
"""
from . import hive as H
from . import recipes_env as E
from . import recipes_mat as M
from . import recipes_voice as V
from . import recipes_p6 as P6
from . import recipes_p7 as P7
from .variants_p5 import VARIANT_OVERRIDES, variant_rows
from .variants_p6 import NEW_FILES, targets as p6_targets, variant_rows as p6_variant_rows
from .variants_p7 import NEW_FILES as P7_NEW_FILES, targets as p7_targets

MOBS = sorted(V.MOBS)

# лёгкий след для взмахов: без глотки и «чваков», только плотность и гул
SWING = dict(gullet=0.0, rumble=0.05, hiss=0.06, drive=1.25, squelch=0, bubbles=0)
# сухой скрип с капелькой влаги
CREAK = dict(gullet=0.30, gurgle=0.7, rumble=0.06, hiss=0.0, drive=1.3, squelch=1, bubbles=0)


def build_manifest():
    m = {}

    def add(rel, fn, **kw):
        if rel in m:
            raise KeyError(rel)
        m[rel] = (fn, kw)

    # ── бой: плоть
    add("combat/combat_flesh_hit_01.ogg", H.wrap(M.flesh_hit, "hit"), weight=0.7, wet=0.8, crack=0.25, splat=0.5, drip=0.3)
    add("combat/combat_flesh_hit_02.ogg", H.wrap(M.flesh_hit, "hit"), weight=1.0, wet=1.0, crack=0.3, splat=0.6, drip=0.4)
    add("combat/combat_flesh_hit_03.ogg", H.wrap(M.flesh_hit, "hit"), weight=1.25, wet=1.3, crack=0.5, splat=0.8, drip=0.5)
    add("combat/combat_flesh_hit_deep_01_axe.ogg", H.wrap(M.flesh_hit_deep, "hit"), kind="axe")
    add("combat/combat_flesh_hit_deep_02_crit.ogg", H.wrap(M.flesh_hit_deep, "hit"), kind="crit")
    add("combat/combat_flesh_hit_deep_03_blast.ogg", H.wrap(M.flesh_hit_deep, "hit"), kind="blast")
    for i, kind in enumerate(["ribs", "pustule", "sinew", "plate", "limb"], 1):
        add("combat/dismember_%02d.ogg" % i, H.wrap(M.dismember, "hit"), kind=kind)
    # ── бой: броня и щиты
    for i, mat in enumerate(["chitin", "bone", "metal", "glance", "parry"], 1):
        add("combat/combat_deflect_%02d_%s.ogg" % (i, mat), H.wrap(M.deflect, "weapon"), material=mat)
    for i, mat in enumerate(["bone", "chitin", "shield"], 1):
        add("combat/combat_stab_%02d_%s.ogg" % (i, mat), H.wrap(M.stab, "weapon"), material=mat)
    add("combat/bone_scythe_hit_01.ogg", H.wrap(M.scythe_hit, "weapon"), material="bone")
    add("combat/bone_scythe_swing_01.ogg", H.wrap(M.scythe_swing, None, **SWING), material="bone")
    add("combat/ossified_scythe_hit_01.ogg", H.wrap(M.scythe_hit, "weapon"), material="ossified")
    add("combat/ossified_scythe_swing_01.ogg", H.wrap(M.scythe_swing, None, **SWING), material="ossified")
    # ── шаги по плоти
    add("flesh/flesh_block_step_01.ogg", H.wrap(M.flesh_step, "flesh"), kind="soft")
    add("flesh/flesh_block_step_02.ogg", H.wrap(M.flesh_step, "flesh"), kind="wet")
    add("flesh/flesh_block_step_03.ogg", H.wrap(M.flesh_step, "flesh"), kind="ossified")
    # ── блоки
    for i, kind in enumerate(["tear", "pop", "crunch"], 1):
        add("block/hive_block_break_%02d_%s.ogg" % (i, kind), H.wrap(M.block_break, "block"), kind=kind)
    for i, kind in enumerate(["soft", "dense", "wet"], 1):
        add("block/hive_block_place_%02d_%s.ogg" % (i, kind), H.wrap(M.block_place, "block"), kind=kind)
    add("block/hive_membrane_place_01.ogg", H.wrap(M.membrane_place, "block"))
    add("block/hive_membrane_step_01.ogg", H.wrap(M.membrane_step, "block"))
    add("block/heartbeat_loop.ogg", M.heartbeat_loop)
    add("block/heart_pulse.ogg", M.heart_pulse)
    add("block/hive_heartbeat.ogg", M.hive_heartbeat)
    add("block/hive_alarm.ogg", M.hive_alarm)
    add("block/hive_eye_screech.ogg", M.eye_screech)
    add("block/pustule_burst.ogg", H.wrap(M.pustule_burst, "block"))
    add("block/creeper_rupture.ogg", H.wrap(M.creeper_rupture, "block"))
    add("block/synapse_rupture.ogg", H.wrap(M.synapse_rupture, "chitin"))
    add("block/synapse_shock.ogg", H.wrap(M.synapse_shock, "chitin"))
    add("block/synapse_node_pulse_01.ogg", H.wrap(M.synapse_pulse, "chitin"))
    add("block/bone_deflect.ogg", H.wrap(M.deflect, "bone"), material="bone", long=True)
    add("block/digestor_churn.ogg", E.digestor_churn)
    # ── предметы
    add("item/purifier_lamp_ignite_01.ogg", H.wrap(M.purifier_ignite, "item"), lamp=True)
    add("item/purifier_ignite.ogg", H.wrap(M.purifier_ignite, "item"))
    add("item/purifier_loop.ogg", M.purifier_loop, restart=1.0)   # перезапуск раз в 4 с с перекрытием 1 с
    add("item/dart_hit.ogg", H.wrap(M.dart_hit, "weapon"))
    add("item/inoculator_fire.ogg", H.wrap(M.inoculator_fire, "item"))
    add("item/purification_vial_break_01.ogg", H.wrap(M.vial_break, "item"))
    # ── галлюцинации
    add("hallucination/phantom_whisper.ogg", E.whisper)
    add("hallucination/phantom_footsteps.ogg", H.wrap(E.phantom_footsteps, None, gullet=0.2, gurgle=0.7, rumble=0.05,
                                                      hiss=0.0, drive=1.2, squelch=1, bubbles=0))
    add("hallucination/phantom_creeper.ogg", E.phantom_creeper)
    # ── существа: амальгам
    add("entity/flesh_amalgam_roar_01.ogg", V.amalgam_roar)
    add("entity/flesh_amalgam_roar_02.ogg", V.amalgam_roar)
    add("entity/flesh_amalgam_step_01.ogg", H.wrap(V.amalgam_step, "flesh"))
    add("entity/flesh_amalgam_step_02.ogg", H.wrap(V.amalgam_step, "flesh"))
    add("entity/flesh_amalgam_smash_01.ogg", H.wrap(V.amalgam_smash, "hit"))
    add("entity/flesh_amalgam_smash_02.ogg", H.wrap(V.amalgam_smash, "hit"))
    add("entity/flesh_amalgam_death_01.ogg", V.amalgam_death)
    add("entity/flesh_amalgam_hurt_01.ogg", V.amalgam_hurt)
    add("entity/flesh_amalgam_ambient.ogg", V.amalgam_breath)
    add("entity/amalgamation_fuse.ogg", H.wrap(V.amalgamation_fuse, "gel"))
    add("entity/acid_splash.ogg", H.wrap(M.acid_splash, "gel", bubbles=4, hiss=0.2))
    add("entity/organic_creak.ogg", H.wrap(E.creak, None, **CREAK))
    add("entity/incubation_cyst_ambient_01.ogg", E.cyst_ambient)
    add("entity/incubation_cyst_rupture_01.ogg", H.wrap(M.cyst_rupture, "block"))
    add("entity/sinew_shield_block_01.ogg", H.wrap(M.sinew_shield, "flesh"))
    add("entity/pustule_grenade_throw_01.ogg", H.wrap(M.grenade_throw, "gel", squelch=0, bubbles=0))
    add("entity/pustule_grenade_impact_01.ogg", H.wrap(M.grenade_impact, "block"))
    add("entity/flamethrower_fire.ogg", E.flamethrower)
    # ── Улей: детали, распространение, стингеры
    add("hive/detail_bubbles_01.ogg", E.tissue_crackle)   # имя слота задано sounds.json; содержимое — клокотание ткани
    add("hive/detail_creak_01.ogg", H.wrap(E.creak, None, **CREAK))
    add("hive/detail_flow_01.ogg", E.flow)
    add("hive/detail_flow_02.ogg", E.flow)
    add("hive/detail_membrane_01.ogg", H.wrap(E.membrane_detail, "block"))
    add("hive/detail_scuttle_01.ogg", H.wrap(E.scuttle, "chitin"))
    add("hive/hive_spread_01_creep.ogg", E.spread, kind="creep")
    add("hive/hive_spread_02_pulse.ogg", E.spread, kind="pulse")
    add("hive/hive_spread_03_swell.ogg", E.spread, kind="swell")
    add("hive/zone_stinger_deep.ogg", E.stinger, kind="deep")
    add("hive/zone_stinger_intensify.ogg", E.stinger, kind="intensify")
    add("hive/zone_stinger_release.ogg", E.stinger, kind="release")
    add("hive/amalgam_breath_01.ogg", V.amalgam_breath)
    add("hive/amalgam_breath_02.ogg", V.amalgam_breath)
    for i in (1, 2, 3):
        add("hive/amalgam_shuffle_%02d.ogg" % i, H.wrap(V.amalgam_shuffle, "flesh"))
    add("hive/amalgam_slam_01.ogg", H.wrap(V.amalgam_smash, "hit"), slam=True)
    add("hive/amalgam_slam_02.ogg", H.wrap(V.amalgam_smash, "hit"), slam=True)
    # ── Улей: голос существа
    for i in (1, 2, 3, 4):
        add("hive/hive_spawn_idle_%02d.ogg" % i, V.spawn_idle, v=i - 1)
        add("hive/hive_spawn_alert_%02d.ogg" % i, V.spawn_alert, v=i - 1)
        add("hive/hive_spawn_attack_%02d.ogg" % i, V.spawn_attack, v=i - 1)
        add("hive/hive_spawn_hurt_%02d.ogg" % i, V.spawn_hurt, v=i - 1)
        add("hive/hive_spawn_hurt_critical_%02d.ogg" % i, V.spawn_hurt_critical, v=i - 1)
        add("hive/hive_spawn_death_%02d.ogg" % i, V.spawn_death, v=i - 1)
    for i in (1, 2):
        add("hive/spawn_creeper_crawl_%02d.ogg" % i, H.wrap(V.creeper_crawl, "chitin"))
        add("hive/spawn_skeleton_bonecrack_%02d.ogg" % i, H.wrap(M.bonecrack, "bone"))
    for i in (1, 2, 3):
        add("hive/spawn_creeper_sac_%02d.ogg" % i, H.wrap(V.creeper_sac, "gel"))
        add("hive/spawn_skeleton_blade_%02d.ogg" % i, H.wrap(M.blade, None, **SWING))
        add("hive/spawn_skeleton_whip_%02d.ogg" % i, H.wrap(M.whip, None, **SWING))
    for i in (1, 2):
        add("hive/spawn_creeper_detonate_%02d.ogg" % i, H.wrap(V.creeper_detonate, "block"))
    # ── эмбиент и пульс
    for name in ("hive_ambient_01", "hive_ambient_02", "hive_ambient_03", "hive_ambient_close_01",
                 "hive_ambient_close_02"):
        add("amb/%s.ogg" % name, E.ambient_bed, profile=name, loop=4.0)
    for name in ("amb_core", "amb_deep", "amb_surface", "amb_threshold"):
        add("hive/%s.ogg" % name, E.ambient_bed, profile=name, loop=4.0)
    add("amb/hive_ambient_tonal_stinger.ogg", E.tonal_stinger)
    for i in (1, 2, 3):
        add("amb/hive_pulse_%02d.ogg" % i, E.hive_pulse, v=i - 1)   # не петля: вдох → горло → выдох → хвост
    # ── заражённые мобы: 33 набора
    for mob in MOBS:
        for role in ("ambient", "attack", "hurt", "death"):
            add("entity/infected_%s_%s_01.ogg" % (mob, role), V.creature_voice, mob=mob, role=role)
    # ── Пакет 5 «Разнообразие»: варианты — тот же рецепт, другое зерно (имя файла)
    _add_variants(m, variant_rows(), VARIANT_OVERRIDES)
    # ── Пакет 6 «Игрок»: новые рецепты (recipes_p6) и варианты шёпота
    for f in NEW_FILES:
        add(f["rel"], getattr(P6, f["recipe"]), **f["kw"])
    _add_variants(m, p6_variant_rows(), {})
    # ── Пакет 7 «Дальнее»: слой охоты и три материала блоков (recipes_p7)
    for f in P7_NEW_FILES:
        fn = getattr(P7, f["recipe"])
        add(f["rel"], H.wrap(fn, f["wrap"]) if f.get("wrap") else fn, **f["kw"])
    return m


def _add_variants(m, rows, overrides):
    """Вариант — тот же рецепт и параметры, что у исходного файла; зерно выводится из имени файла."""
    for _ev, src, new in rows:
        if src not in m:
            raise KeyError("вариант без исходного файла: %s → %s" % (new, src))
        if new in m:
            raise KeyError("вариант совпадает с существующим файлом: %s" % new)
        fn, kw = m[src]
        if new in overrides:
            kw = dict(kw, **overrides[new])
        m[new] = (fn, kw)


MANIFEST = build_manifest()
VARIANTS = {new: src for _ev, src, new in variant_rows()}         # новый файл → исходный (Пакет 5)
P6_VARIANTS = {new: src for _ev, src, new in p6_variant_rows()}   # новый файл → исходный (Пакет 6)
P6_TARGETS = p6_targets()                                        # новый файл → паспорт (Пакет 6)
P6_FILES = sorted(list(P6_TARGETS) + list(P6_VARIANTS))
P7_TARGETS = p7_targets()                                        # новый файл → паспорт (Пакет 7)
P7_FILES = sorted(P7_TARGETS)
