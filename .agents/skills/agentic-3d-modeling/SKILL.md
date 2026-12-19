---
name: agentic-3d-modeling
description: >-
  Structured, phase-gated 3D asset production workflow for AI agents. Use this
  skill whenever researching, specifying, visually decomposing, modeling,
  texturing, rigging, adding audio to, or QA-reviewing 3D models in Blender/Three.js.
---

# Agentic 3D Modeling Pipeline

Follow this strict Phase 0–5 workflow under `/3d/models/{category}/{model_slug}/` (for example, `/3d/models/drones/{drone_model}/`). **No 3D modeling or `bpy` code generation may begin until Phases 1–4 pass the Pre-Modeling Gate.**

## Detailed References

Load these references on demand as you reach each stage:
- Folder layout & copy-paste templates (`manifest.json`, `specs.md`, `bom-and-kinematics.md`, `material-specs.md`, `qa-report.md`): [references/folder-and-templates.md](./references/folder-and-templates.md)
- Mandatory Paid-API Cost Gate, live Gemini catalog & self-hosted ComfyUI fallback, L0–L2 dictionaries, material studies, 2D blueprints, `ffmpeg` motion frames & audio: [references/visual-pipeline.md](./references/visual-pipeline.md)
- Hybrid `bpy`/AI-mesh architecture, Blender 5.x shader guardrails, low-clutter blueprint preview, recursive VLM delta loop & backtrack matrix: [references/modeling-and-qa.md](./references/modeling-and-qa.md)

---

## Folder Layout

```text
/3d/models/{category}/{model_slug}/
├── manifest.json
├── 01-research/
│   ├── specs.md
│   ├── materials/
│   └── refs/
├── 02-description-breakdown/
│   ├── bom-and-kinematics.md
│   └── material-specs.md
├── 03-visual-breakdown/
│   ├── dictionaries/{L0-whole,L1-assemblies,L2-subcomponents}/
│   ├── material-studies/
│   ├── studio/
│   ├── blueprints/
│   ├── model-sheets/
│   └── motion-frames/
├── 04-modeling/{blockout,detailing,materials,rigging,audio,scripts,exports}/
└── 05-qa-renders/
    ├── recursive-targets/
    └── qa-report.md
```

---

## Mandatory Paid / External-Model Cost Permission Gate

Before calling **ANY non-local or paid API not hosted on a self-hosted ComfyUI setup (local or remote MCP/server)** — including Gemini paid APIs (`gemini-nano-banana-3`, `gemini-nano-banana-2.1`, `gemini-3-pro-image`, `gemini-3.1-flash-lite-image`, `gemini-omni-1.2-flash`, `veo-3.1`/`veo-3`, `genie-4`, `lyria-3.5`, `gemini-3.8-flash-tts`) or external paid services (**Ideogram** cloud, **ElevenLabs**, **fal.ai**, cloud 3D meshers) — **ALWAYS ask the user's explicit permission first** (listing model/service, purpose, and estimated generation count), then log approval in `manifest.json` (`paid_api_approvals`). Self-hosted ComfyUI workflows (local or remote) do not require this gate unless the self-hosted server is unavailable.

---

## Phase Workflow & Hard Gates

### Phase 0: Initialize Workspace
1. Set `{category}` (e.g., `drones`) and `{model_slug}` (lowercase hyphenated).
2. Create the directory layout above and populate `manifest.json` from [references/folder-and-templates.md](./references/folder-and-templates.md) (`1 BU = 1m`, asset type: `hard-surface | organic | articulated`, all phase gates `pending`).
- **Verify**: `manifest.json` parses as valid JSON and all Phase 1–5 directories exist.

### Phase 1: Online Research (`01-research/`)
1. For every model (even familiar categories like drones or vehicles), run online research first (`search_web` / datasheets / teardowns) before generating any visuals or geometry.
2. Save labeled reference images under `01-research/refs/` (`ref_NN_view_part.ext`) and surface/finish references under `01-research/materials/`.
3. Record real-world dimensions, tolerances, material notes, URLs, and confidence levels in `01-research/specs.md`.
- **Verify**: `specs.md` defines overall bounding dimensions and multi-angle coverage (`front`, `side`, `rear`, `top/bottom`). Mark `phase_1_research: "passed"` in `manifest.json`.

