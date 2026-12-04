#!/usr/bin/env python3
"""Проверка громкостей Пакета 2 вне того, что умеет гейт `volume_effective_check.py`.

Гейт релиза подтверждает множитель кода либо вызовом `playSound/playLocalSound`
с именем константы `ModSounds` в аргументах, либо доказуемым отсутствием множителя.
Голоса Пакета 2 идут через `HiveVoices.ИМЯ.роль()`, поэтому 11 событий с новой
громкостью и `hive.spawn_death` (его явный вызов у скелета исчез) в спеку не входят.
Здесь — полная сверка:

  1. `sounds.json` Пакета 2 против Пакета 1: изменены только `volume` и только у
     событий десяти наборов; каждое значение равно решению калибровки
     (`proposed_volumes.json` прогона на коде Пакета 2); больше ничего не меняется
     (набор событий, файлов, `pitch`, `weight`, `subtitle`, `stream`, порядок ключей);
  2. маршрут `HiveVoices`: 10 строк, 29 подключённых событий, у каждого есть вызов
     в классе существа; вызов — либо `return` из геттера (множителя нет), либо
     `playSound` с литералом `1.0F`; множитель калибровки `v_code` равен 1,0;
  3. `hive.spawn_death`: громкости те же, что в Пакете 1, а в коде у константы
     остались только возврат из геттера `HiveEntity` и поле запасного набора
     `Wave2Sounds` — множителя нет, `v_code` = 1,0;
  4. Java Пакета 2 отличается от Пакета 1 ровно в десяти файлах и одним новым;
  5. отчёт: события вне спеки гейта с их множителем и режимом вызова.

Запуск (из каталога поставки):
    PYTHONPATH=/tmp/pylibs python3 scripts/p2_volume_check.py \
        --pkg /tmp/work/p2 --prev /tmp/work/p1 --heard /tmp/work/calib_p2/heard_all.json \
        --proposed /tmp/work/calib_p2/proposal/proposed_volumes.json \
        --callsites /tmp/work/calib_p2/callsites.json --spec spec/volume_spec_4110_p2.json \
        --report reports/p2_volume_check.txt
"""
import argparse
import json
import os
import re
import sys

DEFAULT_SETS = ["cave_spider", "silverfish", "endermite", "magma_cube", "vex",
                "warden", "husk", "creaking", "phantom", "stray"]
JAVA = "src/main/java/"
ENTITY = "com/carnis/mod/entity/"
PATCHED = ["BiomassMaggotEntity.java", "BroodLarvaEntity.java", "CarnisSkystalkerEntity.java",
           "CerebralNexusEntity.java", "HiveSentinelEntity.java", "InfectedCreeperEntity.java",
           "InfectedSkeletonEntity.java", "InfectedSpiderEntity.java", "InfectedZombieEntity.java",
           "ParasiticTendrilEntity.java"]
NEW = ["HiveVoices.java"]
ROLES = ("ambient", "attack", "hurt", "death")


