#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Software-растеризатор графа сцены Three.js (из hive_render_export.mjs).

Рендерит экспортированные меши (positions/uv/indices + world-матрица) с текстурами
и z-буфером в изометрии — показывает, что РЕАЛЬНО рисует вьюер (геометрия+UV+
текстура), без браузера. Fallback-цвет материала используется, если текстуры нет.
Использование: .venv/bin/python 04-artist/tools/hive_render_check.py <scene.json> <out.png>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[1]
TB = ART / "textures" / "block"
_texcache = {}


def load_tex(name):
    if name not in _texcache:
        p = TB / f"{name}.png"
        _texcache[name] = np.asarray(Image.open(p).convert("RGBA")) if p.exists() else None
    return _texcache[name]


def raster_tri(img, zbuf, scr, uvs, tex, color, opacity):
    x0 = max(0, int(np.floor(scr[:, 0].min()))); x1 = min(img.shape[1] - 1, int(np.ceil(scr[:, 0].max())))
    y0 = max(0, int(np.floor(scr[:, 1].min()))); y1 = min(img.shape[0] - 1, int(np.ceil(scr[:, 1].max())))
    if x1 < x0 or y1 < y0:
        return
    xs = np.arange(x0, x1 + 1) + 0.5; ys = np.arange(y0, y1 + 1) + 0.5
    GX, GY = np.meshgrid(xs, ys)
    p0, p1, p2 = scr
    d = (p1[1] - p2[1]) * (p0[0] - p2[0]) + (p2[0] - p1[0]) * (p0[1] - p2[1])
    if abs(d) < 1e-9:
        return
    w0 = ((p1[1] - p2[1]) * (GX - p2[0]) + (p2[0] - p1[0]) * (GY - p2[1])) / d
    w1 = ((p2[1] - p0[1]) * (GX - p2[0]) + (p0[0] - p2[0]) * (GY - p2[1])) / d
    w2 = 1 - w0 - w1
    inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
    if not inside.any():
        return
    # depth (экранная y-глубина передаётся через scr[:,2] отдельно) — используем z из scr
    zz = w0 * scr[0, 2] + w1 * scr[1, 2] + w2 * scr[2, 2]
    sub_z = zbuf[y0:y1 + 1, x0:x1 + 1]
    closer = inside & (zz > sub_z)
    if not closer.any():
        return
    if tex is not None and uvs is not None:
        uu = w0 * uvs[0, 0] + w1 * uvs[1, 0] + w2 * uvs[2, 0]
        vv = w0 * uvs[0, 1] + w1 * uvs[1, 1] + w2 * uvs[2, 1]
        px = np.clip((uu * tex.shape[1]).astype(int), 0, tex.shape[1] - 1)
        py = np.clip((vv * tex.shape[0]).astype(int), 0, tex.shape[0] - 1)
        samp = tex[py, px]
        rgb = samp[:, :, :3].astype(float)
        alpha = samp[:, :, 3]
        vis = closer & (alpha > 0)
    else:
        rgb = np.broadcast_to(np.array(color, float), (GX.shape[0], GX.shape[1], 3)).copy()
        vis = closer
    sub = img[y0:y1 + 1, x0:x1 + 1]
    sub[vis, :3] = np.clip(rgb[vis], 0, 255).astype(np.uint8)
    sub[vis, 3] = 255
    sub_z[closer] = zz[closer]


def render(scene_json, out, yaw=35, canvas=760, elev=0.5):
    data = json.loads(Path(scene_json).read_text())
    cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    tris = []
    for m in data["meshes"]:
        M = np.array(m["matrix"]).reshape(4, 4, order="F")  # Three.js column-major
        pos = np.array(m["positions"]).reshape(-1, 3)
        world = (M[:3, :3] @ pos.T).T + M[:3, 3]
        uv = np.array(m["uvs"]).reshape(-1, 2) if m["uvs"] else None
        idx = m["indices"]
        tex = load_tex(m["texName"]) if m.get("texName") else None
        col = [(m["color"] >> 16) & 255, (m["color"] >> 8) & 255, m["color"] & 255]
        rx = world[:, 0] * cy + world[:, 2] * sy
        rz = -world[:, 0] * sy + world[:, 2] * cy
        sx = (rx - rz) * 0.866
        syy = (rx + rz) * elev - world[:, 1]
        depth = rx + rz + world[:, 1]
        op = 0.55 if m.get("liquid") else 1.0
        for i in range(0, len(idx), 3):
            a, b, c = idx[i], idx[i + 1], idx[i + 2]
            scr = np.array([[sx[a], syy[a], depth[a]], [sx[b], syy[b], depth[b]], [sx[c], syy[c], depth[c]]])
            uvs = uv[[a, b, c]] if uv is not None else None
            tris.append((scr, uvs, tex, col, op))
    struct_pts = []
    for m in data["meshes"]:
        if not m.get("struct"):
            continue
        M = np.array(m["matrix"]).reshape(4, 4, order="F")  # Three.js column-major
        pos = np.array(m["positions"]).reshape(-1, 3)
        w = (M[:3, :3] @ pos.T).T + M[:3, 3]
        rx = w[:, 0] * cy + w[:, 2] * sy; rz = -w[:, 0] * sy + w[:, 2] * cy
        struct_pts.append(np.column_stack([(rx - rz) * 0.866, (rx + rz) * elev - w[:, 1]]))
    allpts = np.vstack(struct_pts) if struct_pts else np.vstack([t[0][:, :2] for t in tris])
    mn = allpts.min(0); mx = allpts.max(0)
    scale = min(9.0, (canvas - 40) / max(mx[0] - mn[0], mx[1] - mn[1], 1e-6))
    ox = canvas / 2 - (mn[0] + mx[0]) / 2 * scale
    oy = canvas / 2 - (mn[1] + mx[1]) / 2 * scale
    img = np.zeros((canvas, canvas, 4), dtype=np.uint8)
    img[:, :, :3] = (24, 22, 26); img[:, :, 3] = 255
    zbuf = np.full((canvas, canvas), -1e18)
    for scr, uvs, tex, col, op in tris:
        s = scr.copy()
        s[:, 0] = s[:, 0] * scale + ox
        s[:, 1] = s[:, 1] * scale + oy
        raster_tri(img, zbuf, s, uvs, tex, col, op)
    Image.fromarray(img).save(out)
    print(f"software-рендер {data['scene']}: {len(data['meshes'])} мешей, {len(tris)} треуг. -> {out}")


if __name__ == "__main__":
    elev = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
    render(sys.argv[1], sys.argv[2], elev=elev)
