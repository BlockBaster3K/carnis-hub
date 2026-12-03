#!/usr/bin/env python3
"""Compare the original cyst ambient with the two seam fixes.

Usage:
    python3 cyst_compare.py <original.ogg> <loopfix.ogg> <edge_fix.ogg>

Prints, for each file: length, peak, RMS, crest, seam (100 ms and 10 ms),
sample jump at the seam, edge levels, and for the loopfix output the lag of the
best normalised circular correlation against the original (loopfix rotates the
file so the seam lands on the quietest place) with the local gain range.
Environment: FFMPEG (default `ffmpeg`), numpy.
"""
import math
import os
import subprocess
import sys

import numpy as np

SR = 44100
FF = os.environ.get("FFMPEG", "ffmpeg")


def decode(path):
    out = subprocess.run(
        [FF, "-v", "quiet", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
        capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32).astype(np.float64)


def db(v):
    return 20.0 * math.log10(v + 1e-12)


def rms(x):
    return math.sqrt(float(np.mean(x ** 2)))


def row(tag, y):
    m100, m10 = int(0.1 * SR), int(0.01 * SR)
    body = db(rms(y))
    step = np.abs(np.diff(y))
    return ("%-10s n=%d (%.4f s) | peak %6.2f | RMS %6.2f | crest %5.2f | seam100 %5.2f | "
            "seam10 %5.2f | jump %.2fx | edge %+6.1f %+6.1f | y[0]=%+.5f y[-1]=%+.5f"
            % (tag, len(y), len(y) / SR, db(float(np.max(np.abs(y)))), body,
               db(float(np.max(np.abs(y)))) - body,
               abs(db(rms(y[:m100])) - db(rms(y[-m100:]))),
               abs(db(rms(y[:m10])) - db(rms(y[-m10:]))),
               abs(y[-1] - y[0]) / max(float(np.percentile(step, 99.9)), 1e-12),
               db(rms(y[:m10])) - body, db(rms(y[-m10:])) - body, y[0], y[-1]))


def best_lag(y0, y1):
    """Lag (samples) and normalised correlation of the circular shift y0 -> y1."""
    n = len(y0)
    num = np.fft.irfft(np.fft.rfft(y0) * np.conj(np.fft.rfft(y1)), n)
    e0 = np.maximum(np.fft.irfft(np.fft.rfft(y0 ** 2) * np.conj(np.fft.rfft(np.ones(n))), n), 1e-20)
    r = num / np.sqrt(e0 * float(np.sum(y1 ** 2)))
    lag = int(np.argmax(r))
    return lag, float(r[lag]), float(r[0])


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        return 1
    y0, ya, yb = (decode(p) for p in sys.argv[1:4])
    for tag, y in (("original", y0), ("loopfix", ya), ("edge fix", yb)):
        print(row(tag, y))
    if len(y0) == len(ya):
        lag, r, r0 = best_lag(y0, ya)
        w = int(0.1 * SR)
        rot = np.roll(y0, lag)
        g = [db(rms(ya[i:i + w])) - db(rms(rot[i:i + w])) for i in range(0, len(y0) - w, w)]
        print("loopfix vs original: best lag %d samples (%.3f s), r=%.4f; r at zero lag %.4f; "
              "gain vs rotated original %.2f..%+.2f dB per 100 ms"
              % (lag, lag / SR, r, r0, min(g), max(g)))
    if len(y0) == len(yb):
        core = slice(int(0.5 * SR), len(y0) - int(0.5 * SR))
        d = np.abs(yb[core] - y0[core])
        print("edge fix vs original: body corr %.6f, max|d| %.5f (%.1f dBFS)"
              % (float(np.corrcoef(yb[core], y0[core])[0, 1]), d.max(), db(d.max())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
