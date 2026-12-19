# Chained Visual Generation, Cost Gate & Audio Pipeline

Generate Phases 3–4 sequentially so structural lines, materials, and proportions lock before shaded turnarounds:
`01-research` + `02-description-breakdown` → `dictionaries/{L0,L1,L2}/` → `material-studies/` → `studio/` → `blueprints/` → `model-sheets/` → `motion-frames/` & conditional `04-modeling/audio/`.

---

## 1. Mandatory Paid / External-Model Cost Permission Gate

**CRITICAL RULE**: Before calling ANY non-local or paid API NOT hosted on a self-hosted ComfyUI setup (local or remote MCP/server), **STOP and ask the user's explicit permission first**, stating the exact model/service, purpose, and estimated generation count.

| Backend Tier | Services / Models | Cost Gate Required? | Notes |
|---|---|---|---|
| **Self-Hosted ComfyUI (Local OR Remote MCP/Server)** | Flux Kontext / FLUX.2, Qwen-Image, Wan2.2, HunyuanVideo, MMAudio, TangoFlux, Stable Audio Open, AudioLDM 2, TRELLIS | **No** (free/self-hosted) | **Ask user preference (`remote-mcp` vs `local`)** if both may exist and project instructions don't specify |
| **Gemini Paid APIs (`gemini-api` / GenAI SDK)** | `gemini-nano-banana-3`, `gemini-nano-banana-2.1`, `gemini-3-pro-image`, `gemini-3.1-flash-lite-image`, `gemini-omni-1.2-flash`, `veo-3.1`/`veo-3`, `genie-4`, `lyria-3.5`, `gemini-3.8-flash-tts` | **YES — Ask First** | Log approval in `manifest.json` (`paid_api_approvals`) |
| **External Paid APIs** | **Ideogram** cloud API, **ElevenLabs SFX**, **fal.ai**, cloud 3D meshers (Tripo/Meshy/Rodin cloud) | **YES — Ask First** | Never call silently without user sign-off |

---

## 2. Authoritative Gemini Media Catalog, Retry & Fallback Policy

### Tier 1: Gemini API / CLI (After Cost-Gate Approval)
Verify live IDs anytime with `gemini-api models list` *(legacy `imagen-4.0-generate` and `imagen-3` are shut down)*:
- **Images (Nano Banana)**:
  - `gemini-nano-banana-3` (*Nano Banana 3*): flagship multimodal image generator/editor (Interactions API recommended + `generateContent`; `minimal`/`medium`/`high` `thinking_level`; `1K`–`8K` + `image_config.task: "upscale"`). Key 3D superpowers: native RGBA alpha (`background: "transparent"`), 3–6 layer decomposition, editable vector SVG output (`task: "svg_layering"` for blueprints/dictionaries), binary PNG hard-mask editing (`reference_type: "base_image"` + `"mask"`), and promptable **3D surface normal / metric depth / segmentation** maps.
  - `gemini-nano-banana-2.1` (*Nano Banana 2.1*, GA): high-efficiency generation, conversational editing, typography, multi-turn consistency, and search grounding (`1K`/`2K`/`4K`, panoramic ratios; replaces deprecated `gemini-3.1-flash-image`).
  - `gemini-3-pro-image` (*Nano Banana Pro*): reasoning-core engine for studio-quality 4K visuals, complex multi-panel layouts, and dense callout text (`gemini-api image` CLI uses `--image-size 2K`/`4K` and has no `--thinking-level` flag; pass `image_size="2K"` / `thinking_level="high"` via Python SDK or `--body` when needed).
  - `gemini-3.1-flash-lite-image` (*Nano Banana 2 Lite*): fastest/cheapest single-turn generation only (not for multi-ref or multi-turn editing).
