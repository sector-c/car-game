# Driver San Francisco: native collision damage and ram observations

Research of the user-provided PS3 executable and compiled Lua script archive. Executable SHA-256: `9c6d72af64ae67dfa0d09657c5dee669ceb17aa7ee215b914e1bd544187a5050`. The addresses below are virtual addresses of this executable only. The equations are independently expressed mathematical summaries, not extracted game code. No runtime telemetry or collision playback was conducted.

## Two distinct collision layers

Ordinary collision response cannot be inferred from the damage settings alone. The game receives collision-event information from the physics layer; it then calculates gameplay damage using an impulse-based impact measure, contact zones and effective mass. This damage pathway does not return an impulse to apply to the rigid body.

### Verified script settings

The normal vehicle manager script (`vehiclemanagercore.lua`, lines 26–32) sets front/back/side damage scales to 3.5/4.9/4.0, mass equalizer 4000, overall damage scale 0.025, and linear/quadratic threshold 1.9. The native Lua binding documentation describes those settings as DAMAGE values; none represents restitution, friction, or actual acceleration.

| Setting | Normal script value | Binding |
|---|---:|---|
| front/back/side damage scales | 3.5 / 4.9 / 4.0 | 0x23F130 |
| collision mass equalizer | 4000 | 0x23F240 |
| damage linear-quadratic transition | 1.9 | 0x23F2E8 |
| overall damage | 0.025 | 0x23F388 |
| post-collision damper strength | 1 (default) | 0x23DB70 |

Binding for the mass equalizer and runtime constructor use fallback 6931.7021484375, despite documentation describing 4000 as default; normal Lua initialization explicitly overrides this to 4000. Native top impact damage factor is 0.3, distinct from front/back/side. Physical damper getter/setter chain is at 0x55CC14/24/34 (a separate investigation).

## Contact record formation and damage calculation

For ordinary finite-mass bodies, excluding secondary towing/trailer contributions:

- At 0x5B0A70 the routine gets actual mass via 0x639C20 (physics inverse-mass accessor). It gets the other body's mass at 0x5B0CAC. Both effective masses can include projected secondary-body contributions; this extension is not needed for the basic two-car case.
- The contact staging function is 0x5B08A0, called at 0x5B1254. It receives an input vector, supplied by the collision notification at 0x5B116C–0x5B11D8, multiplied by the event scalar at event+0x184 when its flag at event+0x190 is set.
- At 0x5B0DC4–0x5B0E0C the effective mass is limited and another dimensionless factor stored in the event record.

Let `m` be self mass, `o` other mass, `E=4000`.

```
adjustedSelf = min(m, min(m,o) + E)
ratio = o / adjustedSelf
massFactor = ratio if ratio < 1 and adjustedSelf > 2000 else 1
```

The factor is initialized to 1 at record+0x390 and changed only in the indicated case; it is not a symmetric mass replacement for the contact solver. For world-only contacts without a recognized other vehicle the equalizer does not apply.

- 0x5B0E10–0x5B0F38 divides the input contact vector by adjustedSelf and calculates its magnitude; stores unit direction in XYZ and magnitude in W at event record+0x20. Impulse interpretation is supported by mass normalization and collision-event caller; exact original scalar units have not been runtime measured.
- 0x5A1610 evaluates the event (direct callers at 0x4C3BF4, 0x5A2A98). 0x5A178C–0x5A1860 consumes this packed vector, reading its W magnitude. At 0x5A1880 it calls the zone helper 0x5A0A18, with local-space contact information. The zone helper includes top/face classification, not merely relative car headings.
- Primary linear/quadratic curve: 0x5A20CC–0x5A2104. Literal conversion factor = 0.0745679959654808 at 0x5A15C4.

```
x = 0.0745679959654808 * |contactVector| / adjustedSelf
baseDamage = 0.025 * (x if x<=1.9 else x*x/1.9)
```

There is a distinct gated branch at 0x5A2088–0x5A20AC using `0.05*x^1.5` (native constructor coefficient). Branch flags and collision-class gates are not fully identified, so do not apply the first curve indiscriminately to every event. Both gates use a native threshold parameter at +0x888C.

0x5A2108–0x5A2140 multiplies the curve result by contact-zone factor and further contextual modifiers before a damage accounting routine (0x5A0470). Other direction/actor-specific and prior-damage factors remain unlabelled; this is not yet the complete damage system. There is evidence of separate same-direction side-contact treatment. The result is then consumed by damage accumulation logic at 0x5A01A0, with thresholds and caps. Damage settings must not be used as physical force multipliers.

## Separate ram ability

This is relevant to intentional offensive contact, not ordinary driving collisions. Source tuning in `ramability.lua` lines 34–49:

- six rams per full ability bar; point degradation 10; minimum charge zero; maximum charge 1.5 seconds;
- extra speed 30 (native authored units, not yet established); active time 0.4 seconds; speed coefficient 0.5; charge acceleration 0.25;
- damage dealt scale 1.2; shake 0.02, zoom-out max 2; stability damping 0.1; minimum speed 5; allowed hop distance 5, parachute time 2.5.

Native ram states (0x3E8030, 0x3EA74C): idle 0; charging 1; active 2; recovery 3. Charge cap = max charge seconds *120 ticks, and active duration is ramTime*120 times min(elapsed charge ticks/cap,1). At full charge active state lasts 48 ticks (0.4s), at half charge 24 (0.2s). An extremely short charge is cancelled. 0x3E85B8/0x3E85DC sets separate self-damage and target-damage fields through vehicle setters 0x55D878 and 0x55CC48; 0x3E7F28 restores previous values. Self damageScale is initialized to 0 in constructor 0x3BE498, whereas Lua explicitly sets target damageScale=1.2 and does not override self scale in normal configuration.

Active ram state adds a forward contribution based on charge progress and extraSpeed (0x3E8EF4–0x3E8F28, applied to update input+0x40 at 0x3E9294). Exact unit of the per-update factor at input+0x84 is still unknown, so treating 30 as a direct 30 m/s change would be unjustified. Recovery has its own stability and time conditions. Native event handling region 0x3E969C accepts the actors, invokes additional processing and sets a contact flag; precise relation to the end of active ram is not yet established. Lua callback accepts rammed target, local player ID and state, and updates ability/recharge state.

## Independent implementation recommendation

When improving the ordinary collision feel, start with physical contact impulses resolved at contact points with actual mass and inertia, separation without artificial velocity doubling, and the independently recovered postcollision stability/damper behavior. Preserve linear and angular response; do not add the front/back/side damage scales to physical impulse. Build the damage/event layer separately, feeding it the contact impulse magnitude rather than the closing velocity alone. For further validation compare low-speed glancing contact, head-on two-car collisions, stationary heavy/light contact, side swipes and wall brushes; compare post-contact velocity and yaw separately from damage. The damage curve above is a verified subformula, not the entire retail collision response.

