#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""viewer_manifest.py — реестр моделей для 3D-витрины (04-artist/viewer/).

Сканирует models/ textures/ animations/ и пишет viewer/models.json: имя,
комплектность, метрики геометрии, доминантный цвет свечения, список клипов.
Витрина читает манифест и строит выпадающий список — новая модель попадает
в неё автоматически после пересборки манифеста.

Запуск: .venv/bin/python 04-artist/tools/viewer_manifest.py
"""
from __future__ import annotations
import json
from collections import Counter
from pathlib import Path

from PIL import Image

ART = Path(__file__).resolve().parents[1]
M, T, A = ART / "models", ART / "textures", ART / "animations"
OUT = ART / "viewer" / "models.json"


def glow_info(path: Path):
    """Доминантный цвет и число непрозрачных текселей маски."""
    if not path.exists():
        return None, 0, []
    im = Image.open(path).convert("RGBA")
    c = Counter(p[:3] for p in im.get_flattened_data() if p[3] > 0)
    if not c:
        return None, 0, []
    top = c.most_common(1)[0][0]
    return "#%02X%02X%02X" % top, sum(c.values()), ["#%02X%02X%02X" % k for k, _ in c.most_common(4)]


def main():
    entries = []
    for p in sorted(M.glob("*.geo.json")):
        name = p.name[: -len(".geo.json")]
        doc = json.loads(p.read_text())
        g = doc["minecraft:geometry"][0]
        desc = g["description"]
        bones = g["bones"]
        cubes = [c for b in bones for c in b.get("cubes", [])]
        if not cubes:
            continue
        ys = [c["origin"][1] + c["size"][1] for c in cubes]
        xs = [c["origin"][0] + c["size"][0] for c in cubes] + [c["origin"][0] for c in cubes]
        zs = [c["origin"][2] + c["size"][2] for c in cubes] + [c["origin"][2] for c in cubes]
        box_uv = any(isinstance(c.get("uv"), list) for c in cubes)
        tex = (T / f"{name}.png").exists()
        if not tex:
            continue
        gcol, gpx, gcols = glow_info(T / f"{name}_glowmask.png")
        clips = []
        ap = A / f"{name}.animation.json"
        if ap.exists():
            ad = json.loads(ap.read_text())
            for key, a in ad.get("animations", {}).items():
                clips.append({"key": key, "name": key.rsplit(".", 1)[-1],
                              "length": a.get("animation_length", 0),
                              "loop": bool(a.get("loop", False))})
        entries.append({
            "name": name,
            "cubes": len(cubes), "bones": len(bones),
            "atlas": [desc.get("texture_width", 64), desc.get("texture_height", 64)],
            "height": round(max(ys) / 16, 2),
            "size": [round((max(xs) - min(xs)) / 16, 2), round(max(ys) / 16, 2),
                     round((max(zs) - min(zs)) / 16, 2)],
            "center": [round((min(xs) + max(xs)) / 2, 2), round(max(ys) / 2, 2),
                       round((min(zs) + max(zs)) / 2, 2)],
            "box_uv": box_uv,
            "glow": (T / f"{name}_glowmask.png").exists(),
            "glow_color": gcol, "glow_px": gpx, "glow_colors": gcols,
            "clips": clips,
            "format": doc.get("format_version", "?"),
        })
    # Плоторождённый — первым: это текущая сдача
    entries.sort(key=lambda e: (e["name"] != "carnis_fleshborn", e["name"]))
    OUT.write_text(json.dumps({"models": entries}, ensure_ascii=False, indent=1) + "\n")
    full = sum(1 for e in entries if e["clips"])
    print(f"models.json: {len(entries)} моделей, {full} с анимациями, "
          f"{sum(1 for e in entries if e['box_uv'])} с box-UV")
    print(f"первая: {entries[0]['name']} — {entries[0]['cubes']} кубов, "
          f"{len(entries[0]['clips'])} клипов, свечение {entries[0]['glow_color']}")
    return OUT


if __name__ == "__main__":
    main()
