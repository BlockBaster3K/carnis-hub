# -*- coding: utf-8 -*-
"""Манифест: 276 файлов банка → рецепт и параметры.

Имена файлов и их длительности не меняются (этого требует Ревизор и калибровка
громкости Пакета 2). loop — длина вмешиваемого хвоста для бесшовных петель.
"""
from . import recipes_env as E
from . import recipes_mat as M
from . import recipes_voice as V

MOBS = sorted(V.MOBS)


def build_manifest():
    m = {}

    def add(rel, fn, **kw):
        if rel in m:
            raise KeyError(rel)
        m[rel] = (fn, kw)

    # ── бой: плоть
    add("combat/combat_flesh_hit_01.ogg", M.flesh_hit, weight=0.7, wet=0.8, crack=0.25, splat=0.5, drip=0.3)
    add("combat/combat_flesh_hit_02.ogg", M.flesh_hit, weight=1.0, wet=1.0, crack=0.3, splat=0.6, drip=0.4)
    add("combat/combat_flesh_hit_03.ogg", M.flesh_hit, weight=1.25, wet=1.3, crack=0.5, splat=0.8, drip=0.5)
    add("combat/combat_flesh_hit_deep_01_axe.ogg", M.flesh_hit_deep, kind="axe")
    add("combat/combat_flesh_hit_deep_02_crit.ogg", M.flesh_hit_deep, kind="crit")
    add("combat/combat_flesh_hit_deep_03_blast.ogg", M.flesh_hit_deep, kind="blast")
    for i, kind in enumerate(["ribs", "pustule", "sinew", "plate", "limb"], 1):
        add("combat/dismember_%02d.ogg" % i, M.dismember, kind=kind)
    # ── бой: броня и щиты
    for i, mat in enumerate(["chitin", "bone", "metal", "glance", "parry"], 1):
        add("combat/combat_deflect_%02d_%s.ogg" % (i, mat), M.deflect, material=mat)
    for i, mat in enumerate(["bone", "chitin", "shield"], 1):
        add("combat/combat_stab_%02d_%s.ogg" % (i, mat), M.stab, material=mat)
    add("combat/bone_scythe_hit_01.ogg", M.scythe_hit, material="bone")
    add("combat/bone_scythe_swing_01.ogg", M.scythe_swing, material="bone")
    add("combat/ossified_scythe_hit_01.ogg", M.scythe_hit, material="ossified")
    add("combat/ossified_scythe_swing_01.ogg", M.scythe_swing, material="ossified")
    # ── шаги по плоти
    add("flesh/flesh_block_step_01.ogg", M.flesh_step, kind="soft")
    add("flesh/flesh_block_step_02.ogg", M.flesh_step, kind="wet")
    add("flesh/flesh_block_step_03.ogg", M.flesh_step, kind="ossified")
    # ── блоки
    for i, kind in enumerate(["tear", "pop", "crunch"], 1):
        add("block/hive_block_break_%02d_%s.ogg" % (i, kind), M.block_break, kind=kind)
    for i, kind in enumerate(["soft", "dense", "wet"], 1):
        add("block/hive_block_place_%02d_%s.ogg" % (i, kind), M.block_place, kind=kind)
    add("block/hive_membrane_place_01.ogg", M.membrane_place)
    add("block/hive_membrane_step_01.ogg", M.membrane_step)
    add("block/heartbeat_loop.ogg", M.heartbeat_loop)
    add("block/heart_pulse.ogg", M.heart_pulse)
    add("block/hive_heartbeat.ogg", M.hive_heartbeat)
    add("block/hive_alarm.ogg", M.hive_alarm)
    add("block/hive_eye_screech.ogg", M.eye_screech)
    add("block/pustule_burst.ogg", M.pustule_burst)
    add("block/creeper_rupture.ogg", M.creeper_rupture)
    add("block/synapse_rupture.ogg", M.synapse_rupture)
    add("block/synapse_shock.ogg", M.synapse_shock)
    add("block/synapse_node_pulse_01.ogg", M.synapse_pulse)
    add("block/bone_deflect.ogg", M.deflect, material="bone", long=True)
    add("block/digestor_churn.ogg", E.digestor_churn)
    # ── предметы
    add("item/purifier_lamp_ignite_01.ogg", M.purifier_ignite, lamp=True)
    add("item/purifier_ignite.ogg", M.purifier_ignite)
    add("item/purifier_loop.ogg", M.purifier_loop, restart=1.0)   # перезапуск раз в 4 с с перекрытием 1 с
    add("item/dart_hit.ogg", M.dart_hit)
    add("item/inoculator_fire.ogg", M.inoculator_fire)
    add("item/purification_vial_break_01.ogg", M.vial_break)
    # ── галлюцинации
    add("hallucination/phantom_whisper.ogg", E.whisper)
    add("hallucination/phantom_footsteps.ogg", E.phantom_footsteps)
    add("hallucination/phantom_creeper.ogg", E.phantom_creeper)
    # ── существа: амальгам
    add("entity/flesh_amalgam_roar_01.ogg", V.amalgam_roar)
    add("entity/flesh_amalgam_roar_02.ogg", V.amalgam_roar)
    add("entity/flesh_amalgam_step_01.ogg", V.amalgam_step)
    add("entity/flesh_amalgam_step_02.ogg", V.amalgam_step)
    add("entity/flesh_amalgam_smash_01.ogg", V.amalgam_smash)
    add("entity/flesh_amalgam_smash_02.ogg", V.amalgam_smash)
    add("entity/flesh_amalgam_death_01.ogg", V.amalgam_death)
    add("entity/flesh_amalgam_hurt_01.ogg", V.amalgam_hurt)
    add("entity/flesh_amalgam_ambient.ogg", V.amalgam_breath)
    add("entity/amalgamation_fuse.ogg", V.amalgamation_fuse)
    add("entity/acid_splash.ogg", M.acid_splash)
    add("entity/organic_creak.ogg", E.creak)
    add("entity/incubation_cyst_ambient_01.ogg", E.cyst_ambient)
    add("entity/incubation_cyst_rupture_01.ogg", M.cyst_rupture)
    add("entity/sinew_shield_block_01.ogg", M.sinew_shield)
    add("entity/pustule_grenade_throw_01.ogg", M.grenade_throw)
    add("entity/pustule_grenade_impact_01.ogg", M.grenade_impact)
    add("entity/flamethrower_fire.ogg", E.flamethrower)
    # ── Улей: детали, распространение, стингеры
    add("hive/detail_bubbles_01.ogg", E.tissue_crackle)   # имя слота задано sounds.json; содержимое — сухой треск ткани
    add("hive/detail_creak_01.ogg", E.creak)
    add("hive/detail_flow_01.ogg", E.flow)
    add("hive/detail_flow_02.ogg", E.flow)
    add("hive/detail_membrane_01.ogg", E.membrane_detail)
    add("hive/detail_scuttle_01.ogg", E.scuttle)
    add("hive/hive_spread_01_creep.ogg", E.spread, kind="creep")
    add("hive/hive_spread_02_pulse.ogg", E.spread, kind="pulse")
    add("hive/hive_spread_03_swell.ogg", E.spread, kind="swell")
    add("hive/zone_stinger_deep.ogg", E.stinger, kind="deep")
    add("hive/zone_stinger_intensify.ogg", E.stinger, kind="intensify")
    add("hive/zone_stinger_release.ogg", E.stinger, kind="release")
    add("hive/amalgam_breath_01.ogg", V.amalgam_breath)
    add("hive/amalgam_breath_02.ogg", V.amalgam_breath)
    for i in (1, 2, 3):
        add("hive/amalgam_shuffle_%02d.ogg" % i, V.amalgam_shuffle)
    add("hive/amalgam_slam_01.ogg", V.amalgam_smash, slam=True)
    add("hive/amalgam_slam_02.ogg", V.amalgam_smash, slam=True)
    # ── Улей: голос существа
    for i in (1, 2, 3, 4):
        add("hive/hive_spawn_idle_%02d.ogg" % i, V.spawn_idle, v=i - 1)
        add("hive/hive_spawn_alert_%02d.ogg" % i, V.spawn_alert, v=i - 1)
        add("hive/hive_spawn_attack_%02d.ogg" % i, V.spawn_attack, v=i - 1)
        add("hive/hive_spawn_hurt_%02d.ogg" % i, V.spawn_hurt, v=i - 1)
        add("hive/hive_spawn_hurt_critical_%02d.ogg" % i, V.spawn_hurt_critical, v=i - 1)
        add("hive/hive_spawn_death_%02d.ogg" % i, V.spawn_death, v=i - 1)
    for i in (1, 2):
        add("hive/spawn_creeper_crawl_%02d.ogg" % i, V.creeper_crawl)
        add("hive/spawn_skeleton_bonecrack_%02d.ogg" % i, M.bonecrack)
    for i in (1, 2, 3):
        add("hive/spawn_creeper_sac_%02d.ogg" % i, V.creeper_sac)
        add("hive/spawn_skeleton_blade_%02d.ogg" % i, M.blade)
        add("hive/spawn_skeleton_whip_%02d.ogg" % i, M.whip)
    for i in (1, 2):
        add("hive/spawn_creeper_detonate_%02d.ogg" % i, V.creeper_detonate)
    # ── эмбиент и пульс
    for name in ("hive_ambient_01", "hive_ambient_02", "hive_ambient_03", "hive_ambient_close_01",
                 "hive_ambient_close_02"):
        add("amb/%s.ogg" % name, E.ambient_bed, profile=name, loop=4.0)
    for name in ("amb_core", "amb_deep", "amb_surface", "amb_threshold"):
        add("hive/%s.ogg" % name, E.ambient_bed, profile=name, loop=4.0)
    add("amb/hive_ambient_tonal_stinger.ogg", E.tonal_stinger)
    for i in (1, 2, 3):
        add("amb/hive_pulse_%02d.ogg" % i, E.hive_pulse, v=i - 1)   # не петля: один удар и затухающие отклики
    # ── заражённые мобы: 33 набора
    for mob in MOBS:
        for role in ("ambient", "attack", "hurt", "death"):
            add("entity/infected_%s_%s_01.ogg" % (mob, role), V.creature_voice, mob=mob, role=role)
    return m


MANIFEST = build_manifest()
