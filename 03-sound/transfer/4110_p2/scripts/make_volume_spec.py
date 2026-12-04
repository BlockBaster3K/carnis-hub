#!/usr/bin/env python3
"""Спека громкостей Пакета 2 для гейта `tools/volume_effective_check.py`.

Зачем. Спека Пакета 1 (`volume_spec_4110_p1.json`) описывает 40 событий: у каждого
либо вызов `playSound/playLocalSound` с литералом громкости, либо доказуемое
отсутствие множителя в коде. Пакет 2 меняет код десяти существ, поэтому спеку
надо пересобрать:

  * записи, чей call-site в коде Пакета 2 сохранился, переносятся без изменений;
  * запись, чей call-site исчез (`hive.spawn_death`: скелет больше не играет
    смерть детёныша явным вызовом), ищет другой подтверждаемый вызов; если его нет —
    уходит из спеки в отчёт с причиной;
  * 11 событий с новой громкостью (подключённые наборы) пробуют пройти тем же
    путём. Их маршрут — `HiveVoices.ИМЯ.роль()`, а гейт ищет в вызове имя
    константы `ModSounds`; такой маршрут он не разбирает, поэтому эти события в
    спеку не попадают, а их проверяет `scripts/p2_volume_check.py`.

Запуск (из каталога поставки):
    PYTHONPATH=/tmp/pylibs python3 scripts/make_volume_spec.py \
        --pkg /tmp/work/p2 --tools /tmp/c4110/tools \
        --heard /tmp/work/calib_p2/heard_all.json \
        --proposed /tmp/work/calib_p2/proposal/proposed_volumes.json \
        --callsites /tmp/work/calib_p2/callsites.json \
        --old-spec ../4110_p1/spec/volume_spec_4110_p1.json \
        --out spec/volume_spec_4110_p2.json --report reports/volume_spec_p2.txt
"""
import argparse
import json
import os
import sys

DEFAULT_SETS = ["cave_spider", "silverfish", "endermite", "magma_cube", "vex",
                "warden", "husk", "creaking", "phantom", "stray"]
