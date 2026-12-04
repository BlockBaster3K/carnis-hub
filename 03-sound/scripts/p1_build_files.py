#!/usr/bin/env python3
"""Аудиофайлы Пакета 1 «Слышно»: тембр, концы, петля очистителя, подъём уровня.

Все операции делаются над декодированным сигналом (float64), затем файл один раз
кодируется libvorbis с тем же номинальным битрейтом, что у исходника. Длина файла
не меняется (кроме очистителя: там петля). Для каждого изменённого файла рядом с
пакетом пишется PCM-мастер (FLAC 24 бит) — эталон до кодирования для гейта
`crest_master.py`.

Операции (в порядке применения):
  redraw  вычесть часть низкочастотной полки (нулевая фаза) — см. voice_redraw.py;
          критерии: потеря на малом динамике ≤ 3 дБ, доля < 80 Гц ≤ 35 % (голоса)
          или ≤ 25 % (фоны);
  tail    плавное затухание последних 20 % файла (60…400 мс) вместо обрыва;
  loop    очиститель: файл 5,000 с (круговая петля 3,0 с, период перезапуска 4,000 с,
          голова и хвост по 1,0 с для перекрёстного затухания при перезапуске);
  gain    чистый множитель (дБ) — когда калибровке не хватает volume ≤ 1.

После кодирования пик декодированного файла проверяется по норме банка (≤ −1,20 dBFS);
если кодек его превысил, сигнал уменьшается и кодируется заново (мастер — тот же PCM).

Запуск:
    python3 p1_build_files.py --src <банк Пакета 0> --dst <банк Пакета 1> \
        --masters <каталог мастеров> [--gains gains.json | --gains-from proposed_volumes.json] \
        [--report out.json] [--only файл …]

gains.json: {"путь/файл.ogg": дБ, …}. В --gains-from попадают файлы событий с действием
«файл +… дБ» из калибровки (v_json упёрся в 1,0). Файлы, которых нет ни в одном списке,
не трогаются.

--dst — полная копия банка (например `cp -a` банка Пакета 0): скрипт перезаписывает только
обработанные файлы, остальные 245 остаются как есть.
"""
import argparse
import json
import os
import struct
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import soundlab as S  # noqa: E402
import voice_redraw as V  # noqa: E402

FF = os.environ.get("FFMPEG", "ffmpeg")
PEAK_CEIL_DB = -1.3          # потолок пика PCM до кодирования
BANK_PEAK_DB = -1.25         # норма банка −1,20 dBFS (запас 0,20 дБ к −1,00) + 0,05 на декодер
DSMALL = 3.0                 # план: потеря на малом динамике ≤ 3 дБ
LOW80_VOICE = 35.0           # план: < 80 Гц ≤ 35 % у голосов
LOW80_BG = 25.0              # план: < 80 Гц ≤ 25 % у фонов

# 23 файла перерисовки тембра: (путь, голос?)
REDRAW = [
    ("block/hive_heartbeat.ogg", False),
    ("block/synapse_node_pulse_01.ogg", False),
    ("hive/zone_stinger_deep.ogg", False),
    ("hive/zone_stinger_intensify.ogg", False),
    ("hive/zone_stinger_release.ogg", False),
    ("block/digestor_churn.ogg", False),
    ("amb/hive_ambient_tonal_stinger.ogg", False),
    ("hive/hive_spawn_death_01.ogg", True), ("hive/hive_spawn_death_02.ogg", True),
    ("hive/hive_spawn_death_03.ogg", True), ("hive/hive_spawn_death_04.ogg", True),
    ("hive/hive_spawn_attack_01.ogg", True), ("hive/hive_spawn_attack_02.ogg", True),
    ("hive/hive_spawn_attack_03.ogg", True), ("hive/hive_spawn_attack_04.ogg", True),
    ("hive/hive_spawn_idle_01.ogg", True), ("hive/hive_spawn_idle_02.ogg", True),
    ("hive/hive_spawn_idle_03.ogg", True), ("hive/hive_spawn_idle_04.ogg", True),
    ("hive/hive_spawn_hurt_critical_01.ogg", True),
    ("hive/amalgam_slam_01.ogg", True), ("hive/amalgam_slam_02.ogg", True),
    ("combat/combat_flesh_hit_deep_01_axe.ogg", True),
]
# 10 файлов с обрывом на конце (11-й, очиститель, переделан в петлю)
TAIL = [
    "entity/flamethrower_fire.ogg",
    "block/hive_heartbeat.ogg",
    "block/synapse_node_pulse_01.ogg",
    "hive/hive_spawn_attack_01.ogg", "hive/hive_spawn_attack_02.ogg",
    "hive/hive_spawn_attack_03.ogg", "hive/hive_spawn_attack_04.ogg",
    "entity/incubation_cyst_rupture_01.ogg",
    "flesh/flesh_block_step_01.ogg", "flesh/flesh_block_step_02.ogg",
]
LOOP = "item/purifier_loop.ogg"
LOOP_PERIOD = 4.0            # с = 80 тиков: период перезапуска в коде
LOOP_X = 1.0                 # с: голова (плавный вход) и хвост (плавный выход), равная мощность
LOOP_P = 3.0                 # с: длина круговой петли (не равна периоду перезапуска — см. purifier_loop)
LOOP_XF = 0.20               # с: кроссфейды внутри круговой петли


