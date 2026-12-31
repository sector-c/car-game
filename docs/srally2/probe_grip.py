"""Numerical probe for the 0x57E00 path. Run beside verify_vehicle.py."""
import math
import struct
import sys
from verify_vehicle import program


def coefficients(image, rear):
    def constant(offset):
        return struct.unpack_from(">f", image, offset)[0]

    return (constant(0xF465C), constant(0xF4660),
            constant(0xF4668 if rear else 0xF4664),
            constant(0xF4670 if rear else 0xF466C),
            constant(0xF4650) * constant(0xF4AAC))


def correction(params, x, y, z, load):
    scale, speed_scale, gain, drop, cap = params
    length = math.hypot(x, y)
    if load <= 0 or length == 0:
        return 0., 0.
    q = length / (1 + math.hypot(y, z) / speed_scale) / scale
    response = q if q <= 1 else 1 - drop + drop / q
    magnitude = min(cap, gain * load * response)
    return -x / length * magnitude, -y / length * magnitude


def probe(image):
    for rear in (False, True):
        params = coefficients(image, rear)
        scale, _, gain, drop, cap = params
        print("rear" if rear else "front", "gain", round(gain, 3), "drop", round(drop, 3))
        for q in (0, .5, 1, 2, 5, 10):
            dx, dy = correction(params, scale*q, 0, 0, .5)
            print(f"q={q:4g} magnitude={math.hypot(dx, dy):.5f}")
        assert correction(params, 1, 0, 0, 0) == (0, 0)
        assert correction(params, 0, 0, 1, 1) == (0, 0)
        assert math.isclose(correction(params, scale, 0, 0, 10)[0], -cap)
        assert math.isclose(correction(params, -scale, 0, 0, .5)[0], .5 * gain)
        assert math.isclose(correction(params, scale*2, 0, 0, .5)[0],
                            -.5 * gain * (1 - drop/2))
        assert math.isclose(correction(params, scale, 0, params[1], .5)[0], -.25 * gain)


if __name__ == "__main__":
    probe(program(sys.argv[1]))
