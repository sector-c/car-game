# Unrestricted world-speed policy
The game should report actual world speed, not replicate the retail display inflation. The browser speed readout already uses metres per second × 3.6; the native demo uses the same conversion. Neither needs a visual multiplier. The donor's p160 speed ceiling is a reference value, not a physical vehicle specification.

Both independent solvers now default to **Powertrain limited**: no throttle reduction from the donor's road-speed governor. The previous governor and its temporary boost-related 2.5 m/s allowance remain available as an opt-in **DSF reference governor** for A/B comparisons. The existing boost meter, torque multiplier, pressure ramp, redline protection, gears, rolling/drag/tire force model, camera, and collision pilot are unchanged. In unlimited mode boost supplies its usual additional torque rather than altering a nonexistent speed ceiling. Browser controls: Speed policy. Native demo: G. The test area is 4.1 km long for sustained acceleration.

## Results
An unboosted 60-second full-throttle test of the independent V2 JS solver on level dry ground gives these examples:
| Model | DSF reference governor (km/h) | Powertrain limited (km/h) |
|---|---:|---:|
| Motogi Shellac | 147.8 | 168.0 |
| Motogi Tabi | 135.3 | 153.1 |
| Confidential Bullit | 167.6 | 175.2 |
| Oso Motor Co. Jammer XT | 162.0 | 164.9 |
| Fuslio Arratio | 189.1 | 189.1 |
| Hontou VXT | 175.5 | 175.5 |

All 14 donor/roster profiles pass the 10-second acceleration regressions, a 60-second bounded-speed check and exact low-speed boost parity relative to the optional previous governor. Tabi and Shellac exceed their former p160 ceiling, and a synthetic 20 m/s cap demonstrates the new policy does not apply that cap. The rigid-body pilot collision tests still pass. These numbers are not real-world targets or native-game measured speed.

The remaining speed issue is **not** HUD inflation or a fixed governor: some reference gear ratios were deliberately shortened using the reported display-speed transform; the engine strength conversion, rolling force and drag coefficient are provisional. Removing the governor does not magically give a Countach-inspired car a realistic road top speed. The separate road-spec calibration should use real gearing (the existing profile generator supports explicit `pace: world`), real or consciously designed gear ratios, peak power/torque and CdA/rolling resistance, then compare acceleration and genuine maximum speed per car. Do not blindly multiply the old dial or output velocity by 1.3, and do not silently retune the boost feel. Keep the reference profiles for controlled comparisons.
