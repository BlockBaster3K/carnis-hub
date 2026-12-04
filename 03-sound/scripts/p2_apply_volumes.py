#!/usr/bin/env python3
"""Собирает `sounds.json` Пакета 2 «Голоса»: громкости подключённых наборов.

Правила:
  1. Берутся только события десяти наборов Пакета 2 (`entity.infected_<моб>.<роль>`,
     моб из `--sets`) из `proposed_volumes.json` (вывод `final_tables.py` на стенде
     «код Пакета 2 + sounds.json Пакета 1»). У каждой записи ставится `volume` = `v_new`.
  2. Остальные предложения калибровки (`--proposed` содержит и события, которые
     Пакет 1 удержал запасом под толпу/сцены) в Пакете 2 не применяются — они
     печатаются в отчёте с причиной.

Больше ничего не меняется: набор событий, файлов, `pitch`, `weight`, `subtitle`,
`stream` и порядок ключей остаются как в исходном файле. Файл пишется тем же
форматом (2 пробела, без завершающего перевода строки), поэтому в diff видны
только изменённые строки.

Запуск:
    python3 p2_apply_volumes.py --sounds <sounds.json Пакета 1> --out <куда> \
        --proposed proposed_volumes.json [--report out.json]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p1_apply_volumes import set_volume  # noqa: E402  (та же функция записи, что в Пакете 1)

DEFAULT_SETS = ["cave_spider", "silverfish", "endermite", "magma_cube", "vex",
                "warden", "husk", "creaking", "phantom", "stray"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sounds", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--proposed", required=True)
    ap.add_argument("--sets", nargs="*", default=DEFAULT_SETS)
    ap.add_argument("--report")
    a = ap.parse_args()

    sj = json.load(open(a.sounds, encoding="utf-8"))
    proposed = json.load(open(a.proposed, encoding="utf-8"))
    sets = set(a.sets)

    changes, skipped = [], []
    for ev, d in proposed.items():
        mine = ev.startswith("entity.infected_") and ev[len("entity.infected_"):].rsplit(".", 1)[0] in sets
        if not mine:
            skipped.append({"event": ev, "action": d["action"], "why": d["why"]})
            continue
        for f in d["files"]:
            ch = set_volume(sj[ev]["sounds"], f["file"][:-4], f["v_new"])
            if ch:
                changes.append({"event": ev, "file": f["file"], "from": ch[0], "to": ch[1],
                                "why": d["action"], "target": d["why"]})
    missing = [ev for ev in sj if ev.startswith("entity.infected_")
               and ev[len("entity.infected_"):].rsplit(".", 1)[0] in sets and ev not in proposed]
    if missing:
        print("внимание: события наборов без предложения (их volume не трогаем): %s" % ", ".join(sorted(missing)))

    text = json.dumps(sj, indent=2, ensure_ascii=False)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(text)
    if a.report:
        json.dump({"changes": changes, "skipped": skipped}, open(a.report, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    print("изменено записей: %d в %d событиях (вверх: %d, вниз: %d)"
          % (len(changes), len({c["event"] for c in changes}),
             sum(c["to"] > c["from"] for c in changes), sum(c["to"] < c["from"] for c in changes)))
    for c in changes:
        print("   %-38s %-40s %s → %s  (%s)" % (c["event"], c["file"], c["from"], c["to"], c["why"]))
    print("предложений вне наборов Пакета 2 (не применены): %d" % len(skipped))
    for s in skipped:
        print("   %-38s %s" % (s["event"], s["action"]))


if __name__ == "__main__":
    main()
