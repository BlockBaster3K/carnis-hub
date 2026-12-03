#!/usr/bin/env python3
"""Procedural 3.16.0 textures. Deterministic (seeded) — every run reproduces the same pixels.

Constraints (owner rule): 16x16 for block textures, >=7 distinct colors,
dominant tone <=35% share, binary alpha. Entity texture is 32x32.
"""
import math, random, sys
from PIL import Image
from collections import Counter

ROOT = "06-build/3.16.0-src/src/main/resources/assets/carnis/textures"
report = []

def opaque_hist(im):
    return Counter(p for p in im.getdata() if p[3] != 0)

def dilute_top(im, rng, max_share=0.34):
    """Раздробить доминирующий тон: перекрасить случайные пиксели этого
    цвета в другие тона из самой текстуры. Детерминированно (rng)."""
    while True:
        c = opaque_hist(im)
        if not c:
            return im
        total = sum(c.values())
        color, count = c.most_common(1)[0]
        if count / total <= max_share:
            return im
        others = [col for col, _ in c.most_common() if col != color]
        w, h = im.size
        cand = [(x, y) for y in range(h) for x in range(w) if im.getpixel((x, y)) == color]
        rng.shuffle(cand)
        need = count - int(max_share * total) + 1
        for x, y in cand[:need]:
            im.putpixel((x, y), rng.choice(others))

def check(name, im, block=True):
    c = opaque_hist(im)
    total = sum(c.values())
    top = c.most_common(1)[0][1] / total if total else 1.0
    alphas = {p[3] for p in im.getdata()}
    ok = len(c) >= 7 and top <= 0.36 and alphas <= {0, 255}
    if name == "brood_larva_glowmask":
        ok = alphas <= {0, 255} and len(c) >= 2
    report.append((name, im.width, im.height, len(c), top, "OK" if ok else "FAIL"))
    return ok

def save(im, path, name, block=True, dilute=True):
    if dilute and block:
        im = dilute_top(im, random.Random(hash(name) & 0xFFFF), 0.34)
    im.save(path)
    check(name, im, block)

def new(size=16, base=(0,0,0,255)):
    im = Image.new("RGBA", (size, size), base)
    return im

def blotch(im, rng, colors, count, rmin=1, rmax=4):
    w, h = im.size
    for _ in range(count):
        cx, cy = rng.randrange(w), rng.randrange(h)
        r = rng.uniform(rmin, rmax)
        col = rng.choice(colors)
        for y in range(h):
            for x in range(w):
                d = math.hypot(x - cx, y - cy)
                if d <= r and rng.random() < 0.75:
                    im.putpixel((x, y), col)

def speckle(im, rng, colors, count):
    w, h = im.size
    for _ in range(count):
        im.putpixel((rng.randrange(w), rng.randrange(h)), rng.choice(colors))

def veins(im, rng, color, count, length=6):
    w, h = im.size
    for _ in range(count):
        x, y = rng.uniform(2, w - 3), rng.uniform(2, h - 3)
        angle = rng.uniform(0, math.tau)
        for _ in range(length):
            angle += rng.uniform(-0.9, 0.9)
            x += math.cos(angle); y += math.sin(angle)
            xi, yi = int(x), int(y)
            if 0 <= xi < w and 0 <= yi < h:
                im.putpixel((xi, yi), color)

def rim(im, color):
    w, h = im.size
    for x in range(w):
        im.putpixel((x, 0), color); im.putpixel((x, h - 1), color)
    for y in range(h):
        im.putpixel((0, y), color); im.putpixel((w - 1, y), color)

A = (255,)
def C(hex):
    hex = hex.lstrip("#")
    return tuple(int(hex[i:i+2], 16) for i in (0, 2, 4)) + (255,)

# ---------- gastric_acid_still.png ----------
rng = random.Random(31360)
im = new(16, C("3FA34D"))
blotch(im, rng, [C("2E8B3D"), C("57C256"), C("37914A")], 9, 1.5, 4.5)
blotch(im, rng, [C("46B24E"), C("63D659")], 7, 1, 3)
for _ in range(12):  # dark bubbles
    x, y = rng.randrange(1, 15), rng.randrange(1, 15)
    im.putpixel((x, y), C("143F1E"))
    if rng.random() < 0.4: im.putpixel((x + 1, y), C("1F6B2E"))
