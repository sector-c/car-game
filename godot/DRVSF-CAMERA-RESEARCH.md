# Driver: San Francisco — chase camera and boost camera research

**Updated evidence:** see [PS3 native camera recovery](DRVSF-NATIVE-CAMERA.md) for the authenticated native-code trace, recovered lens function and browser V9 comparison. The earlier native unknowns recorded below describe the state before the second pass.

## Evidence and limits

Studied the user's PS3 archive `scriptsluascripts.fchunk.sdat` (4,986,640 bytes; SHA-256 e03c8310166ccae3c0d6e3a89f4968835ccb47dfd4a908f421690d1c2a620d3a). All 304 blocks passed authentication; the 4,976,640-byte payload contained 497 successfully parsed Lua bytecode chunks (505 candidates, eight false-positive or unsuccessful parses). Source paths and line locations below originate from compiled debug metadata. The other supplied file, EBOOT.BIN, is a Sony SCE SELF container, not a readily inspectable ELF; the native camera implementation is not recovered.

The original Ubisoft PS3 controller guide confirms camera switching by Select (default-layout control): https://static2.cdn.ubi.com/manuals/driver/PS3/driver_PS3_controller_manual.pdf

## Ordinary chase camera

The normal driving mode (single-player, multiplayer and split-screen) selects the dynamic vehicle chase behavior. Camera selection also lists DriverEye, Bonnet, Bumper; ThrillCam, FreeCam, DropCam and AerialCam are separately defined. The Lua camera selection registers the *normal* chase in simulation time, binding the user's current vehicle and gamepad (cameraselection.lua lines 75–83). The camera function calls a native Dynamic_Vehicle_Chase behavior with the actual game vehicle, a settings object, and the pad; it then clears the Lua camera callback and requests a Lua update rate of 120. This proves that the settings are fed into native camera behavior, not that rendering or physics actually run at 120 Hz.

Verified settings from visuals/camera/cameras/camera_functions.lua lines 395–419:

| Setting | Value |
|---|---:|
| FovPosCatchUpRate | 0.1 |
| FovNegCatchUpRate | 0.1 |
| TurnCatchUpRate | 0.0328 |
| RollCatchUpRate | 1.0 |
| PeriscopeHeightMultiplier | 0.2 |
| PeriscopeFocusMultiplier | 0.2 |
| PeriscopeFocalHeightChangeRatePos | 0.01 |
| PeriscopeFocalHeightChangeRateNeg | 0.01 |
| PeriscopeEyeHeightChangeRatePos | 0.01 |
| PeriscopeEyeHeightChangeRateNeg | 0.01 |
| PeriscopeTerrainCheckDistance | 32.5 |
| PeriscopeTerrainCheckVehicleOffset | 65 |

This identifies independently tunable turn, roll and FOV responsiveness plus terrain-aware eye and focus height behavior. The names support the interpretation of a camera that eases its rotation rather than hard-attaching to the chassis, and anticipates terrain ahead; exactly how the native code uses those settings remains unknown. Do not interpret them directly as seconds, per-frame lerp factors or meters without native/observational calibration. Neither the baseline distance, baseline FOV, speed-to-FOV curve, yaw relation to chassis/velocity/slip angle, chase collision sweep, nor precise terrain-query math is present in these Lua settings. The -6.7 and 2.4 constants at the start of cameraselection.lua belong to a free-camera matrix setup, not proof of chase geometry. Another helper casts lines to check visibility during scripted zoom scenes; that is not proof of normal chase camera collision handling.

The chase behavior has access to both vehicle state and the gamepad, but the right-stick return, lookback timing and drift tracking algorithm are native unknowns. The separate rear-view-mirror function uses a rear-bumper view, not the ordinary chase behavior.

## Boost (nitro) camera

The gameplay nitro settings table (gamelogic/abilities/data/nitroability.lua lines 30–47) directly exposes:

| Setting | Default |
|---|---:|
| cameraDistanceMax | 3.0 |
| cameraDistanceSustain | 2.0 |
| cameraFovMax | 20.0 |
| cameraShakeScale | 0.05 |
| heatUpTime | -1.0 |
| attackTime | 0.05 |
| decayTime | 0.05 |
| releaseTime | 0.05 |
| coolDownTime | 0.05 |
| pressureMax | 1.5 |

