"""Write the Godot tuning presets and the check data from your own ROM.

python3 export_godot.py /path/to/srally2.zip
"""
import random
import sys
from pathlib import Path

import contact_model as contact
import handling_model as model
from verify_vehicle import program

GODOT = Path(__file__).resolve().parents[2] / "godot"
COURSE = 3  # Desert top speeds
PRESETS = {"awd": 5, "rwd": 3, "fwd": 7}
STATE = ("speed", "rpm", "gear", "heading", "slide", "body", "steer", "throttle", "yaw", "over_rev")


def number(x):
    return f"{x:.8g}"


def floats(values):
    return "PackedFloat32Array(" + ", ".join(map(number, values)) + ")"


def preset(car, drag, spin):
    scripts = "res://addons/slide_car/"
    out = ['[gd_resource type="Resource" script_class="CarTuning" format=3]\n',
           f'[ext_resource type="Script" path="{scripts}CarTuning.cs" id="car"]',
           f'[ext_resource type="Script" path="{scripts}SurfaceTuning.cs" id="surface"]\n']
    for i, name in enumerate(model.SURFACES):
        out += [f'[sub_resource type="Resource" id="{name}"]', 'script = ExtResource("surface")',
                f'resource_name = "{name}"',
                f"Turn = {number(car.turn[i])}", f"SlideBuild = {number(car.slide_steer[i])}",
                f"SlideHold = {number(car.power_hold[i])}", f"SlideTurn = {number(car.slide_turn[i])}",
                f"SlideFloor = {number(car.slide_floor[i])}",
                f"HandbrakeTurn = {number(car.handbrake[i])}",
                f"Drag = {number(drag[i])}", f"Wheelspin = {floats(spin[i])}\n"]
    fields = {"TopSpeed": car.top_speed[COURSE], "TurnOffGas": car.turn_off_throttle,
              "TurnLowSpeed": car.turn_low_speed, "TurnBase": car.turn_base,
              "TurnLimit": car.turn_limit, "MaxSlide": car.slide_max, "SlideRecovery": car.recover,
              "SlideRecoveryLimit": car.recover_limit, "BrakeSlide": car.slide_brake,
              "BodyFollow": car.body_rate, "SlideTurnFollow": car.lag_rate,
              "SteerLoss": car.loss_steer, "LostTurnLoss": car.loss_scrub,
              "SlideLoss": car.loss_slide, "WallLoss": car.loss_wall, "CarLoss": car.loss_car,
              "ShiftPoint": car.shift_scale}
    out += ["[resource]", 'script = ExtResource("car")']
    out += [f"{k} = {number(v)}" for k, v in fields.items()]
    out += [f"GasWeakensHandbrake = {'true' if car.drive & 1 else 'false'}",
            f"GasFollow = {floats(car.throttle_rate)}", f"GearReach = {floats(car.gears)}",
            f"SpeedUpInertia = {floats(car.rev_up)}", f"SlowDownInertia = {floats(car.rev_down)}",
            'Surfaces = Array[ExtResource("surface")](['
            + ", ".join(f'SubResource("{n}")' for n in model.SURFACES) + "])\n"]
    return "\n".join(out)


def drives(cars, drag, spin):
    rng = random.Random(1)
    rows = ["car,tick,steer,gas,brake,hand,manual,fl,fr,rl,rr,air,wall,contact," + ",".join(STATE)]
    for (name, car) in cars.items():
        for run in range(4):
            state = model.State()
            steer, gas, brake, hand, ground, gear, air = 0., 1., 0., 0, [0]*4, 1, False
            for tick in range(400):
                if rng.random() < .05: steer = rng.choice([0, 1, -1, rng.uniform(-1, 1)])
                if rng.random() < .04: gas = rng.choice([0, 1, 1, 1, rng.random()])
                if rng.random() < .04: brake = rng.choice([0, 0, 0, 1, rng.random()])
                if rng.random() < .03: hand = rng.choice([0, 0, 1])
                if rng.random() < .03: ground = [rng.randrange(14) for _ in range(4)]
                if rng.random() < .03: gear = rng.randint(1, 4)
                air = rng.random() < (.3 if air else .01)
                wall = rng.random()*.2 if rng.random() < .02 else 0.
                contact = rng.random()*.3 if rng.random() < .02 else 0.
                manual = gear if run == 3 else 0
                values = [model.f32(float(x)) for x in (steer, gas, brake, wall, contact)]
                model.step(car, state, *values[:3], hand, COURSE, ground, manual or None, air,
                           *values[3:], drag, spin)
                rows.append(",".join(map(str, [name, tick, *map(number, values[:3]), hand, manual,
                                               *ground, int(air), *map(number, values[3:]),
                                               *(number(getattr(state, k)) for k in STATE)])))
    return "\n".join(rows) + "\n"


def contacts():
    rng = random.Random(2)
    rows = ["position, yaw, pitch, roll and half size of a, then of b, then the push on a"]
    while len(rows) <= 400:
        row, boxes = [], []
        for reach in ((0, 0, 0), (2, .5, 4)):
            where = [round(rng.uniform(-r, r), 3) for r in reach]
            turn = [round(rng.uniform(-r, r), 3) for r in (3.1, .15, .15)]
            half = rng.choice(contact.BOXES)
            boxes.append(contact.box(where, *turn, half))
            row += [*where, *turn, *half]
        push = contact.overlap(*boxes)
        # Every fourth row is a pair that does not touch.
        if (push is None) == (len(rows) % 4 == 0):
            rows.append(",".join(map(number, row + (push or []))))
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    image = program(sys.argv[1])
    drag, spin = model.tables(image)
    cars = {name: model.Car(image, slot) for name, slot in PRESETS.items()}
    for name, car in cars.items():
        (GODOT / "addons/slide_car/tuning" / f"{name}.tres").write_text(preset(car, drag, spin))
    (GODOT / "tests/drives.txt").write_text(drives(cars, drag, spin))
    (GODOT / "tests/contacts.txt").write_text(contacts())
