# Driver-inspired handling, V2: steering, recovery, and vehicle families

**Roster update:** see [revision 5](DRVSF-ROSTER-AUDIT.md) for the corrected model assignments and generated profiles. The original donor table below is historical.

## What we recovered

The owner-supplied PS3 spool was authenticated across all 29,236 encrypted blocks. The vehicle handling payload yielded 150 valid base records. The original names were associated through its VSCT table (mixed endian; version little-endian, count and model IDs big-endian). All parameter interpretations below come from the independently reverse-engineered **PC 1.04** runtime, not a disassembly of the PS3 executable. See [handling study](https://github.com/xob0t/driversf-forza/blob/master/research/handling.md). Omitted PS3 fields use a documented PC default only where needed; this is a hypothesis until PS3 code is studied.

The original game does not simply lock the vehicle to a scripted drift. The evidence identifies multiple steering response parameters and load-sensitive tyre forces. The steering target trades between direct steering lock and a speed-dependent, tyre-dependent input/slide term; the maximum rate of wheel steering also changes with slip. The reported high-speed limit is often only about 9–11 degrees even though the low-speed lock is around 40 degrees. A separate group adjusts front/rear force balance and stability. Among the recovered references, the muscle car, Beetle, and GT-R have countersteering gains of 0.4, 0.6, 0.6; ordinary steering rates of 3, 3, 2.5; fade speeds of 20, 25, 25 m/s; and rebound damping factors of 2.5, 2.5, 3.0. Consequently, these vehicles have distinct steering, load and slide behavior even if their speed is identical.

| Area | Source evidence | V2 independent implementation |
|---|---|---|
| Steering | Slot 298 low-speed lock; 379–391/470 blend steering, tyre grip/stiffness and slip. | Direction-dependent blended target; speed fades lock, slip restores authority, rate changes between ordinary and sliding. |
| Stability and recovery | 344–354 and other slots influence axle force balance, speed, slip, yaw. Exact combined logic not fully decoded. | Rate-limited axle balance and bounded yaw/slip feedback. Handbrake releases some high-speed attenuation and rear tyre lateral authority. Optional assist; authored—not the native force equation. |
| Tyres | 376–378 are slip-speed friction falloff, 529–531 special handbrake falloff. | Slip-speed friction law plus combined-force cap. Handbrake falloff uses selected source values. |
| Suspension | 1/2/3/4, 505–508 spring/damper/travel/progression/rebound. PC accumulation units imply force scale of 25 N. | Four ground height samples; progressive spring, 5× bump slope, compression/rebound damping, integrated heave/pitch/roll with donor inertia. Loads feed wheel force caps. The damping conversion and exact axle assignments remain provisional. |
| Chassis motion | PC runtime gravity magnitude 17 m/s². | V2 vertical gravity and tyre load both use this magnitude, not the V1 visual-only spring motion. |

V2 is independent and is not the recovered DSF simulation. It still has planar movement and approximate contacts, no unsprung-mass/wheel hop solver, full 3D road-normal tyre forces, differential/clutch reconstruction, calibrated friction on all surfaces, or exact native alignment equations. The source lower compression/droop slot is recorded but not used as a forced contact clamp. We avoid replacing the earlier V1 model: T cycles V2 / V1 / SR2. The browser and Godot demo use the same equations and database, not an exact Godot export. Manual assist toggle remains available.

## Match the Carkit roster to reference cars

The actual Carkit model definitions provide dimensions and wheel geometry; generated visual GLBs are not stored on this branch. These are **proposed handling donors**, not assertions that our original designs represent those licensed cars. Our own wheelbase, track and wheel radius are retained. Donor mass, engine, steering, grip, gear data, sprung-body parameters and representative chassis inertias inform the profile; the effective torque scale and CG remain independent calibration choices. When the archive leaves a scalar absent, use the PC-reported default, not zero. Some classes (vintage Japanese cars, vans, old saloons) lack an exact counterpart, so choose an approximate analogue of the same role and intended drivetrain. The Dachs and Kestrel drivetrain assignments should be reviewed before finalizing the fictional vehicle specifications.

| Our model | DSF donor | Drive | Mass kg (reference) | Our wheelbase m | Reason |
|---|---|---|---:|---:|---|
| Bubbi | VW New Beetle Convertible (2009) (ID 258) | FWD | 1500 | 2.51 | rounded compact, FWD |
| Coyote | Chevrolet Corvette (1960) (ID 161) | RWD | 1450 | 2.49 | period American sports coupe, RWD |
| Dachs | Audi Sport Quattro S1 (1985) (ID 142) | AWD | 1120 | 2.62 | period German homologation/rally AWD; shorter donor wheelbase |
| Falcata | Lamborghini Countach LP400S (1980) (ID 210) | RWD | 1300 | 2.42 | wide mid-engine wedge, RWD |
| Hakuba RS-T | Nissan 370Z (2009) (ID 227) | RWD | 1500 | 2.59 | Japanese front-engine RWD sports coupe; newer than our turbo coupe |
| Hibari | Alfa Romeo Spider Duetto (1966) (ID 129) | RWD | 1000 | 2.43 | light vintage front-engine RWD sports car; not a Japanese hardtop |
| Kestrel RS | VW Scirocco rally (2010) (ID 275) | FWD | 1400 | 2.54 | three-door rally hatch FWD; newer era |
| Pronghorn | Ford Mustang Fastback GT390 (1968) (ID 191) | RWD | 1800 | 2.73 | period American pony car, RWD |
| Suzaku | Lamborghini Jalpa (1986) (ID 213) | RWD | 1550 | 2.53 | mid-engine RWD sports coupe; era/proportions approximate |
| Tabi | VW Camper (1965) (ID 259) | RWD | 1450 | 2.54 | compact flat-nose rear-drive van; provisional |
| Vantir S4 | Lancia Stratos (1974) (ID 217) | RWD | 980 | 2.28 | short mid-engine rally wedge, RWD |

Use N/B in the native lab to cycle this roster; the browser has a model selector. These currently test the matched physical profiles through placeholder bodies. The existing licensed-game assets are not included and the regular race is unchanged. Later, the actual generated Carkit GLB can be attached and the profile selected by its stable model key through DriverSfRoster.Get(key).

## New vehicles without a donor

The independent [PC/Forza paired study](https://github.com/xob0t/driversf-forza/blob/master/research/handling.md) reports held-out tests over 48 paired cars and fleet-wide weight effects. Its strongest general conclusion is to keep real vehicle dimensions, mass and gearing, but fit the **arcade** parameters to the game instead of naïvely entering real-world values everywhere.

We use a reusable original profile generator, not an archive writer:

1. Input actual mass, dimensions, wheelbase, track, radius, front weight and drive split, torque, power, idle/redline, gear ratios, final drive, and top speed. Include a measured torque curve, steering lock, shift time, CG height and CdA if known. Record the actual manufacturer/technical sources alongside each spec.
2. Pick a compatible handling anchor of the same drive class explicitly, or select the nearest by mass, wheelbase, wheel radius and power proxy. For a new 1990s turbo sports coupe, choose the closest genuinely similar donor; do not use a supercar merely because horsepower matches.
3. Derive body inertias from a box estimate and empirically reported DSF multipliers (pitch 2.30, yaw 2.36, roll 2.70); use actual dimensions. Model mass remains the real input. The apparent rotational heaviness is intentional.
4. Use the reported game-strength fit, about exp(3.2354) × peak Nm^0.1211 × peak kW^0.4497. The result is a **game parameter, not physical Nm**. Keep the anchor's original candidate torque calibration. If a real torque curve is available, estimate normalized idle, peak location and redline knots within the documented fleet ranges.
5. Normalize forward gears relative to the gear nearest 1:1 and use the real final drive. Optional DSF pace converts real indicated top speed and each gear's indicated redline speed to actual world speed using the documented nonlinear display mapping. The lab shows real world speed; this choice is explicit rather than secretly inflating the dial.
6. Keep similar tyre stiffness and spring/damper force-per-mass from the anchor, scale to the new vehicle mass, and set a similar grip-per-kg. The fleet centers around 0.65 grip units/kg, but variation is deliberate. Derive balance and axle spring scale from the reported front-weight regressions, clamping the *arcade regression input* to 0.42–0.58 while retaining actual front weight in rigid-body calculations.
7. Calibrate with launches, braking, turning circle, steering step, handbrake flick, neutral recovery, reverse, split grip, ramp landing and bumps. Report actual results and compare reference recordings before declaring a match.

The published research's coefficient values and source-specific interpretations are evidence for the design; our generator is a new implementation of these relationships, plus independently chosen handling anchors and constraints. Springs, actual tire force curves, dynamic differential, clutch and damping calibration still require tuning. The generator creates the candidate's JSON schema and is not a tool that writes original-game data.

Run from the repository root:
```sh
python tools/drvsf/profile_generator.py tools/drvsf/example-spec.json /tmp/example-profile.json
dotnet run --project tests/drvsf/DriverSfCheck.csproj -- /tmp/example-profile.json
```

The example is a hypothetical original 1,250 kg sport coupe, not a sourced commercial-car spec. It is generated using the Hakuba anchor. To integrate another car, deserialize the generated JSON into DriverSfSpec, associate its model key, and add it to both runtime and browser profile catalogs after the benchmark passes.

## Verification

V1 regression tests remain intact. V2 numerical checks cover static load conservation, acceleration-induced pitch, outside-wheel load transfer, front-left bump, landing from 0.7m above the ground, full stop and drift recovery. At a matched 72 km/h entry speed, the three reference cars turn approximately 20–21 degrees during a 0.6s handbrake flick, and 72–78 degrees by the subsequent 0.6s of steering. They return to under 0.25 radians of slip after the prescribed countersteer and recovery. This is a candidate test protocol, **not directly comparable to the retail game's different flick protocol**. Browser/C# results agree within 1 degree for the checked rotation and 0.2 km/h for acceleration. All eleven Carkit matched profiles accelerate and stop. Both V1 and V2 passed native Godot scene tests on representative FWD/RWD/AWD models. The initial rendered browser test lab and existing race mode remain separate from any actual-life telemetry.
