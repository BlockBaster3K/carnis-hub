#!/usr/bin/env python3
"""Накладывает патч Пакета 2 на пакет Пакета 1 и пересобирает его.

То же, что `4110_p0/scripts/apply_patch.py`, с одним отличием: Пакет 2 добавляет
новый файл (`HiveVoices.java`), поэтому новые записи разрешены — но только явным
флагом `--allow-new` и только внутри `src/main/java/`. Удалять записи по-прежнему
нельзя: набор файлов пакета либо равен исходному, либо расширен ровно патчем.

Пакет несёт внутренний `MANIFEST.txt` с SHA-256 каждого файла, поэтому после
наложения он пересчитывается. Соглашения сборки — как в
`01-coder/4.11.0/verify_combined.py`:

  * записи zip отсортированы по имени, timestamp 2020-01-01, режим 0644, deflate 6;
  * `MANIFEST.txt` = исходная шапка + пустая строка + `sha256  path` для каждого
    другого файла, отсортировано по пути;
  * внешний манифест = `sha256  path` для каждого файла, включая `MANIFEST.txt`.

Запуск:
    python3 apply_patch.py --pkg project-4.11.0-p1.zip --allow-new \
        --patch package_patch --out project-4.11.0-p2.zip \
        --manifest-out project-4.11.0-p2.manifest.txt
"""
import argparse
import hashlib
import os
import sys
import zipfile

DATE = (2020, 1, 1, 0, 0, 0)
NEW_PREFIX = "src/main/java/"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def is_sha_line(line):
    head = line.split("  ", 1)[0]
    return len(head) == 64 and all(c in "0123456789abcdef" for c in head)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg", required=True, help="исходный пакет zip (Пакет 1)")
    ap.add_argument("--patch", required=True, help="каталог package_patch")
    ap.add_argument("--out", required=True, help="пересобранный пакет zip")
    ap.add_argument("--manifest-out", required=True, help="внешний манифест txt")
    ap.add_argument("--allow-new", action="store_true",
                    help="разрешить новые файлы патча (только внутри %s)" % NEW_PREFIX)
    a = ap.parse_args()

    with zipfile.ZipFile(a.pkg) as z:
        entries = [i for i in z.infolist() if not i.is_dir()]
        if len(entries) != len({i.filename for i in entries}):
            print("FAIL: duplicate entry names in %s" % a.pkg)
            return 1
        files = {i.filename: z.read(i) for i in entries}

    overlay = {}
    for dp, _dirs, fs in os.walk(a.patch):
        for f in fs:
            full = os.path.join(dp, f)
            overlay[os.path.relpath(full, a.patch).replace(os.sep, "/")] = full
    if not overlay:
        print("FAIL: patch directory is empty")
        return 1
    unknown = sorted(set(overlay) - set(files))
    if unknown and not a.allow_new:
        print("FAIL: patch files that are not in the package (new files need --allow-new): %s" % unknown)
        return 1
    if unknown and any(not n.startswith(NEW_PREFIX) or not n.endswith(".java") for n in unknown):
        print("FAIL: new files are allowed only as .java under %s: %s"
              % (NEW_PREFIX, [n for n in unknown if not n.startswith(NEW_PREFIX) or not n.endswith(".java")]))
        return 1
    if "MANIFEST.txt" in overlay:
        print("FAIL: MANIFEST.txt is rebuilt by this script and must not be in the patch")
        return 1

    old_manifest = files["MANIFEST.txt"].decode("utf-8")
    lines = old_manifest.split("\n")
    first = next((n for n, ln in enumerate(lines) if is_sha_line(ln)), None)
    if first is None:
        print("FAIL: cannot find the header of MANIFEST.txt")
        return 1
    header = "\n".join(lines[:first])

    changed = sorted(k for k, p in overlay.items() if k in files and files[k] != open(p, "rb").read())
    for k, p in overlay.items():
        with open(p, "rb") as fh:
            files[k] = fh.read()

    files.pop("MANIFEST.txt")
    body = "".join("%s  %s\n" % (sha(v), k) for k, v in sorted(files.items()))
    files["MANIFEST.txt"] = (header + "\n" + body).encode("utf-8")
    manifest_text = "".join("%s  %s\n" % (sha(v), k) for k, v in sorted(files.items()))

    with zipfile.ZipFile(a.out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, files[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    with open(a.manifest_out, "w", encoding="utf-8", newline="") as fh:
        fh.write(manifest_text)

    # та же проверка, что в verify_combined.py: каждая запись равна исходной
    with zipfile.ZipFile(a.out) as z:
        actual = [i for i in z.infolist() if not i.is_dir()]
        if len(actual) != len({i.filename for i in actual}):
            print("FAIL: duplicate entry names in the rebuilt package")
            return 1
        if set(files) != {i.filename for i in actual}:
            print("FAIL: entry set changed")
            return 1
        for entry in actual:
            if files[entry.filename] != z.read(entry):
                print("FAIL: entry %s differs after rebuild" % entry.filename)
                return 1
        if z.read("MANIFEST.txt").decode("utf-8") != header + "\n" + body:
            print("FAIL: MANIFEST.txt does not match the rebuilt package")
            return 1

    print("OK: %d files, %d replaced (%s), %d added (%s)"
          % (len(files), len(changed), ", ".join(changed), len(unknown), ", ".join(unknown)))
    print("    package  %s  %d bytes" % (sha(open(a.out, "rb").read()), os.path.getsize(a.out)))
    print("    MANIFEST %s" % sha(files["MANIFEST.txt"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
