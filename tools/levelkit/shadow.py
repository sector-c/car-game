"""Sharp shadows on the road, baked into one small see-through picture per chunk.

Every triangle beside or above the road is thrown along the sunlight onto the road and drawn there. Vertex colours
alone can only hold one shade every four metres, which turns the edge of a building's shadow into a blur.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from mesh import strip
from route import STEP

SLAB, FINE, PER_M, ACROSS = 16.0, 14, 12, 128      # metres per piece, pixels per metre while drawing and when stored, pixels across
NO_SHADOW = {"lot", "pave", "kerb", "paint", "marks", "canopy"}


def casters(bags):
    out = []
    for bag in bags:
        for mat, (P, T, *_) in bag.d.items():
            if mat not in NO_SHADOW and not mat.startswith("road_"):
                out.append(np.concatenate(P)[np.concatenate(T)])
    return np.concatenate(out)


def cast(lv, tris, a, b, lo=-1.0, hi=1.0):
    """Shade over the road from a to b: rows along it, columns across it, 0 to 255."""
    r, sun = lv.route, lv.sun
    rows = int((b - a)*PER_M)
    out = np.zeros((rows, ACROSS), "u1")
    s = a + (np.arange(rows) + .5)/PER_M
    low, high = tris[..., 1].min(1), tris[..., 1].max(1)
    for s0 in np.arange(a, b, SLAB):
        k = np.flatnonzero((s >= s0) & (s < s0 + SLAB))
        mid = min(int((s0 + SLAB/2)/STEP), r.n - 1)
        if hasattr(lv, "under") and lv.under[mid]:
            continue
        h = r.pos[mid, 1]
        half = r.width[mid]/2
        c = r.pos[mid][[0, 2]]
        reach = np.hypot(SLAB/2 + 1, half*max(abs(lo), abs(hi))) + 2
        up = high > h + .08
        t = tris[up]
        drop = np.maximum(t[..., 1] - h, 0)/sun[1]
        q = t[..., [0, 2]] - sun[[0, 2]]*drop[..., None] - c
        near = ((q.min(1) < reach) & (q.max(1) > -reach)).all(1)
        size = int(reach*2*FINE)
        im = Image.new("L", (size, size))
        d = ImageDraw.Draw(im)
        for tri in ((q[near] + reach)*FINE).reshape(-1, 6).tolist():
            d.polygon(tri, fill=255)
        im = np.asarray(im.filter(ImageFilter.GaussianBlur(1.1)))
        u = (lo + (np.arange(ACROSS) + .5)/ACROSS*(hi - lo))*half
        i = np.clip(s[k]/STEP, 0, r.n - 1.001)
        j = i.astype(int)
        f = (i - j)[:, None]
        pos = (r.pos[j]*(1 - f) + r.pos[j + 1]*f)[:, [0, 2]]
        right = (r.right[j]*(1 - f) + r.right[j + 1]*f)[:, [0, 2]]
        w = pos[:, None] + right[:, None]*u[None, :, None] - c
        px = np.clip(((w + reach)*FINE).astype(int), 0, size - 1)
        out[k] = im[px[..., 1], px[..., 0]]
    return out


def overlay(lv, g, tris, n, a, b, strength):
    """The shadow picture of one chunk as a strip that lies on the road."""
    shade = cast(lv, tris, a, b)
    if shade.max() < 20:
        return 0
    im = np.zeros((*shade.shape, 4), "u1")
    im[..., :3] = (9, 12, 20)
    im[..., 3] = shade*strength
    mat = g.material(f"overlay_canopy_{n:02d}", Image.fromarray(im), alpha="BLEND")
    P, _ = lv.road_strip(lv.rows(a, b), across=4, lift=.024)
    v = (lv.route.s[lv.rows(a, b)] - a)/(b - a)
    T = strip(P)
    uv = np.stack([np.tile(np.linspace(.002, .998, 5), (len(v), 1)), np.repeat(np.clip(v, .001, .999)[:, None], 5, 1)], -1)
    g.mesh(f"overlay_shadow_{n:02d}", [dict(pos=P.reshape(-1, 3), tri=T, uv=uv.reshape(-1, 2), material=mat)])
    return len(T)
