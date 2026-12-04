#!/usr/bin/env python3
"""Allowlist «задел» для Пакета 2: снимает строки подключённых событий.

`tools/sound_orphans.py` считает событие недостижимым, если константа `ModSounds`
не встречается вне `ModSounds.java`. Пакет 2 подключил 29 событий десяти наборов
через `HiveVoices`, поэтому их строки из allowlist Пакета 0 надо снять — иначе
чекер напечатает их как устаревшие. У оставшихся 11 строк этих наборов причина
меняется: набор подключён к существу, но конкретная роль у него не используется.

Скрипт не держит список констант вручную: подключённые события берутся из
`HiveVoices.java` патча, а существо для оставшейся строки — по набору.

Запуск (из каталога поставки):
    python3 scripts/p2_allowlist.py --base ../4110_p0/allowlist/sound_orphans_allowlist.md \
        --patch package_patch --modsounds /tmp/work/p1/src/main/java/com/carnis/mod/init/ModSounds.java \
        --out allowlist/sound_orphans_allowlist.md --diff-out allowlist/sound_orphans_allowlist.diff
"""
import argparse
import difflib
import os
import re
import sys

ROW = re.compile(r"^(\s*[-*]\s*`)([A-Z][A-Z0-9_]+)(`\s*[\u2014-]\s*)(.+)$")
ROLES = ("ambient", "attack", "hurt", "death")
ROLE_RU = {"AMBIENT": "покой", "ATTACK": "атака", "HURT": "хурт", "DEATH": "смерть"}
WHO_RU = {
    "INFECTED_SPIDER": "заражённому пауку", "MAGGOT": "опарышу", "LARVA": "личинке",
    "TENDRIL": "тендрилу", "SENTINEL": "сторожу", "NEXUS": "церебральному нексусу",
    "INFECTED_ZOMBIE": "заражённому зомби", "INFECTED_CREEPER": "заражённому криперу",
    "SKYSTALKER": "скайсталкеру", "INFECTED_SKELETON": "заражённому скелету",
}
HEADER_OLD = ("**Пополнение 2026-12-03 (Пакет 0 для 4.11.0):** 104 строки `INFECTED_*` — события\n"
              "зарегистрированы вместе с субтитрами, но сущностей, которые их вызывают, в 4.11.0\n"
              "нет. Решение Звука, Директор подтвердил регистрацию спящих событий. Когда вызов\n"
              "появится, строку надо снять — иначе чекер напечатает её как устаревшую.\n")
HEADER_ADD = ("\n**Пакет 2 для 4.11.0 (2026-12-04):** 29 строк сняты — наборы подключены к десяти\n"
              "существам через `HiveVoices`. У оставшихся 11 строк этих наборов причина другая:\n"
              "набор подключён, но роль у существа не используется.\n")
SECTION_OLD = "### Пакет 0 для 4.11.0 — 104 события `entity.infected_*` (2026-12-03)\n"
SECTION_NEW = ("### Пакет 0 для 4.11.0 — 104 события `entity.infected_*` (2026-12-03); "
               "Пакет 2 снял 29 строк (2026-12-04)\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--patch", required=True)
    ap.add_argument("--modsounds", required=True,
                    help="ModSounds.java пакета (в патч Пакета 2 не входит): например "
                         "/tmp/work/p1/src/main/java/com/carnis/mod/init/ModSounds.java")
    ap.add_argument("--out", required=True)
    ap.add_argument("--diff-out", required=True)
    a = ap.parse_args()

    ent = os.path.join(a.patch, "src", "main", "java", "com", "carnis", "mod", "entity")
    ms = open(a.modsounds, encoding="utf-8").read()
    const2ev = dict(re.findall(
        r"RegistryObject<SoundEvent>\s+([A-Z0-9_]+)\s*=\s*\n?\s*registerVariableRangeSound\(\"([^\"]+)\"\)", ms))
    hv = open(os.path.join(ent, "HiveVoices.java"), encoding="utf-8").read()
    connected, mob2who = {}, {}
    for m in re.finditer(r"^\s*([A-Z][A-Z0-9_]*)\s*\(([^)]*)\)\s*,", hv, re.M):
        who = m.group(1)
        for role, arg in zip(ROLES, [x.strip() for x in m.group(2).split(",")]):
            mm = re.fullmatch(r"ModSounds\.([A-Z0-9_]+)", arg)
            if mm:
                connected[mm.group(1)] = (who, role)
                mob2who[mm.group(1)[len("INFECTED_"):].rsplit("_", 1)[0]] = who
    if len(connected) != 29 or len(mob2who) != 10:
        print("FAIL: в HiveVoices %d подключённых событий и %d наборов (ожидалось 29 и 10)"
              % (len(connected), len(mob2who)))
        return 1

    base = open(a.base, encoding="utf-8").read()
    if HEADER_OLD not in base or SECTION_OLD not in base:
        print("FAIL: шапка allowlist не та, что в Пакете 0")
        return 1
    out, removed, reworded = [], [], []
    for line in base.split("\n"):
        m = ROW.match(line)
        if m and m.group(2) in connected:
            removed.append(m.group(2))
            continue
        if m and m.group(2).startswith("INFECTED_"):
            mob, role = m.group(2)[len("INFECTED_"):].rsplit("_", 1)
            if mob in mob2who and role in ROLE_RU:
                line = "%s%s%sзадел Пакета 2: набор подключён к %s, но роль «%s» у него не используется — вызова нет; событие и субтитры зарегистрированы (Пакет 0: %s)" % (
                    m.group(1), m.group(2), m.group(3), WHO_RU[mob2who[mob]], ROLE_RU[role], m.group(4))
                reworded.append(m.group(2))
        out.append(line)
    text = "\n".join(out)
    text = text.replace(HEADER_OLD, HEADER_OLD + HEADER_ADD).replace(SECTION_OLD, SECTION_NEW)

    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(text)
    diff = difflib.unified_diff(base.split("\n"), text.split("\n"), "a/sound_orphans_allowlist.md",
                                "b/sound_orphans_allowlist.md", lineterm="", n=1)
    with open(a.diff_out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(diff) + "\n")
    left = [c for c in reworded]
    print("снято строк: %d; переформулировано: %d; осталось строк: %d"
          % (len(removed), len(reworded), sum(1 for ln in text.split("\n") if ROW.match(ln))))
    print("остались в заделе по наборам Пакета 2: %s" % ", ".join(sorted(left)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
