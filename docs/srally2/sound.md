# Music, engine and voices

How the arcade 20632–20635 program makes sound: what it asks for, where the audio is stored, and how the engine is mixed. Addresses are hexadecimal.

Each finding is marked **live** (seen or heard in the game running in MAME 0.264) or **code** (read from the ROMs only).

## Three processors share the work

| Part | Job | Program | Audio data |
|---|---|---|---|
| Race program | Decides what to play and sends 3-byte commands | 20632–20635 | none |
| Sound board (68000, two SCSP chips) | Engine, effects, crowd, voices | epr-20636 | 8 MB, mpr-20614 and 20615 |
| MPEG board (68000) | Music | epr-20641 | 16 MB, mpr-20637 to 20640 |

Commands go through a 256-byte queue at 0x222F44 and out of a serial port at 0xFE080000. Both boards see the same stream. (code)

The race program has 436 numbered commands: bytes at 0xE2C4C, names at 0xE3168. The first byte picks the target.

| Command | Meaning |
|---|---|
| `A0 1x nn` | Play effect or voice nn of group x once |
| `Ac 70 vv` | Pitch of continuous sound c, 0–127 |
| `Ac 71 vv` | Pan |
| `Ac 74 nn` | Choose the sample set, for example which car's engine |
| `Ac 75 vv` | Volume |
| `AE 10 nn` / `AE 11 nn` | Start or stop music track nn |
| `AE 01 vv` | Music volume |

Continuous sounds are 0 muffler, 1 engine, 2 gear whine, 3 tire slip, 5 road noise, C helicopter, E and F rival cars.

## Effects and voices

- There are **231 samples, all 8-bit signed mono**, mostly played at 22,050 Hz. The table is at 0x60A62A in the sound board program: start, length, loop point, 12 bytes each. The top bit of the length means looped. (code)
- A command points to a small event list, and each event is one sample with a time and loudness. One event tick is about 1.13 ms. (code)
- **Co-driver calls are assembled from pieces.** The 215 voice commands use only 113 recordings. CAUTION KEEP RIGHT is sample 28, then sample 116 starts 380 ticks (0.43 s) later. (code)
- The sound board copies samples into its own memory in small blocks while they play. (code)
- Decoded samples were compared with recorded emulator output. The menu confirm sound matched almost exactly (correlation 1.00, starting 3 ms after the command). Voices and crashes matched less closely because the engine plays over them: 0.50 for a corner call, 0.85 for a crash. (live)

Voices, the crowd and rival cars play on the second sound chip. The player's engine, road and slip sounds play on the first. Crashes use both. Each chip has its own stereo output.

Seven samples are not used by any named command. Slip loop 154 is played by raw commands `A0 16 1A`–`22`. Samples 13 and 15–18 have commands but no names, and nothing plays sample 186.

## How the engine sound is built

The player's car is two layered sounds at once, muffler and engine. Each has six looped recordings:

- Three for low RPM and three for high RPM, each fading in and out over its own range.
- All layers are sped up together as RPM rises. The playback rate goes from 22 kHz to 87 kHz over 0–9000 RPM, two octaves in total.

| Set | Muffler | Set | Engine |
|---:|---|---:|---|
| 0 | Celica 1 | 3 | Civic |
| 1 | Impreza | 4 | Impreza |
| 2 | Celica 2 | 5 | MR2 |

The race program updates it every frame at 0x3BC8C (code), and the values matched a logged Desert race (live):

```text
pitch   = rpm * 127 / 9000                      # same byte for muffler and engine
muffler = 75 + min(25, (pitch - 4) * 25/72 + 10 * throttle)
engine  = 75 + min(40, pitch * 40/127 + 10 * throttle)
gear    = rpm / 71 - 7                          # silent in neutral
```

`rpm` is the displayed value at 0x22F368, not the raw engine speed at 0x22F364. A gear change adds a short volume wobble. In 990 logged frames pitch was within 1 and engine volume within 2 of these formulas. Muffler volume was exact in 837 of them, with the wobble behind most of the rest.

