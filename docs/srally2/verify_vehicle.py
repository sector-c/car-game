"""Run python3 verify_vehicle.py srally2.zip with your own arcade dump."""
import struct
import sys
from zipfile import ZipFile


def program(path):
    image = bytearray(0x800000)
    with ZipFile(path) as archive:
        for lane, crc in enumerate((0x7937473F, 0x45A09245, 0xF5A24F24, 0x6829A801)):
            name = f"epr-{20635-lane}.{20-lane}"
            entry = archive.getinfo(name)
            if entry.CRC != crc or entry.file_size != 0x200000:
                raise ValueError(f"Unexpected revision of {name}")
            data = archive.read(entry)
            image[lane*2::8] = data[1::2]
            image[lane*2+1::8] = data[0::2]
    return image


def inspect(image):
    def read(fmt, address):
        return struct.unpack_from(">" + fmt, image, address)

    def immediate(pc):
        return read("h", pc + 2)[0]

    def address(pc):
        return (immediate(pc) << 16) + immediate(pc + 4)

    table = address(0x58948)
    for slot, ptr in enumerate(read("8I", table)):
        print(f"selector {slot} -> {ptr:#x}", *[f"{v:.6g}" for v in read("14f", ptr)])

    fixed = address(0x589A0)
    base, = read("I", fixed)
    dest = immediate(0x589A8)
    length = immediate(0x589AC)
    print(f"fixed pointer {fixed:#x} -> {base:#x}, V+{dest:#x}, {length} bytes")
    if (table, fixed, base, dest, length) != (0xF483C, 0xF4A94, 0xF493C, 392, 112):
        raise ValueError("Unexpected initialization layout")
    for offset in range(0, length, 4):
        value, = read("f", base + offset)
        print(f"V+{dest+offset:#05x} {value:.7g}")
    for pc in (0x5A9E0, 0x5AA7C, 0x5AB60, 0x5ACFC):
        label = 0xF0000 + immediate(pc - 4)
        name = image[label:image.index(0, label)].decode("ascii")
        field = immediate(pc)
        value, = read("f", base + field - dest)
        print(f"{name} at V+{field:#x} = {value:.7g}")


if __name__ == "__main__":
    inspect(program(sys.argv[1]))
