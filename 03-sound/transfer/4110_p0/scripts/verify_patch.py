#!/usr/bin/env python3
"""Independent check of the Package 0 patch against the 4.11.0 reference.

Usage:
    python3 verify_patch.py --ref <unpacked 4.11.0 package> --patch <package_patch dir>

Exit code 0 — every check passed; 1 — at least one check failed.
The audio check needs `numpy` and an ffmpeg build (env `FFMPEG`); without them
it is reported as NOT CHECKED, which is a failure (fail-closed).
"""
import argparse
import json
import os
import re
import subprocess
import sys

REL_JAVA = "src/main/java/com/carnis/mod/init/ModSounds.java"
REL_SJ = "src/main/resources/assets/carnis/sounds.json"
REL_CYST = "src/main/resources/assets/carnis/sounds/entity/incubation_cyst_ambient_01.ogg"
REL_LANG = {
    "en_us": "src/generated/resources/assets/carnis/lang/en_us.json",
    "ru_ru": "src/generated/resources/assets/carnis/lang/ru_ru.json",
}
EXPECTED_FILES = {REL_JAVA, REL_SJ, REL_CYST} | set(REL_LANG.values())
DEAD_CONST = "FLESH_AMALGAM_AMBIENT"
DEAD_EVENT = "flesh_amalgam_ambient"
DEAD_KEY = "carnis.subtitle.flesh_amalgam_ambient"
ORPHAN_KEYS = {
    "carnis.subtitle.amalgam_shuffle",
    "carnis.subtitle.amalgam_slam",
    "carnis.subtitle.hive_spawn_skeleton_whip",
    "carnis.subtitle.hive_spawn_skeleton_blade",
    "carnis.subtitle.hive_spawn_skeleton_bonecrack",
    "carnis.subtitle.spawn_creeper_sac",
    "carnis.subtitle.spawn_creeper_crawl",
    "carnis.subtitle.spawn_creeper_detonate",
}
KEEP_KEYS = {"carnis.research_journal.subtitle", "carnis.subtitle.flamethrower_fire"}
SR = 44100

RE_CONST = re.compile(
    r"RegistryObject\s*<\s*SoundEvent\s*>\s+([A-Z0-9_]+)\s*=\s*[^;]*?\"([^\"]+)\"",
    re.S)

fails = []


def check(ok, text):
    print("  %s %s" % ("ok  " if ok else "FAIL", text))
    if not ok:
        fails.append(text)
    return ok


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def load_json(path):
    return json.loads(read(path))


