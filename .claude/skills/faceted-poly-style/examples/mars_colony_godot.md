# Worked example: the Mars colony Godot map (2026-12-05)

The first map brought to this tier, built from the Grand Colony Blender scripts (gc_lib LOD `mid`, gc_terrain `MID`) and
exported to the Godot game. Everything below is specific to that project; the general rules are in ../SKILL.md.

First done on the Mars colony (2026-12-05): the Godot map (MissionPossible `main`, `G:\nasa app\mars_colony_revisions_wt`)
was rebuilt from the Grand Colony Blender scripts at this tier. Use this file as the recipe for any other map.

## The art target (look at `../references/`)

| Reference | What to take from it |
|---|---|
| `poly_level_uv_sphere.jpg` | **Polygon level.** A flat-shaded Blender UV sphere, ~24 segments x 16 rings. An ordinary round part (barrel, tank, pipe, wheel, lamp) gets about that many sides. |
| `detail_level_faceted_character_sheet.jpg` | **Detail level.** Every real part is modelled (belts, pouches, laces), but each is built from a few large faceted planes. Medium to medium-high: never smooth, never noisy. |
| `art_style_faceted_landscape.webp` | **Art style for terrain and scenery.** Clean flat facets, no texture noise; trees as stacked faceted cones; rocks as clusters of angular columns with chamfered, cut tops plus a few smooth low-poly boulders; one fine-detail layer only (there grass; on Mars pebbles/grit). |

The owner's rules that shaped this (2026-12-05): start from the map that "looks good" (the browser artifact's layout and
interior), use the newest engine build and keep **its** materials and colour grading, rebuild everything including
terrain and rocks, and make it reusable as a workflow.

## The numbers (tune them in one place)

`grand_colony\scripts\gc_lib.py` → `MID` (props and buildings), `grand_colony\scripts\gc_terrain.py` → `MID` (ground, rocks).

| Rule | Value | Why |
|---|---|---|
| Round-section sides by radius | < 1.2 cm: 12 · < 4 cm: 16 · < 0.5 m: **24** · < 3 m: 32 · larger: 48 | the reference sphere for normal parts; tiny parts cheaper, domes rounder |
| Tubes / cables / stems along a path | < 6 mm: 6 · < 1.5 cm: 8 · < 5 cm: 12 · < 0.3 m: 16 · larger: 24 | thin swept shapes read with fewer sides |
| Spheres | sides as above, rings = sides x 2/3 (24 → 16) | the reference sphere exactly |
| Capsule ends | 4 rings per end | |
| Box / prism / rim edges | ONE flat chamfer of the asset's edge radius (≥ 4 mm, ≤ 3 cm) | the chamfered-column look; replaces 2-3-segment round bevels |
| Organic groups (cushions, leaves) | game subdivision + 1, never above the render level | soft but still faceted |
| Parametric surfaces (leaves, curtains, cushions) | the render grid divided by HALF the game's factor, then that one subdivision | the full game factor aliased a 9-fold curtain flat (2 samples per fold) |
| Mostly-organic assets (plants, crop beds) | collapse-decimated to ≤ 15,000 triangles | faceted leaf planes like stylized foliage; render beds were 100k-358k |
| Parts smaller than 1.2 cm across (not glowing) | dropped | screws and rivets nobody sees from eye height |
| Shading | **flat everywhere** | facets read, as in all three references |
| Part choices (`MID['shapes']`) | `'render'` = the detailed shapes | `'game'` (the browser game's shapes, round parts just re-tessellated) gave cone plants and slab keyboards — rejected after a side-by-side |
| Ground facets | 1 m round the base · 2 m walkable · 4 m scenery, flat-shaded | was 0.25 / 0.5 / 1 m smooth |
| Mountain crags | 9 m ribs only (finer noise aliases on 4 m facets) | |
| Rocks | family A: faceted hull boulders, 14-22 points, one chamfer (88-264 tris) · family B: **columnar basalt clusters**, 5-9 chamfered 5-6-sided columns with slanted broken tops (≈170-240 tris) | the landscape reference's rock style; same positions/scales/turns as before, so collision and layout are unchanged |

Mars colony result (export reports, `docs\milestones\style_mid\export\export_report.json`):

| | before (render tier) | after (mid tier) | browser game |
|---|---|---|---|
| colony, placed triangles | 11,226,058 | 4,548,868 | 303,340 |
| environment (glass hall, scenery, rocks, terrain) | 6,952,830 | 816,104 | — |
| terrain | 2,767,520 | 173,708 | — |
| rocks, placed | 3,392,454 | 268,768 | — |

In game (Godot capture tool, RTX 4060 Ti, 1600x900, the same 15 beauty views): mean GPU time 15.62 -> 13.70 ms (faster
in every view), primitives drawn x0.42, image brightness within 1-2 % of the old map in every view.

Look-dev of single assets (game / mid / render triangles): rover 3,032 / 22,992 / 57,804; office chair 416 / 3,312 / 8,256;
canister 96 / 888 / 2,344; pepper row 536 / 15,000 / 100,112. See `../references/lookdev_game_mid_render.jpg` and
`../references/godot_before_after.jpg`.

## Pipeline (Windows, Blender 5 Store build, Godot 4.7.2)

Blender headless: `%LOCALAPPDATA%\Microsoft\WindowsApps\blender-launcher.exe -b --factory-startup ...` (it does not pipe
stdout: every script writes a JSON report). Godot: `C:\Users\josev\Downloads\Godot_v4.7.2-stable_win64.exe\Godot_v4.7.2-stable_win64_console.exe`.

1. **Look-dev the tier first** (90 s): `--python grand_colony\scripts\style_lookdev.py -- --out <dir> [--assets a,b,c]` renders
   the same assets at game / mid / render side by side with triangle counts, plus the rocks of both styles. Change `MID`
   until the middle column matches the references; check plants, keyboards and small fittings, not only cylinders.
2. **Build the whole map at the tier** (~4 min): `--python grand_colony\scripts\build_tier_map.py -- --lod mid --out
   G:\nasa app\grand_colony_mid\grand_colony_mid.blend`. It writes a NEW file (never the Cycles `grand_colony.blend`),
   with terrain, rocks, fixture lights, probes and the shared cameras (`gc_shots.add_cameras`: 15 beauty + review cams).
3. **Intact copy** (Mars colony only: removes the old story damage): `<mid.blend> --python
   mars_colony_revisions_wt\tools\blender\make_intact_map.py -- --out <mid_intact.blend> --report <json> --lod mid`.
   Expect `swapped 20, removed 3, rebuilt 1, lights_added 9`.
4. **Export to Godot**: `tools\export_from_blender.ps1 -Blend <mid_intact.blend> -Project <godot project> -Report
   <dir> -Detail mid`.
5. **Godot side**: `tools\build.ps1 -Project <project> -Log <dir>` (materials, import, world), then the walking height
   grid (the ground changed): `build_heightmap.gd -- --scene res://assets/colony/terrain.glb --cell 1.0 --out
   res://data/terrain_height.res`, `heightmap_add_meshes.gd -- --scene res://assets/colony/terrain.glb --all --mode set`,
   `heightmap_level_rooms.gd`, `heightmap_add_meshes.gd`; then the far proxies `tools\perf\build_colony_lod.gd`; then
   restore the hand-tuned world scene if the manifest's objects / lights / cameras are unchanged (see gotchas); then
   `tools\godot\check_compile.gd`.
6. **Verify** (`tools\capture.ps1 -Cams beauty -Project <project>` before AND after, same 15 views):
   - manifest diff against the committed one: same object names, `gc_asset`, `inter` (stations), door ids, no moved
     objects, same light and camera counts;
   - walking grid fit (hm2 log): 95th percentile ≤ 0.01 m;
   - side-by-side crops of plants, desks, vehicles and the exterior;
   - `git status -- materials`: no deleted materials (see gotchas).
   Leave gameplay test suites to the owner (they run them).

## Gotchas found the hard way

- **`build.ps1` regenerates `scenes/world/colony_world.tscn` and wipes hand edits in it.** On the Mars colony that file
  carried Maanas's greenhouse performance tuning (commit 86b7288: rack lights without shadows/specular, short range,
  fade, upper-tray lights removed); the rebuild made the greenhouse 26% brighter and 9.6 ms slower. When the manifest
  diff shows the same objects, lights and cameras (a pure mesh re-tier), restore the committed scene afterwards
  (`git checkout HEAD -- scenes/world/colony_world.tscn data/build_world_report.json`): it only holds lights, probes and
  cameras and instances the three GLBs by path, so it picks up the new meshes. Check `git log -- <scene>` for hand edits
  before every rebuild.

