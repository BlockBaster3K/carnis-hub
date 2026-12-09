#!/usr/bin/env python3
"""Разбор архива классов SDK teavm-javac: список классов, супертипы, абстрактные методы.

Формат: (u2 длина имени)(имя)(u4 длина данных)(class-файл)...
Результат: sdk_classes.json (внутренние имена через '/'), sdk_supers.json (fqn → [fqn супертипов]),
sdk_methods.json (fqn → {"iface": bool, "abstract": bool, "methods": [[имя, дескриптор], ...]}).
"""
import json
import struct
import sys


def parse_class_full(data):
    if data[:4] != b"\xca\xfe\xba\xbe":
        raise ValueError("bad magic")
    pos = 8
    (cp_count,) = struct.unpack_from(">H", data, pos)
    pos += 2
    utf = {}
    cls = {}
    i = 1
    while i < cp_count:
        tag = data[pos]
        pos += 1
        if tag == 1:
            (n,) = struct.unpack_from(">H", data, pos)
            pos += 2
            utf[i] = data[pos:pos + n].decode("utf-8", "replace")
            pos += n
        elif tag == 7:
            (cls[i],) = struct.unpack_from(">H", data, pos)
            pos += 2
        elif tag in (8, 16, 19, 20):
            pos += 2
        elif tag in (3, 4, 9, 10, 11, 12, 17, 18):
            pos += 4
        elif tag in (5, 6):
            pos += 8
            i += 1
        elif tag == 15:
            pos += 3
        else:
            raise ValueError(f"unknown tag {tag}")
        i += 1
    (access, this_i, super_i, if_count) = struct.unpack_from(">HHHH", data, pos)
    pos += 8
    ifs = list(struct.unpack_from(f">{if_count}H", data, pos)) if if_count else []
    pos += 2 * if_count

    def skip_attributes():
        nonlocal pos
        (cnt,) = struct.unpack_from(">H", data, pos)
        pos += 2
        for _ in range(cnt):
            (alen,) = struct.unpack_from(">I", data, pos + 2)
            pos += 6 + alen

    (fcnt,) = struct.unpack_from(">H", data, pos)
    pos += 2
    for _ in range(fcnt):
        pos += 6
        skip_attributes()
    (mcnt,) = struct.unpack_from(">H", data, pos)
    pos += 2
    methods = []
    for _ in range(mcnt):
        (macc, name_i, desc_i) = struct.unpack_from(">HHH", data, pos)
        pos += 6
        skip_attributes()
        methods.append([utf.get(name_i, "?"), utf.get(desc_i, "?"), bool(macc & 0x0400), bool(macc & 0x0008), macc])
    names = [utf.get(cls.get(x)) for x in ([super_i] if super_i else []) + ifs if x]
    return {
        "access": access,
        "super": [x.replace("/", ".") for x in names if x],
        "iface": bool(access & 0x0200),
        "abstract": bool(access & 0x0400),
        "methods": [[m[0], m[1]] for m in methods if m[2] and m[0] not in ("<init>", "<clinit>")],
        "ctors": [[m[1], m[4]] for m in methods if m[0] == "<init>"],
        "all_methods": sorted({m[0] for m in methods if m[0] not in ("<init>", "<clinit>")}),
    }


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "/tmp/work/sdk.bin"
    data = open(src, "rb").read()
    pos = 0
    classes = []
    info = {}
    bad = 0
    while pos + 2 <= len(data):
        (n,) = struct.unpack_from(">H", data, pos)
        pos += 2
        name = data[pos:pos + n].decode("utf-8", "replace")
        pos += n
        (dlen,) = struct.unpack_from(">I", data, pos)
        pos += 4
        blob = data[pos:pos + dlen]
        pos += dlen
        if not name.endswith(".class"):
            bad += 1
            continue
        fqn = name[:-6].replace("/", ".").replace("$", ".")
        classes.append(name[:-6])
        try:
            info[fqn] = parse_class_full(blob)
        except Exception as e:
            bad += 1
    json.dump(sorted(classes), open("/tmp/work/sdk_classes.json", "w"))
    json.dump({k: v["super"] for k, v in info.items()}, open("/tmp/work/sdk_supers.json", "w"))
    json.dump(info, open("/tmp/work/sdk_methods.json", "w"))
    print(f"классов {len(classes)}, разобрано {len(info)}, ошибок {bad}")
    for k in ("java.util.Map", "java.util.SortedMap", "java.util.NavigableMap", "java.util.List", "java.util.Set",
              "java.util.SortedSet", "java.util.SequencedMap", "java.util.SequencedSet", "java.util.SequencedCollection",
              "java.util.Collection", "java.util.Deque", "java.util.Iterator", "java.lang.Comparable", "java.util.Comparator"):
        v = info.get(k)
        print("  ", k, "→", (v["super"], "iface" if v["iface"] else "class", "абстрактных:", [m[0] for m in v["methods"]]) if v else None)


if __name__ == "__main__":
    main()
