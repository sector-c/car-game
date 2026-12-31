# Engine, gearbox and braking

> **Not used in a race.** This file describes a leftover tuning-menu model that the game never starts. See [handling](handling.md) for the physics that runs.

Static trace of the 20632–20635 arcade program. Addresses and V-relative offsets are hexadecimal. V is the vehicle pointer. The [road and controls trace](road-and-controls.md) covers the later axle split and surface grip. The engine and brakes enter that calculation through different paths.

## Two curves selected by transmission control

At 0x554A8 the caller passes a word from the selection context to 0x562D8. Initialization writes it to V+0x20C and selects a curve pointer at 0x1D17B0. The same word selects the shift logic at 0x563CC. The labels automatic and manual describe those branches. No car-name lookup is involved here.

| Flag | Shift logic | Table | Peak raw value | Integer RPM at peak |
|---|---|---|---:|---|
| Zero | Automatic | 0xF4190 | 41.0067 | 6600 and 6700 |
| Nonzero | Requested gear | 0xF4324 | 42.6287 | 6500 |

The manual branch has about 4% more peak lookup output. These are internal curve values before throttle, losses and gearing. The difference does not establish a 4% acceleration advantage.

### Reproducing the lookup

0x56A6C uses two different intervals. Indexing multiplies RPM by a float near 1/110. The interpolation fraction comes from the integer RPM remainder modulo **100**. This produces small discontinuities. A conventional interpolation against equally spaced samples would miss them.

```text
i = truncate(float32(rpm × float32(1/110)))
u = (truncate(rpm) mod 100) × float32(.01)
curve = table[i] + u × (table[i+1] − table[i])
output = curve × effective_throttle × 2.75 × s
```

The single-precision product at 110 RPM is 0.99999994, so it still uses index 0. At 111 it uses index 1. At 8800 RPM the index is 80. The scalar s starts near 1/300. Physical torque units and update frequency remain open.

| RPM | Automatic | Manual |
|---:|---:|---:|
| 800 | 25.719 | 25.791 |
| 3300 | 35.080 | 36.002 |
| 6000 | 40.727 | 42.372 |
| 7920 | 37.355 | 38.908 |
| 8800 | 4.106 | 4.009 |

## Shift decisions

Initialization seeds V+0x1FC at 800 RPM and the automatic lockout at 60. These counts are routine updates. No conversion to seconds is assumed.

At 0x56194–0x562D4, modes 0 and 3 force first. Otherwise a positive lockout counts down and returns. Mode 2 uses zero throttle in the decision. When eligible, the automatic branch applies these tests in order.

1. Shift up when RPM is strictly above 7920 and the mismatch field V+0x108 is below .1.
2. Otherwise shift down when RPM is below 3300 + 2750 × throttle. This gives 3300 at zero throttle, 4675 at half and 6050 at full.
3. Limit the result to gears 1–4. A change sets a 30-update lockout and writes +4 for up or −4 for down to V+0x200.

The mismatch field derives from the absolute relative difference between engine and road RPM, capped at 1, with low-speed and other overrides. It is also modified after the axle calculation. It is not a direct tire slip measurement.

At 0x563D8–0x5645C a changed nonzero manual request sets +8 for an upshift or −6 for a downshift. A positive manual counter substitutes .3 throttle. Both paths move the signed counter one step toward zero before selecting the effective ratio. At 0x56460–0x56488 a remaining negative counter or a mode other than 1 selects ratio slot 0. The requested gear lives at V+0x204.

## How RPM becomes a drive term

0x56488–0x565A0 forms the ratio R from FINAL and the gear entry. The dot product of motion with a direction based on yaw plus steering gates road RPM. Its magnitude comes from the horizontal speed field, not the dot product.

```text
road = 0 if projection < 0 else V[0xAC] × R × 1909.85925
k = .0002 × (1 + 1/R)
```

For a nonzero effective gear, the RPM state approaches clamp(road + feedback, 0, 8800) by at most 100 RPM per call. Slot 0 instead takes the stored target. The curve uses that resulting RPM. At 0x56878–0x56938 the game computes a second target, separate from the current RPM.

```text
target = clamp(rpm + (output − .02) / k, 0, 8800)
drive = (target − road) × k × R × 3.3333333
```

Drive is zeroed outside mode 1 or with effective gear 0. POWER ADJUST multiplies drive before the brake term. The later call at 0x55F38 to 0x56A20 updates feedback using the difference between requested and delivered terms, a variable multiplier, R and k. The numerical probe isolates one calculation and does not simulate this feedback loop.

## Brake pedal versus handbrake

**Pedal.** The test display at 0x71214 identifies analog channel 50. Input processing at 0x2ECC–0x2FB0 subtracts 48, clamps to 0–143 and scales by 1/143. At 0x56940 the normalized value sets bit 0x02000000 of V+0x5C only above .6. That threshold controls the flag. Braking itself is proportional even below .6.

The previously unidentified V+0x1EC value **4.0875** is used at 0x5698C as a brake multiplier. In mode 1 the resistance is max(0, pedal × multiplier). Other modes substitute .5 for the pedal. The routine subtracts resistance for nonnegative projection and adds it for negative projection. With the initialized positive scale, a full pedal changes this intermediate return value by 4.0875 before downstream processing.

**Handbrake.** The cabinet test at 0x712FC–0x71308 checks raw bit 0x02000000. Input processing at 0x301C–0x3020 extracts it to 0x224470. This raw word differs from the vehicle brake flag above. At 0x55FC8–0x55FE0 an active handbrake multiplies the computed rear lateral term by .2. That term feeds both the lateral sum and yaw moment at 0x560A4–0x560AC. The result is an 80% reduction of this particular term. Total grip and speed also depend on other contributions.

## Checks and limits

Run [probe_engine.py](probe_engine.py) next to [verify_vehicle.py](verify_vehicle.py) with `python3 probe_engine.py /path/to/srally2.zip`. It scans 0–8800 integer RPM for both tables, checks indexing boundaries and shift thresholds, and exercises isolated braking in both directions. With manual table, RPM 6000, full throttle, R = 6, speed field .5 and forward projection, the modeled output moves from 12.0821 to 7.9946 under full pedal.

The probe reads constants from the local program. It models single precision for lookup indexing but uses Python arithmetic elsewhere. The control flow comes from static disassembly. Live selection flags, other handbrake effects, feedback over time and physical units remain unverified.