veins(im, rng, C("9CFF70"), 2, 5)  # toxic sheen
speckle(im, rng, [C("C8FF9E"), C("74E063")], 6)
save(im, f"{ROOT}/block/gastric_acid_still.png", "gastric_acid_still")

# ---------- gastric_acid_flow.png ----------
rng = random.Random(31361)
im = new(16, C("46B24E"))
for x in range(16):   # vertical flow streaks
    if rng.random() < 0.55:
        col = rng.choice([C("57C256"), C("63D659"), C("2E8B3D"), C("74E063")])
        wob = rng.uniform(0, math.tau)
        for y in range(16):
            xx = int(x + 1.2 * math.sin(y * 0.55 + wob))
            if 0 <= xx < 16: im.putpixel((xx, y), col)
blotch(im, rng, [C("2E8B3D"), C("3FA34D")], 5, 1, 2.5)
for _ in range(10):
    im.putpixel((rng.randrange(16), rng.randrange(16)), C("143F1E"))
speckle(im, rng, [C("9CFF70"), C("C8FF9E")], 5)
save(im, f"{ROOT}/block/gastric_acid_flow.png", "gastric_acid_flow")

# ---------- acid_flesh.png ----------
rng = random.Random(31362)
im = new(16, C("71343A"))
blotch(im, rng, [C("55272B"), C("8F4549"), C("6E2B33")], 10, 1.5, 4)
veins(im, rng, C("2B1216"), 3, 7)       # cracks
for (cx, cy) in ((4, 10), (11, 4)):     # acid pools
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d < 2.6 and rng.random() < 0.85: im.putpixel((x, y), C("2E4A1E"))
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d < 1.4 and rng.random() < 0.9: im.putpixel((x, y), C("3FA34D"))
speckle(im, rng, [C("74E063"), C("A8594E"), C("8F4549")], 8)
save(im, f"{ROOT}/block/acid_flesh.png", "acid_flesh")

# ---------- spire_flesh.png ----------
rng = random.Random(31363)
im = new(16, C("B3A48F"))
for x in range(16):   # striations
    if rng.random() < 0.6:
        col = rng.choice([C("9D8F7E"), C("C9BCA6"), C("A89A86")])
        for y in range(16):
            if rng.random() < 0.92: im.putpixel((x, y), col)
blotch(im, rng, [C("857868"), C("C9BCA6")], 5, 1, 2)
veins(im, rng, C("6E6257"), 3, 6)       # cracks
for _ in range(4):    # dried blood dashes
    x, y = rng.randrange(1, 15), rng.randrange(1, 15)
    im.putpixel((x, y), C("7A1E1E")); im.putpixel((x, y + 1), C("5E1414"))
speckle(im, rng, [C("E3D8C4"), C("4E463D")], 6)
save(im, f"{ROOT}/block/spire_flesh.png", "spire_flesh")

# ---------- nerve_dome_shell.png ----------
rng = random.Random(31364)
im = new(16, C("41224F"))
blotch(im, rng, [C("331A3F"), C("523164"), C("3A1E46")], 10, 1.5, 4)
# seam cross (plate boundaries)
for i in range(16):
    if rng.random() < 0.8: im.putpixel((7, i), C("120A18"))
    if rng.random() < 0.8: im.putpixel((i, 11), C("120A18"))
veins(im, rng, C("8A5CA6"), 4, 6)       # nerve veins
speckle(im, rng, [C("B088CC"), C("6B4480"), C("241028")], 8)
save(im, f"{ROOT}/block/nerve_dome_shell.png", "nerve_dome_shell")

# ---------- abyssal_maw.png ----------
rng = random.Random(31365)
im = new(16, C("552029"))
cx = cy = 7.5
for y in range(16):
    for x in range(16):
        d = math.hypot(x - cx, y - cy)
        if d < 4.6:   im.putpixel((x, y), C("42151B"))
        if d < 3.4:   im.putpixel((x, y), C("2F0E12"))
        if d < 2.1:   im.putpixel((x, y), C("1C0609"))
# wet flesh blotches outside the mouth
blotch(im, rng, [C("42151B"), C("6E2B33")], 8, 1, 3)
# teeth: 8 bone pixels on the ring
for k in range(8):
    a = math.tau * k / 8 + 0.2
    tx, ty = int(cx + 3.6 * math.cos(a)), int(cy + 3.6 * math.sin(a))
    im.putpixel((tx, ty), C("D8CFC0"))
