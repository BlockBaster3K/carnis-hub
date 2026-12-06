#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сборка банка CARNIS.

    PYTHONPATH=/tmp/pylibs python3 -m synth.build --p2 .work/p2/sounds --out .work/p3/sounds
    PYTHONPATH=/tmp/pylibs python3 -m synth.build --variants-only --out .work/p5/sounds
    PYTHONPATH=/tmp/pylibs python3 -m synth.build --p6-only --out .work/p6/sounds
    PYTHONPATH=/tmp/pylibs python3 -m synth.build --p7-only --out .work/p7/sounds

Каждый файл синтезируется заново (synth/manifest.py), подгоняется под паспорт
прежнего файла (длительность, LUFS-M, пик) и кодируется в OGG Vorbis q5, 44,1 кГц, моно.
Варианты Пакета 5 (manifest.VARIANTS) — новые файлы, их паспорт равен паспорту исходного
файла, а рецепт тот же: отличается только зерно генератора (оно выводится из имени файла).
Файлы Пакета 6 (manifest.P6_FILES): варианты шёпота — такие же дубли, у шести новых файлов
паспорт (длительность, LUFS-M, потолок пика) задан таблицей `variants_p6.NEW_FILES`.
Файлы Пакета 7 (manifest.P7_FILES): пять новых файлов — два слоя охоты (бесшовная петля 8 с) и три
материала блоков; паспорта заданы таблицей `variants_p7.NEW_FILES`.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import soundlab  # noqa: E402

from synth import core as C  # noqa: E402
from synth.manifest import (MANIFEST, P6_FILES, P6_TARGETS, P6_VARIANTS, P7_FILES, P7_TARGETS,  # noqa: E402
                            VARIANTS)

FF = os.environ.get("FFMPEG", "ffmpeg")
HARD_PEAK_DBFS = -1.3      # жёсткая норма на пик после кодека (T-3140: −1,20 дБFS с запасом)


def load_targets(p2_dir, meter_json):
    """Паспорта прежних файлов: {rel: {duration_s, lufs_m_max, peak_dbfs}}."""
    out = {}
    if meter_json and os.path.exists(meter_json):
        for r in json.load(open(meter_json, encoding="utf-8")):
            rel = r["path"].split("/sounds/")[-1]
            out[rel] = dict(duration_s=r["duration_s"], lufs_m_max=r["lufs_m_max"], peak_dbfs=r["peak_dbfs"])
        return out
    for dp, _, names in os.walk(p2_dir):
        for name in names:
            if name.endswith(".ogg"):
                p = os.path.join(dp, name)
                m = soundlab.measure(p)
                out[os.path.relpath(p, p2_dir)] = dict(duration_s=m["duration_s"], lufs_m_max=m["lufs_m_max"],
                                                       peak_dbfs=m["peak_dbfs"])
    return out


def ceiling_db(old_pk):
    """Потолок пика: у «полноразмерных» файлов держим прежний пик (+0,3 дБ), у тихих
    (пик ниже −6 дБFS) разрешаем +6 дБ — запаса по перегрузке это не съедает."""
    return min(-1.5, old_pk + 0.3) if old_pk >= -6.0 else min(-6.0, old_pk + 6.0)


def knee(z, a, ceil):
    """Мягкое ограничение пика: линейно до a, выше — плавно к потолку ceil."""
    ay = np.abs(z)
    over = ay > a
    if not over.any():
        return z
    z = z.copy()
    z[over] = np.sign(z[over]) * (a + (ceil - a) * np.tanh((ay[over] - a) / (ceil - a)))
    return z


def finalize(x, dur, target, loop, margin=0.4):
    """Подгонка: тишина в начале/конце, инфраниз, громкость LUFS-M, потолок пика.

    margin — запас (дБ) между потолком пика и уровнем, до которого «скругляются»
    вершины в WAV: кодек при кодировании приподнимает пики на 0,1–1,0 дБ.
    """
    n = C.n_of(dur)
    x = C.hp(C.dc_block(x), 25.0, order=2)
    if loop:
        x = C.loop_xfade(x, n, len(x) - n)
        x = x - float(np.mean(x))
    else:
        x = C.fade(C.fit(x, dur), 0.0005, min(0.04, dur * 0.2))
    lufs_t = float(target["lufs_m_max"])
    ceil = C.db2lin(ceiling_db(float(target["peak_dbfs"])) - margin)
    # Громкость подгоняем секущим методом в дБ; пики выше порога a мягко
    # «скругляем» до потолка (без памяти → петли остаются бесшовными).
    a = 0.7 * ceil
    xs, fs = [], []
    x_db = 0.0
    y = x
    for _ in range(40):
        y = knee(x * C.db2lin(x_db), a, ceil)
        f = soundlab.loudness(y.reshape(-1, 1), C.SR)["lufs_m_max"] - lufs_t
        if abs(f) < 0.02:
            break
        sl = 1.0
        if len(fs) >= 2 and abs(xs[-1] - xs[-2]) > 1e-6:
            sl = (fs[-1] - fs[-2]) / (xs[-1] - xs[-2])
            if not (0.05 < sl < 2.0):
                sl = 1.0
        xs.append(x_db)
        fs.append(f)
        x_db -= f / sl
    return y


