# Car makers

The game's cars come from twelve invented makers. Each one stands in for a real maker: the first six for those whose cars ran in Sega Rally 2, the last six for makers of road cars we wanted to cover. Each wordmark is set in an open-source font chosen to match the lettering style of that maker's wordmark from the car's era. Only the style is borrowed: never draw a real maker's name, logo or emblem on a car, and don't copy its badge.

| Maker | Stands in for | Wordmark font | Font file |
|---|---|---|---|
| Motogi | Toyota | Archivo Expanded SemiBold | `archivo/ArchivoExpanded-SemiBold.ttf` |
| Laconica | Lancia | Michroma | `michroma/Michroma-Regular.ttf` |
| Seikaru | Subaru | Saira Expanded Bold | `saira/SairaExpanded-Bold.ttf` |
| Oso Motor Co. | Ford | Damion | `damion/Damion-Regular.ttf` |
| Sankei | Mitsubishi | Rubik Bold | `rubik/Rubik-Bold.ttf` |
| Raymac | Peugeot | Oxanium Bold | `oxanium/Oxanium-Bold.ttf` |
| Fuslio | Lamborghini | Goldman Bold | `goldman/Goldman-Bold.ttf` |
| Hontou | Honda | Hepta Slab ExtraBold | `heptaslab/HeptaSlab-ExtraBold.ttf` |
| Ichini | Nissan | Encode Sans Expanded ExtraBold | `encodesansexpanded/EncodeSansExpanded-ExtraBold.ttf` |
| Confidential | Chevrolet | Days One | `daysone/DaysOne-Regular.ttf` |
| Moorlin-Boyd | Mercedes-Benz | Taviraj Bold | `taviraj/Taviraj-Bold.ttf` |
| Okombi | Volkswagen | Jost Bold | `jost/Jost-Bold.ttf` |

All twelve are under the SIL Open Font License 1.1. Paths are relative to `fonts/`.

## Why each font

- **Motogi:** Toyota's wordmark is an uppercase, semi-bold, wide sans with round O's. Archivo's Expanded width has the same stance; its shoulders are a little squarer.
- **Laconica:** Lancia's lettering is custom, and no open font is close. Michroma follows the wide, even capitals of the Delta-era badges rather than the serif lettering on the shield.
- **Seikaru:** Subaru's wordmark is bold, extended and squared, in the Eurostile family. Saira Expanded Bold is the nearest open cousin, with slightly softer rounds.
- **Oso Motor Co.:** Ford's oval script is hand-drawn Spencerian lettering, not a font. Damion is a bold, nearly upright script that stays readable small on a car body, though it is more casual.
- **Sankei:** Mitsubishi's wordmark is a bold uppercase sans. Rubik Bold has the weight, with rounder corners.
- **Raymac:** Peugeot's 1998 wordmark is a bold sans with angled details. Oxanium Bold has clipped corners, and it reads squarer and more sci-fi.
- **Fuslio:** Lamborghini's wordmark is wide, plain capitals. Goldman Bold is as wide, with squarer corners that suit a wedge.
- **Hontou:** Honda's wordmark is a heavy, wide slab serif. Hepta Slab ExtraBold has the same slabs at a slightly narrower width.
- **Ichini:** Nissan's 1980s and 1990s wordmark is a heavy, wide sans. Encode Sans Expanded ExtraBold matches the weight and width.
- **Confidential:** Chevrolet's 1960s lettering is bold, wide capitals with squared rounds. Days One has the same build, a little softer.
- **Moorlin-Boyd:** Mercedes-Benz sets its name in a refined book serif. Taviraj Bold has that contrast and holds up at sticker size.
- **Okombi:** Volkswagen's lettering has long been a geometric sans in the Futura style. Jost is an open face drawn from the same 1920s models.

Each maker also has a badge in `Branding/`: a chrome and enamel one in `Color/` and a flat white one in `White/`. Motogi's color badge is solid polished gold. Seikaru, Sankei and Raymac have badges but no cars yet. Cars wear the badge on the nose and the tail with `Painter.emblem` (see [README](README.md#maker-emblems)), in every trim.

Set a maker's name in capitals on the livery when appropriate; use the exact owner-approved display name in the catalog.

## Who builds what

| Car | Maker | Spec | Kind of car | Size reference |
|---|---|---|---|---|
| Arratio | Fuslio | `cars/fuslio_arratio.py` | 1970s mid-engined wedge | Lamborghini Countach LP400 |
| Tabi 100 | Motogi | `cars/motogi_tabi_100.py` | two-tone van, short wheelbase | Toyota HiAce KZH100G |
| Tabi 200 | Motogi | `cars/motogi_tabi_200.py` | high-nosed van with a kerb mirror | Toyota HiAce KDH201V |
| XEON | Hontou | `cars/hontou_xeon.py` | 1990s mid-engined coupe | Honda NSX NA1 |
| Sorako R33 | Ichini | `cars/ichini_sorako_r33.py` | early 1980s turbo coupe | Nissan Skyline R30 |
| Bullit | Confidential | `cars/confidential_bullit.py` | late 1960s pony car | Chevrolet Camaro Z28 |
| 170F Evo. 3 | Moorlin-Boyd | `cars/moorlin-boyd_170f_evo_3.py` | 1980s homologation saloon | Mercedes-Benz 190E (W201) |
| Bubbli | Okombi | `cars/okombi_bubbli.py` | round two-door hatch | Volkswagen New Beetle 2.0 |
| Coyote | Confidential | `cars/confidential_coyote.py` | 1960s sports coupe | Chevrolet Corvette C2 |
| Shellac | Motogi | `cars/motogi_shellac.py` | early 1970s hardtop coupe | Toyota Celica 1600GT (TA22) |
| Jammer XT | Oso Motor Co. | `cars/oso_motor_co_jammer_xt.py` | front-engined AWD rally hatch | Ford Escort WRC (Sega Rally 2) |
| Latudis | Laconica | `cars/laconica_latudis.py` | mid-engined rally wedge | Lancia Stratos HF (Sega Rally 2) |

The names in this table are the owner-approved names; source filenames and asset identifiers remain stable. Only overall size, axle positions and stance come from the reference cars. The bodies, lamps, windows and liveries are our own.

## Using a maker font on a car

Name the file by role in the car's `SPEC["fonts"]`, next to its livery faces, for example:

    SPEC["fonts"] = {"text": "squadaone/SquadaOne-Regular.ttf", "maker": "saira/SairaExpanded-Bold.ttf"}

then pass `font="maker"` to `Painter.badge` or `Painter.text`. For Oso Motor Co.'s script, give `badge` a `fill=` of about .85.

## Before release

The maker names have not had a trademark check. Sankei is also the name of the Sankei Shimbun newspaper group in Japan, and any of the twelve may belong to a company in the car, parts or games trade somewhere. Check all twelve before the names go into a release.
