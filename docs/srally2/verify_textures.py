"""Run python3 verify_textures.py srally2.zip with your own arcade dump.

Checks the texture directory against every packet header it points to, then lists
the player liveries, reflection shells and reflection maps read from the program.
"""
import struct
import sys
from array import array
from zipfile import ZipFile

from verify_vehicle import program

DIRECTORY, MODELS, SHELLS, COURSES = 0xA4AA8, 0xA4BA8, 0x12D848, 0x12D8C8
NAMES = "Celica Delta Impreza Stratos Corolla Escort Lancer Peugeot".split()


def halves(archive, name):
    data = array("H")
    data.frombytes(archive.read(name))
    if sys.byteorder == "big":
        data.byteswap()
    return data


def graphics(path):
    """VROM as 16-bit samples, and the two 8 MB banks the cars use as 32-bit words."""
    with ZipFile(path) as archive:
        vrom = array("H", bytes(0x4000000))
        for lane in range(16):
            vrom[lane::16] = halves(archive, f"mpr-{20616+lane}.{26+lane}")
        banks = []
        for first, start in ((20602, 0), (20610, 0x100000)):
            bank = array("H", bytes(0x800000))
            for lane in range(4):
                chip = first + 3 - lane
                bank[lane::4] = halves(archive, f"mpr-{chip}.{chip-20601}")[start:start+0x100000]
            banks.append(bank)
    return vrom, *banks


def tile(header):
    return dict(page=header >> 20 & 1, x=(header & 63) * 32, y=(header >> 7 & 31) * 32,
                w=32 << (header >> 14 & 7), h=32 << (header >> 17 & 7))


def inspect(path):
    image = program(path)
    vrom, bank0, bank5 = graphics(path)

    def u32(address):
        return struct.unpack_from(">I", image, address)[0]

    def texture_word(address):
        if address < 0x4000000:
            return vrom[address // 2] | vrom[address // 2 + 1] << 16
        i = (address & 0x7FFFFF) // 2
        return bank5[i] << 16 | bank5[i + 1]

    def group(n):
        count, pointer = u32(DIRECTORY + 8*n), u32(DIRECTORY + 8*n + 4)
        return [struct.unpack_from(">3I", image, pointer + 12*i) for i in range(count)]

    total = 0
    for n in range(32):
        entries = group(n)
        for address, header, size in entries:
            if (texture_word(address), texture_word(address + 4)) != (size + 8, header):
                raise ValueError(f"Packet mismatch in group {n} at {address:#x}")
        total += len(entries)
        if entries:
            print(f"group {n:2}: {len(entries):3} packets, first at {entries[0][0]:#x}")
    if total != 977:
        raise ValueError(f"Expected 977 packets, found {total}")
    print(f"{total} of {total} packets match the directory")

    for slot, name in enumerate(NAMES):
        parts = [tile(header) for _, header, _ in group(16 + slot)]
        shells = struct.unpack_from(">4I", image, SHELLS + 16*slot)
        sizes = [bank0[(a & 0xFFFFFF) // 2] << 16 | bank0[(a & 0xFFFFFF) // 2 + 1] for a in shells]
        ids = [next(i for i in range(2716, 2933) if u32(MODELS + 16*i) == a) for a in shells]
        print(f"{name:8} livery " + " ".join("{w}x{h}@{x},{y}".format(**p) for p in parts))
        print(f"{'':8} shells " + " ".join(f"{i} ({s} words)" for i, s in zip(ids, sizes)))

    for course in range(6):
        name_at = u32(0xF27B8 + 4*course)
        name = image[name_at:image.index(0, name_at)].decode("ascii").strip()
        base = COURSES + 0x280*course
        rows = []
        while True:
            rows.append(struct.unpack_from(">3I2f", image, base + 20*len(rows)))
            if rows[-1][0] == 999:
                break
        body = tile(rows[0][2])
        print(f"course {course+1} {name}: body map {body}, {len(rows)} window ranges, "
              f"scale {rows[0][3]:.3g}, scroll {rows[0][4]:.3g}")


if __name__ == "__main__":
    inspect(sys.argv[1])
