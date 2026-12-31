# Sega Rally 2 cars compared with the real rally cars

Written Dec 31, 2026.

## The short answer

In a race, each car’s handling follows its real drive layout, but its size and weight barely matter. The race model does not simulate tyres. It keeps a slide angle and a set of handling values for each car, and it stores no mass, wheelbase or track width. The real cars’ dimensions show up only in an older model that the game never runs in a race, and in the graphics.

Where each claim comes from:

- **Repo claim:** a statement in the sector-c/car-game docs. The handling notes are in [handling.md](handling.md). Only the Escort was checked in a live race. The other seven rest on the repo’s emulator comparison.
- **Real spec:** a figure from the source linked in the Sources section.
- **Inference:** my own reading, marked as such.
- Nobody here has the ROM, so none of the repo’s probe scripts were run for this comparison.

## Which model matters

The older physics notes (vehicle-physics, body-integration, wheel-contact, road-and-controls, engine-and-brakes) describe a suspension and tyre model with springs, dampers, gears and a 1000 mass for every car. The newer [handling.md](handling.md) says this belongs to a leftover tuning menu at 0x54000 to 0x5B000. No caller of its start routine was found, and a race still ran normally with endless loops placed at its entry points (repo claim). The model that runs in a race is at 0x39AC8, with 129 values per car at 0xEFBA0 + slot × 0x204 (repo claim).

So the older notes’ single shared setup for every car belongs to the unused model. In the race model, the cars do differ.

## Race model: what differs by car

All values are repo claims from handling.md. Turn and slide-build figures are tarmac / gravel. 0–100 and 0–200 times are model results from idle revs on tarmac.

| Slot | Car | Drive flag | Turn | Build slide | Recovery | Max slide | 0–100 | 0–200 |
| --- | --- | --- | --- | --- | --: | --: | --: | --: |
| 0 | Celica | 4WD | 170 / 81 | 160 / 280 | 50 | 45° | 1.55 s | 8.2 s |
| 1 | Delta | 4WD | 170 / 80 | 190 / 410 | 50 | 45° | 1.70 s | 8.0 s |
| 2 | Impreza | 4WD | 170 / 81 | 160 / 280 | 50 | 45° | 1.55 s | 8.2 s |
| 3 | Stratos | Rear | 180 / 100 | 150 / 300 | 33 | 56° | 1.67 s | 7.8 s |
| 4 | Corolla | 4WD | 170 / 80 | 190 / 410 | 50 | 45° | 1.70 s | 8.0 s |
| 5 | Escort | 4WD | 170 / 80 | 180 / 380 | 50 | 45° | 1.68 s | 8.0 s |
| 6 | Lancer | 4WD | 170 / 80 | 160 / 280 | 51 | 45° | 1.70 s | 8.1 s |
| 7 | Peugeot | Front | 200 / 90 | 50 / 100 | 50 | 30° | 1.57 s | 7.0 s |

Other per-car details from the repo:

- **Top speed** is set per car and per course. On Desert the exported presets give 266 km/h for the Escort, 267 for the Stratos and 275 for the Peugeot. Across courses the player range is 255 to 275 km/h.
- **Handbrake:** throttle weakens the handbrake on every car except the Peugeot. The code ties this to the rear-drive bit of the drive flag.
- **Gearing and revs:** the Stratos and Peugeot have slightly different gear reach and throttle smoothing from the 4WD Escort, for example 4th-gear inertia of 210 for the Stratos and 240 for the Peugeot against 250.
- **Slide floor on gravel:** 11 to 14 degrees for most cars, 3 for the Delta and Corolla.
- **Walls:** the collision test uses four corners 1 m to each side and 1.45 m ahead and behind. The docs give one size and don’t say it changes by car.

## Real cars

The arcade line-up follows Giant Bomb: Escort WRC, Impreza WRC, Corolla WRC, Lancer Evolution V, 306 Maxi and Stratos HF, with the Delta HF Integrale and Celica GT-Four ST205 hidden.

| Car | Wheelbase | Track F / R | Weight | Drive | Engine |
| --- | --: | --- | --: | --- | --- |
| Toyota Celica GT-Four ST205 (Group A) | 2545 mm | 1510 / 1490 mm | 1200 kg | 4WD | 2.0 turbo I4, front transverse |
| Lancia Delta HF Integrale Evoluzione (Group A) | 2480 mm | 1575 / 1565 mm | 1100 kg | 4WD | 2.0 turbo I4, front transverse |
| Subaru Impreza WRC97 | 2520 mm | 1510 / 1510 mm | 1230 kg | 4WD | 2.0 turbo flat-4, front longitudinal |
| Lancia Stratos HF | 2180 mm | 1430 / 1460 mm (road car) | 980 kg road car | Rear | 2.4 V6, mid transverse |
| Toyota Corolla WRC | 2465 mm | 1564 / 1556 mm | 1230 kg | 4WD | 2.0 turbo I4, front transverse |
| Ford Escort WRC | 2550 mm | 1530 / 1530 mm | 1230 kg | 4WD | 2.0 turbo I4, front longitudinal |
| Mitsubishi Lancer Evolution V (rally car) | 2510 mm | 1510 / 1505 mm | 1230 kg | 4WD | 2.0 turbo I4, front transverse |
| Peugeot 306 Maxi | 2580 mm (road 306) | not found | 960 kg | Front | 2.0 non-turbo I4, 280 PS |

Notes on the real figures:

- The Stratos Group 4 rally car page lists track of 1433–1490 mm front and 1457–1570 mm rear depending on wheels, and a dry weight of 790 kg. The 790 kg looks low next to the 980 kg road car, and I didn’t find a second source for it.
- I found no published wheelbase for the 306 Maxi itself. The figure is the road 306’s, and I’m assuming the kit car kept it.

