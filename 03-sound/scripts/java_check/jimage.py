#!/usr/bin/env python3
"""Разбор jimage (lib/modules JRE) и выгрузка .class в каталог.

  jimage.py MODULES_FILE OUT_DIR [--only java.base,...] [--names FILE]

Формат: заголовок 28 байт (little-endian: magic, version, flags, resource_count,
table_length, locations_size, strings_size), таблица редиректов, таблица смещений
(смещения записей от начала потока записей), поток записей, таблица строк
(строки оканчиваются нулём), затем данные ресурсов.

Запись: последовательность атрибутов; байт тега = (вид << 3) | (число байт значения - 1),
значение — big-endian целое; для модуля и расширения это смещение в таблице строк.
Байт 0x00 завершает запись.
"""
import os
import struct
import sys
import zlib

MAGIC = 0xCAFEDADA
ATTR_MODULE, ATTR_PARENT, ATTR_BASE, ATTR_EXTENSION, ATTR_OFFSET, ATTR_COMPRESSED, ATTR_UNCOMPRESSED = range(1, 8)


class JImage:
    def __init__(self, path):
        with open(path, "rb") as fh:
            self.d = fh.read()
        d = self.d
        magic, version, flags, res_count, table_len, loc_size, str_size = struct.unpack_from("<7I", d, 0)
        if magic != MAGIC:
            raise ValueError("не jimage: magic=%08x" % magic)
        self.version, self.flags, self.res_count, self.table_len = version, flags, res_count, table_len
        self.redirect_off = 28
        self.offsets_off = 28 + 4 * table_len
        self.loc_off = 28 + 8 * table_len
        self.str_off = self.loc_off + loc_size
        self.index_end = self.str_off + str_size

    def string(self, off):
        d = self.d
        p = self.str_off + off
        if p < self.str_off or p >= self.index_end:
            return None
        e = d.index(b"\x00", p)
        return d[p:e].decode("utf-8", "replace")

    def location(self, off):
        d = self.d
        p = off
        attrs = {}
        while True:
            n = d[p]
            p += 1
            if n == 0:
                break
            kind = n >> 3
            size = (n & 7) + 1
            attrs[kind] = int.from_bytes(d[p:p + size], "big")
            p += size
        return attrs

    def entries(self):
        out = []
        for i in range(self.table_len):
            off = struct.unpack_from("<I", self.d, self.offsets_off + 4 * i)[0]
            if off == 0:
                continue
            a = self.location(self.loc_off + off)
            if ATTR_MODULE not in a or ATTR_BASE not in a or ATTR_PARENT not in a:
                continue
            name = "/" + self.string(a[ATTR_MODULE]) + "/" + self.string(a[ATTR_PARENT]) + "/" + self.string(a[ATTR_BASE])
            ext = self.string(a.get(ATTR_EXTENSION, 0)) or ""
            if ext:
                name += "." + ext
            out.append((name, a.get(ATTR_OFFSET, 0), a.get(ATTR_COMPRESSED, 0), a.get(ATTR_UNCOMPRESSED, 0)))
        return out

    def read(self, off, csize, usize):
        if csize <= 0:
            csize = usize
        raw = self.d[self.index_end + off:self.index_end + off + csize]
        if raw[:4] != b"\xfa\xfa\xfe\xca" and csize == usize:
            return raw
        if raw[:4] == b"\xfa\xfa\xfe\xca":
            # заголовок сжатого ресурса (29 байт): magic, сжатый размер (8), несжатый (8), алгоритм, -1, 1; дальше zlib
            comp = int.from_bytes(raw[4:12], "little")
            return zlib.decompress(raw[29:29 + comp])
        return zlib.decompress(raw)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    img = JImage(sys.argv[1])
    out = sys.argv[2]
    only = None
    names_file = None
    args = sys.argv[3:]
    while args:
        a = args.pop(0)
        if a == "--only":
            only = set(args.pop(0).split(","))
        elif a == "--names":
            names_file = args.pop(0)
    ents = img.entries()
    want = None
    if names_file:
        want = set()
        with open(names_file, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    want.add(line)
    n = 0
    for name, off, csize, usize in ents:
        if not name.endswith(".class"):
            continue
        if only is not None and name.split("/")[1] not in only:
            continue
        if want is not None and name not in want:
            continue
        data = img.read(off, csize, usize)
        if data[:4] != b"\xca\xfe\xba\xbe":
            print("плохой ресурс:", name, data[:8].hex())
            continue
        path = os.path.join(out, *name.split("/")[2:])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
        n += 1
    print(f"записей: {len(ents)}, классов выгружено: {n}, сжатие: {bool(img.flags & 1)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
