# Handling comparison

Open the Godot .NET project and run the demo at 60 physics ticks per second. It starts with the original handling. T switches models and restarts at the same spawn. R repeats a run. 1/2/3 select AWD/RWD/FWD and restart. Use W/S for throttle/brake, A/D to steer and Space for the handbrake.

Try both models on the same strip at the same entry speed. Compare braking from a fixed landmark, holding a turn, lifting off mid-turn and applying power on exit. Record speed, slide angle, surface and whether the car recovered with the same input. Repeat in reverse test order.

## Scope

The GT6-inspired experiment is an independent planar model with four tyre contacts, slip curves, load transfer, combined force limits and yaw inertia. It shares the existing terrain, suspension visuals and collision system. No GT6 solver or vehicle data has been imported.

The placeholder in addons/slide_car/TyreSimulation.cs uses 1250 kg, 54% front weight, 155 kW and 62% front braking. Geometry comes from WheelOffset. Only drive split varies across simulation presets (50%, 0%, 100% front). Original presets use their own tuning, so this compares complete setups and cannot isolate the solver alone.

Gear and RPM are estimates. There is no individual wheel spin simulation, gearbox torque calculation or differential model. Manual gear selection has no effect on simulated force. Check power oversteer especially in RWD. For a matched car test, identify the model, trim, tyres and units with the tune and document missing parameters separately.
