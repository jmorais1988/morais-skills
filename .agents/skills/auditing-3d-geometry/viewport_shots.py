"""
viewport_shots.py - isolated, auto-framed multi-angle shots for Blender audits.

Works both inside GUI Blender (OpenGL viewport render) and headless `blender -b`
(falls back cleanly to BLENDER_WORKBENCH). Set `AUDIT_SHOTS_DIR` env var or assign
`viewport_shots.SHOTS` before calling `shot()` or `junction_pair()`.
"""
import math
import os
import tempfile

import bpy
import mathutils


SHOTS = os.environ.get("AUDIT_SHOTS_DIR") or os.path.join(tempfile.gettempdir(), "audit_shots")

VIEWS_BLENDER = {  # standard Blender front (-Y)
    'FRONT': (0, -1, 0),
    'BACK': (0, 1, 0),
    'LEFT': (-1, 0, 0),
    'RIGHT': (1, 0, 0),
    'TOP': (0, 0, 1),
    'BOTTOM': (0, 0, -1),
    'ISO_FL': (-0.85, -1.0, 0.55),
    'ISO_FR': (0.85, -1.0, 0.55),
    'ISO_RL': (-0.85, 1.0, 0.55),
    'ISO_RR': (0.85, 1.0, 0.55),
}

VIEWS_X_FORWARD = {  # legacy +X front
    'FRONT': (1, 0, 0),
    'BACK': (-1, 0, 0),
    'LEFT': (0, 1, 0),
    'RIGHT': (0, -1, 0),
    'TOP': (0, 0, 1),
    'BOTTOM': (0, 0, -1),
    'ISO_FL': (1.0, -0.9, 0.55),
    'ISO_RL': (-1.0, -0.9, 0.55),
    'ISO_FR': (1.0, 0.9, 0.55),
    'ISO_RR': (-1.0, 0.9, 0.55),
}


def _area():
    if getattr(bpy.app, "background", False):
        return None
    wm = getattr(bpy.context, "window_manager", None)
    if wm is None:
        return None
    for w in wm.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                regions = [r for r in a.regions if r.type == 'WINDOW']
                if regions:
                    return w, a, regions[0]
    return None


def _matches_any(name, patterns):
    return any(name == p or name.startswith(p) for p in patterns)