def last_granule(path):
    """Гранульная позиция последней страницы Ogg = длина потока, как её видит игра.

    stb_vorbis (декодер Minecraft) обрезает последний блок по грануле, ffmpeg и PyAV —
    нет, поэтому их декод может быть длиннее или короче на блок. Чтобы длина файла
    в игре не менялась, сигнал выравнивается по грануле исходника.
    """
    d = open(path, "rb").read()
    pos, g = 0, None
    while True:
        i = d.find(b"OggS", pos)
        if i < 0 or i + 27 > len(d):
            return g
        v = struct.unpack("<q", d[i + 6:i + 14])[0]
        if v >= 0:
            g = v
        pos = i + 27 + d[i + 26]


def fit_to_granule(y, g):
    if len(y) > g:
        return y[:g]
    if len(y) < g:
        return np.concatenate([y, np.zeros(g - len(y))])
    return y


def encode(y, out, br):
    p = subprocess.run([FF, "-v", "error", "-y", "-f", "f32le", "-ar", "44100", "-ac", "1", "-i", "-",
                        "-c:a", "libvorbis", "-b:a", "%dk" % br, out],
                       input=y.astype(np.float32).tobytes(), capture_output=True)
    if p.returncode != 0:
        raise SystemExit(p.stderr.decode()[:400])


def write_master(y, out):
    p = subprocess.run([FF, "-v", "error", "-y", "-f", "f32le", "-ar", "44100", "-ac", "1", "-i", "-",
                        "-c:a", "flac", "-sample_fmt", "s32", "-bits_per_raw_sample", "24", out],
                       input=y.astype(np.float32).tobytes(), capture_output=True)
    if p.returncode != 0:
        raise SystemExit(p.stderr.decode()[:400])


def tail_fade(y, sr, frac=0.20, lo=0.060, hi=0.400):
    n = len(y)
    L = int(min(max(frac * n / sr, lo), hi) * sr)
    L = min(L, n)
    t = np.arange(L) / L
    out = y.copy()
    out[-L:] *= 0.5 * (1.0 + np.cos(np.pi * t))
    return out, L / sr


