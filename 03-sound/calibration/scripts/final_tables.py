#!/usr/bin/env python3
"""Калибровка «что слышит игрок» для Carnis 4.11.0 (Пакет 0) и ванили 1.20.1.

Модель тракта (проверена по исходникам MC 1.20.1 и OpenAL Soft 1.23.1):
  gain   = clamp(v_json * v_code * category, 0, 1)                      (SoundEngine.calculateVolume)
  radius = 16 * max(v_json * v_code, 1)                                 (SoundEngine.play, attenuation_distance = 16)
  dist   = max(1 - d / radius, 0)                                       (AL_LINEAR_DISTANCE, ref 0, rolloff 1)
  pan    = сумма мощностей L+R относительно моно-сигнала                  (StereoConfig + N3D + CalcAngleCoeffs)

Уровни «на входе тракта» = метрика файла + 20*log10(v_json * v_code) — это то, что волны 7–12
называли «in-game». «Слышимое» = вход + панорама + расстояние в выбранной ситуации.

Входные данные: распакованный пакет 4.11.0-P0 (CARNIS_P0), ванильные ассеты 1.20.1 (CARNIS_VANILLA),
p0_meter.json (soundlab.py meter) и callsites.json (audit.py) в CARNIS_CALIB_DATA, ручная таблица
аналогов infected_pairs.json (../data). Выход — в CARNIS_CALIB_OUT.
"""
import json
import math
import os
import statistics
import sys
from fractions import Fraction

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, "..", "..", "scripts"), os.environ.get("CARNIS_SOUNDLAB_DIR", ""),
           "/home/user/carnis-hub/03-sound/scripts"):
    if _p and os.path.isdir(_p):
        sys.path.insert(0, _p)
        break
import soundlab as S  # noqa: E402

VROOT = os.environ.get("CARNIS_VANILLA", "/tmp/vanilla/1.20.1")
MROOT = os.environ.get("CARNIS_P0", "/tmp/pkg0/p0src/src/main/resources/assets/carnis")
OUT = os.environ.get("CARNIS_CALIB_OUT", "/tmp/pkg0")
DATA = os.environ.get("CARNIS_CALIB_DATA", OUT)

SQ3 = math.sqrt(3.0)
C_Y = 0.288675135   # StereoConfig, ACN1 (Y) — левый +, правый −
C_X = 0.0552305643  # StereoConfig, ACN3 (X) — оба канала


def pan(az_deg=0.0, el_deg=0.0):
    """Сумма мощностей L+R (дБ) относительно моно-сигнала. az>0 — справа, el>0 — сверху."""
    az, el = math.radians(az_deg), math.radians(el_deg)
    if abs(az) < math.pi / 2:            # ScaleAzimuthFront(az, 1.5)
        az = math.copysign(min(abs(az) * 1.5, math.pi / 2), az)
    ce = math.cos(el)
    acn1 = -SQ3 * math.sin(az) * ce
    acn3 = SQ3 * math.cos(az) * ce
    l = 0.5 + C_Y * acn1 + C_X * acn3
    r = 0.5 - C_Y * acn1 + C_X * acn3
    return 10.0 * math.log10(l * l + r * r), l, r


def db(v):
    return 20.0 * math.log10(v) if v > 0 else float("-inf")


# ── Референсные ситуации ───────────────────────────────────────────────────
EYE = 1.62                                   # камера от первого лица над ногами игрока


def _sit(d, az, el):
    return dict(d=d, az=az, el=el)


SIT = {
    "NONPOS": _sit(None, 0.0, 0.0),                               # relative + Attenuation.NONE
    "FEET": _sit(EYE, 0.0, -90.0),                                # источник в ногах игрока
    "BLOCK": _sit(math.hypot(1.5, 1.0), 0.0, -math.degrees(math.atan2(1.0, 1.5))),   # блок под рукой
    "MELEE": _sit(math.hypot(2.0, EYE), 0.0, -math.degrees(math.atan2(EYE, 2.0))),    # цель удара в 2 блоках
    "FRONT4": _sit(math.hypot(4.0, EYE), 0.0, -math.degrees(math.atan2(EYE, 4.0))),  # моб в 4 блоках
    "SIDE4": _sit(math.hypot(4.0, EYE), 90.0, -math.degrees(math.atan2(EYE, 4.0))),
    "BACK4": _sit(math.hypot(4.0, EYE), 180.0, -math.degrees(math.atan2(EYE, 4.0))),
    "BEHIND": _sit(math.hypot(2.5, EYE - 0.6), 180.0, -math.degrees(math.atan2(EYE - 0.6, 2.5))),  # галлюцинации
}
for _k, _v in SIT.items():
    _v["pan"], _v["l"], _v["r"] = pan(_v["az"], _v["el"])
    _v["dist"] = 0.0 if _v["d"] is None else 20.0 * math.log10(max(0.0, 1.0 - _v["d"] / 16.0))


def heard(metric, f, sit, extra=0.0):
    s = SIT[sit]
    g = min(max(f, 0.0), 1.0)
    r = 16.0 * max(f, 1.0)
    dist = 0.0 if s["d"] is None else 20.0 * math.log10(max(1e-9, 1.0 - s["d"] / r))
    return metric + db(g) + dist + s["pan"] + extra


_imp = {}


def metrics(path, slow=1.0):
    k = (path, slow)
    if k not in _imp:
        x, sr, _ = S.decode(path)
        x1 = x.mean(axis=1).astype(np.float64)
        if slow != 1.0:
            from scipy.signal import resample_poly
            fr = Fraction(slow).limit_denominator(64)
            x1 = resample_poly(x1, fr.numerator, fr.denominator)
        n = max(1, int(0.05 * slow * sr))
        c = np.concatenate([[0.0], np.cumsum(x1 ** 2)])
        imp = 10 * math.log10(float((c[n:] - c[:-n]).max()) / n + 1e-20) if len(x1) > n else 10 * math.log10(float((x1 ** 2).mean()) + 1e-20)
        _imp[k] = (10 * math.log10(float((x1 ** 2).mean()) + 1e-20), imp, len(x1) / sr)
    return _imp[k]


def vkey(p):
    p = p[len("sounds/"):] if p.startswith("sounds/") else os.path.relpath(p, os.path.join(VROOT, "sounds"))
    return p[:-4] + ".ogg"


