#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""flesh_veins_iso_preview.py — статичный изометрический рендер «кровавая плоть +
вены заражения» для отчёта/чата (в песочнице нет браузера для WebGL-снимка).

Переиспользует аффинную математику blocks_iso_preview.face/bounds (грань куба =
параллелограмм, обратное аффинное отображение текстуры). Вены — cutout-оверлей,
композится поверх host-текстуры грани (плоть или грунт) до аффинного варпа.

Два листа:
  flesh_veins_iso_showcase.png — 5 рядов × 3 столбца: ряд 0 = чистая плоть v0/v1/v2,
      ряды 1-4 = вены T1..T4 на плоти (все 12 вен + 3 варианта плоти на объёме).
  flesh_veins_iso_diorama.png — пол живой плоти + стена грунта с венами T1→T4,
      заражение ползёт в плоть, угол поглощён (T4). Как скрин Директора.

Запуск: .venv/bin/python 04-artist/tools/flesh_veins_iso_preview.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "tools"))
import blocks_iso_preview as ISO                                   # noqa: E402

SRC = ART / "textures" / "block"
OUT = ART / "previews"
TS = ISO.TS
VSUF = ("", "_v1", "_v2")


def _font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def flesh_tile(v):
    return ISO._norm(Image.open(SRC / f"living_flesh_block{VSUF[v]}.png").convert("RGBA"))


def flesh_glow(v):
    p = SRC / f"living_flesh_block{VSUF[v]}_glowmask.png"
    if not p.exists():
        return Image.new("RGBA", (TS, TS), (0, 0, 0, 0))
    return ISO._norm(Image.open(p).convert("RGBA"))


def vein_tile(tier, v):
    return ISO._norm(Image.open(SRC / f"vein_t{tier}_var{v + 1}.png").convert("RGBA"))


def vein_glow(tier, v):
    p = SRC / f"vein_t{tier}_var{v + 1}_glowmask.png"
    if not p.exists():
        return Image.new("RGBA", (TS, TS), (0, 0, 0, 0))
    return ISO._norm(Image.open(p).convert("RGBA"))


def dirt_tile():
    rng = np.random.default_rng(99173)
    n = rng.normal(0, 17, (TS, TS, 1))
    base = np.array([134, 96, 67])
    a = np.clip(base + n, 0, 255).astype(np.uint8)
    speck = rng.random((TS, TS)) < 0.06
    a[speck] = np.clip(a[speck].astype(int) - 26, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([a, np.full((TS, TS, 1), 255, np.uint8)]), "RGBA")


_DIRT = dirt_tile()


def infected(host, tier, v, glow=None):
    """host-грань + cutout-вены поверх (+ опциональное циан-свечение плоти)."""
    out = host.copy()
    if glow is not None:
        g = glow.copy()
        ga = np.asarray(g).copy()
        ga[:, :, 3] = (ga[:, :, 3].astype(float) * 0.75).astype(np.uint8)
        out.alpha_composite(Image.fromarray(ga, "RGBA"))
    out.alpha_composite(vein_tile(tier, v))
    out.alpha_composite(vein_glow(tier, v))   # циан-синапсы
    return out


def draw_cube(dst, cx, cy, w, h, D, top, side):
    ISO.face(dst, side, (cx - w, cy), (w, h), (0, D), .34)
    ISO.face(dst, side, (cx, cy + h), (w, -h), (0, D), .16)
    ISO.face(dst, top, (cx - w, cy), (w, -h), (w, h), 0.0)


def proj(c, w, ox, oy):
    h, D = w // 2, w
    return ox + (c["x"] - c["y"]) * w, oy + (c["x"] + c["y"]) * h - c["z"] * D


def render_cells(cells, w=34, bg=(18, 12, 14)):
    h, D = w // 2, w
    x0, y0, x1, y1 = ISO.bounds(cells, w)
    pad = 30
    cw, ch = int(x1 - x0) + pad * 2, int(y1 - y0) + pad * 2
    im = Image.new("RGBA", (cw, ch), (*bg, 255))
    ox, oy = pad - x0, pad - y0
    for c in sorted(cells, key=lambda c: c["x"] + c["y"] + c["z"]):
        cx, cy = proj(c, w, ox, oy)
        draw_cube(im, cx, cy, w, h, D, c["top"], c["side"])
    return im, ox, oy, w


def _one_cube(top, side, w=46):
    """Один куб в отдельный тайл (прозрачный фон) — для чистой сетки витрины."""
    im, _, _, _ = render_cells([{"x": 0, "y": 0, "z": 0, "top": top, "side": side}], w=w, bg=(0, 0, 0))
    # render_cells фон непрозрачный; вырезаем по альфе куба (фон чёрный → оставляем как есть)
    return im


