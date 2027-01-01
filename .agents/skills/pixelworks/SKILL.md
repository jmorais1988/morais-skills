---
name: pixelworks
description: Drive the `pixelworks` MCP server (`jmorais1988/pixelworks-mcp`, 191 tools spanning Retro Diffusion Studio 2.0 `rds_*`, legacy Retro Diffusion v15 `rd_*`, headless Aseprite `ase_*`, Krita `krita_*`, and probe/view `px_*`) for local pixel-art generation, pixel-exact sprite editing, palettes, dithering, animation, tilemaps, 9-patch slices, spritesheet export, and Krita layer painting/compositing. Use when creating or editing pixel art or Krita scenes through the `pixelworks` MCP tools, troubleshooting subsystem availability or known traps, or installing/registering `pixelworks-mcp`. Not for multi-provider HD/video-to-sprite/HD-2D/playable-map generation pipelines (`agent-sprite-forge`), 3D meshes (`blender-3d-modeling` or `image-to-sculpt`), or CAD (`text-to-cad`).
---

# Pixelworks

Workflow and troubleshooting guide for the `pixelworks` MCP server ([jmorais1988/pixelworks-mcp](https://github.com/jmorais1988/pixelworks-mcp), MIT — see [vendor/LICENSE](vendor/LICENSE)). The MCP server itself (`server.py` and `krita-plugin/`) is installed separately; only its docs are vendored here.

## Pixelworks or Agent Sprite Forge?

- **`pixelworks`:** pixel-exact editing, layers, blend modes, cels, tags, tweening, slices (9-patch), tilemaps and Lua scripting in Aseprite (`ase_*`); Retro Diffusion Studio 2.0 (`rds_*`: RD Native, RD Flow 64, BiRefNet BG removal, Pixel Fixer, Rust pixel tools, local Qwen3-VL, Cloud API v2); legacy Retro Diffusion v15.0.0 (`rd_*`: local SD models, ControlNet, LoRAs, palettize and neural pixelate); and Krita brush/layer painting and compositing (`krita_*`).
- **`agent-sprite-forge`:** multi-provider text/image/video pipelines for full character action sets, HD-2D battles, side-scrollers, living maps and engine bundles.
- **Both:** generate local pixel bases with `rds_*` / `rd_*` to feed into `agent-sprite-forge`, or import and polish `agent-sprite-forge` outputs and Aseprite JSON sheets pixel-by-pixel with `ase_*` and composite scenes in `krita_*`.

## Read first

- [vendor/README.md](vendor/README.md) — prerequisites, environment variables, MCP client registration, end-to-end walkthrough and troubleshooting.
- [vendor/DEVELOPMENT.md](vendor/DEVELOPMENT.md) — WebSocket/CLI/HTTP protocol notes, headless patch details, Aseprite/Krita traps and the tool dispatch/gate contract.

## Operating rules (when `pixelworks` MCP tools are connected)

- **Probe first** with `px_capabilities` (or `ase_status` / `rd_status` / `krita_status`). Each subsystem is independently gated and returns `{"available": false, "subsystem", "error", "hint"}` instead of crashing when unavailable.
- **Retro Diffusion Studio 2.0 (`rds_*`, 22 tools):**
  - Dynamic localhost port discovered from `rd_native_runtime.json` (or `RDS_WS_URL`); start it headless with `rds_start_backend` (no Aseprite required and no headless Lua patch needed).
  - Uses actual pixel-art dimensions directly (no v15 8× `pixel_size` scaling).
  - Covers RD Native (`rds_generate`, `rds_edit`, `rds_pixelate`), `rds_flow64`, local Rust/ONNX tools (`rds_remove_bg`, `rds_pix_fix`, `rds_palettize`, `rds_color_transfer`, `rds_kcentroid`, `rds_rotate`), and local Qwen3-VL helpers (`rds_expand_prompt`, `rds_decide_settings`).
  - **Paid Cloud API v2 calls need a yes first:** use `rds_cloud_catalog`, `rds_cloud_generate(..., check_cost=True)`, or `rds_cloud_edit(..., estimate_only=True)` for free quotes first, wait for confirmation before spending credits, and never print or log `RD_API_KEY`.
- **Retro Diffusion v15.0.0 (`rd_*`, 31 tools, legacy):**
  - Local backend listens on `ws://127.0.0.1:8765` (extension v15.0.0); start it with `rd_start_backend` or by opening the RD dialog inside Aseprite once.
  - Use `size_preset` for **output** pixels — passing raw `width=64` with default `pixel_size=8` yields a 16px sprite because of RD's 8px latent grid.
  - Keep `dither_strength` in `0–10` (values `>= 34` crash palettize).
  - **Paid cloud calls need a yes first:** ask before calling `rd_api_txt2img`, `rd_api_img2img`, `rd_api_txt2anim`, or `rd_api_img2anim`, and never print or log `RD_API_KEY`.
- **Aseprite (`ase_*`, 95 tools):**
  - Headless per-spawn CLI: `ase_create_canvas` uses `out_path`, while editing tools require an existing `sprite_path`.
  - On argument-binding rejections, follow `accepted_params` / `did_you_mean`.
  - For `ase_run_lua`, note Aseprite 1.3+ stores `Frame.duration` in **seconds** (older builds: ms), and tilemap `putPixel` requires floored integer coordinates and assigning a fresh `Image` object to `cel.image`.
  - Inspect animations and diffs with `ase_view_frame`, `ase_render_onion_skin` and `ase_compare_frames`.
- **Krita (`krita_*`, 39 tools):**
  - Requires Krita running with the bundled `krita-plugin/` enabled (`http://localhost:5678`).
  - **Never invoke native `Filter.apply()`** — it hard-crashes Krita 5.3.3. Use `krita_adjust_pixels` instead.
  - Restart Krita after plugin updates if v2 actions report `Unknown action`.
- **Visual QA:** inspect outputs via `px_view_image` / `px_view_images` (or `read_file`) before calling an asset done.

## If `pixelworks` MCP isn't installed

Don't run installers yourself without asking. Summarize the setup steps from [vendor/README.md](vendor/README.md):

1. Clone `https://github.com/jmorais1988/pixelworks-mcp.git` (or download a Release zip with its `.sha256`).
2. Create a Python 3.10+ `.venv` and run `pip install -r requirements.txt`.
3. Run `reapply_headless_patch.py` once only if using the legacy v15.0.0 Retro Diffusion Aseprite extension (re-run after v15 RD updates; Studio 2.0 needs no patch).
4. Optionally copy `krita-plugin/` into Krita's `pykrita` folder, enable **Krita MCP Bridge** in Python Plugin Manager, and restart Krita.
5. Register the stdio server in the client config using absolute paths to the venv Python and `server.py`, optional `env` (e.g. `ASEPRITE_EXE`), and a client timeout `>= 900 s` where configurable.

## Trust

`vendor/` is synced daily from upstream through a reviewed pull request (see README). Don't edit it here. Put local notes in this file.
