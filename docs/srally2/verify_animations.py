"""Run python3 verify_animations.py srally2.zip with your own arcade dump.

Checks that the 161 animation records and their keyframe blocks fit together,
then counts the people and animals placed on each course.
"""
import struct
import sys
from collections import Counter

from verify_textures import graphics
from verify_vehicle import program

ANIMATIONS, OBJECTS, MODELS, PLACED = 0x8D2B8, 0xA0824, 0xA4BA8, 0x12AB40
COURSES = {2: "Mountain", 3: "Desert", 4: "Riviera", 5: "Swedish"}


def inspect(path):
    image = program(path)

    def u32(address):
        return struct.unpack_from(">I", image, address)[0]

    assert ANIMATIONS + 161*0x1EC == OBJECTS
    blocks, bent = set(), set()
    for i in range(161):
        record = ANIMATIONS + 0x1EC*i
        data, frames, flags = (u32(record + 4*k) for k in range(3))
        joints = flags & 255
        blocks.add((data, data + frames*joints*(48 if flags & 0x40000000 else 20)))
        for k in range(joints):
            model, first, second = struct.unpack_from(">3i", image, record + 12 + 12*k)
            if not model:
                break
            assert 0 <= first < joints and -1 <= second < joints
            assert (second >= 0) == (u32(MODELS + 16*model + 4) == 2)
            if second >= 0:
                bent.add(model)
    ordered = sorted(blocks)
    assert all(a[1] <= b[0] for a, b in zip(ordered, ordered[1:]))
    print(f"161 animations, {len(blocks)} keyframe blocks without overlap, {len(bent)} bent meshes")

    for slot, name in COURSES.items():
        kinds, at = Counter(), u32(PLACED + 4*slot)
        while (kind := struct.unpack_from(">H", image, at)[0]) != 0xBB:
            kinds[kind] += 1
            at += 24

        def count(first, last):
            return sum(kinds[k] for k in range(first, last + 1))
        print(f"{name}: {kinds.total()} objects, {count(122, 133)} cameramen who run, "
              f"{count(134, 145)} who jump, {count(174, 186)} who cheer")


if __name__ == "__main__":
    inspect(sys.argv[1])