def showcase():
    """Чистая сетка 5×3 кубов: ряд 0 = плоть v0/v1/v2; ряды 1-4 = вены T1..T4 на
    грунте (красные вены читаются на коричневом, как стена на скрине Директора)."""
    rows = ["плоть", "T1", "T2", "T3", "T4"]
    cellW, cellH = 170, 176
    left, top = 92, 78
    fT, fL, fS = _font(24), _font(20), _font(14)
    title = "КРОВАВАЯ ПЛОТЬ + ВЕНЫ · варианты на объёме"
    subtitle = "плоть — 3 варианта мяса · T1…T4 — вены на грунте (градация заражения)"
    footer = "Вены — cutout-оверлей; все 12 коннектятся через границы блоков. Свечение нервов циан."
    gridW = left + 3 * cellW + 24
    W = int(max(gridW, fT.getlength(title) + 32, fS.getlength(subtitle) + 32, fS.getlength(footer) + 32))
    H = top + 5 * cellH + 40
    im = Image.new("RGBA", (W, H), (18, 12, 14, 255))
    d = ImageDraw.Draw(im)
    d.text((16, 12), title, fill=(255, 120, 105), font=fT)
    d.text((16, 44), subtitle, fill=(200, 180, 175), font=fS)
    for v in range(3):
        d.text((left + v * cellW + cellW // 2 - 12, top - 26), f"v{v}", fill=(230, 210, 200), font=fL)
    for ri, name in enumerate(rows):
        cy = top + ri * cellH
        d.text((14, cy + cellH // 2 - 12), name, fill=(255, 150, 130) if ri else (230, 210, 200), font=fL)
        for v in range(3):
            if ri == 0:
                t = flesh_tile(v)
                tile = _one_cube(t, t)
            else:
                t = infected(_DIRT, ri, v)
                tile = _one_cube(t, t)
            # вписать тайл в ячейку (центрировать)
            tw, th = tile.size
            scale = min((cellW - 16) / tw, (cellH - 16) / th)
            nw, nh = int(tw * scale), int(th * scale)
            tile = tile.resize((nw, nh), Image.LANCZOS)
            px = left + v * cellW + (cellW - nw) // 2
            py = cy + (cellH - nh) // 2
            im.alpha_composite(tile, (px, py))
    d.text((16, H - 26), footer, fill=(190, 170, 165), font=fS)
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / "flesh_veins_iso_showcase.png"
    im.convert("RGB").save(p)
    return p


def diorama():
    cells = []
    rng = np.random.default_rng(20261128)
    rv = lambda: int(rng.integers(0, 3))
    W, D = 12, 10
    # пол — живая плоть (заражение у стены)
    for z in range(D):
        for x in range(W):
            v = rv()
            t = flesh_tile(v)
            near = z <= 2 and x % 2 == 0
            if near:
                t = infected(t, 3 if z == 1 else 2, rv(), glow=flesh_glow(v))
            cells.append({"x": x, "y": z, "z": 0, "top": t, "side": t})
    # задняя стена (y=0) — грунт с венами T1→T4 по x
    for x in range(W):
        tier = min(4, 1 + x // 3)
        for zz in range(1, 5):
            t = infected(_DIRT, tier, rv())
            cells.append({"x": x, "y": 0, "z": zz, "top": t, "side": t})
    # угол поглощён — колонна плоти T4
    for zz in range(1, 4):
        v = rv(); t = infected(flesh_tile(v), 4, rv(), glow=flesh_glow(v))
        cells.append({"x": W - 1, "y": D - 1, "z": zz, "top": t, "side": t})
    # бугор плоти в центре T3/T4
    for (x, y) in [(5, 5), (6, 5), (5, 6), (6, 6)]:
        v = rv(); t = infected(flesh_tile(v), 3, rv(), glow=flesh_glow(v))
        cells.append({"x": x, "y": y, "z": 1, "top": t, "side": t})
    v = rv(); t = infected(flesh_tile(v), 4, rv(), glow=flesh_glow(v))
    cells.append({"x": 6, "y": 5, "z": 2, "top": t, "side": t})
    im, ox, oy, w = render_cells(cells, w=34)
    fT, fS = _font(26), _font(14)
    title = "ДИОРАМА ЗАРАЖЕНИЯ · плоть + стена вен T1→T4"
    footer = "Стена: грунт с венами T1 (слева) → T4 (справа). Заражение ползёт в плоть; угол и бугор — T4."
    needW = int(max(im.width, fT.getlength(title) + 32, fS.getlength(footer) + 32))
    if needW > im.width:
        wide = Image.new("RGBA", (needW, im.height), (18, 12, 14, 255))
        wide.alpha_composite(im, ((needW - im.width) // 2, 0))
        im = wide
    d = ImageDraw.Draw(im)
    d.text((16, 10), title, fill=(255, 120, 105), font=fT)
    d.text((16, im.height - 26), footer, fill=(190, 170, 165), font=fS)
    p = OUT / "flesh_veins_iso_diorama.png"
    im.convert("RGB").save(p)
    return p


if __name__ == "__main__":
    a = showcase()
    b = diorama()
    print("витрина:", a.name)
    print("диорама:", b.name)