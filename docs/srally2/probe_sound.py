"""Decode the sound commands, effect samples and music table from a local ZIP.

python3 probe_sound.py ROM.zip              checks the tables and prints a summary
python3 probe_sound.py ROM.zip --list       prints what every named command plays
python3 probe_sound.py ROM.zip --extract D  writes the samples (WAV) and music (MP2) to D
"""
import os
import struct
import sys
import wave
import zipfile
from verify_vehicle import program

HEADER = 0x8000        # board address 0x608000
SAMPLE_BASE = 0x800000
MUSIC = ("ADV1 ADV2 MOUNTAIN FINISH SNOWY N_MOUNTAIN RESERVE1 ENDING RESULT "
         "DESERT SELECT IGNITION GAMEOVER RESERVE2").split()
PRESETS = ("muffler Celica 1", "muffler Impreza", "muffler Celica 2", "engine Civic",
           "engine Impreza", "engine MR2")


def swapped(data):
    out = bytearray(data)
    out[::2], out[1::2] = data[1::2], data[::2]
    return bytes(out)


def u16(d, a):
    return struct.unpack_from(">H", d, a)[0]


def u32(d, a):
    return struct.unpack_from(">I", d, a)[0]


def signed(value, bits):
    return value - (1 << bits) if value >> (bits - 1) else value


