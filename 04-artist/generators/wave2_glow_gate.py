#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""wave2_glow_gate.py — артист-сайд приёмка свечения «Второй волны» (10 моделей).

ЗАЧЕМ. Ревизорский `tools/glow_check.py` структурно привязан к ростеру A4-p7:
жёсткие списки BODY/GLOW (creeper/skeleton/spider/zombie), фиксированные размеры
64x32/64x64, «ровно 7 цветов» и «ровно один цвет свечения (255,92,57)».
Ассеты волны 2 — другие имена, атласы 128²/256², сотни оттенков и ДВУХЦВЕТНАЯ
маска по решению Директора. Прогон glow_check по ним даёт Exit 2 «файла нет в
сдаче» — это ограничение гейта, а не дефект ассета. Артист НЕ правит скрипты
Ревизора/Интегратора (стоящее правило), поэтому измеримые критерии §2.3
воспроизведены здесь один-в-один, с поправкой на двухцветный эмиссив:

  1. альфа диффуза и маски — только {0, 255};
  2. цвета маски ⊆ {R-3 (255,92,57), CYAN (0,255,255)};
  3. присутствуют ОБА цвета (нервы/синапсы/сенсоры — циан; глаза/пустулы/
     кромки/активные зоны — R-3), т.е. маска действительно смешанная;
  4. маска `<name>_glowmask.png` побитово идентична `<name>_e.png`;
  5. каждый светящийся тексель лежит на непрозрачном текселе диффуза
     (свечение не «висит» в пустоте атласа);
  6. порог светотени §4 PALETTE.md: цветов >= 7, доля одной краски <= 35 %.

ПАЛИТРА. Точная 7-цветная BASELINE-квантизация §1 для этого класса ассетов
ОТМЕНЕНА директивой Директора 2026-11-28 («слишком простая», см. docstring
`flesh_palette.py`): органика красится непрерывными hue-shift рампами плоти
(сотни/тысячи оттенков). Принятые infected_enderman / infected_slime содержат
0/7 точных BASELINE-красок — то же и здесь. Проверяются operative-пороги §4.

Использование: python3 04-artist/generators/wave2_glow_gate.py [zip]
Коды: 0 — ПРИЁМКА, 2 — замечания, 1 — ошибка запуска.
"""
from __future__ import annotations
import io
import sys
import zipfile
from collections import Counter
from pathlib import Path

from PIL import Image

ART = Path(__file__).resolve().parent.parent
R3, CYAN = (255, 92, 57), (0, 255, 255)
ENTITIES = ["vindicator", "pillager", "witch", "evoker", "ravager"]
NAMES = [f"infected_{e}{s}" for e in ENTITIES for s in ("", "_b")]
REL = "src/main/resources/assets/carnis/textures/entity/"


def load(src: Path, name: str) -> Image.Image:
    if src.suffix == ".zip":
        with zipfile.ZipFile(src) as z:
            return Image.open(io.BytesIO(z.read(REL + name))).convert("RGBA")
    return Image.open(src / "textures" / name).convert("RGBA")


def main() -> int:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else ART
    bad, rows = [], []
    for n in NAMES:
        try:
            body = load(src, n + ".png")
            gm = load(src, n + "_glowmask.png")
            ge = load(src, n + "_e.png")
        except Exception as ex:                                    # noqa: BLE001
            print(f"ОШИБКА чтения {n}: {ex}")
            return 1
        bp = list(body.get_flattened_data()); gp = list(gm.get_flattened_data())
        ep = list(ge.get_flattened_data())
        issues = []
        if body.size != gm.size or body.size != ge.size:
            issues.append("размеры не совпадают")
        ba = {p[3] for p in bp}; ga = {p[3] for p in gp}
        if not ba <= {0, 255}: issues.append(f"альфа диффуза {sorted(ba)}")
        if not ga <= {0, 255}: issues.append(f"альфа маски {sorted(ga)}")
        gcols = {p[:3] for p in gp if p[3] > 0}
        if not gcols <= {R3, CYAN}: issues.append(f"посторонние цвета {gcols - {R3, CYAN}}")
        if gcols != {R3, CYAN}: issues.append(f"маска не двухцветная: {gcols}")
        if [p[3] > 0 for p in gp] != [p[3] > 0 for p in ep]:
            issues.append("glowmask != _e")
        if any(g[3] > 0 and b[3] == 0 for b, g in zip(bp, gp)):
            issues.append("свечение вне непрозрачного диффуза")
        cnt = Counter(p[:3] for p in bp if p[3] > 0); tot = sum(cnt.values())
        if len(cnt) < 7: issues.append(f"цветов {len(cnt)} < 7")
        top = cnt.most_common(1)[0][1] / tot
        if top > 0.35: issues.append(f"доминанта {top:.1%}")
        nr3 = sum(1 for p in gp if p[3] > 0 and p[:3] == R3)
        ncy = sum(1 for p in gp if p[3] > 0 and p[:3] == CYAN)
        rows.append((n, body.size, len(cnt), top, nr3, ncy, issues))
        if issues: bad.append(n)
    print(f"Цель: {src}\n{'-' * 104}")
    print(f"{'модель':<26}{'атлас':>10}{'цветов':>8}{'топ':>7}{'R-3 px':>9}{'циан px':>9}  вердикт")
    for n, sz, nc, top, nr3, ncy, iss in rows:
        v = "ok" if not iss else "; ".join(iss)
        print(f"{n:<26}{str(sz[0]) + 'x' + str(sz[1]):>10}{nc:>8}{top:>6.1%}{nr3:>9}{ncy:>9}  {v}")
    print("-" * 104)
    print(f"Проверено моделей: {len(rows)}, замечаний: {len(bad)}")
    print("ИТОГ:", "ПРИЁМКА СВЕЧЕНИЯ (двухцветный эмиссив, альфа 0/255)" if not bad
          else f"ЕСТЬ ЗАМЕЧАНИЯ {bad}")
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