- **Video (with Native Audio)**:
  - `gemini-omni-1.2-flash` (*Gemini Omni 1.2 Flash*, GA): up to 15s video gen & conversational editing (3–10s first/last-frame interpolation, extension up to 30s), up to 6 ref images, **native synchronized audio** (`gemini-omni-1.1-flash` auto-routes to `1.2`).
  - `veo-3.1` / `veo-3.1-fast` / `veo-3.1-lite` (Preview) & `veo-3` / `veo-3-fast` (Stable): Text/Image/Video-to-Video (720p/1080p/4K, 24fps, 4/6/8s) with **native audio always on**.
  - `genie-4` (GA): real-time interactive 24fps 16:9 world simulation + 48kHz stereo audio (SDK only).
- **Audio**:
  - Speech/TTS: `gemini-3.8-flash-tts` (24 kHz WAV, single/multi-speaker, `<...>` vocal bursts).
  - Music/Soundscapes: `lyria-3.5` (44.1 kHz stereo from text or up to 10 ref images) & `lyria-realtime-exp`.
  - Isolated SFX/Foley: Gemini has no standalone SFX endpoint—extract native audio from `gemini-omni-1.2-flash`/`veo-3.1` (`ffmpeg -vn`), use self-hosted ComfyUI, or ask permission for ElevenLabs/`fal.ai`.

### Tier 2: Spaced Retry Policy (Up to 3 Retries)
On Gemini failure, retry **up to 3 times** with capped exponential backoff + jitter:

| Attempt | Delay Strategy | `429 RESOURCE_EXHAUSTED` (Quota/RPM) | `503 UNAVAILABLE` (Backend Saturation) | `400` / `403` |
|---|---|---|---|---|
| Retry 1 | `4s` + `0.2–1.0s` jitter | Wait **≥15s** (or rotate key) | `4s` + jitter | **Do NOT retry** (fix payload or fall back) |
| Retry 2 | `10s` + `0.2–1.0s` jitter | Wait **≥25s** | `10s` + jitter | — |
| Retry 3 | `22s` + `0.2–1.0s` jitter | Wait **≥40s** -> fall back on fail | `22s` + jitter -> fall back on fail | — |

### Tier 3: Fallback / Self-Hosted ComfyUI (Remote MCP vs. Local Setup)
If Gemini is not being used (or lacks cost-gate approval), OR fails after 3 retries:
1. **Resolve ComfyUI Backend Preference**: If project instructions do not explicitly say whether to use a **Remote ComfyUI MCP/server** or a **Local ComfyUI setup**, check which endpoints/installations are available and **ask the user's preference** before submitting ComfyUI jobs (or skip ComfyUI if unavailable/under maintenance). Record the answer in `manifest.json` (`visual_backends.comfyui_target`: `"remote-mcp" | "local" | "none"`) so later phases don't re-ask.
2. **Preferred Models**:
   - **Images / Editing**: **Ideogram** 3+ (if approved/hosted), **Qwen-Image** (~35–40 steps, balanced CFG/APG), or **Flux Kontext / FLUX.2**.
   - **Video**: **Wan2.2** or **HunyuanVideo** (first/last-frame or image-conditioned).
   - **Audio**: **MMAudio** (video-to-audio Foley), **TangoFlux** (44.1 kHz stereo up to 30s), **Stable Audio Open**, or **AudioLDM 2**.
3. **OOM / Node Step-Down**: On `CUDA out of memory` or missing nodes, step down weights (`fp16` → `fp8_scaled` / `GGUF`) or resolution (`720p` → `480p`), validating workflow JSON before re-submitting.

---

## 3. Step 3a: Granular Multi-Level Visual Dictionaries (`03-visual-breakdown/dictionaries/`)

