#!/usr/bin/env python3
"""Аудит звукового слоя 4.11.0: call-sites, события, громкость с зажимом движка.

Входы (переменные окружения):
  CARNIS_MOD_SRC   — корень java-исходников мода (тег v4.11.0), по умолчанию /tmp/p4110/src/main/java
  CARNIS_P0        — корень assets/carnis Пакета 0 (sounds.json + sounds/), по умолчанию /tmp/pkg0/p0src/...
  CARNIS_CALIB_DATA — каталог с p0_meter.json (вывод `soundlab.py meter`), по умолчанию /tmp/pkg0
  CARNIS_CALIB_OUT — куда писать callsites.json, по умолчанию CARNIS_CALIB_DATA
  CARNIS_MODSOUNDS — ModSounds.java Пакета 0; по умолчанию package_patch из transfer/4110_p0
"""
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.environ.get("CARNIS_MOD_SRC", "/tmp/p4110/src/main/java")
ROOT = os.environ.get("CARNIS_P0", "/tmp/pkg0/p0src/src/main/resources/assets/carnis")
DATA = os.environ.get("CARNIS_CALIB_DATA", "/tmp/pkg0")
OUT = os.environ.get("CARNIS_CALIB_OUT", DATA)
MODSOUNDS = os.environ.get(
    "CARNIS_MODSOUNDS",
    os.path.join(HERE, "..", "..", "transfer", "4110_p0", "package_patch", "src", "main", "java",
                 "com", "carnis", "mod", "init", "ModSounds.java"))

# ── 1. Константы ModSounds → имена событий ────────────────────────────────
ms = open(MODSOUNDS, encoding="utf-8").read()
const2ev = {}
for m in re.finditer(r"RegistryObject<SoundEvent>\s+([A-Z0-9_]+)\s*=\s*\n?\s*registerVariableRangeSound\(\"([^\"]+)\"\)", ms):
    const2ev[m.group(1)] = m.group(2)
print("констант ModSounds:", len(const2ev))

# ── 1b. HiveVoices (Пакет 2): (существо, роль) → константа ModSounds ───────
# Строка перечисления: ИМЯ(ModSounds.A, null, ModSounds.C, ModSounds.D); порядок
# ролей фиксирован — ambient, attack, hurt, death. `null` в строке означает, что
# роли у существа нет. Вызов `HiveVoices.ИМЯ.роль()` в классе существа — такой же
# call-site события, как `ModSounds.КОНСТАНТА.get()`.
ROLES = ("ambient", "attack", "hurt", "death")
voices = {}
_hv = os.path.join(SRC, "com", "carnis", "mod", "entity", "HiveVoices.java")
if os.path.isfile(_hv):
    for m in re.finditer(r"^\s*([A-Z][A-Z0-9_]*)\s*\(([^)]*)\)\s*,", open(_hv, encoding="utf-8").read(), re.M):
        for role, arg in zip(ROLES, [x.strip() for x in m.group(2).split(",")]):
            mm = re.fullmatch(r"ModSounds\.([A-Z0-9_]+)", arg)
            if mm:
                voices[(m.group(1), role)] = mm.group(1)
    print("строк HiveVoices: %d | подключено событий: %d" % (len({k[0] for k in voices}), len(voices)))

# ── 2. Call-sites ─────────────────────────────────────────────────────────
LIT = re.compile(r"^[-+]?\d+(?:\.\d+)?[fF]?$")


def lit(s):
    s = s.strip()
    if LIT.match(s):
        return float(s.rstrip("fF"))
    return None


def split_top(s):
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [x.strip() for x in out]


calls = []
for dp, _dn, fns in os.walk(SRC):
    for fn in fns:
        if not fn.endswith(".java") or fn == "ModSounds.java":
            continue
        p = os.path.join(dp, fn)
        txt = open(p, encoding="utf-8").read()
        rel = os.path.relpath(p, SRC)
        refs = [(m.start(), m.end(), m.group(1), "ModSounds")
                for m in re.finditer(r"ModSounds\.([A-Z0-9_]+)", txt)]
        refs += [(m.start(), m.end(), voices[(m.group(1), m.group(2))], "HiveVoices")
                 for m in re.finditer(r"HiveVoices\.([A-Z0-9_]+)\.([a-z]+)\(\)", txt)
                 if (m.group(1), m.group(2)) in voices]
        for start, end, c, via in sorted(refs):
            a = max(txt.rfind(";", 0, start), txt.rfind("{", 0, start), txt.rfind("}", 0, start)) + 1
            b = txt.find(";", end)
            stmt = " ".join(txt[a:b if b > 0 else end + 200].split())
            line = txt.count("\n", 0, start) + 1
            mode, vol, pitch = "reference", None, None
            sm = re.search(r"SoundSource\.[A-Z_]+,\s*([^,;]+),\s*([^,;)]+)", stmt)
            if "forAmbientAddition(" in stmt:
                mode, vol, pitch = "relative_ambient", 1.0, 1.0
            elif "forUI(" in stmt:
                mode = "ui"
            elif "playLocalSound(" in stmt:
                mode = "client_positional"
                if sm:
                    vol, pitch = lit(sm.group(1)), sm.group(2).strip()
            elif "HiveAmbientSoundInstance(" in stmt:
                mode = "bed_loop"
            elif "playAt(" in stmt:
                mode = "positional"
                args = split_top(stmt[stmt.index("playAt(") + 7: stmt.rindex(")")])
                vol = lit(args[-1]) if args else None
            elif ".playSound(" in stmt:
                mode = "positional"
                if sm:
                    vol, pitch = lit(sm.group(1)), sm.group(2).strip()
            elif re.search(r"getHurtSound|getDeathSound|getAmbientSound|screamSound|getDefaultHitGroundSoundEvent|setSoundEvent", stmt):
                mode = "entity_getter"
            elif stmt.startswith("return "):
                mode = "getter"
            if fn == "HiveVoices.java":
                mode = "voice_table"      # строка таблицы голосов, а не воспроизведение
            calls.append({"const": c, "event": const2ev.get(c), "file": rel, "line": line, "via": via,
                          "mode": mode, "vol": vol, "vol_expr": sm.group(1).strip() if sm else None,
                          "pitch": pitch, "stmt": stmt[:300]})

