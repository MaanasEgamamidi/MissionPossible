---
name: faceted-poly-style
description: The faceted medium / medium-high poly look (flat-shaded facets, ~24-sided round parts, one-step chamfers, stacked faceted cones, columnar rocks, faceted terrain) as theme-free rules plus a Blender toolkit — build new assets in it or restyle an existing scene. Use for any "make it this poly type / less low-poly / match this reference's polygon level" request on any theme (space, sci-fi / future tech, old-school Nordic, fantasy, ...), and for maps exported to Godot or another engine.
---

# Faceted medium-poly style

A **poly type**, not a theme. The same rules make a Mars outpost, a future-tech city and a Nordic village
(`references/demo_theme_*.png`): only the shape vocabulary, palette and materials change. Keep the project's own
materials and colour grading unless asked; this skill decides geometry.

## The look in one paragraph

Every surface is a visible flat facet. Round things are round but countable: an ordinary part has about **24 sides**
(a flat-shaded UV sphere of ~24 x 16 is the yardstick, `references/poly_level_uv_sphere.jpg`). Hard edges get **one**
flat chamfer, never a smooth multi-segment bevel. Everything that exists is modelled (belts, handles, logs, panels:
`references/detail_level_faceted_character_sheet.jpg`), but from few large planes. Foliage is stacked faceted cones
with jagged rims, rocks are clusters of chamfered columns plus a few low-poly boulders, the ground is big flat
triangles (`references/art_style_faceted_landscape.webp`). Fine detail lives in ONE layer only (grass, grit, snow),
never as noise on every surface.

## The rules (all numbers in `scripts/polystyle.py` → `STYLE`)

| Rule | Value | Notes |
|---|---|---|
| Round section sides, by radius | < 1.2 cm: 12 · < 4 cm: 16 · **< 0.5 m: 24** · < 3 m: 32 · larger: 48 | the core of the poly type; size-aware so tiny parts stay cheap |
| Thin swept parts (cables, ropes, rails, stems) | < 6 mm: 6 · < 1.5 cm: 8 · < 5 cm: 12 · < 0.3 m: 16 · larger: 24 | |
| Spheres / domes | sides from the table, rings = sides × 2/3 | 24 → 16, the reference sphere |
| Facet angle (restyling) | ≈ 15° between neighbouring facets = 360/24 | what "24 sides" means for any curved surface |
| Hard edges | ONE flat chamfer, 4 mm – 3 cm (scale with the part) | edges sharper than 30°; reads as crafted, catches light |
| Shading | flat everywhere, no smoothing, no custom normals | the facets ARE the style |
| Size budget (triangles for an asset of bounding-box diagonal d m) | 2500 · d^1.4 (chair ~3k, bed ~8k, rover ~21k) | hard-surface assets |
| Organic assets (plants, cloth, hair, foliage) | collapse-decimated to ≤ 15,000 | faceted leaf planes; trees as stacked cones are far less |
| Parametric surfaces (leaves, curtains, cushions) | never sample a repeating shape below 4 samples per period | 2 samples per fold aliases a curtain flat |
| Micro parts | dropped below 1.2 cm across (except glowing ones) | screws, rivets, specks |
| Ground | flat facets of 1 m (play area) / 2 m (walkable) / 4 m (far scenery), alternating diagonals | |
| Rocks | faceted hull boulders (80–260 tris) + columnar clusters (5–9 chamfered 5–6-sided columns, slanted broken tops) | |
| Trees / spires | trunk by the table; 5–7 stacked faceted cone tiers, half the sides of a solid part, jagged drooping rims | |

Tier knobs: lower tier = shift the side table down one step (24 → 16) and halve the budget; higher tier = shift up
(24 → 32) and double it. Keep everything else.

## Themes: what changes, what never does

Never changes: the side table, one-chamfer edges, flat shading, the size and organic budgets, one fine-detail layer.

