# Car makers

The game's cars come from six invented makers. Each one stands in for a real maker whose car ran in Sega Rally 2, and its wordmark is set in an open-source font chosen to match the lettering style of that maker's late 1990s wordmark. Only the style is borrowed: never draw a real maker's name, logo or emblem on a car, and don't copy its badge.

| Maker | Stands in for | Wordmark font | Font file |
|---|---|---|---|
| Motogi | Toyota | Archivo Expanded SemiBold | `archivo/ArchivoExpanded-SemiBold.ttf` |
| Astario | Lancia | Michroma | `michroma/Michroma-Regular.ttf` |
| Seikaru | Subaru | Saira Expanded Bold | `saira/SairaExpanded-Bold.ttf` |
| Dredge | Ford | Damion | `damion/Damion-Regular.ttf` |
| Sankei | Mitsubishi | Rubik Bold | `rubik/Rubik-Bold.ttf` |
| Raymac | Peugeot | Oxanium Bold | `oxanium/Oxanium-Bold.ttf` |

All six are under the SIL Open Font License 1.1. Paths are relative to `fonts/`.

## Why each font

- **Motogi:** Toyota's wordmark is an uppercase, semi-bold, wide sans with round O's. Archivo's Expanded width has the same stance; its shoulders are a little squarer.
- **Astario:** Lancia's lettering is custom, and no open font is close. Michroma follows the wide, even capitals of the Delta-era badges rather than the serif lettering on the shield.
- **Seikaru:** Subaru's wordmark is bold, extended and squared, in the Eurostile family. Saira Expanded Bold is the nearest open cousin, with slightly softer rounds.
- **Dredge:** Ford's oval script is hand-drawn Spencerian lettering, not a font. Damion is a bold, nearly upright script that stays readable small on a car body, though it is more casual.
- **Sankei:** Mitsubishi's wordmark is a bold uppercase sans. Rubik Bold has the weight, with rounder corners.
- **Raymac:** Peugeot's 1998 wordmark is a bold sans with angled details. Oxanium Bold has clipped corners, and it reads squarer and more sci-fi.

Set a maker's name in capitals, except Dredge, which is a script and reads best as written.

## Using a maker font on a car

Name the file by role in the car's `SPEC["fonts"]`, next to its livery faces, for example:

    SPEC["fonts"] = {"text": "squadaone/SquadaOne-Regular.ttf", "maker": "saira/SairaExpanded-Bold.ttf"}

then pass `font="maker"` to `Painter.badge` or `Painter.text`. For Dredge's script, give `badge` a `fill=` of about .85.

## Before release

The maker names have not had a trademark check. Sankei is also the name of the Sankei Shimbun newspaper group in Japan, and any of the six may belong to a company in the car, parts or games trade somewhere. Check all six before the names go into a release.