def decode(path):
    ff = os.environ.get("FFMPEG", "ffmpeg")
    out = subprocess.run(
        [ff, "-v", "quiet", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
        capture_output=True, check=True).stdout
    import numpy as np
    return np.frombuffer(out, dtype=np.float32).astype(np.float64)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--patch", required=True)
    a = ap.parse_args()
    ref, pat = a.ref, a.patch

    print("composition")
    have = set()
    for dp, _dirs, fs in os.walk(pat):
        for f in fs:
            have.add(os.path.relpath(os.path.join(dp, f), pat).replace(os.sep, "/"))
    check(have == EXPECTED_FILES, "patch holds exactly %d files: %s"
          % (len(EXPECTED_FILES), "missing %s / extra %s"
             % (sorted(EXPECTED_FILES - have), sorted(have - EXPECTED_FILES))))

    print("ModSounds.java")
    j_ref, j_pat = read(os.path.join(ref, REL_JAVA)), read(os.path.join(pat, REL_JAVA))
    c_ref = dict(RE_CONST.findall(j_ref))
    c_pat = dict(RE_CONST.findall(j_pat))
    names_ref, names_pat = set(c_ref), set(c_pat)
    added = sorted(names_pat - names_ref)
    removed = sorted(names_ref - names_pat)
    check(len(c_ref) == len(names_ref) == 110, "reference: 110 constants, no duplicates")
    check(len(c_pat) == len(names_pat) == 213, "patch: 213 constants, no duplicates")
    check(removed == [DEAD_CONST], "removed constants: %s" % removed)
    check(len(added) == 104, "added constants: %d" % len(added))
    check(all(n.startswith("INFECTED_") for n in added), "added constants are INFECTED_*")
    check(c_pat.get("FLAMETHROWER_FIRE") == "flamethrower_fire",
          "FLAMETHROWER_FIRE kept (allowlist Z-26 / T-3190)")
    check(j_pat.count("private ModSounds()") == 1
          and j_pat.count("registerVariableRangeSound(String name)") == 1
          and j_pat.rstrip().endswith("}"), "file structure intact")
    check(all((" " + n + " =") in j_pat for n in added), "every added constant is declared")

    print("sounds.json")
    s_ref, s_pat = load_json(os.path.join(ref, REL_SJ)), load_json(os.path.join(pat, REL_SJ))
    check(len(s_ref) == 214 and len(s_pat) == 213, "events: %d -> %d" % (len(s_ref), len(s_pat)))
    check(set(s_ref) - set(s_pat) == {DEAD_EVENT}, "removed events: %s"
          % sorted(set(s_ref) - set(s_pat)))
    check(not (set(s_pat) - set(s_ref)), "no events added")
    same = [e for e in s_pat if s_pat[e] == s_ref[e]]
    check(len(same) == 213, "the other 213 events are unchanged (%d differ)"
          % (213 - len(same)))
    keys = set(c_pat.values())
    check(keys == set(s_pat), "constants <-> events bijection: %d constants, %d events, "
          "difference %s" % (len(keys), len(s_pat), sorted(keys ^ set(s_pat))))
    files = set()
    for body in s_pat.values():
        for s in body.get("sounds", []):
            name = s if isinstance(s, str) else s.get("name", "")
            files.add(name.split(":", 1)[-1] + ".ogg")
    missing = sorted(f for f in files
                     if not os.path.isfile(os.path.join(ref, "src/main/resources/assets/carnis/sounds", f)))
    check(not missing, "all %d referenced files exist in the reference package %s"
          % (len(files), missing))
    on_disk = set()
    root = os.path.join(ref, "src/main/resources/assets/carnis/sounds")
    for dp, _dirs, fs in os.walk(root):
        for f in fs:
            if f.endswith(".ogg"):
                on_disk.add(os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/"))
    check(on_disk == files, "orphan files: %s / dangling refs: %s"
          % (sorted(on_disk - files), sorted(files - on_disk)))

    print("lang")
    langs_ref = {lg: load_json(os.path.join(ref, p)) for lg, p in REL_LANG.items()}
    langs_pat = {lg: load_json(os.path.join(pat, p)) for lg, p in REL_LANG.items()}
    for lg in ("en_us", "ru_ru"):
        r, p = langs_ref[lg], langs_pat[lg]
        add, rem = set(p) - set(r), set(r) - set(p)
        check(len(r) == 633 and len(p) == 728, "%s: %d -> %d keys (633 + 104 - 9)"
              % (lg, len(r), len(p)))
        check(len(add) == 104 and all(k.startswith("carnis.subtitle.infected_") for k in add),
              "%s: +%d keys, all carnis.subtitle.infected_*" % (lg, len(add)))
        check(rem == ORPHAN_KEYS | {DEAD_KEY}, "%s: -%d keys = 8 orphans + key of the removed event"
              % (lg, len(rem)))
        check(all(p[k] == r[k] for k in r if k in p), "%s: values of kept keys unchanged" % lg)
        check(all(k in p for k in KEEP_KEYS), "%s: Patchouli and flamethrower keys kept" % lg)
    check(set(langs_pat["en_us"]) == set(langs_pat["ru_ru"]), "en_us <-> ru_ru key parity")
    subs = {b.get("subtitle") for b in s_pat.values() if isinstance(b, dict)}
    for lg in ("en_us", "ru_ru"):
        lack = sorted(subs - set(langs_pat[lg]))
        check(not lack, "%s: every subtitle of sounds.json has a key (missing %s)" % (lg, lack))
        unused = sorted(k for k in langs_pat[lg]
                        if k.startswith("carnis.subtitle.") and k not in subs)
        check(not unused, "%s: no subtitle key without an event (leftover %s)" % (lg, unused))
    check(all(("carnis.subtitle.infected_%s_ambient" % m) in langs_pat["en_us"]
              for m in ("blaze", "bogged", "breeze", "cave_spider", "creaking", "drowned",
                        "elder_guardian", "endermite", "ghast", "guardian", "hoglin", "husk",
                        "illusioner", "magma_cube", "phantom", "piglin", "piglin_brute",
                        "shulker", "silverfish", "stray", "vex", "warden", "wither",
                        "wither_skeleton", "zoglin", "zombie_villager")),
          "26 mobs x 4 roles present in en_us")

    print("audio (incubation_cyst_ambient_01.ogg)")
    try:
        import numpy as np  # noqa: F401
        y0 = decode(os.path.join(ref, REL_CYST))
        y1 = decode(os.path.join(pat, REL_CYST))
    except Exception as exc:  # noqa: BLE001 - any reason means "not checked"
        check(False, "audio NOT CHECKED: %s" % exc)
        y0 = y1 = None
    if y0 is not None:
        import math
        import numpy as np
        db = lambda v: 20.0 * math.log10(v + 1e-12)  # noqa: E731
        rms = lambda x: math.sqrt(float(np.mean(x ** 2)))  # noqa: E731
        m100, m10 = int(0.1 * SR), int(0.01 * SR)
        seam = lambda y: abs(db(rms(y[:m100])) - db(rms(y[-m100:])))  # noqa: E731
        check(len(y0) == len(y1) == 101429, "length %d -> %d samples (2.3000 s)"
              % (len(y0), len(y1)))
        check(db(float(np.max(np.abs(y1)))) <= -1.20, "peak %.2f dBFS (norm: not above -1.20)"
              % db(float(np.max(np.abs(y1)))))
        core = slice(int(0.5 * SR), len(y0) - int(0.5 * SR))
        corr = float(np.corrcoef(y0[core], y1[core])[0, 1])
        check(corr >= 0.999, "body correlation with the original %.6f" % corr)
        crest0 = db(float(np.max(np.abs(y0)))) - db(rms(y0))
        crest1 = db(float(np.max(np.abs(y1)))) - db(rms(y1))
        check(abs(crest1 - crest0) <= 0.37, "crest %.2f -> %.2f (delta %+.2f, tolerance 0.37)"
              % (crest0, crest1, crest1 - crest0))
        check(seam(y1) <= 1.0, "seam 100 ms %.2f -> %.2f dB (criterion: not above 1.0)"
              % (seam(y0), seam(y1)))
        check(abs(y1[0]) < 1e-3 and abs(y1[-1]) < 1e-3,
              "starts and ends at zero: y[0]=%+.5f y[-1]=%+.5f" % (y1[0], y1[-1]))

    print()
    if fails:
        print("RESULT: %d check(s) FAILED" % len(fails))
        return 1
    print("RESULT: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
