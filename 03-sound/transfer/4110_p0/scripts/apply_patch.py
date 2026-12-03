#!/usr/bin/env python3
"""Overlay the Package 0 patch on the 4.11.0 package and rebuild it.

Helper for the Lead Integrator: the patch itself is only five files, but the
package carries an internal `MANIFEST.txt` with a SHA-256 of every file, so the
package has to be rebuilt after the overlay. This script mirrors the conventions
of `01-coder/4.11.0/verify_combined.py`:

  * zip entries sorted by name, timestamp 2020-01-01, mode 0644, deflate 6;
  * `MANIFEST.txt` = the original header line + blank line + `sha256  path`
    for every other file, sorted by path;
  * external manifest = `sha256  path` for every file, `MANIFEST.txt` included.

Only replacements are allowed: a patch file whose path is not already in the
package is an error, so the script can never add or lose an entry.

Usage:
    python3 apply_patch.py --pkg project-4.11.0-clean.zip \
        --patch package_patch --out project-4.11.0-p0.zip \
        --manifest-out project-4.11.0-p0.manifest.txt
"""
import argparse
import hashlib
import os
import sys
import zipfile

DATE = (2020, 1, 1, 0, 0, 0)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def is_sha_line(line):
    head = line.split("  ", 1)[0]
    return len(head) == 64 and all(c in "0123456789abcdef" for c in head)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg", required=True, help="original package zip")
    ap.add_argument("--patch", required=True, help="package_patch directory")
    ap.add_argument("--out", required=True, help="rebuilt package zip")
    ap.add_argument("--manifest-out", required=True, help="external manifest txt")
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
    if unknown:
        print("FAIL: patch files that are not in the package: %s" % unknown)
        return 1

    old_manifest = files["MANIFEST.txt"].decode("utf-8")
    lines = old_manifest.split("\n")
    first = next((n for n, ln in enumerate(lines) if is_sha_line(ln)), None)
    if first is None:
        print("FAIL: cannot find the header of MANIFEST.txt")
        return 1
    header = "\n".join(lines[:first])

    changed = sorted(k for k, p in overlay.items() if files[k] != open(p, "rb").read())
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

    # same verification as verify_combined.py: every entry equals the source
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

    print("OK: %d files, %d replaced (%s)" % (len(files), len(changed), ", ".join(changed)))
    print("    package  %s  %d bytes" % (sha(open(a.out, "rb").read()), os.path.getsize(a.out)))
    print("    MANIFEST %s" % sha(files["MANIFEST.txt"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