def _world_bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        ev = o.evaluated_get(dg)
        mw = ev.matrix_world
        for corner in ev.bound_box:
            pts.append(mw @ mathutils.Vector(corner))
    if not pts:
        return mathutils.Vector((0.0, 0.0, 0.0)), mathutils.Vector((1.0, 1.0, 1.0))
    mn = mathutils.Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = mathutils.Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def shot(name, view='FRONT', mode='SOLID', ortho=True, scale=None, res=(1600, 900),
         target=None, dist=None, hide=(), only=None, lens=40, overlays=False,
         wire=False, xray=False, convention='blender', keep_cam=False):
    """Capture an isolated shot of the scene (GUI OpenGL or headless BLENDER_WORKBENCH)."""
    views = VIEWS_X_FORWARD if convention == 'x_forward' else VIEWS_BLENDER
    if view not in views:
        raise ValueError(f"Unknown view {view!r}; choose from {sorted(views)}")

    sc = bpy.context.scene
    objs = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE')]

    # Determine which objects should be visible in this shot.
    target_objs = []
    for o in objs:
        if only is not None:
            vis = _matches_any(o.name, only)
        elif hide:
            vis = (not o.hide_viewport) and (not _matches_any(o.name, hide))
        else:
            vis = not o.hide_viewport
        if vis:
            target_objs.append(o)

    mn, mx = _world_bbox(target_objs)
    center = (mn + mx) * 0.5
    radius = max((mx - mn).length * 0.5, 0.01)

    t = mathutils.Vector(target) if target is not None else center
    shot_scale = scale if scale is not None else radius * 2.4
    shot_dist = dist if dist is not None else max(radius * 3.0, 0.25)

    cam = bpy.data.objects.get('ShotCam')
    created_cam = False
    if cam is None:
        cd = bpy.data.cameras.new('ShotCam')
        cam = bpy.data.objects.new('ShotCam', cd)
        sc.collection.objects.link(cam)
        created_cam = True

    d = mathutils.Vector(views[view]).normalized()
    cam.location = t + d * shot_dist
    if view == 'TOP':
        cam.rotation_euler = mathutils.Euler((0.0, 0.0, 0.0))
    elif view == 'BOTTOM':
        cam.rotation_euler = mathutils.Euler((math.pi, 0.0, 0.0))
    else:
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()

    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    cam.data.ortho_scale = shot_scale
    cam.data.lens = lens
    cam.data.clip_start = max(shot_dist * 0.005, 0.001)
    cam.data.clip_end = max(shot_dist * 20.0, 200.0)

    # Save state for strict restoration.
    old_cam = sc.camera
    old_rx, old_ry = sc.render.resolution_x, sc.render.resolution_y
    old_rp = sc.render.resolution_percentage
    old_engine = sc.render.engine
    old_filepath = sc.render.filepath
    old_fmt = sc.render.image_settings.file_format
    saved_vis = {o.name: (o.hide_viewport, o.hide_render) for o in objs}

    gui = _area()
    sp = None
    old_sp = None
    old_wb = None

    os.makedirs(SHOTS, exist_ok=True)
    out_path = os.path.join(SHOTS, name + '.png')

    try:
        target_set = {o.name for o in target_objs}
        for o in objs:
            hidden = o.name not in target_set
            o.hide_viewport = hidden
            o.hide_render = hidden

        sc.camera = cam
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = 'PNG'

        if gui is not None:
            w, a, r = gui
            sp = a.spaces.active
            old_sp = (
                sp.shading.type,
                sp.shading.light,
                sp.shading.color_type,
                sp.shading.show_xray,
                sp.overlay.show_overlays,
                sp.overlay.show_wireframes,
                sp.region_3d.view_perspective,
            )
            sp.shading.type = mode
            sp.shading.show_xray = xray or (mode == 'WIREFRAME')
            sp.overlay.show_overlays = overlays or wire
            sp.overlay.show_wireframes = wire
            if mode == 'SOLID':
                sp.shading.color_type = 'MATERIAL'
                sp.shading.light = 'STUDIO'
            sp.region_3d.view_perspective = 'CAMERA'
            with bpy.context.temp_override(window=w, area=a, region=r):
                bpy.ops.render.opengl(view_context=True)
            bpy.data.images['Render Result'].save_render(out_path)
        else:
            wb = sc.display.shading
            old_wb = (
                wb.light,
                wb.color_type,
                wb.show_xray,
                wb.xray_alpha,
                wb.show_object_outline,
            )
            sc.render.engine = 'BLENDER_WORKBENCH'
            wb.light = 'STUDIO'
            wb.color_type = 'MATERIAL'
            wb.show_xray = xray or (mode == 'WIREFRAME')
            wb.xray_alpha = 0.25 if mode == 'WIREFRAME' else 0.5
            wb.show_object_outline = wire or (mode == 'WIREFRAME')
            sc.render.filepath = out_path
            bpy.ops.render.render(write_still=True)
    finally:
        if sp is not None and old_sp is not None:
            (
                sp.shading.type,
                sp.shading.light,
                sp.shading.color_type,
                sp.shading.show_xray,
                sp.overlay.show_overlays,
                sp.overlay.show_wireframes,
                sp.region_3d.view_perspective,
            ) = old_sp
        if old_wb is not None:
            wb = sc.display.shading
            (
                wb.light,
                wb.color_type,
                wb.show_xray,
                wb.xray_alpha,
                wb.show_object_outline,
            ) = old_wb
        for o in objs:
            hv, hr = saved_vis[o.name]
            o.hide_viewport = hv
            o.hide_render = hr
        sc.camera = old_cam
        sc.render.resolution_x, sc.render.resolution_y = old_rx, old_ry
        sc.render.resolution_percentage = old_rp
        sc.render.engine = old_engine
        sc.render.filepath = old_filepath
        sc.render.image_settings.file_format = old_fmt
        if created_cam and not keep_cam:
            cam_data = cam.data
            bpy.data.objects.remove(cam, do_unlink=True)
            bpy.data.cameras.remove(cam_data, do_unlink=True)

    return out_path


def junction_pair(name, only, view='ISO_FL', **kw):
    """Capture an auto-framed solid+wire and wireframe+x-ray pair for a part junction."""
    solid_path = shot(f"{name}_solid", view=view, mode='SOLID', wire=True, only=only, **kw)
    wire_path = shot(f"{name}_wire", view=view, mode='WIREFRAME', xray=True, only=only, **kw)
    return solid_path, wire_path
