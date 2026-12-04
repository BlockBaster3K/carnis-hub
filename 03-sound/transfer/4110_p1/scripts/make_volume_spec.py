#!/usr/bin/env python3
"""Спека громкостей Пакета 1 для гейта `tools/volume_effective_check.py`.

Зачем. Прежняя спека `volume_spec_t3202.json` завязана на прежние `volume`:
Пакет 1 пересчитал громкости по калибровке «что слышит игрок», и 7 из 11 её
событий получили другие множители. Новая спека описывает то, что Пакет 1
действительно ставит: `effective = call_site_volume × volume` для каждого
сэмпла, а цель — решение калибровки (`proposed_volumes.json`, `heard_all.json`,
`headroom.json`), а не слепок `sounds.json` пакета.

Гейт умеет проверять не всё: ему нужен либо вызов `playSound/playLocalSound`
с литералом громкости, либо доказуемое отсутствие множителя в коде. Поэтому в
спеку попадают только события, которые гейт способен проверить, и в отчёте
рядом перечислены остальные с причиной (их проверяет `p1_volume_check.py`).

Правила отбора (событие берётся, только если гейт подтверждает множитель):
  * маркер: общий вызов через переменную в том же файле (`detail,`, `stinger,`);
  * прямой вызов из `callsites.json`, который гейт разбирает и возвращает ровно
    тот множитель, что использовала калибровка (`v_code`); из нескольких
    вызовов берётся самый громкий — именно он стоит в модели «слышно»;
  * `no_code_multiplier`, если калибровка считала множитель равным 1,0 и гейт
    это доказал по коду.
События прежней спеки, которых Пакет 1 не трогал, переносятся без изменений.

Запуск (из каталога поставки):
    PYTHONPATH=/tmp/pylibs python3 scripts/make_volume_spec.py \
        --pkg /tmp/work/p1 --tools /tmp/c4110/tools \
        --heard /tmp/work/calib_p1/heard_all.json --proposed /tmp/work/calib_p1/proposed_volumes.json \
        --callsites /tmp/work/calib_p1/callsites.json \
        --build /tmp/work/files_a.json --old-spec /tmp/c4110/03-sound/spec/volume_spec_t3202.json \
        --out spec/volume_spec_4110_p1.json --report reports/volume_spec_p1.txt
"""
import argparse
import json
import os
import sys

