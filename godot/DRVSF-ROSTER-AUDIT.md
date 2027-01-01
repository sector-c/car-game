# Original-car handling roster — revision 5

The original car designs and their wheel geometry remain unchanged. Previous names are recorded in tools/carkit/vehicle-identities.json. This revision corrects selection of donors and uses generated configurations where the original inspiration is absent from Driver: San Francisco (DSF). It is an independent arcade candidate, not a recreation of the native equations.

## Evidence and decision

The owner clarified that Kestrel RS references the Sega Rally 2 Ford Escort, and Vantir S4 references its Lancia. The original carkit model has the Escort's nearly identical wheelbase and a front-engined hatch layout. Vantir's mid-engined wedge and short wheelbase identify the **Stratos HF**, not the front-engined Delta HF Integrale; the S4 name is fictional. Revision 6 uses the owner-approved fictional manufacturer/model names. Stable internal keys remain unchanged; identity-only lettering updates do not change model geometry or handling.

Re-examined the user's PS3 vehicle spool, authenticated all 29,236 blocks, and joined 150 valid base-vehicle handling records to the game's internal IDs. Cross-checked year and drive names against the original vehicleStats scripts; notably, ID 146 is the 1968 Camaro SS, not the 1986 Z28 (159) or 2010 SS (158). The retail archive lacks Escort WRC, Mercedes 190E, Nissan R30, Honda NSX and Toyota models. No original archives, compiled files or raw full dataset are included in the repo.

| Original model | Intended inspiration | Selected DSF basis | Treatment | Drive |
|---|---|---|---|---|
| Okombi Bubbli | VW New Beetle | 258 New Beetle Convertible (2009) | Existing close donor | FWD |
| Confidential Coyote | Corvette C2 | 161 Corvette (1960) | Existing period C1 analogue, not exact C2 | RWD |
| Moorlin-Boyd 170F Evo. 3 | 190E homologation saloon | 159 Camaro Z28 (1986) | Generated W201 Evo II-like profile; no 190E; corrects AWD | RWD |
| Fuslio Arratio | Countach LP400 | 210 Countach LP400S (1980) | Existing close donor | RWD |
| Ichini Sorako R33 | Skyline R30 turbo | 227 370Z (2009) | Generated older/lighter turbo RWD profile; R33 GT-R (229) rejected as AWD | RWD |
| Motogi Shellac | Celica 1600GT TA22 | 129 Alfa Romeo Spider Duetto (1966) | Generated light vintage coupe | RWD |
| Oso Motor Co. Jammer XT | Escort WRC (Sega Rally 2) | 195 Ford RS200 (1985); 142 Audi Sport Quattro comparison | Generated 1,230 kg 6-speed front-engine AWD rally car; corrects FWD | AWD |
| Confidential Bullit | late-1960s Camaro | 146 Camaro SS (1968) | Replaces 191 Mustang donor with exact period/make family | RWD |
| Hontou VXT | Honda NSX NA1 | 213 Jalpa (1986) | Generated 1,350 kg high-revving mid-engine car | RWD |
| Motogi Tabi | Toyota HiAce diesel van | 259 VW Camper (1965) | Generated cab-over diesel with front-biased mass, heavier and more torquey | RWD |
| Laconica Latudis | Lancia Stratos HF (Sega Rally 2) | 217 Stratos (1974) | Existing direct road-car donor; optional rally setup later | RWD |

For absent cars, the profile generator uses the DSF-style empirical strength fit, actual model dimensions, donor spring/damper and tyre character per mass, and estimated body inertia, front balance, and reference gearing. Published specifications and explicitly marked approximate design choices are in [the input specs](../tools/drvsf/roster-derived-specs.json). The [selected independent anchor profiles](../tools/drvsf/roster-derived-anchors.json) are saved to allow reproduction without the original archive; no raw record dump. The van has a deliberate diesel torque curve override.

Kestrel's Ford RS200 anchor is a mid-engine Group B car (a different layout and period), so its profile uses the Escort-specific front weight, six speed options from FIA's 1997 homologation, and our model's exact geometry instead of copying the RS200. 35% front torque is an authored constant (both DSF AWD anchors use 20%; the actual Escort's variable differential is not implemented). The 200 km/h indicated-speed target and final drive are stage-gear design choices. Native DSF speed units and actual racing-car differential behavior remain provisional. The generator uses the documented nonlinear DSF display pacing mapping while the lab still reports world speed.

## Primary references

- Escort: [FIA homologation A-5466](https://historicdb.fia.com/sites/default/files/car_attachment/1731517201/homologation_form_number_5466_group_a.pdf#page=147) and our [SR2 car comparison](../docs/srally2/real-car-comparison.md).
- Dachs: [Mercedes-Benz Evolution II](https://media.mercedes-benz.com/en/article/4e61dcd8-fd75-47ca-830c-056734a165c2).
- Hakuba: [Nissan heritage DR30](https://www.nissan-global.com/EN/HERITAGE_COLLECTION/skyline_2000_Turbo_RS_Intercooler.html).
- Suzaku: [Honda 1990 NSX launch/specifications](https://global.honda/jp/news/1990/4900913.html).
- Hibari: [Toyota Celica 1970 lineage](https://www.toyota-global.com/company/history_of_toyota/75years/vehicle_lineage/car/id60009901/index.html).
- Tabi: [Toyota 1KD engine](https://toyota.jp/sc_files/media/images/carlineup/hiace/005_b_013/spec/spec/commuter/image/spec_commuter_wagon.pdf) and [RegiusAce van specifications](https://toyota.jp/sc_files/media/images/carlineup/regiusace/002_b_013/spec/spec/image/spec_van.pdf).

## Verification

All eleven C# and browser profiles accelerate and stop. After ten seconds of unboosted full throttle on dry flat ground, the candidate reaches:

| Model | Actual world speed (km/h) |
|---|---:|
| Bubbli | 100.3 |
| Coyote | 119.5 |
| 170F Evo. 3 | 122.6 |
| Arratio | 152.1 |
| Hakuba | 118.4 |
| Shellac | 108.8 |
| Kestrel | 145.0 |
| Bullit | 113.7 |
| VXT | 137.2 |
| Tabi | 77.1 |
| Vantir | 124.7 |

These are repeatable candidate test numbers, not original-game measured performance. JS and C# agree within 0.3 km/h. The three original baseline DSF physics and drift recovery checks, boost meter settings and all eleven model wheel and texture checks also pass. This does not validate exact retail force equations or gamepad hardware.

Run the existing JS and C# test commands and `python tools/drvsf/verify_roster_fit.py` from the repo root. The old [V2 handling notes](DRVSF-STEERING-RIDE.md) document the initial donor selection before this correction.