The ability's applySettings function writes the table into native AbilityController nitro configuration (lines 132–137). Separate live-tweaking functions modify each of the four camera settings (lines 191–229). That confirms there are at least three visual components: camera displacement, FOV change and shake. Having separate maximum and sustained offsets suggests an initial kick followed by a lower sustained offset. It is plausible that the distance values represent meters and FOV max an additive 20 degrees (not absolute 20 degrees, since that would narrow), but the Lua table has no unit annotation and the native camera adapter may use a different interpretation. Similarly, the four 0.05 timing values belong to the nitro ability envelope, not a separately documented camera interpolation law. The cooldown there should not be confused with the fuel-bar recharge cooldown.

The gameplay script sends start/stop/cancel requests to native AbilityController; the camera should therefore use actual boost activation, not a raw button. The start function checks ability availability and nonnegative forward speed; the step function checks fuel, shift/zap, self-righting, damage, towed vehicle and jump bounds. It can also stop a duration-boost mode after five seconds.

## Debug nitro variations (NOT confirmed normal retail profiles)

The developer pause menu (configuration/gamepausemenu.lua, lines 2332–2658 and 2664 onward) also contains six named categories, three levels each, explicitly selectable through debug actions. These change native nitro settings. They are not proved to be automatically assigned to cars or normal progression; the default gameplay table above is safer for the first lab.

All eighteen records have decayTime and releaseTime 0.5:

| Debug category | Level | Attack | Cooldown | Max distance | Sustain distance | FOV max | Shake |
|---|---:|---:|---:|---:|---:|---:|---:|
| Civilian | 1 | 1.5 | 6 | 3 | 2 | 20 | .18 |
| Civilian | 2 | 1.3 | .5 | 3 | 2 | 20 | .16 |
| Civilian | 3 | .8 | .5 | 2 | -1 | 25 | .12 |
| Drift | 1 | .8 | 6 | 2.6 | 1.8 | 20 | .14 |
| Drift | 2 | .4 | .5 | 2.2 | 1.4 | 20 | .12 |
| Drift | 3 | .1 | 5 | 1.8 | 1 | 20 | .08 |
| Heavy | 1 | 1.5 | 6 | 3 | 2 | 20 | .18 |
| Heavy | 2 | 1.3 | .5 | 3 | 2 | 20 | .16 |
| Heavy | 3 | .8 | .5 | 2 | -1 | 25 | .12 |
| Muscle | 1 | .9 | 6 | 3 | 2 | 20 | .18 |
| Muscle | 2 | .2 | .5 | 3 | 2 | 20 | .14 |
| Muscle | 3 | .1 | .5 | 2 | 1 | 25 | .08 |
| Off Road | 1 | 1.5 | 6 | 3 | 2 | 20 | .19 |
| Off Road | 2 | 1.3 | .5 | 3 | 2 | 20 | .16 |
| Off Road | 3 | .8 | .5 | 2 | -1 | 25 | .09 |
| Sports | 1 | .8 | .5 | 3 | 2 | 20 | .18 |
| Sports | 2 | .5 | 6 | 3 | 2 | 20 | .14 |
| Sports | 3 | .1 | 5 | 1.5 | .5 | 20 | .08 |

Negative sustain values mean native semantics may include a signed camera offset or a sentinel; do not clamp or assume they are absolute camera distance.

## Independent implementation proposal

1. Keep a persistent camera rig with separately eased yaw, look target, eye position and FOV. Build a vehicle-size-aware anchor from the chassis, estimate a flat forward direction, optionally blend toward the direction of travel with a bounded drift correction, and apply frame-rate independent damped smoothing. Start with independent FOV vs turn responsiveness; calibrate from the game rather than copying a native coefficient into a different update rate.
2. Add a terrain-aware eye/focus controller using a forward sample with approximately the recovered 32.5/65 values as candidate world-space distances, and damp heights separately. Do not hard-lock to pitch; preserve horizon through bumps.
3. Add safety collision sweep between focus anchor and desired eye; shorten camera arm on obstruction and ease back out. This is a practical independent camera feature, not a confirmed original formula.
4. Drive boost effects by the actual ability activation envelope. Camera should pull back initially then settle to the sustained offset, widen FOV, and overlay small band-limited shake. Try candidate +3 m at peak, +2 m sustain, up to +20 degrees FOV and .05 shake magnitude, with an independent time curve. The effect starts during real activation, relaxes on release/empty/cancel, and has no effect when pressing an unavailable boost button.
5. Provide controls for camera type and rear-look, and FOV/offset tuning with explicit horizontal vs vertical degrees. If starting baseline uses Three.js vertical FOV, test the same values separately as horizontal and vertical to avoid over-widening.
6. Measure the reference in one capture (camera fixed to Normal): idle, straight acceleration/coast, boost on/off, hard 90-degree turn, sustained drift, hill crest, reverse, car swap between small and large vehicles. Use frames to compare apparent car pixel width and vanishing-point perspective with viewport FOV; if a runtime camera matrix/FOV dump can be obtained, use it for much cleaner fitting. The chase distance and FOV can then be separated rather than guessed from a single image. No source code assets are included here.