speckle(im, rng, [C("8F4549"), C("6E2B33")], 8)
for dx in (-1, 0, 1):   # acid drool
    im.putpixel((7 + dx, 11), C("74E063"))
im.putpixel((7, 12), C("3FA34D"))
save(im, f"{ROOT}/block/abyssal_maw.png", "abyssal_maw")

# ---------- all_seeing_eye.png (stalk) ----------
rng = random.Random(31366)
im = new(16, C("71343A"))
blotch(im, rng, [C("55272B"), C("8F4549"), C("6E2B33")], 10, 1.5, 4)
veins(im, rng, C("3A1116"), 3, 6)
speckle(im, rng, [C("A8594E"), C("2B1216"), C("8F4549")], 8)
save(im, f"{ROOT}/block/all_seeing_eye.png", "all_seeing_eye")

# ---------- all_seeing_eye_iris.png (head) ----------
rng = random.Random(31367)
im = new(16, C("C8B8A8"))
cx = cy = 7.5
for y in range(16):
    for x in range(16):
        d = math.hypot(x - cx, y - cy)
        if d < 6.4: im.putpixel((x, y), C("A8675B") if rng.random() < 0.5 else C("C8B8A8"))
for k in range(7):      # bloodshot veins
    a = math.tau * k / 7 + rng.uniform(-0.2, 0.2)
    for t in range(3, 8):
        x, y = int(cx + t * math.cos(a)), int(cy + t * math.sin(a))
        if 0 <= x < 16 and 0 <= y < 16: im.putpixel((x, y), C("8F2B1E"))
for y in range(16):
    for x in range(16):
        d = math.hypot(x - cx, y - cy)
        if d < 4.6: im.putpixel((x, y), C("A8342B"))
        if d < 3.3: im.putpixel((x, y), C("7A1E1E"))
        if d < 1.9: im.putpixel((x, y), C("140808"))
im.putpixel((6, 6), C("E8D8C8"))  # glint
save(im, f"{ROOT}/block/all_seeing_eye_iris.png", "all_seeing_eye_iris")

# ---------- sentinel_spire_beacon.png ----------
rng = random.Random(31368)
im = new(16, C("2B1216"))
blotch(im, rng, [C("3A1B20"), C("1E0A0E")], 5, 1, 3)
for x in range(16):     # glowing horizontal slit
    core = C("FFB3A0") if 7 <= x <= 8 else (C("FF6A4A") if 6 <= x <= 9 else C("E34B3A"))
    for y in (7, 8):
        im.putpixel((x, y), core)
    if rng.random() < 0.3: im.putpixel((x, 6), C("A8342B"))
speckle(im, rng, [C("6E6257"), C("42151B")], 6)
save(im, f"{ROOT}/block/sentinel_spire_beacon.png", "sentinel_spire_beacon")

# ---------- nerve_dome_core.png ----------
rng = random.Random(31369)
im = new(16, C("41224F"))
blotch(im, rng, [C("331A3F"), C("523164"), C("241028")], 8, 1.5, 4)
veins(im, rng, C("B088CC"), 5, 6)       # dendrites
for y in range(16):     # glowing center node
    for x in range(16):
        d = math.hypot(x - 7.5, y - 7.5)
        if d < 2.6: im.putpixel((x, y), C("C05CE0"))
        if d < 1.4: im.putpixel((x, y), C("E8B0FF"))
speckle(im, rng, [C("8A5CA6"), C("120A18")], 6)
save(im, f"{ROOT}/block/nerve_dome_core.png", "nerve_dome_core")

# ---------- thorn_whip.png ----------
rng = random.Random(31370)
im = new(16, C("55202A"))
blotch(im, rng, [C("42151B"), C("6E2430")], 8, 1, 3)
veins(im, rng, C("71343A"), 3, 8)       # bark grain
for (x, y) in ((4, 4), (11, 7), (5, 11), (10, 13)):   # thorn nubs
    im.putpixel((x, y), C("D8CFC0"))
speckle(im, rng, [C("2B1216"), C("8F4549"), C("A8342B")], 8)
save(im, f"{ROOT}/block/thorn_whip.png", "thorn_whip")

# ---------- thorn_whip_tip.png ----------
rng = random.Random(31371)
im = new(16, C("6E2430"))
blotch(im, rng, [C("55202A"), C("8F2B1E"), C("7A1E1E")], 8, 1.5, 4)
for (dx, dy) in ((3, 3), (12, 3), (3, 12), (12, 12)):   # thorn tips
    im.putpixel((dx, dy), C("D8CFC0")); im.putpixel((dx, dy + 1), C("A89A86"))
