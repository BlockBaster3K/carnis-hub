#!/usr/bin/env python3
"""Накладывает патч Пакета 6 на пакет Пакета 5 и пересобирает его.

То же, что `4110_p5/scripts/apply_patch.py` (соглашения сборки, `MANIFEST.txt`, внешний
манифест), с правилами Пакета 6:

  * патч трогает `src/main/resources/assets/carnis/sounds.json`, файлы `.java` внутри
    `src/main/java/` (только замена: такие файлы обязаны быть в пакете) и файлы
    `sounds/**/*.ogg` внутри `src/main/resources/assets/carnis/` (только новые);
  * новые записи разрешены только явным флагом `--allow-new` и только как `.ogg` внутри
    `src/main/resources/assets/carnis/sounds/`;
  * `--expect-new` — список ожидаемых новых файлов (по одному пути от корня пакета в строке):
    набор новых записей обязан совпасть с ним. Без списка набор не сверяется;
  * `--expect-changed` — список файлов, которые патч обязан заменить (`.java` и `sounds.json`).

Удалять записи по-прежнему нельзя: набор файлов пакета либо равен исходному, либо расширен
ровно патчем. `MANIFEST.txt` в патче быть не должен — он пересчитывается.

Запуск:
    python3 apply_patch.py --pkg project-4.11.0-p5.zip --allow-new \
        --expect-new diff/new_files.txt --expect-changed diff/changed_files.txt \
        --patch package_patch --out project-4.11.0-p6.zip \
        --manifest-out project-4.11.0-p6.manifest.txt
"""
import argparse
import hashlib
import os
import sys
import zipfile

DATE = (2020, 1, 1, 0, 0, 0)
ASSETS = "src/main/resources/assets/carnis/"
SOUNDS = ASSETS + "sounds/"
SOUNDS_JSON = ASSETS + "sounds.json"
JAVA = "src/main/java/"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def is_sha_line(line):
    head = line.split("  ", 1)[0]
    return len(head) == 64 and all(c in "0123456789abcdef" for c in head)


def allowed(rel):
    """Что патч Пакета 6 может класть в пакет: sounds.json, .java (замена), .ogg в sounds/."""
    return rel == SOUNDS_JSON or (rel.startswith(JAVA) and rel.endswith(".java")) \
        or (rel.startswith(SOUNDS) and rel.endswith(".ogg"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg", required=True, help="исходный пакет zip (Пакет 5)")
    ap.add_argument("--patch", required=True, help="каталог package_patch")
    ap.add_argument("--out", required=True, help="пересобранный пакет zip")
    ap.add_argument("--manifest-out", required=True, help="внешний манифест txt")
    ap.add_argument("--allow-new", action="store_true",
                    help="разрешить новые файлы патча (только .ogg внутри %s)" % SOUNDS)
    ap.add_argument("--expect-new", help="файл со списком ожидаемых новых файлов (путь от корня пакета)")
    ap.add_argument("--expect-changed", help="файл со списком файлов, которые патч обязан заменить")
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
    outside = sorted(n for n in overlay if not allowed(n))
    if outside:
        print("FAIL: patch may contain only %s, .java under %s and .ogg under %s: %s"
              % (SOUNDS_JSON, JAVA, SOUNDS, outside))
        return 1
    unknown = sorted(set(overlay) - set(files))
    if unknown and not a.allow_new:
        print("FAIL: patch files that are not in the package (new files need --allow-new): %s" % unknown)
        return 1
    if unknown and any(not (n.startswith(SOUNDS) and n.endswith(".ogg")) for n in unknown):
        print("FAIL: new files are allowed only as .ogg under %s: %s"
              % (SOUNDS, [n for n in unknown if not (n.startswith(SOUNDS) and n.endswith(".ogg"))]))
        return 1
    if a.expect_new:
        expect = {ln.strip() for ln in open(a.expect_new, encoding="utf-8") if ln.strip()}
        if set(unknown) != expect:
            print("FAIL: new files differ from %s: missing %s, unexpected %s"
                  % (a.expect_new, sorted(expect - set(unknown)), sorted(set(unknown) - expect)))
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
    if a.expect_changed:
        expect = {ln.strip() for ln in open(a.expect_changed, encoding="utf-8") if ln.strip()}
        if set(changed) != expect:
            print("FAIL: replaced files differ from %s: missing %s, unexpected %s"
                  % (a.expect_changed, sorted(expect - set(changed)), sorted(set(changed) - expect)))
            return 1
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
