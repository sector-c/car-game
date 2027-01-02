# Driver SF boost: PS3 reference and independent implementation

## Verified from the owner's PS3 copy

Inspection of the supplied version-3 SDAT containers yielded readable input definitions and a 4,976,640-byte Lua archive payload (CHNK, big-endian 32-bit Lua 5.1 instructions/floats). The following are facts recovered from those data and instructions, not copied scripts or speculative PC mappings. The source assets and decrypted files are not included in this repository.

| Input/config | Original binding |
|---|---|
| PS3 inputcontrolset3.txt, ability activation | R1 = boost, L1 = ram |

The source distinguishes three modes. This lab intentionally emulates only single-player/story ability charge (it has neither story unlocking, Ram, Shift, multiplayer or split-screen). The ability is unlocked via story progression in the original, not installed on individual cars. In the [director interview](https://primagames.com/news/driver-san-franciscos-mot-1395776), Martin Edmondson explains that it represents Tanner's heightened will in the coma, rather than literal nitrous. The [Ubisoft PS3 manual](https://static2.cdn.ubi.com/manuals/driver/PS3/driver_PS3_controller_manual.pdf) documents a different default stick mapping; the supplied configuration is decisive for preset 3. PC handling [research](https://github.com/xob0t/driversf-forza/blob/master/research/handling.md) provides background for vehicle handling, not an independent confirmation of the PS3 ability implementation.

### Meter values

| Capacity upgrade | Capacity points | Active drain points/sec | Full burst at 60 Hz in our lab |
|---|---:|---:|---:|
| None | 100 | 60 | 1.667 sec |
| I | 120 | 38 | 3.133 sec |
| II | 140 | 32 | 4.350 sec |
| III | 160 | 28 | 5.683 sec |

Separate recharge upgrades multiply passive charge by ×1 (base), ×1.2, ×1.4 or ×1.6. Charge is tiered on **absolute** remaining points: 7/sec below 15; 9/sec from 15 to below 100; 11/sec at 100 or above. A full base refill from zero is approximately 11.59 sec; 160 points refill from zero in approximately 17.04 sec at base recharge or 10.65 sec with the maximum recharge upgrade. These times ignore discrete update rounding.

Single-player has a ten-point minimum on activation, zero one-off charge cost, no passive refill while the ability runs, no extra refill from drift/overtake/oncoming/jump, zero post-ability recharge primer, and 0.5 s minimum interval before activation after release. The continuation check is strictly above zero after integer floor, so it ends below one point. One reset of the held button is required after a completed burst. A normal sustained burst ends by depletion or release; it is not a fixed timed powerup. Story setting qualifications/damage, towing, self-righting, shift and jump restrictions are not modeled in the lab.

Online and split screen are materially different: full online mode uses a duration boost (up to 5 seconds), 51-point threshold and 25-point upfront cost, no per-second hold cost; split-screen uses continuous hold, 10-point start threshold, 0 upfront cost and 32 pts/sec hold drain. Do not use these story bar values as online balancing rules.

### Original native tuning fields vs our interpreted force

Original PS3 Lua exposes boost thrust 1.5, top-speed increment 2.5, attack/decay/release/cooldown 0.05 sec, maximum pressure 1.5, traction tweak 0.2 and camera parameters (distance max 3, sustain 2, FOV max 20). The Lua passes its settings to a native ability controller. Without verified runtime equations these constants' precise physical units and interaction with the handling solver are unknown. Our **explicitly independent** candidate ramps a 1.5× drive-torque multiplier and a 2.5 m/s temporary governor increase, allowing boost to supply throttle while held. No speed teleport, no extra grip or traction code, and no physical claim of a byte-for-byte reproduction. Browser camera demonstrates +2 m follow distance and +20° FOV while pressure builds, visual interpretations of the exposed source settings.

### Source tracing (private original assets not redistributed)

| Lua chunk start in decrypted scripts archive | Origin / evidence |
|---|---|
| 0x32126 | abilitybarrechargeability.lua: multiplier settings |
| 0x324b5 | abilitybarupgradeability.lua: capacity settings |
| 0x3299f | abilityconstants.lua: distinct mode tables, hold/cost/minimum rules |
| 0x3559b | nitroability.lua: native settings and activation/cancellation checks |
| 0x30f337 | controllerinterface.lua: 0.5 s rearm, button release, activation threshold |
| 0x375176 | scoresystemability.lua: per-step consumption, regeneration, clamping and capacity, charge thresholds |
| 0x400889 | zapsettings.lua: tiered single-player recharge |

The input file and archive were materialized from the owner's supplied files, unpacked locally with the open-source [make_npdata](https://github.com/VelocityRa/make_npdata), and bytecode constants and control flow inspected independently. No extraction tool, key, proprietary code or copyrighted game assets are included here.

## Lab implementation and comparisons

- Browser: hold E or standard gamepad R1/RB button; touch BOOST. Choose capacity and recharge upgrades separately. Changing setup resets the run. Boost is exposed in V1 and V2 and not in Sega Rally baseline. The original Carkit roster still uses its existing matched vehicle specs.
- Godot demo: hold E or R1; U cycles size, I cycles recharge. Boost is never exercised implicitly by legacy driving input.
- Numerical tests: node check-boost.mjs validates every capacity, the recharge bands and multipliers, rearm/release, empty and disallowed activation, boost benefit in V1/V2, and no drain without input. Native DriverSfCheck validates the same burst durations/rearm and benefit while preserving all earlier driving and roster regression tests. Physical effects still need retail replay/telemetry calibration.


## Follow-up: native V10 camera
See [Native boost and turn study](DRVSF-NATIVE-BOOST-TURN.md) for the recovered speed/pressure-dependent camera response and turn/drift primitives. Browser V10 includes these findings; the physical boost solver and native Godot implementation are unchanged.


## Follow-up: V11 native reference studies
The physical pressure state machine and final 3D chase assembly now have independent reference implementations and regression tests. See [Native pressure](DRVSF-NATIVE-PRESSURE.md) and [Native orientation](DRVSF-NATIVE-ORIENTATION.md). The live V10 camera and drive-force model have not been changed. Run `node check-native-pressure.mjs` and `node check-native-orientation.mjs` from the browser lab directory.