HANDLER = "src/main/java/com/carnis/mod/client/sound/HiveAmbientSoundHandler.java"
MARKERS = {
    "hive.detail_bubbles": "detail,", "hive.detail_creak": "detail,", "hive.detail_flow": "detail,",
    "hive.detail_membrane": "detail,", "hive.detail_scuttle": "detail,",
    "hive.zone_stinger_deep": "stinger,", "hive.zone_stinger_intensify": "stinger,",
    "hive.zone_stinger_release": "stinger,",
}
SOURCE = ("Пакет 1 «Слышно»: калибровка «что слышит игрок» — final_tables.py "
          "(proposed_volumes.json, heard_all.json, headroom.json)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg", required=True)
    ap.add_argument("--tools", required=True)
    ap.add_argument("--heard", required=True)
    ap.add_argument("--proposed", required=True)
    ap.add_argument("--build", required=True)
    ap.add_argument("--callsites", required=True, help="callsites.json калибровки: вызовы и их множители")
    ap.add_argument("--old-spec", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", required=True)
    a = ap.parse_args()

    sys.path.insert(0, a.tools)
    import volume_effective_check as vec  # noqa: E402

    heard = json.load(open(a.heard, encoding="utf-8"))["mod"]
    proposed = json.load(open(a.proposed, encoding="utf-8"))
    old = json.load(open(a.old_spec, encoding="utf-8"))
    old_events = {e["event"]: e for e in old["events"]}
    gained = {r["file"]: sum(o["db"] for o in r["ops"] if o["op"] == "gain")
              for r in json.load(open(a.build, encoding="utf-8")) if any(o["op"] == "gain" for o in r["ops"])}
    sj = json.load(open(os.path.join(a.pkg, vec.SJ_REL), encoding="utf-8"))
    calls = {e["event"]: e for e in json.load(open(a.callsites, encoding="utf-8"))["events"]}

    changed = {}
    for ev, m in heard.items():
        for f in m.get("files", []):
            if f["file"] in gained:
                changed.setdefault(ev, []).append(f["file"])
    candidates = sorted(set(proposed) | set(changed) | set(old_events))

    events, report = [], []
    kept, covered, uncovered = [], [], []
    for ev in candidates:
        m = heard.get(ev)
        if m is None:
            uncovered.append((ev, "нет в калибровке"))
            continue
        v_code = m["v_code"]
        if ev not in proposed and ev not in changed:
            kept.append(ev)
            events.append(dict(old_events[ev]))
            report.append("%-34s без изменений — запись прежней спеки перенесена" % ev)
            continue

        # решение калибровки по каждому файлу события
        final, why = {}, ""
        if ev in proposed:
            for f in proposed[ev]["files"]:
                final[f["file"]] = f["v_new"]
            why = "%s; %s" % (proposed[ev]["action"], proposed[ev]["why"])
        for f in m["files"]:
            if f["file"] in gained:
                final[f["file"]] = round(min(max(f["v_need"], 0.05), 1.0), 2)
                why = "файл поднят на %+.1f дБ (files_a.json), volume = round(v_need, 2)" % gained[f["file"]]
        # все сэмплы события в sounds.json (в т.ч. не тронутые калибровкой)
        samples = []
        for s in sj[ev]["sounds"]:
            name = s if isinstance(s, str) else s["name"]
            rel = name.split(":", 1)[-1] + ".ogg"
            v = 1.0 if isinstance(s, str) else float(s.get("volume", 1.0))
            samples.append((os.path.basename(rel)[:-4], rel, v))
        if any(rel not in final for _n, rel, _v in samples):
            uncovered.append((ev, "в sounds.json есть сэмплы вне решения калибровки"))
            continue

        # ── множитель кода, который гейт способен подтвердить
        cs, how = None, ""
        if ev in MARKERS:
            ent = {"event": ev, "call_site": {"file": HANDLER, "volume": v_code, "arg_marker": MARKERS[ev],
                                              "note": "общий вызов через переменную; событие выбирается в том же файле"}}
            try:
                if abs(vec.call_site_volume(a.pkg, ev, ent) - v_code) < 1e-9:
                    cs, how = ent["call_site"], "маркер %r" % MARKERS[ev]
            except (OSError, KeyError, LookupError):
                pass
        if cs is None:
            cands = [c for c in calls.get(ev, {}).get("calls", [])
                     if c.get("vol") is not None and abs(c["vol"] - v_code) < 1e-9]
            for c in sorted(cands, key=lambda c: c["line"]):
                ent = {"event": ev, "call_site": {"file": "src/main/java/" + c["file"], "volume": v_code}}
                try:
                    if abs(vec.call_site_volume(a.pkg, ev, ent) - v_code) < 1e-9:
                        cs = ent["call_site"]
                        how = "вызов %s:%d (%s)" % (c["file"], c["line"], c["vol_expr"])
                        others = sorted({"%s:%d (%s)" % (x["file"], x["line"], x["vol_expr"])
                                         for x in calls.get(ev, {}).get("calls", []) if x.get("vol") is not None} - {how})
                        if others:
                            cs["other_call_sites"] = others
                        break
                except (OSError, KeyError, LookupError):
                    continue
        if cs is None and abs(v_code - 1.0) < 1e-9:
            ok, pts, why_proof = vec.prove_no_code_multiplier(a.pkg, ev)
            if ok:
                cs = {"kind": "no_code_multiplier", "volume": None,
                      "file": sorted({r for r, _i, _l in pts})[0] if pts else None,
                      "note": "множителя в коде нет: %s" % why_proof}
                how = "no_code_multiplier доказано гейтом"
        if cs is None:
            uncovered.append((ev, "гейт не может подтвердить множитель кода (v_code %s, режимы %s)"
                              % (v_code, ",".join(sorted(calls.get(ev, {}).get("modes", []))))))
            continue

        eff = {name: round(final[rel] * v_code, 6) for name, rel, _v in samples}
        ent = {"event": ev}
        # События с множителем в коде всегда объявляются по сэмплам: гейт
        # volume_double_check.py считает множитель в JSON поверх громкости в коде
        # допустимым только тогда, когда спека задаёт для события per-sample цели.
        # «Множитель в коде» для гейта — любой вызов события с громкостью не 1,0
        # (калибровка же берёт самый громкий вызов, поэтому у pulsing_heart_beat
        # v_code = 1,0 при вызове BroodLarvaEntity с 0,8F).
        code_mult = abs(v_code - 1.0) > 1e-9 or any(
            c.get("vol") is not None and abs(c["vol"] - 1.0) > 1e-9
            for c in calls.get(ev, {}).get("calls", []))
        if len(set(eff.values())) == 1 and not code_mult:
            ent["target"] = next(iter(eff.values()))
        else:
            ent["targets_by_sample"] = eff
        ent["call_site"] = cs
        ent["source"] = SOURCE
        ent["why"] = why
        events.append(ent)
        covered.append(ev)
        report.append("%-34s %-34s v_code %-6s %s" % (
            ev, how, v_code, ("target %.4f" % ent["target"]) if "target" in ent else
            "targets_by_sample " + ", ".join("%s=%.4f" % kv for kv in ent["targets_by_sample"].items())))

    spec = {"schema": "carnis.volume_spec/4",
            "note": "ТЗ громкостей Пакета 1 (4.11.0-p1). effective = call_site_volume × sounds.json volume каждого "
                    "сэмпла. Цели — решение калибровки «что слышит игрок» (final_tables.py), а не слепок "
                    "sounds.json: гейт сверяет пакет с решением. Прежняя volume_spec_t3202.json описывала "
                    "прежние множители и после Пакета 1 неприменима. События с вычисляемой в коде громкостью "
                    "(hive.ambient*, hive.pulse, heartbeat_loop, hive.ambient_tonal_stinger, phantom_*, "
                    "item.bone_scythe.*) и события, чей множитель гейт не разбирает, в спеку не входят — "
                    "их проверяет scripts/p1_volume_check.py.",
            "tolerance": 0.005,
            "targets_mode": "effective",
            "declared_multiplier_rule": "effective = множитель кода × sounds.json volume; события с множителем "
                                        "в коде объявлены по сэмплам (targets_by_sample), как требует "
                                        "tools/volume_double_check.py",
            "events": events}
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(spec, fh, ensure_ascii=False, indent=1)
        fh.write("\n")

    lines = ["# Спека громкостей Пакета 1: что в неё вошло и что не вошло",
             "# гейт: tools/volume_effective_check.py --pkg <пакет> --spec spec/volume_spec_4110_p1.json", "",
             "событий в спеке: %d — изменённых Пакетом 1 и проверяемых гейтом %d, без изменений (из прежней спеки) %d"
             % (len(events), len(covered), len(kept)),
             "событий вне спеки: %d (см. ниже; их проверяет scripts/p1_volume_check.py)" % len(uncovered), ""]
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