def _encode(wav, dst, y):
    """WAV → OGG Vorbis q5, mono, 44,1 кГц."""
    soundlab._write_wav(wav, y.reshape(-1, 1), C.SR)
    # +bitexact: без случайного серийного номера Ogg — пересборка даёт побайтово тот же файл
    p = subprocess.run([FF, "-v", "error", "-nostdin", "-y", "-i", wav, "-map_metadata", "-1",
                        "-fflags", "+bitexact", "-c:a", "libvorbis", "-q:a", "5",
                        "-ac", "1", "-ar", str(C.SR), dst], capture_output=True)
    if p.returncode != 0:
        os.remove(wav)
        raise RuntimeError("ffmpeg: %s" % p.stderr.decode("utf-8", "replace")[:300])


def build_one(job):
    rel, target, out_dir = job
    t0 = time.time()
    fn, kw = MANIFEST[rel]
    kw = dict(kw)
    loop = float(kw.pop("loop", 0.0))
    restart = float(kw.pop("restart", 0.0))
    dur = float(target["duration_s"])
    rng = C.rng_for(rel)
    if restart:
        # Файл для перезапуска с перекрытием (как в Пакетах 1–2): голова и хвост по restart с,
        # внутри — круговая петля. Копия, запущенная через dur − restart с, сшивается без шва:
        # хвост первой копии (фаза 0…restart) гаснет, голова второй (фаза L−restart…L) нарастает.
        n = C.n_of(dur)
        m = C.n_of(restart)
        L = n - 2 * m
        xf = int(0.25 * C.SR)
        c = C.loop_xfade(fn(rng, (L + xf) / C.SR, loop_len=L / C.SR, **kw), L, xf)
        x = np.zeros(n)
        x[m:n - m] = c[:L]
        wa, wb = C.xfade_weights(m, C.seg_corr(c[L - m:L], c[:m]))
        x[:m] = c[L - m:L] * wa
        x[n - m:] = c[:m] * wb
    elif loop:
        x = fn(rng, dur + loop, loop_len=dur, **kw)
    else:
        x = fn(rng, dur, **kw)
    dst = os.path.join(out_dir, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    wav = dst[:-4] + ".wav"
    ceil_db = ceiling_db(float(target["peak_dbfs"]))
    lufs_t = float(target["lufs_m_max"])
    peak_max = ceil_db - 0.1          # кодек не должен поднять пик выше потолка
    margin = 0.4
    m = None
    for _ in range(5):
        # 1) подгонка в WAV (громкость сходится с точностью 0,02 дБ);
        # 2) кодирование; 3) если кодек приподнял пик — увеличиваем запас и повторяем.
        #    На резких транзиентах Vorbis даёт до +2 дБ, поэтому запас растёт до 3 дБ.
        y = finalize(x, dur, target, bool(loop), margin)
        _encode(wav, dst, y)
        m = soundlab.measure(dst)
        over = m["peak_dbfs"] - peak_max
        if over <= 0.0 or margin >= 3.0:
            break
        margin = min(3.0, margin + over + 0.15)
    for _ in range(3):       # жёсткая норма: пик ≤ −1,20 дБFS с запасом
        if m["peak_dbfs"] <= HARD_PEAK_DBFS:
            break
        y = y * C.db2lin(-(m["peak_dbfs"] + 1.4))
        _encode(wav, dst, y)
        m = soundlab.measure(dst)
    # Кодек слегка меняет громкость — компенсируем остаток, не выходя за потолок пика.
    # На коротких резких звуках отклик кодека нелинейный (шаг в 0,3 дБ может дать и −0,1 дБ
    # по громкости), поэтому делаем несколько шагов по последнему измерению и берём лучший.
    err = m["lufs_m_max"] - lufs_t
    if abs(err) >= 0.04:
        limit = peak_max
        if m["peak_dbfs"] > peak_max:
            # Потолок недостижим: на резком транзиенте кодек поднимает пик больше, чем на
            # предельный запас в 3 дБ. Пик уже выше потолка, удерживать его при компенсации
            # громкости нечем — держим жёсткую норму.
            limit = HARD_PEAK_DBFS
        ceil = C.db2lin(ceil_db - margin)
        bak = dst + ".bak"
        shutil.copyfile(dst, bak)
        best, best_err, g_db = m, err, 0.0
        for _ in range(4):
            step = -err
            if best["peak_dbfs"] + g_db + step > limit:
                step = limit - best["peak_dbfs"] - g_db
            if abs(step) < 0.01:
                break
            g_db += step
            _encode(wav, dst, knee(y * C.db2lin(g_db), 0.7 * ceil, ceil))
            m2 = soundlab.measure(dst)
            err2 = m2["lufs_m_max"] - lufs_t
            if m2["peak_dbfs"] <= limit and abs(err2) < abs(best_err):
                best, best_err = m2, err2
                if abs(err2) < 0.04:
                    break
            err = err2
        if best is m:
            shutil.move(bak, dst)
        else:
            os.remove(bak)
        m = best
    os.remove(wav)
    tr = soundlab.translate(dst)
    return dict(rel=rel, variant_of=VARIANTS.get(rel) or P6_VARIANTS.get(rel), dur=m["duration_s"], lufs_m=m["lufs_m_max"],
                peak=m["peak_dbfs"], tp=m["true_peak_dbtp"],
                crest=m["crest_db"], sub150=tr["energy_below_150_pct"], d_small=tr["delta_small_db"],
                t_lufs=target["lufs_m_max"], t_peak=target["peak_dbfs"], t_dur=target["duration_s"],
                lead_ms=m["lead_rel_ms"], end_db=m["end_dbfs"], sec=round(time.time() - t0, 2))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--p2", default=".work/p2/sounds")
    ap.add_argument("--meter", default=".work/p2_meter.json")
    ap.add_argument("--out", default=".work/p3/sounds")
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--variants-only", action="store_true", help="собрать только варианты Пакета 5")
    ap.add_argument("--p6-only", action="store_true", help="собрать только файлы Пакета 6 (новые и варианты)")
    ap.add_argument("--p7-only", action="store_true", help="собрать только файлы Пакета 7 (пять новых)")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--report", default=None)
    a = ap.parse_args(argv)
    targets = load_targets(a.p2, a.meter)
    for new, src in VARIANTS.items():
        if src not in targets:
            print("нет паспорта исходного файла:", src)
            return 2
        targets[new] = targets[src]
    for new, src in P6_VARIANTS.items():
        if src not in targets:
            print("нет паспорта исходного файла:", src)
            return 2
        targets[new] = targets[src]
    targets.update(P6_TARGETS)        # у новых файлов Пакета 6 паспорт задан таблицей variants_p6
    targets.update(P7_TARGETS)        # у новых файлов Пакета 7 паспорт задан таблицей variants_p7
    missing = [r for r in MANIFEST if r not in targets]
    if missing:
        print("нет паспортов:", missing[:5])
        return 2
    if a.variants_only:
        jobs = [(r, targets[r], a.out) for r in sorted(VARIANTS)]
    elif a.p6_only:
        jobs = [(r, targets[r], a.out) for r in P6_FILES]
    elif a.p7_only:
        jobs = [(r, targets[r], a.out) for r in P7_FILES]
    else:
        jobs = [(r, targets[r], a.out) for r in sorted(MANIFEST) if not a.only or any(s in r for s in a.only)]
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    rows = []
    with ProcessPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        for i, r in enumerate(ex.map(build_one, jobs), 1):
            rows.append(r)
            if i % 20 == 0 or i == len(jobs):
                print("  %3d/%d  %s  %.1f с" % (i, len(jobs), r["rel"], r["sec"]), flush=True)
    rows.sort(key=lambda r: r["rel"])
    rep = a.report or os.path.join(os.path.dirname(a.out.rstrip("/")), "build_report.json")
    json.dump(rows, open(rep, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    dl = np.array([r["lufs_m"] - r["t_lufs"] for r in rows])
    dp = np.array([r["peak"] - r["t_peak"] for r in rows])
    dd = np.array([r["dur"] - r["t_dur"] for r in rows])
    print("файлов: %d, время: %.1f с" % (len(rows), time.time() - t0))
    print("LUFS-M: макс |Δ| %.2f дБ; пик: макс %+.2f дБ; длительность: макс |Δ| %.3f с" % (
        float(np.abs(dl).max()), float(dp.max()), float(np.abs(dd).max())))
    print("пик выше −1 дБFS:", [r["rel"] for r in rows if r["peak"] > -1.0])
    print("пик выше −1,20 дБFS (норма T-3140 с запасом):", [r["rel"] for r in rows if r["peak"] > -1.2])
    print("макс. пик: %.2f дБFS" % max(r["peak"] for r in rows))
    print("отчёт:", rep)
    return 0


if __name__ == "__main__":
    sys.exit(main())
