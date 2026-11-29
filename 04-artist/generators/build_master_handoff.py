#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сборка единого пакета передачи Интегратору: CARNIS MASTER OVERHAUL, шаги 1–7 + мох + баг-репорт глаза.
Берёт утверждённые пошаговые ZIP, раскладывает файлы под РЕАЛЬНЫЕ jar-имена (сверено по carnis-3.18.0.jar),
переписывает внутренние ссылки статических JSON, кладёт отчёты, строит MANIFEST (SHA256) и общий ZIP.
Содержимое geo/animation/текстур — байт-в-байт из утверждённых артефактов (IDENT/ключи анимаций авторские, см. README §2).
Запуск: .venv/bin/python 04-artist/generators/build_master_handoff.py
"""
from __future__ import annotations
import hashlib, json, shutil, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "04-artist"
DEL = ART / "deliverables"
OUT = DEL / "Carnis_MasterOverhaul_HANDOFF"
ASSETS = OUT / "assets" / "carnis"
P = "src/main/resources/assets/carnis/"

# (zip, префикс-замены имён) — порядок = приоритет (поздние шаги перезаписывают ранние, коллизий нет)
SIMPLE = {
    "Carnis_MasterOverhaul_STEP1.zip": [
        ("geo/entity/biome_heart.geo.json", "geo/block/pulsing_heart.geo.json"),
        ("textures/entity/biome_heart.png", "textures/block/pulsing_heart.png"),
        ("textures/entity/biome_heart_glowmask.png", "textures/block/pulsing_heart_glowmask.png"),
        ("textures/entity/biome_heart_e.png", "textures/block/pulsing_heart_e.png"),
        ("animations/entity/biome_heart.animation.json", "animations/block/pulsing_heart.animation.json"),
        ("geo/entity/nerve_pillar.geo.json", "geo/block/nerve_pillar.geo.json"),
        ("textures/entity/nerve_pillar.png", "textures/block/nerve_pillar.png"),
        ("textures/entity/nerve_pillar_glowmask.png", "textures/block/nerve_pillar_glowmask.png"),
        ("textures/entity/nerve_pillar_e.png", "textures/block/nerve_pillar_e.png"),
        ("animations/entity/nerve_pillar.animation.json", "animations/block/nerve_pillar.animation.json"),
        ("geo/entity/nerve_dome.geo.json", "geo/block/nerve_dome.geo.json"),
        ("textures/entity/nerve_dome.png", "textures/block/nerve_dome.png"),
        ("textures/entity/nerve_dome_glowmask.png", "textures/block/nerve_dome_glowmask.png"),
        ("textures/entity/nerve_dome_e.png", "textures/block/nerve_dome_e.png"),
        ("animations/entity/nerve_dome.animation.json", "animations/block/nerve_dome.animation.json"),
    ],
    "Carnis_MasterOverhaul_STEP2.zip": [
        ("geo/entity/all_seeing_eye.geo.json", "geo/block/all_seeing_eye.geo.json"),
        ("textures/entity/all_seeing_eye.png", "textures/block/all_seeing_eye.png"),
        ("textures/entity/all_seeing_eye_glowmask.png", "textures/block/all_seeing_eye_glowmask.png"),
        ("textures/entity/all_seeing_eye_e.png", "textures/block/all_seeing_eye_e.png"),
        ("animations/entity/all_seeing_eye.animation.json", "animations/block/all_seeing_eye.animation.json"),
        ("geo/entity/watch_needle.geo.json", "geo/block/watch_needle.geo.json"),
        ("textures/entity/watch_needle.png", "textures/block/watch_needle.png"),
        ("textures/entity/watch_needle_glowmask.png", "textures/block/watch_needle_glowmask.png"),
        ("textures/entity/watch_needle_e.png", "textures/block/watch_needle_e.png"),
        ("animations/entity/watch_needle.animation.json", "animations/block/watch_needle.animation.json"),
        ("geo/entity/barbed_whip.geo.json", "geo/block/thorn_whip.geo.json"),
        ("textures/entity/barbed_whip.png", "textures/block/thorn_whip.png"),
        ("textures/entity/barbed_whip_glowmask.png", "textures/block/thorn_whip_glowmask.png"),
        ("textures/entity/barbed_whip_e.png", "textures/block/thorn_whip_e.png"),
        ("animations/entity/barbed_whip.animation.json", "animations/block/thorn_whip.animation.json"),
        ("geo/entity/hive_sentinel.geo.json", "geo/entity/hive_sentinel.geo.json"),
        ("textures/entity/hive_sentinel.png", "textures/entity/hive_sentinel.png"),
        ("textures/entity/hive_sentinel_glowmask.png", "textures/entity/hive_sentinel_glowmask.png"),
        ("textures/entity/hive_sentinel_e.png", "textures/entity/hive_sentinel_e.png"),
        ("animations/entity/hive_sentinel.animation.json", "animations/entity/hive_sentinel.animation.json"),
    ],
    "Carnis_MasterOverhaul_STEP3.zip": [
        ("models/block/tendon_spikes.json", "models/block/sinew_spikes.json"),
        ("models/item/tendon_spikes.json", "models/item/sinew_spikes.json"),
        ("blockstates/tendon_spikes.json", "blockstates/sinew_spikes.json"),
        ("textures/block/tendon_spikes.png", "textures/block/sinew_spikes.png"),
        ("models/block/meat_bulb_floor.json", "models/block/flesh_bulb_floor.json"),
        ("models/block/meat_bulb_ceiling.json", "models/block/flesh_bulb.json"),
        ("models/item/meat_bulb.json", "models/item/flesh_bulb.json"),
        ("blockstates/meat_bulb.json", "blockstates/flesh_bulb.json"),
        ("textures/block/meat_bulb.png", "textures/block/flesh_bulb.png"),
        ("textures/block/meat_bulb_e.png", "textures/block/flesh_bulb_e.png"),
        ("textures/block/meat_bulb_glowmask.png", "textures/block/flesh_bulb_glowmask.png"),
    ],
    "Carnis_MasterOverhaul_STEP4.zip": [
        ("geo/entity/scion_larva.geo.json", "geo/entity/brood_larva.geo.json"),
        ("textures/entity/scion_larva.png", "textures/entity/brood_larva.png"),
        ("textures/entity/scion_larva_glowmask.png", "textures/entity/brood_larva_glowmask.png"),
        ("textures/entity/scion_larva_e.png", "textures/entity/brood_larva_e.png"),
        ("animations/entity/scion_larva.animation.json", "animations/entity/brood_larva.animation.json"),
    ],
    "Carnis_MasterOverhaul_STEP5.zip": [
        ("models/item/tendon_shield.json", "models/item/sinew_shield.json"),
        ("geo/entity/tendon_shield.geo.json", "geo/item/sinew_shield.geo.json"),
        ("textures/entity/tendon_shield.png", "textures/item/sinew_shield_geo.png"),
        ("textures/entity/tendon_shield_glowmask.png", "textures/item/sinew_shield_geo_glowmask.png"),
        ("textures/entity/tendon_shield_e.png", "textures/item/sinew_shield_geo_e.png"),
        ("geo/entity/bone_scythe.geo.json", "geo/item/bone_scythe.geo.json"),
        ("textures/entity/bone_scythe.png", "textures/item/bone_scythe_geo.png"),
        ("textures/entity/bone_scythe_glowmask.png", "textures/item/bone_scythe_geo_glowmask.png"),
        ("textures/entity/bone_scythe_e.png", "textures/item/bone_scythe_geo_e.png"),
        ("geo/entity/ossified_scythe.geo.json", "geo/item/ossified_scythe.geo.json"),
        ("textures/entity/ossified_scythe.png", "textures/item/ossified_scythe_geo.png"),
        ("textures/entity/ossified_scythe_glowmask.png", "textures/item/ossified_scythe_geo_glowmask.png"),
        ("textures/entity/ossified_scythe_e.png", "textures/item/ossified_scythe_geo_e.png"),
    ],
    "Carnis_MasterOverhaul_STEP6.zip": [
        ("geo/item/purifying_flamethrower.geo.json", "geo/item/bio_purifier.geo.json"),
        ("textures/item/purifying_flamethrower.png", "textures/item/bio_purifier.png"),
        ("textures/item/purifying_flamethrower_glowmask.png", "textures/item/bio_purifier_glowmask.png"),
        ("textures/item/purifying_flamethrower_e.png", "textures/item/bio_purifier_e.png"),
        ("models/item/purifying_flamethrower.json", "models/item/bio_purifier.json"),
        ("animations/item/purifying_flamethrower.animation.json", "animations/item/bio_purifier.animation.json"),
        ("geo/item/pneumatic_inoculator.geo.json", "geo/item/pneumatic_inoculator.geo.json"),
        ("textures/item/pneumatic_inoculator.png", "textures/item/pneumatic_inoculator_geo.png"),
        ("textures/item/pneumatic_inoculator_glowmask.png", "textures/item/pneumatic_inoculator_geo_glowmask.png"),
        ("textures/item/pneumatic_inoculator_e.png", "textures/item/pneumatic_inoculator_geo_e.png"),
        ("models/item/pneumatic_inoculator.json", "models/item/pneumatic_inoculator.json"),
        ("animations/item/pneumatic_inoculator.animation.json", "animations/item/pneumatic_inoculator.animation.json"),
        ("textures/block/infected_slime_still.png", "textures/block/tainted_sludge_still.png"),
        ("textures/block/infected_slime_still.png.mcmeta", "textures/block/tainted_sludge_still.png.mcmeta"),
        ("textures/block/infected_slime_flow.png", "textures/block/tainted_sludge_flow.png"),
        ("textures/block/infected_slime_flow.png.mcmeta", "textures/block/tainted_sludge_flow.png.mcmeta"),
        ("textures/item/infected_slime_bucket.png", "textures/item/tainted_sludge_bucket.png"),
        ("models/item/infected_slime_bucket.json", "models/item/tainted_sludge_bucket.json"),
        ("models/block/infected_slime.json", "models/block/tainted_sludge.json"),
        ("blockstates/infected_slime.json", "blockstates/tainted_sludge.json"),
        ("textures/block/gastric_juice_still.png", "textures/block/gastric_acid_still.png"),
        ("textures/block/gastric_juice_still.png.mcmeta", "textures/block/gastric_acid_still.png.mcmeta"),
        ("textures/block/gastric_juice_flow.png", "textures/block/gastric_acid_flow.png"),
        ("textures/block/gastric_juice_flow.png.mcmeta", "textures/block/gastric_acid_flow.png.mcmeta"),
        ("textures/item/gastric_juice_bucket.png", "textures/item/gastric_acid_bucket.png"),
        ("models/item/gastric_juice_bucket.json", "models/item/gastric_acid_bucket.json"),
        ("models/block/gastric_juice.json", "models/block/gastric_acid.json"),
        ("blockstates/gastric_juice.json", "blockstates/gastric_acid.json"),
    ],
    "Carnis_Hotfix_NerveMoss.zip": [
        ("geo/block/nerve_moss.geo.json", "geo/block/neural_moss.geo.json"),
        ("textures/block/nerve_moss.png", "textures/block/neural_moss.png"),
        ("textures/block/nerve_moss_e.png", "textures/block/neural_moss_e.png"),
        ("textures/block/nerve_moss_glowmask.png", "textures/block/neural_moss_glowmask.png"),
    ],
    "Carnis_MasterOverhaul_STEP7.zip": None,  # уже jar-имена, копируется как есть
}

# переписывание внутренних ссылок в статических JSON (старое имя -> новое)
REWRITES = {
    "models/block/sinew_spikes.json": [("carnis:block/tendon_spikes", "carnis:block/sinew_spikes")],
    "models/item/sinew_spikes.json": [("carnis:block/tendon_spikes", "carnis:block/sinew_spikes")],
    "blockstates/sinew_spikes.json": [("carnis:block/tendon_spikes", "carnis:block/sinew_spikes")],
    "models/block/flesh_bulb_floor.json": [("carnis:block/meat_bulb", "carnis:block/flesh_bulb")],
    "models/block/flesh_bulb.json": [("carnis:block/meat_bulb", "carnis:block/flesh_bulb")],
    "models/item/flesh_bulb.json": [("carnis:block/meat_bulb_floor", "carnis:block/flesh_bulb_floor")],
    "models/item/sinew_shield.json": [("carnis:item/tendon_shield", "carnis:item/sinew_shield_geo")],
    "models/item/bio_purifier.json": [("carnis:item/purifying_flamethrower", "carnis:item/bio_purifier")],
    "models/item/pneumatic_inoculator.json": [("carnis:item/pneumatic_inoculator", "carnis:item/pneumatic_inoculator_geo")],
    "models/block/tainted_sludge.json": [("carnis:block/infected_slime_still", "carnis:block/tainted_sludge_still")],
    "blockstates/tainted_sludge.json": [("carnis:block/infected_slime", "carnis:block/tainted_sludge")],
    "models/item/tainted_sludge_bucket.json": [("carnis:item/infected_slime_bucket", "carnis:item/tainted_sludge_bucket")],
    "models/block/gastric_acid.json": [("carnis:block/gastric_juice_still", "carnis:block/gastric_acid_still")],
    "blockstates/gastric_acid.json": [("carnis:block/gastric_juice", "carnis:block/gastric_acid")],
    "models/item/gastric_acid_bucket.json": [("carnis:item/gastric_juice_bucket", "carnis:item/gastric_acid_bucket")],
}

REPORTS = [f"artist_master_overhaul_step{i}.md" for i in range(1, 8)] + [
    "artist_hotfix_nerve_moss.md", "artist_eye_transparency_handoff.md"]


def rewrite_json(data: bytes, pairs) -> bytes:
    s = data.decode("utf-8")
    for a, b in pairs:
        s = s.replace(a, b)
    json.loads(s)  # валидность
    return s.encode("utf-8")


def main():
    if ASSETS.exists():
        shutil.rmtree(OUT / "assets")
    (OUT / "reports").mkdir(parents=True, exist_ok=True)
    sources = {}  # rel -> (step, sha256)
    for zname, mapping in SIMPLE.items():
        zf = zipfile.ZipFile(DEL / zname)
        step = zname.replace("Carnis_MasterOverhaul_", "").replace(".zip", "").replace("Carnis_Hotfix_NerveMoss", "MOSS")
        entries = [n for n in zf.namelist() if n.startswith(P)]
        if mapping is None:
            mapping = [(n[len(P):], n[len(P):]) for n in entries]
        for src, dst in mapping:
            data = zf.read(P + src)
            if dst in REWRITES:
                data = rewrite_json(data, REWRITES[dst])
            # blockstate луковицы: покрытие hanging x pulsing (jar-свойство pulsing сохраняем)
            if dst == "blockstates/flesh_bulb.json":
                data = json.dumps({"variants": {
                    "hanging=true,pulsing=false": {"model": "carnis:block/flesh_bulb"},
                    "hanging=true,pulsing=true": {"model": "carnis:block/flesh_bulb"},
                    "hanging=false,pulsing=false": {"model": "carnis:block/flesh_bulb_floor"},
                    "hanging=false,pulsing=true": {"model": "carnis:block/flesh_bulb_floor"}}}, indent=2).encode()
            target = ASSETS / dst
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            sources[dst] = (step, hashlib.sha256(data).hexdigest())
    for r in REPORTS:
        shutil.copy(ROOT / "00-board" / "reports" / r, OUT / "reports" / r)
    # MANIFEST
    lines = ["CARNIS MASTER OVERHAUL — FULL HANDOFF (steps 1-7 + nerve moss hotfix + hive_eye bug report)",
             "Generated 2026-11-29 by 04-artist/generators/build_master_handoff.py, branch arena/cd54bfab-carnis-hub.",
             "assets/carnis/* -> copy over src/main/resources/assets/carnis/ ; then Java checklist in README.md section 3.",
             "geo/animation contents are byte-identical to approved artist artifacts (author IDENTs/anim keys, see README section 2).",
             ""]
    for rel in sorted(sources):
        step, sha = sources[rel]
        lines.append(f"{sha}  assets/carnis/{rel}  [{step}]")
    for r in REPORTS:
        sha = hashlib.sha256((OUT / "reports" / r).read_bytes()).hexdigest()
        lines.append(f"{sha}  reports/{r}")
    (OUT / "MANIFEST.txt").write_text("\n".join(lines) + "\n")
    # аудит внутренних ссылок carnis: в финальном дереве
    have_tex = {str(p.relative_to(ASSETS))[9:-4] for p in ASSETS.rglob("*.png") if str(p.relative_to(ASSETS)).startswith("textures/")}
    have_mod = {str(p.relative_to(ASSETS))[7:-5] for p in ASSETS.rglob("*.json") if str(p.relative_to(ASSETS)).startswith("models/")}
    bad = []
    for p in list(ASSETS.rglob("*.json")):
        rel = str(p.relative_to(ASSETS))
        if not (rel.startswith("models/") or rel.startswith("blockstates/")):
            continue
        d = json.loads(p.read_text())
        def walk(o, ctx):
            if isinstance(o, dict):
                for k, v in o.items():
                    if isinstance(v, str) and v.startswith("carnis:"):
                        nm = v.split(":", 1)[1]
                        if k in ("model", "parent") and nm not in have_mod:
                            bad.append(f"{rel}: {k} -> {v}")
                        elif ctx == "textures" and nm not in have_tex:
                            bad.append(f"{rel}: {k} -> {v}")
                    else:
                        walk(v, "textures" if k == "textures" else ctx)
            elif isinstance(o, list):
                for v in o:
                    walk(v, ctx)
        walk(d, "")
    assert not bad, f"битые ссылки: {bad}"
    # общий ZIP
    zp = DEL / "Carnis_MasterOverhaul_HANDOFF.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob("*")):
            if p.is_file():
                z.write(p, str(p.relative_to(OUT)))
    n_assets = len(sources)
    print(f"handoff: {n_assets} asset-файлов + {len(REPORTS)} отчётов + README + MANIFEST")
    print(f"аудит ссылок carnis: OK (0 битых)")
    print(f"ZIP: {zp} ({zp.stat().st_size} B)")


if __name__ == "__main__":
    main()