def purifier_loop(src, sr, period=LOOP_PERIOD, x=LOOP_X, p=LOOP_P, xf=LOOP_XF):
    """Петля очистителя: период перезапуска period, плавные вход и выход по x секунд.

    Круговая петля L длиной p (НЕ равной period) собирается из исходника и его
    начала: на последних xf секундах исходника — кроссфейд равной мощности в
    начало исходника, этим началом заполняется недостающие p − len(src) секунд,
    на последних xf секундах круга — кроссфейд обратно в начало.

    Файл F(τ) = L((τ − x) mod p) · env(τ), τ ∈ [0, period + x):
      голова [0, x)          — последние x секунд петли, вход sin (равная мощность);
      тело  [x, period)      — вся петля целиком;
      хвост [period, period + x) — первые x секунд петли, выход cos.

    Перезапуск через period секунд накладывает хвост старого экземпляра на голову
    нового. Хвост и голова — РАЗНЫЕ куски петли (L[0, x) и L[p − x, p)), поэтому
    при любом сдвиге δ (джиттер тиков, расхождение часов) это кроссфейд двух
    некоррелированных шумов, и равная мощность держит уровень ровным. Если бы
    длина петли совпадала с периодом, хвост и голова были бы одним и тем же
    материалом: при δ = 0 сумма дала бы «горб» +3 дБ, а при линейных весах —
    «яму» −3 дБ при любом δ ≠ 0.
    """
    n = len(src)
    n_p = int(round(p * sr))
    n_x = int(round(x * sr))
    n_c = int(round(xf * sr))
    n_r = int(round(period * sr))
    gap = n_p - n
    if gap <= 0 or gap + n_c > n:
        raise SystemExit("исходник не подходит под петлю: gap=%d" % gap)
    g = src[:gap + n_c]
    loop = np.zeros(n_p)
    loop[:n - n_c] = src[:n - n_c]
    th = np.linspace(0.0, np.pi / 2.0, n_c, endpoint=False)
    loop[n - n_c:n] = src[n - n_c:n] * np.cos(th) + g[:n_c] * np.sin(th)        # исходник → начало
    loop[n:n_p - n_c] = g[n_c:n_c + (n_p - n_c - n)]
    gi = n_c + (n_p - n_c - n)
    loop[n_p - n_c:] = g[gi:gi + n_c] * np.cos(th) + src[:n_c] * np.sin(th)      # начало → исходник
    idx = (np.arange(n_r + n_x) - n_x) % n_p
    f = loop[idx].copy()
    u = np.arange(n_x) / n_x
    f[:n_x] *= np.sin(0.5 * np.pi * u)          # вход
    f[n_r:] *= np.cos(0.5 * np.pi * u)          # выход
    return f, loop


