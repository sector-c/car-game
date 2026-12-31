"""Run next to verify_vehicle.py with python3 probe_engine.py srally2.zip."""
import struct
import sys
from math import isclose
from verify_vehicle import program


def single(x):
    return struct.unpack(">f", struct.pack(">f", x))[0]


def lookup(table, rpm, scale, fraction_scale):
    """0x56A6C, before throttle and timestep. Model single precision indexing."""
    rpm = single(rpm)
    if not 0 <= rpm <= 8800:
        raise ValueError("Expected the clamped RPM domain")
    i = int(single(rpm * scale))
    fraction = single((int(rpm) % 100) * fraction_scale)
    return table[i] + (table[i+1] - table[i]) * fraction


def main(image):
    def f(addr):
        return struct.unpack_from(">f", image, addr)[0]

    def imm(pc):
        return struct.unpack_from(">h", image, pc+2)[0]

    def c(pc):
        return f(0xF0000 + imm(pc))

    scale, frac = c(0x56AA0), c(0x56AFC)
    assert isclose(scale, 1/110, rel_tol=1e-6) and isclose(frac, .01, rel_tol=1e-6)
    for pc in (0x56350, 0x5633C):
        ptr = 0xF0000 + imm(pc)
        table = struct.unpack_from(">101f", image, ptr)
        values = [lookup(table, rpm, scale, frac) for rpm in range(8801)]
        assert isclose(values[100], table[0])
        assert isclose(values[110], table[0] + .1*(table[1]-table[0]), abs_tol=1e-6)
        assert isclose(values[111], table[1] + .11*(table[2]-table[1]), abs_tol=1e-6)
        assert isclose(values[8800], table[80])
        top = max(values)
        hits = [r for r, y in enumerate(values) if y == top]
        print(f"{ptr:#x}: peak {top:.5f} at integer RPM {hits}")
        for rpm in (800, 3299, 3300, 6000, 6500, 6600, 7920, 8800):
            print(rpm, round(values[rpm], 5))

    table_b = struct.unpack_from(">101f", image, 0xF4324)

    def drive(rpm, throttle, ratio, speed, pedal, mode=1, forward=True):
        # Isolated post-lookup path, using table B and effective inputs.
        k = c(0x564A0) * (1 + 1/ratio)
        road = speed * ratio * c(0x56594) if forward else 0
        output = lookup(table_b, rpm, scale, frac)*throttle*c(0x56B0C)*f(0xF4AAC)
        target = max(0, min(c(0x568BC), rpm + (output-c(0x56880))/k))
        drive_term = (target-road)*k*ratio*c(0x56924) if mode == 1 else 0
        resistance = max(0, (pedal if mode == 1 else c(0x56984))*brake)
        return target, drive_term*power + (-resistance if forward else resistance)

    def auto(gear, rpm, throttle, slip):
        # Only the automatic decision after the lockout has expired.
        if rpm > c(0x56200) and slip < c(0x5621C):
            gear += 1
        elif rpm < throttle*c(0x56238) + c(0x56240):
            gear -= 1
        return max(1, min(4, gear))

    assert auto(2, 7920, 1, 0) == 2
    assert auto(2, 7921, 1, 0) == 3
    assert auto(2, 7921, 1, .11) == 2
    assert auto(2, 6049, 1, 0) == 1
    assert auto(2, 6050, 1, 0) == 2
    assert auto(2, 4000, 0, 0) == 2
    assert auto(4, 8100, 1, 0) == 4
    assert auto(1, 0, 0, 0) == 1
    preset = struct.unpack_from(">I", image, 0xF4A94)[0]
    brake = f(preset + imm(0x5698C) - 0x188)
    assert isclose(brake, 4.0875, rel_tol=1e-6)
    assert isclose(c(0x55FDC), .2, rel_tol=1e-6)
    power = f(preset + imm(0x569CC))
    target, free = drive(6000, 1, 6, .5, 0)
    _, braking = drive(6000, 1, 6, .5, 1)
    assert isclose(free-braking, brake)
    assert drive(6000, 1, 6, .5, 0, mode=2)[1] == -.5*brake
    assert drive(6000, 1, 6, .5, 0, mode=2, forward=False)[1] == .5*brake
    assert drive(0, 0, 6, 0, 0)[0] == 0
    print(f"Isolated test: target {target:.3f}, free {free:.4f}, braking {braking:.4f}")
    print("Brake scale", round(brake, 5), "rear multiplier", round(c(0x55FDC), 3))


if __name__ == "__main__":
    main(program(sys.argv[1]))
