#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pack_synaptic_relay_handoff.py — самодостаточный хэндофф Синаптического Ретранслятора.

Собирает папку + zip: geo (1.12.0) + анимации (4) + текстура 64×64 + эмиссив/_glowmask,
превью, README.md, MANIFEST.txt (SHA-256). Раскладка = jar-пути assets/carnis/… (BER block).
Запуск: .venv/bin/python 04-artist/tools/pack_synaptic_relay_handoff.py
"""
from __future__ import annotations
import hashlib, shutil, zipfile
from pathlib import Path

ART = Path(__file__).resolve().parents[1]
DEL = ART / "deliverables"
NAME = "Carnis_SynapticRelay_HANDOFF"
PYL = "synaptic_relay_pylon"

README = """# Carnis · Synaptic Relay Pylon — РЕД.3 «Нейронные песочные часы» (без левитации)

**От:** Carnis Artist · **Кому:** Интегратор · **Ветка:** `arena/cd54bfab-carnis-hub`
Связующий орган между сердцем Улья/мозговым нексусом (низ, корни) и Оком Разума/Всевидящим Оком
(верх, единый приёмный глаз-линза). Форма = **песочные часы** (широкий низ → узкая талия → широкий
верх), БЕЗ временной метафоры (нет циферблата/маятника). 2 блока высотой, footprint 1×1.

## Опора / без левитации (ред.3)
- **Никакая часть не левитирует.** Стены пузырей и талии — СПЛОШНЫЕ ступенчатые (сегменты опираются
  друг на друга, без зазоров) по всем 4 сторонам. Висящих колец нет.
- Глаз-линза сидит на **сплошной костяной крышке** (`cap`), крышка — на венце верхнего пузыря.
- Нервный жгут закреплён **снизу** в мышечном ядре (`muscle_core`, Y5.6) и **сверху** в крышке (Y29.6).
- ПровереноArtist: 0 левитирующих кубов (каждый заземлён или касается соседа).

## Состав (jar-пути, не переименовывать)
- `assets/carnis/geo/block/synaptic_relay_pylon.geo.json` — GeckoLib **1.12.0**, per-face UV,
  **68 кубов** (бюджет 56–72, ×2), **inflate 0.02** на всех, 64×64, base Y=0, высота ~32.9 (2 блока).
- `assets/carnis/animations/block/synaptic_relay_pylon.animation.json` — 4 клипа:
  `idle_active` (loop 2.5s), `deactivate` (one-shot 0.6s, hold), `idle_severed` (loop 3.0s),
  `activate` (one-shot 1.2s → idle_active).
- `assets/carnis/textures/block/synaptic_relay_pylon.png` — диффуз 64×64 (кость/плоть/циан).
- `assets/carnis/textures/block/synaptic_relay_pylon_e.png` — эмиссив (== `_glowmask`).
- `assets/carnis/textures/block/synaptic_relay_pylon_glowmask.png` — маска, **чистый циан #00FFFF**.
- `previews/` — дашборд (8 ракурсов + зум глаза + атлас + глоумаска), полоса анимаций, turntable.gif.
- `MANIFEST.txt` — SHA-256 каждого файла.

## Иерархия костей (механика разрыва связи)
```
root
 ├── base_roots         (диск + когти + корни на земле → к сердцу/нексусу; якорь жгута снизу)
 ├── lower_bulb         (нижний пузырь: сплошные ступенчатые стены + мясистые мембраны)
 ├── waist              (сплошной узкий перешеек + нервные ганглии)
 ├── upper_bulb         (верхний пузырь: сплошные стены кость/хитин)
 │    └── crown_eye     (сплошная крышка cap + ЕДИНЫЙ глаз-линза НА ней → к Оку Разума)
 └── neural_cord_anchor (нервный жгут через талию, закреплён снизу и сверху)
      ├── cord_upper    (верхняя половина жгута → крышка)
      └── cord_lower    (нижняя половина жгута → мышечное ядро)
```

## Палитра / эмиссив (директива, не менять)
- Кость/хитин: ivory `#E8DEC8`, трещины `#4A3C31`. Плоть/мышца: `#8B1C24` / `#4A0E13`.
- Синаптический циан `#00FFFF→#00A8FF` — **только** глаз-линза `crown_eye`, нервный жгут
  (`cord_upper`/`cord_lower`), сигнальные узлы/ганглий. Glowmask = чистый `(0,255,255)`.