Decompose recursively along real physical joint/disassembly boundaries—never mid-surface:
- **`L0-whole/`**: Whole-model exploded diagram showing envelope and major spatial proportions (`L0_whole_model.png`).
- **`L1-assemblies/`**: Primary functional clusters (e.g., `L1_doors.png`, `L1_front_bumper.png`, `L1_wheel_assembly.png`, `L1_chassis_internals.png`).
- **`L2-subcomponents/`**: Expand **only** high-complexity, articulated, or hero `L1` assemblies. **Sheet-Packing Rule**: Pack **3–6 related sub-parts onto one shared `L2` sheet** (e.g., `L2_wheel_tire_rim_rotor.png`, `L2_hinge_strut_torsion.png`) instead of generating separate images per bolt. Keep simple flat housings at `L1`.

### Prompting & CLI Rules
- Use spatial axis separation (`"exploded along vertical/radial axis"`), `"solid matte neutral #808080 background"`, **double-quoted exact labels** (`"CARBON TOP PLATE"`), `"thin crisp white leader lines with circular terminal dots"`, and `"non-overlapping sans-serif labels"`.
- **Edit, don't re-roll**: Fix single typos or crossed leader lines via conversational editing or binary hard-mask editing (`gemini-nano-banana-3` `base_image`+`mask`, `gemini-nano-banana-2.1`, or `Flux Kontext`). With `gemini-nano-banana-3`, you can also use `image_config.task: "svg_layering"` or layer decomposition to keep labels editable.

```powershell
gemini-api image "Technical exploded isometric diagram of ..." `
  -m gemini-nano-banana-3 `
  -i "01-research/refs/ref_01_front.jpg" -i "01-research/refs/ref_02_side.jpg" `
  --aspect-ratio 16:9 --image-size 2K `
  --out "03-visual-breakdown/dictionaries/L0-whole/L0_whole_model.png"
```

**Verify**: All BOM parts are legibly spelled, leader lines terminate on exact components, and `L2` expansion stays strictly within budget (3–6 callouts/sheet).

---

## 4. Step 3b: Material Studies (`03-visual-breakdown/material-studies/`)

Generate one shadowless `~5500K` Material Study Swatch Card per primary material class (`mat_study_metal.png`, `mat_study_wood.png`, `mat_study_rubber.png`, `mat_study_urethane.png`, `mat_study_glass.png`, `mat_study_foliage.png`) paired with `02-description-breakdown/material-specs.md`:
- **Prompt**: `"Orthographic flat-lit ~5500K studio material swatch sphere and flat sample tile of {MATERIAL_NAME} ({FINISH_AND_GRAIN_DETAILS}), neutral #808080 background, macro surface texture detail, zero harsh glare or drop shadows"`.
- **Optional Normal/Depth Perception (`gemini-nano-banana-3`)**: When studying textured surfaces (wood grain, tire tread, foliage), prompt `gemini-nano-banana-3` for aligned surface-normal or metric-depth maps as micro-detail references.
- **Verify**: Specular response, grain direction, and color fall within `material-specs.md` linear albedo bounds (`30–240` sRGB for dielectrics).

---

## 5. Step 3c: Neutral Studio Reference Shots (`03-visual-breakdown/studio/`)

Chain `01-research/` + `02-description-breakdown/` + `dictionaries/` + `material-studies/` as references:
- **Prompt**: `"flat shadowless studio softbox lighting, ~5500K neutral white balance, zero specular hotspots, no drop shadows or contact shadows, solid neutral light-gray #D9D9D9 background, 10-15% uniform margin around silhouette"`.
- **Transparent Cutout Option (`gemini-nano-banana-3`)**: Pass `background: "transparent"` (RGBA PNG) when generating clean studio cutouts for direct 3D reconstruction or compositing onto `#D9D9D9`.
- Generate `studio_01_front_3q.png`, `studio_02_rear_3q.png`, and detail close-ups (`studio_03_underside.png`). Delight/alpha-isolate real photos if shadows are baked in.

---

## 6. Step 3d: Pre-Model-Sheet 2D Engineering Blueprints (`03-visual-breakdown/blueprints/`)

