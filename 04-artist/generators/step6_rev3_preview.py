#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Превью ШАГ 6 rev3: вёдра без «крышки» + проверка бесшовности разливом 4×4 + кадры анимации."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ART = Path(__file__).resolve().parents[1]
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
ROWS = [("infected_slime", "зараза (бордо)"), ("gastric_juice", "кислота (зелёная)")]
CELL = 200


def grid_overlay(size, step):
    g = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    for k in range(0, size, step):
        d.line([(k, 0), (k, size)], fill=(255, 255, 255, 22)); d.line([(0, k), (size, k)], fill=(255, 255, 255, 22))
    return g


def main():
    W = 4 * CELL + 70; H = 2 * (CELL + 60) + 40
    im = Image.new("RGB", (W, H), (14, 12, 18)); d = ImageDraw.Draw(im)
    d.text((10, 10), "ШАГ 6 rev3 — вёдра без крышки | бесшовный разлив 4×4 | течение | кадры", fill=(235, 225, 225), font=FB)
    for r, (nm, lab) in enumerate(ROWS):
        y0 = 40 + r * (CELL + 60)
        # 1) ведро крупно
        b = Image.open(ART / f"textures/item/{nm}_bucket.png").convert("RGBA").resize((CELL, CELL), Image.NEAREST)
        b = Image.alpha_composite(b, grid_overlay(CELL, CELL // 16))
        im.paste(b, (10, y0), b); d.text((10, y0 + CELL + 8), f"ведро: {lab}", fill=(180, 220, 225), font=F)
        d.text((10, y0 + CELL + 26), "горло открыто, крышки нет", fill=(150, 190, 150), font=F)
        # 2) разлив still 4×4 (без сетки — швы были бы видны)
        st = Image.open(ART / f"textures/block/{nm}_still.png").convert("RGBA").crop((0, 0, 16, 16))
        pool = Image.new("RGBA", (64, 64))
        for yy in range(4):
            for xx in range(4): pool.paste(st, (xx * 16, yy * 16))
        pool = pool.resize((CELL, CELL), Image.NEAREST)
        im.paste(pool, (20 + CELL, y0), pool)
        d.text((20 + CELL, y0 + CELL + 8), "разлив 4×4 блока (still)", fill=(180, 220, 225), font=F)
        d.text((20 + CELL, y0 + CELL + 26), "швов нет", fill=(150, 190, 150), font=F)
        # 3) течение 2×2
        fl = Image.open(ART / f"textures/block/{nm}_flow.png").convert("RGBA").crop((0, 0, 32, 32))
        fp = Image.new("RGBA", (64, 64))
        for yy in range(2):
            for xx in range(2): fp.paste(fl, (xx * 32, yy * 32))
        fp = fp.resize((CELL, CELL), Image.NEAREST)
        im.paste(fp, (30 + 2 * CELL, y0), fp)
        d.text((30 + 2 * CELL, y0 + CELL + 8), "течение 2×2 (flow, кадр 0)", fill=(180, 220, 225), font=F)
        d.text((30 + 2 * CELL, y0 + CELL + 26), "скролл целыми px", fill=(150, 190, 150), font=F)
        # 4) 8 кадров подряд
        strip = Image.open(ART / f"textures/block/{nm}_still.png").convert("RGBA")
        cs = Image.new("RGBA", (CELL, CELL), (24, 22, 28))
        for f in range(16):
            fr = strip.crop((0, f * 16, 16, (f + 1) * 16)).resize((CELL // 4, CELL // 4), Image.NEAREST)
            cs.paste(fr, ((f % 4) * (CELL // 4), (f // 4) * (CELL // 4)))
        im.paste(cs, (40 + 3 * CELL, y0), cs)
        d.text((40 + 3 * CELL, y0 + CELL + 8), "все 16 кадров (цикл 1.6 с)", fill=(180, 220, 225), font=F)
        d.text((40 + 3 * CELL, y0 + CELL + 26), "кадр 15 → кадр 0 стыкуется", fill=(150, 190, 150), font=F)
    im.save(ART / "previews/step6_fluids_buckets_rev3.png")

    # лист сравнения вёдер: rev2 (с «крышкой») -> rev3 — берём rev2 из git
    import subprocess
    cmp = Image.new("RGB", (2 * CELL + 60, 2 * (CELL + 56) + 46), (14, 12, 18)); cd = ImageDraw.Draw(cmp)
    cd.text((10, 12), "ВЁДРА: rev2 (крышка) → rev3 (открытое горло)", fill=(235, 225, 225), font=FB)
    for r, (nm, lab) in enumerate(ROWS):
        y0 = 40 + r * (CELL + 56)
        old = subprocess.run(["git", "show", f"HEAD:04-artist/textures/item/{nm}_bucket.png"],
                             cwd=ART.parent, capture_output=True).stdout
        import io
        o = Image.open(io.BytesIO(old)).convert("RGBA").resize((CELL, CELL), Image.NEAREST)
        o = Image.alpha_composite(o, grid_overlay(CELL, CELL // 16))
        n = Image.open(ART / f"textures/item/{nm}_bucket.png").convert("RGBA").resize((CELL, CELL), Image.NEAREST)
        n = Image.alpha_composite(n, grid_overlay(CELL, CELL // 16))
        cmp.paste(o, (10, y0), o); cmp.paste(n, (20 + CELL, y0), n)
        cd.text((10, y0 + CELL + 8), f"БЫЛО (rev2): {lab.split()[0]}", fill=(230, 170, 170), font=F)
        cd.text((20 + CELL, y0 + CELL + 8), f"СТАЛО (rev3): {lab.split()[0]}", fill=(150, 200, 150), font=F)
    cmp.save(ART / "previews/step6_buckets_rev3_compare.png")
    print("previews ok")


if __name__ == "__main__":
    main()
