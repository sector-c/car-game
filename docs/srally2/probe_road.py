"""Run beside verify_vehicle.py with python3 probe_road.py srally2.zip."""
from math import isclose
from struct import unpack_from
import sys
from verify_vehicle import program


def road(table, ids, loads, epsilon):
    if len(ids) != 4 or len(loads) != 4 or any(i not in range(16) for i in ids):
        raise ValueError("Expected one surface nibble and response for each wheel")
    mask = sum(1 << i for i, load in enumerate(loads) if load > 0)
    total = sum(loads)
    if total <= epsilon:
        return mask, table[max(ids)]
    return mask, tuple(sum(table[i][j]*w for i, w in zip(ids, loads))/total
                       for j in range(2))


def main(image):
    def number(addr):
        return unpack_from(">f", image, addr)[0]

    pointers = unpack_from(">8I", image, 0xF4B98)
    assert len(set(pointers)) == 5
    assert len({bytes(image[p:p+128]) for p in pointers}) == 1
    table = [unpack_from(">ff", image, pointers[0]+8*i) for i in range(16)]
    labels = []
    for pc in range(0x5A440, 0x5A648, 4):
        if image[pc:pc+2] == bytes.fromhex("3884"):
            addr = 0xF0000 + unpack_from(">h", image, pc+2)[0]
            labels.append(image[addr:image.index(0, addr)].decode("ascii"))
    assert len(labels) == 14
    for i, (grip, decay) in enumerate(table):
        print(f"{i:2} {labels[i] if i < 14 else 'unknown':9} {grip:.3f} {decay:.3f}")
    epsilon = number(0xF4BBC)
    for ids, loads, expected, target in [
        ([0,0,4,4], [1,1,1,1], 15, (.69,1)),
        ([0,0,4,4], [3,3,1,1], 15, (.845,1)),
        ([0,0,4,4], [1,1,0,0], 3, (1,1)),
        ([0,4,11,2], [0,0,0,0], 0, (1,.99)),
        ([10,11,10,11], [1,1,1,1], 15, (.95,.995)),
    ]:
        mask, pair = road(table, ids, loads, epsilon)
        assert mask == expected and all(isclose(a,b,abs_tol=1e-6) for a,b in zip(pair,target))
        print(ids, loads, f"mask={mask:04b} grip={pair[0]:.3f} decay={pair[1]:.3f}")

    def steering(raw):
        return max(-80,min(80,raw-128))*number(0xE94B0)*number(0xF401C)
    assert isclose(steering(0), .56, abs_tol=1e-6)
    assert steering(128) == 0 and steering(255) == -steering(0)
    preset = unpack_from(">I", image, 0xF4A94)[0]
    print("Gear products", [round(number(preset+76)*number(preset+80+4*g),3)
                           for g in range(1,5)])


if __name__ == "__main__":
    main(program(sys.argv[1]))