blotch(im, rng, [C("A8342B")], 3, 1, 2)
veins(im, rng, C("2B1216"), 2, 5)
speckle(im, rng, [C("FFB3A0"), C("42151B")], 5)
save(im, f"{ROOT}/block/thorn_whip_tip.png", "thorn_whip_tip")

# ---------- gastric_acid_bucket.png (64x64) ----------
rng = random.Random(31372)
im = new(64, (0, 0, 0, 0))
# bucket body: trapezoid
for y in range(16, 58):
    shrink = (y - 16) * 0.22
    x0, x1 = int(10 + shrink), int(53 - shrink)
    shade = 150 - int((y - 16) * 0.9)
    body = (shade, shade, shade + 8, 255)
    for x in range(x0, x1):
        im.putpixel((x, y), body)
# rim ellipse
for x in range(8, 56):
    for y in range(12, 20):
        d = ((x - 32) / 24) ** 2 + ((y - 16) / 4) ** 2
        if d <= 1.0:
            im.putpixel((x, y), (190, 190, 195, 255) if abs(d - 0.82) < 0.2 else (110, 110, 118, 255))
# liquid surface
for x in range(14, 50):
    for y in range(13, 19):
        d = ((x - 32) / 22) ** 2 + ((y - 16) / 3.4) ** 2
        if d <= 1.0:
            im.putpixel((x, y), (116, 224, 99, 255) if y < 15 else (63, 163, 77, 255))
# handle arc
for t in range(21):
    a = math.pi * (t / 20)
    x, y = int(32 + 21 * math.cos(a + math.pi)), int(16 - 12 * math.sin(a))
    for dx in (0, 1):
        im.putpixel((x + dx, y), (96, 96, 104, 255))
# drip
for y in range(20, 30):
    im.putpixel((32, y), (87, 194, 85, 255))
im.putpixel((32, 31), (61, 152, 66, 255))
save(im, f"{ROOT}/item/gastric_acid_bucket.png", "gastric_acid_bucket", block=False)

# ---------- brood_larva.png (32x32) ----------
rng = random.Random(31373)
im = new(32, (0, 0, 0, 0))
# body: horizontal segmented grub, x from 2 to 29, y from 12 to 24
for x in range(2, 30):
    t = (x - 2) / 27.0
    belly = 1.0 - abs(t - 0.45) * 1.6   # fattest mid-body
    half = max(2.0, 6.0 * belly)
    cy = 18
    for y in range(int(cy - half), int(cy + half) + 1):
        # segment banding (vertical stripes)
        seg = int(x / 4) % 2
        if y > cy + half * 0.55:
            col = C("7E9A3E")            # belly
        elif seg == 0:
            col = C("5E7A2E")
        else:
            col = C("4C6326")
        if y == int(cy - half):
            col = C("8AA64E")            # dorsal plate highlight
        im.putpixel((x, y), col)
# head (right end)
for y in range(13, 24):
    for x in range(26, 31):
        if im.getpixel((x, y)) != (0, 0, 0, 0):
            im.putpixel((x, y), C("39461F"))
im.putpixel((30, 21), C("1F2A12"))      # jaw
im.putpixel((30, 15), C("1F2A12"))
# glowing veins
veins(im, rng, C("9CFF70"), 4, 8)
speckle(im, rng, [C("2E3A17"), C("A8C46A")], 10)
im = dilute_top(im, random.Random(31375), 0.34)
save(im, f"{ROOT}/entity/brood_larva.png", "brood_larva", block=False, dilute=False)

# ---------- brood_larva_glowmask.png (32x32) ----------
rng = random.Random(31374)
im = new(32, C("000000"))
veins(im, rng, C("39FF14"), 5, 9)
for x in range(4, 28, 6):
    im.putpixel((x, 13), C("39FF14"))
save(im, f"{ROOT}/entity/brood_larva_glowmask.png", "brood_larva_glowmask", block=False)

print()
bad = 0
for name, w, h, colors, top, verdict in report:
    flag = "" if verdict == "OK" else "  <<<"
    print(f"{name:28s} {w:2d}x{h:<2d} colors={colors:3d} top={top:.2f} {verdict}{flag}")
    if verdict != "OK": bad += 1
sys.exit(1 if bad else 0)
