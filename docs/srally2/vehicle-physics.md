# Sega Rally 2 arcade vehicle physics

> **Not used in a race.** This file describes a leftover tuning-menu model that the game never starts. See [handling](handling.md) for the physics that runs.

Static analysis of the 20632–20635 program set. Addresses are offsets in the reconstructed big-endian program. The [MAME ROM map](https://github.com/mamedev/mame/blob/master/src/mame/sega/model3.cpp) describes the chip layout. The code paths below come from disassembling the supplied dump. No emulator trace yet.

## Two distinct parameter blocks

At 0x553A8 the caller passes a selector from 0x22CF28 to two routines. Both use the copy helper at 0x66D24. Let V denote the vehicle base.

| Call | Routine | Source | Destination |
|---|---|---|---|
| 0x553E0 | 0x58930 | pointer at 0xF483C + 4 × selector | V + 0x150, 56 bytes |
| 0x553F4 | 0x58994 | pointer at 0xF4A94, fixed | V + 0x188, 112 bytes |

The second routine overwrites its selector argument with a pointer loaded from slot 2 of the table at 0xF4A8C. This resolves to 0xF493C (preset C). **The earlier proposed car-to-handling mapping is unsupported.** Later overrides and other modes remain open questions.

| Slot | Name if the separate 0xF23EC ordering applies | Selected 56-byte source | First three pairs of floats |
|---|---|---|---|
| 0 | Celica | 0xF46EC | .84 / 1.267 / .3125 |
| 1 | Delta | 0xF4724 | .87 / 1.2375 / .29 |
| 2 | Impreza | 0xF475C | .845 / 1.2775 / .3125 |
| 3 | Stratos | 0xF4794 | .86 / 1.076 / .28 |
| 4 | Corolla | 0xF47CC | .85 / 1.306 / .30 |
| 5 | Escort | 0xF46EC | same as slot 0 |
| 6 | Lancer | 0xF475C | same as slot 2 |
| 7 | Peugeot | 0xF47CC | same as slot 4 |

Each pair repeats the same value. Half-width, axle distance and rolling radius are plausible interpretations. Confirm against wheel transforms before using them as dimensions. A sixth record at 0xF4804 is absent from this pointer table.

## Tuning menu bindings

The menu passes a label and field address together. Values below are initial values for the observed path. Units remain unknown.

| Offset from V | Binding | Initial value |
|---|---|---|
| 0x188 / 18C | Front / rear base grip | 3.1 / 3.2 |
| 0x198 | Front rate | .25 |
| 0x19C / 1A0 | Yaw / drift adjustment | .02 / .04 |
| 0x1AC / 1B0 | Front / rear stroke | .13 / .13 |
| 0x1B4 / 1B8 | Front / rear spring | 5 / 5 |
| 0x1BC / 1C0 | Front / rear damper | 7 / 7 |
| 0x1C4 / 1C8 | Air decay / hit penalty | .998 / .28 |
| 0x1D0 | Pull | 1 |
| 0x1D4 | Final | 3 |
| 0x1DC–1E8 | Gears 1–4 | 3.5, 2, 1.5, 1.25 |
| 0x1EC | Unidentified | 4.0875 |
| 0x1F0 / 1F4 | Power adjustment / weight affect | 1.4 / 1 |

The FINAL binding at 0x5AA78 resolves the earlier ratio ambiguity. See also 0x5A1F8, 0x5A9DC, 0x5AB60, 0x5ACF8 and 0x5AF14 for menu construction.

## Suspension calculation

At 0x58720 the routine calls 0x58288, then loops over four wheel records at V + 0x210 + 0x70 × i. Wheels 0–1 use front parameters and 2–3 use rear parameters. The scalar s at 0x224394 starts at about 1/300 (0xF4AAC). This alone does not establish simulation frequency.

Equivalent arithmetic for ordinary finite inputs, ignoring floating-point rounding. Offsets in brackets are hexadecimal. The names describe inferred roles.

```text
x = wheel[14]
previous = wheel[0C]
if x < 0:
    x = 0
    response = 0
else:
    elastic = x * spring * s * 1000
    if x > stroke:
        elastic += (x - stroke)^2 * V[178] * 0.25
        x = stroke
    response = max(0, elastic + (x - previous) * damper * s * 3600)

wheel[14] = wheel[0C] = x
wheel[10] = response
wheel[64..6C] = wheel[58..60] * response
```

The extra term uses the original compression. Damping uses the capped compression. The coefficient at V + 0x178 is 1000 in all five indexed records. At initial settings, compression .10 after .09 gives about 2.507. Compression .15 after .13 gives about 2.267, including .10 from excess travel.

A second pass at 0x588B4 pairs wheels via i XOR 1. If the current response is nonpositive it adds the partner's response times current compression times V[1D0] to wheel[68]. This is a concrete use of PULL. The coordinate convention still needs verification.

## Surface data and next checks

The menu reads a pointer at V + 0x13C (0x5AE98 and 0x5AEA4). It exposes fourteen 8-byte entries with grip at +0 and decay at +4. The order is tarmac, gravel, water, dirt, tunnel, snow and wet, each immediately followed by its second variant. The conditions selecting each variant are unknown.

1. Watch V + 0x188 through 0x1F7 after initialization across car choices and stages. Record later writes before attributing differences to presets.
2. Trace 0x58288 for the source of wheel compression and 0x57E00 for how response vectors affect the body.
3. Follow the surface pointer to the contact lookup. Compare a single wheel crossing a boundary with all four on the same surface.
4. Compare the first six geometry values with wheel centers in the renderer. Verify name order independently.
