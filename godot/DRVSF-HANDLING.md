# Driver: San Francisco handling experiment

**Status:** Evidence gathering and design of a third independent handling candidate. No Driver executable or extracted assets are included. This is not yet a playable DSF implementation.

The original Sega Rally 2-inspired handling and [GT6 experiment](https://github.com/sector-c/car-game/tree/experiment/gt6-handling) are separate comparison points. The Driver experiment starts from main rather than modifying either comparison implementation. The goal is vehicle behavior that is physically grounded but responsive and cinematic, particularly on streets, not automatic reproduction of commercial-game code.

## Source inventory

The owner's screenshot shows a USA PS3 release with a media folder beneath PS3_GAME/USRDIR, including SDAT-wrapped chunks and input control sets. The image shows only part of the folder. Inventory PS3_GAME/USRDIR before requesting large assets. The following PC file names are verified through independent research, not assumed identical on PS3.

| Input | Purpose | Priority |
| --- | --- | --- |
| dngvehicles.sp (or platform-specific equivalent / wrapped archive) | Vehicle spool containing VO3D handling records, UPVH hierarchy, model/spool identifiers. | First |
| Vehicles/Configs/vehicNNN.VO3, if present | Alternate PC handling input; verify console layout before interpreting. | First, if present |
| ScriptsLuaScripts.fchunk or corresponding SDAT | Vehicle metadata, gameplay controls, assist/ability scripts; not a substitute for actual handling. | First |
| inputcontrolset*.txt or corresponding SDAT | Pad and steering input profiles. | First |
| EBOOT.BIN and applicable title-update executable | Native PS3 code for parameter defaults, solver behavior and platform-specific interpretation. | Only if needed |
| Other physics/config or vehicle archives identified by inventory | Surface classification, scene presets, gameplay overrides. | After inspection |

To list candidate files from the media folder in Windows PowerShell:

```powershell
Get-ChildItem .. -Recurse -File |
  Select-Object FullName,Length |
  Export-Csv "$env:USERPROFILE\Desktop\DSF-files.csv" -NoTypeInformation
```

The CSV is an inventory only. Request the smallest relevant files, or extract only the required metadata locally if the archive is too large. Keep original proprietary files and raw extracted records outside the public car-game repository.

## Confirmed PS3 intake inventory

The USA disc inventory supplied by the owner confirms these paths relative to PS3_GAME/USRDIR. No loose VO3 files were present in that inventory.

| File | Bytes |
| --- | ---: |
| install/dngvehicles.sp.sdat | 479930256 |
| media/scriptsluascripts.fchunk.sdat | 4986640 |
| media/inputcontrolset1.txt.sdat | 11504 |
| media/inputcontrolset2.txt.sdat | 11520 |
| media/inputcontrolset3.txt.sdat | 11520 |
| EBOOT.BIN | 7205696 |
| media/dfengine.sprx | 1166016 |

The SDAT wrapper must be handled before examining the underlying Reflections chunk layout. The native files are requested for default-parameter/implementation research only; test whether the main executable or native module contains relevant code rather than assuming either one does. The combined package fits within the current desktop upload limit. Keep it private and outside the public repository.

## Existing research

An unusually detailed recent independent study, [driversf-forza research/handling.md](https://github.com/xob0t/driversf-forza/blob/master/research/handling.md), documents analysis of the **PC 1.04** executable and vehicle spool, including per-parameter evidence, native handling experiments and held-out measurements.

[Vehicle spool structure](https://github.com/xob0t/driversf-forza/blob/master/research/dngvehicles.md) identifies a Reflections CHNK archive. Its PC version contains 150 base vehicles with multiple rendering variants. Base vehicles have VO3D handling overrides and UPVH hierarchy data. VO3D is sparse; omitted parameter IDs do not mean zero. The study reports 607 possible slots, including unused slots, and a native executable initialization of defaults. Investigate how console data stores byte order, chunk headers, overrides, types and references before applying PC interpretations. [Vehicle stats audit](https://github.com/xob0t/driversf-forza/blob/master/research/vehiclestats-meta.md) distinguishes actual physics from display/garage metadata.

The PC research reports separate longitudinal and lateral tyre response, wheel load/grip behavior, spring/damper/travel parameters, engine and driveline inertia, clutch, authored steering responses, slip-dependent stabilization and vehicle-specific speed controls. It reports a gravity magnitude of about 17 m/s² and a nonlinear displayed-speed mapping. These are independently reported PC findings, not yet verified PS3 values. They suggest why DSF cars feel planted and energetic without behaving like a pure simulator. Do not modify global gravity or inflate speed readings in the new model merely because the reference does; expose these as separate hypotheses for testing.

Tools for format inspection: [Fireboyd78/driver-tools](https://github.com/Fireboyd78/driver-tools), [DriverNGToolkit](https://github.com/ReHamster/DriverNGToolkit). Verify their platform/format compatibility; PC executable offsets are not PS3 addresses. Use the documentation as reference, not a reason to transplant game code.

## Proposed independent experiment

1. Recover a small, diverse set of stock parameter records (ordinary FWD car, RWD muscle car, sports car, AWD, and a heavy van or SUV) and inspect units/defaults and wheel geometry. Preserve provenance and uncertainty.
2. Implement a distinct original third candidate within the existing C# test harness, with physical four-corner contact, measured vehicle mass and inertia, powered/driven wheel response, meaningful load transfer and tire forces. Keep the Sega Rally model available.
3. Add switchable cinematic assist layers separately from physical forces: input response, speed-dependent steering, slip/yaw stabilization, controllable handbrake rotation, and optional stronger landing/stability behavior. Test the effect of each one, rather than silently mixing artificial effects into all cars. Do not assume stock racing-game balance is the desired result.
4. Use real physical speed for the solver and telemetry; any presentation-only speed mapping must be isolated, visible and optional. Separate input from control intervention and expose both in telemetry.
5. Test acceleration, braking, steering step response, weight transfer, sustained drift/recovery, kerbs, uneven ground and jumps with matched vehicle/control/track configurations. Compare against the GT6 experiment and original handling. Also test partial ground contact, traction changes, low-speed maneuvering and different vehicle layouts. No claims of reference matching without measurements.
6. Use a small native DSF playtest or reference telemetry only for final feel validation if needed. Decide which features to keep based on player experience, not on fidelity alone.

## Scope boundary

This branch is a research intake checkpoint. No production handling is changed here yet. A validated source inventory and parameter extraction are the next milestone; none of the raw game files should be committed to this public repo. Do not overwrite main or the GT6 branch.
