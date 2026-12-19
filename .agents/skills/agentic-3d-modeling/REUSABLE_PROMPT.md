# Agentic 3D Modeling Pipeline — Reusable Prompt & SOP

> Use **Section A** for concise `AGENTS.md` / `GEMINI.md` rules or quick prompts. Use **Section B** as the complete Phase 0–5 Standard Operating Procedure.

---

## Section A: Quick Drop-In Instructions

Copy and paste into your project's `AGENTS.md`, `GEMINI.md`, or system/task prompt:

```markdown
### 3D Modeling Pipeline Rules
For every 3D asset, follow this strict phase-gated workflow under `/3d/models/{category}/{model_slug}/` (e.g., `/3d/models/drones/{drone_model}/`):

**Paid/External Cost & ComfyUI Target Rules**: Before calling ANY paid or non-local API not hosted on a self-hosted ComfyUI setup (local or remote MCP/server) — including Gemini native paid APIs (`gemini-nano-banana-3`, `gemini-nano-banana-2.1`, `gemini-3-pro-image`, `gemini-omni-1.2-flash`, `veo-3.1`/`veo-3`, `lyria-3.5`/TTS) or external paid services (Ideogram cloud, ElevenLabs, fal.ai, cloud 3D meshers) — ALWAYS ask the user's explicit permission first (model/service, purpose, estimated count). Self-hosted ComfyUI (local or remote MCP/server, depending on the user's setup) does not require this paid-API cost gate; however, if project instructions do not specify whether to use a **Remote ComfyUI MCP/server** (if available) or a **Local ComfyUI setup** (if available), **ask the user's preference first** and save `comfyui_target` in `manifest.json`.

1. **Phase 1 (`01-research/`)**: For every model (even familiar categories like drones or vehicles), run online research first. Gather labeled reference images (`refs/`), material finish references (`materials/`), dimensions, and product specs (`specs.md`).
2. **Phase 2 (`02-description-breakdown/`)**: Decompose the asset into `L0 -> L1 -> L2` component parts, parent-child connections/joints, whole-model function, and binary rubrics (`bom-and-kinematics.md`), plus calibrated PBR target bounds (`material-specs.md`).
3. **Phase 3 (`03-visual-breakdown/`)** (strict chain order):
   - `dictionaries/{L0-whole,L1-assemblies,L2-subcomponents}/`: Generate exploded labeled visual dictionaries (`L0` whole -> `L1` assemblies -> `L2` sub-components packed 3–6 parts/sheet along real joint boundaries).
   - `material-studies/`: Generate flat-lit `~5500K` studio material swatch cards per material class.
   - `studio/`: Chain `01-research/` + `02-description-breakdown/` + `dictionaries/` + `material-studies/` to generate neutral, shadowless studio shots.
   - `blueprints/`: Generate 2D orthographic CAD line-art *ahead of* shaded model sheets so structural lines, centerlines, and proportions lock first.
   - `model-sheets/`: Chain all prior references + `studio/` + `blueprints/` to generate orthographic multi-view 3D model sheets (generate top/bottom separately via image-to-image to prevent 3/4 tilt).
4. **Phase 4 (`03-visual-breakdown/motion-frames/` & conditional `04-modeling/audio/`)**:
   - `motion-frames/` (when applicable for articulated/moving/rigged assets): Generate reference animations and extract stamped interval snapshots + contact sheets via `ffmpeg`.
   - `audio/` (ONLY when user-requested or clearly appropriate — interactive vehicles, drones, machinery, characters; skip for static props): Generate Foley/ambient loops via self-hosted ComfyUI (MMAudio/TangoFlux/Stable Audio Open) or approved Gemini/external APIs, normalized to `-16 LUFS` (`.wav`/`.ogg`).
   - **Image/Video Generation Policy**: If using the Gemini API / CLI (after explicit Cost-Gate approval), attempt latest **Nano Banana** (`gemini-nano-banana-3` flagship with native alpha, `svg_layering`, hard-mask editing, depth/normal maps; or `gemini-nano-banana-2.1` / `gemini-3-pro-image`) for images and latest **Veo / Gemini Omni** (`gemini-omni-1.2-flash` / `veo-3.1` / `veo-3`) for video first (verify live IDs via `gemini-api models list`). Retry failures up to **3 times** with spaced/exponential backoff (`429` cooldown vs `503` transient; never retry `400`/`403`). If Gemini is not used (or lacks approval) or fails after 3 retries, fall back to **ComfyUI** (ask the user whether to use **Remote ComfyUI MCP/server** vs. **Local ComfyUI** if unclear from project instructions), preferring text/editing-capable models (Ideogram, Qwen-Image, Flux Kontext / FLUX.2 for images; Wan2.2 / HunyuanVideo for video).

**Hard Pre-Modeling Gate**: AI agents MUST NOT begin 3D modeling until Phases 1–4 (`01-research`, `02-description-breakdown`, `03-visual-breakdown/*`) are complete and verified.

5. **Phase 5 (`04-modeling/` & `05-qa-renders/`)**:
   - **Tiered Agent Routing**: Use quicker models (**Gemini 4 Hydrogen** / **Claude Sonnet 5.5**) for blockout/rough prototyping, and stronger models (**Gemini 4 Neon** / **Claude Opus 5.5**) for ironing out, positioning, detailing, Blender 5.x PBR shaders (`No Musgrave Texture`), rigging, and QA.
   - **Build & QA Discipline**: Keep modular `bpy` scripts + JSON specs as source of truth (`1 BU = 1m`, parent-relative sockets, Z-up to Y-up); run zero-token `bpy`/`bmesh` geometry checks before rendering a single combined comparison sheet with **low-clutter blueprint edge previews** (Freestyle `crease_angle` / `GP_LINEART` or Three.js `EdgesGeometry`, never dense triangle wireframes). Optionally run up to 3 bounded `Camera-Locked Render -> Same-Angle Idealized Edit Target -> 3-Up VLM Delta Critique` cycles cross-checked against BOM.
   - **Backtrack Rule**: If agents get stuck during modeling, backtrack to Phases 1–4 as needed to gather more research, revise component/material specs, or regenerate/edit visual references before resuming 3D work.
```

---

## Section B: Full Pipeline SOP

### Path Convention & Directory Layout
Create one workspace directory per asset under `/3d/models/{category}/{model_slug}/` (for example, `/3d/models/drones/fpv-cinewhoop-5in/`):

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

### Mandatory Paid / External-Model Cost Permission Gate
Before calling ANY non-local / paid service not hosted on a self-hosted ComfyUI setup (local or remote MCP/server) — including **Gemini paid APIs** (`gemini-nano-banana-3`, `gemini-nano-banana-2.1`, `gemini-3-pro-image`, `gemini-3.1-flash-lite-image`, `gemini-omni-1.2-flash`, `veo-3.1`/`veo-3`, `genie-4`, `lyria-3.5`, `gemini-3.8-flash-tts`) or external paid APIs (**Ideogram** cloud, **ElevenLabs**, **fal.ai**, cloud 3D meshers) — **ask the user's explicit permission first** with model/service, purpose, and estimated generation count, and log approval in `manifest.json`. Both self-hosted ComfyUI options (**Remote ComfyUI MCP/server** and **Local ComfyUI**) run freely without this paid-API cost gate; if project instructions do not clearly specify which ComfyUI target to use, check what is available and **ask the user's preference first** (`local` vs. `remote`).

---

### Phase 0: Initialize Workspace
1. Determine `{category}` (e.g., `drones`, `vehicles`, `characters`, `props`) and `{model_slug}` (lowercase hyphenated, e.g., `{drone_model}`).
2. Create the directory tree above and initialize `manifest.json` (`1 BU = 1m`, target bbox, `asset_type`, `phase_gates`, `paid_api_approvals: []`, `recursive_refinement_cycles: 0`).

---

### Phase 1: Online Research & Reference Gathering (`01-research/`)
1. **Run online research first**: For every model (even familiar categories like drones or vehicles), search for official datasheets, CAD/dimensional drawings, teardown photos, material finishes, and multi-angle product references.
2. **Label and organize**: Save labeled angles under `01-research/refs/` (`ref_01_top_ortho.jpg`) and material references under `01-research/materials/`.
3. **Document specs**: Record real-world dimensions, tolerances, material notes, URLs, and confidence levels in `01-research/specs.md`.
4. **Gate 1**: Verify `specs.md` defines overall bounding dimensions and multi-angle coverage (`front`, `side`, `rear`, `top/bottom`).

---

### Phase 2: Component & Material Breakdown (`02-description-breakdown/`)
1. **Decompose into `L0 -> L1 -> L2` parts**: Build the BOM in `02-description-breakdown/bom-and-kinematics.md` using parent-relative socket coordinates (never raw world coordinates), mounting interfaces, whole-system function, degrees of freedom, symmetric `-l`/`-r` pairs, and binary acceptance rubrics.
2. **Calibrate material specs**: Document physical PBR targets in `02-description-breakdown/material-specs.md` (binary `Metallic` `0/1`, dielectric `Base Color` within `30–240` sRGB, roughness, IOR, anisotropy/SSS/clearcoat, and Blender 5.x `Principled BSDF` socket notes — no `Musgrave Texture`).
3. **Gate 2**: Confirm every BOM part has a parent, mounting method, proportion, and binary rubric, and every material class has calibrated bounds.

---

### Phase 3: Chained Visual Breakdown (`03-visual-breakdown/`)

#### Visual Generation Routing, Retry & Fallback Policy
1. **Primary (Gemini API / CLI — after Cost-Gate approval)**:
   - **Images**: Latest **Nano Banana** — `gemini-nano-banana-3` (flagship 1K–8K, `thinking_level`, native transparent PNGs, 3–6 layer decomposition, `svg_layering` for blueprints/dictionaries, binary hard-mask editing, depth/normal perception), `gemini-nano-banana-2.1` (high-efficiency editing/multi-ref/typography), `gemini-3-pro-image` (4K studio layouts), or `gemini-3.1-flash-lite-image` (fast single-turn). Verify live IDs via `gemini-api models list` *(legacy `imagen-4.0-generate` and `imagen-3` are shut down)*.
   - **Video**: Latest **Veo / Gemini Omni** — `gemini-omni-1.2-flash` (up to 15s, 6 ref images, native audio) or `veo-3.1` / `veo-3` (native audio on).
2. **Retry Policy (Up to 3 Retries)**: Retry up to **3 times** with capped exponential backoff + jitter (`4s -> 10s -> 22s`); distinguish `429 RESOURCE_EXHAUSTED` (wait ≥15s or rotate key) from `503 UNAVAILABLE`; never retry `400`/`403`.
3. **Fallback / Self-Hosted Default (ComfyUI — Local or Remote)**: If Gemini is not used (or lacks approval) or fails after 3 retries, fall back to **ComfyUI** — **if project instructions don't specify Remote ComfyUI MCP/server vs. Local ComfyUI**, check which are available and **ask the user's preference first**, saving `comfyui_target` in `manifest.json`. Prefer text/editing models (**Ideogram** 3+, **Qwen-Image**, **Flux Kontext / FLUX.2**; **Wan2.2 / HunyuanVideo**; **MMAudio / TangoFlux / Stable Audio Open**). Step down precision (`fp16` -> `fp8_scaled`/`GGUF`) or resolution (`720p` -> `480p`) on VRAM OOM.

#### Chained Substeps (Update `manifest.json` After Each)
- **3a `dictionaries/{L0-whole,L1-assemblies,L2-subcomponents}/`**: Generate `L0` whole-model and `L1` assembly exploded sheets; expand to `L2` only for high-complexity/articulated `L1` assemblies along real joint boundaries, packed **3–6 parts per sheet**. Use quoted labels, `#808080` background, and leader lines; edit typos rather than re-rolling.
- **3b `material-studies/`**: Generate flat-lit `~5500K` studio material swatch cards per class (metal, wood, rubber, urethane, glass, foliage) paired with `material-specs.md`.
- **3c `studio/`**: Chain `01-research/` + `02-description-breakdown/` + `dictionaries/` + `material-studies/` to generate shadowless `~5500K` studio shots (`#D9D9D9` background, `10–15%` margin, zero drop shadows/hotspots).
- **3d `blueprints/`**: **Before `model-sheets/`**, generate 2D orthographic CAD line-art (crisp black-on-white ControlNet-ready vector linework + centerlines/hidden dashed lines, or cyanotype blueprint) so proportions and bores lock before shading.
- **3e `model-sheets/`**: Chain `studio/` + `blueprints/` + `material-studies/` + `dictionaries/` to generate 4-view orthographic turnarounds (`front`, `back`, `left`, `right`). Generate **top** and **bottom** separately via image-to-image anchored to `blueprints/` and front/side views to prevent 3/4 tilt.

---

### Phase 4: Motion Frames & Conditional Audio (`motion-frames/` & `04-modeling/audio/`)
1. **Motion Frames (`03-visual-breakdown/motion-frames/`)**: *For articulated/moving parts or 360° turntables (mark `n/a` only for static props).* Generate reference animations from `studio/` and `model-sheets/` and extract stamped interval snapshots + 4x4 contact sheets via `ffmpeg` (`fps=2` for 4–8s contact sheets; on Windows PowerShell pass `fontfile='C\:/Windows/Fonts/arial.ttf':` to avoid Fontconfig errors).
2. **Conditional Audio (`04-modeling/audio/`)**: *ONLY when requested by the user OR clearly appropriate (interactive vehicles, drones, machinery, characters — skip for static decorative props).* Use self-hosted ComfyUI (**MMAudio**, **TangoFlux**, **Stable Audio Open**, **AudioLDM 2**) or, with Cost-Gate approval, extract native audio (`ffmpeg -vn`) from `gemini-omni-1.2-flash`/`veo-3.1`, generate with `lyria-3.5`/`gemini-3.8-flash-tts`, or ElevenLabs/`fal.ai`. Apply 2-pass `-16 LUFS` `loudnorm`, `acrossfade` seamless loop trimming, and export `.wav` (one-shot) / `.ogg` (loops).
3. **Hard Pre-Modeling Gate**: Verify all Phases 1–4 artifacts exist and pass alignment/readability checks; set `pre_modeling_gate: "passed"` in `manifest.json` before unlocking Phase 5.

---

### Phase 5: Tiered Modeling, Low-Clutter Blueprint QA & Recursive Self-Improvement (`04-modeling/` & `05-qa-renders/`)

#### Hybrid Approach & Deterministic Script Architecture
- **Procedural `bpy` Code-First** (drones, mechanical, hard-surface) vs **AI Mesh + Headless `bpy` Cleanup** (organic sculpts or hidden-side `.glb` cross-validation). Store modular `bpy` scripts + JSON specs under `04-modeling/scripts/`; treat `.blend` as a build artifact (`1 BU = 1m`, parent-relative sockets, Z-up to Y-up, sagittal `-l`/`-r` mirroring).
- **Blender 5.x PBR Guardrails**: Never use removed `Musgrave Texture` (use `Noise Texture` with `Normalize = False`); use `Subsurface Weight`, `Specular IOR Level`, `Coat Weight`, `Sheen Weight`.

#### Tiered Model Routing
- **Quicker Tier** (**Gemini 4 Hydrogen** / **Claude Sonnet 5.5**): Blockout passes and rough primitive prototyping (`04-modeling/blockout/`).
- **Stronger Tier** (**Gemini 4 Neon** / **Claude Opus 5.5**): Ironing out proportions, exact positioning, detailing, shaders/UVs, rigging (`04-modeling/{detailing,materials,rigging}/`), and VLM QA critique.
- **Zero-Token Pre-Render Gate**: Headless `bpy`/`bmesh` verifies bbox, island count, manifoldness, normals, applied transforms, penetration, UVs, and PBR color spaces before rendering.

#### Low-Clutter Blueprint Preview & Recursive VLM Delta Loop
- Package **one combined comparison sheet** (`05-qa-renders/comparison_sheet_vN.png`) pairing reference sheets with multi-view renders and a **low-clutter blueprint edge preview** (silhouette + sharp/crease edges only via Blender 5.x `Freestyle` `crease_angle` / `GP_LINEART`, or Three.js `EdgesGeometry`—never dense triangle wireframes).
- **Recursive Self-Improvement Loop (`<= 3` cycles)**: Render from locked canonical cameras -> generate a **same-angle idealized edit target** (`05-qa-renders/recursive-targets/`) using self-hosted ComfyUI (Flux Kontext / Qwen-Image-Edit) or approved Nano Banana -> run a **3-Up VLM Delta Critique** (`[Current Render | Idealized Target | Original Ref]`) -> apply `bpy`/shader patches. Reject any target detail contradicting the BOM, lock geometry before material cycles, and stop after max 3 cycles or 2 cycles with zero rubric gain.

#### Backtrack Protocol
If agents get stuck or fail the same binary rubric twice, **stop modeling and backtrack to Phases 1–4** (`01-research/`, `02-description-breakdown/`, `dictionaries/`, `material-studies/`, `studio/`, `blueprints/`, `model-sheets/`, or `motion-frames/`), log the reason in `manifest.json`, fix upstream, re-pass the Pre-Modeling Gate, and resume Phase 5.
