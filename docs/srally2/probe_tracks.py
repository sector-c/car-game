"""Run next to verify_vehicle.py with python3 probe_tracks.py srally2.zip."""
import struct
import sys
from zipfile import ZipFile
from verify_vehicle import program

COURSES = {1: "Forest", 2: "Mountain", 3: "Desert", 4: "Riviera", 5: "Swedish"}
BANK = {1: 2, 2: 3, 3: 3, 4: 4, 5: 4}      # MAME region numbering, see tracks.md


def lanes(chips, swapped):
    out, step = bytearray(len(chips[0]) * len(chips)), 2 * len(chips)
    for i, chip in enumerate(chips):
        out[2 * i::step], out[2 * i + 1::step] = (
            (chip[1::2], chip[0::2]) if swapped else (chip[0::2], chip[1::2]))
    return out


def main(path):
    image = program(path)
    with ZipFile(path) as archive:
        chip = {int(n[4:9]): archive.read(n) for n in archive.namelist() if n.startswith("mpr-")}
    banked = (lanes([chip[n] for n in (20605, 20604, 20603, 20602)], True)
              + lanes([chip[n] for n in (20609, 20608, 20607, 20606)], True))
    video = lanes([chip[n] for n in range(20616, 20632)], False)

    def u32(address):
        return struct.unpack_from(">I", image, address)[0]

    def faces(address):
        """Count polygons in one display list. Returns count and end address."""
        count = 0
        while True:
            a, b, c, d = struct.unpack_from("<4H", video, address * 4)
            h0, h1 = b << 16 | a, d << 16 | c
            address += 7 + 4 * ((4 if h0 & 0x40 else 3) - bin(h0 & 15).count("1"))
            count += 1
            if h1 & 4:
                return count, address

    for course, name in COURSES.items():
        base = (BANK[course] - 1) * 0x800000

        def crom(fmt, address):
            return struct.unpack_from(">" + fmt, banked, base + (address & 0x7FFFFF))

        count, slices, polygons = crom("3I", u32(0xE8408 + course * 0x60 + 0x54))
        n, _, table = struct.unpack_from(">3I", image, 0xDE1E0 + (course + 1) * 12)
        assert count == n == 256
        totals, used, worst = [0, 0], set(), 0
        for i in range(256):
            quad = crom("8f", slices + i * 0x2C)
            x, _, z, *words = struct.unpack_from(">3f9i", image, table + i * 0x30)
            worst = max(worst, abs(sum(quad[::2]) / 4 - x), abs(sum(quad[1::2]) / 4 - z))
            entry = crom("I", slices + i * 0x2C + 0x28)[0]
            while (index := crom("i", entry)[0]) >= 0:
                used.add(index)
                entry += 4
            for level in (0, 1):
                if words[1 + 2 * level] > 0:
                    totals[level] += faces(words[1 + 2 * level])[0]
        surfaces = {}
        for index in used:
            s = crom("I", polygons + index * 0x130 + 0x128)[0] & 15
            surfaces[s] = surfaces.get(s, 0) + 1
        assert worst < 0.01
        print(f"{name:9} 256 slices, {len(used):5} driving polygons, surfaces {dict(sorted(surfaces.items()))}")
        print(f"{'':9} visible road polygons {totals[0]}, second version {totals[1]}, "
              f"model centre error {worst:.4f}")


if __name__ == "__main__":
    main(sys.argv[1])
