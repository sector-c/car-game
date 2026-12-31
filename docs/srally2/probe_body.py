"""Isolated body response probe. Run alongside verify_vehicle.py with a local ZIP."""
import math
import struct
import sys
from verify_vehicle import program


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def total(vectors):
    return tuple(map(sum, zip(*vectors)))


def response(image, slot, forces):
    """Identity body rotation, zero steer, no extra inputs. Before gravity and decay."""
    if slot not in range(8) or len(forces) != 4:
        raise ValueError("Expected selector 0..7 and four wheel vectors")
    geom = struct.unpack_from(">I", image, 0xF483C + 4*slot)[0]
    preset = struct.unpack_from(">I", image, 0xF4A94)[0]
    g = struct.unpack_from(">14f", image, geom)
    t = struct.unpack_from(">28f", image, preset)
    points = []
    for i in range(4):
        axle = i // 2
        points.append((g[axle] if i % 2 else -g[axle],
                       -t[9 + axle] - g[4 + axle],
                       g[2] if axle == 0 else -g[3]))
    moment = total(cross(f, r) for f, r in zip(forces, points))
    gains = g[11], g[12]*t[7], g[13]
    return (tuple(x/g[10] for x in total(forces)),
            tuple(x*k for x, k in zip(moment, gains)))


def probe(image):
    zero = (0, 0, 0)
    left, right = (-1, 0, 0), (1, 0, 0)
    for slot in range(8):
        dv, dw = response(image, slot, [right, right, left, left])
        assert dv == zero and dw[0] == 0 and abs(dw[2]) < 1e-10
        assert dw[1] < 0
        _, reverse = response(image, slot, [left, left, right, right])
        assert reverse[1] == -dw[1]
        push, turn = response(image, slot, [right]*4)
        assert math.isclose(push[0], .004) and abs(turn[1]) < 1e-10
        _, roll = response(image, slot, [(0, 1, 0), (0, -1, 0), zero, zero])
        print(f"{slot}  yaw {dw[1]:+.9f}  roll {roll[2]:+.9f}")


if __name__ == "__main__":
    probe(program(sys.argv[1]))
