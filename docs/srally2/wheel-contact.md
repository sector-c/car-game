# Wheel contact and grip

> **Not used in a race.** This file describes a leftover tuning-menu model that the game never starts. See [handling](handling.md) for the physics that runs.

Continuation of [vehicle initialization](vehicle-physics.md). Static PowerPC trace for the arcade 20632–20635 program. All offsets are hexadecimal. V is the vehicle pointer. W = V + 0x210 + i × 0x70. The labels below describe observed uses.

## What changes after peak response?

In the path called at 0x55118, the front and rear have different response curves. At twice the peak input, the front retains 75% of its uncapped peak and the rear retains 97%. This is a local wheel correction. Steering feel also depends on load, body motion, other forces and whether this path runs in a given mode.

## Wheel placement

0x554A4 calls 0x58158, which initializes the wheel records and calls 0x58060. Let G be the first six floats at V+0x150. The routine writes these local offsets to W+0x34.

| Wheel | X | Y | Z |
|---|---:|---:|---:|
| 0 | −G0 | −front stroke − G4 | G2 |
| 1 | G0 | −front stroke − G4 | G2 |
| 2 | −G1 | −rear stroke − G5 | −G3 |
| 3 | G1 | −rear stroke − G5 | −G3 |

This confirms lateral half-spacing and longitudinal offsets. G4/G5 are also copied to W+0x04. Their interpretation as tire radii remains tentative. The base grip menu values go to W+0x00. The response routine below reads separate globals.

For selector 2, the wheel spacing is 1.69 across and 2.555 front to rear. With the observed preset, local Y starts at −0.4425. These are simulation coordinates, with no verified conversion to meters or rendered mesh attachment points.

## Terrain query and wheel motion

1. 0x5873C calls 0x58288. For each wheel, 0x58360 transforms a copy of the local offset into W+0x40. At 0x58378 the query at 0xC014 receives W+0x14, W+0x40, V+0x3D4 and a course context pointer.
2. At 0x5837C the test is flags at W+0x24 AND 0x80008000. If either bit is set, the code sets compression to zero and the normal to (0,1,0). Two paths in the query write 0x80000001 and 0x80000002 (0xC0E0 and 0xC22C).
3. Otherwise the query scalar at W+0x14 is multiplied by the Y component of the normal at W+0x18. The result replaces W+0x14 and is added to W+0x44 to produce W+0x08.
4. Both branches store the low four flag bits in W+0x30. These cannot safely be treated as a surface index without checking the high flags. The two fallback codes would look like IDs 1 and 2.
5. At 0x583F0–0x584E0 the wheel velocity is computed as V[0x3F8] + V[0x410] cross W[0x34], using three-component vectors. This matches linear velocity plus angular velocity crossed with the wheel offset.
6. The second loop transforms the normal into W+0x58 and removes the normal component from the velocity at W+0x4C using v − n(v dot n). This projects onto the road plane for a unit normal. Only wheels 0 and 1 get the extra transforms at 0x5864C–0x586D8 after loading the negated angle at V+0x420.

## From suspension to wheel correction

0x58910 passes the first wheel record to 0x57E00. The loop skips nonpositive suspension response L at W+0x10. Let (x,y,z) be W+0x4C after the transforms. The two square roots use **overlapping pairs** at 0x57F00–0x57F2C, verified against the square root helper at 0x6F710.

For ordinary finite inputs, ignoring single-precision rounding and the near-zero guard, the arithmetic is

```text
a = sqrt(x² + y²)
b = sqrt(y² + z²)
q = a / (1 + b / 0.1) / 0.02
curve = q                         when q <= 1
curve = 1 - drop + drop / q       when q > 1
magnitude = min(500 * s, curve * gain * L)
(W[0x64], W[0x68]) -= magnitude * (x,y) / a
```

The routine leaves W+0x6C untouched. At zero a the correction vanishes. The variable q is a dimensionless input to this calculation, not a measured slip angle.

| Starting constant | Front | Rear | Program locations |
|---|---:|---:|---|
| Gain | 2 | 2.2 | 0xF4664, 0xF4668 |
| Drop | 0.50 | 0.06 | 0xF466C, 0xF4670 |
| Divisors | .02 and .1 | same | 0xF465C, 0xF4660 |

0x58178–0x58200 initializes the globals. 0x57F7C–0x57F90 reshapes the curve. 0x57F94–0x58014 clamps and subtracts the correction. With s initially about 1/300, the cap is about 1.667. At L = 1 and q = 1 both axles hit the cap. At q = 2 the front gives 1.5 and the rear still hits the cap.

## Reproduce the numerical check

Run from this directory with Python 3 and the matching local ZIP.

```sh
python3 probe_grip.py /path/to/srally2.zip
```

[The probe](probe_grip.py) reads the constants using [verify_vehicle.py](verify_vehicle.py). It checks zero load, zero motion, direction reversal, saturation, speed scaling and the descending branch. The following outputs use L = 0.5 and y = z = 0.

| q | Front magnitude | Rear magnitude |
|---:|---:|---:|
| 0.5 | 0.500 | 0.550 |
| 1 | 1.000 | 1.100 |
| 2 | 0.750 | 1.067 |
| 5 | 0.600 | 1.047 |
| 10 | 0.550 | 1.0406 |

These are outputs of the reconstructed math. A live trace is still needed to establish frequency, mode selection and later overrides. Next trace reads of W+0x30 against the road table at V+0x13C and follow the three W+0x64 components into body integration.