def commands(image):
    """Name and three bytes of every request the race program can send by number."""
    out = []
    for i in range((0xE3168 - 0xE2C4C) // 3):
        p = u32(image, 0xE3168 + 4*i)
        name = image[p:image.index(0, p)].decode("ascii")
        out.append((name, image[0xE2C4C + 3*i:0xE2C4C + 3*i + 3]))
    return out


class Effects:
    """The sound board: 68000 program epr-20636 and 8 MB of 8 bit samples."""

    def __init__(self, archive):
        self.d = swapped(archive.read("epr-20636.21"))
        self.pcm = swapped(archive.read("mpr-20614.22") + archive.read("mpr-20615.24"))
        t = self.pointer(0x00)
        first, last = u16(self.d, t), u16(self.d, t + 2)
        self.samples = []
        for i in range(first, last + 1):
            start, length, loop = struct.unpack_from(">3I", self.d, t + 4 + 12*i)
            self.samples.append(dict(start=start & 0xFFFFFF, length=length & 0x7FFFFFFF,
                                     loop=(loop & 0x7FFFFFFF) if length >> 31 else None,
                                     bits=16 if loop >> 31 else 8))

    def pointer(self, offset):
        return u32(self.d, HEADER + offset) - 0x600000

    def sequence(self, group, item):
        """Follow request A0 group item to its event list. None if there is nothing there."""
        base = self.pointer(0x1C)
        if not 0 <= group - 0x10 <= 10:
            return None
        offset = u16(self.d, base + 2 + 2*(group - 0x10))
        count = u16(self.d, base + offset)
        if count == 0xFFFF or item > count:
            return None
        return base + u16(self.d, base + offset + 2 + 2*item)

    def events(self, address):
        """Yield (time, status, data) until the end marker. Times are sequencer ticks."""
        d, p, now, status = self.d, address + 1, 0, 0
        size = {8: 1, 9: 2, 10: 2, 11: 2, 12: 1, 13: 3, 14: 1}
        while True:
            if d[p] & 0x80:
                status = d[p]
                p += 1
            if status >> 4 == 0xF:
                assert d[p] == 0x2F, hex(p)
                return
            data = bytearray(d[p:p + size[status >> 4]])
            p += len(data)
            follow = data[-1] & 0x80
            data[-1] &= 0x7F
            yield now, status, bytes(data)
            if not follow:
                delta = d[p]
                p += 1
                if delta & 0x80:
                    delta = (delta & 0x7F) << 7 | d[p]
                    p += 1
                now += delta

    def tone(self, bank, key):
        """Program 0 maps 128*bank+key straight to one sample with its pitch and pan."""
        index = 128*bank + key
        table = self.pointer(0x2C)
        p = table + u16(self.d, table + 2)
        assert self.d[p] == 0xFF and index <= u16(self.d, p + 2)
        e = self.d[p + 4 + 12*index:p + 16 + 12*index]
        sample = u16(e, 0)
        if sample >> 15:
            return None
        note = 12*signed(e[2] >> 4, 4) + (e[2] & 15) + signed(e[3], 8)/16
        return dict(sample=sample, rate=44100*2**(note/12), pan=e[4], priority=e[10], group=e[11])

    def notes(self, command):
        address = self.sequence(command[1], command[2])
        if address is None:
            return []
        out = []
        for when, status, data in self.events(address):
            if status >> 4 == 0xD:
                tone = self.tone(data[2], data[0])
                if tone:
                    out.append(dict(tone, time=when, channel=status & 15, velocity=data[1]))
        return out

    def presets(self):
        """Continuous sounds: each layer has a loudness curve and a pitch line over 0..127."""
        table = self.pointer(0x3C)
        out = []
        for i in range(u16(self.d, table) + 1):
            p = u32(self.d, table + 2 + 4*i) - 0x600000
            layers = []
            for j in range(u16(self.d, p) + 1):
                e = self.d[p + 4 + 30*j:p + 34 + 30*j]
                layers.append(dict(sample=u16(e, 0) & 0xFFF, low=e[2], high=e[3],
                                   points=[(e[k], e[k+1], signed(u16(e, k+2), 16))
                                           for k in range(6, 22, 4)],
                                   base=u16(e, 22), slope=signed(u16(e, 28), 16)))
            out.append(layers)
        return out


def level(layer, value):
    """Layer loudness before the logarithmic volume table, 0..255."""
    if not layer["low"] <= value <= layer["high"]:
        return 0
    x0, y0 = 0, 0
    for x, y, slope in layer["points"]:
        if value < x:
            return (y0 + ((value - x0)*slope >> 8)) & 255
        x0, y0 = x, y
    return y0


def layer_rate(layer, value):
    p = layer["base"] + (value*layer["slope"] >> 8)
    octave = signed((((p << 1) + 0x4000) >> 11) & 15, 4)
    return 44100*2.0**octave*(1 + (p & 0x3FF)/1024)


class Music:
    """The MPEG board: 68000 program epr-20641 and 16 MB of MPEG frames."""

    def __init__(self, archive):
        self.d = swapped(archive.read("epr-20641.2"))
        self.mpeg = b"".join(archive.read("mpr-206" + n)
                             for n in ("37.57", "38.58", "39.59", "40.60"))
        self.tracks = []
        for i, name in enumerate(MUSIC):
            p = u32(self.d, 0x8008 + 4*i)
            start, end = (int.from_bytes(self.d[p + k:p + k + 4], "big") for k in (6, 10))
            loop = u32(self.d, p + 20) if self.d[p + 1] & 0x80 else None
            side = {b"\xb0\xa0": "left", b"\xb1\xa1": "right", b"\xb0\xa1": "both"}
            self.tracks.append(dict(name=name, start=start, end=end, loop=loop,
                                    side=side[bytes(self.d[p + 2:p + 4])]))

    def frames(self, start, end):
        """Count frames. Every one must be MPEG 1 layer II, 128 kbit/s, 32 kHz, 576 bytes."""
        assert (end - start) % 576 == 0
        for p in range(start, end, 576):
            head = u32(self.mpeg, p)
            assert head >> 17 == 0x7FFE and head >> 12 & 15 == 8 and head >> 10 & 3 == 2, hex(p)
        return (end - start)//576


def main(path, mode=None, target=None):
    names = commands(program(path))
    with zipfile.ZipFile(path) as z:
        fx, music = Effects(z), Music(z)
    s = fx.samples
    for a, b in zip(s, s[1:]):
        gap = b["start"] - a["start"] - a["length"]
        assert gap in ((512, 513, 514) if a["loop"] else (0, 1)) or 0 <= gap <= 514
    looped = sum(x["loop"] is not None for x in s)
    print(f"{len(names)} named requests, {len(s)} samples ({looped} looped), "
          f"{sum(x['length'] for x in s)} bytes, all {s[0]['bits']} bit")
    assert {x["bits"] for x in s} == {8}
    used = {n["sample"] for _, c in names if c[0] == 0xA0 for n in fx.notes(c)}
    engine = {l["sample"] for p in fx.presets() for l in p}
    print(f"{len(used)} samples reached by requests, {len(engine)} by continuous sounds, "
          f"{len(set(range(len(s))) - used - engine)} by neither")
    if mode == "--list":
        for name, c in names:
            text = "  ".join(f"#{n['sample']}@{n['rate']:.0f}Hz t{n['time']} v{n['velocity']} "
                             f"ch{n['channel']} pan{n['pan']:02x}" for n in fx.notes(c))
            print(f"{c.hex()} {name:24} {text}")
    for i, layers in enumerate(fx.presets()):
        print(f"preset {i:2} {PRESETS[i] if i < len(PRESETS) else ''}")
        for l in layers:
            audible = [v for v in range(1, 128) if level(l, v)]
            span = f"{audible[0]:3}-{audible[-1]:3}" if audible else "silent "
            print(f"   sample {l['sample']:3}  audible {span}  rate "
                  f"{layer_rate(l, l['low']):6.0f} to {layer_rate(l, l['high']):6.0f} Hz")
    for t in music.tracks:
        n = music.frames(t["start"], t["end"])
        loop = "once"
        if t["loop"] is not None:
            assert (t["loop"] - t["start"]) % 576 == 0
            loop = f"loops to {(t['loop'] - t['start'])//576*.036:.2f} s"
        print(f"{t['name']:10} {t['start']:06X}-{t['end']:06X} {n*.036:6.1f} s  {t['side']:5} {loop}")
    if mode == "--extract":
        os.makedirs(target, exist_ok=True)
        rates = {}
        for _, c in names:
            for n in fx.notes(c) if c[0] == 0xA0 else []:
                rates.setdefault(n["sample"], n["rate"])
        for i, x in enumerate(s):
            raw = fx.pcm[x["start"] - SAMPLE_BASE:][:x["length"]]
            with wave.open(os.path.join(target, f"sample_{i:03}.wav"), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(1)
                w.setframerate(round(rates.get(i, 22050)))
                w.writeframes(bytes(b ^ 0x80 for b in raw))
        for t in music.tracks:
            with open(os.path.join(target, f"music_{t['name']}.mp2"), "wb") as f:
                f.write(music.mpeg[t["start"]:t["end"]])


if __name__ == "__main__":
    main(*sys.argv[1:])