def jload(*parts):
    return json.load(open(os.path.join(*parts), encoding="utf-8"))


vsj = jload(VROOT, "sounds.json")
vmeter = {vkey(m["path"]): m for m in jload(VROOT, "ref_meter_all.json")}
msj = jload(MROOT, "sounds.json")
mmeter = {m["path"].split("assets/carnis/sounds/")[-1][:-4] + ".ogg": m for m in jload(DATA, "p0_meter.json")}
calls = {e["event"]: e for e in jload(DATA, "callsites.json")["events"]}

# ── Громкости кода и ситуации ──────────────────────────────────────────────
NONPOS = {"hive.ambient", "hive.ambient_close", "hive.ambient_surface", "hive.ambient_deep", "hive.ambient_core",
          "hive.ambient_threshold", "hive.pulse", "hive.ambient_tonal_stinger", "hive.heartbeat", "heartbeat_loop",
          "hive.zone_stinger_deep", "hive.zone_stinger_intensify", "hive.zone_stinger_release"}
FEET = {"hive.detail_bubbles", "hive.detail_creak", "hive.detail_flow", "hive.detail_membrane", "hive.detail_scuttle",
        "item.bone_scythe.swing", "item.ossified_scythe.swing", "item.purifier.ignite", "item.purifier.loop"}
MELEE = {"combat.flesh_hit", "combat.flesh_hit_deep", "combat.block_stab", "combat.armor_deflect", "combat.dismember",
         "bone_deflect", "entity.sinew_shield.block", "item.bone_scythe.hit", "item.ossified_scythe.hit"}
BLOCK = {"hive.block_break", "hive.block_place", "block.hive_membrane.place", "block.purifier_lamp.ignite"}
BEHIND = {"phantom_footsteps", "phantom_creeper", "phantom_whisper"}
STEP = {"flesh_block_step", "block.hive_membrane.step"}       # SoundType: шаг ×0,15 (Entity.playStepSound)
VCODE = {"hive.ambient": 0.45, "hive.ambient_surface": 0.45, "hive.ambient_deep": 0.45, "hive.ambient_core": 0.45,
         "hive.ambient_threshold": 0.45, "hive.ambient_close": 0.2475, "hive.detail_bubbles": 0.30, "hive.detail_creak": 0.30,
         "hive.detail_flow": 0.30, "hive.detail_membrane": 0.30, "hive.detail_scuttle": 0.30,
         # фоновый пульс HiveAmbientSoundHandler: громкость на вызове (событие делят блоки
         # AbyssalMaw 0,7F / SentinelBeacon 1,1F / BroodLarva 1,1F — их volume в json не трогаем)
         "hive.pulse": 0.21,
         # heartbeat_loop: 0,15F на вызове фонового пульса (событие делят сердце-блок и галлюцинации)
         "heartbeat_loop": 0.15,
         "hive.ambient_tonal_stinger": 1.0, "hive.heartbeat": 1.0,
         # галлюцинации: CarnisConfig hallucination_sound_volume = 0.75 по умолчанию, максимум стадии
         "phantom_whisper": 0.75, "phantom_footsteps": 0.75, "phantom_creeper": 0.75,
         # ScytheItem: soundVolume из конструктора (BoneScytheItem 0.8F, OssifiedScytheItem 1.0F)
         "item.bone_scythe.hit": 0.8, "item.bone_scythe.swing": 0.8}
VAN_CODE = {"entity.warden.ambient": 4.0, "entity.warden.hurt": 4.0, "entity.warden.death": 4.0, "entity.warden.roar": 4.0,
            "entity.warden.step": 10.0, "entity.warden.heartbeat": 5.0, "entity.generic.explode": 4.0}


def vcode_of(ev):
    if ev in STEP:
        return 0.15
    if ev in VCODE:
        return VCODE[ev]
    v = calls.get(ev, {}).get("v_code_max")
    return 1.0 if v is None else v


def situation(ev):
    if ev in NONPOS:
        return "NONPOS"
    if ev in FEET or ev in STEP:
        return "FEET"
    if ev in MELEE:
        return "MELEE"
    if ev in BLOCK:
        return "BLOCK"
    if ev in BEHIND:
        return "BEHIND"
    return "FRONT4"


def ev_files(sj, meter, root, ev, v_code):
    out = []
    for s in sj[ev]["sounds"]:
        if isinstance(s, str):
            s = {"name": s}
        rel = s["name"].split(":", 1)[-1] + ".ogg"
        m = meter.get(rel)
        if m is None:
            continue
        v = s.get("volume", 1.0)
        if isinstance(v, list):
            v = sum(v) / len(v)
        rms, imp, dur = metrics(os.path.join(root, "sounds", rel))
        out.append({"file": rel, "v": v, "f": v * v_code, "lufs_m": m["lufs_m_max"], "tp": m["true_peak_dbtp"],
                    "dur": m["duration_s"], "end": m["end_rms_dbfs"], "rms": rms, "imp": imp, "pitch": s.get("pitch", 1.0),
                    "stream": bool(s.get("stream", False))})
    return out


def gmean(xs):
    return 10.0 ** (sum(math.log10(max(x, 1e-6)) for x in xs) / len(xs))


def build(sj, meter, root, ev, v_code, sit):
    fs = ev_files(sj, meter, root, ev, v_code)
    f = gmean([x["f"] for x in fs])
    r = {"event": ev, "n": len(fs), "v_json": gmean([x["v"] for x in fs]), "v_code": v_code, "f": f, "sit": sit,
         "lufs_m": statistics.mean(x["lufs_m"] for x in fs), "imp": statistics.mean(x["imp"] for x in fs),
         "rms": statistics.mean(x["rms"] for x in fs), "tp": max(x["tp"] for x in fs),
         "dur": statistics.median(x["dur"] for x in fs), "end": max(x["end"] for x in fs),
         "stream": any(x["stream"] for x in fs), "files": fs}
    for s in SIT:
        r["h_" + s] = {"lufs": heard(r["lufs_m"], f, s), "imp": heard(r["imp"], f, s), "rms": heard(r["rms"], f, s)}
    r["h"] = r["h_" + sit]
    return r


def has_files(sj, meter, ev):
    return any((s if isinstance(s, str) else s["name"]).split(":", 1)[-1] + ".ogg" in meter for s in sj[ev]["sounds"])


