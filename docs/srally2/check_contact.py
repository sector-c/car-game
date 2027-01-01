"""Check contact_model.py against the game's own code, then print some crashes.

pip install unicorn, then: python3 check_contact.py /path/to/srally2.zip
Runs 0x9D8C (finds the overlap), 0x3239C (player) and 0x322F8 (rival) in a PowerPC emulator.
"""
import math
import random
import sys

from unicorn import ppc_const as ppc

import contact_model as model
from check_handling import Game
from verify_vehicle import program

RECORDS, LIST, PUSH, RIVALS = 0x2248E0, 0x7B0000, 0x22F3B8, 0x22E5D8


def place(game, slot, box, angles):
    record = RECORDS + slot * 400
    game.put(record, slot, "I")
    for i in range(3):
        game.put(record + 4 + 4*i, box.half[i])
        game.put(record + 0x10 + 4*i, box.position[i])
        game.put(record + 0x1C + 4*i, angles[i])
    game.put(LIST + 4*slot, record, "I")
    game.put(0x13715C + 4*slot, 1, "I")


def call(game, address, *args):
    game.uc.reg_write(ppc.UC_PPC_REG_4, args[1] if len(args) > 1 else 0)
    game.call(address, args[0] if args else 0)


def found(game, slot):
    record = RECORDS + slot * 400
    return [game.get(record + 0x40 + 4*i) for i in range(3)] if game.get(record + 0x28, "I") else None


def compare(game, seed):
    rng = random.Random(seed)
    flat = seed % 4 == 0
    boxes = []
    for slot in range(2):
        angles = [0 if flat else rng.uniform(-.15, .15), rng.uniform(-3.1, 3.1),
                  0 if flat else rng.uniform(-.15, .15)]
        # The game keeps angles in 65536ths of a turn.
        exact = [int(a * 10430.3779296875) / 10430.3779296875 for a in angles]
        where = (0, 0, 0) if slot == 0 else (rng.uniform(-3.5, 3.5),
                                             0 if flat else rng.uniform(-.6, .6), rng.uniform(-4.5, 4.5))
        box = model.box(where, exact[1], exact[0], exact[2], rng.choice(model.BOXES))
        place(game, slot, box, angles)
        boxes.append(box)
    call(game, 0x9D8C, LIST, 2)
    want = model.overlap(*boxes)
    got = found(game, 0)
    if (want is None) != (got is None):
        return "missed", seed
    if want is None:
        return "apart", 0.
    other = found(game, 1)
    assert all(a == -b for a, b in zip(got, other)), seed
    gap = max(abs(a - b) for a, b in zip(want, got))

    push = [rng.uniform(-.1, .1) for _ in range(2)]
    for base, address, argument, (kept, share) in (
            (PUSH, 0x3239C, 0, model.PLAYER), (RIVALS + 236 + 0x18, 0x322F8, 1, model.RIVAL)):
        for i in range(2):
            game.put(base + 4*i, push[i])
        call(game, address, argument)
        contact = got if address == 0x3239C else other
        result = model.respond(push, contact, kept, share)
        assert all(abs(game.get(base + 4*i) - result[i]) < 1e-6 for i in range(2)), (seed, hex(address))
    return "flat" if flat else "tilted", gap


if __name__ == "__main__":
    game = Game(program(sys.argv[1]))
    for sound in (0x1788,):
        game.put(sound, 0x4E800020, "I")
    game.put(0x2242B0, 0x7C0000, "I")
    call(game, 0x6D99C)  # empty the matrix stack
    results = [compare(game, seed) for seed in range(int(sys.argv[2]) if len(sys.argv) > 2 else 4000)]
    for kind in ("flat", "tilted", "apart", "missed"):
        gaps = sorted(g for k, g in results if k == kind)
        print(kind, len(gaps), *(f"{x:.2g}" for x in (gaps[len(gaps)//2], gaps[-3], gaps[-1])) if gaps else "")