by_ev = collections.defaultdict(list)
for c in calls:
    if c["event"]:
        by_ev[c["event"]].append(c)

# ── 3. События и файлы ────────────────────────────────────────────────────
sj = json.load(open(os.path.join(ROOT, "sounds.json"), encoding="utf-8"))
meter = {m["path"].split("assets/carnis/sounds/")[-1][:-4]: m
         for m in json.load(open(os.path.join(DATA, "p0_meter.json"), encoding="utf-8"))}


def fpath(name):
    return os.path.join(ROOT, "sounds", name.split(":", 1)[-1] + ".ogg")


def fkey(name):
    return name.split(":", 1)[-1]


def engine(v_json, v_code=1.0):
    """Модель клиента 1.20.1: f = v_json × v_code; радиус = max(f,1) × 16; усиление = clamp(f, 0, 1)."""
    f = v_json * v_code
    return {"f": f, "gain": min(max(f, 0.0), 1.0), "radius": max(f, 1.0) * 16.0}


events = []
for ev, body in sj.items():
    sounds = body["sounds"] if isinstance(body, dict) else body
    files = []
    for s in sounds:
        if isinstance(s, str):
            s = {"name": s}
        m = meter[fkey(s["name"])]
        v = s.get("volume", 1.0)
        if isinstance(v, list):
            v = sum(v) / len(v)
        p = s.get("pitch", 1.0)
        if isinstance(p, list):
            p = sum(p) / len(p)
        files.append({"name": s["name"], "file": m["file"], "rel": fkey(s["name"]),
                      "json_volume": v, "json_pitch": p, "weight": s.get("weight", 1),
                      "stream": bool(s.get("stream", False)), "lufs_m": m["lufs_m_max"], "lufs_i": m["lufs_i"],
                      "tp": m["true_peak_dbtp"], "dur": m["duration_s"],
                      "head": m["head_rms_dbfs"], "end": m["end_rms_dbfs"],
                      "start_dbfs": m["start_dbfs"], "end_dbfs": m["end_dbfs"], "tail_rel_ms": m["tail_rel_ms"]})
    cs = by_ev.get(ev, [])
    modes = sorted({c["mode"] for c in cs})
    vols = [c["vol"] for c in cs if c["vol"] is not None]
    v_code = max(vols) if vols else (1.0 if cs else None)
    events.append({"event": ev, "files": files, "n_files": len(files),
                   "subtitle": (body.get("subtitle") if isinstance(body, dict) else None),
                   "replace": (body.get("replace") if isinstance(body, dict) else None),
                   "calls": cs, "modes": modes, "v_code_max": v_code,
                   "v_code_exprs": sorted({c["vol_expr"] for c in cs if c["vol_expr"]})})

json.dump({"events": events, "calls": calls}, open(os.path.join(OUT, "callsites.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

# ── 4. Сводка ─────────────────────────────────────────────────────────────
print("событий в sounds.json:", len(events), "| событий с call-sites:", sum(1 for e in events if e["calls"]))
mode_cnt = collections.Counter(c["mode"] for c in calls)
print("call-sites по режимам:", dict(mode_cnt))
unreach = [e["event"] for e in events if not e["calls"]]
print("событий без упоминания в коде:", len(unreach))
print("  ", ", ".join(sorted(unreach)))
vcode = collections.Counter(e["v_code_max"] for e in events if e["v_code_max"] not in (None, 1.0))
print("события с объёмом кода ≠ 1.0:", dict(vcode))
for e in events:
    if e["v_code_max"] not in (None, 1.0):
        print("   %-40s v_code=%s exprs=%s modes=%s" % (e["event"], e["v_code_max"], e["v_code_exprs"], e["modes"]))
jv = [(f["json_volume"], e["event"], f["file"]) for e in events for f in e["files"] if f["json_volume"] != 1.0]
print("записи sounds.json с volume ≠ 1.0:", len(jv))
for v, ev, fn in sorted(jv, reverse=True):
    print("   %-40s %-36s v=%.2f" % (ev, fn, v))
pt = [(f["json_pitch"], e["event"], f["file"]) for e in events for f in e["files"] if f["json_pitch"] != 1.0]
print("записи с pitch ≠ 1.0:", len(pt))
for v, ev, fn in sorted(pt, reverse=True)[:40]:
    print("   %-40s %-36s pitch=%s" % (ev, fn, v))
print("stream:", sorted({e["event"] for e in events for f in e["files"] if f["stream"]}))
print("subtitle:", sum(1 for e in events if e["subtitle"]), "| replace:", sum(1 for e in events if e["replace"]))
print("веса (weight ≠ 1):", [(e["event"], f["file"], f["weight"]) for e in events for f in e["files"] if f["weight"] != 1])
