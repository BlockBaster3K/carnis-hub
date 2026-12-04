#!/usr/bin/env python3
"""Модель наложения источников: «толпа» одного события и сцены из нескольких событий.

Движок (1.20.1): усиление источника clamp(v_json × v_code, 0, 1), OpenAL складывает
источники в float, выход устройства клиппируется выше 0 dBFS. Поэтому перегруз —
это истинный пик суммы выше 0 dBTP, а не сумма LUFS.

Три режима розыгрыша (задержки 0…50 мс с шагом 1/4 сэмпла, файлы передискретизованы
4× один раз — передискретизация линейна, поэтому усиление применяется к готовому массиву):
  crowd(bank, ev, k)      — k файлов одного события («толпа»);
  each(bank, events)      — по одному файлу каждого события сцены;
  union(bank, events, k)  — k любых файлов сцены (справочный режим).

Общая для p1_headroom.py (подбор запаса), stack_p1.py (гейт Г7) и stack_scenes.py (гейт «сцена»).
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, "..", "..", "scripts"), os.environ.get("CARNIS_SOUNDLAB_DIR", ""),
           "/home/user/carnis-hub/03-sound/scripts"):
    if _p and os.path.isdir(_p):
        sys.path.insert(0, _p)
        break
import soundlab as S  # noqa: E402

SR = 44100
SEED = 20261203
SPREAD_MS = 50.0
MAX_LEN_S = 30.0

# (название, события, k для справочного режима «любые файлы»)
SCENES = [
    ("бой: hit + hurt + attack", ["combat.flesh_hit", "hive.spawn_hurt", "hive.spawn_attack"], (3, 4, 6)),
    ("смерть: death + dismember + hit_deep", ["hive.spawn_death", "combat.dismember", "combat.flesh_hit_deep"], (3, 4, 6)),
    ("взрыв: block_break + detonate + hit_deep",
     ["hive.block_break", "hive.spawn_creeper_detonate", "combat.flesh_hit_deep"], (3, 4, 6)),
    ("акценты улья: pulse + heartbeat + heartbeat_loop + tonal_stinger",
     ["hive.pulse", "hive.heartbeat", "heartbeat_loop", "hive.ambient_tonal_stinger"], (2, 3, 4)),
]


def sound_entries(root, ev):
    """Записи sounds.json события: [(файл относительно sounds/, volume)]."""
    sj = json.load(open(os.path.join(root, "sounds.json"), encoding="utf-8"))
    out = []
    for s in sj[ev]["sounds"]:
        if isinstance(s, str):
            s = {"name": s}
        v = s.get("volume", 1.0)
        if isinstance(v, list):
            v = sum(v) / len(v)
        out.append((s["name"].split(":", 1)[-1] + ".ogg", v))
    return out


def load_bank(root, events, volumes=None, max_len_s=MAX_LEN_S):
    """{событие: [x4, …]} — файлы событий, передискретизированные 4× без усиления.

    `volumes` — {событие: [volume по файлам]} (если None — берётся из sounds.json).
    """
    bank = {}
    for ev in events:
        rows = []
        ents = sound_entries(root, ev)
        vols = volumes[ev] if volumes is not None else [v for _, v in ents]
        for (rel, _), _v in zip(ents, vols):
            x, sr, _ = S.decode(os.path.join(root, "sounds", rel))
            if sr != SR:
                raise ValueError("частота %d Гц у %s" % (sr, rel))
            if len(x) / sr > max_len_s:
                raise ValueError("файл длиннее %.0f с: %s" % (max_len_s, rel))
            rows.append(S._oversample(x.mean(axis=1), 1.0))
        bank[ev] = rows
    return bank


def _scaled(bank, gains):
    return {ev: [x4 * g for x4, g in zip(rows, gains[ev])] for ev, rows in bank.items()}


def _run(scaled, pick, repeats, seed, spread_ms):
    rng = np.random.default_rng(seed)
    md = int(round(spread_ms * SR / 1000.0)) * 4
    peaks = np.empty(repeats)
    for r in range(repeats):
        picks = pick(rng)
        delays = [int(rng.integers(0, md + 1)) for _ in picks]
        peaks[r] = S._sum4([scaled[ev][i] for ev, i in picks], delays)
    return peaks


def crowd(bank, gains, ev, k=2, repeats=2000, seed=SEED, spread_ms=SPREAD_MS):
    """k одновременных файлов одного события."""
    scaled = _scaled(bank, gains)
    n = len(scaled[ev])
    return _run(scaled, lambda rng: [(ev, int(rng.integers(n))) for _ in range(k)], repeats, seed, spread_ms)


def each(bank, gains, events, repeats=2000, seed=SEED, spread_ms=SPREAD_MS):
    """По одному файлу каждого события сцены."""
    scaled = _scaled(bank, gains)
    return _run(scaled, lambda rng: [(ev, int(rng.integers(len(scaled[ev])))) for ev in events], repeats, seed, spread_ms)


def union(bank, gains, events, k=3, repeats=2000, seed=SEED, spread_ms=SPREAD_MS):
    """k любых файлов сцены (справочный режим)."""
    scaled = _scaled(bank, gains)
    flat = [(ev, i) for ev in events for i in range(len(scaled[ev]))]
    return _run(scaled, lambda rng: [flat[int(rng.integers(len(flat)))] for _ in range(k)], repeats, seed, spread_ms)


def stats(peaks, margin=0.0):
    return {"repeats": int(len(peaks)), "median_dbtp": float(np.median(peaks)),
            "p95_dbtp": float(np.percentile(peaks, 95)), "p99_dbtp": float(np.percentile(peaks, 99)),
            "max_dbtp": float(peaks.max()), "share_over_0": float((peaks > 0.0).mean()),
            "over_0": int((peaks > 0.0).sum()), "over_margin": int((peaks > -margin).sum())}
