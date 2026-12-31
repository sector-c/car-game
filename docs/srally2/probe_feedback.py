"""Steering force and cabinet clutch rules. Run alongside verify_vehicle.py with a local ZIP."""
import math
import struct
import sys
import zipfile
from verify_vehicle import program

SURFACE_GAIN = 0x135504
SHAKE_GAIN = 0x1354CC
CLUTCH_PERIOD = 0x13548C


def table(image, address, kind):
    return struct.unpack_from(f">14{kind}", image, address)


def base_force(image, steer, change, drift, side, grip, surface):
    """Spring plus damper in -63..63, before rumble. drift is |angle|/limit, side its sign."""
    spring = int((1 - drift)*grip*min(96*abs(steer), 32))
    spring = spring if steer >= 0 else -spring
    damper = math.copysign(min(1000*abs(change), 63), change)
    if side*change < 0:
        damper *= 1 - drift
    return (spring + damper)*table(image, SURFACE_GAIN, "f")[surface]


def drive_byte(force, setting=10, bit=0):
    """0x78DE4: force -1..1 to the drive board byte. bit alternates 0/1 each frame."""
    strength = setting*.0633
    x = max(-1.0, min(1.0, force))
    value = int(x*(1 - (1 - strength)*abs(math.sin(x*math.pi/2)))*128)
    n = min(abs(value), 126)
    return (n >> 1) + (n & bit) + (0x40 if value < 0 else 0)


def torque(board, byte):
    """Motor torque value written to port 2A: 80 is none, larger pushes one way, smaller the other."""
    assert 0 <= byte < 0x80
    return board[(0x2A62 if byte < 0x40 else 0x2AA2) + (byte & 0x3F)]


def main(path):
    image = program(path)
    with zipfile.ZipFile(path) as z:
        board = z.read("epr-20512.bin")
    for n in range(64):
        assert torque(board, n) == 0x80 + n and torque(board, 0x40 + n) == 0x80 - n
    print("drive board: 00-3F gives torque 80+n, 40-7F gives torque 80-n")
    print("force   " + "  ".join(f"set {s:2}" for s in (0, 5, 10, 15)))
    for force in (.1, .25, .5, .75, 1.0):
        row = [torque(board, drive_byte(force, s)) - 0x80 for s in (0, 5, 10, 15)]
        print(f"{force:5.2f}   " + "  ".join(f"{v:6}" for v in row))
    print("surface  force gain  shake gain  clutch period")
    for i, row in enumerate(zip(table(image, SURFACE_GAIN, "f"), table(image, SHAKE_GAIN, "f"),
                                table(image, CLUTCH_PERIOD, "I"))):
        print(f"{i:7}  {row[0]:10.1f}  {row[1]:10.0f}  {row[2]:13}")
    print("tarmac, half lock held, no drift:", base_force(image, .5, 0, 0, 1, 1, 0))
    print("gravel, half lock held, no drift:", round(base_force(image, .5, 0, 0, 1, 1, 2), 1))


if __name__ == "__main__":
    main(sys.argv[1])
