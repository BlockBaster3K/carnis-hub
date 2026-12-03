#!/usr/bin/env python3
"""Edge fix for a short one-shot ambient whose head and tail levels differ.

Why not `loopfix.py`: on a 2.3 s file the canonical tool rotates the whole
file (0.400 s, the seam moves to the quietest place) and re-levels it with a
0.38 s window, so the body changes and the crest moves by 0.87 dB, which is
above the 0.37 dB tolerance of the stationary type in `crest_master.py`.
This fix only touches the edges and leaves the body as it is:

  1. level match: the first and the last 100 ms are brought to the mean of the
     two edge levels with a raised-cosine gain ramp (default 0.40 s), so the
     seam measured by `loop_seams.py` (100 ms window) drops below 1 dB;
  2. micro fade: a 10 ms raised-cosine fade-in / fade-out, so the one-shot
     starts and ends at zero instead of being cut at full level (the tail of
     the original stops at +0.05 full scale);
  3. re-encode with libvorbis at the bank preset (mono, 44.1 kHz, 160k
     nominal) and `-fflags +bitexact`, so the output is byte-reproducible.

Usage:
    python3 cyst_edge_fix.py <in.ogg> <out.ogg> [--ramp 0.40] [--fade 0.01]
                             [--kbps 160]
Environment:
    FFMPEG  path to an ffmpeg build with libvorbis (default: `ffmpeg` in PATH)
"""
import argparse
import math
import os
import subprocess
import sys

import numpy as np

SR = 44100
FF = os.environ.get("FFMPEG", "ffmpeg")


def decode(path):
    """OGG -> float64 mono 44.1 kHz via ffmpeg (same call as loopfix.py)."""
    out = subprocess.run(
        [FF, "-v", "quiet", "-i", path, "-f", "f32le", "-ac", "1",
         "-ar", str(SR), "-"],
        capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32).astype(np.float64)


def encode(pcm, path, kbps):
    """float64 mono -> OGG Vorbis, deterministic (bitexact, no random serial)."""
    subprocess.run(
        [FF, "-v", "quiet", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1",
         "-i", "-", "-c:a", "libvorbis", "-b:a", "%dk" % kbps,
         "-fflags", "+bitexact", path],
        input=pcm.astype(np.float32).tobytes(), check=True)


def rms_db(x):
    return 20.0 * math.log10(math.sqrt(float(np.mean(x ** 2))) + 1e-12)


def peak_db(x):
    return 20.0 * math.log10(float(np.max(np.abs(x))) + 1e-12)


def metrics(y):
    m100, m10 = int(0.1 * SR), int(0.01 * SR)
    step = np.abs(np.diff(y))
    body = rms_db(y)
    return {
        "n": len(y),
        "dur": len(y) / SR,
        "peak": peak_db(y),
        "rms": body,
        "crest": peak_db(y) - body,
        "seam100": abs(rms_db(y[:m100]) - rms_db(y[-m100:])),
        "seam10": abs(rms_db(y[:m10]) - rms_db(y[-m10:])),
        "jump_rel": abs(y[-1] - y[0]) / max(float(np.percentile(step, 99.9)), 1e-12),
        "edge_head": rms_db(y[:m10]) - body,
        "edge_tail": rms_db(y[-m10:]) - body,
        "y0": float(y[0]),
        "yN": float(y[-1]),
    }


def edge_fix(y, ramp_s, fade_s):
    """Return (processed signal, gains in dB for head and tail)."""
    n = len(y)
    m = int(0.1 * SR)
    head, tail = rms_db(y[:m]), rms_db(y[-m:])
    mid = 0.5 * (head + tail)
    g_head = 10.0 ** ((mid - head) / 20.0)
    g_tail = 10.0 ** ((mid - tail) / 20.0)
    r = min(int(ramp_s * SR), n // 2)
    k = 0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, r))      # 0 at the edge -> 1 inside
    out = y.copy()
    out[:r] *= g_head + (1.0 - g_head) * k
    out[n - r:] *= 1.0 + (g_tail - 1.0) * k
    w = min(int(fade_s * SR), n // 2)
    ph = np.linspace(0.0, np.pi / 2.0, w)
    out[:w] *= np.sin(ph)
    out[n - w:] *= np.cos(ph)
    return out, 20.0 * math.log10(g_head), 20.0 * math.log10(g_tail)


def fmt(tag, m):
    return ("%-9s n=%d (%.4f s) | peak %6.2f | RMS %6.2f | crest %5.2f | "
            "seam100 %5.2f | seam10 %5.2f | jump %.2fx | edge %+6.1f %+6.1f | "
            "y[0]=%+.5f y[-1]=%+.5f"
            % (tag, m["n"], m["dur"], m["peak"], m["rms"], m["crest"],
               m["seam100"], m["seam10"], m["jump_rel"], m["edge_head"],
               m["edge_tail"], m["y0"], m["yN"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--ramp", type=float, default=0.40)
    ap.add_argument("--fade", type=float, default=0.01)
    ap.add_argument("--kbps", type=int, default=160)
    a = ap.parse_args()

    y = decode(a.src)
    z, gh, gt = edge_fix(y, a.ramp, a.fade)
    encode(z, a.dst, a.kbps)
    back = decode(a.dst)

    print("ramp %.3f s, fade %.3f s, %dk nominal, bitexact" % (a.ramp, a.fade, a.kbps))
    print("head gain %+.2f dB, tail gain %+.2f dB" % (gh, gt))
    m0, m1 = metrics(y), metrics(back)
    print(fmt("original", m0))
    print(fmt("fixed", m1))
    if len(back) != len(y):
        print("LENGTH CHANGED: %d -> %d samples" % (len(y), len(back)))
        return 1
    core = slice(int(0.5 * SR), len(y) - int(0.5 * SR))
    d = np.abs(back[core] - y[core])
    corr = float(np.corrcoef(back[core], y[core])[0, 1])
    print("body (0.5 s away from both edges): max|d| %.5f (%.1f dBFS), corr %.6f"
          % (d.max(), 20.0 * math.log10(d.max() + 1e-12), corr))
    print("crest delta %+.2f dB, RMS delta %+.2f dB, peak delta %+.2f dB"
          % (m1["crest"] - m0["crest"], m1["rms"] - m0["rms"], m1["peak"] - m0["peak"]))
    print("bytes: %d -> %d" % (os.path.getsize(a.src), os.path.getsize(a.dst)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
