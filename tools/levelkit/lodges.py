"""Buildings of a North American mountain valley: log cabins with a porch, and long white lodges with a dark roof."""
import math

import numpy as np

from mesh import box

up = np.array([0, 1.0, 0])
SIZES = {"cabin": (12.5, 8.0, 2.9), "lodge": (40.0, 11.0, 6.2)}          # along the front, depth, height of the walls


def face(bag, mat, a, b, h0, h1, col, size, flip=False):
    """A wall between two points on the ground, seen from the right of a to b."""
    P = np.array([a + up*h0, b + up*h0, b + up*h1, a + up*h1])
    w = np.linalg.norm(b - a)
    bag.add(mat, P, [[2, 1, 0], [3, 2, 0]] if flip else [[0, 1, 2], [0, 2, 3]], [[0, (h1 - h0)/size], [w/size, (h1 - h0)/size], [w/size, 0], [0, 0]], np.repeat([col], 4, 0))


def _walls(h):
    p, x, f, (w, d, tall) = h["at"], h["x"], h["f"], h["size"]
    c = [p + x*a*w/2 + f*b*d/2 for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    return [(c[k], c[(k + 1) % 4], n) for k, n in enumerate((f, x, -f, -x))]


def _upright(bag, mat, a, b, h0, h1, n, col, size):
    """Turns the wall so that it faces n."""
    face(bag, mat, a, b, h0, h1, col, size, flip=np.cross(b - a, up) @ n < 0)


def _roof(bag, h, rise, over, light, cap="shakes"):
    """Two slabs with the ridge along the front, and boarded gables."""
    p, x, f, (w, d, tall) = h["at"], h["x"], h["f"], h["size"]
    for s, n in ((1, f), (-1, -f)):
        deep = d/2 + over[0 if s > 0 else 1]
        drop = rise*deep/(d/2)
        a, b = -x*(w/2 + .8), x*(w/2 + .8)
        ridge, eave = p + up*(tall + rise + .12), p + n*deep + up*(tall + rise + .12 - drop)
        P = np.array([eave + a, eave + b, ridge + b, ridge + a])
        L = np.hypot(deep, drop)/3
        for lift, mat, c, way in ((0, cap, light*.95, 1), (-.2, "boards", light*.38, -1)):
            T = np.array([[0, 1, 2], [0, 2, 3]])
            m = np.cross(P[1] - P[0], P[2] - P[0])
            T = T if (m[1] > 0) == (way > 0) else T[:, ::-1]
            bag.add(mat, P + up*lift, T, [[0, L], [(w + 1.6)/3, L], [(w + 1.6)/3, 0], [0, 0]], np.repeat([c], 4, 0))
        box(bag, "timber", eave - up*.1, x*(w/2 + .8), up*.11, n*.05, light*.8)
        for e in (a, b):                                 # boards along the gables
            m, half = (ridge + eave)/2 + e - up*.1, (ridge - eave)/2
            box(bag, "timber", m, half, np.cross(x, half)/np.linalg.norm(half)*.13, x*.04, light*.8)
    for e, n in ((x, x), (-x, -x)):
        P = np.array([p + e*w/2 - f*d/2 + up*tall, p + e*w/2 + f*d/2 + up*tall, p + e*w/2 + up*(tall + rise)])
        T = [[0, 1, 2]] if np.cross(P[1] - P[0], P[2] - P[0]) @ n > 0 else [[2, 1, 0]]
        yield P, T


def _pane(bag, at, e, n, w, h, style, light):
    u = style % 4/4
    P = np.array([at - e*w - up*h, at + e*w - up*h, at + e*w + up*h, at - e*w + up*h]) + n*.06
    T = [[0, 1, 2], [0, 2, 3]] if np.cross(P[1] - P[0], P[2] - P[0]) @ n > 0 else [[2, 1, 0], [3, 2, 0]]
    bag.add("pane", P, T, [[u, 1], [u + .25, 1], [u + .25, 0], [u, 0]], np.repeat([light], 4, 0))


def _door(bag, at, e, n, light, w=.55):
    P = np.array([at - e*w, at + e*w, at + e*w + up*2.1, at - e*w + up*2.1]) + n*.06
    T = [[0, 1, 2], [0, 2, 3]] if np.cross(P[1] - P[0], P[2] - P[0]) @ n > 0 else [[2, 1, 0], [3, 2, 0]]
    bag.add("door", P, T, [[0, 1], [1, 1], [1, 0], [0, 0]], np.repeat([light], 4, 0))


def cabin(lv, bag, h):
    """Round logs on a stone foot, a porch on posts across the front, and a stone chimney."""
    rng = np.random.default_rng(h["seed"])
    p, x, f, (w, d, tall) = h["at"], h["x"], h["f"], h["size"]
    light = np.maximum(lv.tint((p + up*2)[None])[0], .25)
    wood, low = light*rng.uniform(.80, 1.0), p[1] - h["low"]
    foot, n_logs = .45, 8
    for a, b, n in _walls(h):
        _upright(bag, "wall", a + n*.05, b + n*.05, -low, foot, n, light*.9, 3.0)
        e = (b - a)/np.linalg.norm(b - a)
        a, b = a - e*.28, b + e*.28                      # the logs cross at the corners
        step = (tall - foot)/n_logs
        for k in range(n_logs):                          # each log is a fold: its upper half in the light, its lower half dark
            y = foot + k*step
            P = np.array([a + up*y, b + up*y, b + n*.13 + up*(y + step/2), a + n*.13 + up*(y + step/2), b + up*(y + step), a + up*(y + step)])
            T = np.array([[0, 1, 2], [0, 2, 3], [3, 2, 4], [3, 4, 5]])
            T = T if np.cross(P[1] - P[0], P[2] - P[0]) @ n > 0 else T[:, ::-1]
            L = np.linalg.norm(b - a)/2.6
            v = rng.uniform()
            tone = rng.uniform(.88, 1.06)
            bag.add("timber", P, T, [[0, v], [L, v], [L, v + .09], [0, v + .09], [L, v + .18], [0, v + .18]],
                    np.array([wood*.50]*2 + [wood*1.0]*2 + [wood*1.12]*2)*tone)
    for P, T in _roof(bag, h, d*.30, (2.1, .7), light):
        bag.add("boards", P, T, [[0, 1], [d/2.6, 1], [d/5.2, 0]], np.repeat([wood*.9], 3, 0))
    front = p + f*d/2
    _door(bag, front + f*.12, x, f, light)
    for k, o in enumerate((-.36, -.2, .2, .36)):
        _pane(bag, front + f*.12 + x*o*w + up*1.55, x, f, .78, .62, k, light)
    for n, e in ((x, f), (-x, f)):
        _pane(bag, p + n*(w/2 + .12) + up*1.55, e, n, .8, .6, 1, light)
    # the porch
    box(bag, "timber", front + f*.95 + up*(.16 - low/2), x*w/2, up*(.16 + low/2), f*.95, light*.75)
    rail = [o for o in np.linspace(-.5, .5, 6)]
    for o in rail:
        box(bag, "timber", front + f*1.8 + x*o*(w - .3) + up*(tall - .45)/2, x*.09, up*(tall - .45)/2, f*.09, light*.8)
    for a, b in zip(rail[:-1], rail[1:]):
        if abs(a + b) > .1:
            box(bag, "timber", front + f*1.8 + x*(a + b)/2*(w - .3) + up*1.1, x*(b - a)/2*(w - .3), up*.05, f*.04, light*.8)
    c = p + x*(w/2 + .35) - f*d*.1
    top = tall + d*.30 + .9
    box(bag, "wall", c + up*(top - low)/2, x*.45, up*(top + low)/2, f*.75, light*.95)


def lodge(lv, bag, h):
    """Two floors of white plaster on stone, tall windows in rows, a dark roof and a gabled entrance."""
    p, x, f, (w, d, tall) = h["at"], h["x"], h["f"], h["size"]
    light, low = np.maximum(lv.tint((p + up*3)[None])[0], .25), p[1] - h["low"]
    white, style = light*np.array([.98, .95, .88]), h["seed"] % 4
    for a, b, n in _walls(h):
        _upright(bag, "wall", a + n*.08, b + n*.08, -low, .9, n, light*.9, 3.0)
        _upright(bag, "plaster", a, b, .9, tall, n, white, 3.0)
        span = np.linalg.norm(b - a)
        e = (b - a)/span
        count = max(2, int(span/3.3))
        for k in range(count):
            o = (k + .5)/count*span
            if n @ f > .9 and abs(o - span/2) < 3.2:
                continue
            for y in (2.05, 4.75):
                _pane(bag, a + e*o + up*y, e, n, .95, .72, style, light)
        box(bag, "timber", (a + b)/2 + n*.05 + up*3.4, e*span/2, up*.09, n*.06, light*.6)
    dark = light*np.array([.62, .66, .64])
    for P, T in _roof(bag, h, d*.34, (1.0, 1.0), dark):
        bag.add("boards", P, T, [[0, 2], [d/2.6, 2], [d/5.2, 0]], np.repeat([light*.75], 3, 0))
    # the entrance: a cross gable on posts
    c, half, out = p + f*d/2, 3.0, 3.2
    top = tall + d*.34*.62
    for s in (-1, 1):
        box(bag, "wall", c + f*out + x*s*(half - .3) + up*.7, x*.38, up*(.7 + .2), f*.38, light*.95)
        box(bag, "timber", c + f*out + x*s*(half - .3) + up*(tall/2 + .5), x*.16, up*(tall/2 - .6), f*.16, light*.8)
        a, b = c + up*top, c + x*s*(half + .6) + up*(tall - .5)
        P = np.array([a - f*3.2, a + f*(out + .7), b + f*(out + .7), b - f*.4])
        m = np.cross(P[1] - P[0], P[2] - P[0])
        T = np.array([[0, 1, 2], [0, 2, 3]])
        T = T if m[1] > 0 else T[:, ::-1]
        bag.add("shakes", P, T, [[0, 0], [2, 0], [2, 1.4], [0, 1.4]], np.repeat([dark*.95], 4, 0))
        bag.add("boards", P - up*.15, T[:, ::-1], [[0, 0], [2, 0], [2, 1.4], [0, 1.4]], np.repeat([light*.4], 4, 0))
    P = np.array([c + f*out - x*half + up*(tall - .3), c + f*out + x*half + up*(tall - .3), c + f*out + up*(top - .2)])
    T = [[0, 1, 2]] if np.cross(P[1] - P[0], P[2] - P[0]) @ f > 0 else [[2, 1, 0]]
    bag.add("boards", P, T, [[0, 1.6], [2.2, 1.6], [1.1, 0]], np.repeat([light*.85], 3, 0))
    for o in (-.6, .6):
        _door(bag, c + x*o + up*.1, x, f, light, .58)
    _pane(bag, c + up*4.6, x, f, 1.3, .8, style, light)
    box(bag, "wall", c + f*out/2 + up*(.05 - low/2), x*half, up*(.05 + low/2), f*(out/2 + .4), light*.85)
    for o in (-.34, .34):
        k = p + x*o*w
        box(bag, "wall", k + up*(tall + d*.34 + .2), x*.55, up*1.5, f*.45, light*.9)
