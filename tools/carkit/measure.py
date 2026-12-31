"""python3 measure.py srally2.zip   Measure how the eight original cars are built, from your own dump.

Prints the numbers behind the budgets in build.py and the skill. It writes no game data.
"""
import os
import struct
import sys
from collections import Counter, defaultdict
from zipfile import ZipFile

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../docs/srally2"))
from verify_vehicle import program

NAMES = "Celica Delta Impreza Stratos Corolla Escort Lancer Peugeot".split()
RECORDS, STRIDE, MODELS = 0xEAA0C, 344, 0xA4BA8
SHEETS = {(0, 0): "left", (0, 128): "right", (0, 256): "rear", (256, 256): "front", (512, 0): "top"}


def signed(v, bits):
    return v - (1 << bits) if v >> (bits - 1) else v


class Rom:
    def __init__(self, path):
        self.image = bytes(program(path))
        lanes = np.empty(0x2000000, "<u2")
        with ZipFile(path) as z:
            for k in range(16):
                lanes[k::16] = np.frombuffer(z.read(f"mpr-{20616+k}.{26+k}"), "<u2")
        self.words = lanes.view("<u4")

    def u32(self, a):
        return struct.unpack_from(">I", self.image, a)[0]

    def f32(self, a):
        return struct.unpack_from(">f", self.image, a)[0]

    def model(self, i):
        """List of (header, corners). A corner is x, y, z, u, v."""
        p, last, faces = self.u32(MODELS + 16*i), [], []
        while True:
            h = [int(w) for w in self.words[p:p+7]]
            p += 7
            face = [last[k] for k in range(4) if h[0] >> k & 1]
            while len(face) < (4 if h[0] & 64 else 3):
                w = [int(x) for x in self.words[p:p+4]]
                p += 4
                face.append([signed(x >> 8, 24)/2048 for x in w[:3]] + [w[3] >> 16, w[3] & 65535])
            last = face
            faces.append((h, np.array(face)))
            if h[1] & 4:
                return faces


def topology(faces):
    ids = [[tuple(np.round(p[:3]*2048).astype(int)) for p in f] for _, f in faces]
    parent = {}
    def root(a):
        while parent[a] != a:
            parent[a] = a = parent[parent[a]]
        return a
    for f in ids:
        for a in f:
            parent.setdefault(a, a)
        for a in f[1:]:
            parent[root(a)] = root(f[0])
    biggest = max(Counter(root(f[0]) for f in ids).values())/len(ids)
    points = set(parent)
    mirrored = np.mean([(-a, b, c) in points or any((d - a, b, c) in points for d in (-1, 1)) for a, b, c in points])
    return len(points), biggest, mirrored


def main(path):
    rom = Rom(path)
    field = lambda s, o: rom.u32(RECORDS + STRIDE*s + o)
    print("car       length width height  wheelbase track  wheel r   polygons by level        verts  one skin  mirrored  quads")
    density = defaultdict(list)
    for s, name in enumerate(NAMES):
        body = rom.model(field(s, 0))
        P = np.concatenate([f for _, f in body])[:, :3]
        size = P.max(0) - P.min(0)
        at = [[rom.f32(RECORDS + STRIDE*s + 0x94 + 12*i + 4*k) for k in range(3)] for i in range(4)]
        wheel = np.concatenate([f for _, f in rom.model(field(s, 0x1C))])[:, :3]
        levels = [len(rom.model(field(s, o))) for o in (0, 0x18, 0x3C, 0x44)]
        n, skin, mirrored = topology(body)
        quads = np.mean([len(f) == 4 for _, f in body])
        print(f"{name:9} {size[2]:.2f}  {size[0]:.2f}  {size[1]:.2f}    {at[0][2]-at[2][2]:.3f}     {at[1][0]-at[0][0]:.2f}   {wheel[:, 1].max():.3f}     "
              f"{'/'.join(map(str, levels)):20} {n:6}   {skin:6.0%}   {mirrored:6.0%}   {quads:4.0%}")
        for h, f in body:
            key = (((h[4] & 31) << 1 | h[5] >> 7 & 1)*32, (h[5] & 31)*32)
            if h[6] >> 10 & 1 and key in SHEETS:
                density[s, SHEETS[key]].append(f * [1, 1, 1, *(2*[1 if h[1] & 64 else .125])])
    print("\nTexels per metre on each livery sheet, median of polygons that are flat projections")
    axes = {"left": (2, 1), "right": (2, 1), "front": (0, 1), "rear": (0, 1), "top": (0, 2)}
    for sheet, (a, b) in axes.items():
        row = []
        for s in range(8):
            fits = []
            for f in density[s, sheet]:
                M = np.c_[f[:, a], f[:, b], np.ones(len(f))][:3]
                if abs(np.linalg.det(M)) > 1e-3:
                    c = np.linalg.solve(M, f[:3, 3:5])
                    fits.append((abs(c[0, 0]), abs(c[1, 1])))
            row.append("x".join(f"{v:.0f}" for v in np.median(fits, axis=0)))
        print(f"{sheet:6}", "  ".join(f"{NAMES[i]} {r}" for i, r in enumerate(row)))


if __name__ == "__main__":
    main(sys.argv[1])
