---
name: agent-sprite-forge
description: 2D game art production suite vendored from 0x0funky/agent-sprite-forge — characters, creatures, bosses with breakable parts, props, icons, FX, pixel/hi-bit looks, painted motion, living idles, 8-direction sprites and turning objects (`generate2dsprite`); image-to-video character animation sets with soft-matte keying, registration, loops and alpha WebM/packed MP4/PNG exports (`video2dsprite`); top-down, side-scroll, parallax and HD-2D maps/playable browser stages with collision/navigation checks and Tiled/Godot/LDtk export (`generate2dmap`); multi-provider API and local CLI media routing (`generate2dmedia`); and explicit-only code-drawn PixelSpec/SVG/rig/FX/autotile art (`codeart2d`). Not for pixel-exact Aseprite/Krita editing or local Retro Diffusion generation (`pixelworks`), 3D meshes (`blender-3d-modeling` or `image-to-sculpt`), Gaussian splats (`syntaxsplat`), or CAD parts (`text-to-cad`).
---

# Agent Sprite Forge

Vendored from [0x0funky/agent-sprite-forge](https://github.com/0x0funky/agent-sprite-forge) (MIT, see [vendor/LICENSE](vendor/LICENSE) and [vendor/THIRD_PARTY_NOTICES.md](vendor/THIRD_PARTY_NOTICES.md)). For direct pixel-level editing, layers/blend modes/palettes/tilemaps/9-patch slices in Aseprite, local Retro Diffusion generation, or Krita painting, use `pixelworks`. The two compose well — e.g., feed local `rd_*` bases into Agent Sprite Forge, or refine exported sheets and Aseprite JSON files with `pixelworks` `ase_*` tools.

## Pick the skill

All five upstream skill folders are kept side by side under `vendor/skills/`. Each upstream `SKILL.md` is stored as `UPSTREAM-SKILL.md` so agents don't register them as duplicate skills.

| Skill | Read first | Use for |
| --- | --- | --- |
| `generate2dsprite` | [vendor/skills/generate2dsprite/UPSTREAM-SKILL.md](vendor/skills/generate2dsprite/UPSTREAM-SKILL.md) | Master stills, characters, creatures, bosses with breakable parts, props, icons, FX, pixel/hi-bit looks, painted motion, living idles, 8-direction sprites and turning objects |
| `video2dsprite` | [vendor/skills/video2dsprite/UPSTREAM-SKILL.md](vendor/skills/video2dsprite/UPSTREAM-SKILL.md) | Turning one approved master still (or supplied clip) into animated sprite sets via image-to-video, soft-matte keying, registration, looping, alpha WebM, packed MP4 and PNG fallback |
| `generate2dmap` | [vendor/skills/generate2dmap/UPSTREAM-SKILL.md](vendor/skills/generate2dmap/UPSTREAM-SKILL.md) | Top-down and side-scrolling levels, tilemaps, prop packs, parallax backgrounds, HD-2D plates/playable browser stages, collision/navigation checks and Tiled/Godot/LDtk export |
| `generate2dmedia` | [vendor/skills/generate2dmedia/UPSTREAM-SKILL.md](vendor/skills/generate2dmedia/UPSTREAM-SKILL.md) | Multi-provider API and local CLI media routing (`route_media.py`), capability check (`forge_doctor.py`), API key config and spend ledger |
| `codeart2d` | [vendor/skills/codeart2d/UPSTREAM-SKILL.md](vendor/skills/codeart2d/UPSTREAM-SKILL.md) | Explicit-only code-drawn art (PixelSpec sprites, portable SVG, rigs, FX, autotiles, layouts, stylized parallax) with no image model |

Where upstream docs link to `../<skill>/SKILL.md`, read `../<skill>/UPSTREAM-SKILL.md` instead. All sibling `scripts/`, `references/`, `examples/` and `assets/` paths resolve as written.

## Mapping upstream names to this repo

- `<skill-dir>` → `.agents/skills/agent-sprite-forge/vendor/skills/<skill>`.
- On Windows, invoke `python` (not `python3`) and set `PYTHONUTF8=1` if `forge_doctor.py` warns on console encoding.
- Python dependencies (install into a project or tool venv, not system Python): [vendor/requirements.txt](vendor/requirements.txt) (`numpy>=1.26`, `Pillow>=10.1`, `scipy>=1.11`), plus [vendor/requirements-codeart.txt](vendor/requirements-codeart.txt) (`resvg-py>=0.5,<0.6`) only for `codeart2d` SVG rasterization.
- Video processing (`video2dsprite`) needs `ffmpeg` 5.1+ on `PATH`.
- `forge_doctor.py` reports a harmless `skills.present` warning because it looks for `SKILL.md` in each sibling folder whereas `scripts/sync-upstream.sh` stores them as `UPSTREAM-SKILL.md`. All five sibling folders are present and cross-skill script calls work; do not rename `UPSTREAM-SKILL.md` back to `SKILL.md`.

## Local overrides

- **Paid API calls need a yes first.** Upstream treats a configured API key (`OPENAI_API_KEY`, `GEMINI_API_KEY` / `GOOGLE_API_KEY`, `XAI_API_KEY`, `ARK_API_KEY`, `FAL_KEY`) as standing consent. Override that here: run `route_media.py resolve` or `--dry-run` first, tell the user which route and estimated cost will run (and offer `--budget-usd` / `--max-calls`), and wait for a go-ahead before the first paid API call in a project or batch unless the user already approved spending or explicitly named a paid route.
- Never print, echo, log, or write API keys or `%APPDATA%\agent-sprite-forge\config.json` contents.
- Keep generated assets, specs and `.forge/` outside this repo (run scripts from the user's project root, never inside `vendor/`).
- Visually inspect every review sheet (`preview-*.png`, `review/*.png`, `preview.gif`, master takes) and show checkpoints to the user; do not approve from JSON QA metrics alone.
- Optional `pixelfx`: never auto-clone `patch-gg/pixelfx` without asking. When used, keep its generated `CREDITS.txt` with shipped frames and disclose that the FX are code-drawn.
- Keep `codeart2d` explicit-only: never silently substitute code-drawn art when an image or video route exists, and always disclose `"code-drawn, no image model"`.

## Trust

`vendor/` is synced daily from upstream through a reviewed pull request (see README). Don't edit it here. Put local notes in this file.
