---
name: shapeshift-labs-ink-studio
description: Drive @shapeshift-labs/ink-studio (`ink-studio` CLI, Node API, and WebGL 2 / WebGPU browser renderer) to sculpt signed-distance solids into pixel-art Gaussian splats, rig and animate splat puppets and animated splat fields, export SDFs to GLB (`export-glb` via `surfaceNets`/`dualContour` with UVs and skins), bake directional RGBA sprite atlases (`atlas --directions 8`), round-trip pixel edits with `paint export`/`paint absorb`, and run built-in pixel-art QA (`lint`, `crisp`, `values`, `shimmer`). Pairs closely with `pixelworks` and `syntaxsplat`. Not for direct Aseprite/Krita/Retro Diffusion editing (`pixelworks`), multi-provider video-to-sprite generation (`agent-sprite-forge`), or traditional DCC mesh modeling (`blender-3d-modeling`).
---

# Shapeshift Labs Ink Studio

Workflow guide for [`@shapeshift-labs/ink-studio`](https://github.com/siliconjungle/shapeshift-labs-ink-studio) (MIT — see [vendor/LICENSE](vendor/LICENSE)), a zero-runtime-dependency (`Node >= 18`) JavaScript toolkit for sculpting signed-distance solids into pixel-art Gaussian splats with Node/CLI CPU rendering and a WebGL 2 / WebGPU browser renderer. The package itself is installed separately; curated documentation is vendored under `vendor/`.

## Pairing with `syntaxsplat`, `pixelworks`, and `agent-sprite-forge`

- **With `syntaxsplat`:** Extends procedural SDF-to-pixel-art Gaussian splats with rigged/animated splat models, direct SDF-to-GLB mesh export (`export-glb` / `KIT.model.fromSculpt` / `KIT.model.fromSdf`), headless Node CLI rendering, and Graphdeco `.ply` / Niantic `.spz` loading and rendering.
- **With `pixelworks`:** Sculpt and pose 3D SDF characters or props in Ink Studio, then bake registered directional RGBA sprite atlases (`atlas --directions 8`, with optional depth, normal, and emission maps) or `paint export` views for pixel-exact cleanup in Aseprite (`ase_*`) / Retro Diffusion (`rds_*`). Round-trip edits back onto 3D splat surfaces with `paint absorb` (using `#ff00ff` magenta to erase), or import layered raster assets with `readRasterAsset` / `interchange`.
- **With `agent-sprite-forge`:** Use Ink Studio for 3D-consistent SDF sculpts, turnarounds, and directional sprite bases; use `agent-sprite-forge` for multi-provider image/video sprite pipelines and 2D maps.

## Read first

- [vendor/README.md](vendor/README.md) — install, scene lifecycle, SDF geometry/materials, GLB export, rendering/CLI command reference, and WebGPU/Gaussian splat import overview.
- [vendor/docs/agent-projects.md](vendor/docs/agent-projects.md) — portable `.ink.json` project bundles and `project author inspect|sample|pixel|preview|apply`.
- [vendor/docs/animated-splat-fields.md](vendor/docs/animated-splat-fields.md) — world-space animated Gaussian splat fields (aurora, embers, dust, wakes).
- [vendor/docs/browser-renderer.md](vendor/docs/browser-renderer.md) — WebGL 2 `createRenderer`, resolve shader modes (`auto` / `simple`), frames, and texture uploads.
- [vendor/docs/character-rigs.md](vendor/docs/character-rigs.md) — rigging characters and puppets over splat geometry.
- [vendor/docs/impostor-atlases.md](vendor/docs/impostor-atlases.md) — directional impostor/sprite atlases and cutout coverage mipmaps.
- [vendor/docs/sprite-reconstruction.md](vendor/docs/sprite-reconstruction.md) — switching named native geometry to shared directional sprite atlases at distance.

## Install and run

Don't install packages into a user's project without asking. The package sets `"private": true` in `package.json`, so install from GitHub or a local checkout rather than the npm registry:

- **From GitHub:** `npm install github:siliconjungle/shapeshift-labs-ink-studio` (requires `Node >= 18`; zero runtime dependencies), then invoke `npx ink-studio help`.
- **From a checkout:** `node cli/ink-studio.js help` (run `npm test` to validate if developing inside the checkout).
- **Built-in reference search:** `npx ink-studio catalog <words> [--full] [--json] [--all]` searches the public API and effect recipes locally.

## Core CLI & API workflows

- **Sculpt & render:** `render <scene> --t 1.5 --colored`, `turn <scene> --n 8`, `sheet <scene> --from 0 --to 3 --n 12`, `clip <scene> --from 0 --to 3 --fps 12`, `passes <scene>`, `stats <scene>`, `selftest`.
- **SDF-to-GLB export:** `export-glb <scene> --out model.glb` with `--method surfaceNets|dualContour|adaptive|tetrahedra`, `--res`, `--triangles`, and `--texture-size` (`256`–`4096`, or `0` for palette materials). Programmatic APIs: `KIT.model.fromSculpt`, `KIT.model.fromSdf`, `KIT.model.fromPuppet`, `KIT.model.fromCreature`.
- **Directional sprite atlases & poses:** `atlas <scene> --directions 8` (add `--adaptive-views --view-review` for silhouette-weighted views), `pose-review`, `pose-correctives`, `retarget`, and runtime `spriteReconstruction: 'auto' | 'geometry' | 'sprite'`.
- **Pixel paint round-trip:** `paint export <scene> [--layer name]` → edit `paint.png` in the scene palette (use `#ff00ff` magenta to erase) → `paint absorb <scene> [--layer name]`. Manage saved layers with `paint layers`, `paint tune`, and `paint clear`.
- **Built-in pixel-art QA:** `lint <scene>` (jaggies, banding, pillow shading), `crisp <scene>`, `values <scene>`, `ramps <scene>`, `shimmer <scene> --mode orbit`, `compare <scene> <ref.png>`, and baseline regression checks via `snap` / `check`.
- **Portable agent projects & splat import:** `project author inspect|sample|pixel|preview|apply`, `interchange <asset> --out <output>`, and direct `.ply` / `.spz` preview via `render scan.spz --raw --out preview.png`.

## Local overrides & operating rules

- Keep authored scenes, bundles, and rendered outputs outside this repo and outside `vendor/`.
- Inspect rendered PNGs, contact sheets, and `atlas` outputs directly (e.g., via `read_file`) before approving an asset — do not rely on `lint`, `crisp`, or JSON stats alone.
- Stateful `world.anim` simulations must step forward deterministically from `t = 0` (e.g., `world.anim.update(1 / 60, frame / 60)`); rebuild the world to jump backwards.
- In the WebGL 2 browser renderer, pass `resolve: 'simple'` if a driver stalls or fails to link the full resolve shader.

## Trust

`vendor/` is synced daily from upstream through a reviewed pull request (see README). Don't edit it here. Put local notes in this file.