Generate **2D orthographic CAD line-art BEFORE `model-sheets/`** so structural edges, centerlines, and bore/joint proportions lock first without shading distractions (or use `gemini-nano-banana-3` `image_config.task: "svg_layering"` for editable vector linework):
- **Variant A — Black-on-White CAD Lineart** (best for ControlNet Lineart/Canny & multi-ref conditioning):
  `"Precision 2D orthographic CAD technical line drawing of {MODEL_NAME}, front/side/top projection layout aligned on horizontal baseline. Solid crisp black vector strokes on pure solid white background, uniform stroke weight, alternating long-and-short centerlines through axes and bores, thin dashed hidden lines. Zero shading, zero gradients, zero cross-hatching, flat 2D ControlNet-ready linework."`
- **Variant B — Cyanotype Blueprint** (best for VLM/human proportion & dimension callouts):
  `"Classic 2D mechanical engineering blueprint on deep #0D1B2A blueprint-blue background with crisp white vector lines, front/top/side orthographic views, centerlines, extension lines, and quoted dimension callouts, ISO drafting style."`

---

## 7. Step 3e: Orthographic 3D Model Sheets (`03-visual-breakdown/model-sheets/`)

Chain `studio/` + `blueprints/` + `material-studies/` + `dictionaries/` as references:
- Generate `sheet_01_ortho_4view.png` (`Front`, `Back`, `Left Side`, `Right Side` in one pass):
  `"Orthographic 4-view technical model turnaround sheet of {MODEL_NAME}: Front, Back, Left Side, Right Side arranged horizontally in equal cells, matching the attached 2D blueprint proportions and material study finishes. Strict orthographic projection, parallel lines, zero perspective distortion, uniform scale, aligned horizontal baseline ground plane, neutral {A-pose | T-pose | rest state}, flat ~5500K softbox lighting, solid #D9D9D9 gray background, 10-15% padding per cell, no shadows."`
- **Anti-Tilt Rule for Top & Bottom**: Generate `sheet_02_top_ortho.png` and `sheet_03_bottom_ortho.png` **separately via image-to-image** anchored to `sheet_01_ortho_4view.png` and `blueprints/` so generators do not tilt them into 3/4 views.
- **Verify**: Pixel-level horizontal alignment across views and exact silhouette agreement with `blueprints/`.

---

## 8. Phase 4: Video Frames & Conditional 3D Audio (`motion-frames/` & `04-modeling/audio/`)

### Video & Interval Frame Extraction (`03-visual-breakdown/motion-frames/`)
*Run for articulated/moving assets or 360° turntable validation.*
1. Generate turntable (`"smooth 360-degree studio turntable rotation..."`) or articulation cycle (`"mechanical articulation cycle from stowed closed to deployed open..."`) via self-hosted ComfyUI (`Wan2.2`/`HunyuanVideo`) or, after cost-gate approval, `gemini-omni-1.2-flash` / `veo-3.1`:
   ```powershell
   $vidId = gemini-api video "smooth 360-degree studio turntable rotation..." `
     -m gemini-omni-1.2-flash `
     -i "03-visual-breakdown/studio/studio_01_front_3q.png" `
     --aspect-ratio 16:9 --resolution 1080p --async
   gemini-api video --resume $vidId --out "03-visual-breakdown/motion-frames/turntable.mp4"
   ```
2. Extract stamped frames (shown in Windows PowerShell, where `fontfile='C\:/Windows/Fonts/arial.ttf':` prevents Fontconfig crashes; on Linux/macOS omit `fontfile=...` or point to a system TTF):
   ```powershell
   # 5 fps mechanical articulation sampling
   ffmpeg -i "03-visual-breakdown/motion-frames/articulation.mp4" `
     -vf "fps=5,drawtext=fontfile='C\:/Windows/Fonts/arial.ttf':text='F\: %{n} (T\: %{pts\:hms})':x=20:y=20:fontsize=28:fontcolor=white:box=1:boxcolor=black@0.6" `
     -q:v 2 "03-visual-breakdown/motion-frames/frame_%04d.jpg"

   # True I-frame extraction
   ffmpeg -skip_frame nokey -i "03-visual-breakdown/motion-frames/turntable.mp4" `
     -fps_mode passthrough `
     -vf "drawtext=fontfile='C\:/Windows/Fonts/arial.ttf':text='Frame\: %{n}':x=10:y=10:fontsize=24:fontcolor=white:box=1:boxcolor=black@0.5" `
     -q:v 2 "03-visual-breakdown/motion-frames/keyframe_%04d.jpg"

   # 4x4 Contact sheet (fps=2 fills 4x4 for 4-8s AI clips)
   ffmpeg -i "03-visual-breakdown/motion-frames/turntable.mp4" `
     -vf "fps=2,scale=320:-1,drawtext=fontfile='C\:/Windows/Fonts/arial.ttf':text='F\: %{n}':x=10:y=10:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.5,tile=layout=4x4" `
     -q:v 2 "03-visual-breakdown/motion-frames/contact_sheet.jpg"
   ```

