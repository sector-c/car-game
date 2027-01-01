# Handling comparison

Open the Godot .NET project and run the demo at 60 physics ticks per second. The default is the original FWD preset. T switches to the independent tyre simulation and restarts at the same spawn. R repeats a run. 3 selects FWD, the reference car's actual drivetrain. 1/2 select hypothetical AWD/RWD layouts with the same vehicle parameters for exploration. W/S throttle/brake, A/D steer, Space handbrake. The demo uses the same placeholder body and approximately the same wheel contact geometry in both models.

## First data-backed reference — Volkswagen New Beetle 2.0 (2000)

Source: supplied decrypted GT6 SpecDB DB0106 and previously extracted Beetle handling CSV. GENERIC_CAR 430 -> DEFAULT_PARTS 47962. Default CHASSIS 16929, ENGINE 29526, GEAR 24158, DRIVETRAIN 15332, STEER 135, BRAKE 12740, SUSPENSION 117580, FRONTTIRE 222113 and REARTIRE 222112. No game executable, model or original solver is included.

| Parameter | Previous experiment | Beetle reference | Interpretation |
| --- | ---: | ---: | --- |
| Mass | 1250 kg | 1228 kg | CHASSIS mass |
| Front weight | 54% | 54% | percentageF / 10 |
| CG height | 0.5 m | 0.525 m | cgheight / 1000 |
| Yaw inertia | 1850 kg m² | 2500 kg m² | yaw assumed SI |
| Wheelbase | 2.6 m | 2.508 m | mm to m |
| Front/rear track | 1.7 / 1.7 m | 1.508 / 1.494 m | mm to m |
| Engine peak output | 155 kW | ~86 kW | ENGINE 117 PS at 5200 rpm, independently cross-checked against torque curve |
| Engine peak torque | No curve | 173 Nm | torque / 10 |
| Ratios | Estimated gear display | 3.78, 2.12, 1.36, 1.03, 0.84 | raw / 1000 |
| Final drive | None | 4.24 | raw / 1000 |
| Shift / rev limit | None | 6500 / 7000 rpm | ENGINE |
| Driven axle | Preset | FWD | DRIVETRAIN |
| Steering lock | 32° | 40° | STEER limit, speed-dependent steering still estimated |
| Drag coefficient | Generic drag force | 0.340 | CHASSIS cd / 1000 |
| Brake front / rear | Generic force | 3300 / 2000 Nm | BRAKE fields interpreted as axle torque |
| Wheel radius | 0.3 m | 0.316 m | inferred 205/55 R16 from TIRESIZE sz031 |
| Flywheel inertia | None | 0.101 kg m² | DRIVETRAIN iflywheel / 1000, assumed |
| Wheel inertia F/R | None | 0.595 / 0.525 kg m² | DRIVETRAIN iwheelF/R / 1000, assumed |

Engine RPM is coupled to wheel speed by the gear and final drive. Calculated wheel force uses the interpolated torque curve, ratio, estimated efficiency and radius. Approximate slipping clutch, shift interruption, rev limiting, coast torque and rotating inertia are included. The automatic shift rule is an independent implementation.

The catalogue GENERIC_CAR Power value differs from ENGINE psvalue. The latter is used because its torque curve yields ~86 kW at 5200 rpm, consistent with 117 metric horsepower. This does not establish the actual delivered power after game-specific modifiers.

### Unconfirmed physical conversions and calibration

The default road compound has raw Mu 150, the dirt compound Mu 120 and the selected tyre force volume gravel value 80. The experiment tries 1.50 on road and 0.96 on dirt/gravel (1.20 × 0.80). The scaling is a hypothesis. The original independent slip curves remain, and the brake grip field 110 is provisionally interpreted as a longitudinal braking cap of 1.10. Real GT6 surface multipliers, slip angle units, load dependence, steering response, tyre slip-ratio solver and brake/ABS logic are still unknown. Snow/wet/water friction remains estimated.

The profile estimates frontal area (2.15 m²), rolling resistance (.014), drivetrain efficiency (.85), shift interruption (.25 s), coast torque (25 Nm) and clutch coupling. The geometry used by the solver is specific to the car. The shared raycast/demo wheels use average track. The raw suspension fields (including springrate 257/248 and ride height 150/150), LSD settings and engine-brake field have not been treated as confirmed SI values. The original suspension, collision and rendering remain in the demo. No differential lock, individual wheel angular dynamics, full vertical suspension, electronic assists, slopes or GT-specific runtime behaviour have been implemented.

## Numerical checks

A double-precision JS translation of the two C# classes was run on a level surface with all four contacts present. No wall, ramp, motion integration in Godot or input filtering was included.

| Metric | Tarmac | Gravel |
| --- | ---: | ---: |
| 0–100 km/h | 10.00 s | 10.83 s |
| Speed after 90 s at full throttle | 186.57 km/h | 186.50 km/h |
| 100–0 km/h (brake after launch) | 37.29 m | 42.62 m |
| 100–0 time | 2.77 s | 3.17 s |

The torque curve yields 86.0 kW at 5200 rpm. Full-throttle shift speeds are about 48, 86, 134 and 177 km/h. Left/right mirrored steering tests produce equal and opposite headings. A real-world 2000 2.0 manual reference lists 10.9 s to 100 and 185 km/h; see [vehicle specifications](https://www.coches.net/fichas_tecnicas/volkswagen/new_beetle/berlina/3-puertas/20_115cv_gasolina/6661/41312919990601/). This is a plausibility check only. No GT6 measured results were available. Numerical precision is reported to help reproduce the checks.

For a direct C# regression run, from the repository root with .NET 8:
```sh
dotnet run --project tests/handling/HandlingCalibration.csproj
```
The test compiles the actual simulation source with a minimal non-Godot state adapter and exercises acceleration, gear shifts, braking and steering symmetry. Neither .NET nor Godot was available in the authoring environment, so this command and the Godot scene still need to be run.

## GT6 comparison

In GT6 use the same stock Beetle, tyre selection and assist settings for every run. Its Data Logger can show replay speed, engine RPM and gear position ([official feature description](https://www.gran-turismo.com/gb/news/00_1446438.html)). Start with a straight full-throttle run and a braking run from 100 km/h. Then measure a constant-radius corner at several entry speeds, lift-off, and steering reversal. Repeat with 3/FWD on the demo. Use the live speed, gear, RPM, slide angle and acceleration displays. Record the exact tyre/assist choice and test conditions. Adjust only the unverified conversion factors/solver parameters until comparisons are meaningful. The original game preset remains an independent candidate. The two presets do not share a powertrain, so comparing them does not isolate the tyre solver alone.
