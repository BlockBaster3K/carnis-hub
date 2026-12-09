"""Сужение плоского скин-слоя на один тексель с учётом рёбер куба."""
import numpy as np

# Соответствия рёбер в локальных UV (те же геометрические рёбра куба).
EDGES = [
    (('north','left'),('east','left'),False), (('north','right'),('west','right'),False),
    (('south','right'),('east','right'),False), (('south','left'),('west','left'),False),
    (('north','top'),('up','top'),True), (('south','top'),('up','bottom'),False),
    (('north','bottom'),('down','bottom'),True), (('south','bottom'),('down','top'),False),
    (('east','top'),('up','right'),False), (('west','top'),('up','left'),True),
    (('east','bottom'),('down','right'),True), (('west','bottom'),('down','left'),False),
]

def edge_indices(mask, side, inward=0):
    h,w=mask.shape
    # Узкая грань может иметь ширину или высоту в один тексель.
    inward=min(inward, (w if side in ('left','right') else h)-1)
    if side=='left': return [(j,inward) for j in range(h)]
    if side=='right': return [(j,w-1-inward) for j in range(h)]
    if side=='top': return [(inward,i) for i in range(w)]
    return [(h-1-inward,i) for i in range(w)]

def erode_faces(masks):
    """Четырёхсвязное сужение на один тексель по замкнутой поверхности куба.

    На рёбрах сосед берётся с соседней грани, а не как искусственная пустота.
    На углах парные граничные тексели согласуются, чтобы не разорвать шов.
    """
    m={face:np.asarray(mask,dtype=bool) for face,mask in masks.items()}
    keep={face:a.copy() for face,a in m.items()}
    for face,a in m.items():
        k=keep[face]
        k[:,1:] &= a[:,:-1]; k[:,:-1] &= a[:,1:]
        k[1:,:] &= a[:-1,:]; k[:-1,:] &= a[1:,:]
    for (fa,ea),(fb,eb),reverse in EDGES:
        aa=edge_indices(m[fa],ea); bb=edge_indices(m[fb],eb)
        ai=edge_indices(m[fa],ea,1); bi=edge_indices(m[fb],eb,1)
        if reverse: bb.reverse(); bi.reverse()
        assert len(aa)==len(bb)
        for a,b,ia,ib in zip(aa,bb,ai,bi):
            keep[fa][a] &= m[fb][ib]
            keep[fb][b] &= m[fa][ia]
    # Три грани встречаются в каждом углу. Идём до фиксированной точки.
    for _ in range(8):
        changed=False
        for (fa,ea),(fb,eb),reverse in EDGES:
            aa=edge_indices(m[fa],ea);bb=edge_indices(m[fb],eb)
            if reverse: bb.reverse()
            for a,b in zip(aa,bb):
                both=bool(keep[fa][a] and keep[fb][b])
                if keep[fa][a]!=both or keep[fb][b]!=both: changed=True
                keep[fa][a]=keep[fb][b]=both
        if not changed: break
    return keep
