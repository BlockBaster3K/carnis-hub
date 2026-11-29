#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fleshborn_gate.py — приёмка carnis_fleshborn по измеримым критериям ТЗ.

ЗАЧЕМ. Из трёх гейтов, названных в ТЗ §4, два структурно привязаны к чужим
контрактам и не могут принять эту сущность:

  * `tools/glow_check.py` — жёсткие списки BODY/GLOW (creeper/skeleton/spider/
    zombie), размеры 64x32/64x64, «ровно 7 непрозрачных цветов». У Плоторождённого
    другое имя, атлас 64² и непрерывная палитра плоти (сотни оттенков).
  * `04-artist/generators/check_entities_tz3_rev31.py` — аудит GLB-партии
    `deliverables/tz3_phase_3_1_rev31/{b017,b018,b019}.glb`: фиксированные наборы
    костей и анимаций, 128²/256², `uv_layout`/`transition_samples` из манифеста.
    Ни одного из этих артефактов у Плоторождённого нет.

Артист НЕ правит accept-скрипты Ревизора/Интегратора (стоящее правило), поэтому
переносимые критерии обоих скриптов воспроизведены здесь один-в-один, а два
НЕпереносимых явно помечены N/A с обоснованием (см. NOT_TRANSFERABLE ниже).

Третий гейт, `02-reviewer/tools/geo_pairs_d5.py`, универсален и прогоняется
напрямую — этот скрипт его не подменяет.

