#!/usr/bin/env python3
"""Собирает `sounds.json` Пакета 1: громкости из калибровки и очиститель без потока.

Правила (в порядке применения):
  1. Каждое событие из `proposed_volumes.json` (вывод `final_tables.py`): у каждой
     записи ставится `volume` = `v_new`. Ключ добавляется после `name`, если его
     не было; записи без `volume` со значением 1,0 не трогаются.
  2. События, у которых файл поднят в этом пакете (`op: gain` в отчёте сборщика):
     `volume` = min(v_нужно, 1,0) из `heard_all.json`. Подъём файла считался для
     volume 1,0, поэтому оставлять прежний множитель нельзя — событие ушло бы
     ниже цели на величину (1,0 − volume).
  3. `--stream-off`: у записей события `stream: true` → `false`.

Больше ничего не меняется: набор событий, файлов, `pitch`, `weight`, `subtitle`
и порядок ключей остаются как в исходном файле. Файл пишется тем же форматом
(2 пробела, без завершающего перевода строки), поэтому в diff видны только
изменённые строки.

Запуск:
    python3 p1_apply_volumes.py --sounds <sounds.json Пакета 0> --out <куда> \\
        --proposed proposed_volumes.json --heard heard_all.json \\
        --build files_a.json [--stream-off item.purifier.loop] [--report out.json]
"""
import argparse
import json


def set_volume(sounds, rel, v):
    """Ставит volume в записи с файлом rel; возвращает (было, стало) или None.

    Запись-строка ("carnis:hive/x") при volume ≠ 1,0 становится объектом
    {"name": …, "volume": …}; порядок ключей в объекте сохраняется, новый ключ
    встаёт сразу после name.
    """
    for i, rec in enumerate(sounds):
        name = rec if isinstance(rec, str) else rec["name"]
        if name.split(":", 1)[-1] != rel:
            continue
        if isinstance(rec, str):
            if abs(v - 1.0) < 1e-9:
                return None
            sounds[i] = {"name": rec, "volume": v}
            return 1.0, v
        old = float(rec.get("volume", 1.0))
        if abs(old - v) < 1e-9:
            return None
        if "volume" in rec:
            rec["volume"] = v
        else:
            items = list(rec.items())
            rec.clear()
            rec[items[0][0]] = items[0][1]
            rec["volume"] = v
            for k, val in items[1:]:
                rec[k] = val
        return old, v
    raise SystemExit("в sounds.json нет записи файла %s" % rel)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sounds", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--proposed", required=True)
    ap.add_argument("--heard", required=True)
    ap.add_argument("--build", required=True)
    ap.add_argument("--stream-off", nargs="*", default=[])
    ap.add_argument("--report")
    a = ap.parse_args()

    sj = json.load(open(a.sounds, encoding="utf-8"))
    proposed = json.load(open(a.proposed, encoding="utf-8"))
    heard = json.load(open(a.heard, encoding="utf-8"))["mod"]
    gained = {r["file"][:-4]: sum(o["db"] for o in r["ops"] if o["op"] == "gain")
              for r in json.load(open(a.build, encoding="utf-8"))
              if any(o["op"] == "gain" for o in r["ops"])}

    changes = []
    for ev, d in proposed.items():
        for f in d["files"]:
            ch = set_volume(sj[ev]["sounds"], f["file"][:-4], f["v_new"])
            if ch:
                changes.append({"event": ev, "file": f["file"], "from": ch[0], "to": ch[1], "why": d["action"]})

    for ev, m in heard.items():
        rows = [f for f in m.get("files", []) if f["file"][:-4] in gained]
        if not rows:
            continue
        for f in rows:
            v = round(min(max(f["v_need"], 0.05), 1.0), 2)
            ch = set_volume(sj[ev]["sounds"], f["file"][:-4], v)
            if ch:
                changes.append({"event": ev, "file": f["file"], "from": ch[0], "to": ch[1],
                                "why": "файл поднят на %+.1f дБ" % gained[f["file"][:-4]]})

    for ev in a.stream_off:
        for rec in sj[ev]["sounds"]:
            if isinstance(rec, dict) and rec.get("stream") is True:
                rec["stream"] = False
                changes.append({"event": ev, "file": rec["name"], "from": True, "to": False, "why": "stream"})
            elif isinstance(rec, dict) and "stream" in rec:
                rec["stream"] = False

    text = json.dumps(sj, indent=2, ensure_ascii=False)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(text)
    if a.report:
        json.dump(changes, open(a.report, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    evs = {c["event"] for c in changes}
    vol = [c for c in changes if c["why"] != "stream"]
    print("изменено записей: %d в %d событиях (volume: %d, stream: %d)" % (
        len(changes), len(evs), len(vol), len(changes) - len(vol)))
    print("вверх: %d, вниз: %d, без изменения: %d" % (
        sum(c["to"] > c["from"] for c in vol), sum(c["to"] < c["from"] for c in vol),
        sum(c["to"] == c["from"] for c in vol)))
    for c in changes:
        if c["why"] != "v_json":
            print("   %-34s %-44s %s → %s  (%s)" % (c["event"], c["file"], c["from"], c["to"], c["why"]))


if __name__ == "__main__":
    main()
