# Folder Layout & File Templates

Use this standardized structure under `/3d/models/{category}/{model_slug}/` (for example, `/3d/models/drones/{drone_model}/`).

---

## Standardized Directory Tree

```text
/3d/models/{category}/{model_slug}/
├── manifest.json                            # Phase gates, paid-API approvals, recursive cycle count
├── 01-research/                             # Phase 1: Specs, material refs, labeled reference imagery
│   ├── specs.md
│   ├── materials/                           # Material reference photos & datasheet finish properties
│   └── refs/
│       └── ref_01_<view>_<subject>.jpg
├── 02-description-breakdown/                # Phase 2: Component BOM, material specs, kinematics, rubrics
│   ├── bom-and-kinematics.md
│   └── material-specs.md                    # Linear albedo bounds, IOR, roughness, Blender 5.x BSDF sockets
├── 03-visual-breakdown/                     # Phases 3-4: Chained visual generation
│   ├── dictionaries/                        # Phase 3a: Granular multi-level exploded callouts
│   │   ├── L0-whole/                        # Whole-model envelope & primary layout
│   │   ├── L1-assemblies/                   # Major functional clusters (doors, bumper, wheels, motor/frame)
│   │   └── L2-subcomponents/                # Packed 3-6 part detail sheets along real joint boundaries
│   ├── material-studies/                    # Phase 3b: 5500K swatch cards & texture breakdowns per material
│   ├── studio/                              # Phase 3c: Shadowless ~5500K neutral studio shots
│   ├── blueprints/                          # Phase 3d: Pre-model-sheet 2D orthographic CAD line-art
│   ├── model-sheets/                        # Phase 3e: Orthographic turnarounds (chained from blueprints+studio)
│   └── motion-frames/                       # Phase 4 (when applicable): Videos + interval contact sheets
├── 04-modeling/                             # Phase 5 (GATED): Locked until pre_modeling_gate == "passed"
│   ├── blockout/                            # Fast-tier rough proportions & primitive assemblies
│   ├── detailing/                           # Strong-tier bevels, booleans, cutouts, hardware
│   ├── materials/                           # PBR textures & Blender 5.x Principled BSDF scripts
│   ├── rigging/                             # Armatures, constraints, joint limits, weight checks
│   ├── audio/                               # Conditional Foley/SFX/ambient loops (.wav / .ogg, -16 LUFS)
│   ├── scripts/                             # SOURCE OF TRUTH: modular bpy/bmesh build & QA scripts
│   └── exports/                             # Engine-ready .glb / .fbx (Y-up, LOD0-2, UCX_ collision)
└── 05-qa-renders/                           # Phase 5 QA: Comparison sheets, recursive targets & rubric report
    ├── recursive-targets/                   # Camera-locked idealized image-edit targets for VLM delta loop
    └── qa-report.md
```

---

## Template 1: `manifest.json`

Create at workspace initialization (Phase 0) and update at every phase gate, paid-API approval, recursive cycle, or backtrack event.

```json
{
  "model_slug": "{model_slug}",
  "category": "{category}",
  "display_name": "Human-Readable Asset Name",
  "asset_type": "hard-surface",
  "modeling_strategy": "procedural-bpy",
  "units": {
    "blender_unit": "1m",
    "export_axes": "Y-up_right-handed",
    "target_bbox_meters": {
      "x": 0.35,
      "y": 0.35,
      "z": 0.12
    }
  },
  "phase_gates": {
    "phase_1_research": "pending",
    "phase_2_breakdown": "pending",
    "phase_3a_dictionaries": "pending",
    "phase_3_material_studies": "pending",
    "phase_3b_studio": "pending",
    "phase_3_blueprints": "pending",
    "phase_3c_model_sheets": "pending",
    "phase_4_motion_frames": "pending",
    "pre_modeling_gate": "locked",
    "phase_4_audio": "pending",
    "phase_5_modeling_qa": "pending"
  },
  "visual_backends": {
    "primary_image": "gemini-nano-banana-3",
    "efficiency_image": "gemini-nano-banana-2.1",
    "precision_image": "gemini-3-pro-image",
    "primary_video": "gemini-omni-1.2-flash",
    "comfyui_target": "ask",
    "fallback_backend": "comfyui",
    "fallback_models_used": []
  },
  "paid_api_approvals": [],
  "recursive_refinement_cycles": 0,
  "reference_inventory": [
    {
      "id": "ref_01",
      "phase": "01-research",
      "path": "01-research/refs/ref_01_front.jpg",
      "source_url": "https://example.com/spec-sheet",
      "view": "front",
      "confidence": "high"
    }
  ],
  "backtrack_log": []
}
```

