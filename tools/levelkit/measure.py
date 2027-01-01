"""python3 measure.py FOLDER

Prints how the Hakone course was built, from your own unpacked copy of A_HAKONE_DAY_EXT. It reads the models and
writes nothing. FOLDER is the one that holds COMMON and HAKONE. Takes a second or two.
"""
import collections
import glob
import gzip
import os
import re
import struct
import sys

import numpy as np

UNIT = 14.0      # model units per metre, from the parked cars: about 60 by 25 by 16 units
U = lambda b, o, f: struct.unpack_from("<" + f, b, o)


def models(root):
    """Yields section, layer, name and the parts of each model. The .lua load list says where each one sits."""
    course = os.path.join(root, "HAKONE", "model")
    text = open(glob.glob(course + "/LOADLIST*.lua")[0], encoding="latin1").read().replace("\r", "")
    for block in re.split("SECTION_ID", text)[1:]:
        sec = re.search(r"\d+", block).group()
        data = gzip.open(glob.glob(f"{course}/bin/*SECT{sec}.bin")[0]).read()
        for layer in re.findall(r"(\w{4})_ADDR", block):
            a = [int(x) for x in re.findall(r"\d+", re.search(layer + r"_ADDR = \{(.*?)\}", block, re.S).group(1))]
            names = re.findall(r'"(.*?)"', re.search(layer + r"_NAME = \{(.*?)\}", block, re.S).group(1))
            for name, o, n in zip(names, a[::2], a[1::2]):
                yield int(sec), layer, name.split("PICE_")[1], list(parts(data[o:o + n]))


def parts(b):
    """NDWD model: 48 byte header, 48 byte objects and parts, then indices, then vertices."""
    assert b[:4] == b"NDWD"
    count, (isize, vbase, vsize) = U(b, 10, "H")[0], U(b, 16, "3I")
    ibase = isize + 48
    vbase += ibase
    for k in range(count):
        n, at = U(b, 48 + 48*k + 42, "HI")
        for j in range(n):
            p0, v0, _, nv, vt, ut = U(b, at + 48*j, "3IHBB")
            ni, flag = U(b, at + 48*j + 32, "HH")
            idx = np.frombuffer(b, "<u2", ni, ibase + p0).astype(int)
            normal, color, sets = {0: 0, 6: 8}[vt & 15], {0: 0, 2: 4}[ut & 15], ut >> 4       # the only kinds in this course
            raw = np.frombuffer(b, "u1", nv*(12 + normal + color + 4*sets), vbase + v0).reshape(nv, -1)
            pos = raw[:, :12].copy().view("<f4").astype(float)
            uv = raw[:, 12 + normal + color:].copy().view("<f2").reshape(nv, sets, 2).astype(float)
            yield pos, triangles(idx, flag), uv, raw[:, 12 + normal:15 + normal] if color else None