## Side by side

### Drive layout (race model)

Right for all eight. The Stratos is rear drive, the 306 Maxi front drive, and the other six four-wheel drive, both in the game’s drive flags (repo claim) and in reality (real spec).

### Character (race model, my inference)

- **Stratos:** the largest slide angle and the slowest recovery suit a short, light, mid-engined rear-drive car with a reputation for being tail-happy.
- **Peugeot 306 Maxi:** the smallest slides and the weakest slide build-up suit a front-drive car that pulls itself straight. Its handbrake keeps working with the throttle open, which makes physical sense when the driven wheels are at the front.
- **Acceleration order:** the Peugeot (960 kg, about 0.29 hp per kg) is quickest to 200, then the Stratos, then the 1,100–1,230 kg turbo cars at about 0.24 to 0.30 hp per kg. That roughly follows power to weight.
- **The six four-wheel-drive cars** are close to clones: the Celica and Impreza share every listed value, and so do the Delta and Corolla. Real differences such as the Delta’s lower weight or the Impreza’s boxer engine aren’t visible in these values.
- **Absolute numbers** are arcade numbers. 0–100 km/h in about 1.6 s and top speeds of 255–275 km/h are far beyond any of these rally cars. The repo also gives gravity of 16 m/s², about 1.6 times real.

### Wheelbase (unused tuning model)

The repo’s 56-byte record holds an axle distance that doubles to the wheelbase (body-integration.md lists 2.534 m for selector 0, for example). Escort, Lancer and Peugeot reuse the records of slots 0, 2 and 4.

| Slot | Car | Record wheelbase | Real wheelbase | Difference |
| --- | --- | --: | --: | --: |
| 0 | Celica | 2.534 m | 2.545 m | −0.4% |
| 1 | Delta | 2.475 m | 2.480 m | −0.2% |
| 2 | Impreza | 2.555 m | 2.520 m | +1.4% |
| 3 | Stratos | 2.152 m | 2.180 m | −1.3% |
| 4 | Corolla | 2.612 m | 2.465 m | +6.0% |
| 5 | Escort (slot 0 record) | 2.534 m | 2.550 m | −0.6% |
| 6 | Lancer (slot 2 record) | 2.555 m | 2.510 m | +1.8% |
| 7 | Peugeot (slot 4 record) | 2.612 m | 2.580 m | +1.2% |

Seven of eight are within 2%. The Corolla is the outlier, and its record fits the 306’s 2.58 m better (inference). The record set looks like five shapes shared out among eight cars rather than one per car.

### Width (unused model and graphics)

- The unused record’s half-width of 0.84 to 0.87 doubles to 1.68–1.74 m. The real tracks are 1.43 to 1.58 m, so these are too wide for track. They sit close to the real cars’ body widths of 1.69 to 1.84 m, so they look like the outer edge of the car (inference).
- The graphics record places the Celica’s visual wheels at ±0.74, a 1.48 m track, against the real Celica’s 1.51 / 1.49 m (repo claim plus real spec). The graphics notes also say the Stratos uses different spacing front and rear, as the real car does.

### Wheel size (unused model)

The third value, read as rolling radius, gives diameters of 0.56 m (Stratos) to 0.625 m (Celica, Impreza). That is in the range of 15-inch rally tyres: the Stratos rally sizes listed come to about 0.59 to 0.61 m. This is a rough check only (inference).

### Weight

No weight in the race model. The unused model gives every car 1000. Real weights run from 960 kg (306 Maxi) to 1,230 kg (the WRC cars).

## Are the car names right?

The names come from a table at 0xF23EC. The [graphics notes](graphics.md) say the names match the silhouettes and the car names painted on each model’s livery (repo claim). The drive flags also line up with the names: rear drive in the Stratos slot and front drive in the Peugeot slot. The wheelbases in slots 0 to 3 fit their names. The mapping looks right (inference), with the Corolla’s shared record as the one oddity.

## What wasn’t checked

- Only the Escort was seen in a live race. Manual gears, the handbrake and several surfaces rest on the emulator comparison.
- The full per-course top-speed table for every car isn’t published in the docs, only ranges and three Desert values.
- The 306 Maxi wheelbase is the road car’s, and its track wasn’t found.
- The Stratos rally car’s weight wasn’t confirmed by a second source.

## Sources

- Repo: https://github.com/sector-c/car-game
- Celica GT-Four ST205: https://juwra.com/toyota_celica_st205.html
- Delta HF Integrale Evoluzione Group A: https://www.ultimatecarpage.com/spec/7317/Lancia-Delta-HF-Integrale-Evoluzione-Group-A.html
- Impreza WRC97: https://juwra.com/subaru_impreza_wrc97.html
- Stratos HF Stradale: https://www.ultimatecarpage.com/spec/246/Lancia-Stratos-HF-Stradale.html
- Stratos HF Group 4: https://rallycars.com/cars/lancia-stratos-2/my-lancia-stratos-hf-group-4/myspecs
- Corolla WRC: https://juwra.com/toyota_corolla_wrc.html and https://en.wikipedia.org/wiki/Toyota_Corolla_WRC
- Escort WRC: https://juwra.com/ford_escort_wrc.html and https://en.wikipedia.org/wiki/Ford_Escort_WRC
- Lancer Evolution V: https://juwra.com/mitsubishi_lancer_evo5.html
- 306 Maxi: https://more-cars.net/peugeot-306-maxi__917438 and https://ralidamadeira.com/2023/en/news/rvm-legends-peugeot-306-maxi
- Peugeot 306 road car: https://en.wikipedia.org/wiki/Peugeot_306
- Sega Rally 2 car list: https://giantbomb.com/wiki/Games/Sega_Rally_2
