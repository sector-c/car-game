"""Run next to verify_vehicle.py with python3 probe_opponents.py srally2.zip."""
import struct
import sys
from verify_vehicle import program

COURSES = {3: "Desert", 2: "Mountain", 5: "Snowy", 4: "Riviera"}
CARS = ["Celica", "Delta", "Impreza", "Stratos", "Corolla", "Escort", "Lancer", "Peugeot"]


def main(image):
    def read(fmt, addr):
        return struct.unpack_from(">" + fmt, image, addr)

    order = read("4i", 0xED740)            # championship rounds
    floors = read("4i", 0xF1908)           # best zero-based position per stage
    limits = [read("i", 0xE8714 + r * 0x7C + 0x70)[0] for r in order]
    assert order == (3, 2, 5, 4) and floors == (10, 4, 2, 0)

    def ahead(stage, pos):
        """0x3FFF8-0x40058: rivals placed in front of the player."""
        return max(0, min(pos - floors[stage], 6, limits[stage]))

    pos, need = 15, 0
    for stage, course in enumerate(order):
        n = ahead(stage, pos)
        print(f"Stage {stage + 1} {COURSES[course]}: start {pos + 1}, {n} ahead, best finish {pos - n + 1}")
        for slot in range(n):
            top, accel, _, start = read("3fi", 0xEE140 + course * 256 + slot * 16)
            print(f"   slot {slot}: top {top:.0f} km/h, accel {accel:.2f} km/h per tick, waypoint {start}")
        print("   player top speed:", ", ".join(
            f"{c} {read('f', 0xEFBA0 + i * 0x204 + course * 4)[0]:g}" for i, c in enumerate(CARS)))
        pos -= n
    assert pos == 0
    # Work backwards: the worst starting position from which first is still reachable.
    for stage in (3, 2, 1, 0):
        need = max(p for p in range(16) if p - ahead(stage, p) <= need)
        print(f"Latest position to start stage {stage + 1} and still win overall: {need + 1}")


if __name__ == "__main__":
    main(program(sys.argv[1]))