def triangles(idx, flag):
    if flag & 0x4000:
        return idx.reshape(-1, 3)
    t = np.stack([idx[:-2], idx[1:-1], idx[2:]], 1)                 # strips, cut by 65535
    good = (t != 65535).all(1) & (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    return t[good]


def main(root):
    KIND = ((r"HKtree|plants|handbush", "plants"), ("XEXT_Parking", "parked cars"), (r"HKetc|mtTop|mist|.?Cover", "far cards"),
            (r"romen|roadline|HKt|HKrep|XEXT_road|shadow", "road and overlays"), ("roadside", "roadsides"), ("ground", "ground"), ("", "rails, lamps, signs"))
    tris, shade, edges, across = collections.Counter(), collections.defaultdict(list), {}, []
    draws = 0
    for sec, layer, name, ps in models(root):
        if layer == "REFC":                       # a second, simpler copy of everything for reflections
            tris["reflection copy"] += sum(len(p[1]) for p in ps)
            continue
        kind = next(k for pat, k in KIND if re.match(pat, name))
        draws += len(ps)
        for pos, t, uv, col in ps:
            tris[kind] += len(t)
            if col is not None:
                shade[kind].append(col.mean(1))
            if name.startswith("romen"):
                u, v = uv[:, 1].T                  # second UV set: 0 to 1 across the road, .5 on the centre line
                e = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0)
                du, dv = abs(u[e[:, 0]] - u[e[:, 1]]), abs(v[e[:, 0]] - v[e[:, 1]])
                L = np.linalg.norm(pos[e[:, 0]] - pos[e[:, 1]], axis=1)
                across += list(2*L[(dv < .01) & (abs(du - .5) < .02)]/UNIT)
                for a, b in e[(du < .01) & (dv > .01) & (abs(u[e[:, 0]] - .5) < .02)]:
                    ka, kb = (tuple(np.round(pos[i]/3).astype(int)) for i in (a, b))
                    edges.setdefault(ka, (pos[a], set()))[1].add(kb)
                    edges.setdefault(kb, (pos[b], set()))[1].add(ka)
    best = []
    seen = set()
    for first in [k for k in edges if len(edges[k][1]) == 1]:
        if first in seen:
            continue
        path = [first]
        seen.add(first)
        while True:
            more = [k for k in edges[path[-1]][1] if k not in seen]
            if not more:
                break
            path.append(more[0])
            seen.add(more[0])
        best = max(best, path, key=len)
    P = np.array([edges[k][0] for k in best])/UNIT
    row = np.linalg.norm(np.diff(P, axis=0), axis=1)
    d = np.concatenate([[0], np.cumsum(row)])
    s = np.arange(0, d[-1], 5)
    Q = np.stack([np.interp(s, d, P[:, i]) for i in range(3)], 1)
    w = np.exp(-.5*(np.arange(-4, 5)/1.5)**2)
    Q = np.stack([np.convolve(c, w/w.sum(), "valid") for c in Q.T], 1)
    k = np.diff(np.unwrap(np.arctan2(np.diff(Q[:, 2]), np.diff(Q[:, 0]))))/5
    R, grade = 1/np.maximum(abs(k), 1e-5), abs(np.diff(Q[:, 1]))/5*100
    sign = np.where(R < 200, np.sign(k), 0)
    cuts = np.flatnonzero(np.diff(sign)) + 1
    bends = [(np.degrees(abs(k[r].sum()*5)), R[r].min()) for r in np.split(np.arange(len(k)), cuts) if sign[r[0]]]
    bends = np.array([b for b in bends if b[0] > 10])
    km, q = d[-1]/1000, lambda a: " / ".join(f"{x:.1f}" for x in np.percentile(a, [10, 50, 90]))
    print(f"road length            {km:.2f} km, one way")
    print(f"road width             {q(across)} m (10th, 50th, 90th percentile)")
    print(f"rows along the road    {q(row)} m apart, two quads across")
    print(f"corners                {len(bends)}, turning {q(bends[:, 0])} degrees, tightest radius {q(bends[:, 1])} m")
    print("share by radius        " + ", ".join(f"{a} {m.mean()*100:.0f}%" for a, m in (("under 40 m", R < 40), ("40 to 80", (R >= 40) & (R < 80)), ("80 to 200", (R >= 80) & (R < 200)), ("over 200", R >= 200))))
    print(f"gradient               {q(grade)} %")
    shown = sum(n for a, n in tris.items() if a != "reflection copy")
    print(f"triangles              {shown:,}, {shown/km:,.0f} per km, in {draws} draw calls")
    for a, n in tris.most_common():
        print(f"  {a:21}{n:>10,}" + (f"  {n/shown*100:4.1f}%" if a != "reflection copy" else ""))
    print("baked brightness       " + ", ".join(f"{a} {q(np.concatenate(shade[a]))}" for a in ("plants", "roadsides", "ground")) + " of 255")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