### Phase 2: Component & Material Breakdown (`02-description-breakdown/`)
1. Decompose the model into `L0 -> L1 -> L2` parts, parent-relative sockets/offsets, joint DoFs, symmetric `-l`/`-r` pairs, whole-system function, and binary acceptance rubrics in `02-description-breakdown/bom-and-kinematics.md`.
2. Record physical PBR targets (linear dielectric albedo bounds `30–240` sRGB, binary metallic `0/1`, roughness, IOR, anisotropy/SSS/clearcoat, Blender 5.x `Principled BSDF` socket notes) in `02-description-breakdown/material-specs.md`.
- **Verify**: Every BOM part has a parent, mounting method, proportion, and binary rubric; every material class has calibrated bounds. Mark `phase_2_breakdown: "passed"` in `manifest.json`.

### Phase 3: Chained Visual Breakdown (`03-visual-breakdown/`)
Execute in strict chain order using [references/visual-pipeline.md](./references/visual-pipeline.md), updating `manifest.json` after each substep:
1. **`dictionaries/{L0-whole,L1-assemblies,L2-subcomponents}/`**: Generate exploded labeled dictionaries using text-accurate models, quoted labels, `#808080` background, and leader lines. Expand to `L2` only on high-complexity/articulated `L1` assemblies along real joint boundaries, packed **3–6 parts per sheet**. Fix typos via edit/inpaint. Mark `phase_3a_dictionaries: "passed"`.
2. **`material-studies/`**: Generate flat-lit `~5500K` studio material swatch cards per material class (metal, wood, rubber, urethane, glass, foliage) matching `material-specs.md`. Mark `phase_3_material_studies: "passed"`.
3. **`studio/`**: Chain `01-research/` + `02-description-breakdown/` + `dictionaries/` + `material-studies/` to generate shadowless `~5500K` studio shots (`10–15%` margin, zero hotspots/drop shadows). Mark `phase_3b_studio: "passed"`.
4. **`blueprints/`**: **Ahead of `model-sheets/`**, generate crisp 2D orthographic CAD line-art (black-on-white for ControlNet/AI conditioning, or cyanotype for spec callouts) so structural lines, centerlines, and bore/joint proportions lock first. Mark `phase_3_blueprints: "passed"`.
5. **`model-sheets/`**: Chain `studio/` + `blueprints/` + `material-studies/` + `dictionaries/` to generate orthographic turnarounds (`front`, `back`, `left`, `right`). Generate **top** and **bottom** separately via image-to-image anchored to `blueprints/` and front/side views to prevent 3/4 tilt. Mark `phase_3c_model_sheets: "passed"`.

### Phase 4: Motion Frames & Conditional Audio (`motion-frames/` & `04-modeling/audio/`)
1. **Motion Frames (`03-visual-breakdown/motion-frames/`)**: *Run for articulated/moving assets or 360° turntables (mark `phase_4_motion_frames: "n/a"` only for strictly static props).* Generate reference animations and extract stamped frames + contact sheet via `ffmpeg` (on Windows PowerShell, pass `fontfile='C\:/Windows/Fonts/arial.ttf':` to avoid Fontconfig errors; on Linux/macOS, omit or point to a system TTF). Mark `phase_4_motion_frames: "passed"`.
2. **Conditional Audio (`04-modeling/audio/`)**: *Generate ONLY when user-requested OR clearly appropriate (interactive vehicles, drones, machinery, characters — mark `phase_4_audio: "n/a"` for static decorative props).* Prefer free self-hosted ComfyUI (**MMAudio**, **TangoFlux**, **Stable Audio Open**, **AudioLDM 2**), or — after Cost-Gate approval — extract native audio (`ffmpeg -vn`) from `gemini-omni-1.2-flash`/`veo-3.1`, use `lyria-3.5`/`gemini-3.8-flash-tts`, or ElevenLabs/`fal.ai`. Normalize (`-16 LUFS` 2-pass `loudnorm`), trim seamless loops (`acrossfade`), and export `.wav`/`.ogg`.

