"""How Sega Rally 2 handles cars touching each other. See handling.md.

Every car is a box centered on its position, 1 m high each way. Coordinates are x, y up, z.
"""
import math
from dataclasses import dataclass

# Half width, half height, half length, by the car's body type.
BOXES = [(0.875, 1, 2.219), (0.885, 1, 1.9485), (0.885, 1, 2.1465), (0.91, 1, 1.8565),
         (0.885, 1, 2.0495), (0.875, 1, 2.219), (0.885, 1, 2.1465), (0.885, 1, 2.0495)]
PLAYER = (0.8, 0.1)  # push kept each tick, share of the overlap added
RIVAL = (0.4, 0.2)
SPEED_LOSS = 0.2     # player only, times |push x| + |push z|, every tick
CORNERS = [(x, y, z) for x in (1, -1) for y in (1, -1) for z in (1, -1)]
EDGES = [(a, b) for a in range(8) for b in range(a + 1, 8)
         if sum(p != q for p, q in zip(CORNERS[a], CORNERS[b])) == 1]


@dataclass
class Box:
    position: tuple
    half: tuple
    axes: tuple  # the box's right, up and back in the world

    def inside(self, direction):
        return [sum(d * a for d, a in zip(direction, axis)) for axis in self.axes]

    def to_local(self, point):
        return self.inside([p - q for p, q in zip(point, self.position)])

    def to_world(self, local):
        return [self.position[i] + sum(local[k] * self.axes[k][i] for k in range(3))
                for i in range(3)]


def box(position, yaw=0., pitch=0., roll=0., half=BOXES[0]):
    """Angles in radians."""
    right, up, back = (1, 0, 0), (0, 1, 0), (0, 0, 1)

    def turn(p, q, angle):
        c, s = math.cos(angle), math.sin(angle)
        return (tuple(c*i - s*j for i, j in zip(p, q)), tuple(s*i + c*j for i, j in zip(p, q)))

    back, right = turn(back, right, yaw)
    up, back = turn(up, back, pitch)
    right, up = turn(right, up, roll)
    axes = (right, up, back)
    return Box(tuple(position), tuple(half), axes)


def crossings(a, b):
    """Where the edges of b pass through the faces of a."""
    corners = [a.to_local(b.to_world([s * h for s, h in zip(c, b.half)])) for c in CORNERS]
    for i, j in EDGES:
        p, q = corners[i], corners[j]
        for axis in range(3):
            for side in (-a.half[axis], a.half[axis]):
                # The edge must reach this face from inside, or cross it.
                if p[axis] == q[axis] or not min(p[axis], q[axis]) <= side <= max(p[axis], q[axis]):
                    continue
                t = (side - p[axis]) / (q[axis] - p[axis])
                hit = [p[k] + (q[k] - p[k]) * t for k in range(3)]
                hit[axis] = side
                if all(abs(hit[k]) <= a.half[k] for k in range(3) if k != axis):
                    yield a.to_world(hit)


def surface(own, direction, middle, half):
    """From the middle, go against the direction until the box's face."""
    start, step = own.to_local(middle), own.inside(direction)
    for axis in range(3):
        if step[axis] == 0:
            continue
        side = -half[axis] if step[axis] > 0 else half[axis]
        t = (start[axis] - side) / step[axis]
        hit = [start[k] - step[k] * t for k in range(3)]
        if all(abs(hit[k]) <= half[k] for k in range(3) if k != axis):
            return own.to_world(hit)
    return middle


def overlap(a, b):
    """The vector that pushes a away from b, or None. b gets the opposite."""
    gap = [q - p for p, q in zip(a.position, b.position)]
    distance = math.hypot(*gap)
    if distance >= math.hypot(*a.half) + math.hypot(*b.half):
        return None
    points = [*crossings(a, b), *crossings(b, a)][:32]
    if not points:
        return None
    middle = [sum(p[i] for p in points) / len(points) for i in range(3)]
    toward = [g / distance if distance else 0. for g in gap]
    # The game measures each box with the other car's size. It only matters between car types.
    on_a = surface(a, [-t for t in toward], middle, b.half)
    on_b = surface(b, toward, middle, a.half)
    return [q - p for p, q in zip(on_a, on_b)]


def respond(push, contact, kept=PLAYER[0], share=PLAYER[1]):
    """One tick of a car's sideways push in m. Position moves by it. The heading never changes."""
    x, z = push[0] * kept, push[1] * kept
    return (x + contact[0] * share, z + contact[2] * share) if contact else (x, z)
