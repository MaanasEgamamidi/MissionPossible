# Stylized medium-poly map tier (2026-12-05)

Owner request: upscale the map from low poly to a stylized medium / medium-high tier, using a flat-shaded UV sphere
(~24 x 16) for the polygon level, a faceted character sheet for the detail level and a faceted low-poly landscape for
the art style; keep Godot's materials and colour grading; rebuild everything including terrain and rocks; do it as a
reusable workflow. The full recipe, numbers and gotchas are the project skill
`G:\nasa app\.claude\skills\faceted-poly-style\SKILL.md`.

## What changed in this repo

- `assets/colony/colony.glb`, `environment.glb`, `terrain.glb`, `data/colony_manifest.json`, `data/palette.json`,
  `data/terrain_height.res`, `lod/*` and `materials/colony/terrain_outer.tres`: the map exported at the new tier from
  `G:\nasa app\grand_colony_mid\grand_colony_mid_intact.blend` (built by `grand_colony\scripts\build_tier_map.py --lod mid`,
  made intact by `tools\blender\make_intact_map.py --lod mid`).
- `tools/export_from_blender.ps1`: `-Detail render|game|mid` (passed to the exporter).
- `tools/blender/export_colony_glb.py`: `--detail mid` labelled in the report; the palette now KEEPS roles other exporters
  added (the broken-parts `bp_*` roles), because `gen_materials.py` deletes the material of any role missing from
  `palette.json` (the first export deleted 15 `bp_*` materials; restored).
- `tools/blender/make_intact_map.py`: `--lod` so the rebuilt comms console is made at the map's tier.

## Checks (this session)

| Check | Result |
|---|---|
| Manifest vs the committed map | 1,854 objects, same names / `gc_asset` / stations / doors, 0 moved; 480 lights; 184 cameras |
| Godot build | 257 materials, import ok, `build_world` err=0 |
| Walking height grid fit (heightmap_add_meshes --mode set) | 95th percentile +0.010 m, median 0.000 |
| Far proxies (`build_colony_lod.gd`) | rebuilt from 569k exterior triangles |
| `check_compile.gd` | exit 0 |
| Beauty views before/after, all 15 (`tools\capture.ps1 -Cams beauty`) | `G:\nasa app\grand_colony\work\_style_mid\godot_before`, `godot_after4`: brightness within 1.6 % in every view |
| GPU time (capture report, RTX 4060 Ti, 1600x900) | mean 15.62 -> 13.70 ms, lower in all 15 views; primitives drawn x0.42 |
| Gameplay test suites (owner allowed a one-off run, 2026-12-06) | all 39 run. Against a clean baseline (commit 99a442f with the OLD map, same suites): **no regressions from the map**. 12 suites fail identically on the old map (session, collision, life_support, progression, hud_panels, p07_panels, game_scene, rover, voice, tutorial, repair_anchors, survival): pre-existing. test_weather failed with the new map (10 of 12 big rocks near the base blocked) and now passes 66/66 after the fix below |

`scenes/world/colony_world.tscn` and `data/build_world_report.json` are the COMMITTED versions: `build.ps1` regenerated
the scene and wiped Maanas's greenhouse light tuning (86b7288; the greenhouse came out 26 % brighter and 9.6 ms slower),
so it was restored. It holds only lights, probes and cameras (unchanged in the manifest) and instances the GLBs by path.

Triangles placed: colony 11,226,058 -> 4,548,868; environment 6,952,830 -> 816,104 (terrain 2,767,520 -> 173,708; rocks
3,392,454 -> 268,768).

## Fix from the test run

Rocks were seated on the smooth analytic ground height; the faceted 1-4 m ground sits above it in places, so two big
rocks near the base ended up below step height and stopped being route obstacles. `gc_terrain.facet_height()` now
gives the height of the BUILT faceted ground (same tile spacing and corner heights, bilinear) and the stylized tier
seats every rock on it (`grand_colony` commit on branch stylized-medium-poly-map).

## Known

- `bp_haze`, `bp_shard`, `bp_vapour` regenerate slightly differently from their committed files on any `build.ps1`;
  they were restored with `git checkout HEAD --` (pre-existing behaviour of `gen_materials.py`).
- Fixed: the East quarters curtain lost its folds (surface grid aliasing); surfaces now keep half the game reduction.