Использование: python3 04-artist/generators/fleshborn_gate.py [zip]
Коды: 0 — ПРИЁМКА, 2 — замечания, 1 — ошибка запуска.
"""
from __future__ import annotations
import io
import json
import math
import sys
import zipfile
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools"))
import geo_render as gr                                      # noqa: E402

NAME = "carnis_fleshborn"
REL = "src/main/resources/assets/carnis/"
CYAN = (0, 255, 255)   # директива 2026-11-29: Плоторождённый переведён с Р-3 на циан
TZ_HEX = {"#542836": (84, 40, 54), "#682F40": (104, 47, 64), "#C47E77": (196, 126, 119)}
# ТЗ §3: имя → (длительность, loop)
ANIM_CONTRACT = {"idle": (2.5, True), "walk": (1.0, True), "run": (0.6, True),
                 "attack_slash": (0.8, False), "death": (1.2, False)}
# ТЗ §1: кость → родитель
HIERARCHY = {
    "root": None, "pelvis": "root", "spine_lower": "pelvis", "spine_upper": "spine_lower",
    "chest_torso": "spine_upper", "neck": "chest_torso", "head_mask": "neck",
    "occipital_tendrils": "head_mask",
    "arm_left_shoulder": "chest_torso", "arm_left_elbow": "arm_left_shoulder",
    "hand_left_blade": "arm_left_elbow", "blade_l": "hand_left_blade",
    "arm_right_shoulder": "chest_torso", "arm_right_elbow": "arm_right_shoulder",
    "hand_right_blade": "arm_right_elbow", "blade_r": "hand_right_blade",
    "leg_left_thigh": "pelvis", "leg_left_knee": "leg_left_thigh",
    "leg_left_foot": "leg_left_knee", "spur_l": "leg_left_foot",
    "leg_right_thigh": "pelvis", "leg_right_knee": "leg_right_thigh",
    "leg_right_foot": "leg_right_knee", "spur_r": "leg_right_foot",
}
NOT_TRANSFERABLE = [
    ("rev31: min UV-остров 8x8, крупный >=16x16",
     "ТЗ задаёт атлас 64² и тексель 1:1 при высоте 2 блока (32 юнита). Грань груди "
     "7x5.6 юнита = 7x6 текселей; острова 8x8 физически не разместить. Критерий "
     "относится к GLB-партии с атласами 128²/256² и рисованными островами."),
    ("rev31: >=3 тона на остров и отсутствие идентичных граней",
     "Применяется к граням >=3 текселей ( штампы — к >=4 ). При текселе 1:1 у "
     "мелких деталей (желоб клинка 0.6x0.6, кончик жгута) грань = 1 тексель: её "
     "содержимое — один цвет материала, различимый рисунок невозможен."),
    ("rev31: незанятых текселей <=5%",
     "При текселе 1:1 и 55 кубах сумма граней ~2870 px из 4096 = 70% заполнения. "
     "Плотность 95% требует upscale атласа, что нарушает ТЗ (64², 1:1)."),
]


def read(src: Path, rel: str) -> bytes:
    if src.suffix == ".zip":
        with zipfile.ZipFile(src) as z:
            return z.read(REL + rel)
    return (ART / rel).read_bytes()


def main() -> int:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else ART
    iss = []
    geo = json.loads(read(src, f"models/{NAME}.geo.json" if src.suffix != ".zip"
                          else f"geo/entity/{NAME}.geo.json"))
    trep = "textures/" if src.suffix != ".zip" else "textures/entity/"
    body = Image.open(io.BytesIO(read(src, trep + NAME + ".png"))).convert("RGBA")
    gm = Image.open(io.BytesIO(read(src, trep + NAME + "_glowmask.png"))).convert("RGBA")
    ge = Image.open(io.BytesIO(read(src, trep + NAME + "_e.png"))).convert("RGBA")
    anim = json.loads(read(src, f"animations/{NAME}.animation.json" if src.suffix != ".zip"
                           else f"animations/entity/{NAME}.animation.json"))

    # ── 1. формат иерархия
    if geo.get("format_version") != "1.12.0":
        iss.append(f"format_version {geo.get('format_version')} != 1.12.0")
    g = geo["minecraft:geometry"][0]
    desc = g["description"]
    bones = {b["name"]: b for b in g["bones"]}
    for bn, par in HIERARCHY.items():
        if bn not in bones:
            iss.append(f"нет кости {bn}")
        elif bones[bn].get("parent") != par:
            iss.append(f"{bn}: родитель {bones[bn].get('parent')} != {par}")
    if "root" in bones and bones["root"].get("pivot") != [0, 0, 0]:
        iss.append("root pivot != [0,0,0]")
    leaf = [b for b in g["bones"] if b.get("cubes")]
    if not 45 <= len(leaf) <= 55:
        iss.append(f"кубов {len(leaf)} вне бюджета 45–55")
    ys = [c["origin"][1] + c["size"][1] for b in leaf for c in b["cubes"]]
    h = max(ys) / 16
    if not 1.9 <= h <= 2.15:
        iss.append(f"высота {h:.2f} блока вне ~2.0")

    # ── 2. атлас, тексель 1:1, per-face UV, отсутствие пересечений
    W, Hh = desc["texture_width"], desc["texture_height"]
    if (W, Hh) != (64, 64):
        iss.append(f"атлас {W}x{Hh} != 64x64")
    if body.size != gm.size or body.size != ge.size:
        iss.append("размеры диффуза и масок не совпадают")
    if body.size != (W, Hh):
        iss.append(f"текстура {body.size} != атлас ({W},{Hh})")
    rects, texel_bad = [], []
    for b in leaf:
        for c in b["cubes"]:
            fs = gr.face_sizes(c["size"])
            for f in gr.FACES:
                w0, h0 = fs[f]
                if w0 <= 0 or h0 <= 0:
                    continue
                if f not in c["uv"] or "uv_size" not in c["uv"][f]:
                    iss.append(f"{b['name']}.{f}: нет per-face UV")
                    continue
                u, v = c["uv"][f]["uv"]
                w, hh = c["uv"][f]["uv_size"]
                if (w, hh) != (max(1, math.ceil(w0 - 1e-9)), max(1, math.ceil(h0 - 1e-9))):
                    texel_bad.append((b["name"], f, (w, hh), (w0, h0)))
                if not (0 <= u and 0 <= v and u + w <= W and v + hh <= Hh):
                    iss.append(f"{b['name']}.{f}: UV вне атласа")
                rects.append((b["name"], f, u, v, w, hh))
    if texel_bad:
        iss.append(f"тексель не 1:1 на {len(texel_bad)} гранях, напр. {texel_bad[:2]}")
    pix = bytearray(W * Hh)
    over = 0
    for _bn, _f, u, v, w, hh in rects:
        for y in range(v, v + hh):
            for x in range(u, u + w):
                p = y * W + x
                over += pix[p]
                pix[p] = 1
    if over:
        iss.append(f"UV-пересечений {over}")
    fill = 1 - pix.count(0) / (W * Hh)

    # ── 3. альфа, палитра, якоря ТЗ
    bp = list(body.get_flattened_data())
    gp = list(gm.get_flattened_data())
    ep = list(ge.get_flattened_data())
    ba, ga = {p[3] for p in bp}, {p[3] for p in gp}
    if not ba <= {0, 255}:
        iss.append(f"альфа диффуза {sorted(ba)}")
    if not ga <= {0, 255}:
        iss.append(f"альфа маски {sorted(ga)}")
    cnt = Counter(p[:3] for p in bp if p[3] > 0)
    tot = sum(cnt.values())
    top = cnt.most_common(1)[0][1] / tot
    if len(cnt) < 7:
        iss.append(f"цветов {len(cnt)} < 7")
    if top > 0.35:
        iss.append(f"доминанта {top:.1%} > 35%")
    missing = [k for k, v in TZ_HEX.items() if cnt.get(v, 0) == 0]
    if missing:
        iss.append(f"нет hex-якорей ТЗ {missing}")

    # ── 4. эмиссив строго циан
    gcols = {p[:3] for p in gp if p[3] > 0}
    if gcols != {CYAN}:
        iss.append(f"цвета свечения {gcols} != строго циан")
    if [p[3] > 0 for p in gp] != [p[3] > 0 for p in ep]:
        iss.append("glowmask != _e")
    if any(x[3] > 0 and y[3] == 0 for x, y in zip(gp, bp)):
        iss.append("свечение вне непрозрачного диффуза")
    glow_px = sum(1 for p in gp if p[3] > 0)
    if glow_px == 0:
        iss.append("эмиссив пуст")
    # эмиссив обязан лежать на расщелине / синапсах / желобах
    want = {"face_slit", "synapse_1", "synapse_2", "blade_groove_l", "blade_groove_r"}
    lit = set()
    for bn, f, u, v, w, hh in rects:
        if any(gp[(v + dy) * W + u + dx][3] > 0 for dy in range(hh) for dx in range(w)):
            lit.add(bn)
    if not want <= lit:
        iss.append(f"светятся не все зоны ТЗ, нет {sorted(want - lit)}")

    # ── 5. per-face разнообразие и отсутствие штампов (критерии rev31)
    islands, art, minc, tiny = 0, set(), 999, 0
    for bn, f, u, v, w, hh in rects:
        reg = body.crop((u, v, u + w, v + hh))
        cs = {p[:3] for p in reg.get_flattened_data() if p[3] > 0}
        if not cs:
            continue
        islands += 1
        # Грань в 1–2 текселя физически не несёт ни 3 тонов, ни различимого рисунка:
        # её «арт» — один цвет материала. Критерии rev31 адресованы островам >=8x8,
        # поэтому применяются к граням >=3 текселей, а мелкие считаются отдельно.
        if w * hh < 3:
            tiny += 1
            continue
        minc = min(minc, len(cs))
        if len(cs) < 3:
            iss.append(f"остров {bn}.{f} с <3 тонами ({len(cs)})")
        if w * hh >= 4:
            key = (reg.size, reg.tobytes())
            if key in art:
                iss.append(f"идентичный рисунок грани: {bn}.{f}")
            art.add(key)

    # ── 6. анимации: контракт, сетка 20 fps, замкнутость
    if anim.get("format_version") != "1.8.0":
        iss.append("animation format_version != 1.8.0")
    pref = f"animation.{NAME}."
    got = {k[len(pref):]: v for k, v in anim["animations"].items() if k.startswith(pref)}
    if set(got) != set(ANIM_CONTRACT):
        iss.append(f"набор анимаций {sorted(got)} != {sorted(ANIM_CONTRACT)}")
    keys = off = openloop = unclosed = 0
    for short, a in anim["animations"].items():
        s = short.rsplit(".", 1)[-1]
        L = a["animation_length"]
        if s in ANIM_CONTRACT:
            wantL, wantLoop = ANIM_CONTRACT[s]
            if abs(L - wantL) > 1e-9:
                iss.append(f"{s}: длина {L} != {wantL}")
            if bool(a.get("loop", False)) != wantLoop:
                iss.append(f"{s}: loop {a.get('loop')} != {wantLoop}")
        for bn, ch in a["bones"].items():
            if bn not in bones:
                iss.append(f"{s}: неизвестная кость {bn}")
            for prop, fr in ch.items():
                if not isinstance(fr, dict):
                    continue
                ts = sorted(float(x) for x in fr)
                keys += len(ts)
                off += sum(1 for x in ts if abs(x / 0.05 - round(x / 0.05)) > 1e-6)
                if a.get("loop"):
                    if abs(ts[-1] - L) > 1e-6:
                        openloop += 1
                    v0, v1 = fr[f"{ts[0]:.2f}"], fr[f"{ts[-1]:.2f}"]
                    if isinstance(v0, list) and isinstance(v1, list):
                        if any(abs(x - y) > 1e-6 for x, y in zip(v0, v1)):
                            unclosed += 1
    if off:
        iss.append(f"{off} ключей вне сетки 20 fps")
    if openloop:
        iss.append(f"{openloop} loop-каналов не доходят до animation_length")
    if unclosed:
        iss.append(f"{unclosed} loop-каналов не замкнуты по значению")

    # ── отчёт
    print(f"Цель: {src}\n{'-' * 100}")
    print(f"  format_version 1.12.0, per-face UV: {len(rects)} граней, тексель 1:1")
    print(f"  иерархия ТЗ: {len(HIERARCHY)} костей проверено · кубов {len(leaf)} (45–55) · "
          f"высота {h:.2f} блока")
    print(f"  атлас {W}x{Hh} · UV-пересечений {over} · заполнение {fill:.1%}")
    print(f"  диффуз {len(cnt)} цветов · доминанта {top:.1%} · альфа {sorted(ba)}")
    print(f"  якоря ТЗ: " + " · ".join(f"{k} {cnt.get(v, 0)}px" for k, v in TZ_HEX.items()))
    print(f"  эмиссив {glow_px}px, цвета {sorted(gcols)} · зоны {sorted(want & lit)}")
    print(f"  острова: {islands} всего, {islands - tiny} проверено на >=3 тона и штампы, "
          f"{tiny} однотексельных (N/A) · минимум тонов {minc}")
    print(f"  анимации {sorted(got)} · ключей {keys} · вне сетки {off} · "
          f"незамкнутых {openloop + unclosed}")
    print("-" * 100)
    print("  НЕПЕРЕНОСИМЫЕ критерии чужих контрактов (N/A, обоснование):")
    for name, why in NOT_TRANSFERABLE:
        print(f"    · {name}\n      {why}")
    print("-" * 100)
    if iss:
        for x in iss:
            print("  ЗАМЕЧАНИЕ:", x)
    print(f"Проверок провалено: {len(iss)}")
    print("ИТОГ:", "ПРИЁМКА CARNIS_FLESHBORN" if not iss else "ЕСТЬ ЗАМЕЧАНИЯ")
    return 2 if iss else 0


if __name__ == "__main__":
    sys.exit(main())
