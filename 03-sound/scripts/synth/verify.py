#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сравнение прежнего и нового банка по признакам «материальности».

    PYTHONPATH=/tmp/pylibs python3 -m synth.verify --old .work/p2/sounds --new .work/p3/sounds --out .work/verify

Считает признаки (synth/features.py) для всех файлов обоих банков и отвечает на два вопроса:
  1. сколько файлов выглядят как «просто окрашенный шум»;
  2. насколько файлы одного материала отличаются от файлов другого (точность
     ближайшего соседа «leave-one-out» по меткам материала из манифеста).
"""
import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from synth.features import features  # noqa: E402
from synth.manifest import MANIFEST  # noqa: E402

KEYS = ["flat", "tonal", "sub", "pitch", "mod", "crest"]


def _vec(r):
    return np.array([r["flat"], r["tonal"], np.log(r["cent"]), r["sub"] / 100.0, np.log(r["att"] + 1.0), r["onsets"],
                     r["pitch"], r["mod"], np.log(r["zcr"]), r["crest"], np.log(r["dur"])])


def _one(job):
    path, rel = job
    try:
        r = features(path)
    except Exception as e:  # noqa: BLE001
        r = dict(error=str(e))
    r["rel"] = rel
    return r


def loo_nn(X, labels):
    """Точность «leave-one-out» ближайшего соседа (евклидово расстояние по z-оценкам)."""
    X = (X - X.mean(axis=0)) / (X.std(axis=0) + 1e-9)
    d = np.sqrt(((X[:, None, :] - X[None, :, :]) ** 2).sum(axis=2))
    np.fill_diagonal(d, np.inf)
    nn = np.argmin(d, axis=1)
    lab = np.asarray(labels)
    return float((lab[nn] == lab).mean()), d


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    rels = sorted(MANIFEST)
    res = {}
    for name, root in (("old", a.old), ("new", a.new)):
        cache = os.path.join(a.out, "features_%s.json" % name)
        if os.path.exists(cache):
            res[name] = json.load(open(cache, encoding="utf-8"))
            continue
        jobs = [(os.path.join(root, r), r) for r in rels]
        with ProcessPoolExecutor(max_workers=max(1, a.jobs)) as ex:
            rows = list(ex.map(_one, jobs))
        res[name] = {r["rel"]: r for r in rows}
        json.dump(res[name], open(cache, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(name, "признаки посчитаны:", len(rows), flush=True)
    lines = []
    lines.append("# Сравнение банков: прежний (Пакет 2) и новый (Пакет 3 «Материалы»)\n")
    lines.append("| Признак (медиана по 276 файлам) | Прежний | Новый |")
    lines.append("|---|---|---|")
    for k in ["flat", "tonal", "cent", "sub", "att", "onsets", "pitch", "mod", "zcr", "crest"]:
        mo = float(np.median([res["old"][r][k] for r in rels]))
        mn = float(np.median([res["new"][r][k] for r in rels]))
        lines.append("| %s | %.3f | %.3f |" % (k, mo, mn))
    for name, title in (("old", "Прежний"), ("new", "Новый")):
        rs = [res[name][r] for r in rels]
        noise = [r["rel"] for r in rs if r["flat"] > 0.25 or r["tonal"] < 0.10]
        acc_m, _ = loo_nn(np.array([_vec(r) for r in rs]), [MANIFEST[r][0].__name__ for r in rels])
        acc_d, d = loo_nn(np.array([_vec(r) for r in rs]), [r.split("/")[0] for r in rels])
        dd = d[np.isfinite(d)]
        lines.append("")
        lines.append("## %s" % title)
        lines.append("- файлов «шумоподобных» (плоский спектр или нет пиков): **%d из %d**" % (len(noise), len(rs)))
        lines.append("- различимость материалов (leave-one-out, метка — рецепт материала, %d классов): **%.1f %%**" % (
            len(set(MANIFEST[r][0].__name__ for r in rels)), 100 * acc_m))
        lines.append("- различимость папок (метка — каталог, 8 классов): **%.1f %%**" % (100 * acc_d))
        lines.append("- среднее расстояние между файлами в пространстве признаков: %.2f" % float(dd.mean()))
        json.dump(noise, open(os.path.join(a.out, "noise_%s.json" % name), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(a.out, "compare.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
