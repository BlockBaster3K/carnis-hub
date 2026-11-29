#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Единый пакет «Вторая волна заражения» — 5 мобов / 10 моделей + MANIFEST.

Layout принятых ZIP 3.9.x…3.11.x: src/main/resources/assets/carnis/{geo,textures,animations}/entity/.
Java-wiring — сторона Интегратора (GeoEntityRenderer + OptionalGlowLayer); Артист Java не правит.
"""
from __future__ import annotations
import sys, zipfile, hashlib
from wave2_lib import ART, REGISTRY
import wave2_vindicator, wave2_pillager, wave2_witch, wave2_evoker, wave2_ravager  # noqa: F401,E402

VER = "3.12.0"
REL = "src/main/resources/assets/carnis/"
ENTITIES = ["vindicator", "pillager", "witch", "evoker", "ravager"]
NAMES = [f"infected_{e}{s}" for e in ENTITIES for s in ("", "_b")]


def build_package():
    zp = ART / f"deliverables/Carnis_{VER}_infection_wave2_roster.zip"
    zp.parent.mkdir(parents=True, exist_ok=True)
    man = ["CARNIS — INFECTION WAVE 2, FULL ROSTER (Director 2026-11-28)",
           "5 hosts / 10 variants. Vanilla skeleton preserved 1:1 (Host Skeleton Rule);",
           "all Carnis structures are additive child bones, inflate 0.02..0.04.",
           "format_version 1.12.0, per-face UV. Animations format_version 1.8.0, 20 fps closed loops.",
           "Emissive TWO-COLOR: nerves/synapses/sensory pits CYAN #00FFFF;",
           "  eyes/pustules/bone edges/active zones R-3 #FF5C39. Alpha strictly 0/255.",
           "Gates per model: geo_pairs_d5 Exit 0, alpha_audit --require-binary Exit 0,",
           "  glow mask subset {R-3, CYAN}, UV no overflow / no overlap.",
           "Java wiring is Integrator-side: GeoEntityRenderer + OptionalGlowLayer, IDENT/keys below.",
           ""]
    for e in ENTITIES:
        for s in ("", "_b"):
            n = f"infected_{e}{s}"
            v = REGISTRY[n]
            keys = list(v["anims"]().keys())
            man.append(f"{n}: «{v['title']}» ({v['role']}) | IDENT {v['ident']}")
            man.append("  keys: " + ", ".join(keys))
            for src, dst in [(f"models/{n}.geo.json", f"geo/entity/{n}.geo.json"),
                             (f"textures/{n}.png", f"textures/entity/{n}.png"),
                             (f"textures/{n}_glowmask.png", f"textures/entity/{n}_glowmask.png"),
                             (f"textures/{n}_e.png", f"textures/entity/{n}_e.png"),
                             (f"animations/{n}.animation.json", f"animations/entity/{n}.animation.json")]:
                z_dst = REL + dst
                man.append("  " + z_dst)
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for e in ENTITIES:
            for s in ("", "_b"):
                n = f"infected_{e}{s}"
                for src, dst in [(f"models/{n}.geo.json", f"geo/entity/{n}.geo.json"),
                                 (f"textures/{n}.png", f"textures/entity/{n}.png"),
                                 (f"textures/{n}_glowmask.png", f"textures/entity/{n}_glowmask.png"),
                                 (f"textures/{n}_e.png", f"textures/entity/{n}_e.png"),
                                 (f"animations/{n}.animation.json", f"animations/entity/{n}.animation.json")]:
                    z.write(ART / src, REL + dst)
        z.writestr("MANIFEST.txt", "\n".join(man))
    sha = hashlib.sha256(zp.read_bytes()).hexdigest()
    print(f"Пакет: {zp} ({zp.stat().st_size} B)\nSHA-256: {sha}")
    return zp


if __name__ == "__main__":
    sys.exit(0 if build_package() else 1)
