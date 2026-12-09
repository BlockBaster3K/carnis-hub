#!/usr/bin/env python3
"""Догрузить супертипы JDK-классов, которых нет в SDK teavm-javac.

  fetch_jdk_closure.py [/tmp/jdksrc2] [--max 6]
Берёт исходники из /tmp/jdksrc2, разбирает extends/implements (gen_headers.transform)
и докачивает те супертипы, которых нет ни в SDK, ни в уже скачанных файлах.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_headers as G
from fetch_jdk import fetch, guess

SDK = {n.replace("/", ".").replace("$", ".") for n in json.load(open("/tmp/work/sdk_classes.json"))}


def have(root, fqn):
    return os.path.exists(os.path.join(root, fqn.replace(".", "/") + ".java"))


def candidates(run, pkg, single, ondemand):
    """Кандидаты полного имени в порядке убывания вероятности."""
    parts = run.split(".")
    out = []
    if parts[0][:1].islower():
        out.append(run)
        return out
    first = parts[0]
    rest = parts[1:]
    tail = ("." + ".".join(rest)) if rest else ""
    base = single.get(first)
    if base is not None:
        out.append(base + tail)
        return out
    if pkg:
        out.append(pkg + "." + first + tail)
    if not rest:
        out.append("java.lang." + first)
    for p in ondemand:
        out.append(p + "." + first + tail)
    return out


def main():
    root = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/jdksrc2"
    max_iter = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 6
    miss_cache = "/tmp/work/jdk_fetch_miss.json"
    failed = set(json.load(open(miss_cache))) if os.path.exists(miss_cache) else set()
    for it in range(max_iter):
        missing = {}
        for dp, dn, fn in os.walk(root):
            for f in sorted(fn):
                if not f.endswith(".java"):
                    continue
                path = os.path.join(dp, f)
                rel = os.path.relpath(path, root).replace(os.sep, "/")
                try:
                    src = open(path, encoding="utf-8", errors="replace").read()
                    _, sink = G.transform(path, src)
                except Exception as e:          # noqa: BLE001 — разбор не наша цель
                    print("   разбор:", rel, "|", str(e)[:100])
                    continue
                pkg = sink["pkg"] or ""
                local = {d["name"] for d in sink["decls"]}
                single = {}
                ondemand = []
                for static, name, star in sink["imports"]:
                    if star and not static:
                        ondemand.append(name)
                    elif not star and not static:
                        single[name.rsplit(".", 1)[-1]] = name
                for ref in sink["refs"]:
                    if ref.get("where") not in ("extends", "implements"):
                        continue
                    run = ref["run"]
                    if run.split(".")[0] in local:
                        continue                      # вложенный тип этого же файла
                    cands = candidates(run, pkg, single, ondemand)
                    if any(c in SDK or have(root, c) for c in cands):
                        continue
                    cands = [c for c in cands if c not in failed]
                    if cands:
                        missing.setdefault(cands[0], (rel, run, cands))
        if not missing:
            print(f"итерация {it + 1}: супертипов для докачки нет")
            break
        print(f"итерация {it + 1}: докачать {len(missing)}", flush=True)
        got = 0
        for fqn, (rel, run, cands) in sorted(missing.items()):
            data = None
            used = None
            for cand in cands:
                path = cand.replace(".", "/") + ".java"
                dst = os.path.join(root, path)
                if os.path.exists(dst):
                    used = cand
                    break
                g = guess(cand)
                order = [g] + [m for m in ("java.base", "java.management", "java.desktop", "jdk.unsupported") if m != g]
                for m in order:
                    data = fetch(path, m)
                    if data is not None:
                        used = cand
                        break
                if used:
                    break
                failed.add(cand)
            if used and data is not None:
                dst = os.path.join(root, used.replace(".", "/") + ".java")
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(dst, "wb") as fh:
                    fh.write(data)
                got += 1
                print("   +", used, flush=True)
            elif not used:
                print("   нет:", run, "из", rel, flush=True)
        json.dump(sorted(failed), open(miss_cache, "w"))
        print(f"   скачано {got}", flush=True)
        if got == 0:
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