#### Visual Generation Routing & Retry Policy
- **Primary (Gemini API / CLI — after Cost-Gate approval)**: Attempt latest **Nano Banana** (`gemini-nano-banana-3` for flagship 1K–8K, native alpha transparency, `svg_layering` for blueprints/dictionaries, hard-mask editing, and depth/normal perception; `gemini-nano-banana-2.1` for fast multi-ref/conversational editing; `gemini-3-pro-image` for 4K studio layouts; verify IDs with `gemini-api models list`) and latest **Veo / Gemini Omni** (`gemini-omni-1.2-flash`, `veo-3.1`/`veo-3`). Retry failures up to **3 times** with spaced exponential backoff + jitter (`429` ≥15s cooldown vs `503` transient; never retry `400`/`403`).
- **Fallback / Self-Hosted Default (ComfyUI — Local or Remote)**: If Gemini is not used, lacks approval, or fails after 3 retries, route to **ComfyUI** (whether local or remote MCP/server depending on the user's setup, self-hosted ComfyUI is exempt from the Paid/External Cost Gate). **If project instructions do not clarify which ComfyUI backend to use**, check what is available and **ask the user** whether their setup uses a **Local ComfyUI** or **Remote ComfyUI MCP/server** backend, then save `visual_backends.comfyui_target` (`"local" | "remote" | "none"`) in `manifest.json`. Prefer text/editing models (**Ideogram** 3+, **Qwen-Image**, **Flux Kontext / FLUX.2**; **Wan2.2 / HunyuanVideo**; **MMAudio / TangoFlux / Stable Audio Open**).

#### HARD PRE-MODELING GATE
- **Verify**: `specs.md`, `bom-and-kinematics.md`, `material-specs.md`, and verified outputs in `dictionaries/`, `material-studies/`, `studio/`, `blueprints/`, `model-sheets/` (plus `motion-frames/` if applicable) exist and align cleanly; `manifest.json` records `pre_modeling_gate: "passed"`. **Do NOT enter Phase 5 until this gate passes.**

### Phase 5: Tiered Modeling, Low-Clutter Blueprint QA & Recursive Self-Improvement
Follow [references/modeling-and-qa.md](./references/modeling-and-qa.md):
1. **Tiered Model Routing**:
   - **Quicker models** (**Gemini 4 Hydrogen** / **Claude Sonnet 5.5**): Blockout (`04-modeling/blockout/`) and rough primitive prototyping.
   - **Stronger models** (**Gemini 4 Neon** / **Claude Opus 5.5**): Positioning, detailing, Blender 5.x PBR shaders/UVs (`No Musgrave Texture`), rigging (`04-modeling/{detailing,materials,rigging}/`), and VLM QA.
2. **Script-First & Pre-Render Gate**: Keep modular `bpy` scripts (`04-modeling/scripts/`) + JSON specs as source of truth (`1 BU = 1m`, parent-relative sockets, Z-up to Y-up `.glb`/`.fbx`). Run zero-token `bmesh` checks before rendering.
3. **Low-Clutter Blueprint Preview & Recursive VLM Loop**: Render **one combined comparison sheet** (`05-qa-renders/`) featuring clean **silhouette + sharp/crease edges** (Blender 5.x `Freestyle` `crease_angle` / `GP_LINEART`, or `THREE.EdgesGeometry` in Three.js—never dense triangle wireframes). Optionally run up to **3 cycles** of `Camera-Locked Render -> Same-Angle Idealized Edit Target (recursive-targets/) -> 3-Up VLM Delta Critique`, cross-checked against BOM to block hallucinations.

### Backtrack Protocol
If agents get stuck or fail the same rubric twice, **stop modeling and return to Phases 1–4** per the backtrack table in [references/modeling-and-qa.md](./references/modeling-and-qa.md), update `manifest.json`, re-verify the Pre-Modeling Gate, and resume Phase 5.