SOURCE_P2 = ("Пакет 2 «Голоса»: калибровка «что слышит игрок» — final_tables.py "
             "(proposed_volumes.json, heard_all.json) на коде Пакета 2")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg", required=True)
    ap.add_argument("--tools", required=True)
    ap.add_argument("--heard", required=True)
    ap.add_argument("--proposed", required=True)
    ap.add_argument("--callsites", required=True)
    ap.add_argument("--old-spec", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--sets", nargs="*", default=DEFAULT_SETS)
    a = ap.parse_args()

    sys.path.insert(0, a.tools)
    import volume_effective_check as vec  # noqa: E402

    heard = json.load(open(a.heard, encoding="utf-8"))["mod"]
    proposed = json.load(open(a.proposed, encoding="utf-8"))
    old = json.load(open(a.old_spec, encoding="utf-8"))
    old_events = {e["event"]: e for e in old["events"]}
    sj = json.load(open(os.path.join(a.pkg, vec.SJ_REL), encoding="utf-8"))
    calls = {e["event"]: e for e in json.load(open(a.callsites, encoding="utf-8"))["events"]}
    sets = set(a.sets)

    def confirm(ev, ent, v_code):
        """Подтверждает ли гейт множитель записи ent для кода Пакета 2."""
        cs = ent.get("call_site", {})
        try:
            if cs.get("kind") == "no_code_multiplier":
                ok, _pts, why = vec.prove_no_code_multiplier(a.pkg, ev)
                return (ok and abs(v_code - 1.0) < 1e-9), "no_code_multiplier: " + why
            got = vec.call_site_volume(a.pkg, ev, ent)
            return abs(got - v_code) < 1e-9, "call-site %s → %s" % (cs.get("file"), got)
        except (OSError, KeyError, LookupError) as exc:
            return False, str(exc)

    def alternative(ev, v_code):
        """Другой подтверждаемый вызов события в коде Пакета 2 (или None)."""
        cands = [c for c in calls.get(ev, {}).get("calls", [])
                 if c.get("vol") is not None and abs(c["vol"] - v_code) < 1e-9]
        for c in sorted(cands, key=lambda c: c["line"]):
            ent = {"event": ev, "call_site": {"file": "src/main/java/" + c["file"], "volume": v_code}}
            try:
                if abs(vec.call_site_volume(a.pkg, ev, ent) - v_code) < 1e-9:
                    ent["call_site"]["note"] = "вызов %s:%d (%s)" % (c["file"], c["line"], c["vol_expr"])
                    return ent, "вызов %s:%d (%s)" % (c["file"], c["line"], c["vol_expr"])
            except (OSError, KeyError, LookupError):
                continue
        if abs(v_code - 1.0) < 1e-9:
            ok, pts, why = vec.prove_no_code_multiplier(a.pkg, ev)
            if ok:
                return ({"event": ev, "call_site": {"kind": "no_code_multiplier", "volume": None,
                                                    "file": sorted({r for r, _i, _l in pts})[0] if pts else None,
                                                    "note": "множителя в коде нет: " + why}},
                        "no_code_multiplier доказано гейтом")
        return None, "гейт не может подтвердить множитель кода (v_code %s, режимы %s)" % (
            v_code, ",".join(sorted(calls.get(ev, {}).get("modes", []))) or "—")

    events, report = [], []
    kept, covered, uncovered = [], [], []
    for ev in sorted(old_events):
        ent = old_events[ev]
        v_code = heard[ev]["v_code"]
        ok, how = confirm(ev, ent, v_code)
        if ok:
            events.append(ent)
            kept.append(ev)
            report.append("%-34s без изменений — запись спеки Пакета 1 перенесена (%s)" % (ev, how))
            continue
        alt, how2 = alternative(ev, v_code)
        if alt is None:
            uncovered.append((ev, "call-site спеки Пакета 1 в коде Пакета 2 не подтверждён (%s); %s" % (how, how2)))
            report.append("%-34s ВНЕ СПЕКИ: %s" % (ev, how))
            continue
        new = dict(ent)
        new["call_site"] = alt["call_site"]
        new["why"] = (ent.get("why", "") + "; Пакет 2: call-site спеки Пакета 1 (%s) в коде больше нет, "
                      "подтверждён другой — %s" % (ent.get("call_site", {}).get("file"), how2)).lstrip("; ")
        events.append(new)
        covered.append(ev)
        report.append("%-34s call-site заменён: %s" % (ev, how2))

    for ev in sorted(proposed):
        mob = ev[len("entity.infected_"):].rsplit(".", 1)[0] if ev.startswith("entity.infected_") else None
        if mob not in sets:
            continue
        v_code = heard[ev]["v_code"]
        samples = []
        for s in sj[ev]["sounds"]:
            name = s if isinstance(s, str) else s["name"]
            rel = name.split(":", 1)[-1] + ".ogg"
            samples.append((os.path.basename(rel)[:-4], rel))
        final = {f["file"]: f["v_new"] for f in proposed[ev]["files"]}
        if any(rel not in final for _n, rel in samples):
            uncovered.append((ev, "в sounds.json есть сэмплы вне решения калибровки"))
            continue
        eff = {name: round(final[rel] * v_code, 6) for name, rel in samples}
        ent = {"event": ev, "call_site": None}
        if len(set(eff.values())) == 1:
            ent["target"] = next(iter(eff.values()))
        else:
            ent["targets_by_sample"] = eff
        ent["source"] = SOURCE_P2
        ent["why"] = "%s; %s" % (proposed[ev]["action"], proposed[ev]["why"])
        alt, how = alternative(ev, v_code)
        if alt is None:
            uncovered.append((ev, how + "; маршрут через HiveVoices гейт не разбирает"))
            report.append("%-34s ВНЕ СПЕКИ: %s" % (ev, how))
            continue
        ent["call_site"] = alt["call_site"]
        events.append(ent)
        covered.append(ev)
        report.append("%-34s %s" % (ev, how))

    spec = {
        "schema": old["schema"],
        "note": "ТЗ громкостей Пакета 2 (4.11.0-p2) поверх Пакета 1. effective = call_site_volume × sounds.json "
                "volume каждого сэмпла. Записи Пакета 1 перенесены без изменений, кроме событий, чей call-site "
                "в коде Пакета 2 исчез. 11 событий подключённых наборов с новой громкостью идут через "
                "HiveVoices.ИМЯ.роль() — гейт такого маршрута не знает, поэтому они в спеку не входят; их "
                "проверяет scripts/p2_volume_check.py. События с вычисляемой в коде громкостью (hive.ambient*, "
                "hive.pulse, heartbeat_loop, hive.ambient_tonal_stinger, phantom_*, item.bone_scythe.*) в спеку "
                "не входят, как и в Пакете 1.",
        "tolerance": old["tolerance"],
        "targets_mode": old["targets_mode"],
        "declared_multiplier_rule": old["declared_multiplier_rule"],
        "events": events,
    }
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(spec, fh, ensure_ascii=False, indent=1)
        fh.write("\n")

    lines = ["# Спека громкостей Пакета 2: что в неё вошло и что не вошло",
             "# гейт: tools/volume_effective_check.py --pkg <пакет> --spec spec/volume_spec_4110_p2.json", "",
             "событий в спеке: %d — перенесено из спеки Пакета 1 %d, с заменённым call-site %d, новых %d"
             % (len(events), len(kept), len(covered), sum(1 for ev in covered if ev in proposed)),
             "событий вне спеки: %d (см. ниже; их проверяет scripts/p2_volume_check.py)" % len(uncovered), ""]
    lines += report
    lines += ["", "вне спеки:"]
    lines += ["   %-34s %s" % (ev, why) for ev, why in uncovered]
    text = "\n".join(lines) + "\n"
    with open(a.report, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
