#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""near_coplanar_audit.py — поиск ПОЧТИ компланарных граней (риск Z-Fighting).

ЗАЧЕМ. geo_pairs_d5.py считает пару компланарной только при |pa-pb| <= 1e-6.
Реальный depth-буфер не различает грани, расходящиеся на тысячные доли единицы
модели: пара проходит Д5 с Exit 0, но в игре мерцает. Этот гейт закрывает зазор
между «математически не совпадает» и «визуально совпадает».

Порог GAP по умолчанию 0.02 единицы модели. Обоснование: при 24-битном
depth-буфере и near=0.05 разрешение на дистанции 30 блоков составляет
~0.0011 блока = ~0.017 единицы модели. Всё, что ближе, визуально совпадает. Пара учитывается, только если проекции граней реально
перекрываются по обеим поперечным осям (иначе мерцать нечему).

Код возврата: 0 — рисков нет, 2 — есть почти компланарные пары.

Запуск:
    .venv/bin/python 04-artist/tools/near_coplanar_audit.py <файл.geo.json> [--gap 0.05]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

EPS = 1e-9


def load(path):
    geo = json.loads(Path(path).read_text(encoding="utf-8"))
    roots = geo.get("minecraft:geometry") or [geo]
    out = []
    for g in roots:
        for b in g.get("bones", []):
            for c in b.get("cubes", []):
                o = [float(v) for v in c["origin"]]
                s = [float(v) for v in c["size"]]
                inf = float(c.get("inflate", 0) or 0)
                out.append(dict(bone=b["name"],
                                lo=[o[k] - inf for k in range(3)],
                                hi=[o[k] + s[k] + inf for k in range(3)]))
    return out


def rect(c, axis):
    o = [a for a in range(3) if a != axis]
    return (c["lo"][o[0]], c["hi"][o[0]]), (c["lo"][o[1]], c["hi"][o[1]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("geo")
    ap.add_argument("--gap", type=float, default=0.02)
    a = ap.parse_args()
    cubes = load(a.geo)
    risks = []
    for i in range(len(cubes)):
        for j in range(i + 1, len(cubes)):
            A, B = cubes[i], cubes[j]
            for axis in range(3):
                for sa in (0, 1):
                    for sb in (0, 1):
                        pa = A["hi"][axis] if sa else A["lo"][axis]
                        pb = B["hi"][axis] if sb else B["lo"][axis]
                        d = abs(pa - pb)
                        if d > a.gap:
                            continue
                        (ua, va), (ub, vb) = rect(A, axis), rect(B, axis)
                        du = min(ua[1], ub[1]) - max(ua[0], ub[0])
                        dv = min(va[1], vb[1]) - max(va[0], vb[0])
                        if du <= EPS or dv <= EPS:
                            continue
                        # грани смотрят в одну сторону? навстречу — не мерцают
                        risks.append((d, du * dv, A["bone"], B["bone"],
                                      "XYZ"[axis], "+-"[sa], "+-"[sb], pa, pb))
    risks.sort(key=lambda r: r[0])
    print(f"файл: {a.geo}")
    print(f"кубов: {len(cubes)} · порог почти-компланарности: {a.gap} ед. модели")
    if not risks:
        print("\nИТОГ: РИСКОВ Z-FIGHTING НЕТ")
        return 0
    print(f"\nпочти компланарных пар: {len(risks)}")
    print("  | зазор | площадь | кость A | кость B | ось | плоскости |")
    for d, area, ba, bb, ax, sa, sb, pa, pb in risks:
        print(f"  | {d:.5f} | {area:8.2f} | {ba} | {bb} | {ax}{sa}/{sb} | {pa:.4f} / {pb:.4f} |")
    print(f"\nИТОГ: РИСК Z-FIGHTING — {len(risks)} пар, минимальный зазор {risks[0][0]:.5f}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
