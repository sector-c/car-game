# Handling Lab (browser)
This is the stand-alone browser test area for the independent Driver SF-inspired candidate, not a Godot Web export or the original Driver physics. It uses the same candidate equations and the existing Sega Rally JS handling and collision adapter. Race mode remains unchanged.

From this folder:

```sh
npm install
npm run setup
npm test
python -m http.server --directory dist 8000
```

Open http://localhost:8000. W/S/A/D drive, Space handbrake, T cycles V2, V1 and Sega Rally, 1/2/3 select AWD/RWD/FWD, F switches assists, V reverse (at rest), R resets. Surface selection spawns on five surfaces. The test map and placeholder car meshes are original; no Driver assets are bundled. The ten-second acceleration results for all three profiles match native C# within 0.15 km/h; browser launch, braking, steering, reverse, airborne and baseline checks pass. The site is a simplified scene adapter, not a direct export of the Godot demo.