A flat out engine is therefore louder and higher, but the sound itself is only a crossfade between recordings.

## What else the car plays

| Sound | Rule | Address |
|---|---|---|
| Road noise | 127 × speed fraction plus a wobble, on loose surfaces, not in the air | 0x3D054 |
| Tire slip | Rises with drift angle on tarmac, stops on leaving it | 0x3CAB8 |
| Gravel, sand, snow slip | One-shot samples chosen by speed and surface | 0x3C2C4–0x3CCAC |
| Backfire | Throttle fully released above 5000 RPM, one of six picked by RPM. Also lights the exhaust flame | 0x3D398 |
| Landing | Crash sound after 10 or more frames in the air | 0x3D25C |
| Gasps ("oh!") | Four recordings by impact strength, at most one per 60 frames | 0x31A50 |
| Rival car | Volume 127 − 2 × distance, pan from its direction | 0x3D69C |
| Helicopter | Volume and pan from distance and direction, every 16 frames | 0x62180 |

These rows are code readings.

## Music

All 14 tracks are plain **MPEG-1 Layer II, 128 kbit/s, 32 kHz stereo**, so ordinary players open them once cut out. The track table is at 0x8008 in the MPEG board program. Every frame of every track parsed cleanly, and each loop point falls on a frame boundary. (code)

| Nr | Track | Bytes in the 16 MB ROM | Length | Loops back to | Channel |
|---:|---|---|---:|---:|---|
| 1 | ADV1 | 0109E8–1AAD28 | 105.0 s | 0.04 s | left |
| 2 | ADV2 | 1E576A–30A62A | 75.0 s | 0.04 s | both |
| 3 | MOUNTAIN | 3452AC–47BAAC | 79.5 s | 26.53 s | both |
| 4 | FINISH | 51A02E–5CFFAE | 46.6 s | 0.04 s | both |
| 5 | SNOWY | 5D1AB0–7B17B0 | 122.8 s | 25.24 s | both |
| 6 | N_MOUNTAIN | 7B22F2–9742F2 | 115.2 s | 25.60 s | left |
| 7 | RESERVE1 | 7B22F2–9016F2 | 85.8 s | 19.51 s | right |
| 8 | ENDING | 976934–A60FF4 | 60.0 s | plays once | both |
| 9 | RESULT | A60FF6–AD9EF6 | 31.0 s | start | both |
| 10 | DESERT | ADE038–CF5178 | 137.0 s | start | both |
| 11 | SELECT | CF517A–D9F63A | 43.6 s | 0.04 s | both |
| 12 | IGNITION | D9F87C–F95FBC | 128.6 s | start | both |
| 13 | GAMEOVER | F95FBE–FB557E | 8.0 s | plays once | both |
| 14 | RESERVE2 | 0109E8–1307A8 | 73.7 s | start | right |

**Two songs share the space of two others.** ADV1 and N_MOUNTAIN are mono songs in the left channel, and RESERVE2 and RESERVE1 sit in the right channel of the same data. In ADV1 the two channels have a correlation of about zero, so they are different recordings. Playing the file normally puts one song in each ear, so keep only the listed channel.

## For a new game

- Two sounds (exhaust and engine) with three to six looped recordings each, crossfaded and pitched from smoothed RPM, are enough for this result.
- Tie volume to throttle as well as RPM. Lifting off is audible even at constant RPM.
- Build co-driver calls from short recorded words with fixed start times.
- Give each song a separate intro and loop point.

## Reproduction

`python3 probe_sound.py /path/to/srally2.zip`, beside [verify_vehicle.py](verify_vehicle.py), checks the tables and prints samples, engine layers and tracks. Add `--list` for the samples behind every command, or `--extract DIR` to write all samples as WAV and all music as MP2.

MAME 0.264 runs this game silent, because the interrupt that empties the command queue never fires. For the live checks a script moved the queue to the sound board each frame. Music was not heard in those runs, so the music findings come from the ROM only.

Open questions: which physical speakers each sound chip feeds, and whether anything in the game ever plays the two RESERVE tracks.