The source-backed findings are strong enough to implement a useful first chase/boost camera approximation. They are not yet sufficient to claim that it reproduces the precise DSF chase solver, speed/FOV response, or boost camera timing.

## Current driving-lab gap

At lab V7 the browser chase uses a fixed 7.8 m rear offset, 3.5 m eye height and a 1.05 m focus height, with one position smoothing factor derived from frame delta. Its base FOV is 65 (Three.js vertical degrees); boost adds up to 2 times the current pressure to the rear offset and up to 20 times pressure to the FOV. It has no distinct maximum/sustain pullback, explicit boost shake, or terrain-aware focal/eye controller. The native Godot test demo has a fixed 6.5 m rear and 2.6 m up offset with a 65-degree FOV. These are our implementation choices, not values recovered from DSF. A future prototype can add a switchable dynamic camera without changing vehicle physics, boost reservoir or steering.

## Implemented — dynamic camera pilot

V8 adds a presentation-only camera in both the browser lab and native Godot demo. The existing physics, steering, gear, collision and boost systems are untouched.

- Dynamic chase uses an independent frame-rate-resistant exponential angular response, gradual focus/eye offsets, camera sizes derived from the actual Carkit models, and a velocity-versus-body heading blend (more body aligned at low speeds, more travel aligned during drift). Reverse maintains body-facing reference rather than flipping the view. Roll is limited to about 2.6° plus the small authored shake.
- The chase uses 60–70° vertical base FOV, with a speed-dependent, smoothed lens choice. These are candidate values, not recovered baseline FOV. The normal ideal eye is approximately 2.97 m high and 7.6 m back for Jammer XT at rest. The boost envelope reads actual meter activation, reaches a 3 m target at 0.05 s, decays toward a 2 m target, widens by up to 20° and applies a deterministic, band-limited 0.05 m-scale shake. Smoothing and release are deliberately independently tuned rather than treating the native parameters as seconds or copied frame coefficients.
- Terrain lookahead samples forward over a speed-scaled 32.5–65 m range and eases separate eye/focus height influences. The lab adapter samples its actual road triangles and explicit barriers; native uses terrain rays and five offset obstruction rays against scene collision. The camera snaps inward on obstruction and gradually extends when the arm is clear. Neither reproduces the unknown native DSF collision algorithm.
- C or controller Select cycles Dynamic chase, Driver eye, Bonnet, Bumper and legacy chase (browser's previous static offsets preserved as comparison). Q or right stick click looks back; horizontal right-stick orbit provides a limited look angle. The driver-eye view has no modeled dashboard/cockpit and hides the player's exterior rather than clipping through it. Bonnet height was adjusted after a rally lamp rack blocked the initial view. The browser checkbox and native J reduce shake independently of FOV/distance.
- The camera requires no player physics changes and does not consume fuel or alter handling. The display reports actual lens FOV and current camera pullback target while driving. All camera and original-model tests passed in JS; standalone C# camera numerical tests match the browser measurements. Godot C# project compiles; physical controller and actual native Godot viewport still require manual verification.

Tests from repository root:
```sh
dotnet run --project tests/camera/DrivingCameraCheck.csproj
dotnet run --project tests/drvsf/DriverSfCheck.csproj
dotnet build godot/SlideCarDemo.csproj
cd web/handling-lab && node check-camera.mjs && node check.mjs && node check-boost.mjs && node check-models.mjs
```

Current limits: no certified source-native camera physics, no full cockpit interior or multiplayer split-screen rig, no archived-game runtime camera matrices, and no camera-specific motion blur/visual effects beyond lens, displacement and shake. Debug boost variants remain research data rather than gameplay options. This is a calibration-ready approximation.