M = {ev: build(msj, mmeter, MROOT, ev, vcode_of(ev), situation(ev)) for ev in msj if has_files(msj, mmeter, ev)}
V = {}
for ev in vsj:
    if has_files(vsj, vmeter, ev):
        sit = "NONPOS" if ev.startswith(("ambient.", "music.", "ui.")) else "FRONT4"
        if ev.startswith("entity.player.") or ev in ("entity.generic.hurt", "entity.generic.death"):
            sit = "FEET"       # звуки самого игрока играют в точке его ног
        V[ev] = build(vsj, vmeter, VROOT, ev, VAN_CODE.get(ev, 1.0), sit)


# ── Роли ───────────────────────────────────────────────────────────────────
def role_of(ev):
    if ev.startswith("entity.infected_"):
        return "infected." + ev.rsplit(".", 1)[1]
    if ev.startswith("hive.spawn_"):
        s = ev[len("hive.spawn_"):]
        return {"idle": "mob.idle", "hurt": "mob.hurt", "hurt_critical": "mob.hurt_crit", "death": "mob.death",
                "alert": "mob.alert", "attack": "mob.attack", "creeper_detonate": "burst.detonate",
                "skeleton_bonecrack": "mob.idle_texture", "creeper_crawl": "mob.attack_crawl",
                "creeper_sac": "mob.attack_sac", "skeleton_blade": "mob.attack", "skeleton_whip": "mob.attack"}.get(s, "mob")
    fixed = {
        "hive.ambient": "bed", "hive.ambient_close": "close", "hive.ambient_surface": "bed", "hive.ambient_deep": "bed",
        "hive.ambient_core": "bed", "hive.ambient_threshold": "bed",
        "hive.pulse": "accent.pulse", "hive.ambient_tonal_stinger": "accent.stinger",
        "hive.zone_stinger_deep": "accent.zone", "hive.zone_stinger_intensify": "accent.zone",
        "hive.zone_stinger_release": "accent.zone", "hive.heartbeat": "accent.heart", "heartbeat_loop": "accent.heart",
        "pulsing_heart_beat": "accent.heart_block", "block.synapse_node.pulse": "world.loop",
        "hive.detail_bubbles": "detail", "hive.detail_creak": "detail", "hive.detail_flow": "detail",
        "hive.detail_membrane": "detail", "hive.detail_scuttle": "detail",
        "hive.block_break": "block.break", "hive.block_place": "block.place", "block.hive_membrane.place": "block.place",
        "block.hive_membrane.step": "block.step", "flesh_block_step": "block.step",
        "combat.flesh_hit": "combat.hit", "combat.flesh_hit_deep": "combat.hit_deep", "combat.block_stab": "combat.stab",
        "combat.armor_deflect": "combat.deflect", "combat.dismember": "combat.dismember", "bone_deflect": "combat.deflect",
        "entity.sinew_shield.block": "combat.deflect",
        "amalgam_roar": "boss.roar", "amalgam_smash": "boss.smash", "hive.amalgam_slam": "boss.smash",
        "hive.amalgam_shuffle": "boss.move", "hive.amalgam_breath": "boss.move", "amalgam_step": "boss.move",
        "flesh_amalgam_hurt": "boss.hurt", "flesh_amalgam_death": "boss.death", "amalgamation_fuse": "boss.fuse",
        "hive.eye_screech": "mob.alert", "hive.alarm": "mob.alert",
        "acid_splash": "burst", "synapse_rupture": "burst", "creeper_rupture": "burst", "pustule_burst": "burst",
        "entity.incubation_cyst.rupture": "burst", "entity.pustule_grenade.impact": "burst",
        "hive.spread": "spread", "synapse_shock": "world.event", "digestor_churn": "world.loop",
        "organic_creak": "world.loop", "entity.incubation_cyst.ambient": "world.loop",
        "entity.dart.hit": "projectile", "entity.pustule_grenade.throw": "projectile",
        "phantom_creeper": "hallucination", "phantom_footsteps": "hallucination", "phantom_whisper": "hallucination",
        "flamethrower_fire": "unused",
        "item.bone_scythe.hit": "item.hit", "item.ossified_scythe.hit": "item.hit",
        "item.bone_scythe.swing": "item.swing", "item.ossified_scythe.swing": "item.swing",
        "item.inoculator.fire": "item.fire", "item.purifier.ignite": "item.use", "block.purifier_lamp.ignite": "item.use",
        "item.purification_vial.break": "item.break", "item.purifier.loop": "item.loop",
    }
    return fixed.get(ev, "other")


for ev in M:
    M[ev]["role"] = role_of(ev)