- **PowerShell variable names are case-insensitive**: `$p = Start-Process ...` overwrote `$P` (the project path) and
  silently skipped every later step. Use distinct names (`$proj`, `$pr`).
- **Palette ownership**: other exporters (the broken-parts props, `bp_*`) add roles to `data\palette.json`;
  `gen_materials.py` deletes the material of any role missing from it. `export_colony_glb.py` now keeps roles it does not
  produce (`palette_roles_kept_from_other_exports` in its report). Three of them (`bp_haze`, `bp_shard`, `bp_vapour`)
  regenerate slightly differently from their committed files on ANY build: restore them with `git checkout HEAD --`.
- **Intact twins**: the intact map's comms console keeps its broken name but is rebuilt by `cm_comms_console_ok`; a plain
  regeneration by name would bring the broken console back. `make_intact_map.py --lod` builds it at the tier.
- **Cameras live in the build**: a tier build without `gc_shots.add_cameras()` exports 6 cameras instead of 184 and the
  capture tool has no beauty views.
- **Roof fascia** (`x_roof`) is measured from the built walls; with the browser game's shapes it merged/dropped trim
  above the hangar doors. With `shapes='render'` it matches the committed map exactly.
- The gc_cav vertex colour (cavity/edge/part) is computed per mesh at export, so flat shading still gets grime and edge
  wear in the Godot shader; `colony.glb` stays large (~180 MB) because flat shading splits every vertex per face.
- A `.blend` inside the Godot project stops headless import: keep tier builds outside (`G:\nasa app\grand_colony_mid`).

## Applying it to another map

The tier is data, not per-asset code: any map whose assets are written against the same builder (`gc_lib.B`: `box`,
`cyl`, `tube`, `sphere`, `lathe`, `sweep`, `capsule`, `surface`, `group`) gets it by building with `lod='mid'`. For a map
from elsewhere (FBX/GLB), reproduce the same rules: re-tessellate round sections by radius with the table above,
replace smooth bevels with one chamfer, flat-shade, cap organic meshes at ~15k triangles, re-facet the ground at
1 / 2 / 4 m and swap rocks for faceted boulders + columnar clusters. Keep the engine's materials and grading unless the
owner says otherwise.
