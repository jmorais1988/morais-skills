# Modeling Architecture, Blueprint Preview, Recursive QA & Backtrack

**Prerequisite**: `manifest.json` MUST have `pre_modeling_gate == "passed"` before any `bpy` script or mesh generation runs.

---

## 1. Hybrid Modeling Decision Matrix

| Asset Type | Primary Strategy | Why | Mandatory Post-Process |
|---|---|---|---|
| **Hard-surface, drones, mechanical, CAD, architectural** | **Procedural `bpy` / `bmesh` code-first** | Exact mm dimensions, clean booleans/bevels, parent-relative sockets, Git-diffable | Deterministic `bmesh` gate + Y-up export |
| **Organic sculpts, creatures, foliage, irregular props** | **AI Mesh Generator** (local TRELLIS/TRELLIS.2, Hunyuan3D; cloud Tripo/Meshy/Rodin only after Cost-Gate approval) | Fast complex surface topology & silhouette capture | **Headless `bpy` cleanup** (retopo/decimate, UV, normals, scale) |
| **Hard-surface with ambiguous hidden back/underside** | **Hybrid Cross-Validation**: Procedural `bpy` build + AI `.glb` reference | AI `.glb` acts as a 3D measurement & silhouette instrument for occluded angles | Keep procedural `bpy` as final deliverable; discard or archive AI `.glb` |

### Mandatory Headless `bpy` Cleanup for AI-Generated Meshes
Run via `blender -b -P cleanup_mesh.py -- input.glb output.glb`:
1. `bmesh.ops.remove_doubles(..., dist=0.0001)` (weld duplicate vertices).
2. `bpy.ops.mesh.delete_loose()` (remove stray fragments).
3. `bpy.ops.mesh.normals_make_consistent(inside=False)` (fix inverted winding).
4. `bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)` + normalize scale to `manifest.json` target bbox (`1 BU = 1m`).
5. Retopologize / decimate (`REMESH` `QUAD` / Quadriflow for deforming meshes, or planar/weighted decimate for props).
6. `bpy.ops.uv.smart_project(island_margin=0.02)` (or packed UVs with 8–16 px bleed).

---

## 2. Deterministic Script-First Architecture & Blender 5.x PBR Guardrails

- **Source of Truth**: Store modular `bpy` scripts + JSON spec files in `04-modeling/scripts/`. Treat `.blend` files in `blockout/`, `detailing/`, `materials/`, and `rigging/` as reproducible build artifacts (pin Blender version & random seeds).
- **Live DCC Loop (Blender MCP)**: Keep `BLENDER_MCP_SAFE_MODE=1` and persist every verified edit back into `04-modeling/scripts/`.
- **Units, Axes & Pivots**: `1 BU = 1m`; freeze root transforms (`Loc=0, Rot=0, Scale=1`); place pivots at base-center (props), chassis CG (drones), or joint axis (articulated parts); convert **Z-up** to **Y-up** on export (`04-modeling/exports/`).
- **Spatial Anti-Bug Rules**:
  - **Parent-relative sockets/anchors**: Child parts must reference parent sockets/bounding anchors—never raw world coordinates.
  - **Chirality mirroring (`-l` / `-r`)**: Mirror left/right asymmetric pairs (`scale.x = -1` + `normals_make_consistent`) instead of `180°` Z-rotation.
- **Blender 4.x / 5.x `Principled BSDF` Shader Guardrails** (matching `02-description-breakdown/material-specs.md`):
  - **No `Musgrave Texture`**: Removed in 4.1+. Always use `ShaderNodeTexNoise` with `Normalize = False` (`Roughness`/`Lacunarity`).
  - **Updated Socket Names**: Use `Subsurface Weight`, `Specular IOR Level`, `Coat Weight`, and `Sheen Weight`—never legacy `Subsurface` or `Specular`. Guard all socket assignments (`if name in bsdf.inputs:`).
  - **Physical Calibration**: `Metallic` is binary (`0.0` dielectric / `1.0` metal); keep dielectric `Base Color` between **30–50 sRGB** (dark floor) and **200–240 sRGB** (bright ceiling); use `sRGB` for Color/Emissive and `Non-Color` for Roughness/Metallic/Normal/AO.

---

## 3. Tiered Model Routing & Build Passes

Execute Phase 5 in strict pass order: `blockout -> detailing -> materials -> rigging -> audio (if applicable) -> exports & QA`:

| Pass | Assigned Model Tier | Responsibilities & Output Directory |
|---|---|---|
| **1. Blockout & Rough Prototyping** | **Quicker Tier** (**Gemini 4 Hydrogen** / **Claude Sonnet 5.5**) | Parametric `bpy` primitives, overall proportions, socket hierarchy, and rough assembly in `04-modeling/blockout/`. |
| **2. Ironing Out, Positioning & Detailing** | **Stronger Tier** (**Gemini 4 Neon** / **Claude Opus 5.5**) | Exact part seating/clearances, bevels, cutouts, chamfers, fasteners, and complex booleans in `04-modeling/detailing/`. |
| **3. Materials, UVs & Rigging** | **Stronger Tier** (**Gemini 4 Neon** / **Claude Opus 5.5**) | Blender 5.x `Principled BSDF` scripts grounded in `material-studies/`, UV packing, armatures, constraints, and `motion-frames/` joint limits in `04-modeling/{materials,rigging}/`. |
| **4. Pre-Render Geometry Gate** | **Zero-Token Deterministic Script** (`0` LLM tokens) | Headless `bpy`/`bmesh` validation + single combined comparison sheet with low-clutter blueprint preview. |
| **5. VLM QA & Recursive Refinement** | **Stronger Tier** (**Gemini 4 Neon** / **Claude Opus 5.5**) | Score binary rubrics + run bounded recursive delta loop (`<= 3` cycles) in `05-qa-renders/qa-report.md`. |

---

## 4. Zero-Token Pre-Render `bpy` / `bmesh` Gate Checklist

Run headless **before** spending VLM tokens:
1. **Bounding Box Extent**: Matches `manifest.json` `target_bbox_meters` within `±3%`.
2. **Island Count**: `bmesh` connected-component flood fill matches expected physical sub-assemblies; `0` stray floating fragments.
3. **Manifold & Winding**: `0` non-manifold edges on closed solids, `0` zero-area faces, `100%` outward normals.
4. **Applied Transforms**: Uniform `(1, 1, 1)` scale and applied modifiers where required.
5. **Pairwise Clearance / Penetration**: Key clearances pass; bolted/socketed parts do not unintendedly interpenetrate beyond tolerance.
6. **UV & PBR Sanity**: Zero overlapping UVs, `8–16 px` margin, uniform texel density (`2.56–10.24 px/cm`), valid `sRGB` vs `Non-Color` color spaces, dielectric albedo within `30–240` sRGB.
7. **Export Readiness (`04-modeling/exports/`)**: LOD0–LOD2 (~50% reduction preserving UV seams) and `UCX_` collision meshes when required.
8. **Human/VR Scale Clearance & Stackable Continuity (when walkable or modularly stacked)**: Raycast `LOD0` decks/ceilings (`>= 2.50 m` standing headroom), stairs/landings (`>= 2.25 m` vertical headroom, `>= 0.88 m` clear handrail width, unobstructed entry portals), and repeating vertical shafts (`0` blocking plates/ceilings inside `Z ∈ [0, cell_z]`, top hoops/collars flush at `Z = cell_z` with zero exposed protruding bars; pair stacks with a dedicated railed top-cap module).
9. **Foliage & Alpha-Cutout Cards (when building card-based vegetation):** Use convex-draping cards (`+up` spine, `-up` wings — never concave upward bowls), steep criss-crossing core cards to close eye-level sightlines, and center-bridging crown cards to close top-down holes; assert upward geometric winding (`min_geom_nz > 0`) and preserve custom split normals across glTF export (no post-normal `bm.to_mesh()` pass); flood-fill `100%` of transparent and anti-aliased fringe pixels in cutout BaseColor maps from an eroded interior color core (`0%` backdrop color bleed).

---

## 5. Low-Clutter Blueprint Preview & Combined Comparison Sheet

Package **one combined comparison sheet** (`05-qa-renders/comparison_sheet_vN.png`) containing:
1. Target reference (`blueprints/` + `model-sheets/` or `studio/`).
2. Multi-view orthographic renders (Front, Side, Back, Top).
3. 3/4 Shaded/Material render + **Low-Clutter Blueprint Edge Preview** (silhouette + sharp/crease edges only—**NOT** dense triangle wireframes that obscure structural lines):
   - **Blender 5.x Option A (Freestyle — most stable headless)**:
     ```python
     import math
     scene.render.use_freestyle = True
     fs = view_layer.freestyle_settings
     fs.crease_angle = math.radians(120)
     ls = fs.linesets.active or fs.linesets.new("Blueprint")
     ls.select_silhouette = True
     ls.select_border = True
     ls.select_crease = True
     ls.select_edge_mark = False
     ```
   - **Blender 5.x Option B (Grease Pencil Line Art)**: `bpy.data.grease_pencils.new(...)` + `GP_LINEART` modifier (`use_silhouette=True`, `use_contour=True`, `use_crease=True`, `crease_threshold=math.radians(60)`, `use_loose=False`, setting `radius` in 4.5/5.0 instead of legacy `thickness`).
   - **Three.js Web Preview**: Use `new THREE.EdgesGeometry(geo, 30)` (`thresholdAngle` `15°–60°`) with `LineSegments` or `LineSegmentsGeometry().fromEdgesGeometry(edgesGeo)` + `Line2`/`LineMaterial` (`linewidth: 2`) over `#001133` + `GridHelper`.