# ── Цели ───────────────────────────────────────────────────────────────────
# (метрика, уровень на входе тракта, источник). imp = impact-RMS 50 мс, rms = RMS файла, lufs = LUFS-M.
# «W7»…«W12» — контракт волны; «П» — предложение этой калибровки (в волнах уровня не было).
TARGET = {
    "combat.hit": ("imp", -16.2, "W7"),
    "combat.hit_deep": ("imp", -13.0, "W8"),
    "combat.dismember": ("imp", -14.5, "W8"),
    "combat.deflect": ("imp", -16.4, "W10"),
    "combat.stab": ("imp", -17.0, "W10"),
    "mob.attack": ("imp", -17.8, "W7"),
    "mob.hurt": ("imp", -19.7, "W7"),
    "mob.hurt_crit": ("rms", -24.1, "W13: не громче HURT"),
    "mob.death": ("imp", -20.3, "W7"),
    "mob.alert": ("imp", -23.1, "W7"),
    "mob.idle": ("imp", -30.2, "W7"),
    "mob.idle_texture": ("imp", -23.3, "W14: на 5,5 дБ тише атаки"),
    "block.break": ("imp", -17.0, "W9"),
    "block.place": ("imp", -17.4, "W9"),
    "block.step": ("imp", -27.4, "факт SoundType 0,15 (W7 −25,3 недостижимо без кода)"),
    "spread": ("rms", -32.3, "W9: −31,1…−33,5"),
    "burst.detonate": ("imp", -15.5, "W15: −15,0/−16,0 при volume 0,40"),
    "burst": ("imp", -15.5, "П: по аналогии с W15 detonate"),
    "boss.roar": ("imp", -15.2, "W17: volume 0,50"),
    "boss.smash": ("imp", -13.0, "W17: volume 0,60"),
    "boss.hurt": ("imp", -17.7, "W17: volume 0,40"),
    "boss.death": ("imp", -15.8, "W17: volume 0,55"),
    "boss.fuse": ("imp", -17.0, "П: между hurt и smash"),
    "detail": ("rms", -33.2, "W7"),
    "close": ("rms", -30.2, "W7"),
    "bed": ("rms", -40.2, "W7"),
    "accent.pulse": ("rms", -34.3, "W7"),
    "accent.stinger": ("rms", -36.5, "W7"),
    "accent.zone": ("rms", None, "W12: −24,1 / −23,2 / −20,5"),
    "accent.heart": ("imp", -24.0, "П: между ALERT и STEP"),
    "accent.heart_block": ("imp", -18.0, "П: между HURT и BLOCK_BREAK"),
    "projectile": ("imp", -15.3, "П: ваниль entity.arrow.hit"),
    "item.hit": ("imp", -16.2, "П: уровень COMBAT_HIT"),
    "item.swing": ("imp", -20.0, "П: ниже ATTACK, выше ALERT"),
    "item.fire": ("imp", -17.0, "П: уровень ATTACK"),
    "item.use": ("imp", -20.0, "П: уровень HURT"),
    "item.break": ("imp", -12.4, "П: ваниль block.glass.break"),
    "item.loop": ("rms", -30.0, "П: уровень 6 копий 4.11.0 (в Пакете 1 — одна копия)"),
    "world.event": ("imp", -22.0, "П: ниже ALERT"),
    "world.loop": ("rms", -30.0, "П: между DETAILS и IDLE"),
}
ZONE_T = {"hive.zone_stinger_intensify": -24.1, "hive.zone_stinger_release": -23.2, "hive.zone_stinger_deep": -20.5}
# Контракты волн 14–17 заданы предписанным volume, а не уровнем: уровень считается по текущим файлам.
VOL_CONTRACT = {
    "hive.spawn_skeleton_whip": (0.34, "W14"), "hive.spawn_skeleton_blade": (0.36, "W14"),
    "hive.spawn_skeleton_bonecrack": (0.46, "W14"),
    "hive.spawn_creeper_detonate": (0.40, "W15"), "hive.spawn_creeper_crawl": (0.30, "W15"),
    "hive.spawn_creeper_sac": (0.32, "W15"),
    "hive.amalgam_shuffle": (0.35, "W16"), "hive.amalgam_breath": (0.25, "W16"), "hive.amalgam_slam": (0.55, "W16"),
    "amalgam_step": (0.35, "W17"),
}
HALLU_HEARD = -28.0   # слышимая LUFS-M за спиной при hallucination_sound_volume = 0.75
# Очиститель: в 4.11.0 файл 2,9 с перезапускается каждые 0,5 с (6 копий сразу); в Пакете 1
# это одна копия 5-секундного файла с перезапуском каждые 4 с. Число копий берётся из длины
# файла в банке (≥ 4 с → одна копия), если не задано CARNIS_ITEM_LOOP_COPIES.
ITEM_LOOP_COPIES = float(os.environ.get(
    "CARNIS_ITEM_LOOP_COPIES", "1" if mmeter.get("item/purifier_loop.ogg", {}).get("duration_s", 0) >= 4.0 else "6"))

# Заражённые: слышимая LUFS-M (FRONT4) = ванильный аналог, зажатый в коридор роли (p10…p90 ванили)
pairs = {}
_pairs_path = os.path.join(DATA, "infected_pairs.json")
if not os.path.exists(_pairs_path):                       # ручная таблица аналогов лежит в репозитории
    _pairs_path = os.path.join(HERE, "..", "data", "infected_pairs.json")
for mob, role, vev in json.load(open(_pairs_path, encoding="utf-8")):
    pairs[(mob, role)] = vev
pairs.update({
    ("enderman", "ambient"): "entity.enderman.ambient", ("enderman", "attack"): "entity.enderman.scream",
    ("enderman", "hurt"): "entity.enderman.hurt", ("enderman", "death"): "entity.enderman.death",
    ("slime", "attack"): "entity.slime.squish", ("slime", "hurt"): "entity.slime.hurt", ("slime", "death"): "entity.slime.death",
    ("vindicator", "ambient"): "entity.vindicator.ambient", ("vindicator", "hurt"): "entity.vindicator.hurt",
    ("vindicator", "death"): "entity.vindicator.death",
    ("pillager", "ambient"): "entity.pillager.ambient", ("pillager", "hurt"): "entity.pillager.hurt",
    ("pillager", "death"): "entity.pillager.death",
    ("witch", "ambient"): "entity.witch.ambient", ("witch", "attack"): "entity.witch.throw",
    ("witch", "hurt"): "entity.witch.hurt", ("witch", "death"): "entity.witch.death",
    ("evoker", "ambient"): "entity.evoker.ambient", ("evoker", "attack"): "entity.evoker.cast_spell",
    ("evoker", "hurt"): "entity.evoker.hurt", ("evoker", "death"): "entity.evoker.death",
    ("ravager", "ambient"): "entity.ravager.ambient", ("ravager", "attack"): "entity.ravager.attack",
    ("ravager", "hurt"): "entity.ravager.hurt", ("ravager", "death"): "entity.ravager.death",
})
used = {e["event"] for e in calls.values() if e["calls"] and e["event"].startswith("entity.infected_")}
INF_TOL = 3.0


def pct(xs, q):
    xs = sorted(xs)
    return xs[int(round(q * (len(xs) - 1)))]


van_role = {}
for (mob, r), vev in pairs.items():
    if vev in V:
        van_role.setdefault(r, []).append(V[vev]["h"]["lufs"])
CORR = {r: (round(pct(xs, 0.10) * 2) / 2, round(pct(xs, 0.90) * 2) / 2) for r, xs in van_role.items()}
MED = {r: statistics.median(xs) for r, xs in van_role.items()}


