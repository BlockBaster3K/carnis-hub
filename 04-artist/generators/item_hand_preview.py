#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Симулятор посадки предмета в руке: вид от 1-го лица (перспектива, камера смотрит −Z)
и от 3-го лица. Применяет display-трансформ (vanilla ItemTransform: rotate ZYX → scale → translate)
поверх якоря руки. Используется для подбора display-значений (щит/огнемёт/инокулятор).
"""
from __future__ import annotations
import json, sys, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "tools"))
import geo_render as gr

# якоря руки в view-space (блоки): камера в origin, смотрит −Z, +X вправо, +Y вверх
ANCHOR = {
    "firstperson_righthand": np.array([0.56, -0.52, -0.72]),
    "firstperson_lefthand": np.array([-0.56, -0.52, -0.72]),
}
FOV = 70.0


def rot_zyx(rx, ry, rz):
    rx, ry, rz = math.radians(rx), math.radians(ry), math.radians(rz)
    cx, sx = math.cos(rx), math.sin(rx); cy, sy = math.cos(ry), math.sin(ry); cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def fps_render(name, key, canvas=480, anchor=None, fov=FOV, crosshair=True, disp_override=None):
    b, c, _ = gr.load_geo(str(ART / f"models/{name}.geo.json"))
    tex = Image.open(ART / f"textures/{name}.png").convert("RGBA")
    glow = Image.open(ART / f"textures/{name}_glowmask.png").convert("RGBA")
    disp = disp_override or json.loads((ART / f"itemmodels/{name}.json").read_text())["display"][key]
    rx, ry, rz = disp["rotation"]; tx, ty, tz = disp["translation"]
    if "lefthand" in key:                       # vanilla ItemTransform.apply(flag=true) зеркалит явные lefthand-записи
        ry, rz, tx = -ry, -rz, -tx
    R = rot_zyx(rx, ry, rz); S = np.array(disp["scale"]); T = np.array([tx, ty, tz]) / 16.0
    A = ANCHOR[key] if anchor is None else np.array(anchor)
    world = gr.bone_world_matrices(b, gecko=True)
    tarr = np.asarray(tex); garr = np.asarray(glow); tw, th = tex.size
    f = (canvas / 2) / math.tan(math.radians(fov) / 2)
    cx = cy = canvas / 2
    faces = []
    for cube in c:
        M = world[cube["bone"]]
        rects = gr._cube_uv(cube, cube["size"])
        inf = float(cube.get("inflate", 0) or 0)
        io = [cube["origin"][i] - inf for i in range(3)]; isz = [cube["size"][i] + 2 * inf for i in range(3)]
        corners = gr.cube_corners(io, isz)
        for fc in gr.FACES:
            if fc not in rects: continue
            pts = []
            for p in corners[fc]:
                wp = M @ np.array([p[0], p[1], p[2], 1.0])
                g = wp[:3] / 16.0                      # geo units → blocks
                view = A + R @ (S * g) + T             # display transform + hand anchor
                pts.append(view)
            pts = np.array(pts)
            if np.any(pts[:, 2] >= -0.05):             # за камерой / слишком близко — клип
                continue
            n = np.array(gr.NORMALS[fc], float)
            rn = R @ (world[cube["bone"]][:3, :3] @ n)
            center = pts.mean(axis=0)
            if np.dot(rn, -center) <= 0: continue      # backface
            scr = [(cx + f * p[0] / (-p[2]), cy - f * p[1] / (-p[2])) for p in pts]
            depth = float(np.mean(-pts[:, 2]))
            faces.append((depth, scr, rects[fc], fc, rn))
    out = np.zeros((canvas, canvas, 4), np.uint8); out[:, :, :3] = (26, 24, 30); out[:, :, 3] = 255
    faces.sort(key=lambda t: -t[0])                    # дальние сначала
    for depth, scr, (ru, rv, rw, rh), fc, rn in faces:
        if rw <= 0 or rh <= 0: continue
        p0 = np.array(scr[0]); p1 = np.array(scr[1]); p3 = np.array(scr[3])
        mat = np.array([p1 - p0, p3 - p0]).T
        if abs(np.linalg.det(mat)) < 1e-9: continue
        inv = np.linalg.inv(mat)
        xs = [p[0] for p in scr]; ys = [p[1] for p in scr]
        x0 = max(0, int(math.floor(min(xs)))); x1 = min(canvas - 1, int(math.ceil(max(xs))))
        y0 = max(0, int(math.floor(min(ys)))); y1 = min(canvas - 1, int(math.ceil(max(ys))))
        if x1 < x0 or y1 < y0: continue
        light = np.array([0.4, 0.8, 0.45]); light /= np.linalg.norm(light)
        shade = 0.55 + 0.45 * max(0.0, float(np.dot(rn, light)))
        gx = np.arange(x0, x1 + 1) + 0.5; gy = np.arange(y0, y1 + 1) + 0.5
        GX, GY = np.meshgrid(gx, gy)
        dx = GX - p0[0]; dy = GY - p0[1]
        a = inv[0, 0] * dx + inv[0, 1] * dy; bb = inv[1, 0] * dx + inv[1, 1] * dy
        inside = (a >= -1e-6) & (a <= 1 + 1e-6) & (bb >= -1e-6) & (bb <= 1 + 1e-6)
        if not inside.any(): continue
        uu = np.clip((ru + a * rw).astype(int), 0, tw - 1) % tw
        vv = np.clip((rv + bb * rh).astype(int), 0, th - 1) % th
        samp = tarr[vv, uu]; vis = inside & (samp[:, :, 3] > 0)
        if not vis.any(): continue
        rgb = samp[:, :, :3].astype(float) * shade
        gs = garr[vv, uu]; gm = vis & (gs[:, :, 3] > 0)
        if gm.any(): rgb[gm] = np.minimum(255.0, rgb[gm] * 0.3 + gs[gm, :3].astype(float))
        sub = out[y0:y1 + 1, x0:x1 + 1]; sub[vis, :3] = rgb[vis].astype(np.uint8); sub[vis, 3] = 255
    img = Image.fromarray(out, "RGBA").convert("RGB")
    d = ImageDraw.Draw(img)
    for _, scr, _, _, _ in faces:
        d.line(scr + [scr[0]], fill=(10, 8, 10), width=1)
    if crosshair:
        d.line([(cx - 8, cy), (cx + 8, cy)], fill=(255, 255, 255), width=1)
        d.line([(cx, cy - 8), (cx, cy + 8)], fill=(255, 255, 255), width=1)
    return img


def tp_render(name, key, canvas=320, disp_override=None):
    """Внешний вид предмета с применённым display-трансформом (ориентация в 3-м лице)."""
    b, c, _ = gr.load_geo(str(ART / f"models/{name}.geo.json"))
    tex = Image.open(ART / f"textures/{name}.png").convert("RGBA")
    glow = Image.open(ART / f"textures/{name}_glowmask.png").convert("RGBA")
    disp = disp_override or json.loads((ART / f"itemmodels/{name}.json").read_text())["display"][key]
    bb = [dict(x) for x in b]
    for x in bb:
        if x.get("parent") is None: x["pivot"] = [0, 0, 0]
    anim = {"root": {"rotation": disp["rotation"], "position": disp["translation"], "scale": disp["scale"]}}
    return gr.render_model(bb, c, tex, glow, yaw_deg=200, canvas=canvas, px_per_unit=canvas / 30,
                           gecko=True, anim=anim).convert("RGB")


def _T(x, y, z):
    M = np.eye(4); M[:3, 3] = [x, y, z]; return M


def _S(x, y, z):
    M = np.eye(4); M[0, 0] = x; M[1, 1] = y; M[2, 2] = z; return M


def _Rx(d):
    r = math.radians(d); c, s = math.cos(r), math.sin(r)
    M = np.eye(4); M[1, 1] = c; M[1, 2] = -s; M[2, 1] = s; M[2, 2] = c; return M


def _Ry(d):
    r = math.radians(d); c, s = math.cos(r), math.sin(r)
    M = np.eye(4); M[0, 0] = c; M[0, 2] = s; M[2, 0] = -s; M[2, 2] = c; return M


def _Rz(d):
    r = math.radians(d); c, s = math.cos(r), math.sin(r)
    M = np.eye(4); M[0, 0] = c; M[0, 1] = -s; M[1, 0] = s; M[1, 1] = c; return M


def _disp_matrix(disp, left):
    rx, ry, rz = disp["rotation"]; tx, ty, tz = disp["translation"]; sx, sy, sz = disp["scale"]
    if left:
        ry, rz, tx = -ry, -rz, -tx          # vanilla ItemTransform.apply(flag=true)
    return _T(tx / 16, ty / 16, tz / 16) @ (_Rz(rz) @ _Ry(ry) @ _Rx(rx)) @ _S(sx, sy, sz)


# точная vanilla-цепочка 3-го лица (1.20.1): entity→arm→ItemInHandLayer→display→(−0.5+0.5 GeckoLib)
def _tp_chain(key, disp, yaw=180.0):
    left = "lefthand" in key
    M_entity = _Ry(180.0 - yaw) @ _S(-1, -1, 1) @ _S(0.9375, 0.9375, 0.9375) @ _T(0, -1.501, 0)
    piv = (5.0 if left else -5.0, 2.0, 0.0)
    M_arm = _T(piv[0] / 16, piv[1] / 16, piv[2] / 16)
    M_hand = _Rx(-90) @ _Ry(180) @ _T((-1 if left else 1) / 16, 0.125, -0.625)
    return M_entity @ M_arm @ M_hand @ _disp_matrix(disp, left) @ _T(0, 0.01, 0), M_entity


_BODY = [  # (pivot_px, box_origin_px, size_px, color)
    ((0, 0, 0), (-4, -8, -4), (8, 8, 8), (198, 160, 130)),   # head
    ((0, 0, 0), (-4, 0, -2), (8, 12, 4), (60, 130, 140)),     # body (cyan shirt)
    ((-5, 2, 0), (-3, -2, -2), (4, 12, 4), (198, 160, 130)),  # right arm
    ((5, 2, 0), (-1, -2, -2), (4, 12, 4), (198, 160, 130)),   # left arm
    ((-1.9, 12, 0), (-2, 0, -2), (4, 12, 4), (70, 70, 110)),  # right leg
    ((1.9, 12, 0), (-2, 0, -2), (4, 12, 4), (70, 70, 110)),   # left leg
]


def tp_player_render(name, key, canvas=360, cam=(0.0, 1.05, -3.1), target=(0.0, 0.85, 0.0),
                     disp_override=None, yaw=180.0, body=True):
    """3-е лицо с телом игрока: точная vanilla-цепочка. cam смотрит на target."""
    b, c, _ = gr.load_geo(str(ART / f"models/{name}.geo.json"))
    tex = Image.open(ART / f"textures/{name}.png").convert("RGBA")
    glow = Image.open(ART / f"textures/{name}_glowmask.png").convert("RGBA")
    disp = disp_override or json.loads((ART / f"itemmodels/{name}.json").read_text())["display"][key]
    M_item, M_entity = _tp_chain(key, disp, yaw)
    world = gr.bone_world_matrices(b, gecko=True)
    tarr = np.asarray(tex); garr = np.asarray(glow); tw, th = tex.size
    # камера
    C = np.array(cam, float); Tg = np.array(target, float)
    fwd = Tg - C; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    f = (canvas / 2) / math.tan(math.radians(30) / 2)
    cx = cy = canvas / 2

    def proj(p):
        d = p - C; z = float(np.dot(d, fwd))
        if z <= 0.02: return None
        return (cx + f * float(np.dot(d, right)) / z, cy - f * float(np.dot(d, up)) / z, z)

    faces = []
    if body:
        for piv, org, sz, col in _BODY:
            Mb = M_entity @ _T(piv[0] / 16, piv[1] / 16, piv[2] / 16)
            corners = gr.cube_corners(org, sz)
            for fc in gr.FACES:
                pts = [(Mb @ np.array([p[0] / 16, p[1] / 16, p[2] / 16, 1.0]))[:3] for p in corners[fc]]
                n = Mb[:3, :3] @ np.array(gr.NORMALS[fc], float)
                ctr = np.mean(pts, axis=0)
                if np.dot(n, C - ctr) <= 0: continue
                pr = [proj(p) for p in pts]
                if any(x is None for x in pr): continue
                faces.append((np.mean([x[2] for x in pr]), [(x[0], x[1]) for x in pr], None, col, n))
    for cube in c:
        M = M_item @ world[cube["bone"]]
        rects = gr._cube_uv(cube, cube["size"])
        inf = float(cube.get("inflate", 0) or 0)
        io = [cube["origin"][i] - inf for i in range(3)]; isz = [cube["size"][i] + 2 * inf for i in range(3)]
        corners = gr.cube_corners(io, isz)
        for fc in gr.FACES:
            if fc not in rects: continue
            pts = [(M @ np.array([p[0] / 16, p[1] / 16, p[2] / 16, 1.0]))[:3] for p in corners[fc]]
            n = M[:3, :3] @ np.array(gr.NORMALS[fc], float)
            ctr = np.mean(pts, axis=0)
            if np.dot(n, C - ctr) <= 0: continue
            pr = [proj(p) for p in pts]
            if any(x is None for x in pr): continue
            faces.append((np.mean([x[2] for x in pr]), [(x[0], x[1]) for x in pr], rects[fc], None, n))
    out = np.zeros((canvas, canvas, 4), np.uint8); out[:, :, :3] = (26, 24, 30); out[:, :, 3] = 255
    faces.sort(key=lambda t: -t[0])
    light = np.array([0.4, 0.8, 0.45]); light /= np.linalg.norm(light)
    for depth, scr, uv, col, n in faces:
        shade = 0.55 + 0.45 * max(0.0, float(np.dot(n / (np.linalg.norm(n) + 1e-9), light)))
        p0 = np.array(scr[0]); p1 = np.array(scr[1]); p3 = np.array(scr[3])
        mat = np.array([p1 - p0, p3 - p0]).T
        if abs(np.linalg.det(mat)) < 1e-9: continue
        inv = np.linalg.inv(mat)
        xs = [p[0] for p in scr]; ys = [p[1] for p in scr]
        x0 = max(0, int(math.floor(min(xs)))); x1 = min(canvas - 1, int(math.ceil(max(xs))))
        y0 = max(0, int(math.floor(min(ys)))); y1 = min(canvas - 1, int(math.ceil(max(ys))))
        if x1 < x0 or y1 < y0: continue
        gx = np.arange(x0, x1 + 1) + 0.5; gy = np.arange(y0, y1 + 1) + 0.5
        GX, GY = np.meshgrid(gx, gy)
        dx = GX - p0[0]; dy = GY - p0[1]
        a = inv[0, 0] * dx + inv[0, 1] * dy; bb = inv[1, 0] * dx + inv[1, 1] * dy
        inside = (a >= -1e-6) & (a <= 1 + 1e-6) & (bb >= -1e-6) & (bb <= 1 + 1e-6)
        if not inside.any(): continue
        if uv is None:
            rgb = np.tile(np.array(col, float) * shade, (inside.sum(), 1))
            sub = out[y0:y1 + 1, x0:x1 + 1]; sub[inside, :3] = rgb.astype(np.uint8); sub[inside, 3] = 255
        else:
            ru, rv, rw, rh = uv
            if rw <= 0 or rh <= 0: continue
            uu = np.clip((ru + a * rw).astype(int), 0, tw - 1) % tw
            vv = np.clip((rv + bb * rh).astype(int), 0, th - 1) % th
            samp = tarr[vv, uu]; vis = inside & (samp[:, :, 3] > 0)
            if not vis.any(): continue
            rgb = samp[:, :, :3].astype(float) * shade
            gs = garr[vv, uu]; gm = vis & (gs[:, :, 3] > 0)
            if gm.any(): rgb[gm] = np.minimum(255.0, rgb[gm] * 0.3 + gs[gm, :3].astype(float))
            sub = out[y0:y1 + 1, x0:x1 + 1]; sub[vis, :3] = rgb[vis].astype(np.uint8); sub[vis, 3] = 255
    img = Image.fromarray(out, "RGBA").convert("RGB")
    d = ImageDraw.Draw(img)
    for _, scr, _, _, _ in faces:
        d.line(scr + [scr[0]], fill=(10, 8, 10), width=1)
    return img


def coverage(img):
    """доля непустых (не фон) пикселей в центральном квадрате 20% — перекрытие прицела"""
    a = np.asarray(img); h, w = a.shape[:2]
    bg = np.array([26, 24, 30])
    nonbg = np.any(np.abs(a.astype(int) - bg) > 12, axis=2)
    c0 = int(h * 0.4); c1 = int(h * 0.6); d0 = int(w * 0.4); d1 = int(w * 0.6)
    center = nonbg[c0:c1, d0:d1]
    return float(center.mean()), float(nonbg.mean())


if __name__ == "__main__":
    for n in ["purifying_flamethrower", "pneumatic_inoculator"]:
        im = fps_render(n, "firstperson_righthand")
        im.save(f"/tmp/fps_{n}_current.png")
        cc, tot = coverage(im)
        print(f"{n} CURRENT firstperson: center-coverage={cc:.0%} total={tot:.0%}")
