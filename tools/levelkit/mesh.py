"""Small helpers that collect triangles by material."""
import numpy as np

from levelkit import grid_tris, normals


class Bag:
    """Collects triangles by material, one mesh per chunk."""

    def __init__(self):
        self.d = {}

    def add(self, mat, P, T, U, C=None, N=None):
        P, T = np.asarray(P, float).reshape(-1, 3), np.asarray(T).reshape(-1, 3)
        q = self.d.setdefault(mat, [[], [], [], [], [], 0])
        C = np.ones((len(P), 4)) if C is None else np.asarray(C, float).reshape(len(P), -1)
        if C.shape[1] == 3:
            C = np.hstack([C, np.ones((len(P), 1))])
        for k, v in zip(range(5), (P, T + q[5], np.asarray(U, float).reshape(-1, 2), C, normals(P, T) if N is None else N)):
            q[k].append(v)
        q[5] += len(P)

    def write(self, g, name, mats, extras=None):
        prims = [dict(pos=np.concatenate(P), tri=np.concatenate(T), uv=np.concatenate(U), col=np.concatenate(C), nrm=np.concatenate(N), material=mats[m])
                 for m, (P, T, U, C, N, _) in self.d.items()]
        if prims:
            g.mesh(name, prims, extras)
        return sum(len(p["tri"]) for p in prims)


def box(bag, mat, c, x, y, z, col):
    """A box from its centre and three half axes."""
    for a, b, n in ((x, y, z), (-x, y, -z), (-z, y, x), (z, y, -x), (x, -z, y)):
        P = np.array([c + n - a - b, c + n + a - b, c + n + a + b, c + n - a + b])
        bag.add(mat, P, [[0, 1, 2], [0, 2, 3]], [[0, 1], [1, 1], [1, 0], [0, 0]], np.repeat([col], 4, 0))


def panel(bag, mat, c, x, y, col, both=None):
    n = np.cross(x, y)
    n = n/np.linalg.norm(n)*.03
    for s, m in ((1, mat), (-1, both or "post")):
        P = np.array([c + s*n - s*x - y, c + s*n + s*x - y, c + s*n + s*x + y, c + s*n - s*x + y])
        bag.add(m, P, [[0, 1, 2], [0, 2, 3]], [[0, 1], [1, 1], [1, 0], [0, 0]], np.repeat([col], 4, 0))


def strip(P, sides=1):
    """Triangles for a rows by columns grid. Left-hand sides run outward to the left, so they wind the other way."""
    T = grid_tris(*P.shape[:2])
    return T if sides > 0 else T[:, ::-1]