> **Rules**: `asset_type` is `"hard-surface" | "organic" | "articulated"`. `modeling_strategy` is `"procedural-bpy" | "ai-mesh-plus-cleanup" | "hybrid-cross-validated"`. `visual_backends.comfyui_target` is `"remote-mcp" | "local" | "none" | "ask"` (resolve `"ask"` with the user if project instructions don't specify Remote ComfyUI MCP/server vs. Local ComfyUI). Set `phase_4_motion_frames` and `phase_4_audio` to `"n/a"` only for strictly static decorative props when audio is neither requested nor applicable. Record every user-approved external/Gemini call in `paid_api_approvals` (`{"service": "...", "model": "...", "est_calls": 4, "approved": true}`).

---

## Template 2: `01-research/specs.md`

```markdown
# Phase 1 Research & Specifications: {Display Name}

- **Category / Slug**: `{category}/{model_slug}`
- **Asset Type**: `hard-surface` | `organic` | `articulated`
- **Overall Bounding Box (m)**: `X = ... m` (width) × `Y = ... m` (depth) × `Z = ... m` (height)
- **Scale & Origin**: `1 BU = 1m`; origin at base-center `(0, 0, 0)` (or main chassis CG if aerial/floating).

## Primary Dimensions & Tolerances

| Feature / Part | Dimension (mm or m) | Source / Basis | Confidence (`high/med/low`) |
|---|---|---|---|
| Overall footprint | ... | Official datasheet | high |
| Key opening / bore / prop diameter | ... | Spec PDF / caliper ref | high |
| Wall thickness / frame plate | ... | Estimated from teardown | medium |

## Material Reference Summary (`01-research/materials/`)

| Component | Material | Roughness / Finish | Reference File |
|---|---|---|---|
| Main Frame | Matte 3K Carbon Fiber | Semi-matte (`0.35–0.45`) | `materials/mat_carbon_3k.jpg` |
| Fasteners | Anodized Aluminum | Metallic (`M=1.0, R=0.25`) | `materials/mat_alu_anodized.jpg` |

## Labeled Reference Index (`01-research/refs/`)

| Ref ID | Filename | View / Subject | Source URL | Notes / Caveats |
|---|---|---|---|---|
| `ref_01` | `refs/ref_01_top_ortho.jpg` | Top-down CAD/product shot | `https://...` | Verified wheelbase |
| `ref_02` | `refs/ref_02_side_profile.jpg` | Side silhouette | `https://...` | Shows camera tilt angle |
| `ref_03` | `refs/ref_03_underside.jpg` | Bottom plate / vents | `https://...` | Battery strap slot visible |

## Open Unknowns / Design Assumptions
- List any occluded angles or unverified dimensions explicitly.
```

---

## Template 3: `02-description-breakdown/bom-and-kinematics.md`

```markdown
# Phase 2 Component Breakdown & Kinematics: {Display Name}

## 1. Whole-Model Functional Summary
Describe in 1–2 concise paragraphs how the asset operates as an integrated system: load paths, power/airflow/mechanical flow, how subassemblies lock together, and which clearances must remain unobstructed.

## 2. Granular Decomposition Plan (`L0 -> L1 -> L2`)
- **L0 (`L0-whole/`)**: Monolithic asset silhouette & major bounding proportions.
- **L1 (`L1-assemblies/`)**: Major functional clusters (e.g., chassis/frame, propulsion arms, camera gimbal, doors/bumpers, wheel assemblies).
- **L2 (`L2-subcomponents/`)**: Only high-complexity/hero `L1` assemblies split along real kinematic/disassembly boundaries, packed 3–6 parts per sheet (e.g., `motor_bell + stator + prop_nut + mounting_bolts`). Keep simple flat housings at `L1`.

## 3. Bill of Materials (Parent-Child Hierarchy)

> Use **parent-relative coordinates** `(dx, dy, dz)` from each parent socket/anchor—never raw world coordinates for child parts.

| Part ID | Level (`L1/L2`) | Component Name | Parent ID | Connection / Joint Type | Relative Offset `(x, y, z)` m | Symmetry / Pair |
|---|---|---|---|---|---|---|
| `root_chassis` | `L1` | Main Lower Frame | `—` (origin) | Root anchor | `(0.000, 0.000, 0.000)` | Single (bilateral) |
| `arm_fl` | `L1` | Front-Left Arm | `root_chassis` | M3 bolt + hinge socket | `(-0.045, 0.045, 0.004)` | Mirror X -> `arm_fr` |
| `motor_fl` | `L2` | Brushless Motor FL | `arm_fl` | 4-bolt radial flange | `(-0.085, 0.085, 0.006)` | Mirror X -> `motor_fr` |
| `prop_fl` | `L2` | 5-inch Propeller FL | `motor_fl` | Threaded shaft (Z-spin) | `(0.000, 0.000, 0.018)` | Chirality: CCW vs CW |

## 4. Kinematics & Degrees of Freedom (If Articulated)

| Joint / Mechanism | Pivot Location (Parent-Relative) | Axis & Range of Motion | Stowed State | Deployed / Active State |
|---|---|---|---|---|
| `hinge_arm_fl` | `arm_fl` root socket | `Z` axis: `0°` to `+115°` | Folded parallel to fuselage | Locked at `115°` X-frame |
| `gimbal_pitch` | `camera_mount` | `X` axis: `-90°` to `+35°` | `0°` level | Tilted `+20°` cruise |

## 5. Binary Acceptance Rubrics (Used by Phase 5 QA)
Every rubric must be objectively scoreable (`PASS` / `FAIL`) from renders or `bmesh` measurements:
- [ ] **R1 (Footprint)**: Overall bounding box matches `specs.md` within `±3%` on X, Y, Z.
- [ ] **R2 (Clearance)**: All 4 propeller/rotor discs maintain `>= 8 mm` radial clearance from fuselage and adjacent discs.
- [ ] **R3 (Connections)**: Zero floating sub-parts (`arm_*`, `motor_*`, `camera_*` physically seat against parent mounts with `<= 1 mm` gap).
- [ ] **R4 (Chirality)**: Left/right asymmetric pairs (`-l` / `-r`) are true sagittal mirrors, not rotated duplicates.
- [ ] **R5 (Silhouette & Blueprint Match)**: Orthographic renders match `03-visual-breakdown/blueprints/` and `model-sheets/` silhouette lines.
```

---

## Template 4: `02-description-breakdown/material-specs.md`

```markdown
# Material Specifications & Blender 5.x PBR Lookdev: {Display Name}

> **Physical Guardrails**:
> - `Metallic` is binary (`0.0` dielectric or `1.0` metal, except masked wear/rust transitions).
> - Keep dielectric `Base Color` within **30–50 sRGB** (dark floor) to **200–240 sRGB** (bright ceiling); never pure `0,0,0` or `255,255,255`.
> - Color spaces: `Base Color` / `Emissive` = `sRGB`; `Roughness` / `Metallic` / `Normal` / `AO` = `Non-Color` (linear).
> - **Blender 4.1–5.x `Principled BSDF` Compatibility**: `Musgrave Texture` is **removed**—use `ShaderNodeTexNoise` with `Normalize = False` (`Roughness`/`Lacunarity`). Use current socket names (`Subsurface Weight`, `Specular IOR Level`, `Coat Weight`, `Sheen Weight`) and guard every lookup with `if name in node.inputs:`.

| Material ID | Class | Base Color (sRGB) | Metallic | Roughness | IOR | Special BSDF Sockets & Procedural Nodes |
|---|---|---|---|---|---|---|
| `mat_alu_brushed` | Metal | `(215, 218, 222)` | `1.0` | `0.22–0.32` | `—` | `Anisotropic=0.7`, `TexCoord -> Mapping(X=1, Y=50) -> Noise -> Bump -> Normal` (requires tangents) |
| `mat_wood_oak` | Wood | `(138, 102, 68)` | `0.0` | `0.35–0.55` | `1.52` | Elongated `Mapping -> Noise(Distortion) -> Noise(Normalize=False) -> ColorRamp`, optional `Coat Weight=0.6` |
| `mat_rubber_tire` | Rubber | `(38, 40, 43)` | `0.0` | `0.78–0.88` | `1.52` | High-scale `Noise -> Bump(distance=0.002)` for micro-pebble grain |
| `mat_urethane_shell` | Urethane | `(196, 62, 48)` | `0.0` | `0.15–0.28` | `1.52` | `Coat Weight=1.0`, faint stretched `Noise -> Roughness` for molded flow |
| `mat_glass_lens` | Glass | `(240, 240, 240)` | `0.0` | `0.02` | `1.50` | `Transmission Weight=1.0`, `Specular IOR Level=0.5` (enable Eevee Screen Space Refractions if used) |
| `mat_foliage_leaf` | Grass/Foliage | `(65, 138, 52)` | `0.0` | `0.38–0.48` | `1.45` | `Subsurface Weight=0.2`, bright yellow-green `Subsurface Color`, `Sheen Weight=0.15` |
```

---

## Template 5: `05-qa-renders/qa-report.md`

```markdown
# Phase 5 QA Report: {Display Name}

- **Build Script Tag / Commit**: `04-modeling/scripts/build_all.py`
- **Blender Version**: `5.x`
- **Comparison Sheet (with Low-Clutter Blueprint Preview)**: `05-qa-renders/comparison_sheet_v1.png`
- **Recursive Target Cycles**: `0` (max `3`) -> `05-qa-renders/recursive-targets/`
- **Reviewer Model Tier**: `Gemini 4 Neon` / `Claude Opus 5.5`

## 1. Automated `bpy` / `bmesh` Pre-Render Gate (0 LLM Tokens)

| Check | Measured | Threshold / Rule | Status (`PASS/FAIL`) |
|---|---|---|---|
| Bounding Box (m) | `(..., ..., ...)` | Matches `manifest.json` ±3% | PASS / FAIL |
| Loose / Disconnected Islands | `...` | Expected `N` connected assemblies; `0` stray fragments | PASS / FAIL |
| Non-Manifold / Zero-Area Faces | `...` | `0` non-manifold edges (unless intentional open sheet) | PASS / FAIL |
| Outward Normals | `...` | 100% consistent outward winding | PASS / FAIL |
| Applied Transforms | `...` | All objects `Scale=(1,1,1)`, frozen rotations where required | PASS / FAIL |
| Unintended Interpenetration | `...` | `0` unintended overlaps > `0.5 mm` | PASS / FAIL |
| UV Padding & Texel Density | `...` | No overlaps, `8–16 px` margin, uniform density | PASS / FAIL |
| PBR Color Spaces & Albedo Bounds | `...` | `sRGB` vs `Non-Color`, dielectric `30–240` sRGB | PASS / FAIL |

## 2. VLM Binary Rubric & Recursive Delta Inspection

| Rubric ID | Criterion | Result (`PASS/FAIL`) | Visual Evidence / Delta Patch |
|---|---|---|---|
| `R1` | Overall footprint & proportions | PASS / FAIL | ... |
| `R2` | Component clearances | PASS / FAIL | ... |
| `R3` | Physical seating & joints | PASS / FAIL | ... |
| `R4` | Left/Right chirality | PASS / FAIL | ... |
| `R5` | Silhouette, blueprint edge match & materials | PASS / FAIL | ... |

## 3. Gate Decision
- **Verdict**: `APPROVED_FOR_EXPORT` | `REFINE_CODE` | `REFINE_SPEC` | `BACKTRACK_PHASE_{1|2|3|4}`
- **Next Action**: ...
```
