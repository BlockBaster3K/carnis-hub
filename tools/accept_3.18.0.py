#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Приёмка пакета 3.18.0 — MINOR «Свежая кровь» (арт-своп по сдаче Художника).

3.18.0 интегрирует handoff Художника от 2026-11-28
(ветка arena/cd54bfab-carnis-hub, `04-artist/deliverables/HANDOFF_2026-11-28/`,
ZIP `Carnis_HANDOFF_2026-11-28.zip`):

  * 14 моделей (11 entity + 3 block) пересданы; identifier'ы зафиксированы
    Художником по ТЗ (`geometry.carnis.mind_eye`, `geometry.carnis.nerve_moss`);
  * всё свечение — циан (0,255,255,255), директива Директора 2026-11-28
    (нервы/синапсы всегда циан; оранжевый Р-3 запрещён);
  * `flesh_armor` — новый ассет брони игрока (biped-риг, 44 кости/36 кубов),
    подменяет гео предмета Плотевой брони в `FleshboundArmorRenderer`;
  * флора (`neural_moss` = `nerve_moss`, `spore_sprout`) переведена на
    GeckoLib-рендер блок-сущностей (было: ванильные JSON-модели);
    `pustule_cluster` — новый арт (32×32, 8 костей), анимация стадий
    перетокована на новый риг (`pustule_*` вместо `bulge_*`);
  * aliases Художника применены только в путях файлов (байты сдачи целы):
    `mind_eye` → `hive_eye`, `nerve_moss` → `neural_moss`.

Что проверяется дополнительно к базовому гейту 3.8.0 (подмена версии)
и §4-блокам из 3.10.0/3.12.0/3.17.0:

    1б. Своя дельта к ПРИНЯТОМУ 3.17.0 — ровно тот набор изменений/добавлений/
        удалений, что перечислен ниже (включая 4 УДАЛЁННЫХ legacy-ассета
        hive_eye в block-категории).
    1г. Побайтовая сверка 66 файлов сдачи Художника (таблица ARTIST_SHA256,
        скопирована из SHA256SUMS.txt сдачи; mind_eye→hive_eye, nerve_moss→
        neural_moss). `_e.png` обязаны быть байт-идентичны `*_glowmask.png`.
    8.  Версии: gradle.properties == 3.18.0, mods.toml == 3.18.0 (×2),
        README содержит «Что нового в 3.18.0», MANIFEST.txt — заголовок 3.18.0.
    9.  MIN_BONES гейта поднят до 12 (как в 3.12.0+); для существ-«блоков»
        (hive_eye, flesh_armor) порог костей не применяется (реестр §2).
   10.  Нексус: без изменений с 3.17.0 (проверка сохранена; но гео/текстура
        пересданы — KEEP_IDENTICAL для nexus снят, сдача сверяется по SHA256).
   11.  SBL-пилот: без изменений с 3.17.0 (проверка сохранена).
   12.  Биомы: abandoned_caves и festered_caves (проверки сохранены).
   13.  Дерево достижений: без изменений (проверка сохранена).
   14.  Документация: «Что нового в 3.18.0» первым; «статус в 3.18.0».
   15.  Зачахшие пещеры: без изменений (проверки сохранены).
   16.  Переход плоти: без изменений (проверка сохранена).

Смена базиса перекраски (флаг Художника §4):
  * glow_check.py: `--cyan` (GLOW_CYAN в базовый гейт) — свечение (0,255,255);
  * creature_pack_audit.py: `--cyan-mobs` / `--required-anims` — для nexus
    (required == idle,death: он неподвижен) и infected×4 A (циан);
  * accept_3.10.0.py: check_variant_sets(glow=(0,255,255)) — infected `_b`;
  * accept_3.8.0.py: MOBS9 — per-mob cyan для nexus + 4 infected A;
    белый список перекрасок T-3142 (3.7.2, устаревший эталон) ОТКЛЮЧЁН в 3.18.0
    (заменён проверкой 1г по SHA256 сдачи); реестр существ обновлён.
  * creature_registry.md: строки nexus/infected/flora/hive_eye/flesh_armor
    обновлены под rev8 (циан, новые SHA).

Использование:
    python3 tools/accept_3.18.0.py [путь_к_zip] [путь_к_манифесту]

