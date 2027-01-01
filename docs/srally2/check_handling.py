"""Check handling_model.py against the game's own code, then print what the model does.

pip install unicorn, then: python3 check_handling.py /path/to/srally2.zip
Runs the program's 0x39AC8 in a PowerPC emulator with random cars, courses, surfaces and
inputs, and compares every state variable after every tick.
"""
import random
import struct
import sys

from unicorn import UC_ARCH_PPC, UC_MODE_32, UC_MODE_BIG_ENDIAN, Uc
from unicorn import ppc_const as ppc

import handling_model as model
from verify_vehicle import program

CAR_OBJECT = 0x7A0000
STOP = 0x7FFFF0
GEAR_BITS = {1: 0x50000000, 2: 0x60000000, 3: 0x10000000, 4: 0x20000000}
WATCH = {"speed": 0x22F3A8, "rpm": 0x22F364, "heading": 0x135460, "slide": 0x135458,
         "body": 0x135478, "lag": 0x13547C, "steer": 0x135474, "throttle": 0x135470,
         "yaw": 0x135464, "over_rev": 0x135480}


class Game:
    def __init__(self, image):
        self.uc = Uc(UC_ARCH_PPC, UC_MODE_32 | UC_MODE_BIG_ENDIAN)
        self.uc.ctl_set_cpu_model(ppc.UC_CPU_PPC32_603E_V4_1)
        self.uc.mem_map(0, 0x800000)
        self.uc.mem_write(0, bytes(image))
        self.uc.reg_write(ppc.UC_PPC_REG_MSR, 0x2000)
        for sound_or_feedback in (0x3B694, 0x3D7F4, 0x3BB04):
            self.put(sound_or_feedback, 0x4E800020, "I")

    def get(self, address, kind="f"):
        return struct.unpack(">" + kind, self.uc.mem_read(address, struct.calcsize(kind)))[0]

    def put(self, address, value, kind="f"):
        self.uc.mem_write(address, struct.pack(">" + kind, value))

    def call(self, address, argument=CAR_OBJECT):
        self.uc.reg_write(ppc.UC_PPC_REG_1, 0x7FF000)
        self.uc.reg_write(ppc.UC_PPC_REG_3, argument)
        self.uc.reg_write(ppc.UC_PPC_REG_LR, STOP)
        self.uc.emu_start(address, STOP, count=1000000)
        assert self.uc.reg_read(ppc.UC_PPC_REG_PC) == STOP

    def start(self, car, course, manual):
        self.uc.mem_write(CAR_OBJECT, bytes(0x190))
        self.uc.mem_write(0x1B0C20, bytes(0x70))
        self.uc.mem_write(0x22F384, bytes(0x14))
        for address, value in ((0x22CF28, car), (0x22CF44, course), (0x22CF2C, manual),
                               (0x22CF80, 1), (0x22CF90, 0), (0x22D618, 0), (0x4A9D18, 0)):
            self.put(address, value, "I")
        self.call(0x3B468)


def drive(game, image, seed, ticks):
    rng = random.Random(seed)
    slot, course, manual = rng.randrange(8), rng.randrange(2, 6), rng.random() < .4
    game.start(slot, course, int(manual))
    car, state = model.Car(image, slot), model.State(game.get(WATCH["heading"]))
    drag, spin = model.tables(image)
    pad, gas, brake, hand, ground, gear, air = 0, 0., 0., 0, [0]*4, 1, False
    worst = dict.fromkeys(WATCH, 0.)
    for tick in range(ticks):
        if rng.random() < .05: pad = rng.choice([0, 80, -80, rng.randint(-80, 80)])
        if rng.random() < .04: gas = model.f32(rng.choice([0, 1, 1, 1, rng.random()]))
        if rng.random() < .04: brake = model.f32(rng.choice([0, 0, 0, 1, rng.random()]))
        if rng.random() < .03: hand = rng.choice([0, 0, 1])
        if rng.random() < .03: ground = [rng.randrange(16) for _ in range(4)]
        if rng.random() < .03: gear = rng.randint(1, 4)
        air = rng.random() < (.3 if air else .01)
        wall = model.f32(rng.random()*.2) if rng.random() < .02 else 0.
        contact = model.f32(rng.random()*.3) if rng.random() < .02 else 0.
        for address, value in ((0x224460, -pad*.0175), (0x224464, gas), (0x224468, brake),
                               (0x22F3B0, wall), (0x22F3B4, 0.), (0x22F3B8, contact), (0x22F3BC, 0.)):
            game.put(address, value)
        game.put(0x224470, hand, "I")
        game.put(0x22F394, int(air), "I")
        game.put(0x4A9CC0, GEAR_BITS[gear] if manual else 0, "I")
        game.put(0x4A9CF0, 128 + pad, "B")
        game.put(CAR_OBJECT + 0x52, sum(s << 4*i for i, s in enumerate(ground)), "H")
        game.call(0x39AC8)
        model.step(car, state, model.f32(pad*.0125), gas, brake, hand, course, ground,
                   gear if manual else None, air, wall, contact, drag, spin)
        assert game.get(0x22F354, "I") == state.gear, (seed, tick, "gear")
        for name, address in WATCH.items():
            worst[name] = max(worst[name], abs(game.get(address) - getattr(state, name)))
            assert worst[name] < .1, (seed, tick, name, worst[name])
    return worst


def show(image):
    drag, spin = model.tables(image)

    def seconds(car, limit, done, state, **inputs):
        for tick in range(limit):
            model.step(car, state, inputs.get("steer", 0.), inputs.get("gas", 1.),
                       inputs.get("brake", 0.), 0, 3, [inputs.get("ground", 0)]*4,
                       drag=drag, spin=spin)
            if done(state):
                return (tick + 1) / 60

    print("car       0-100 from idle, from full revs, 0-200, slide straightens: gas, lift, countersteer")
    for slot, name in enumerate(model.CARS):
        car = model.Car(image, slot)
        row = []
        for revs, kmh in ((500., 100), (8500., 100), (500., 200)):
            state = model.State()
            state.rpm = revs
            row.append(seconds(car, 2000, lambda s: s.speed*3.6 >= kmh, state))
        for inputs in ({}, {"gas": 0.}, {"steer": -1.}):
            state = model.State()
            seconds(car, 2000, lambda s: s.speed*3.6 >= 120, state)
            state.slide = state.body = car.slide_max
            row.append(seconds(car, 600, lambda s: s.slide <= 0, state, ground=2, **inputs))
        print(f"{name:9}", *["never" if x is None else f"{x:.2f}" for x in row])


if __name__ == "__main__":
    image = program(sys.argv[1])
    game = Game(image)
    results = [drive(game, image, seed, 1500) for seed in range(40)]
    print("40 drives of 1500 ticks match. Largest difference in each value:")
    print({name: float(f"{max(r[name] for r in results):.2g}") for name in WATCH})
    show(image)
