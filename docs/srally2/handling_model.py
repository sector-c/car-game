"""Sega Rally 2 arcade handling, rewritten from the program code at 0x39AC8.

Walls, contact, height and suspension are outside this file and arrive as inputs.
One call to step() is one game tick (1/60 s). Angles are in game units, 65536 to a full turn.
Speeds are in m/s inside the model. See handling.md for what each part means.
"""
import math
import struct

DEG = 360 / 65536
SURFACES = ("tarmac", "tarmac2", "gravel", "gravel2", "water", "water2", "dirt", "dirt2",
            "tunnel", "tunnel2", "snow", "snow2", "wet", "wet2")
CARS = ("Celica", "Delta", "Impreza", "Stratos", "Corolla", "Escort", "Lancer", "Peugeot")
CAR_TABLE, CAR_STRIDE = 0xEFBA0, 0x204
KMH_TO_MS = 0.278


def f32(x):
    return struct.unpack(">f", struct.pack(">f", x))[0]


class Car:
    """The 129 numbers that make up one car, read from the program image."""

    def __init__(self, image, slot):
        v = struct.unpack_from(">129f", image, CAR_TABLE + slot * CAR_STRIDE)

        def at(offset, n=1):
            return v[offset // 4] if n == 1 else v[offset // 4:offset // 4 + n]

        self.top_speed = at(0x000, 8)        # km/h, by course
        self.drive = struct.unpack_from(">I", image, CAR_TABLE + slot * CAR_STRIDE + 0x20)[0]
        self.turn = at(0x024, 14)            # steering strength, by front surface
        self.turn_limit = at(0x05C)          # cap on turning at speed
        self.recover = at(0x060)             # how fast a slide decays, per tick
        self.power_hold = at(0x064, 14)      # how much throttle slows that, by rear surface
        self.recover_limit = at(0x09C)
        self.slide_max = at(0x0A0)           # largest slide angle
        self.slide_turn = at(0x0A4, 14)      # how much a slide turns the car, by rear surface
        self.throttle_rate = at(0x0DC, 5)    # throttle smoothing, by gear (0 is neutral)
        self.body_rate = at(0x0F0)
        self.lag_rate = at(0x0F4)
        self.turn_off_throttle = at(0x0F8)
        self.turn_low_speed = at(0x0FC)
        self.turn_base = at(0x100)
        self.loss_steer = at(0x104)
        self.loss_scrub = at(0x108)
        self.loss_wall = at(0x10C)
        self.loss_car = at(0x110)
        self.loss_slide = at(0x114)
        self.slide_steer = at(0x118, 14)     # how fast steering builds a slide, by rear surface
        self.slide_floor = at(0x150, 14)     # below this times 10, recovery is always full
        self.handbrake = at(0x188, 14)       # handbrake turning, by rear surface
        self.slide_brake = at(0x1C0)         # how fast the brake pedal builds a slide
        self.shift_scale = at(0x1C4)
        self.gears = at(0x1C8, 5)            # share of top speed reachable in each gear
        self.rev_up = at(0x1DC, 5)
        self.rev_down = at(0x1F0, 5)


class State:
    def __init__(self, heading=0.0):
        self.speed = 0.0        # m/s
        self.rpm = 0.0          # 0 to 9000
        self.gear = 0           # 0 is neutral
        self.heading = heading  # direction of travel
        self.slide = 0.0        # target slide angle
        self.body = 0.0         # visible slide angle, added to heading to draw the car
        self.lag = 0.0
        self.steer = 0.0
        self.throttle = 0.0
        self.yaw = 0.0          # heading change this tick
        self.over_rev = 0.0
        self.scrub = 1.0        # 1 when none of the requested turn was lost
        self.slide_share = 0.0
        self.last_gear = 0


def step(car, s, steer, throttle, brake=0.0, handbrake=0, course=1, surfaces=(0, 0, 0, 0),
         manual_gear=None, airborne=False, wall=0.0, contact=0.0, drag=None, spin=None):
    """Advance one tick. steer is -1 (left) to 1 (right), pedals 0 to 1, surfaces are front left,
    front right, rear left, rear right. drag and spin come from tables(). wall and contact are the
    sideways push from a wall or another car. manual_gear=None means automatic."""
    gear = s.gear
    # Smoothed throttle: this is what loosens and holds a slide.
    if gear == 0:
        s.throttle += (1 - s.throttle) * car.throttle_rate[0]
    else:
        s.throttle += (throttle - s.throttle) * car.throttle_rate[gear]
        s.throttle += (throttle - s.throttle) * brake * 0.2
    s.throttle = f32(s.throttle)
    # The visible body angle chases the slide angle, and a second value chases the body.
    s.body = f32(s.body + (s.slide - s.body) * car.body_rate)
    s.lag = f32(s.lag + (s.slide - s.body) * car.lag_rate)
    # Only the wheels on one side are looked up.
    side = 0 if s.slide > 0 else 1
    front, rear = min(surfaces[side], 13), min(surfaces[2 + side], 13)

    vmax = KMH_TO_MS * (car.top_speed[course])
    v = f32(s.speed / vmax)
    if v < 0.1:
        steer = f32(steer * 10 * v)
    if v < 0.45:
        # At low speed the slide turns into heading.
        s.heading = f32(s.heading + s.slide * 0.005)
        s.slide = f32(s.slide * 0.995)
    if s.slide_share <= 1:
        s.steer = f32(s.steer + (steer - s.steer) * (1 - s.slide_share))

    # Turning.
    hand = s.steer * handbrake * car.handbrake[rear] * (1 - v)
    if car.drive & 1:
        hand *= 1 - s.throttle
    if (s.slide >= 0) != (steer >= 0):
        hand = 0.0
    if v < 0.1:
        hand *= v
    grip = s.steer * car.turn[front]
    want = f32(grip * (1 - s.throttle) * car.turn_off_throttle + grip * (1 - v) * car.turn_low_speed
               + grip * car.turn_base + s.lag * car.slide_turn[rear] + hand)
    limit = f32(car.turn_limit * (1 - v) / (want * v * throttle + 1e-5))
    s.yaw = math.copysign(min(abs(limit), abs(want)), want if want else 1.0)
    if airborne:
        steer = f32(steer * 0.1)
        brake = 0.0
        s.yaw = 0.0
    s.heading = f32(s.heading + s.yaw)
    s.scrub = 1.0 if want == 0 else f32(abs(s.yaw) / abs(want))

    # Slide angle: steering and brake build it, recovery removes it.
    if gear != 0:
        s.slide = f32(s.slide + steer * abs(steer) * car.slide_steer[rear] * 0.9)
    s.slide = f32(s.slide + car.slide_brake * abs(steer) * steer * brake)
    sign = -1.0 if s.slide >= 0 else 1.0
    pull = sign * car.recover
    if abs(s.slide) >= car.slide_floor[rear] * 10:
        pull *= 1 - car.power_hold[rear] * s.throttle
    if pull * v * (1 + throttle):
        cap = car.recover_limit / (throttle * pull * v + pull * v)
    else:
        cap = float("inf")
    pull = f32(math.copysign(min(abs(cap), abs(pull)), pull))
    s.slide = f32(s.slide + pull)
    if (s.slide >= 0) == (pull >= 0):
        s.slide = 0.0
    s.slide = max(-car.slide_max, min(car.slide_max, s.slide))
    s.slide_share = f32(abs(s.slide) / car.slide_max)

    # Speed lost this tick, in m/s.
    loss = (abs(steer) * car.loss_steer + (1 - s.scrub) * car.loss_scrub
            + wall * car.loss_wall + contact * car.loss_car + abs(s.slide) * car.loss_slide
            + handbrake * 0.1 + s.over_rev * 1e-5
            + brake * (0.561 if manual_gear is None else 0.33)
            + max(drag[front], drag[rear]))
    # Gears.
    if manual_gear is None:
        new = 1
        while new < 4 and v >= car.gears[new] * car.shift_scale:
            new += 1
    else:
        new = manual_gear
    if airborne:
        new = 0
        loss = 0.0
    s.rpm = max(s.rpm, 0.0)
    if new != s.last_gear and new:
        s.over_rev = min(9000.0, max(0.0, s.rpm - s.speed / (car.gears[new] * vmax) * 9000))
    s.speed = f32(s.speed - loss)
    road = s.rpm if new == 0 else s.speed / (car.gears[new] * vmax) * 9000
    target = throttle * 8000 + 500
    s.rpm = f32(road + (target - road) / (car.rev_up if target > road else car.rev_down)[new])
    if new:
        s.speed = f32(s.speed + (car.gears[new] * s.rpm / 9000 * vmax - s.speed) * 0.5)
    s.over_rev = max(0.0, s.over_rev - 9000 / (s.over_rev * throttle * spin[rear][new] + 1))
    if new == 0:
        s.over_rev = 0.0
    s.speed = max(0.0, s.speed)
    s.gear = s.last_gear = new
    return s


def tables(image):
    drag = struct.unpack_from(">14f", image, 0xF0C40)
    spin = [struct.unpack_from(">5f", image, 0xF0C78 + 0x14 * i) for i in range(14)]
    return drag, spin