def target_of(ev, m):
    role = m["role"]
    met = {"imp": "imp", "rms": "rms", "lufs": "lufs_m"}
    if role.startswith("infected."):
        mob, r = ev[len("entity.infected_"):].rsplit(".", 1)
        vev = pairs.get((mob, r))
        van_h = V[vev]["h"]["lufs"] if vev and vev in V else None
        lo, hi = CORR[r]
        if van_h is not None:
            tgt_h = min(max(van_h, lo), hi)
            src = "ваниль %s %+.1f" % (vev, tgt_h - van_h) if abs(tgt_h - van_h) > 0.05 else "ваниль " + vev
        else:
            tgt_h = MED[r]
            src = "медиана роли (нет аналога)"
        return {"role": role, "metric": "lufs", "unit": "слышно " + m["sit"], "tol": INF_TOL, "why": src,
                "vanilla": vev, "van_heard": van_h, "level": tgt_h, "copies": 1, "used": ev in used}
    if role == "hallucination":
        return {"role": role, "metric": "lufs", "unit": "слышно " + m["sit"], "tol": 1.0, "why": "П: галлюцинация",
                "level": HALLU_HEARD, "copies": 1, "used": True}
    if ev in VOL_CONTRACT:
        v, src = VOL_CONTRACT[ev]
        return {"role": role, "metric": "imp", "unit": "вход тракта", "tol": 1.0, "why": src + ": volume %.2f" % v,
                "level": None, "vol_contract": v, "copies": 1, "used": True}
    if role == "accent.zone":
        return {"role": role, "metric": "rms", "unit": "вход тракта", "tol": 1.0, "why": TARGET[role][2],
                "level": ZONE_T[ev], "copies": 1, "used": True}
    if role not in TARGET:
        return {"role": role, "metric": None, "why": "роль без цели"}
    metric, lvl, why = TARGET[role]
    return {"role": role, "metric": metric, "unit": "вход тракта", "tol": 1.0, "why": why, "level": lvl,
            "copies": ITEM_LOOP_COPIES if role == "item.loop" else 1, "used": True}


def finish(ev, m):
    """Считает пофайловые потребности и сводку события."""
    t = m["t"]
    if t.get("metric") is None:
        return
    key = {"imp": "imp", "rms": "rms", "lufs": "lufs_m"}[t["metric"]]
    extra = 10.0 * math.log10(t.get("copies", 1))
    needs = []
    for x in m["files"]:
        if t.get("vol_contract") is not None:
            need = t["vol_contract"] * m["v_code"]
        elif t["unit"].startswith("слышно"):
            s = SIT[m["sit"]]
            base = x[key] + s["pan"] + (0.0 if s["d"] is None else 20.0 * math.log10(max(1e-9, 1.0 - s["d"] / 16.0)))
            need = 10.0 ** ((t["level"] - base - extra) / 20.0)
        else:
            need = 10.0 ** ((t["level"] - x[key] - extra) / 20.0)
        v = need / m["v_code"]
        x["need"] = need
        x["v_need"] = v
        x["v_new"] = min(max(v, 0.05), 1.0)
        x["file_gain_db"] = max(0.0, db(v))
        x["h_now"] = heard(x[key], x["f"], m["sit"], extra)
        x["h_tgt"] = heard(x[key], need, m["sit"], extra)
        needs.append(need)
    t["need_eff"] = gmean(needs)
    t["v_json"] = t["need_eff"] / m["v_code"]
    t["heard_now"] = heard(m[key], m["f"], m["sit"], extra)
    t["heard_target"] = heard(m[key], t["need_eff"], m["sit"], extra)
    t["delta"] = t["heard_now"] - t["heard_target"]
    t["v_json_now"] = m["v_json"]
    t["file_max_gain_db"] = max(x["file_gain_db"] for x in m["files"])
    if abs(t["delta"]) <= t.get("tol", 1.0):
        t["action"] = "ок"
    elif t["v_json"] > 10.0 ** (0.1 / 20.0):          # больше 1,0 на 0,1 дБ и выше — нужен подъём файла
        if abs(t["delta"]) <= 3.0:
            t["action"] = "принять ≤3 дБ"
        elif t["delta"] < 0 and m["v_code"] < 1.0:
            t["action"] = "код + файл +%.1f дБ" % t["file_max_gain_db"]
        else:
            t["action"] = "файл +%.1f дБ" % t["file_max_gain_db"]
    elif t["v_json"] < 0.05:
        t["action"] = "файл/код"
    else:
        t["action"] = "v_json"


for ev, m in M.items():
    m["t"] = target_of(ev, m)
    finish(ev, m)

# ── Запас под «толпу» и сцены (Пакета 1) ───────────────────────────────────
# p1_headroom.py уменьшает volume части событий в пределах окна Г5, чтобы «толпа» k=2
# и сцены не клиппировали. Итоговые volume лежат в headroom.json (CARNIS_HEADROOM).
G5_TOL = 3.0
HEADROOM = os.environ.get("CARNIS_HEADROOM")
_hr = json.load(open(HEADROOM, encoding="utf-8"))["events"] if HEADROOM else {}


def in_proposal(ev, m):
    """Событие попадает в proposed_volumes.json (и значит, меняется в sounds.json)."""
    t = m["t"]
    return (t.get("metric") is not None and t["action"] != "ок"
            and not (m["role"].startswith("infected.") and not t.get("used")))


for ev, m in M.items():
    t = m["t"]
    if t.get("metric") is None:
        continue
    h = _hr.get(ev)
    if h:
        for x in m["files"]:
            x["v_target"] = x["v_new"]
            x["v_new"] = h["v_final"][x["file"]]
            x["file_gain_db"] = 0.0
        t["headroom_db"] = h["trim_db"]
        t["why"] = t["why"] + "; запас под " + ", ".join(h["why"])
        t["action"] = ("запас −%.1f дБ" % h["trim_db"]) if t["action"] == "ок" else \
            (t["action"] + " + запас −%.1f дБ" % h["trim_db"])
    # итог: что будет в sounds.json (предложение или текущее значение) и насколько это
    # отличается от цели по «слышимому» уровню — в среднем по файлам события
    key = {"imp": "imp", "rms": "rms", "lufs": "lufs_m"}[t["metric"]]
    extra = 10.0 * math.log10(t.get("copies", 1))
    vf = [x["v_new"] if in_proposal(ev, m) else x["v"] for x in m["files"]]
    t["applied"] = in_proposal(ev, m)
    t["v_json_final"] = gmean(vf)
    t["delta_final"] = statistics.mean(heard(x[key], v * m["v_code"], m["sit"], extra) - x["h_tgt"]
                                       for x, v in zip(m["files"], vf))

