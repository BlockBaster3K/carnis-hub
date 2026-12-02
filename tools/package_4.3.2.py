#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сборка пакета 4.3.2 (zip + внешний манифест).

HOTFIX ПОКАЗА БЛОКОВ (найдено владельцем в игровом тесте 2026-11-30):
* 11 блоковых моделей структур (forge:composite): ключ "parts" → "children"
  (установлен по исходникам Forge 1.20.x, CompositeModel.Loader),
  + item_render_order. Геометрия/текстуры/glowmask без изменений.
* models/item/skystalker_spawn_egg.json (template_spawn_egg) — иконка яйца Небокрыла.
* tooltip.carnis.<id> в en_us/ru_ru: synaptic_pylon, incubation_crucible,
  rib_barricade, spore_tendrils, skystalker_spawn_egg.
Дельта к 4.3.1: 14 файлов ассетов + версионные (gradle.properties, README.md,
MANIFEST.txt) + запись CHANGELOG 4.3.2.

Аргументы:
    src_dir  — каталог-источник пакета (в нём уже лежит MANIFEST.txt-заготовка)
    out_zip  — куда писать zip
    out_manifest — внешний манифест (01-coder/4.3.2/project-4.3.2-clean.manifest.txt)

Правила (совпадают с приёмкой 3.11.1):
    * каталоги в zip — записи с S_IFDIR | 0755; файлы — 0644;
    * метки времени — 1980-01-01 00:00:00 (воспроизводимая сборка);
    * порядок — по пути, сначала каталоги-родители;
    * внешний манифест: sha256  path, сортировка по пути, включает MANIFEST.txt.
"""
import hashlib
import os
import sys
import zipfile
from datetime import datetime

HEADER = "Carnis 4.3.2 release package — source + assets.\n\n"
EPOCH = (1980, 1, 1, 0, 0, 0)


def all_files(root):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            out.append(rel)
    out.sort()
    return out


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_inner_manifest(root):
    rows = ["%s  %s\n" % (sha256_file(os.path.join(root, rel)), rel)
            for rel in all_files(root) if rel != "MANIFEST.txt"]
    manifest = os.path.join(root, "MANIFEST.txt")
    with open(manifest, "w", encoding="utf-8") as f:
        f.write(HEADER)
        f.writelines(rows)
    return manifest


def zip_package(root, out_zip):
    names = all_files(root)
    dirs = set()
    for rel in names:
        parts = rel.split("/")[:-1]
        acc = []
        for part in parts:
            acc.append(part)
            dirs.add("/".join(acc) + "/")
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for d in sorted(dirs):
            info = zipfile.ZipInfo(d, EPOCH)
            info.external_attr = (0o40755 << 16)
            info.create_system = 3
            z.writestr(info, b"")
        for rel in names:
            info = zipfile.ZipInfo(rel, EPOCH)
            info.external_attr = (0o100644 << 16)
            info.create_system = 3
            with open(os.path.join(root, rel), "rb") as f:
                z.writestr(info, f.read())


def build_external_manifest(root, out_manifest):
    rows = sorted(
        "%s  %s\n" % (sha256_file(os.path.join(root, rel)), rel)
        for rel in all_files(root)
    )
    with open(out_manifest, "w", encoding="utf-8") as f:
        f.writelines(rows)


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    root, out_zip, out_manifest = sys.argv[1:]
    if not os.path.isdir(root):
        print("нет каталога-источника:", root)
        return 2
    manifest = build_inner_manifest(root)
    print("внутр. манифест:", manifest)
    build_external_manifest(root, out_manifest)
    print("внешний манифест:", out_manifest)
    zip_package(root, out_zip)
    size = os.path.getsize(out_zip)
    print("zip:", out_zip, size, "Б, sha256:", sha256_file(out_zip))
    return 0


if __name__ == "__main__":
    sys.exit(main())