def restart_seam(f, loop, sr, period=LOOP_PERIOD, x=LOOP_X, deltas_ms=(0.0,)):
    """Перезапуск файла через period ± δ: скачок на стыке и ровность уровня.

    R = старый экземпляр + новый, сдвинутый на δ. Стык — окно [period − 0,25 с,
    period + x + 0,25 с]. «Размах» — разница максимума и минимума уровня (RMS
    окнами по 50 мс) на стыке; для сравнения считается размах в ровной части тела
    (первые 0,8 с после входа): это естественная дрожь шума, а не дефект.
    """
    n_r = int(round(period * sr))
    n_x = int(round(x * sr))
    w = int(0.050 * sr)
    a, b = n_r - 5 * w, n_r + n_x + 5 * w
    body = f[n_x:n_r]
    p999 = float(np.percentile(np.abs(np.diff(body)), 99.9))

    def levels(sig):
        return np.array([20 * np.log10(max(float(np.sqrt((sig[i:i + w] ** 2).mean())), 1e-9))
                         for i in range(0, len(sig) - w + 1, w // 2)])

    flat = levels(body[:int(0.8 * sr)])
    out = []
    for dms in deltas_ms:
        shift = int(round(dms / 1000.0 * sr))
        total = max(2 * n_r + n_x + shift, b) + w
        r = np.zeros(total)
        r[:n_r + n_x] += f
        start = n_r + shift
        r[start:start + n_r + n_x] += f
        lv = levels(r[a:b])
        out.append({"delta_ms": dms, "jump_x_p999": abs(float(r[n_r] - r[n_r - 1])) / max(p999, 1e-12),
                    "seam_range_db": float(lv.max() - lv.min()),
                    "seam_level_min_db": float(lv.min()), "seam_level_max_db": float(lv.max())})
    out[0]["flat_body_range_db"] = float(flat.max() - flat.min())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--dst", required=True)
    ap.add_argument("--masters", required=True)
    ap.add_argument("--gains")
    ap.add_argument("--gains-from", help="proposed_volumes.json калибровки: берёт файлы событий «файл +… дБ»")
    ap.add_argument("--report")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()

    gains = json.load(open(a.gains, encoding="utf-8")) if a.gains else {}
    if a.gains_from:
        for ev, d in json.load(open(a.gains_from, encoding="utf-8")).items():
            if not d["action"].startswith("файл +"):
                continue
            for f in d["files"]:
                if f["file_gain_db"] > 0:
                    gains[f["file"]] = f["file_gain_db"]
        print("подъём уровня из калибровки:", ", ".join("%s %+.1f" % kv for kv in sorted(gains.items())))
    redraw = dict(REDRAW)
    todo = sorted(set(redraw) | set(TAIL) | {LOOP} | set(gains))
    if a.only:
        todo = [t for t in todo if t in a.only]
    report = []
    for rel in todo:
        src_path = os.path.join(a.src, rel)
        x, sr, _ = S.decode(src_path)
        y = fit_to_granule(x.mean(axis=1), last_granule(src_path))
        m0 = V.metrics(x, sr)
        rec = {"file": rel, "ops": [], "granule_before": len(y)}
        if rel in redraw:
            low80 = LOW80_VOICE if redraw[rel] else LOW80_BG
            best = V.choose(y, sr, DSMALL, low80, 0.0)
            if best is None:
                raise SystemExit("параметры не подобрались: %s" % rel)
            _, lp, s, _ = best
            y = V.shelf(y, sr, lp, s)
            p0 = min(m0["peak"], PEAK_CEIL_DB)
            y *= 10.0 ** (p0 / 20.0) / float(np.abs(y).max())
            rec["ops"].append({"op": "redraw", "lp_hz": lp, "slope": s, "low80_limit": low80})
        if rel in TAIL:
            y, fl = tail_fade(y, sr)
            rec["ops"].append({"op": "tail", "fade_s": round(fl, 3)})
        if rel == LOOP:
            y, loop = purifier_loop(y, sr)
            rec["ops"].append({"op": "loop", "period_s": LOOP_PERIOD, "head_tail_s": LOOP_X, "loop_s": LOOP_P})
            rec["restart"] = restart_seam(y, loop, sr, deltas_ms=(-50, -20, -10, -5, 0, 5, 10, 20, 50))
            n100 = int(0.1 * sr)
            rec["loop_env_db"] = [round(float(20 * np.log10(max(float(np.sqrt((loop[i:i + n100] ** 2).mean())), 1e-9))), 1)
                                  for i in range(0, len(loop) - n100 + 1, n100)]
        if rel in gains:
            y = y * 10.0 ** (gains[rel] / 20.0)
            rec["ops"].append({"op": "gain", "db": gains[rel]})
        if any(o["op"] in ("redraw", "gain") for o in rec["ops"]) and \
                np.abs(y).max() > 10.0 ** (PEAK_CEIL_DB / 20.0) + 1e-9:
            raise SystemExit("пик выше потолка после обработки: %s" % rel)
        out = os.path.join(a.dst, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        mpath = os.path.join(a.masters, rel[:-4] + ".flac")
        os.makedirs(os.path.dirname(mpath), exist_ok=True)
        for _try in range(5):
            encode(y, out, V.vorbis_bitrate(src_path))
            z, sr2, _ = S.decode(out)
            m1 = V.metrics(z, sr2)
            over = m1["peak"] - BANK_PEAK_DB
            if over <= 0.0:
                break
            trim = round(over + 0.05, 2)                 # кодек поднял пик выше нормы банка
            y = y * 10.0 ** (-trim / 20.0)
            rec["ops"].append({"op": "peak_trim", "db": -trim, "decoded_peak_db": round(m1["peak"], 2)})
        else:
            raise SystemExit("пик после кодирования не уложился в норму: %s" % rel)
        write_master(y, mpath)
        rec["before"] = m0
        rec["after"] = m1
        g1 = last_granule(out)
        rec["granule_after"] = g1
        if rel != LOOP and g1 != rec["granule_before"]:
            raise SystemExit("длина по грануле изменилась: %s %d → %d" % (rel, rec["granule_before"], g1))
        report.append(rec)
        print("%-40s %-34s Δsmall %4.1f→%4.1f  <80 %5.1f→%5.1f%%  RMS %6.1f→%6.1f  пик %5.1f→%5.1f  TP %+5.1f→%+5.1f  %s" % (
            rel, ",".join(o["op"] for o in rec["ops"]), m0["dsmall"], m1["dsmall"], m0["low80"], m1["low80"],
            m0["rms"], m1["rms"], m0["peak"], m1["peak"], m0["tp"], m1["tp"],
            "%.3f с" % (g1 / sr)))
    if a.report:
        json.dump(report, open(a.report, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("файлов обработано:", len(report))


if __name__ == "__main__":
    main()