### Conditional 3D Asset Audio / Foley (`04-modeling/audio/`)
*Generate ONLY when requested by the user OR clearly appropriate (interactive/articulated vehicles, drones, machinery, characters — skip and mark `n/a` for static decorative props).*
- **Routing**:
  1. **Self-Hosted / Free (ComfyUI)**: **MMAudio** (syncs Foley directly to `articulation.mp4`), **TangoFlux** (44.1 kHz stereo up to 30s), **Stable Audio Open** (loops/Foley), **AudioLDM 2**.
  2. **Gemini / External Paid (Cost-Gate Approval Required)**: Extract native synchronized audio from `gemini-omni-1.2-flash` / `veo-3.1` clips (`ffmpeg -i articulation.mp4 -vn -c:a pcm_s16le raw_sfx.wav`), generate soundscapes with `lyria-3.5` or speech with `gemini-3.8-flash-tts`, or use ElevenLabs SFX (`fal-ai/elevenlabs/sound-effects/v2` or `v3`).
- **Post-Processing (`ffmpeg` — `-16 LUFS`, Seamless Loops, Engine Formats)**:
  ```powershell
  # 1. Measure loudness (Pass 1)
  ffmpeg -y -i "raw_sfx.wav" -af "loudnorm=I=-16:TP=-1.0:LRA=11:print_format=json" -f null -

  # 2. Apply linear -16 LUFS normalization (plug measured I/TP/LRA/thresh/offset from Pass 1)
  ffmpeg -y -i "raw_sfx.wav" `
    -af "loudnorm=I=-16:TP=-1.0:LRA=11:measured_I=-20.5:measured_TP=-2.1:measured_LRA=6.0:measured_thresh=-31.0:offset=0.5:linear=true" `
    "04-modeling/audio/norm_sfx.wav"

  # 3. Seamless loop trim (1s acrossfade overlap, no click/dip)
  ffmpeg -y -i "04-modeling/audio/norm_sfx.wav" `
    -filter_complex "[0:a]atrim=end=1,asetpts=PTS-STARTPTS[ov];[0:a]atrim=start=1,asetpts=PTS-STARTPTS[bd];[bd][ov]acrossfade=d=1:c1=tri:c2=tri[out]" `
    -map "[out]" "04-modeling/audio/loop_ready.wav"

  # 4. Export formats: 44.1kHz PCM WAV (one-shot Foley) & OGG Vorbis (streaming loops)
  ffmpeg -y -i "04-modeling/audio/loop_ready.wav" -ar 44100 -ac 2 -c:a pcm_s16le "04-modeling/audio/sfx_oneshot.wav"
  ffmpeg -y -i "04-modeling/audio/loop_ready.wav" -c:a libvorbis -q:a 6 -ar 44100 "04-modeling/audio/ambient_loop.ogg"
  ```
