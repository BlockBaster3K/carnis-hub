#!/usr/bin/env python3
"""Apply the Package 0 bank overlay and bring the three bank manifests up to date.

Package 0 replaces one file of the canonical bank, `sounds/entity/incubation_cyst_ambient_01.ogg`
(seam fix). The canonical bank itself is a delivery and is immutable (hub README, rule 1),
so this script is meant to be run by the Lead Integrator on the bank of the next release:
either on a copy of `03-sound/` or in place, as the release procedure prescribes.

Fail-closed: every overlay file must already exist in the bank, and the manifest row of
`MANIFEST_canon_144.txt` must equal the SHA-256 of the file that is being replaced.
Otherwise the script stops without writing anything.

Usage:
    python3 apply_bank_overlay.py --bank <03-sound dir> [--overlay bank_overlay] [--dry-run]

Layout:
    bank_overlay/entity/incubation_cyst_ambient_01.ogg   (path relative to `03-sound/sounds/`)
"""
import argparse
import hashlib
import os
import re
import shutil
import sys

# manifest name -> how the path of a row is written (relative to what)
MANIFESTS = {
    "MANIFEST_canon_144.txt": "sounds/%s",   # relative to 03-sound/
    "SHA256SUMS_all.txt": "%s",              # relative to 03-sound/sounds/
    "MANIFEST_ogg.txt": "%s",                # "<path> | <bytes>"
}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def replace_row(text, name, rel, old_sha, old_size, new_sha, new_size):
    """Return (text, old_row, new_row); (text, None, None) when there is no row."""
    if name == "MANIFEST_ogg.txt":
        pat = re.compile(r"^(%s) \| (\d+)$" % re.escape(rel), re.M)
        m = pat.search(text)
        if not m:
            return text, None, None
        old_row, new_row = m.group(0), "%s | %d" % (rel, new_size)
        return pat.sub(new_row, text, count=1), old_row, new_row
    key = MANIFESTS[name] % rel
    pat = re.compile(r"^([0-9a-f]{64})  (%s)$" % re.escape(key), re.M)
    m = pat.search(text)
    if not m:
        return text, None, None
    old_row, new_row = m.group(0), "%s  %s" % (new_sha, key)
    return pat.sub(new_row, text, count=1), old_row, new_row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", required=True, help="03-sound directory (contains sounds/ and manifests)")
    ap.add_argument("--overlay", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                                      "bank_overlay"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    files = []
    for dp, _dirs, fs in os.walk(a.overlay):
        for f in fs:
            files.append(os.path.relpath(os.path.join(dp, f), a.overlay).replace(os.sep, "/"))
    files.sort()
    if not files:
        print("FAIL: overlay is empty")
        return 1

    # ---- plan (nothing is written before every check has passed)
    plan = []
    for rel in files:
        src = os.path.join(a.overlay, rel)
        dst = os.path.join(a.bank, "sounds", rel)
        if not os.path.isfile(dst):
            print("FAIL: %s is not in the bank" % dst)
            return 1
        old_sha, new_sha = sha(dst), sha(src)
        if old_sha == new_sha:
            print("FAIL: %s already equals the overlay — nothing to do" % rel)
            return 1
        rows = {}
        for name in MANIFESTS:
            mpath = os.path.join(a.bank, name)
            if not os.path.isfile(mpath):
                rows[name] = ("absent", None, None, None)
                continue
            text = open(mpath, encoding="utf-8").read()
            if name == "MANIFEST_canon_144.txt":
                key = MANIFESTS[name] % rel
                m = re.search(r"^([0-9a-f]{64})  %s$" % re.escape(key), text, re.M)
                if not m:
                    print("FAIL: %s has no row for %s" % (name, key))
                    return 1
                if m.group(1) != old_sha:
                    print("FAIL: %s row for %s is %s, bank file is %s — bank was changed elsewhere"
                          % (name, key, m.group(1), old_sha))
                    return 1
            new_text, old_row, new_row = replace_row(
                text, name, rel, old_sha, os.path.getsize(dst), new_sha, os.path.getsize(src))
            if old_row is None:
                print("FAIL: %s has no row for %s" % (name, rel))
                return 1
            rows[name] = ("updated", new_text, old_row, new_row)
        plan.append((rel, src, dst, old_sha, new_sha, rows))
        print("%s:\n    bank   %s  %d B\n    overlay %s  %d B"
              % (rel, old_sha, os.path.getsize(dst), new_sha, os.path.getsize(src)))
        for name, (status, _t, _o, _n) in rows.items():
            print("    %-24s %s" % (name, status))

    if a.dry_run:
        print("dry run: nothing written")
        return 0

    # ---- apply
    for rel, src, dst, old_sha, new_sha, rows in plan:
        shutil.copyfile(src, dst)
        for name, (status, text, _o, _n) in rows.items():
            if status == "updated":
                with open(os.path.join(a.bank, name), "w", encoding="utf-8", newline="") as fh:
                    fh.write(text)

    # ---- verify
    for rel, src, dst, old_sha, new_sha, rows in plan:
        if sha(dst) != new_sha:
            print("FAIL: %s was not replaced" % dst)
            return 1
        for name, (status, _t, old_row, new_row) in rows.items():
            if status != "updated":
                continue
            text = open(os.path.join(a.bank, name), encoding="utf-8").read()
            if new_row not in text or old_row in text:
                print("FAIL: %s row for %s was not updated" % (name, rel))
                return 1
    print("OK: %d file(s) overlaid, manifests updated" % len(plan))
    return 0


if __name__ == "__main__":
    sys.exit(main())