- Кость/плоть/хитин в эмиссив НЕ попадают.

## Wiring (твоя Java)
1. Регистрация блока + `BlockEntity` (2 блока высотой: мультиблок/свойства высоты; footprint 1×1).
   GeoBlockEntity-рендерер: geo `geometry.carnis.synaptic_relay_pylon`, текстура
   `textures/block/synaptic_relay_pylon.png`, emissive `_e.png`/`_glowmask.png`.
2. `RenderType` — cutout/alphaTest (альфа бинарна 0/255). Эмиссив — GeckoLib emissive
   (OptionalGlowLayer / RenderType emissive), циан.
3. Анимационный контроллер (state machine):
   - ACTIVE → `idle_active` (loop: дыхание пузырей + пульс глаза + органическое покачивание жгута).
   - Right-Click (разрыв) → `deactivate` (one-shot, **hold_on_last_frame**) → `idle_severed` (loop).
   - Reconnect → `activate` (one-shot) → `idle_active`.
4. **Эмиссив в severed-состоянии ВЫКЛЮЧЕН** (`idle_severed`): отключай emissive-слой/интенсивность
   для состояния SEVERED (геометрия сама по себе не гасит маску). В ACTIVE — включён.
5. Разрыв анимирует `cord_upper` (вверх/скручивается) и `cord_lower` (падает/висит) независимо —
   иерархия уже подготовлена. Жгут НЕ маятник: покачивание органическое (±4°), не ритмичное.

## Приёмка (проверено Artist)
- D5: 0 видимых компланарных пар, 0 мёртвых кубов. UV: 92.7% атласа, 0 пересечений, 0 overflow.
- Текстура: 1037 цветов, топ 2.9%, альфа {0,255}; glowmask чистый циан (512 px).
- **0 левитирующих кубов** (каждый заземлён или касается соседа); глаз на крышке, жгут закреплён.
- `alpha_audit --require-binary`: 3 PNG, 0 нарушений. Контракт-чек: формат/иерархия/бюджет/
  per-face UV/inflate/размер/эмиссив/ключи анимаций — всё пройдено.
- Live-витрина: `04-artist/viewer/entity.html?model=synaptic_relay_pylon` (:8005), 4 клипа.

**Вопросы/блокеры — Директору.** Accept-скрипты Ревизора не редактировать. Текстуры/гео утверждены —
не перерисовывать; твоя зона — регистрация/wiring/контроллер.
"""


def main():
    root = DEL / NAME
    if root.exists():
        shutil.rmtree(root)
    files = [
        (ART / f"models/{PYL}.geo.json", f"assets/carnis/geo/block/{PYL}.geo.json"),
        (ART / f"animations/{PYL}.animation.json", f"assets/carnis/animations/block/{PYL}.animation.json"),
        (ART / f"textures/{PYL}.png", f"assets/carnis/textures/block/{PYL}.png"),
        (ART / f"textures/{PYL}_e.png", f"assets/carnis/textures/block/{PYL}_e.png"),
        (ART / f"textures/{PYL}_glowmask.png", f"assets/carnis/textures/block/{PYL}_glowmask.png"),
        (ART / f"previews/{PYL}_preview.png", "previews/synaptic_relay_pylon_preview.png"),
        (ART / f"previews/{PYL}_anim.png", "previews/synaptic_relay_pylon_anim.png"),
        (ART / f"previews/{PYL}_turntable.gif", "previews/synaptic_relay_pylon_turntable.gif"),
    ]
    man = ["# MANIFEST — Carnis Synaptic Relay Pylon (BlockEntity, GeckoLib 1.12.0)", ""]
    for src, rel in files:
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        man.append(f"{rel}  sha256={hashlib.sha256(dst.read_bytes()).hexdigest()}")
    (root / "MANIFEST.txt").write_text("\n".join(man) + "\n", encoding="utf-8")
    (root / "README.md").write_text(README, encoding="utf-8")
    zpath = DEL / f"{NAME}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob("*")):
            if f.is_file():
                zi = zipfile.ZipInfo(str(f.relative_to(root)), date_time=(1980, 1, 1, 0, 0, 0))
                zi.external_attr = 0o644 << 16
                zi.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(zi, f.read_bytes())
    sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
    print(f"папка: {root}")
    print(f"файлов: {len(files)}  zip: {zpath.name}  байт: {zpath.stat().st_size}")
    print(f"SHA-256: {sha}")
    return sha


if __name__ == "__main__":
    main()