4. For walkable, interior, or stacked structures, add **VR eye-level (`+1.75 m`) POV** and **stack-seam / upward-shaft** panels alongside exterior 3/4 views. For foliage/vegetation clusters, always include **both eye-level 3/4 and overhead top-down** panels so neither center donut holes nor eye-level see-through tunnels slip past QA.

---

## 6. Recursive Self-Improvement Loop (`Render -> Image-Edit Target -> VLM Delta`)

When Phase 5 renders pass geometry gates but still show subtle proportion, silhouette, or lookdev gaps, run a **bounded recursive delta loop**:

1. **Camera-Locked Capture**: Render from locked canonical camera extrinsics/intrinsics (matching `blueprints/` / `studio/` angles) so geometry never drifts across views.
2. **Same-Angle Idealized Target**: Pass `(Current Render + Original Refs + Material Studies)` to **self-hosted ComfyUI (Flux Kontext / Qwen-Image-Edit)**—or, after explicit Cost-Gate approval, **`gemini-nano-banana-3` (supports binary hard-mask editing) / `gemini-nano-banana-2.1` / `gemini-3-pro-image`**—explicitly instructing the editor to **preserve the exact camera angle and perspective** while correcting form/material defects. Save to `05-qa-renders/recursive-targets/target_vN.png`.
3. **3-Up VLM Delta Critique**: Inspect `[Current Render | Idealized Target | Original Ref]` side-by-side and emit concrete `bpy`/shader patches (`geometry_distortion`, `missing_feature`, `material_error`, `hallucinated_artifact`).

### Anti-Hallucination & Convergence Guardrails
- **BOM Cross-Check**: Reject any feature in the 2D idealized target that contradicts `02-description-breakdown/bom-and-kinematics.md` or `01-research/specs.md`.
- **Phase Isolation**: Lock silhouette/geometry passes **before** running material/lookdev delta cycles so edits do not oscillate simultaneously.
- **Hard Convergence Cap**: Cap at **`N_max = 3` recursive cycles** (`recursive_refinement_cycles` in `manifest.json`), and **stop early** after `2` consecutive cycles with no binary rubric improvement.

---

## 7. Backtrack Triggers Table (Returning to Phases 1–4)

If modeling stalls or fails the same binary rubric twice, **stop editing `04-modeling/`** and backtrack upstream:

| Modeling Blocker Observed | Root Cause | Backtrack Target | Required Fix Before Resuming |
|---|---|---|---|
| Missing real-world dimension, unknown underside/rear, wrong material spec | Incomplete specs or missing angles | **Phase 1** (`01-research/`) | Run targeted search, add refs/materials, update `specs.md`. |
| Parts float, collide, lack mounting, or fail joint kinematics | Ambiguous hierarchy or missing sockets | **Phase 2** (`02-description-breakdown/`) | Update BOM parent-child sockets, DoFs, or `material-specs.md`. |
| Unreadable/wrong part label or missing subassembly detail | Corrupted callout or missing `L1/L2` breakdown | **Phase 3a** (`dictionaries/{L0,L1,L2}/`) | Edit dictionary label or add a packed 3–6 part `L2` sheet. |
| Incorrect specular/roughness/grain in lookdev | Uncalibrated swatch or missing node cues | **Phase 3b** (`material-studies/`) | Regenerate `5500K` swatch card and update `material-specs.md`. |
| Lighting/shadows misread as dark albedo or extruded surfaces | Specular hotspots or baked drop shadows | **Phase 3c** (`studio/`) | Regenerate shadowless `~5500K` studio shot or delight/isolate subject. |
| Structural lines, bores, or proportions drift across views | Missing/weak 2D linework anchor | **Phase 3d** (`blueprints/`) | Generate crisp black-on-white CAD line-art before regenerating sheets. |
| Front/side/top views disagree in scale, symmetry, or silhouette | Cross-view drift or 3/4 tilt on top/bottom | **Phase 3e** (`model-sheets/`) | Re-align turnaround anchored to `blueprints/`; isolate top/bottom via i2i. |
| Rigging pinches mesh or folding mechanism clips during animation | Unknown intermediate arc or joint limits | **Phase 4** (`motion-frames/`) | Generate articulation video + extract stamped `ffmpeg` frames. |

Log every backtrack in `manifest.json` (`backtrack_log`), fix the upstream artifact, re-verify `pre_modeling_gate == "passed"`, and resume Phase 5.
