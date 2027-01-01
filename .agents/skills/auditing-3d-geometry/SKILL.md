---
name: auditing-3d-geometry
description: Use when reviewing, finishing, or claiming a 3D model (Blender, kitbash, hard-surface, architectural joint, prop, vehicle) matches a reference or is "done" - before saying parts are connected, clean, non-overlapping, or a percentage confident; also when a user reports overlapping, floating, buried, clipping, z-fighting, inverted, or badly blended parts.
---

# Auditing 3D Geometry

## Overview

Wide renders and bounding boxes cannot see a 1–5 cm penetration, a part sunk into its housing,
coplanar z-fighting, an inverted closed shell, or a strut that stops short of its collar.
**Only mesh-level tests and isolated close-range junction shots count as evidence.** A confidence
number stated without both is a guess.

## When to Use

- About to write "everything matches", "all parts connected", "N% confident", or "done"
- After adding, moving, scaling, mirroring, or decimating any part
- User reports: overlapping, colliding, clipping, floating, buried, disconnected, z-fighting, or inside-out parts
- Not for: sculpting/topology aesthetics or UV/texture review (different problems)

## How to Run

Run inside Blender via `blender-mcp` (`execute_blender_code`) or headless `blender -b file.blend --python ...`:

```python
import sys
sys.path.insert(0, "<path-to-auditing-3d-geometry-folder>")
import mesh_audit, viewport_shots

report = mesh_audit.run(tol=0.003, gap=0.02, ground_z=0.0)  # ground_z=None for wall/ceiling props
pairs = viewport_shots.junction_pair("housing_joint", only=("Housing", "Bracket", "Fastener"))
clr = mesh_audit.clearance(("Door",), against=("Frame", "Wall"), min_clearance=0.01)
```

`blender_socket.py` is an optional fallback only for legacy localhost socket bridges (`BLENDER_SOCKET_HOST`/`BLENDER_SOCKET_PORT`).

## Procedure (do all four, in order)

1. **Run `mesh_audit.run(...)`.** Inspects evaluated world-space meshes visible in both viewport and render (`visible_get() and not hide_render`). Reports:
   - `INTERSECT` — cross-assembly penetration deeper than `tol` (handles both closed and open/non-watertight meshes plus face-to-face piercing)
   - `BURIED` — a part lies >= 98% inside a closed mesh
   - `INSIDE_OUT` — closed mesh has negative signed volume (inverted winding)
   - `ZFIGHT` — same-facing coplanar overlap within `zfight_gap` (default 2 mm)
   - `FLOATING` / `GAP` — touches nothing or stops between `tol` and `gap`
   - `ASYMMETRY` — mirror mismatch (`.L`/`.R` and `_L`/`_R` across X; `_1`/`_-1` across Y; `sym_axis="auto"`)
   - `BELOWGROUND` — below `ground_z` (pass `ground_z=None` for suspended/wall/ceiling props)
   - `THIN` / `FOLD` — optional with `check_organic=True` (or standalone `mesh_audit.check_organic(...)`)
   Define `groups` for real assemblies (frame+crossmembers, hub+rim); do not silence a hit by widening a group.
2. **Triage every `INTERSECT` / `BURIED` / `INSIDE_OUT` / `ZFIGHT` line** into one of:
   - *defect* (fix, then re-run from Step 1)
   - *hidden join* (overlap fully enclosed by a third solid — name the enclosing object)
   - *seated part* (e.g., lens or gauge in bezel — acceptable ONLY if the receiving part has a matching recess; otherwise cut one)
   "Expected nesting" without naming the enclosing part or recess is not a triage.
3. **Junction shots.** For every junction where 3+ parts meet (mount-brace-collar, frame-hinge-panel, trim-wall-corner), run `viewport_shots.junction_pair(name, only=(...), view='ISO_FL')`. It auto-frames the isolated parts and renders a solid+wire and wireframe+x-ray pair (OpenGL in GUI Blender, `BLENDER_WORKBENCH` in headless `blender -b`), then restores visibility and removes its temporary `ShotCam`. Pass `convention='x_forward'` only for legacy +X-front scenes. Look for: box seam lines, surfaces piercing neighbours, members stopping short, and primitives sharing no edge with their neighbour.
4. **Moving-part clearance.** For doors, lids, drawers, hinges, wheels, levers, or rotating assemblies, run `mesh_audit.clearance(moving, against=..., min_clearance=0.01)` (or the spec's clearance). Verify every violation is resolved.

## Required Audit Output

Claim done only when Steps 1–4 finish with zero unresolved defects and your reply includes:
1. **Mesh audit summary:** parts checked, open/non-watertight count, findings by type.
2. **Triage table:** every remaining `INTERSECT` / `BURIED` / `ZFIGHT` / `INSIDE_OUT` hit with classification (*defect* / *hidden join* / *seated part*) and enclosing object or recess.
3. **Junction shot paths:** the `*_solid.png` / `*_wire.png` files inspected.
4. **Clearance summary:** checked moving parts, minimum measured clearance, and any violations (or `N/A — static prop`).

## Quick Reference

| Symptom in report | Usual cause | Fix |
|---|---|---|
| `INTERSECT` (volume or open-mesh/plane) | overlapping solids, or strut/panel piercing a flat face | trim/shorten member, cut recess, or keep >= 10 mm clearance |
| `BURIED` | small part placed inside a solid block/housing | cut cavity or snap part to exterior surface |
| `INSIDE_OUT` | mirrored scale or bad winding on closed shell | apply scale, recalc normals outside |
| `ZFIGHT` | two same-facing faces within 2 mm (overlapping trim/decals/slabs) | butt-join edges, delete hidden overlap, or offset >= 10 mm |
| `FLOATING` / `GAP` | mount forgotten, wrong pivot/origin, or free-space endpoint | add bracket/collar or compute endpoint from attaching solid |
| `THIN` / `FOLD` | paper-thin procedural wall or folded spikes | thicken shell or rebuild using star-shaped displacement |
| box seam lines at a junction | primitive placed against neighbour, never blended | bevel/merge or add trim covering the seam |

## Common Mistakes

- Trusting axis-aligned bounding boxes or wide hero shots to judge contacts.
- Excusing clipping as "stylized" — style never licenses interpenetration.
- Stopping after fixing only the user's reported item instead of re-running Step 1.
- Auditing merged meshes: contacts *inside* one merged object are invisible to per-object audits. Emit one debug object per part (tagged by assembly), audit those, then delete them.
- Auditing objects hidden from render or Outliner (`hide_render = True` or eye toggled off): `mesh_audit.run` skips them and reports fewer parts.
- Computing member endpoints as offsets in free space ("joint + 0.2 m up") instead of anchoring inside the fitting/collar/socket it joins.

## Generated rocks and organic props

- **Run `mesh_audit.check_organic(...)`** (or `run(..., check_organic=True)`): flags faces thinner than ~15% of object size (`THIN`) and adjacent faces bent > 150° (`FOLD`).
- **Build fractured rocks star-shaped.** Move each vertex only along its own direction to the smooth minimum of base radius and fracture planes. Pushing along each plane's normal creates flaps.
- **Seat rocks on the lowest ground under their footprint, and cull fully buried faces.**

## Red Flags - stop and run the procedure

- "The remaining hits are expected nesting"
- "Looks fine in the screenshot"
- "Stylized, so close enough"
- "I already checked that area" (after moving or mirroring anything)
- Any confidence percentage before `mesh_audit.run(...)` has run on the current state