json.dump({"mod": M, "van": V, "sit": SIT, "corridors": CORR, "medians": MED},
          open(os.path.join(OUT, "heard_all.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ── Компактные таблицы (в репозиторий; heard_all.json — только промежуточный) ──
def _n(x, p=2):
    return "" if x is None or x < -900 else ("%.*f" % (p, x))


def _s(x):
    return "" if x is None else str(x)


with open(os.path.join(OUT, "heard_events.tsv"), "w", encoding="utf-8") as fh:
    fh.write("\t".join(["source", "event", "role", "used", "n_files", "sit", "v_json", "v_code", "v_eff",
                         "lufs_m", "impact", "rms", "dbtp", "dur_s", "heard_lufs", "heard_impact", "heard_rms",
                         "t_metric", "t_level", "t_need_eff", "t_v_json", "t_heard_now", "t_heard_target",
                         "t_delta", "t_delta_final", "t_v_json_final", "t_headroom_db", "t_action", "t_why"]) + "\n")
    for src, table in (("mod", M), ("van", V)):
        for ev, m in table.items():
            t = m.get("t") or {}
            fh.write("\t".join([
                src, ev, m.get("role", "vanilla"), "" if not t else str(bool(t.get("used"))), str(m["n"]), m["sit"],
                _n(m["v_json"]), _n(m["v_code"]), _n(min(m["f"], 1.0), 3),
                _n(m["lufs_m"], 1), _n(m["imp"], 1), _n(m["rms"], 1), _n(m["tp"], 1), _n(m["dur"], 2),
                _n(m["h"]["lufs"], 1), _n(m["h"]["imp"], 1), _n(m["h"]["rms"], 1),
                _s(t.get("metric")), _n(t.get("level"), 1), _n(t.get("need_eff"), 3), _n(t.get("v_json")),
                _n(t.get("heard_now"), 1), _n(t.get("heard_target"), 1), _n(t.get("delta"), 1), _n(t.get("delta_final"), 2), _n(t.get("v_json_final"), 3),
                _n(t.get("headroom_db") or 0.0, 2),
                _s(t.get("action")), _s(t.get("why"))]) + "\n")

with open(os.path.join(OUT, "heard_files.tsv"), "w", encoding="utf-8") as fh:
    fh.write("\t".join(["event", "file", "v", "v_eff", "lufs_m", "impact", "rms", "dbtp", "dur_s",
                         "end_rms", "pitch", "stream", "v_need", "v_new", "file_gain_db", "h_now", "h_tgt"]) + "\n")
    for src, table in (("mod", M),):                 # пофайловые строки нужны только для мода
        for ev, m in table.items():
            for x in m["files"]:
                fh.write("\t".join([
                    ev, x["file"], _n(x["v"]), _n(x["f"], 3), _n(x["lufs_m"], 1), _n(x["imp"], 1),
                    _n(x["rms"], 1), _n(x["tp"], 1), _n(x["dur"], 2), _n(x["end"], 1), _n(x["pitch"]),
                    str(bool(x["stream"])), _n(x.get("v_need")), _n(x.get("v_new")), _n(x.get("file_gain_db"), 1),
                    _n(x.get("h_now"), 1), _n(x.get("h_tgt"), 1)]) + "\n")


# ── Вывод ──────────────────────────────────────────────────────────────────
def fmt(x, w=7, p=1):
    return ("%*.*f" % (w, p, x)) if x is not None and x > -900 else "%*s" % (w, "—")


print("=== 0. Референсные ситуации ===")
for k, s in SIT.items():
    print("  %-7s d=%5.2f az=%5.1f el=%6.1f → панорама %+6.2f дБ (L=%.4f R=%.4f), расстояние %+6.2f дБ" % (
        k, s["d"] or 0.0, s["az"], s["el"], s["pan"], s["l"], s["r"], s["dist"]))
print("  коридоры заражённых (p10…p90 ванили, слышимая LUFS-M):", {k: v for k, v in CORR.items()})
print("  медианы ванили по ролям:", {k: round(v, 1) for k, v in MED.items()})

print("\n=== A. Ключевые слои: файл → слышимое ===")
print("%-18s %-30s %2s %-6s | %5s %5s %5s | %6s %6s %6s %6s | %7s %7s %7s | %6s" % (
    "роль", "событие", "n", "сит.", "v_js", "v_код", "v_эфф", "LUFS-M", "impact", "RMS", "dBTP", "слыш.L", "слыш.I", "слыш.R", "длит"))
for role in sorted({m["role"] for m in M.values()}):
    for ev, m in M.items():
        if m["role"] != role or role.startswith("infected."):
            continue
        print("%-18s %-30s %2d %-6s | %5.2f %5.2f %5.3f | %6.1f %6.1f %6.1f %+6.1f | %7.1f %7.1f %7.1f | %6.2f" % (
            role, ev, m["n"], m["sit"], m["v_json"], m["v_code"], min(m["f"], 1.0), m["lufs_m"], m["imp"], m["rms"], m["tp"],
            m["h"]["lufs"], m["h"]["imp"], m["h"]["rms"], m["dur"]))

print("\n=== B. Цели по ролям → нужный v_json ===")
print("%-18s %-34s %-4s %7s %7s | %6s %6s %6s %6s | %7s %7s %+6s %+6s | %-26s %s" % (
    "роль", "событие", "метр", "файл", "цель", "v_эфф", "v_json", "v_сейч", "v_итог", "слыш.с", "цель.с", "Δ", "Δ итог",
    "действие", "источник"))
rows = sorted(((ev, m, m["t"]) for ev, m in M.items() if m["t"].get("metric") is not None), key=lambda r: (r[2]["role"], r[0]))
for ev, m, t in rows:
    if m["role"].startswith("infected.") and not t.get("used"):
        continue
    key = {"imp": m["imp"], "rms": m["rms"], "lufs": m["lufs_m"]}[t["metric"]]
    lvl = t["level"] if t.get("level") is not None else (key + db(t["need_eff"]))
    print("%-18s %-34s %-4s %7.1f %7.1f | %6.3f %6.2f %6.2f %6.2f | %7.1f %7.1f %+6.1f %+6.1f | %-26s %s" % (
        t["role"], ev, t["metric"], key, lvl, min(t["need_eff"], 9.9), t["v_json"], m["v_json"], t["v_json_final"],
        t["heard_now"], t["heard_target"], t["delta"], t["delta_final"], t["action"], t["why"]))

print("\n=== C. Ванильные якоря (слышимое в своей ситуации) ===")
print("%-36s %2s %-6s | %6s %6s %6s | %7s %7s | %6s" % ("событие", "n", "сит.", "LUFS-M", "impact", "dBTP", "слыш.L", "слыш.I", "длит"))
for ev in ["entity.zombie.ambient", "entity.zombie.hurt", "entity.zombie.death", "entity.skeleton.ambient", "entity.skeleton.hurt",
           "entity.skeleton.death", "entity.creeper.hurt", "entity.creeper.death", "entity.creeper.primed", "entity.spider.ambient",
           "entity.spider.hurt", "entity.spider.death", "entity.enderman.ambient", "entity.enderman.hurt", "entity.enderman.death",
           "entity.enderman.scream", "entity.player.hurt", "entity.player.attack.crit", "entity.player.attack.strong",
           "entity.player.attack.weak", "entity.player.attack.knockback", "entity.generic.explode", "entity.warden.heartbeat",
           "entity.warden.ambient", "entity.warden.roar", "entity.warden.sonic_boom", "entity.warden.step", "entity.ravager.roar",
           "entity.wither.spawn", "entity.ender_dragon.growl", "ambient.cave", "block.conduit.ambient", "ambient.underwater.loop",
           "ambient.underwater.loop.additions", "block.sculk_sensor.clicking", "block.sculk_shrieker.shriek", "block.bell.use",
           "block.slime_block.step", "block.slime_block.break", "block.moss.step", "block.moss.break", "block.mud.step", "block.mud.break",
           "block.wool.step", "block.wool.break", "block.grass.step", "block.grass.break", "block.stone.step", "block.stone.break",
           "block.sculk.step", "block.sculk.break", "block.soul_soil.step", "block.honey_block.step", "block.bone_block.step",
           "block.bone_block.break", "block.gravel.step", "block.gravel.break", "block.sand.step", "block.wood.step", "block.wood.break",
           "block.nether_wart.break", "block.bamboo.step", "block.glass.break", "block.glass.place", "entity.zombie.step",
           "entity.skeleton.step", "entity.spider.step", "entity.iron_golem.step", "entity.item.break", "entity.item.pickup",
           "ui.button.click", "entity.arrow.hit", "entity.arrow.hit_player", "entity.zombie.infect", "block.lever.click",
           "block.end_portal.spawn", "music.creative", "entity.ghast.hurt", "entity.ghast.scream", "entity.wither.ambient",
           "entity.vex.hurt", "entity.guardian.attack", "entity.ravager.ambient", "entity.slime.squish", "entity.slime.death"]:
    if ev not in V:
        continue
    v = V[ev]
    print("%-36s %2d %-6s | %6.1f %6.1f %+6.1f | %7.1f %7.1f | %6.2f" % (
        ev, v["n"], v["sit"], v["lufs_m"], v["imp"], v["tp"], v["h"]["lufs"], v["h"]["imp"], v["dur"]))

print("\nшаги и ломание блоков через SoundType (шаг ×0,15 в FEET; ломание ×1,0 в BLOCK):")
for ev in ["block.slime_block.step", "block.mud.step", "block.gravel.step", "block.honey_block.step", "block.soul_soil.step",
           "block.wood.step", "block.bamboo.step", "block.bone_block.step", "block.wool.step", "block.stone.step",
           "block.dripstone_block.step", "block.moss.step", "block.sculk.step", "block.grass.step"]:
    v = V[ev]
    print("   %-28s шаг: слыш.I %6.1f  слыш.L %6.1f" % (ev, heard(v["imp"], 0.15, "FEET"), heard(v["lufs_m"], 0.15, "FEET")))
for ev in ["block.glass.break", "block.slime_block.break", "block.gravel.break", "block.grass.break", "block.bone_block.break",
           "block.wood.break", "block.stone.break", "block.mud.break", "block.moss.break", "block.sculk.break"]:
    v = V[ev]
    print("   %-28s ломание: слыш.I %6.1f  слыш.L %6.1f" % (ev, heard(v["imp"], 1.0, "BLOCK"), heard(v["lufs_m"], 1.0, "BLOCK")))

print("\n=== D. Заражённые против ванили (слышимая LUFS-M, FRONT4) ===")
D = []
for ev, m in M.items():
    if not ev.startswith("entity.infected_"):
        continue
    t = m["t"]
    if t.get("metric") is None:
        continue
    D.append({"mob": ev[len("entity.infected_"):].rsplit(".", 1)[0], "role": t["role"], "event": ev, "vanilla": t["vanilla"],
              "used": t["used"], "mod": t["heard_now"], "van": t["van_heard"], "target": t["heard_target"],
              "d": (t["heard_now"] - t["van_heard"]) if t["van_heard"] is not None else None,
              "v_json": t["v_json"], "v_now": m["v_json"], "action": t["action"], "delta": t["delta"],
              "files": [{"file": x["file"], "v": x["v"], "v_new": x["v_new"], "file_gain_db": x["file_gain_db"]} for x in m["files"]]})
for r in ("ambient", "hurt", "death", "attack"):
    for flag in (True, False):
        xs = [x["d"] for x in D if x["role"].endswith(r) and x["used"] == flag and x["d"] is not None]
        if xs:
            print("  %-8s %s n=%2d  Δ к ванили: min %+5.1f  медиана %+5.1f  max %+5.1f" % (
                r, "в игре" if flag else "задел ", len(xs), min(xs), statistics.median(xs), max(xs)))
print("  всего событий:", len(D), "| в игре:", sum(x["used"] for x in D), "| с аналогом:", sum(x["van"] is not None for x in D),
      "| сейчас вне ±3 дБ к ванили:", sum(x["d"] is not None and abs(x["d"]) > 3 for x in D),
      "| |Δ к ванили| > 6 дБ:", sum(x["d"] is not None and abs(x["d"]) > 6 for x in D),
      "| сейчас вне допуска к цели:", sum(abs(x["delta"]) > INF_TOL for x in D),
      "| цель требует v_json > 1:", sum(x["v_json"] > 1 for x in D))
print("  в игре, вне допуска:")
for x in D:
    if x["used"] and abs(x["delta"]) > INF_TOL:
        print("     %-40s слышно %6.1f → цель %6.1f (%+5.1f)  v_json %4.2f → %4.2f  %s" % (
            x["event"], x["mod"], x["target"], x["delta"], x["v_now"], x["v_json"], x["action"]))
print("  задел, вне допуска (первые 12):")
for x in [x for x in D if not x["used"] and abs(x["delta"]) > INF_TOL][:12]:
    print("     %-40s слышно %6.1f → цель %6.1f (%+5.1f)  v_json %4.2f → %4.2f  %s" % (
        x["event"], x["mod"], x["target"], x["delta"], x["v_now"], x["v_json"], x["action"]))
json.dump(D, open(os.path.join(OUT, "infected_targets.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("\n=== E. Сводка по ролям ===")
print("%-18s %3s | %7s %7s %7s | %7s %7s | %-22s" % ("роль", "соб", "слыш.min", "медиана", "max", "цель min", "цель max", "v_json нужно (min…max)"))
roles = {}
for ev, m in M.items():
    roles.setdefault(m["role"], []).append(m)
E = {}
for role in sorted(roles):
    ms = roles[role]
    xs = sorted(x["h"]["lufs"] for x in ms)
    tg = [x["t"]["heard_target"] for x in ms if x["t"].get("metric") is not None]
    vj = [x["t"]["v_json"] for x in ms if x["t"].get("metric") is not None]
    E[role] = {"n": len(ms), "heard_min": xs[0], "heard_med": statistics.median(xs), "heard_max": xs[-1],
               "target_min": min(tg) if tg else None, "target_max": max(tg) if tg else None,
               "v_json_min": min(vj) if vj else None, "v_json_max": max(vj) if vj else None}
    print("%-18s %3d | %7.1f %7.1f %7.1f | %7s %7s | %s" % (
        role, len(ms), xs[0], statistics.median(xs), xs[-1], fmt(min(tg) if tg else None), fmt(max(tg) if tg else None),
        ("%.2f…%.2f" % (min(vj), max(vj))) if vj else "—"))
json.dump(E, open(os.path.join(OUT, "roles_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ── F. Копание блока: hit ×0,25, pitch 0,5, каждые 4 тика ──────────────────
print("\n=== F. Копание блока плоти (SoundType.hit = combat.flesh_hit: v 0,25, pitch 0,5, каждые 0,2 с) ===")
hit_files = ev_files(msj, mmeter, MROOT, "combat.flesh_hit", 1.0)
for x in hit_files:
    rms, imp, dur = metrics(os.path.join(MROOT, "sounds", x["file"]), 0.5)
    print("   %-26s pitch 0,5: длит %.2f с, impact %6.1f, RMS %6.1f (pitch 1,0: %.2f с, impact %6.1f)" % (
        x["file"], dur, imp, rms, x["dur"], x["imp"]))

# ── G. Одно событие — разные контексты ─────────────────────────────────────
print("\n=== G. Одно событие — разные контексты (слышимое) ===")
for ev, v, sit, note in [
        ("flesh_block_step", 0.15, "FEET", "игрок на блоке плоти: SoundType ×0,15"),
        ("flesh_block_step", 1.0, "FRONT4", "InfectedSkeletonEntity.java:376 — 1.0F вместо ×0,15"),
        ("heartbeat_loop", 1.0, "NONPOS", "HiveAmbientSoundHandler:366 — forAmbientAddition, 1.0"),
        ("heartbeat_loop", 1.0, "FRONT4", "HeartAmbientTicker:28 — 0,2 + proximity×0,8 (макс. 1,0)"),
        ("heartbeat_loop", 0.75, "BEHIND", "PlayerHallucinationHandler:66 — до 0,75 при config 0,75"),
        ("hive.zone_stinger_deep", 0.65, "NONPOS", "сейчас НЕ играет: клиентский playSound(null, …) немой"),
]:
    m = M[ev]
    print("   %-24s v_код %.2f %-6s: слыш.I %6.1f  слыш.L %6.1f  — %s" % (
        ev, v, sit, heard(m["imp"], v, sit), heard(m["lufs_m"], v, sit), note))

# ── H. Пофайловые рекомендации (предложение, не применено) ─────────────────
print("\n=== H. Пофайловые рекомендации для событий вне допуска ===")
print("%-34s %-44s %6s %6s %6s %8s" % ("событие", "файл", "v_сейч", "v_нов", "файл+дБ", "Δ слыш"))
P = {}
for ev, m, t in rows:
    if not in_proposal(ev, m):
        continue
    P[ev] = {"role": t["role"], "action": t["action"], "why": t["why"], "v_code": m["v_code"],
             "headroom_db": t.get("headroom_db", 0.0),
             "files": [{"file": x["file"], "v_now": x["v"], "v_new": round(x["v_new"], 3),
                        "file_gain_db": round(x["file_gain_db"], 1), "h_now": round(x["h_now"], 1),
                        "h_tgt": round(x["h_tgt"], 1)} for x in m["files"]]}
    for x in m["files"]:
        print("%-34s %-44s %6.2f %6.2f %+7.1f %+8.1f" % (
            ev if x is m["files"][0] else "", x["file"], x["v"], x["v_new"],
            x["file_gain_db"] if x["file_gain_db"] > 0 else 0.0, x["h_now"] - x["h_tgt"]))
json.dump(P, open(os.path.join(OUT, "proposed_volumes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("событий с рекомендацией:", len(P))

# ── Гейт Г5 на итоговом sounds.json ────────────────────────────────────────
_g5 = [(ev, m["t"]) for ev, m in M.items()
       if m["t"].get("metric") is not None and m["t"].get("used") and abs(m["t"]["delta_final"]) > G5_TOL]
print("\n=== Гейт Г5: слышимое против цели после предложения, допуск ±%.1f дБ ===" % G5_TOL)
print("событий в игре с целевым контрактом: %d | вне допуска: %d %s" % (
    sum(1 for m in M.values() if m["t"].get("metric") is not None and m["t"].get("used")), len(_g5),
    [ev for ev, _ in _g5]))
print("запас под толпу/сцены применён к событиям: %d | событий в предложении: %d" % (len(_hr), len(P)))
