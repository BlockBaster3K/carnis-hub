#!/usr/bin/env python3
"""Пересборка файлов заражённых из их PCM-мастеров: подъём уровня без второго кодека.

Зачем. Обычный путь Пакета 1 — операции над декодом готового `.ogg` (файлы канона
не имеют PCM-исходников). У трёх файлов
`entity/infected_{pillager,ravager,vindicator}_ambient_01.ogg` в репозитории релиза
есть настоящие PCM-мастера (`03-sound/masters/sounds_380/`, выход `gen_s18.py`),
поэтому подъём уровня делается на них: `мастер × gain` → один раз libvorbis.
Так файл остаётся первым поколением кодека, а новый мастер — тем же PCM, только
на новом уровне.

Скрипт fail-closed: мастер сверяется с исходным `.ogg` пакета (длина по грануле,
корреляция ≥ 0,99, crest в пределах допуска из `baseline_master.json`), и только
после этого файл пишется. Порог корреляции — страховка от чужого мастера: у
шумного «зверя» (ravager) шум кодека даёт 0,9977 при crest в допуске.

Запуск:
    FFMPEG=… PYTHONPATH=/tmp/pylibs python3 p1_rebuild_from_master.py \
        --src-bank <банк Пакета 0> --dst-bank <банк Пакета 1> \
        --repo-masters <репозиторий>/03-sound/masters --out-masters <каталог мастеров поставки> \
        --files /tmp/work/files_a.json --baseline <репозиторий>/03-sound/baseline_master.json \
        --report /tmp/work/files_pcm.json
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, "..", "..", "..", "scripts"), "/home/user/carnis-hub/03-sound/scripts"):
    if os.path.isdir(_p):
        sys.path.insert(0, _p)
        break
import p1_build_files as B  # noqa: E402
import soundlab as S  # noqa: E402
import voice_redraw as V  # noqa: E402

FF = os.environ.get("FFMPEG", "ffmpeg")


def read_master(path):
    """PCM-мастер в его настоящей шкале [-1, 1] (float64, моно 44,1 кГц)."""
    p = subprocess.run([FF, "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "44100", "-"],
                       capture_output=True)
    if p.returncode != 0:
        raise SystemExit("ffmpeg: " + p.stderr.decode()[:300])
    return np.frombuffer(p.stdout, dtype=np.float32).astype(np.float64)


def crest(x):
    return 20 * np.log10(np.abs(x).max()) - 20 * np.log10(np.sqrt((x ** 2).mean()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src-bank", required=True)
    ap.add_argument("--dst-bank", required=True)
    ap.add_argument("--repo-masters", required=True, help="03-sound/masters репозитория релиза (sounds_380/entity)")
    ap.add_argument("--out-masters", required=True)
    ap.add_argument("--files", required=True, help="files_a.json: берём файлы с op gain и их gain")
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--report", required=True)
    a = ap.parse_args()

    todo = {r["file"]: sum(o["db"] for o in r["ops"] if o["op"] == "gain")
            for r in json.load(open(a.files, encoding="utf-8")) if any(o["op"] == "gain" for o in r["ops"])}
    bm = {r["file"]: r for r in json.load(open(a.baseline, encoding="utf-8"))["files"]}
    report = []
    for rel, gain in sorted(todo.items()):
        src = os.path.join(a.src_bank, rel)
        master = os.path.join(a.repo_masters, "sounds_380", rel[:-4] + ".flac")
        if not os.path.isfile(master):
            print("нет PCM-мастера, файл пропущен:", rel)
            continue
        rec = bm.get("sounds_380/" + rel)
        if rec is None:
            raise SystemExit("нет записи baseline_master для " + rel)
        x, sr, _ = S.decode(src)
        x = x.mean(axis=1)
        y = read_master(master)
        g = B.last_granule(src)
        n = min(len(x), len(y))
        corr = float(np.corrcoef(x[:n], y[:n])[0, 1])
        d_crest = abs(crest(y) - crest(x))
        ok = (len(y) == g and corr >= 0.99 and d_crest <= rec["tolerance"])
        print("%-44s мастер %d сэмплов (гранула %d), corr %.6f, Δcrest %.3f (допуск %.3f) — %s"
              % (rel, len(y), g, corr, d_crest, rec["tolerance"], "ок" if ok else "НЕ ПРОШЁЛ"))
        if not ok:
            raise SystemExit("мастер не совпал с файлом пакета: " + rel)
        m0 = V.metrics(np.stack([x], axis=1), sr)
        y = y * 10.0 ** (gain / 20.0)
        if np.abs(y).max() > 10.0 ** (B.PEAK_CEIL_DB / 20.0) + 1e-9:
            raise SystemExit("пик выше потолка после подъёма: " + rel)
        out = os.path.join(a.dst_bank, rel)
        mpath = os.path.join(a.out_masters, "sounds_380", rel[:-4] + ".flac")
        os.makedirs(os.path.dirname(mpath), exist_ok=True)
        ops = [{"op": "gain", "db": gain}]
        br = V.vorbis_bitrate(src)
        for _try in range(5):
            B.encode(y, out, br)
            z, sr2, _ = S.decode(out)
            m1 = V.metrics(z, sr2)
            over = m1["peak"] - B.BANK_PEAK_DB
            if over <= 0.0:
                break
            trim = round(over + 0.05, 2)
            y = y * 10.0 ** (-trim / 20.0)
            ops.append({"op": "peak_trim", "db": -trim, "decoded_peak_db": round(m1["peak"], 2)})
        else:
            raise SystemExit("пик после кодирования не уложился в норму: " + rel)
        B.write_master(y, mpath)
        g1 = B.last_granule(out)
        if g1 != g:
            raise SystemExit("длина по грануле изменилась: %s %d → %d" % (rel, g, g1))
        report.append({"file": rel, "ops": ops, "source": "pcm_master (masters/sounds_380, выход gen_s18.py)",
                       "master_check": {"samples": len(y), "granule": g, "corr_with_package": round(corr, 6),
                                        "delta_crest": round(d_crest, 3)},
                       "granule_before": g, "before": m0, "after": m1, "granule_after": g1})
        print("   %-41s %-34s RMS %6.2f→%6.2f  пик %5.2f→%5.2f  TP %+5.2f→%+5.2f  %d kbps"
              % (rel, ",".join(o["op"] for o in ops), m0["rms"], m1["rms"], m0["peak"], m1["peak"], m0["tp"], m1["tp"], br))
    json.dump(report, open(a.report, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("пересобрано из PCM-мастеров:", len(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
