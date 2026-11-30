#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Диорама применения пакета «Био-архитектура Улья, часть 1».

Единый источник сцен: 5 диорам (общая камера Улья + применение каждой из 4
структур). Сцены рендерятся офлайн (geo_render → PNG для проверки/отчёта) и
сериализуются в payload для живого Three.js-вьюера (viewer/hive.html).

Сцены:
  chamber   — Камера Улья: все 4 структуры в одном пространстве.
  tendrils  — Споровые жгуты: стадии роста с потолка (росток → длинный жгут).
  pylon     — Синаптический шпиль: сеть ретрансляторов высотой 3/4/5 блоков.
  crucible  — Инкубационный котлован: чаши 3x3 и 5x5 с желудочным соком.
  barricade — Реберный бастион: периметр с углом и воротами.

Использование: .venv/bin/python 04-artist/tools/hive_diorama.py
"""
from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "generators"))
import hive_bioarchitecture as H  # noqa: E402

PRE = ART / "previews"; PRE.mkdir(exist_ok=True)
VIEW = ART / "viewer"; VIEW.mkdir(exist_ok=True)
BM = ART / "blockmodels"
TB = H.TB


def bowl(n, ox, oz):
    """Чаша n×n: углы CORNER + борта RIM + дно FLOOR (конвенция §2.3 хэндоффа)."""
    out = []
    cor = {(0, 0): 180, (n - 1, 0): 270, (0, n - 1): 90, (n - 1, n - 1): 0}
    for gx in range(n):
        for gz in range(n):
            x, z = ox + gx * 16, oz + gz * 16
            if (gx, gz) in cor:
                out.append(["crucible_rim_corner", x, 0, z, cor[(gx, gz)]])
            elif gx in (0, n - 1) or gz in (0, n - 1):
                y = 180 if gz == 0 else 0 if gz == n - 1 else 90 if gx == 0 else 270
                out.append(["crucible_rim", x, 0, z, y])
            else:
                out.append(["crucible_floor", x, 0, z, 0])
    return out


def tower(x, z, height):
    """Шпиль высотой height блоков (3..5): base + lower×(h-3) + upper + crown."""
    parts = [["pylon_base", x, 0, z, 0]]
    y = 16
    for _ in range(height - 3):
        parts.append(["pylon_lower", x, y, z, 0]); y += 16
    parts.append(["pylon_upper", x, y, z, 0]); y += 16
    parts.append(["pylon_crown", x, y, z, 0])
    return parts


def strand(x, z, segs, ceiling_y):
    """Жгут из segs сегментов, свисающий с потолка ceiling_y. Последний = tip."""
    parts = []
    y = ceiling_y - 16
    for i in range(segs):
        m = "spore_tendrils_tip" if i == segs - 1 else "spore_tendrils_body"
        parts.append([m, x, y, z, 0]); y -= 16
    return parts


# ============================ ОПРЕДЕЛЕНИЯ СЦЕН ============================
SCENES = {
    "tendrils": {
        "title": "Споровые жгуты · потолок споровой фермы",
        "desc": "Свисающая флора (аналог Weeping Vines): крепится к потолку, растёт вниз. "
                "Слева направо — стадии роста: росток (1 сегмент) → короткий (2) → "
                "средний (3) → длинный жгут (4). Кончик (tip) несёт светящиеся точки спор.",
        "parts": (strand(0, 0, 1, 64) + strand(20, 6, 2, 64)
                  + strand(40, 0, 3, 64) + strand(60, 6, 4, 64)),
        "ceiling": {"tex": "crucible_floor", "from": [-10, 64, -10], "to": [76, 70, 22]},
        "ground": False, "liquid": [],
        "cam": [40, 30, 95, 30, 28, 6],
    },
    "pylon": {
        "title": "Синаптический шпиль · сеть ретрансляторов",
        "desc": "Спиральная колонна из Нервного Мха, высота 3–5 блоков, сужение к небу. "
                "Три шпиля: 3-блочный (base+upper+crown), 4-блочный (+lower), "
                "5-блочный (+lower×2). Синаптическая борозда и узел короны светятся циан.",
        "parts": tower(0, 0, 3) + tower(30, 0, 4) + tower(60, 0, 5),
        "ceiling": None, "ground": True, "liquid": [],
        "cam": [30, 34, 105, 30, 30, 0],
    },
    "crucible": {
        "title": "Инкубационный котлован · чаши вылупления",
        "desc": "Округлый кратер плоти и кости для варки желудочного сока и зарождения "
                "автохтонных мобов. Чаши 3×3 и 5×5: углы (corner) + борта (rim) + "
                "заглубленное дно (floor) с дренажными порами. Внутри — желудочный сок.",
        "parts": bowl(3, 0, 0) + bowl(5, 64, 0),
        "ceiling": None, "ground": True,
        "liquid": [[3, 5, 3, 45, 45], [67, 5, 3, 141, 77]],
        "cam": [55, 40, 120, 55, 6, 38],
    },
    "barricade": {
        "title": "Реберный бастион · оборонительный периметр",
        "desc": "Соединяемая био-ограда (Fence / Iron Bars): серповидные костяные рёбра "
                "24 вокселя (1.5 блока) на эруптивных основаниях плоти. Сухожильные струны "
                "крест-накрест с зазубренными шипами; капли секреции на остриях светятся. "
                "Периметр с углом и проёмом ворот.",
        # Хаотичный периметр (Директор: не упорядоченная ограда): неровные
        # позиции, наклоны рёбер (разный yaw), разрывы и пролом ворот.
        "parts": [
            ["rib_barricade_post", 0, 0, 2, 15], ["rib_barricade_side", 2, 0, 3, 90],
            ["rib_barricade_post", 17, 0, 0, 100], ["rib_barricade_side", 18, 0, 1, 90],
            # пролом ворот (нет side между x~18 и x~40)
            ["rib_barricade_post", 40, 0, -2, 195], ["rib_barricade_side", 41, 0, -1, 90],
            ["rib_barricade_post", 56, 0, 3, 280], ["rib_barricade_side", 57, 0, 5, 160],
            ["rib_barricade_post", 60, 0, 19, 330], ["rib_barricade_side", 59, 0, 21, 0],
            ["rib_barricade_post", 55, 0, 35, 240],
        ],
        "ceiling": None, "ground": True, "liquid": [],
        "cam": [28, 24, 78, 28, 8, 16],
    },
    "chamber": {
        "title": "Камера Улья · все структуры в применении",
        "desc": "Общая диорама: синаптический шпиль-ретранслятор (5 блоков), инкубационный "
                "котлован 3×3 с желудочным соком, реберный бастион охраняет котлован, "
                "споровые жгуты свисают с потолка камеры. Всё свечение — циан #00FFFF.",
        "parts": (tower(-58, -34, 5) + bowl(3, 8, 8)
                  + [["rib_barricade_post", -8, 0, 64, 20], ["rib_barricade_side", -7, 0, 65, 90],
                     ["rib_barricade_post", 9, 0, 63, 110], ["rib_barricade_side", 10, 0, 64, 270],
                     ["rib_barricade_side", 10, 0, 64, 90],
                     ["rib_barricade_post", 25, 0, 65, 200], ["rib_barricade_side", 26, 0, 64, 270],
                     ["rib_barricade_side", 26, 0, 64, 90],
                     ["rib_barricade_post", 41, 0, 63, 290], ["rib_barricade_side", 42, 0, 64, 270]]
                  + strand(12, 12, 3, 96) + strand(34, 20, 2, 96)),
        "ceiling": {"tex": "crucible_floor", "from": [2, 96, 2], "to": [50, 102, 34]},
        "ground": True, "liquid": [[11, 5, 11, 53, 53]],
        "cam": [10, 42, 130, 5, 30, 20],
    },
}
ORDER = ["chamber", "tendrils", "pylon", "crucible", "barricade"]


# ============================ ОФЛАЙН-РЕНДЕР (ПРОВЕРКА) ============================
def render_offline():
    for key in ORDER:
        sc = SCENES[key]
        parts = [(m, H.MODELS[m][0](), x, y, z, ry) for m, x, y, z, ry in sc["parts"]]
        if sc["ceiling"]:
            c = sc["ceiling"]
            slab = [H.el(c["from"], c["to"], "flesh", (0.0, 0.0))]
            parts.append((c["tex"], slab, 0, 0, 0, 0))
        out = PRE / f"diorama_{key}.png"
        im = H.render_scene(parts, out, yaw=35, canvas=720, ppu=5.0, glow_boost=2.0)
        im.convert("RGB").save(out)
        print("офлайн:", out.name)


# ============================ PAYLOAD ДЛЯ ЖИВОГО ВЬЮЕРА ============================
def b64(p):
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


def build_payload():
    models = {}
    tex = {}
    used = sorted({m for sc in SCENES.values() for m, *_ in sc["parts"]})
    # текстуры контекста тоже нужны
    ctx_tex = sorted({sc["ceiling"]["tex"] for sc in SCENES.values() if sc["ceiling"]})
    for m in used:
        d = json.loads((BM / f"{m}.json").read_text())
        models[m] = {"elements": d["elements"]}
    # текстуры грузятся вьюером по URL (../textures/block/), не data-URI
    tex_names = sorted(set(used) | set(ctx_tex))
    payload = {"models": models, "texNames": tex_names, "order": ORDER, "scenes": SCENES}
    (VIEW / "hive_payload.json").write_text(json.dumps(payload, ensure_ascii=False))
    print("payload:", VIEW / "hive_payload.json",
          f"({len(models)} моделей, {len(tex_names)} текстур по URL, {len(SCENES)} сцен)")




# ============================ ОБЩИЙ ДАШБОРД ДИОРАМ ============================
def dashboard():
    from PIL import ImageDraw, ImageFont
    def font(sz, bold=True):
        try:
            return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/"
                                      + ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"), sz)
        except OSError:
            return ImageFont.load_default()
    cell = 600
    keys = ORDER  # chamber, tendrils, pylon, crucible, barricade
    cols, rows = 2, 3
    dash = Image.new("RGB", (cols * cell + 24, rows * cell + 24), (10, 9, 13))
    for i, key in enumerate(keys):
        im = Image.open(PRE / f"diorama_{key}.png").convert("RGB").resize((cell, cell))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, cell, 50], fill=(16, 14, 20))
        title = SCENES[key]["title"].split("·")[0].strip()
        d.text((14, 7), title, font=font(20), fill=(0, 255, 255))
        d.text((14, 31), SCENES[key]["title"].split("·")[1].strip() if "·" in SCENES[key]["title"] else "",
               font=font(12, False), fill=(170, 165, 180))
        gx, gy = i % cols, i // cols
        dash.paste(im, (12 + gx * cell, 12 + gy * cell))
    # 6-я клетка — легенда
    lx, ly = 12 + 1 * cell, 12 + 2 * cell
    d = ImageDraw.Draw(dash)
    d.rectangle([lx, ly, lx + cell, ly + cell], fill=(16, 14, 20))
    d.text((lx + 20, ly + 24), "БИО-АРХИТЕКТУРА УЛЬЯ · Ч.1", font=font(22), fill=(0, 255, 255))
    lines = ["Диорама применения · 4 структуры / 11 моделей", "",
             "1. Камера Улья — все структуры вместе",
             "2. Споровые жгуты — рост с потолка (1→4 сегм.)",
             "3. Синаптический шпиль — сеть 3/4/5 блоков",
             "4. Инкубационный котлован — чаши 3×3 / 5×5",
             "5. Реберный бастион — периметр + ворота", "",
             "Свечение: циан #00FFFF · текстуры 64×64",
             "Формат: Java Block Model (elements)", "",
             "Живая 3D-диорама: порт 8001 (Carnis Hive Diorama)",
             "ЛКМ — вращение · колесо — зум · 1–5 — сцены"]
    for j, ln in enumerate(lines):
        d.text((lx + 20, ly + 70 + j * 30), ln, font=font(15, False), fill=(200, 190, 200))
    out = PRE / "diorama_dashboard.png"
    dash.save(out)
    print("дашборд диорам:", out, dash.size)


if __name__ == "__main__":
    render_offline()
    build_payload()
    dashboard()
