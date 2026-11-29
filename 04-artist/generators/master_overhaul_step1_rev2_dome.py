"""STEP 1 rev2 — nerve_dome: палитра Интегратора 1.18.0 (jar v3.18.0).

Директор: nerve_dome обязан использовать палитру Интегратора 1.18.0 (совпадение с
блок-текстурой обязательно). Эталон извлечён из carnis-3.18.0.jar (release v3.18.0):
  assets/carnis/textures/block/nerve_dome_core.png  (16x16, 9 цветов)
  assets/carnis/textures/block/nerve_dome_shell.png (16x16, 9 цветов)
Сохранены в 04-artist/reference/integrator_3_18_0/.

Геометрия/UV dome v2 НЕ меняются (D5 уже 0/0). Меняется только диффуз: каждая грань
заливается тайлингом соответствующей блок-текстуры (shell = структура/арки/воротник,
core = мембраны/замковый камень/apex). Эмиссив — ЦИАН #00FFFF по директиве cyan_all
(яркие поры core-текстуры -> циан glowmask/_e). Альфа бинарная {0,255}.
"""
import json, os
from PIL import Image

ART = os.path.join(os.path.dirname(__file__), "..")
REF = os.path.join(ART, "reference", "integrator_3_18_0")
GLOW = (0, 255, 255, 255)
# яркие "поры" core-текстуры Интегратора -> эмиссив циан
CORE_GLOW_SRC = {(192, 92, 224), (232, 176, 255), (176, 136, 204)}


def load_src(name):
    im = Image.open(os.path.join(REF, name)).convert("RGBA")
    return im.load(), im.size


def main():
    geo_path = os.path.join(ART, "models", "nerve_dome.geo.json")
    g = json.load(open(geo_path))
    geo = g["minecraft:geometry"][0]
    W = geo["description"]["texture_width"]
    H = geo["description"]["texture_height"]
    shell, ss = load_src("nerve_dome_shell.png")
    core, cs = load_src("nerve_dome_core.png")

    tex = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tp, gp = tex.load(), glow.load()

    def is_core(bone):
        return bone.startswith("membrane") or bone in ("keystone", "apex_rim")

    overflow = False
    for bone in geo["bones"]:
        src, (sw, sh) = (core, cs) if is_core(bone["name"]) else (shell, ss)
        for cube in bone.get("cubes", []):
            for face, rect in cube["uv"].items():
                u, v = rect["uv"]
                w, h = rect["uv_size"]
                w, h = int(abs(w)), int(abs(h))
                if u + w > W or v + h > H:
                    overflow = True
                for j in range(h):
                    for i in range(w):
                        sx, sy = (u + i) % sw, (v + j) % sh
                        r, gg, b, a = src[sx, sy]
                        tp[u + i, v + j] = (r, gg, b, 255)
                        if is_core(bone["name"]) and (r, gg, b) in CORE_GLOW_SRC:
                            gp[u + i, v + j] = GLOW

    # _e = циан там, где glowmask
    e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ep = e.load()
    for y in range(H):
        for x in range(W):
            if gp[x, y][3] > 0:
                ep[x, y] = GLOW

    tex.save(os.path.join(ART, "textures", "nerve_dome.png"))
    glow.save(os.path.join(ART, "textures", "nerve_dome_glowmask.png"))
    e.save(os.path.join(ART, "textures", "nerve_dome_e.png"))

    px = [p for p in tex.getdata() if p[3] > 0]
    cols = set(px)
    top = max(cols, key=px.count)
    gpx = sum(1 for p in glow.getdata() if p[3] > 0)
    alphas = set(p[3] for p in tex.getdata())
    print(f"nerve_dome rev2: tex={W} overflow={overflow} opaque_colors={len(cols)} "
          f"top={px.count(top)/len(px)*100:.1f}% {top} glow_px={gpx} alpha={sorted(alphas)}")


if __name__ == "__main__":
    main()