Коды: 0 — ПРИНЯТО, 1 — ЕСТЬ РАСХОЖДЕНИЯ, 2 — ошибка запуска.
"""
import os
import sys
import json
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

VERSION = "3.18.0"

# Дельта 3.18.0 считается от ПРИНЯТОГО 3.17.0.
DELTA_PREV = os.path.join(REPO, "01-coder", "3.17.0",
                          "project-3.17.0-clean.zip")

DELTA_ALLOW = (
    "MANIFEST.txt",
    "README.md",
    "gradle.properties",
    "src/main/java/com/carnis/mod/block/NeuralMossBlock.java",
    "src/main/java/com/carnis/mod/block/SporeSproutBlock.java",
    "src/main/java/com/carnis/mod/block/entity/HiveEyeBlockEntity.java",
    "src/main/java/com/carnis/mod/block/entity/SporeSproutBlockEntity.java",
    "src/main/java/com/carnis/mod/client/ClientModEvents.java",
    "src/main/java/com/carnis/mod/client/model/FleshboundArmorModel.java",
    "src/main/java/com/carnis/mod/client/model/HiveEyeItemModel.java",
    "src/main/java/com/carnis/mod/client/model/HiveEyeModel.java",
    "src/main/java/com/carnis/mod/client/renderer/FleshboundArmorRenderer.java",
    "src/main/java/com/carnis/mod/client/renderer/HiveEyeRenderer.java",
    "src/main/java/com/carnis/mod/init/ModBlockEntities.java",
    "src/main/java/com/carnis/mod/item/HiveEyeItem.java",
    "src/main/resources/META-INF/mods.toml",
    "src/main/resources/assets/carnis/animations/block/pustule_cluster.animation.json",
    "src/main/resources/assets/carnis/animations/entity/cerebral_nexus.animation.json",
    "src/main/resources/assets/carnis/animations/entity/infected_creeper.animation.json",
    "src/main/resources/assets/carnis/animations/entity/infected_creeper_b.animation.json",
    "src/main/resources/assets/carnis/animations/entity/infected_skeleton.animation.json",
    "src/main/resources/assets/carnis/animations/entity/infected_skeleton_b.animation.json",
    "src/main/resources/assets/carnis/animations/entity/infected_spider.animation.json",
    "src/main/resources/assets/carnis/animations/entity/infected_spider_b.animation.json",
    "src/main/resources/assets/carnis/animations/entity/infected_zombie.animation.json",
    "src/main/resources/assets/carnis/animations/entity/infected_zombie_b.animation.json",
    "src/main/resources/assets/carnis/geo/block/pustule_cluster.geo.json",
    "src/main/resources/assets/carnis/geo/entity/cerebral_nexus.geo.json",
    "src/main/resources/assets/carnis/geo/entity/infected_creeper.geo.json",
    "src/main/resources/assets/carnis/geo/entity/infected_creeper_b.geo.json",
    "src/main/resources/assets/carnis/geo/entity/infected_skeleton.geo.json",
    "src/main/resources/assets/carnis/geo/entity/infected_skeleton_b.geo.json",
    "src/main/resources/assets/carnis/geo/entity/infected_spider.geo.json",
    "src/main/resources/assets/carnis/geo/entity/infected_spider_b.geo.json",
    "src/main/resources/assets/carnis/geo/entity/infected_zombie.geo.json",
    "src/main/resources/assets/carnis/geo/entity/infected_zombie_b.geo.json",
    "src/main/resources/assets/carnis/models/block/hive_eye.json",
    "src/main/resources/assets/carnis/models/item/hive_eye.json",
    "src/main/resources/assets/carnis/textures/block/neural_moss.png",
    "src/main/resources/assets/carnis/textures/block/pustule_cluster.png",
    "src/main/resources/assets/carnis/textures/block/pustule_cluster_glowmask.png",
    "src/main/resources/assets/carnis/textures/block/spore_sprout.png",
    "src/main/resources/assets/carnis/textures/entity/cerebral_nexus.png",
    "src/main/resources/assets/carnis/textures/entity/cerebral_nexus_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_creeper.png",
    "src/main/resources/assets/carnis/textures/entity/infected_creeper_b.png",
    "src/main/resources/assets/carnis/textures/entity/infected_creeper_b_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_creeper_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton.png",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton_b.png",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton_b_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_spider.png",
    "src/main/resources/assets/carnis/textures/entity/infected_spider_b.png",
    "src/main/resources/assets/carnis/textures/entity/infected_spider_b_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_spider_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie.png",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie_b.png",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie_b_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie_glowmask.png",
)

# 4 legacy-ассета hive_eye в block-категории: пересданы в entity (handoff
# 2026-11-28, mind_eye → hive_eye); block-версии удалены из пакета.
DELTA_ALLOW_REMOVED = (
    "src/main/resources/assets/carnis/animations/block/hive_eye.animation.json",
    "src/main/resources/assets/carnis/geo/block/hive_eye.geo.json",
    "src/main/resources/assets/carnis/textures/block/hive_eye.png",
    "src/main/resources/assets/carnis/textures/block/hive_eye_glowmask.png",
)


DELTA_ALLOW_ADDED = (
    "src/main/java/com/carnis/mod/block/entity/NeuralMossBlockEntity.java",
    "src/main/java/com/carnis/mod/client/model/NeuralMossModel.java",
    "src/main/java/com/carnis/mod/client/model/SporeSproutModel.java",
    "src/main/java/com/carnis/mod/client/renderer/NeuralMossRenderer.java",
    "src/main/java/com/carnis/mod/client/renderer/SporeSproutRenderer.java",
    "src/main/resources/assets/carnis/animations/block/neural_moss.animation.json",
    "src/main/resources/assets/carnis/animations/block/spore_sprout.animation.json",
    "src/main/resources/assets/carnis/animations/entity/hive_eye.animation.json",
    "src/main/resources/assets/carnis/geo/block/neural_moss.geo.json",
    "src/main/resources/assets/carnis/geo/block/spore_sprout.geo.json",
    "src/main/resources/assets/carnis/geo/entity/flesh_armor.geo.json",
    "src/main/resources/assets/carnis/geo/entity/hive_eye.geo.json",
    "src/main/resources/assets/carnis/textures/block/neural_moss_e.png",
    "src/main/resources/assets/carnis/textures/block/neural_moss_glowmask.png",
    "src/main/resources/assets/carnis/textures/block/pustule_cluster_e.png",
    "src/main/resources/assets/carnis/textures/block/spore_sprout_e.png",
    "src/main/resources/assets/carnis/textures/block/spore_sprout_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/cerebral_nexus_e.png",
    "src/main/resources/assets/carnis/textures/entity/flesh_armor.png",
    "src/main/resources/assets/carnis/textures/entity/flesh_armor_e.png",
    "src/main/resources/assets/carnis/textures/entity/flesh_armor_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/hive_eye.png",
    "src/main/resources/assets/carnis/textures/entity/hive_eye_e.png",
    "src/main/resources/assets/carnis/textures/entity/hive_eye_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_creeper_b_e.png",
    "src/main/resources/assets/carnis/textures/entity/infected_creeper_e.png",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton_b_e.png",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton_e.png",
    "src/main/resources/assets/carnis/textures/entity/infected_spider_b_e.png",
    "src/main/resources/assets/carnis/textures/entity/infected_spider_e.png",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie_b_e.png",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie_e.png",
)


def check_delta_3180(pkg_path):
    import hashlib
    import zipfile as _zip

    print()
    print("1б) Дельта к принятому 3.17.0 — точные множества добавленных, изменённых и удалённых")
    if not os.path.isfile(DELTA_PREV):
        print("  x эталона 3.17.0 нет — сверять не с чем")
        return ["дельта 3.18.0: пакета-эталона нет"]

    def files_of(zpath):
        with _zip.ZipFile(zpath) as z:
            return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}

    try:
        cur = files_of(pkg_path)
        prev = files_of(DELTA_PREV)
    except (OSError, _zip.BadZipFile) as e:
        print("  x не читается: %s" % e)
        return ["дельта 3.18.0: пакет не читается"]

    def sha(b):
        return hashlib.sha256(b).hexdigest()

    added = sorted(set(cur) - set(prev))
    removed = sorted(set(prev) - set(cur))
    changed = sorted(f for f in cur if f in prev and sha(cur[f]) != sha(prev[f]))

    print("  добавлено %d, изменено %d, удалено %d" % (len(added), len(changed), len(removed)))
    problems = []

    def unallowed(names):
        out = []
        for n in names:
            if not any(n == p or n.startswith(p) for p in DELTA_ALLOW_ADDED):
                out.append(n)
        return out

    extra_added = unallowed(added)
    for p in extra_added:
        print("    + неожиданный новый файл: %s" % p)
    if extra_added:
        problems.append("дельта: добавлены неожиданные файлы: %s" % ", ".join(extra_added[:8]))
    unexpected_removed = [p for p in removed if p not in DELTA_ALLOW_REMOVED]
    for p in removed:
        tag = "ожидаемое удаление (арт-своп)" if p in DELTA_ALLOW_REMOVED else "НЕОЖИДАННО"
        print("    - %s (%s)" % (p, tag))
    if unexpected_removed:
        problems.append("дельта: пропали файлы: %s" % ", ".join(unexpected_removed[:8]))

    expected = set(DELTA_ALLOW)
    missing = sorted(expected - set(changed))
    unexpected = sorted(set(changed) - expected)
    for p in missing:
        print("    ~ отсутствует ожидаемое изменение: %s" % p)
    for p in unexpected:
        print("    ~ неожиданное изменение: %s" % p)
    if missing:
        problems.append("дельта: не применены правки: %s" % ", ".join(missing[:8]))
    if unexpected:
        problems.append("дельта: изменены необъявленные файлы: %s" % ", ".join(unexpected[:8]))
    if not problems:
        print("  v дельта: состав соответствует 3.18.0 (60 изменены, 32 добавлены, 4 удалены)")
    return problems


ARTIST_SHA256 = {
    "src/main/resources/assets/carnis/animations/entity/cerebral_nexus.animation.json":
        "f1de4732228f50f322e3b0a3896cd44754680de27cd416fdcd58854aad572b08",
    "src/main/resources/assets/carnis/animations/entity/hive_eye.animation.json":
        "3dfcaeac7066ea1ec4b5ff318166b84ffef4dbca5723577b972359dd131da140",
    "src/main/resources/assets/carnis/animations/entity/infected_creeper.animation.json":
        "373c9fc170ccfd40d7dbc31ea4c80ff09daeea313b42aa52dd71844e40824fdc",
    "src/main/resources/assets/carnis/animations/entity/infected_creeper_b.animation.json":
        "86f1582a6300c3ba8869fde2ad9c241b79085e00a4476fdce410868cc15a4787",
    "src/main/resources/assets/carnis/animations/entity/infected_skeleton.animation.json":
        "970d7a5571472c243e702d5763d26cd8c3d009f96b31f18c5c19edc86dffbba5",
    "src/main/resources/assets/carnis/animations/entity/infected_skeleton_b.animation.json":
        "5ca6ceba1abb3732cfcead3a5987d424d85f93a5cf61c96535f6e0a3f2a06c93",
    "src/main/resources/assets/carnis/animations/entity/infected_spider.animation.json":
        "2c0ee104d5869c229cfa667872feb04c78474edbae165c75ac92756442f863f1",
    "src/main/resources/assets/carnis/animations/entity/infected_spider_b.animation.json":
        "2e09e1d3c920a23cec3d6e52a5e2ac491776312f459f79aa5933c5b2c247d111",
    "src/main/resources/assets/carnis/animations/entity/infected_zombie.animation.json":
        "8244b32146aa507c0dd078786f31206ac68f424a14f4e1198dba21e735e6244d",
    "src/main/resources/assets/carnis/animations/entity/infected_zombie_b.animation.json":
        "3dc63ae3c490d8afab5cdf56f5a24d5dd9a3aa1297eabe173ef45c0407080307",
    "src/main/resources/assets/carnis/geo/block/neural_moss.geo.json":
        "f90f09fb004a7447810bfb9f9c608a9727c22b71fa39006d39dfed3fa7145838",
    "src/main/resources/assets/carnis/geo/block/pustule_cluster.geo.json":
        "5d4f6b412f8beaef5fa1f69b727d2a3821d13afd2253b8453633532b68320d6e",
    "src/main/resources/assets/carnis/geo/block/spore_sprout.geo.json":
        "f878f8b9d2ac260c0ffae0dd05bbf753488a2a172d88c3e30abfecd25f5db923",
    "src/main/resources/assets/carnis/geo/entity/cerebral_nexus.geo.json":
        "372a6b0a8ecfd455a9d79a909b34e97c1c12415f81b2a06630d6ceaba2a22b8c",
    # ПОСТ-ФИКС 2026-11-29 (crash на запуске, GeckoLib 4.8.4): у 8 корневых
    # костей Художник выгрузил явный "parent": null — GeckoLib падает на
    # «Expected parent to be a string, was null». Убраны ровно эти 8 строк;
    # кости/кубы/pivot не менялись, файл ≡ сдаче минус 8 null.
    # Исходный SHA сдачи: 3892c7638d5f42174c49354208f5279bac608639eeebb08b064de5bba9e150f8
    "src/main/resources/assets/carnis/geo/entity/flesh_armor.geo.json":
        "109283b4575889a2e984a9b8711b17912a54b05741610205e99b8ac22596a547",
    "src/main/resources/assets/carnis/geo/entity/hive_eye.geo.json":
        "ff0a2d9ab25788b22d926e0d2d6e911d97ce5eeb9802a34a2fbdf83cf5965d79",
    "src/main/resources/assets/carnis/geo/entity/infected_creeper.geo.json":
        "a6165d9d0c89df44b877573a0cdd9d628d3b4eba13ed9b4f3fdf864f86c230f5",
    "src/main/resources/assets/carnis/geo/entity/infected_creeper_b.geo.json":
        "20c43df154719323656a936b891c08fbf22a1bb8d5044ef68fcc402c5ede47d5",
    "src/main/resources/assets/carnis/geo/entity/infected_skeleton.geo.json":
        "35b5c55c07888bbedcbd7863cd359be620d76d6b85e3dbfdb9c1c28a9626c2e3",
    "src/main/resources/assets/carnis/geo/entity/infected_skeleton_b.geo.json":
        "e99b58551b7e54174f708ffef0467821fe2937012030917503f0eb0f1b430f93",
    "src/main/resources/assets/carnis/geo/entity/infected_spider.geo.json":
        "5d1b6da496c84ab9fc2b22ea4bca4a34dbb8643f786a46385936980d23a2a4a3",
    "src/main/resources/assets/carnis/geo/entity/infected_spider_b.geo.json":
        "7282f1efddc6f2e9b4efaa7d89fb7efc29de6ec25cd15ce276465ec9c98287b5",
    "src/main/resources/assets/carnis/geo/entity/infected_zombie.geo.json":
        "d59f07661e4ca8280c4f34633c86818265804087cc01b93918f15101b012ee1d",
    "src/main/resources/assets/carnis/geo/entity/infected_zombie_b.geo.json":
        "9aa5ec94ee4cfb6098f4309c4aa34f30b4dd7074e4a966d1d2e2ceedea778384",
    "src/main/resources/assets/carnis/textures/block/neural_moss.png":
        "92eebd518deb69ee4a1bf71f276f0fec97e63a47fe4267f159bfc24b11714eb2",
    "src/main/resources/assets/carnis/textures/block/neural_moss_e.png":
        "7b186c8105c0fe83f0ecbb9a81ea2f5bfa0df9199f378667701cf74d5681399f",
    "src/main/resources/assets/carnis/textures/block/neural_moss_glowmask.png":
        "7b186c8105c0fe83f0ecbb9a81ea2f5bfa0df9199f378667701cf74d5681399f",
    "src/main/resources/assets/carnis/textures/block/pustule_cluster.png":
        "c9cdc687d7423ea8533078b3b265e80e02a04e423c4837f596e9c7a735d650aa",
    "src/main/resources/assets/carnis/textures/block/pustule_cluster_e.png":
        "c72421b7cfb57ee0141f4ee6606134751adee275edbeefd4ee2b95c54911806f",
    "src/main/resources/assets/carnis/textures/block/pustule_cluster_glowmask.png":
        "c72421b7cfb57ee0141f4ee6606134751adee275edbeefd4ee2b95c54911806f",
    "src/main/resources/assets/carnis/textures/block/spore_sprout.png":
        "95ce34939bea045747e4b9f21a3d0acbe6de4074bd4234c2555459e0ec9cf171",
    "src/main/resources/assets/carnis/textures/block/spore_sprout_e.png":
        "a519702b0a9e3f8aca0a3698f4dfd8a9a05058b677145114f3bc05c466295a20",
    "src/main/resources/assets/carnis/textures/block/spore_sprout_glowmask.png":
        "a519702b0a9e3f8aca0a3698f4dfd8a9a05058b677145114f3bc05c466295a20",
    "src/main/resources/assets/carnis/textures/entity/cerebral_nexus.png":
        "17d1ee0247dd73373a03d4102f95cce971fc70f0d8591f0a3e7eaba9f470402e",
    "src/main/resources/assets/carnis/textures/entity/cerebral_nexus_e.png":
        "5525ca2f05c12c5047f7502b06229c2b4e4914b3c2081d9b60b86e7f9fa80fcf",
    "src/main/resources/assets/carnis/textures/entity/cerebral_nexus_glowmask.png":
        "5525ca2f05c12c5047f7502b06229c2b4e4914b3c2081d9b60b86e7f9fa80fcf",
    "src/main/resources/assets/carnis/textures/entity/flesh_armor.png":
        "6be527136fc3a62063072d33feab8485e40d20fa64b7841425cd6eb71c8e6427",
    "src/main/resources/assets/carnis/textures/entity/flesh_armor_e.png":
        "12a6f2b0b71dd41d6104be9cf9b57f73295494f0bd57f087cdced83c3f232998",
    "src/main/resources/assets/carnis/textures/entity/flesh_armor_glowmask.png":
        "12a6f2b0b71dd41d6104be9cf9b57f73295494f0bd57f087cdced83c3f232998",
    "src/main/resources/assets/carnis/textures/entity/hive_eye.png":
        "83728f814b5bf01d3de560b5c894a00b2a2c5027c63508855df39846e92abb5b",
    "src/main/resources/assets/carnis/textures/entity/hive_eye_e.png":
        "2ca6697d7d9cce75013fb434ba3d162a535a7cf3a80f10fe4b7afab08af0cecb",
    "src/main/resources/assets/carnis/textures/entity/hive_eye_glowmask.png":
        "2ca6697d7d9cce75013fb434ba3d162a535a7cf3a80f10fe4b7afab08af0cecb",
    "src/main/resources/assets/carnis/textures/entity/infected_creeper.png":
        "5f74b3b838db88d3abe320d4da5cad2fa02c7b6a60d089ee8f03895b61c4a6e7",
    "src/main/resources/assets/carnis/textures/entity/infected_creeper_b.png":
        "a531bbbd7baf0e53cd0d22fb8014b88f4086a6647401cd036d10692bffa605cf",
    "src/main/resources/assets/carnis/textures/entity/infected_creeper_b_e.png":
        "e03b3124af4823682ea1f3d3fc2ccd9064c11ac921880969cf380b9d2d1fc46e",
    "src/main/resources/assets/carnis/textures/entity/infected_creeper_b_glowmask.png":
        "e03b3124af4823682ea1f3d3fc2ccd9064c11ac921880969cf380b9d2d1fc46e",
    "src/main/resources/assets/carnis/textures/entity/infected_creeper_e.png":
        "85fcdaaf5b59379512012e35b51c6174083d052e2576168b5f73d5dbd30575ea",
    "src/main/resources/assets/carnis/textures/entity/infected_creeper_glowmask.png":
        "85fcdaaf5b59379512012e35b51c6174083d052e2576168b5f73d5dbd30575ea",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton.png":
        "4e236e5b62b016b6e27dd37ea838ced206c0b6c0bb6985f72f458eb9b0953153",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton_b.png":
        "5ce25d04c2e72be502f5159f03e9a2321da4feba32491383910e50de8fb3c566",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton_b_e.png":
        "e03b3124af4823682ea1f3d3fc2ccd9064c11ac921880969cf380b9d2d1fc46e",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton_b_glowmask.png":
        "e03b3124af4823682ea1f3d3fc2ccd9064c11ac921880969cf380b9d2d1fc46e",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton_e.png":
        "e03b3124af4823682ea1f3d3fc2ccd9064c11ac921880969cf380b9d2d1fc46e",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton_glowmask.png":
        "e03b3124af4823682ea1f3d3fc2ccd9064c11ac921880969cf380b9d2d1fc46e",
    "src/main/resources/assets/carnis/textures/entity/infected_spider.png":
        "d8048fc23904b4fa1cd6978fa53e85f9f9ed4a6339efc667226968faedd81735",
    "src/main/resources/assets/carnis/textures/entity/infected_spider_b.png":
        "eb1d02b4126b9c07b2ebdac4a0d596852e370470c1d478a253ed585d9fb26a9a",
    "src/main/resources/assets/carnis/textures/entity/infected_spider_b_e.png":
        "e03b3124af4823682ea1f3d3fc2ccd9064c11ac921880969cf380b9d2d1fc46e",
    "src/main/resources/assets/carnis/textures/entity/infected_spider_b_glowmask.png":
        "e03b3124af4823682ea1f3d3fc2ccd9064c11ac921880969cf380b9d2d1fc46e",
    "src/main/resources/assets/carnis/textures/entity/infected_spider_e.png":
        "e03b3124af4823682ea1f3d3fc2ccd9064c11ac921880969cf380b9d2d1fc46e",
    "src/main/resources/assets/carnis/textures/entity/infected_spider_glowmask.png":
        "e03b3124af4823682ea1f3d3fc2ccd9064c11ac921880969cf380b9d2d1fc46e",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie.png":
        "4978442a5bea471e21bf4b15b1ce8f4a03f43c05c33172ce7752fe8e3df898ef",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie_b.png":
        "1a88b74d017c6e3a78a2bda217210d704c9688b03b5eb29ead2eeca635efa5d4",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie_b_e.png":
        "e03b3124af4823682ea1f3d3fc2ccd9064c11ac921880969cf380b9d2d1fc46e",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie_b_glowmask.png":
        "e03b3124af4823682ea1f3d3fc2ccd9064c11ac921880969cf380b9d2d1fc46e",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie_e.png":
        "e03b3124af4823682ea1f3d3fc2ccd9064c11ac921880969cf380b9d2d1fc46e",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie_glowmask.png":
        "e03b3124af4823682ea1f3d3fc2ccd9064c11ac921880969cf380b9d2d1fc46e",
}


def check_artist_handoff(pkg_path):
    """1г) Сдача Художника 2026-11-28 — побайтовая сверка по SHA256SUMS.

    Альасы имён применены ТОЛЬКО в путях (mind_eye→hive_eye, nerve_moss→
    neural_moss); байты сдачи обязаны быть целы. Замыкает флаг Художника §4:
    «белый список перекрасок» T-3142 (устаревший эталон 3.7.2) отключён в
    3.18.0 и заменён этой сверкой.
    """
    import hashlib
    print()
    print("1г) Побайтовая сверка сдачи Художника (66 файлов, SHA256SUMS.txt)")
    problems = []
    try:
        files = _load_zip(pkg_path)
    except Exception as e:
        return ["сдача Художника: пакет не читается: %s" % e]
    missing = [p for p in ARTIST_SHA256 if p not in files]
    bad = [p for p in ARTIST_SHA256
           if p in files and hashlib.sha256(files[p]).hexdigest() != ARTIST_SHA256[p]]
    for p in missing:
        print("    нет: %s" % p)
    for p in bad:
        print("    != SHA256: %s" % p)
    if missing:
        problems.append("сдача Художника: нет %d файлов (%s …)" % (len(missing), missing[0]))
    if bad:
        problems.append("сдача Художника: изменены байты %d файлов (%s …)" % (len(bad), bad[0]))
    # _e.png обязаны быть байт-идентичны *_glowmask.png (соглашение Художника)
    alias_bad = []
    for p in ARTIST_SHA256:
        if p.endswith("_e.png"):
            twin = p[:-5] + "_glowmask.png"
            if twin in files and files[p] != files[twin]:
                alias_bad.append(p)
    for p in alias_bad:
        print("    _e != _glowmask: %s" % p)
    if alias_bad:
        problems.append("сдача Художника: _e.png не совпадают с _glowmask.png: %s"
                        % ", ".join(alias_bad))
    if not problems:
        print("  v все %d файлов сдачи целы; _e.png == _glowmask.png" % len(ARTIST_SHA256))
    return problems


def _load_zip(pkg):
    import zipfile
    z = zipfile.ZipFile(pkg)
    return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def check_optional_deps(pkg):
    print()
    print("7) Необязательные библиотеки: SPR и Lodestone исключены; SBL — мягкая (с 3.13.0)")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["необязательные библиотеки: пакет не читается: %s" % e]

    gradle = files.get("build.gradle", b"").decode("utf-8", "replace").lower()
    mods_toml = files.get("src/main/resources/META-INF/mods.toml", b"").decode("utf-8", "replace").lower()
    # SPR — жёсткое исключение (GPL-3.0, решение владельца 2026-11-28)
    for label, blob in (("build.gradle", gradle), ("mods.toml", mods_toml)):
        for lib in ("sound_physics", "soundphysics", "sound-physics"):
            if lib in blob:
                problems.append("%s: упоминание исключённой библиотеки SPR %s" % (label, lib))
    # Lodestone — библиотека недоступна (TeamMidnightDust/Lodestone → 404);
    # в сборочные файлы она не входит.
    for label, blob in (("build.gradle", gradle), ("mods.toml", mods_toml)):
        if "lodestone" in blob:
            problems.append("%s: упоминание недоступной библиотеки Lodestone" % label)

    # SBL ОБЯЗАНА быть в сборке (мягко), иначе обещание 3.13.0 не выполнено.
    if "smartbrainlib" not in gradle:
        problems.append("build.gradle: нет зависимости smartbrainlib (мягкая, для миксина-пилота)")
    if "smartbrainlib" not in mods_toml:
        problems.append("mods.toml: нет опциональной зависимости smartbrainlib")
    # mandatory=false в блоке зависимости smartbrainlib
    m = re.search(r"\[\[dependencies\.carnis\]\][^\[]*smartbrainlib[^\[]*", mods_toml, re.S)
    if not m:
        problems.append("mods.toml: блок smartbrainlib не найден")
    elif 'mandatory=false' not in m.group(0):
        problems.append("mods.toml: smartbrainlib НЕ мягкая зависимость (mandatory != false)")
    # исходники библиотек в jar не попадают
    packed_sbl = [n for n in files if "smartbrainlib" in n and n.endswith(".class")]
    if packed_sbl:
        problems.append("в пакете найдены class-файлы SBL: %s" % ", ".join(packed_sbl[:4]))

    # Таблица «Зависимости» README: SPR и Lodestone не заявлены, SBL заявлен мягко.
    readme = files.get("README.md", b"").decode("utf-8", "replace")
    start = readme.find("## Зависимости")
    end = readme.find("\n## ", start + 1) if start != -1 else -1
    deps_section = readme[start:end] if start != -1 else ""
    table_rows = [ln for ln in deps_section.splitlines() if ln.strip().startswith("|")]
    rows_text = "\n".join(r.lower() for r in table_rows)
    if "smartbrainlib" not in rows_text:
        problems.append("README: SmartBrainLib не заявлен в таблице «Зависимости»")
    for marker in ("lodestone", "sound physics"):
        if marker in rows_text:
            problems.append("README: исключённая/недоступная библиотека в таблице зависимостей: %s" % marker)

    if not problems:
        print("  v SPR/Lodestone отсутствуют; SBL в сборке мягко; README соответствует")
    return problems


def check_versions(pkg):
    print()
    print("8) Версии файлов пакета")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["версии: пакет не читается: %s" % e]

    gradle = files.get("gradle.properties", b"").decode("utf-8", "replace")
    if "mod_version=3.18.0" not in gradle:
        problems.append("gradle.properties: mod_version не 3.18.0")
    mods_toml = files.get("src/main/resources/META-INF/mods.toml", b"").decode("utf-8", "replace")
    if 'version="3.18.0"' not in mods_toml:
        problems.append("mods.toml: version не 3.18.0")
    if 'displayVersion="3.18.0"' not in mods_toml:
        problems.append("mods.toml: displayVersion не 3.18.0")
    readme = files.get("README.md", b"").decode("utf-8", "replace")
    if "Что нового в 3.18.0" not in readme:
        problems.append("README: нет раздела «Что нового в 3.18.0»")
    manifest = files.get("MANIFEST.txt", b"").decode("utf-8", "replace")
    if "3.18.0" not in manifest.splitlines()[0]:
        problems.append("MANIFEST.txt: заголовок не 3.18.0")
    if not problems:
        print("  v версии единообразно 3.18.0")
    return problems


def check_nexus_safe_spawn(pkg):
    print()
    print("10) Нексус: безопасное рождение из Пульсирующего Сердца")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["нексус: пакет не читается: %s" % e]

    src = files.get("src/main/java/com/carnis/mod/block/entity/PulsingHeartBlockEntity.java",
                    b"").decode("utf-8", "replace")
    if not src:
        return ["нексус: PulsingHeartBlockEntity.java отсутствует"]

    for needle, why in (
        ("findNexusSpawn", "нет поиска безопасного положения спавна"),
        ("isProtectedCell", "нет защиты несокрушимых блоков/хранилищ"),
        ("hasBlockEntity()", "сундуки и прочая плитка не защищены от удаления"),
        ("getDestroySpeed(level, pos) < 0.0F", "несокрушимые блоки (bedrock/barrier) не отсекаются"),
        ("FluidTags.LAVA", "лавовые клетки не отсекаются"),
        ("site == null", "нет отказа спавна при отсутствии безопасного положения (откладывание)"),
        ("SpawnSite", "нет плана спавна (транзакция с откатом)"),
        ("awardNexusWitnessed", "рождение Нексуса не выдаёт достижение nexus_born свидетелям"),
    ):
        if needle not in src:
            problems.append("нексус: %s" % why)

    i_remove = src.find("level.removeBlock(worldPosition, false);")
    i_spawn = src.find("level.addFreshEntity(nexus)")
    if i_remove == -1:
        problems.append("нексус: снятие блока сердца не найдено")
    elif i_spawn == -1:
        problems.append("нексус: спавн нексуса не найден")
    elif i_remove > i_spawn:
        problems.append("нексус: блок сердца снимается ПОСЛЕ спавна (замуровка не устранена)")

    if "spawn" not in src or "metamorphose" not in src:
        problems.append("нексус: структура metamorphose не распознана")
    if not problems:
        print("  v нексус рождается вне твердых/защищённых клеток; спавн безопасен или отложен")
    return problems


def check_sbl_pilot(pkg):
    print()
    print("11) SBL-пилот: 2 существа за вето-плагином; без SBL — поведение 3.12.0")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["SBL: пакет не читается: %s" % e]

    mixins = ("src/main/java/com/carnis/mod/mixin/FleshAmalgamEntitySmartBrainMixin.java",
              "src/main/java/com/carnis/mod/mixin/HiveSentinelEntitySmartBrainMixin.java")
    for m in mixins:
        if m not in files:
            problems.append("SBL: нет миксина %s" % os.path.basename(m))
    bridge = files.get("src/main/java/com/carnis/mod/compat/SmartBrainLibBridge.java", b"").decode("utf-8", "replace")
    plugin = files.get("src/main/java/com/carnis/mod/compat/sbl/SmartBrainMixinPlugin.java", b"").decode("utf-8", "replace")
    if not bridge or "net.tslat" in bridge:
        problems.append("SBL: мост отсутствует или ссылается на классы SBL (должен быть нейтральным)")
    if not plugin or "net.tslat" in plugin:
        problems.append("SBL: вето-плагин отсутствует или ссылается на классы SBL (должен быть нейтральным)")

    for m in mixins:
        src = files.get(m, b"").decode("utf-8", "replace")
        for needle in ("SmartBrainOwner", "getSensors", "getCoreTasks", "getIdleTasks", "getFightTasks", "brainProvider", "customServerAiStep"):
            if needle not in src:
                problems.append("SBL: %s не содержит %s" % (os.path.basename(m), needle))

    mixin_json_raw = files.get("src/main/resources/mixin.carnis.json")
    if not mixin_json_raw:
        problems.append("SBL: нет mixin.carnis.json")
    else:
        try:
            mixin_json = json.loads(mixin_json_raw)
            if mixin_json.get("plugin") != "com.carnis.mod.compat.sbl.SmartBrainMixinPlugin":
                problems.append("SBL: mixin.carnis.json ссылается не на вето-плагин")
            names = set(mixin_json.get("mixins", []))
            for expected in ("FleshAmalgamEntitySmartBrainMixin", "HiveSentinelEntitySmartBrainMixin"):
                if expected not in names:
                    problems.append("SBL: mixin.carnis.json не перечисляет %s" % expected)
        except Exception as e:
            problems.append("SBL: mixin.carnis.json не разбирается (%s)" % e)

    # Гейт в обоих существах: без SBL — ванильные цели (поведение 3.12.0)
    for m in ("src/main/java/com/carnis/mod/entity/FleshAmalgamEntity.java",
              "src/main/java/com/carnis/mod/entity/HiveSentinelEntity.java"):
        src = files.get(m, b"").decode("utf-8", "replace")
        if "isSblLoaded()" not in src:
            problems.append("SBL: в %s нет гейта isSblLoaded() для ванильных целей" % os.path.basename(m))

    if not problems:
        print("  v миксины, вето-плагин, мост и гейты на месте; классы SBL в существ отсутствуют")
    return problems


def check_abandoned_caves_biome(pkg):
    print()
    print("12) Биом carnis:abandoned_caves — появление и содержимое")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["биом: пакет не читается: %s" % e]

    raw = files.get("src/main/resources/data/carnis/worldgen/biome/abandoned_caves.json")
    if not raw:
        return ["биом: abandoned_caves.json отсутствует"]
    try:
        biome = json.loads(raw)
    except Exception as e:
        return ["биом: abandoned_caves.json не разбирается (%s)" % e]

    for key in ("temperature", "downfall", "effects", "carvers", "features", "spawners"):
        if key not in biome:
            problems.append("биом: нет ключа %s" % key)

    features = biome.get("features", [])
    if len(features) != 11:
        problems.append("биом: features должны быть 11 ступеней (как у vanilla), сейчас %d" % len(features))
    else:
        step7 = features[7]
        for needle in ("carnis:flesh_nest", "carnis:spore_pocket"):
            if needle not in step7:
                problems.append("биом: подземная декорация не содержит %s" % needle)
        if "minecraft:ore_diamond" not in features[6]:
            problems.append("биом: шаг ores повреждён")

    spawners = biome.get("spawners", {})
    monsters = {s.get("type") for s in spawners.get("monster", [])}
    for needle in ("minecraft:zombie", "minecraft:skeleton", "carnis:infected_zombie", "carnis:parasitic_tendril"):
        if needle not in monsters:
            problems.append("биом: спавнер monster не содержит %s" % needle)

    raw_dim = files.get("src/main/resources/data/minecraft/dimension/overworld.json")
    if not raw_dim:
        problems.append("биом: нет перекрытия data/minecraft/dimension/overworld.json")
    else:
        try:
            dim = json.loads(raw_dim)
            biomes = dim["generator"]["biome_source"]["biomes"]
        except Exception as e:
            problems.append("биом: dimension/overworld.json не разбирается (%s)" % e)
            biomes = []
        carnis_entries = [b for b in biomes if b.get("biome") == "carnis:abandoned_caves"]
        if not carnis_entries:
            problems.append("биом: carnis:abandoned_caves не найден в multi_noise-таблице")
        else:
            hum = carnis_entries[0]["parameters"].get("humidity")
            if list(hum) != [0.7, 0.8]:
                problems.append("биом: humidity диапазон carnis-записи %s != [0.7, 0.8]" % (hum,))
        lush = [b for b in biomes if b.get("biome") == "minecraft:lush_caves"]
        if not lush:
            problems.append("биом: lush_caves отсутствует в таблице (перекрытие повреждено)")
        else:
            hum = lush[0]["parameters"].get("humidity")
            if list(hum) != [0.8, 1.0]:
                problems.append("биом: lush_caves humidity %s != [0.8, 1.0] (диапазоны не стыкуются)" % (hum,))
        if len(biomes) != 7595:
            problems.append("биом: число записей multi_noise %d != 7595 (ванильные записи изменены?)" % len(biomes))

    # наличие названия биома в обеих локалях
    for lang, name in (("en_us", "Abandoned Caves"), ("ru_ru", "Заброшенные пещеры")):
        raw_lang = files.get("src/generated/resources/assets/carnis/lang/%s.json" % lang)
        if not raw_lang:
            problems.append("биом: нет lang/%s.json" % lang)
            continue
        try:
            d = json.loads(raw_lang)
            if d.get("biome.carnis.abandoned_caves") != name:
                problems.append("биом: lang/%s.json: biome.carnis.abandoned_caves != %r" % (lang, name))
        except Exception as e:
            problems.append("биом: lang/%s.json не разбирается (%s)" % (lang, e))

    if not problems:
        print("  v биом, спавнеры, lang и dimension-перекрытие в порядке (7595 записей)")
    return problems


FESTERED_HUMIDITY = [-0.9, -0.7]


def check_festered_caves_biome(pkg):
    print()
    print("15) Биом carnis:festered_caves — «Зачахшие пещеры»")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["festered_caves: пакет не читается: %s" % e]

    raw = files.get("src/main/resources/data/carnis/worldgen/biome/festered_caves.json")
    if not raw:
        problems.append("festered_caves: biome JSON отсутствует")
        biome = {}
    else:
        try:
            biome = json.loads(raw)
        except Exception as e:
            problems.append("festered_caves: biome JSON не разбирается (%s)" % e)
            biome = {}

    for key in ("temperature", "downfall", "effects", "carvers", "features", "spawners"):
        if key not in biome:
            problems.append("festered_caves: нет ключа %s" % key)

    features = biome.get("features", [])
    if len(features) != 11:
        problems.append("festered_caves: features должны быть 11 ступеней, сейчас %d" % len(features))
    else:
        step7 = features[7]
        for needle in ("minecraft:dripstone_cluster", "carnis:flesh_veneer", "carnis:flesh_nest",
                       "carnis:weak_heart", "carnis:spore_pocket"):
            if needle not in step7:
                problems.append("festered_caves: ступень декораций не содержит %s" % needle)
        if "minecraft:ore_diamond" not in features[6]:
            problems.append("festered_caves: шаг ores повреждён")
        flat9 = " ".join(features[9])
        for forbidden in ("trees_plains", "flower_plains", "patch_tall_grass"):
            if forbidden in flat9:
                problems.append("festered_caves: ступень флоры содержит поверхностное %s" % forbidden)
        if features[10]:
            problems.append("festered_caves: ступень freeze_top_layer не должна быть под землёй")

    spawners = biome.get("spawners", {})
    monsters = {m.get("type") for m in spawners.get("monster", [])}
    for needle in ("minecraft:zombie", "minecraft:skeleton", "carnis:infected_zombie",
                   "carnis:parasitic_tendril"):
        if needle not in monsters:
            problems.append("festered_caves: спавнер monster не содержит %s" % needle)

    # Атмосфера «больного»: оливково-болотный туман, мутная вода
    effects = biome.get("effects", {})
    fog = effects.get("fog_color")
    sky = effects.get("sky_color")
    if fog is None or sky is None:
        problems.append("festered_caves: нет fog_color/sky_color")
    else:
        def channel_spread(c):
            r, g = (c >> 16) & 0xFF, (c >> 8) & 0xFF
            b = c & 0xFF
            return max(r, g, b) - min(r, g, b)
        if channel_spread(fog) > 90 or channel_spread(sky) > 90:
            problems.append("festered_caves: туман/небо слишком кричащие для «больного» биома")

    # dimension-перекрытие: новая запись и суммарный счёт
    raw_dim = files.get("src/main/resources/data/minecraft/dimension/overworld.json")
    if not raw_dim:
        problems.append("festered_caves: нет перекрытия dimension/overworld.json")
    else:
        try:
            dim = json.loads(raw_dim)
            biomes = dim["generator"]["biome_source"]["biomes"]
        except Exception as e:
            problems.append("festered_caves: dimension/overworld.json не разбирается (%s)" % e)
            biomes = []
        entries = [b for b in biomes if b.get("biome") == "carnis:festered_caves"]
        if len(entries) != 1:
            problems.append("festered_caves: записей в multi_noise %d, ожидалась ровно 1" % len(entries))
        else:
            hum = entries[0]["parameters"].get("humidity")
            if list(hum) != FESTERED_HUMIDITY:
                problems.append("festered_caves: humidity %s != %s" % (hum, FESTERED_HUMIDITY))
            depth = entries[0]["parameters"].get("depth")
            if list(depth) != [0.2, 0.9]:
                problems.append("festered_caves: depth %s != [0.2, 0.9] (только подземелье)" % (depth,))
        if len(biomes) != 7595:
            problems.append("festered_caves: число записей multi_noise %d != 7595" % len(biomes))

    # тег биома: cave_explorer выдаётся в обоих спелео-биомах
    raw_tag = files.get("src/main/resources/data/carnis/tags/worldgen/biome/abandoned_caves.json")
    if not raw_tag:
        problems.append("festered_caves: нет тега abandoned_caves")
    else:
        try:
            tag = json.loads(raw_tag)
            values = set(tag.get("values", []))
            for needle in ("carnis:abandoned_caves", "carnis:festered_caves"):
                if needle not in values:
                    problems.append("festered_caves: тег abandoned_caves не содержит %s" % needle)
        except Exception as e:
            problems.append("festered_caves: тег abandoned_caves не разбирается (%s)" % e)

    # worldgen-файлы: configured/placed фичи и их согласованность
    for rel, ftype in (("configured_feature/flesh_veneer.json", "carnis:flesh_veneer"),
                       ("configured_feature/weak_heart.json", "carnis:weak_heart")):
        raw_f = files.get("src/main/resources/data/carnis/worldgen/" + rel)
        if not raw_f:
            problems.append("festered_caves: нет worldgen/%s" % rel)
            continue
        try:
            cfg = json.loads(raw_f)
            if cfg.get("type") != ftype:
                problems.append("festered_caves: worldgen/%s type %r != %s" % (rel, cfg.get("type"), ftype))
        except Exception as e:
            problems.append("festered_caves: worldgen/%s не разбирается (%s)" % (rel, e))
    placed = {}
    for rel in ("placed_feature/flesh_veneer.json", "placed_feature/weak_heart.json"):
        raw_f = files.get("src/main/resources/data/carnis/worldgen/" + rel)
        if not raw_f:
            problems.append("festered_caves: нет worldgen/%s" % rel)
            continue
        try:
            placed[rel] = json.loads(raw_f)
        except Exception as e:
            problems.append("festered_caves: worldgen/%s не разбирается (%s)" % (rel, e))
    if "placed_feature/flesh_veneer.json" in placed:
        chance = next((p for p in placed["placed_feature/flesh_veneer.json"].get("placement", [])
                       if p.get("type") == "minecraft:rarity_filter"), None)
        if not chance or chance.get("chance") != 1:
            problems.append("festered_caves: flesh_veneer должен быть в каждом чанке (chance=1)")
    if "placed_feature/weak_heart.json" in placed:
        chance = next((p for p in placed["placed_feature/weak_heart.json"].get("placement", [])
                       if p.get("type") == "minecraft:rarity_filter"), None)
        if not chance or not isinstance(chance.get("chance"), int) or chance["chance"] < 24:
            problems.append("festered_caves: weak_heart должен быть редок (chance >= 24)")

    # Java: регистрация фич в ModFeatures и сами классы
    features_java = files.get("src/main/java/com/carnis/mod/init/ModFeatures.java", b"").decode("utf-8", "replace")
    for needle in ("FLESH_VENEER", "WEAK_HEART", "flesh_veneer", "weak_heart"):
        if needle not in features_java:
            problems.append("festered_caves: ModFeatures не регистрирует %s" % needle)
    for rel, needle in (("src/main/java/com/carnis/mod/world/feature/FleshVeneerFeature.java",
                         "naturalStone"),
                        ("src/main/java/com/carnis/mod/world/feature/WeakHeartFeature.java",
                         "PULSING_HEART")):
        src_f = files.get(rel, b"").decode("utf-8", "replace")
        if needle not in src_f:
            problems.append("festered_caves: %s повреждён (нет %s)" % (rel.rsplit("/", 1)[-1], needle))

    # lang: ключ биома в обеих локалях, паритет
    langs = {}
    for lang in ("en_us", "ru_ru"):
        raw_lang = files.get("src/generated/resources/assets/carnis/lang/%s.json" % lang)
        try:
            langs[lang] = json.loads(raw_lang) if raw_lang else {}
        except Exception as e:
            problems.append("festered_caves: lang/%s.json не разбирается (%s)" % (lang, e))
            langs[lang] = {}
    for lang, name in (("en_us", "Festered Caves"), ("ru_ru", "Зачахшие пещеры")):
        if langs.get(lang, {}).get("biome.carnis.festered_caves") != name:
            problems.append("festered_caves: lang/%s.json: biome.carnis.festered_caves != %r" % (lang, name))
    if langs and set(langs.get("en_us", {})) != set(langs.get("ru_ru", {})):
        problems.append("festered_caves: паритет ключей en_us ↔ ru_ru нарушен")

    if not problems:
        print("  v festered_caves: эффекты, 11 ступеней, спавнеры, dimension (7595), тег, фичи, lang")
    return problems


def check_advancement_tree(pkg):
    print()
    print("13) Дерево достижений «Атлас прогрессии» — 14 рубежей")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["достижения: пакет не читается: %s" % e]

    ADV_PREFIX = "src/main/resources/data/carnis/advancements/"
    ADV = {
        "hive_first_block": "task",
        "infection_stage_1": "task",
        "infection_stage_2": "task",
        "infection_stage_3": "goal",
        "metamorphosed": "challenge",
        "serum_used": "task",
        "antibiotics_used": "task",
        "read_research_journal": "task",
        "ossified_scythe": "task",
        "amalgam_down": "goal",
        "sentinel_down": "goal",
        "cave_explorer": "goal",
        "neuro_resonator_set": "challenge",
        "nexus_born": "challenge",
    }
    VANILLA_TRIGGERS = {
        "hive_first_block": "minecraft:inventory_changed",
        "ossified_scythe": "minecraft:recipe_crafted",
        "serum_used": "minecraft:consume_item",
        "antibiotics_used": "minecraft:consume_item",
        "amalgam_down": "minecraft:player_killed_entity",
        "sentinel_down": "minecraft:player_killed_entity",
    }

    adv = {}
    for adv_id in ADV:
        raw = files.get(ADV_PREFIX + adv_id + ".json")
        if not raw:
            problems.append("достижения: нет %s.json" % adv_id)
            continue
        try:
            adv[adv_id] = json.loads(raw)
        except Exception as e:
            problems.append("достижения: %s.json не разбирается (%s)" % (adv_id, e))

    actual = {n[len(ADV_PREFIX):-5]
              for n in files
              if n.startswith(ADV_PREFIX) and n.endswith(".json")}
    extra_files = sorted(actual - set(ADV))
    if extra_files:
        problems.append("достижения: неожиданные файлы: %s" % ", ".join(extra_files))
    missing_files = sorted(set(ADV) - actual)
    if missing_files:
        problems.append("достижения: отсутствуют: %s" % ", ".join(missing_files))

    for adv_id, d in adv.items():
        display = d.get("display", {})
        frame = display.get("frame")
        if frame != ADV[adv_id]:
            problems.append("достижения: %s frame=%s, ожидался %s" % (adv_id, frame, ADV[adv_id]))
        parent = d.get("parent")
        if adv_id == "hive_first_block":
            if parent is not None:
                problems.append("достижения: корень hive_first_block обязан быть без родителя")
            if display.get("announce_to_chat") is not False:
                problems.append("достижения: корень hive_first_block не должен анонсироваться в чат")
        elif not parent or not parent.startswith("carnis:"):
            problems.append("достижения: %s — родитель вне carnis: %r" % (adv_id, parent))
        elif parent.split(":", 1)[1] not in ADV:
            problems.append("достижения: %s — родитель %s отсутствует" % (adv_id, parent))
        criteria = d.get("criteria", {})
        triggers = {c.get("trigger") for c in criteria.values()}
        expected = VANILLA_TRIGGERS.get(adv_id, "minecraft:impossible")
        if triggers != {expected}:
            problems.append("достижения: %s триггеры %s, ожидался ровно %s" % (adv_id, sorted(triggers), expected))

    def would_cycle(start):
        seen = set()
        cur = start
        while cur in adv and adv[cur].get("parent"):
            p = adv[cur]["parent"].split(":", 1)[1]
            if p in seen:
                return True
            seen.add(p)
            cur = p
        return False
    for adv_id in adv:
        if would_cycle(adv_id):
            problems.append("достижения: цикл родословной у %s" % adv_id)

    progression = files.get(
        "src/main/java/com/carnis/mod/event/ProgressionEvents.java", b"").decode("utf-8", "replace")
    for needle, why in (
        ("BIOMASS_REWARDS", "нет таблицы биомасс-наград"),
        ("REWARD_FLAG_PREFIX", "нет флагов одноразовой выдачи биомассы"),
        ("onTerminalDeath", "нет выдачи metamorphosed при гибели на пороге"),
        ("awardCaveExplorer", "нет выдачи cave_explorer по биому"),
        ("awardInfectionStages", "нет выдачи стадий заражения"),
        ("awardNexusWitnessed", "нет публичного хука рождения Нексуса"),
        ("countCompletedAdvancements", "нет счётчика достижений для /carnis info"),
        ("grantPendingBiomassRewards", "нет выдачи биомассы за ранее выполненные достижения"),
    ):
        if needle not in progression:
            problems.append("достижения: ProgressionEvents — %s" % why)
    for adv_id in ADV:
        if 'BIOMASS_REWARDS.put("%s"' % adv_id not in progression:
            problems.append("достижения: %s без биомасс-награды" % adv_id)

    heart = files.get(
        "src/main/java/com/carnis/mod/block/entity/PulsingHeartBlockEntity.java", b"").decode("utf-8", "replace")
    if "awardNexusWitnessed" not in heart:
        problems.append("достижения: PulsingHeartBlockEntity не вызывает awardNexusWitnessed")

    commands = files.get(
        "src/main/java/com/carnis/mod/command/CarnisCommands.java", b"").decode("utf-8", "replace")
    for needle, why in (
        ("countCompletedAdvancements", "/carnis info не показывает счётчик достижений"),
        ("totalAdvancementCount", "/carnis info не показывает знаменатель"),
        ("Достижения Карнис", "нет строки «Достижения Карнис» в /carnis info"),
    ):
        if needle not in commands:
            problems.append("достижения: %s" % why)

    langs = {}
    for lang in ("en_us", "ru_ru"):
        raw = files.get("src/generated/resources/assets/carnis/lang/%s.json" % lang)
        try:
            langs[lang] = json.loads(raw)
        except Exception as e:
            return problems + ["достижения: lang/%s.json не разбирается (%s)" % (lang, e)]
    for adv_id in ADV:
        for suffix in ("title", "description"):
            key = "advancements.carnis.%s.%s" % (adv_id, suffix)
            for lang in ("en_us", "ru_ru"):
                if key not in langs[lang]:
                    problems.append("достижения: %s нет в lang/%s.json" % (key, lang))
    if set(langs["en_us"]) != set(langs["ru_ru"]):
        problems.append("достижения: паритет ключей en_us ↔ ru_ru нарушен")

    journal_refs = set()
    for n, raw in files.items():
        if "patchouli_books" in n and n.endswith(".json"):
            try:
                d = json.loads(raw)
            except Exception:
                continue

            def walk(o):
                if isinstance(o, dict):
                    for k, v in o.items():
                        if k == "advancement" and isinstance(v, str):
                            journal_refs.add(v)
                        else:
                            walk(v)
                elif isinstance(o, list):
                    for v in o:
                        walk(v)
            walk(d)
    for ref in sorted(journal_refs):
        if ref.startswith("carnis:") and ref.split(":", 1)[1] not in ADV:
            problems.append("достижения: журнал ссылается на несуществующее %s" % ref)

    if not problems:
        print("  v дерево: 14 достижений (7 task / 4 goal / 3 challenge); хуки, lang и журнал согласованы")
    return problems


def check_docs_consistency(pkg):
    print()
    print("14) Документация согласована")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["документация: пакет не читается: %s" % e]

    readme = files.get("README.md", b"").decode("utf-8", "replace")
    versions = ["3.18.0", "3.17.0", "3.15.0", "3.14.0", "3.13.0", "3.12.0", "3.11.1", "3.11.0", "3.10.1", "3.10.0"]
    positions = []
    for v in versions:
        idx = readme.find("## Что нового в %s" % v)
        if idx == -1:
            problems.append("документация: нет раздела «Что нового в %s»" % v)
        positions.append(idx)
    ok_order = all(positions[i] != -1 and positions[i] < positions[i + 1] for i in range(len(positions) - 1))
    if not ok_order:
        problems.append("документация: секции «Что нового» идут не по убыванию версии")
    if readme.count("## Что нового в 3.11.1") != 1:
        problems.append("документация: дубликат раздела 3.11.1")
    if "+~1,5 МБ" not in readme:
        problems.append("документация: размер перекрытия overworld datapack не исправлен на «+~1,5 МБ»")
    if "+~4 МБ" in readme:
        problems.append("документация: устаревшее утверждение «+~4 МБ» осталось")
    if "статус в 3.18.0" not in readme:
        problems.append("документация: таблица «Сторонние лицензии» не обновлена до 3.18.0")

    if not problems:
        print("  v README: 3.18.0 первым, порядок версий, «+~1,5 МБ», единственный 3.11.1")
    return problems


def check_flesh_transition(pkg):
    print()
    print("16) Переход плоти — состояние блока, приоритет, грани (модель владельца 2026-11-23)")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["переход плоти: пакет не читается: %s" % e]

    # 1) Переход — НЕ блок: переходных блоков в пакете быть не должно.
    import re as _re
    banned = _re.compile(r"[A-Za-z_][A-Za-z0-9_]*_flesh_transition")
    for name in files:
        low = name.lower()
        if any(key in low for key in ("blockstates/", "models/block/", "models/item/",
                                     "loot_tables/blocks/", "recipes/")):
            base = name.rsplit("/", 1)[-1]
            if banned.fullmatch(base.rsplit(".", 1)[0]):
                problems.append("переход плоти: остался артефакт блока %s" % name)
    modblocks = files.get("src/main/java/com/carnis/mod/init/ModBlocks.java", b"").decode("utf-8", "replace")
    moditems = files.get("src/main/java/com/carnis/mod/init/ModItems.java", b"").decode("utf-8", "replace")
    tabs = files.get("src/main/java/com/carnis/mod/init/ModCreativeTabs.java", b"").decode("utf-8", "replace")
    for needle in ("LIVING_FLESH_TRANSITION", "FIREPROOF_FLESH_TRANSITION",
                   "OSSIFIED_FLESH_TRANSITION", '"flesh_transition\"', "FleshTransitionBlock"):
        if needle in modblocks or needle in moditems or needle in tabs:
            problems.append("переход плоти: ModBlocks/ModItems/tab всё ещё ссылается на %s" % needle)
    # fade-текстуры названы по шаблону живых тиров и проверяются отдельно — здесь не трогаем
    # fade-текстуры — исключение: им положено имя с flesh_transition? нет, fade_v*
    for name in files:
        if "textures/block/" in name and name.rsplit("/", 1)[-1].startswith(("living_flesh_transition",
                                                                         "fireproof_flesh_transition",
                                                                         "ossified_flesh_transition")):
            problems.append("переход плоти: осталась текстура переходного блока %s" % name)

    # 2) Базовый класс плоти — EntityBlock (у плоти есть блок-сущность).
    fb = files.get("src/main/java/com/carnis/mod/block/FleshBlock.java", b"").decode("utf-8", "replace")
    if not fb:
        problems.append("переход плоти: нет FleshBlock.java")
    else:
        for needle in ("BaseEntityBlock", "newBlockEntity", "FleshTransitionBlockEntity"):
            if needle not in fb:
                problems.append("переход плоти: FleshBlock не %s" % needle)

    # 3) Блок-сущность и её регистрация для всех четырёх тиров.
    be = files.get("src/main/java/com/carnis/mod/block/entity/FleshTransitionBlockEntity.java", b"").decode("utf-8", "replace")
    if not be:
        problems.append("переход плоти: нет FleshTransitionBlockEntity.java")
    elif "BlockEntityType.Builder.of(" in be and "FleshTransitionBlockEntity::new" not in be:
        problems.append("переход плоти: TE без конструктора")
    mte = files.get("src/main/java/com/carnis/mod/init/ModBlockEntities.java", b"").decode("utf-8", "replace")
    if '"flesh_transition"' not in mte:
        problems.append("переход плоти: FLESH_TRANSITION не зарегистрирован в ModBlockEntities")
    for needle in ("ModBlocks.LIVING_FLESH.get()", "ModBlocks.CHARRED_FLESH.get()",
                   "ModBlocks.FIREPROOF_FLESH.get()", "ModBlocks.OSSIFIED_FLESH.get()"):
        if needle not in mte:
            problems.append("переход плоти: FLESH_TRANSITION не привязан к %s" % needle)

    # 4) Машина тира и вариант: приоритет окостенелая>огнеупорная>живая>сожжённая.
    ft = files.get("src/main/java/com/carnis/mod/block/FleshTransitions.java", b"").decode("utf-8", "replace")
    if not ft:
        problems.append("переход плоти: нет FleshTransitions.java")
    else:
        for needle in ('"charred_flesh"', '"living_flesh"', '"fireproof_flesh"',
                       '"ossified_flesh"', "fleshRank", "dominantTier", "variantOf",
                       "perpendiculars", "faceTexture", "fadeTexture"):
            if needle not in ft:
                problems.append("переход плоти: FleshTransitions не содержит %s" % needle)
        import re as _re2
        m = _re2.search(r"CHARRED_FLESH.*?return 1", ft, _re2.S)
        if not m:
            problems.append("переход плоти: fleshRank(CHARRED) != 1")

    # 5) Клиентский рендерер, зарегистрированный на клиенте.
    r = files.get("src/main/java/com/carnis/mod/client/renderer/FleshTransitionRenderer.java", b"").decode("utf-8", "replace")
    if not r:
        problems.append("переход плоти: нет FleshTransitionRenderer.java")
    else:
        for needle in ("Direction.values()", "dominantTier", "entityTranslucent",
                       "fadeTexture", "perpendiculars", "render("):
            if needle not in r:
                problems.append("переход плоти: рендерер не содержит %s" % needle)
    cme = files.get("src/main/java/com/carnis/mod/client/ClientModEvents.java", b"").decode("utf-8", "replace")
    if "FleshTransitionRenderer::new" not in cme:
        problems.append("переход плоти: рендерер не зарегистрирован в ClientModEvents")

    # 6) 16 fade-текстур: 64×64, альфа бинаёрно убывает сверху вниз, ниже 16 рядов — ноль.
    try:
        from PIL import Image
        import io as _io
        for tier in ("charred_flesh", "living_flesh", "fireproof_flesh", "ossified_flesh"):
            for n in range(4):
                name = "src/main/resources/assets/carnis/textures/block/%s_fade_v%d.png" % (tier, n)
                raw = files.get(name)
                if raw is None:
                    problems.append("переход плоти: нет %s" % name)
                    continue
                im = Image.open(_io.BytesIO(raw)).convert("RGBA")
                if im.size != (64, 64):
                    problems.append("переход плоти: %s размер %s != 64×64" % (name, im.size))
                    continue
                px = im.load()
                alphas = [px[0, y][3] for y in range(64)]
                if alphas[0] != 254 and alphas[0] != 255:
                    problems.append("переход плоти: %s верхний ряд альфы %d != 255" % (name, alphas[0]))
                if any(a != 0 for a in alphas[16:]):
                    problems.append("переход плоти: %s альфа не обнулена ниже 16 строк" % name)
                if any(alphas[i] < alphas[i + 1] for i in range(15)):
                    problems.append("переход плоти: %s альфа не монотонно убывает" % name)
    except Exception as e:
        problems.append("переход плоти: не удалось прочитать fade-PNG (%s)" % e)

    # 7) lbans: оборонительно — в java не осталось кода переходных блоков.
    for name, data in files.items():
        if name.endswith(".java"):
            txt = data.decode("utf-8", "replace")
            if "extends FleshBlock" in txt and "FleshTransitionBlock" in txt:
                problems.append("переход плоти: остался java-класс переходного блока (%s)" % name)

    # 8) Журнал: страница «Переход плоти» есть в обеих локалях, иконка — живая плоть.
    for lang in ("en_us", "ru_ru"):
        raw = files.get("src/main/resources/assets/carnis/patchouli_books/research_journal/%s/entries/flesh_transition.json" % lang)
        try:
            doc = json.loads(raw) if raw else None
            if doc is None or doc.get("category") != "carnis:biocenosis":
                problems.append("переход плоти: нет корректной страницы журнала (%s)" % lang)
                continue
            if doc.get("icon") != "carnis:living_flesh":
                problems.append("переход плоти: иконка страницы журнала != carnis:living_flesh (%s)" % lang)
        except Exception as e:
            problems.append("переход плоти: страница журнала %s не разбирается (%s)" % (lang, e))

    if not problems:
        print("  v переход плоти — состояние блока: face overlay, 4 кромки, приоритет, 16 fade-текстур, TE+renderer")
    return problems


def check_structures_content(pkg):
    print()
    print("17) Структуры «Отпрыски» — личинка, Пасть, кислота, сеть узлов")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["отпрыски: пакет не читается: %s" % e]

    modblocks = files.get("src/main/java/com/carnis/mod/init/ModBlocks.java", b"").decode("utf-8", "replace")
    for needle in ('"abyssal_maw"', '"all_seeing_eye"', '"sentinel_spire"',
                   '"nerve_dome_core"', '"nerve_dome_shell"', '"thorn_whip"',
                   '"thorn_whip_tip"', '"acid_flesh"', '"spire_flesh"', '"gastric_acid"'):
        if needle not in modblocks:
            problems.append("отпрыски: ModBlocks не содержит %s" % needle)

    damage = files.get("src/main/java/com/carnis/mod/init/ModDamageTypes.java", b"").decode("utf-8", "replace")
    if "gastric_acid" not in damage:
        problems.append("отпрыски: ModDamageTypes не регистрирует gastric_acid")
    if "src/main/resources/data/carnis/damage_type/gastric_acid.json" not in files:
        problems.append("отпрыски: нет damage_type/gastric_acid.json")

    moditems = files.get("src/main/java/com/carnis/mod/init/ModItems.java", b"").decode("utf-8", "replace")
    for needle in ('"gastric_acid_bucket"', 'GASTRIC_ACID_BUCKET', 'BROOD_LARVA_SPAWN_EGG'):
        if needle not in moditems:
            problems.append("отпрыски: ModItems не содержит %s" % needle)
    modentities = files.get("src/main/java/com/carnis/mod/init/ModEntities.java", b"").decode("utf-8", "replace")
    if "BROOD_LARVA" not in modentities:
        problems.append("отпрыски: ModEntities не регистрирует BROOD_LARVA")

    larva = files.get("src/main/java/com/carnis/mod/entity/BroodLarvaEntity.java", b"").decode("utf-8", "replace")
    for needle in ("MAX_HEALTH, 14.0", "BuildType", "BroodLarvaEntity"):
        if needle not in larva:
            problems.append("отпрыски: BroodLarvaEntity не содержит %s" % needle)

    net = files.get("src/main/java/com/carnis/mod/world/HiveNetwork.java", b"").decode("utf-8", "replace")
    for needle in ("MAW", "ALL_SEEING_EYE", "DOME", "SPIRE", "WHIP", "nearestLoadedAny"):
        if needle not in net:
            problems.append("отпрыски: HiveNetwork не знает %s" % needle)

    maw = files.get("src/main/java/com/carnis/mod/block/entity/AbyssalMawBlockEntity.java", b"").decode("utf-8", "replace")
    if "extends StomachPoolBlockEntity" not in maw:
        problems.append("отпрыски: AbyssalMawBlockEntity не наследник StomachPoolBlockEntity")

    ce = files.get("src/main/java/com/carnis/mod/event/CarnisEvents.java", b"").decode("utf-8", "replace")
    for needle in ("ABYSSAL_MAW", "ALL_SEEING_EYE", "SENTINEL_SPIRE", "NERVE_DOME_CORE", "THORN_WHIP"):
        if needle not in ce:
            problems.append("отпрыски: взрывной иммунитет не знает %s" % needle)

    cfg = files.get("src/main/java/com/carnis/mod/config/CarnisConfig.java", b"").decode("utf-8", "replace")
    for needle in ("brood_larva_cost", "brood_larva_cap", "gastric_acid_damage",
                   "abyssal_maw_larva_interval", "abyssal_maw_larva_cap", "thorn_whip_radius"):
        if needle not in cfg:
            problems.append("отпрыски: CarnisConfig не содержит %s" % needle)

    heart = files.get("src/main/java/com/carnis/mod/block/entity/PulsingHeartBlockEntity.java", b"").decode("utf-8", "replace")
    for needle in ("maybeSpawnBroodLarva", "NextBroodSpawn", "ModEntities.BROOD_LARVA"):
        if needle not in heart:
            problems.append("отпрыски: сердце не порождает личинку (%s)" % needle)

    if "src/main/resources/assets/carnis/geo/entity/brood_larva.geo.json" not in files:
        problems.append("отпрыски: нет geo/entity/brood_larva.geo.json")
    if "src/main/resources/assets/carnis/animations/entity/brood_larva.animation.json" not in files:
        problems.append("отпрыски: нет анимации личинки")

    if not problems:
        print("  v отпрыски: личинка, Пасть, кислота, узлы сети, иммунитет, конфиг")
    return problems


def main():
    args = sys.argv[1:]
    pkg = args[0] if args else os.path.join(
        REPO, "01-coder", VERSION, "project-%s-clean.zip" % VERSION)
    if not os.path.exists(pkg):
        print("НЕТ ПАКЕТА: %s" % pkg)
        print("Код 2 — ошибка запуска, а не приговор пакету.")
        return 2

    print("=" * 78)
    print("Приёмка пакета %s — MINOR: «Свежая кровь» (арт-своп, handoff 2026-11-28)" % VERSION)
    print("=" * 78)

    base = os.path.join(REPO, "tools", "accept_3.8.0.py")
    if not os.path.isfile(base):
        print("НЕТ ГЕЙТА 3.8.0: %s" % base)
        print("Код 2 — ошибка запуска.")
        return 2
    import importlib.util
    spec = importlib.util.spec_from_file_location("accept_380_for_3140", base)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.VERSION = VERSION
    # R16/I17: порог «костей в geo существ» поднят с 1 до 12.
    mod.MIN_BONES = 12
    # 3.18.0: базис перекраски — циан (directive Директора 2026-11-28).
    mod.GLOW_CYAN = True
    # 3.18.0: nexus пересдан (43 кости) — из KEEP_IDENTICAL снят;
    # сдача сверяется побайтово в check_artist_handoff (ниже).
    mod.KEEP_IDENTICAL = [p for p in mod.KEEP_IDENTICAL
                          if "cerebral_nexus" not in p]
    # 3.18.0: белый список перекрасок T-3142 (эталон 3.7.2) больше не действует —
    # заменён сверкой SHA256 сдачи Художника (check_artist_handoff).
    mod.RECOLOR_ACCEPTED_372 = {}
    # 3.18.0: принятая линейка A4-p7-IMAGE7 (3.10.1) заменена ре-рендером
    # сдачи Художника 2026-11-28 — побайтовая защита перенесена на 1г.
    mod.ACCEPTED_LAYERS_SKIP = {"A4-p7-IMAGE7"}
    # 3.18.0: силуэт infected_* против 3.10.1 отменён (арт-своп) — блок 5
    # проверяет размеры/альфу/палитру/циан-glowmask; байты — блок 1г.
    mod.IMAGE7_SKIP_SILHOUETTE = True
    # 3.18.0: ожидаемые удаления для наследной проверки дельты к 3.7.2 (1а).
    mod.ALLOW_REMOVED_372 = DELTA_ALLOW_REMOVED
    # 3.18.0: броня flesh_armor обязана быть в пакете (новая сдача)
    if "flesh_armor" not in mod.GEO7:
        mod.GEO7 = list(mod.GEO7) + ["flesh_armor"]

    spec3100 = importlib.util.spec_from_file_location(
        "accept_3100", os.path.join(REPO, "tools", "accept_3.10.0.py"))
    a3100 = importlib.util.module_from_spec(spec3100)
    spec3100.loader.exec_module(a3100)

    # 3.18.0: флора на GeckoLib (neural_moss — новый блок-сущность),
    # hive_eye/flesh_armor — geo/entity с кодом в игре (блок и броня игрока).
    # 3.18.0: список CORE9 живёт в общем модуле accept_3.10.0 (его трогать
    # нельзя), поэтому расширяем здесь: brood_larva (3.17.0) + блок и броня
    # с кодом в игре, чьи geo теперь лежат в geo/entity (hive_eye, flesh_armor).
    a3100.CORE9 = tuple(a3100.CORE9) + ("brood_larva", "hive_eye", "flesh_armor")

    spec3120 = importlib.util.spec_from_file_location(
        "accept_3120", os.path.join(REPO, "tools", "accept_3.12.0.py"))
    a3120 = importlib.util.module_from_spec(spec3120)
    spec3120.loader.exec_module(a3120)

    GROWN_3120 = (
        "src/main/resources/data/carnis/curios/",
        "src/main/resources/data/carnis/patchouli_books/",
        "src/main/resources/assets/carnis/patchouli_books/",
        "src/main/resources/assets/carnis/textures/patchouli/",
        "src/main/resources/assets/carnis/textures/item/",
        "src/main/resources/assets/carnis/models/item/",
        "src/main/resources/data/carnis/recipes/",
        "src/main/resources/data/curios/",
        "src/generated/resources/assets/carnis/lang/",
        "src/main/java/com/carnis/mod/compat/",
        "src/main/java/com/carnis/mod/item/",
        "src/main/java/com/carnis/mod/event/",
        "src/main/java/com/carnis/mod/CarnisMod.java",
        "src/main/java/com/carnis/mod/capability/infection/PlayerInfectionApi.java",
        "src/main/java/com/carnis/mod/init/ModCreativeTabs.java",
        "src/main/java/com/carnis/mod/init/ModItems.java",
    )
    GROWN_3180 = (
        "src/main/java/com/carnis/mod/block/",
        "src/main/java/com/carnis/mod/fluid/",
        "src/main/java/com/carnis/mod/entity/BroodLarvaEntity.java",
        "src/main/java/com/carnis/mod/client/model/",
        "src/main/java/com/carnis/mod/client/renderer/",
        "src/main/resources/assets/carnis/animations/",
        "src/main/resources/assets/carnis/geo/",
        "src/main/resources/assets/carnis/blockstates/",
        "src/main/resources/assets/carnis/models/",
        "src/main/resources/assets/carnis/textures/block/",
        "src/main/resources/assets/carnis/textures/entity/",
        "src/main/resources/assets/carnis/textures/item/",
        "src/main/resources/data/carnis/loot_tables/",
        "src/main/resources/data/carnis/damage_type/",
        "src/main/resources/data/minecraft/tags/",
        "src/main/resources/assets/carnis/patchouli_books/",
        "src/generated/resources/assets/carnis/lang/",
        "src/main/resources/assets/carnis/models/item/",
        "src/main/resources/recipes/",
    )
    GROWN_3140 = (
        "src/main/java/com/carnis/mod/compat/SmartBrainLibBridge.java",
        "src/main/java/com/carnis/mod/compat/sbl/",
        "src/main/java/com/carnis/mod/mixin/",
        "src/main/resources/mixin.carnis.json",
        "src/main/resources/data/carnis/worldgen/",
        "src/main/java/com/carnis/mod/world/",
        "src/main/resources/data/minecraft/dimension/",
        "src/generated/resources/assets/carnis/lang/",
        # 3.14.0: дерево достижений (8 новых + изменённые frame/parent)
        "src/main/resources/data/carnis/advancements/",
        "src/main/resources/data/carnis/tags/",
        "MANIFEST.txt",
        "README.md",
        "build.gradle",
        "gradle.properties",
    )
    grown = tuple(dict.fromkeys(tuple(mod.GROWN_380) + a3100.GROWN_381 + a3100.GROWN_310
                                + GROWN_3120 + GROWN_3140 + GROWN_3180))
    mod.GROWN_380 = grown

    print()
    print("Правила: гейт 3.8.0, версия подменена на %s, MIN_BONES=12, ожидаемый рост — %d путей"
          % (VERSION, len(grown)))
    print()
    _argv_restore = list(sys.argv)
    sys.argv = [sys.argv[0], pkg]
    try:
        base_rc = mod.main()
    finally:
        sys.argv = _argv_restore
    print()
    print("=" * 78)
    print("Итог правил 3.8.0: код %d" % base_rc)

    extra = []
    extra += a3120.check_patchouli_journal(pkg)
    extra += a3120.check_curios_gear(pkg)
    extra += check_optional_deps(pkg)
    extra += check_versions(pkg)
    extra += check_delta_3180(pkg)
    extra += check_artist_handoff(pkg)
    extra += check_nexus_safe_spawn(pkg)
    extra += check_sbl_pilot(pkg)
    extra += check_abandoned_caves_biome(pkg)
    extra += check_festered_caves_biome(pkg)
    extra += check_advancement_tree(pkg)
    extra += check_flesh_transition(pkg)
    extra += check_structures_content(pkg)
    extra += check_docs_consistency(pkg)
    # 3.18.0: те же циан/неподвижность, что и в core9 — ревизия rev8
    # пересдала и _b-варианты (тоже циан).
    extra += a3100.check_require_anims(
        pkg,
        cyan_mobs=("cerebral_nexus", "infected_creeper", "infected_creeper_b",
                   "infected_skeleton", "infected_skeleton_b",
                   "infected_spider", "infected_spider_b",
                   "infected_zombie", "infected_zombie_b"),
        required_anims={"cerebral_nexus": ("idle", "death")})
    extra += a3100.check_volume_semantics(pkg)
    extra += a3100.check_core9(pkg,
                               cyan_mobs=("cerebral_nexus", "infected_creeper",
                                          "infected_skeleton", "infected_spider",
                                          "infected_zombie"),
                               required_anims={"cerebral_nexus": ("idle", "death")})
    extra += a3100.check_java_refs(pkg)
    extra += a3100.check_variant_sets(pkg, glow=(0, 255, 255))

    print()
    print("=" * 78)
    if base_rc == 0 and not extra:
        print("ИТОГ: ПРИНЯТО — правила 3.8.0, S4-блоки, MIN_BONES=12, сдача Художника и блоки 3.18.0 пройдены.")
        return 0
    if base_rc != 0 and extra:
        print("ИТОГ: ЕСТЬ РАСХОЖДЕНИЯ — правила 3.8.0 (код %d) и %d блока 3.18.0"
              % (base_rc, len(extra)))
        for e in extra:
            print("  · %s" % e)
        return 1
    if base_rc != 0:
        print("ИТОГ: ЕСТЬ РАСХОЖДЕНИЯ — правила 3.8.0 дали код %d" % base_rc)
        return 1
    print("ИТОГ: ЕСТЬ РАСХОЖДЕНИЯ — правила 3.8.0 пройдены, но блоки 3.18.0 нет: %d"
          % len(extra))
    for e in extra:
        print("  · %s" % e)
    return 1


if __name__ == "__main__":
    sys.exit(main())