| Theme | Shape vocabulary (same poly rules) | Palette / materials (project's own) |
|---|---|---|
| Space colony / Mars | pressure tanks (lathe), barrels, piped sweeps, panelled modules, columnar basalt, faceted regolith | rust and ochre ground, white hulls, safety orange; dust layer |
| Future tech / sci-fi | hex and pentagonal prisms, pylons, domes (sphere tier), floating plates with gaps, emissive strips as separate chamfered bars, crystal column clusters | dark metal, pale hulls, one or two neon accents; emission instead of texture |
| Old-school Nordic | log walls (horizontal 24-sided cylinders), thatch roofs as thick chamfered prisms, carved posts (lathe), round shields (thin 24-sided cylinders + boss), standing / rune stones (single columns), stacked-cone pines, longship planks as prisms | warm woods, grey stone, deep greens, one bold paint red/blue; snow or grass as the fine layer |
| Fantasy / medieval (same pattern) | towers (lathe), arches (prisms), banners (surfaces ≥ 4 samples per fold), crystals (columns) | |

To add a theme: list 8-12 signature props, build each from `box / cylinder / sphere / lathe / sweep / prism` +
`rock_columns / rock_boulder / stacked_cone_tree`, run the demo-style proof sheet, compare with the references.

## Toolkit: `scripts/polystyle.py` (Blender 4.x / 5.x)

```python
import sys; sys.path.insert(0, r"G:\nasa app\.claude\skills\faceted-poly-style\scripts")
import bmesh, polystyle as PS
# A. build in the style
b = bmesh.new(); PS.cylinder(b, 0.3, 0.9, loc=(0, 0, 0.45)); PS.box(b, (0.9, 0.7, 0.6), loc=(1, 0, 0.3))
ob = PS.finish(b, "Barrel", materials=[my_mat])              # flat-shaded object; organic=True caps foliage
pine = PS.finish(PS.stacked_cone_tree(height=6), "Pine", [bark, needles])
PS.faceted_terrain(lambda x, y: my_height(x, y), -50, -50, 50, 50, res=1.0, materials=[ground])
# B. restyle what already exists (imported models, a whole collection)
PS.stylize_scene(bpy.data.collections["Props"])            # micro parts, facet density, budget, chamfer, flat shade
```

`stylize_object` measures each curved edge's local radius (length ÷ angle), looks up that radius's side count and
decimates ONCE to that density (re-measuring a decimated mesh under-reads and overshoots: a sphere went 9k → 150 that
way). Verified: 96-segment sphere 9,024 → 648 tris (reference 24 × 16 ≈ 768), 128-sided cylinder → ~24 sides,
torus 9,216 → 1,564 (`references/demo_restyle_before.png` / `_after.png`).

Proof sheet: `blender-launcher -b --factory-startup --python scripts/polystyle_demo.py -- --out <dir>` builds the three
demo themes with the same rules (Mars 2,054 tris, future tech 2,944, Nordic 3,558) and the restyle test.

## Workflow for a real map

1. Pick or confirm references: one for **poly level** (a primitive like the sphere), one for **detail level**
   (a character or prop sheet), one for **art style** (a landscape). Note the round-part side count you see.
2. Look-dev 6-8 representative assets (a round prop, a chair, a vehicle, a plant, a console, a rock) at the tier
   side by side with the current version; check plants and small fittings, not only cylinders.
3. Build or restyle the whole map; keep object names, transforms and gameplay data identical.
4. Export; rebuild what depends on meshes (collision height grids, LOD proxies, materials) and nothing else.
5. Verify with the same camera views before / after: names and gameplay data identical, brightness within ~2 %,
   frame time per view, then let the owner play-test.

## Gotchas

- **Generated scenes can hold hand tuning**: a rebuild step that regenerates a world/level file can wipe a teammate's
  edits (Mars: greenhouse light tuning). Check `git log` of every regenerated file; restore it when the rebuild
  changed only meshes.
- **Shared registries**: an exporter that rewrites a shared palette / material list can delete entries other tools
  own. Merge, don't overwrite.
- **Seat things on the facets, not the smooth surface**: coarse ground facets sit tens of cm off the smooth height
  function. Rocks, props and spawn points placed on the analytic height end up floating or buried (Mars: two big rocks
  sank below step height and stopped blocking routes). Sample the BUILT faceted surface (Mars: `gc_terrain.facet_height`).
- **Aliasing**: any reduction of a repeating shape (folds, ribs, slats, teeth) must keep ≥ 4 samples per period.
- **Decimation is for organics**; hard-surface parts are rebuilt or re-tessellated, or they come out lumpy.
- Flat shading splits vertices per face: files get bigger (Mars `colony.glb` stayed ~180 MB at 42 % of the
  triangles) while GPU time drops.
- PowerShell variables are case-insensitive (`$p` overwrites `$P`).

## Worked example

`examples/mars_colony_godot.md`: the Mars colony Godot map (Blender gc_lib LOD `mid` → Godot). Colony 11.2M → 4.55M
triangles, terrain 2.8M → 0.17M, rocks 3.4M → 0.27M, all 15 views within 1.6 % brightness, GPU 15.6 → 13.7 ms
(`references/godot_before_after_all15.jpg`). Commands, verification and project-specific gotchas are there.