def norm(rec):
    """Запись-строка «carnis:hive/x» — это {"name": …} без volume."""
    return {"name": rec} if isinstance(rec, str) else dict(rec)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg", required=True)
    ap.add_argument("--prev", required=True)
    ap.add_argument("--heard", required=True)
    ap.add_argument("--proposed", required=True)
    ap.add_argument("--callsites", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--sets", nargs="*", default=DEFAULT_SETS)
    a = ap.parse_args()

    rel_sj = "src/main/resources/assets/carnis/sounds.json"
    sj = json.load(open(os.path.join(a.pkg, rel_sj), encoding="utf-8"))
    sj0 = json.load(open(os.path.join(a.prev, rel_sj), encoding="utf-8"))
    heard = json.load(open(a.heard, encoding="utf-8"))["mod"]
    proposed = json.load(open(a.proposed, encoding="utf-8"))
    calls = {e["event"]: e for e in json.load(open(a.callsites, encoding="utf-8"))["events"]}
    spec_events = {e["event"] for e in json.load(open(a.spec, encoding="utf-8"))["events"]}
    sets = set(a.sets)

    out, bad = [], []

    def say(line=""):
        out.append(line)

    def check(ok, text):
        say("  [%s] %s" % ("ок" if ok else "ПРОВАЛ", text))
        if not ok:
            bad.append(text)

    # ── 1. sounds.json против решения ────────────────────────────────────────
    say("1. sounds.json Пакета 2 против Пакета 1 и решения калибровки")
    check(set(sj) == set(sj0), "набор событий тот же (%d)" % len(sj))
    want = {}
    for ev, d in proposed.items():
        if ev.startswith("entity.infected_") and ev[len("entity.infected_"):].rsplit(".", 1)[0] in sets:
            for f in d["files"]:
                want[(ev, f["file"][:-4])] = f["v_new"]

    changed_events, other, n_vol, n_stream = set(), [], 0, 0
    for ev in sj:
        s1, s0 = sj[ev]["sounds"], sj0[ev]["sounds"]
        if len(s1) != len(s0) or {k: v for k, v in sj[ev].items() if k != "sounds"} != \
                {k: v for k, v in sj0[ev].items() if k != "sounds"}:
            other.append("%s: изменился состав записи или её поля" % ev)
            continue
        for r1, r0 in zip(s1, s0):
            d1, d0 = norm(r1), norm(r0)
            rel = d1["name"].split(":", 1)[-1]
            if d1["name"] != d0["name"]:
                other.append("%s/%s: имя изменилось" % (ev, rel))
                continue
            v1, v0 = float(d1.get("volume", 1.0)), float(d0.get("volume", 1.0))
            if v1 != v0:
                n_vol += 1
                changed_events.add(ev)
                w = want.get((ev, rel))
                if w is None or abs(w - v1) > 1e-9:
                    other.append("%s/%s: volume %s → %s, решения нет (ожидалось %s)" % (ev, rel, v0, v1, w))
            if [(k, v) for k, v in d1.items() if k not in ("volume", "stream")] != \
                    [(k, v) for k, v in d0.items() if k not in ("volume", "stream")]:
                other.append("%s/%s: изменились другие ключи или их порядок" % (ev, rel))
            if d1.get("stream") != d0.get("stream"):
                n_stream += 1
                changed_events.add(ev)
                other.append("%s/%s: stream %s → %s" % (ev, rel, d0.get("stream"), d1.get("stream")))

    def volume_of(ev, rel):
        for r in sj[ev]["sounds"]:
            if norm(r)["name"].split(":", 1)[-1] == rel:
                return float(norm(r).get("volume", 1.0))
        return None

    missing = ["%s/%s: решение не применено (в пакете %s, решение %s)" % (ev, rel, volume_of(ev, rel), v)
               for (ev, rel), v in sorted(want.items())
               if volume_of(ev, rel) is None or abs(volume_of(ev, rel) - v) > 1e-9]
    check(not other and not missing and n_stream == 0 and n_vol == len(want),
          "изменено записей volume: %d в %d событиях, stream: %d; расхождений с решением: %d"
          % (n_vol, len(changed_events), n_stream, len(other) + len(missing)))
    for x in other + missing:
        say("      x " + x)

    # ── 2. маршрут HiveVoices ────────────────────────────────────────────────
    say("2. Маршрут HiveVoices: множитель кода равен 1,0 у всех подключённых голосов")
    ent_dir = os.path.join(a.pkg, JAVA, ENTITY)
    ms = open(os.path.join(a.pkg, JAVA, "com/carnis/mod/init/ModSounds.java"), encoding="utf-8").read()
    const2ev = dict(re.findall(
        r"RegistryObject<SoundEvent>\s+([A-Z0-9_]+)\s*=\s*\n?\s*registerVariableRangeSound\(\"([^\"]+)\"\)", ms))
    hv = open(os.path.join(ent_dir, "HiveVoices.java"), encoding="utf-8").read()
    table = {}
    for m in re.finditer(r"^\s*([A-Z][A-Z0-9_]*)\s*\(([^)]*)\)\s*,", hv, re.M):
        row = {}
        for role, arg in zip(ROLES, [x.strip() for x in m.group(2).split(",")]):
            mm = re.fullmatch(r"ModSounds\.([A-Z0-9_]+)", arg)
            if mm:
                row[role] = (mm.group(1), const2ev.get(mm.group(1)))
        table[m.group(1)] = row
    connected = {(who, role): ev for who, row in table.items() for role, (_c, ev) in row.items()}
    check(len(table) == 10 and len(connected) == 29 and all(ev for ev in connected.values()),
          "строк HiveVoices: %d, подключённых событий: %d" % (len(table), len(connected)))

    uses = {}
    problems = []
    for fn in sorted(os.listdir(ent_dir)):
        if not fn.endswith(".java") or fn == "HiveVoices.java":
            continue
        txt = open(os.path.join(ent_dir, fn), encoding="utf-8").read()
        for m in re.finditer(r"HiveVoices\.([A-Z0-9_]+)\.([a-z]+)\(\)", txt):
            who, role = m.group(1), m.group(2)
            ev = connected.get((who, role))
            if ev is None:
                problems.append("%s: HiveVoices.%s.%s() — такой строки или роли в таблице нет" % (fn, who, role))
                continue
            s = max(txt.rfind(";", 0, m.start()), txt.rfind("{", 0, m.start()), txt.rfind("}", 0, m.start())) + 1
            e = txt.find(";", m.end())
            stmt = " ".join(txt[s:e if e > 0 else m.end() + 200].split())
            line = txt.count("\n", 0, m.start()) + 1
            if ".playSound(" in stmt or ".playLocalSound(" in stmt:
                sm = re.search(r"SoundSource\.[A-Z_]+,\s*([0-9.]+)F", stmt)
                if sm is None or abs(float(sm.group(1)) - 1.0) > 1e-9:
                    problems.append("%s:%d: явный вызов без литерала 1.0F — %s" % (fn, line, stmt[:120]))
                    kind = "positional"
                else:
                    kind = "positional 1.0F"
            elif stmt.startswith("return "):
                kind = "getter"
            else:
                problems.append("%s:%d: неизвестный маршрут — %s" % (fn, line, stmt[:120]))
                kind = "?"
            uses.setdefault(ev, []).append("%s:%d (%s)" % (fn, line, kind))
    never = sorted(ev for ev in connected.values() if ev not in uses)
    check(not problems and not never,
          "вызовов в классах существ: %d у %d событий; событий без вызова: %d; непонятных маршрутов: %d"
          % (sum(len(v) for v in uses.values()), len(uses), len(never), len(problems)))
    for x in problems + ["без вызова: " + ev for ev in never]:
        say("      x " + x)
    vcode_bad = sorted(ev for ev in connected.values() if abs(heard[ev]["v_code"] - 1.0) > 1e-9)
    check(not vcode_bad, "v_code калибровки равен 1,0 у всех %d подключённых событий" % len(connected))
    for ev in vcode_bad:
        say("      x %s: v_code %s" % (ev, heard[ev]["v_code"]))
    check(not changed_events - set(connected.values()),
          "громкость менялась только у подключённых событий (%d из %d)" % (len(changed_events), len(connected)))

    # ── 3. hive.spawn_death вне спеки ────────────────────────────────────────
    say("3. hive.spawn_death (вне спеки Пакета 2): громкости Пакета 1, множителя в коде нет")
    same = [norm(r).get("volume", 1.0) == norm(r0).get("volume", 1.0) for r, r0 in zip(sj["hive.spawn_death"]["sounds"],
                                                                                    sj0["hive.spawn_death"]["sounds"])]
    uses_death = []
    for dp, _dirs, fs in os.walk(os.path.join(a.pkg, JAVA)):
        for f in fs:
            if not f.endswith(".java") or f == "ModSounds.java":
                continue
            txt = open(os.path.join(dp, f), encoding="utf-8").read()
            for m in re.finditer(r"ModSounds\.HIVE_SPAWN_DEATH\b", txt):
                s = max(txt.rfind(";", 0, m.start()), txt.rfind("{", 0, m.start()), txt.rfind("}", 0, m.start())) + 1
                e = txt.find(";", m.end())
                stmt = " ".join(txt[s:e if e > 0 else m.end() + 200].split())
                uses_death.append((os.path.basename(f), txt.count("\n", 0, m.start()) + 1, stmt))
    def no_multiplier(stmt):
        """Возврат из геттера или поле запасного набора — множителя нет; всё остальное — нет."""
        if stmt == "return ModSounds.HIVE_SPAWN_DEATH.get()":
            return True
        return "new SoundSet(" in stmt and not re.search(r"play(?:Local)?Sound\(|playAt\(", stmt)

    bad_death = [u for u in uses_death if not no_multiplier(u[2])]
    # запасной набор читается только геттером смерти второй волны
    sw = open(os.path.join(ent_dir, "SecondWaveInfectedEntity.java"), encoding="utf-8").read()
    m = re.search(r"protected SoundEvent getDeathSound\(\) \{\s*return ([^;]+);", sw)
    fallback_getter = m is not None and m.group(1).strip() == "Wave2Sounds.of(baseModelId()).death().get()"
    check(all(same) and not bad_death and fallback_getter and abs(heard["hive.spawn_death"]["v_code"] - 1.0) < 1e-9,
          "громкости те же (%d записей); использований константы в коде: %d, из них с множителем: 0; "
          "запасной набор читается геттером смерти; v_code = %s"
          % (len(same), len(uses_death), heard["hive.spawn_death"]["v_code"]))
    for f, line, stmt in uses_death:
        say("      %s:%d — %s" % (f, line, stmt[:110]))
    for f, line, stmt in bad_death:
        say("      x %s:%d — %s" % (f, line, stmt[:110]))

    # ── 4. Java Пакета 2 против Пакета 1 ─────────────────────────────────────
    say("4. Java Пакета 2 против Пакета 1")
    changed, added = [], []
    for dp, _dirs, fs in os.walk(os.path.join(a.pkg, "src/main/java")):
        for f in fs:
            if not f.endswith(".java"):
                continue
            rel = os.path.relpath(os.path.join(dp, f), os.path.join(a.pkg, "src/main/java")).replace(os.sep, "/")
            p0 = os.path.join(a.prev, "src/main/java", rel)
            if not os.path.isfile(p0):
                added.append(os.path.basename(rel))
            elif open(p0, "rb").read() != open(os.path.join(dp, f), "rb").read():
                changed.append(os.path.basename(rel))
    check(sorted(changed) == sorted(PATCHED) and sorted(added) == sorted(NEW),
          "изменено файлов Java: %d, добавлено: %d %s" % (len(changed), len(added), sorted(added)))

    # ── 5. события вне спеки гейта ───────────────────────────────────────────
    say("5. События с изменённой громкостью, которые гейт не проверяет (множитель — из калибровки и п. 2–3)")
    outside = sorted(ev for ev in changed_events if ev not in spec_events)
    for ev in outside:
        c = calls.get(ev, {})
        say("   %-34s v_code %-6s режимы %-34s вызовов %d" % (
            ev, heard[ev]["v_code"], ",".join(sorted(c.get("modes", []))) or "—", len(c.get("calls", []))))
    say("   всего вне спеки: %d из %d событий с изменённой громкостью; ещё вне спеки: %s"
        % (len(outside), len(changed_events), ", ".join(sorted({"hive.spawn_death"} - spec_events))))
    for ev in sorted(set(connected.values()) - changed_events):
        say("   %-34s громкость не менялась (в допуске калибровки)" % ev)

    text = "\n".join(out) + "\n"
    with open(a.report, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
