"""
mesh_audit.py - mesh-level flaw detector for Blender scenes.

Run INSIDE Blender (via blender-mcp `execute_blender_code`, the Python console,
`blender -b file.blend --python mesh_audit.py`, or legacy `blender_socket.py`).
Prints a report, stores it in `bpy.data.texts['mesh_audit_report']`, and returns
a result dict.

Detects, using evaluated (modifier-applied) triangle meshes in WORLD space:
  INTERSECT    two parts of DIFFERENT assemblies penetrate deeper than tol (default 3 mm);
               handles both closed and open/non-watertight meshes plus face-piercing hits
  JOIN         same-assembly penetration (intentional kitbash union) - listed with show_joins=True
  BURIED       a closed-mesh target encloses >= 98% of a part's samples
  INSIDE_OUT   a closed mesh has negative signed volume (inverted face winding)
  ZFIGHT       same-facing coplanar triangles overlap within zfight_gap (default 2 mm)
  FLOATING     a part touches nothing (nearest surface farther than gap)
  GAP          a part's nearest neighbour is between tol and gap (almost touching)
  THIN         (check_organic=True) >= 10% of sampled faces have local thickness < thin_ratio * size
  FOLD         (check_organic=True) adjacent faces sharing an edge bend more than fold_deg
  ASYMMETRY    a mirror pair (.L/.R, _L/_R across X; _1/_-1 across Y) is not symmetric
  BELOWGROUND  geometry under ground_z (set ground_z=None to skip)

Public API:
  run(tol=0.003, gap=0.02, allow=(), names=None, exclude=("Ground",), groups=None,
      show_joins=False, verbose=True, ground_z=0.0, sym_axis="auto", check_winding=True,
      check_zfight=True, zfight_gap=0.002, check_organic=False, max_samples=2048)
  clearance(moving, against=None, min_clearance=0.01, exclude=("Ground",),
            max_samples=2048, verbose=True)
  check_organic(names=None, exclude=("Ground",), thin_ratio=0.15, fold_deg=150.0,
                max_samples=2048, verbose=True)

Bounding boxes are only used as a pre-filter; every verdict comes from
BVH triangle tests, plane-straddle intersection depths, and signed distances.
"""
import bpy
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree


_MAX_OVERLAP_PAIRS = 4000
_SYM_PAIRS = (
    (".L", ".R", "X"),
    ("_L", "_R", "X"),
    ("_1", "_-1", "Y"),
)


def _eval_tris(obj, dg):
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    if me is None or len(me.vertices) == 0:
        return None
    try:
        me.calc_loop_triangles()
        mw = ev.matrix_world
        verts = [mw @ v.co for v in me.vertices]
        tris = [tuple(t.vertices) for t in me.loop_triangles]
    finally:
        ev.to_mesh_clear()
    if not tris:
        return None
    return verts, tris


def _stride_pick(items, limit):
    n = len(items)
    if limit is None or n <= limit:
        return list(items)
    step = n / float(limit)
    return [items[int(i * step)] for i in range(limit)]


def _tri_normal(verts, tri):
    v0, v1, v2 = verts[tri[0]], verts[tri[1]], verts[tri[2]]
    n = (v1 - v0).cross(v2 - v0)
    ln = n.length
    if ln < 1e-12:
        return None
    return n / ln


def _tri_centroid(verts, tri):
    return (verts[tri[0]] + verts[tri[1]] + verts[tri[2]]) / 3.0


def _overlap_depth(a, b, pairs):
    """Max penetration depth across overlapping triangle pairs (works for open meshes & piercing)."""
    best = 0.0
    for ia, ib in pairs[:_MAX_OVERLAP_PAIRS]:
        ta = a.tris[ia]
        tb = b.tris[ib]
        na = a.tri_normals[ia]
        nb = b.tri_normals[ib]
        if na is not None:
            a0 = a.verts[ta[0]]
            ds_b = [(b.verts[v] - a0).dot(na) for v in tb]
            lo, hi = min(ds_b), max(ds_b)
            if lo < -1e-6 and hi > 1e-6:
                d = min(-lo, hi)
                if d > best:
                    best = d
        if nb is not None:
            b0 = b.verts[tb[0]]
            ds_a = [(a.verts[v] - b0).dot(nb) for v in ta]
            lo, hi = min(ds_a), max(ds_a)
            if lo < -1e-6 and hi > 1e-6:
                d = min(-lo, hi)
                if d > best:
                    best = d
    return best


def _zfight_hits(src, dst, zfight_gap, max_samples):
    """Count sampled triangles in src that sit same-facing and coplanar over dst within zfight_gap."""
    indices = _stride_pick(range(len(src.tris)), max_samples)
    hits = 0
    for ti in indices:
        na = src.tri_normals[ti]
        if na is None:
            continue
        c = src.tri_centroids[ti]
        loc, nor, idx, dist = dst.bvh.find_nearest(c, zfight_gap)
        if loc is None or nor is None:
            continue
        if na.dot(nor) <= 0.99:
            continue
        delta = c - loc
        plane_off = abs(delta.dot(nor))
        if plane_off > zfight_gap:
            continue
        lateral = (delta - nor * delta.dot(nor)).length
        if lateral <= 1e-4:
            hits += 1
    return hits


class _Part:
    _RAY = Vector((0.371, 0.618, 0.693)).normalized()

    def __init__(self, obj, dg, max_samples=2048):
        self.name = obj.name
        r = _eval_tris(obj, dg)
        self.ok = r is not None
        if not self.ok:
            return
        self.verts, self.tris = r
        self.bvh = BVHTree.FromPolygons(self.verts, self.tris, all_triangles=True)
        xs = [v.x for v in self.verts]
        ys = [v.y for v in self.verts]
        zs = [v.z for v in self.verts]
        self.mn = Vector((min(xs), min(ys), min(zs)))
        self.mx = Vector((max(xs), max(ys), max(zs)))
        size = self.mx - self.mn
        self.mindim = min(size[0], size[1], size[2])
        self.maxdim = max(size[0], size[1], size[2])

        self.tri_normals = [_tri_normal(self.verts, t) for t in self.tris]
        self.tri_centroids = [_tri_centroid(self.verts, t) for t in self.tris]

        # Deterministic capped sample set: always keep the 6 AABB extremes + stride sample.
        raw_samples = list(self.verts) + list(self.tri_centroids)
        if max_samples is not None and len(raw_samples) > max_samples:
            extremes = [
                self.verts[xs.index(self.mn.x)],
                self.verts[xs.index(self.mx.x)],
                self.verts[ys.index(self.mn.y)],
                self.verts[ys.index(self.mx.y)],
                self.verts[zs.index(self.mn.z)],
                self.verts[zs.index(self.mx.z)],
            ]
            rem = max(0, max_samples - len(extremes))
            self.samples = extremes + _stride_pick(raw_samples, rem)
        else:
            self.samples = raw_samples

        # Closed (watertight) check: every edge shared by exactly two triangles.
        edge_tris = {}
        for ti, (a, b, c) in enumerate(self.tris):
            for e in ((a, b), (b, c), (c, a)):
                k = (e[0], e[1]) if e[0] < e[1] else (e[1], e[0])
                edge_tris.setdefault(k, []).append(ti)
        self.edge_tris = edge_tris
        self.closed = bool(edge_tris) and all(len(v) == 2 for v in edge_tris.values())

        # Translation-invariant signed volume for closed meshes.
        if self.closed:
            ref = self.verts[0]
            vol6 = 0.0
            for a, b, c in self.tris:
                v0 = self.verts[a] - ref
                v1 = self.verts[b] - ref
                v2 = self.verts[c] - ref
                vol6 += v0.dot(v1.cross(v2))
            self.signed_volume = vol6 / 6.0
        else:
            self.signed_volume = None

        self.material = (
            obj.data.materials[0].name
            if getattr(obj.data, "materials", None) and obj.data.materials[0]
            else ""
        )

    def bbox_overlap(self, o, tol):
        return all(self.mn[i] - tol <= o.mx[i] and o.mn[i] - tol <= self.mx[i] for i in range(3))

    def contains(self, p):
        """Ray-parity point-in-mesh test. Only meaningful for closed meshes."""
        if not self.closed:
            return False
        n = 0
        o = p.copy()
        for _ in range(128):
            loc, nor, idx, dist = self.bvh.ray_cast(o, self._RAY)
            if loc is None:
                break
            n += 1
            o = loc + self._RAY * 1e-5
        return n % 2 == 1

    def inside_fraction_and_depth(self, o):
        """Fraction of o's samples inside self, and max penetration depth."""
        if not self.closed:
            return 0.0, 0.0
        n_in = 0
        depth = 0.0
        for p in o.samples:
            if self.contains(p):
                n_in += 1
                loc, nor, idx, dist = self.bvh.find_nearest(p)
                if dist is not None:
                    depth = max(depth, dist)
        return n_in / max(1, len(o.samples)), depth

    def min_dist_to(self, o):
        best = 1e9
        for p in o.samples:
            loc, nor, idx, dist = self.bvh.find_nearest(p)
            if loc is not None and dist < best:
                best = dist
        return best


def _collect_parts(names=None, exclude=("Ground",), max_samples=2048):
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [
        o for o in bpy.data.objects
        if o.type == 'MESH'
        and o.visible_get()
        and not o.hide_render
        and o.name not in exclude
        and (names is None or any(o.name.startswith(n) for n in names))
    ]
    return [p for p in (_Part(o, dg, max_samples=max_samples) for o in objs) if p.ok]


def _as_prefixes(val):
    if val is None:
        return None
    if isinstance(val, str):
        return (val,)
    return tuple(val)


def _store_report(text, name='mesh_audit_report'):
    t = bpy.data.texts.get(name) or bpy.data.texts.new(name)
    t.clear()
    t.write(text)


def _organic_findings_for_part(p, thin_ratio=0.15, fold_deg=150.0, max_samples=2048):
    findings = []
    indices = _stride_pick(range(len(p.tris)), max_samples)
    size = max(p.maxdim, 1e-4)
    thin_limit = thin_ratio * size
    thin_hits = 0
    tested = 0
    for ti in indices:
        n = p.tri_normals[ti]
        if n is None:
            continue
        tested += 1
        origin = p.tri_centroids[ti] - n * 1e-4
        loc, nor, idx, dist = p.bvh.ray_cast(origin, -n)
        if loc is not None and idx != ti and dist > 1e-5 and dist < thin_limit:
            thin_hits += 1
    if tested > 0 and (thin_hits / tested) >= 0.10:
        findings.append((
            "THIN", p.name, "",
            f"{thin_hits}/{tested} sampled faces ({thin_hits * 100.0 / tested:.0f}%) "
            f"thinner than {thin_limit * 1000:.1f} mm ({thin_ratio * 100:.0f}% of size)",
        ))

    fold_count = 0
    worst_deg = 0.0
    for edge_key, tlist in p.edge_tris.items():
        if len(tlist) != 2:
            continue
        n0 = p.tri_normals[tlist[0]]
        n1 = p.tri_normals[tlist[1]]
        if n0 is None or n1 is None:
            continue
        deg = math.degrees(n0.angle(n1, 0.0))
        if deg > fold_deg:
            fold_count += 1
            if deg > worst_deg:
                worst_deg = deg
    if fold_count > 0:
        findings.append((
            "FOLD", p.name, "",
            f"{fold_count} folded edge(s) > {fold_deg:.0f} deg (worst {worst_deg:.1f} deg)",
        ))
    return findings


def check_organic(names=None, exclude=("Ground",), thin_ratio=0.15, fold_deg=150.0,
                  max_samples=2048, verbose=True):
    """Check meshes for paper-thin sections (inward ray thickness) and sharp face folds."""
    parts = _collect_parts(names=_as_prefixes(names), exclude=exclude, max_samples=max_samples)
    findings = []
    for p in parts:
        findings.extend(_organic_findings_for_part(p, thin_ratio=thin_ratio,
                                                   fold_deg=fold_deg, max_samples=max_samples))
    lines = [
        f"mesh_audit.check_organic: {len(parts)} parts, "
        f"thin_ratio={thin_ratio:.2f} fold_deg={fold_deg:.0f}, {len(findings)} findings"
    ]
    for kind, a, b, msg in findings:
        lines.append(f"[{kind:11s}] {a}: {msg}")
    text = "\n".join(lines)
    if verbose:
        print(text)
    return {"parts": len(parts), "findings": findings, "text": text}


def clearance(moving, against=None, min_clearance=0.01, exclude=("Ground",),
              max_samples=2048, verbose=True):
    """Measure explicit minimum clearances between moving parts and other visible objects.

    `moving` and `against` accept a name prefix string or iterable of prefixes.
    If `against` is None, each moving object is checked against all other visible meshes.
    """
    mov_pre = _as_prefixes(moving)
    if not mov_pre:
        raise ValueError("moving must be a non-empty prefix string or iterable of prefixes")
    ag_pre = _as_prefixes(against)
    parts = _collect_parts(names=None, exclude=exclude, max_samples=max_samples)
    mov_parts = [p for p in parts if any(p.name.startswith(pre) for pre in mov_pre)]
    if ag_pre is None:
        ag_parts = [p for p in parts if p not in mov_parts]
    else:
        ag_parts = [p for p in parts if any(p.name.startswith(pre) for pre in ag_pre)]

    violations = []
    nearest = {}
    checked = 0
    for m in mov_parts:
        best_d = 1e9
        best_name = ""
        for o in ag_parts:
            if o.name == m.name:
                continue
            checked += 1
            if m.bvh.overlap(o.bvh):
                d = 0.0
            else:
                d = min(m.min_dist_to(o), o.min_dist_to(m))
            if d < best_d:
                best_d = d
                best_name = o.name
            if d < min_clearance:
                violations.append((
                    "CLEARANCE", m.name, o.name,
                    f"clearance {d * 1000:.1f} mm < required {min_clearance * 1000:.1f} mm",
                    d,
                ))
        nearest[m.name] = (best_name, best_d if best_d < 1e8 else None)

    violations.sort(key=lambda f: f[4])
    lines = [
        f"mesh_audit.clearance: {len(mov_parts)} moving vs {len(ag_parts)} target parts "
        f"({checked} pairs), min={min_clearance * 1000:.1f} mm, {len(violations)} violations"
    ]
    for kind, a, b, msg, _ in violations:
        lines.append(f"[{kind:11s}] {a} <-> {b}: {msg}")
    for mname, (oname, d) in nearest.items():
        dstr = f"{d * 1000:.1f} mm (to {oname})" if d is not None else "none"
        lines.append(f"  nearest {mname}: {dstr}")
    text = "\n".join(lines)
    if verbose:
        print(text)
    return {
        "checked": checked,
        "violations": [(k, a, b, msg) for k, a, b, msg, _ in violations],
        "nearest": nearest,
        "text": text,
    }


def _check_symmetry(p, byname, tol, sym_axis):
    if sym_axis is None:
        return None
    for s_left, s_right, default_axis in _SYM_PAIRS:
        if not p.name.endswith(s_left):
            continue
        q = byname.get(p.name[:-len(s_left)] + s_right)
        if q is None:
            continue
        axis = default_axis if sym_axis == "auto" else sym_axis.upper()
        if axis == "X":
            dev = max(
                abs(p.mn.x + q.mx.x), abs(p.mx.x + q.mn.x),
                abs(p.mn.y - q.mn.y), abs(p.mx.y - q.mx.y),
                abs(p.mn.z - q.mn.z), abs(p.mx.z - q.mx.z),
            )
        elif axis == "Y":
            dev = max(
                abs(p.mn.x - q.mn.x), abs(p.mx.x - q.mx.x),
                abs(p.mn.y + q.mx.y), abs(p.mx.y + q.mn.y),
                abs(p.mn.z - q.mn.z), abs(p.mx.z - q.mx.z),
            )
        else:
            continue
        if dev > tol:
            return ("ASYMMETRY", p.name, q.name, f"mirror deviation {dev * 1000:.0f} mm (axis {axis})")
    return None


def run(tol=0.003, gap=0.02, allow=(), names=None, exclude=("Ground",), groups=None,
        show_joins=False, verbose=True, ground_z=0.0, sym_axis="auto", check_winding=True,
        check_zfight=True, zfight_gap=0.002, check_organic=False, max_samples=2048):
    """Audit visible renderable mesh objects for contacts, intersections, winding, z-fighting,
    floating/gaps, symmetry, ground clearance, and optional organic thickness/folds."""
    parts = _collect_parts(names=_as_prefixes(names), exclude=exclude, max_samples=max_samples)
    byname = {p.name: p for p in parts}

    def assembly(p):
        for pre, g in (groups or ()):
            if p.name.startswith(pre):
                return g
        return ("mat:" + p.material) if p.material else ("obj:" + p.name)

    def allowed(a, b):
        for x, y in allow:
            if (a.startswith(x) and b.startswith(y)) or (a.startswith(y) and b.startswith(x)):
                return True
        return False

    findings = []
    touching = {p.name: False for p in parts}
    nearest = {p.name: 1e9 for p in parts}

    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
            if not a.bbox_overlap(b, max(gap, zfight_gap if check_zfight else 0.0)):
                continue
            pairs = a.bvh.overlap(b.bvh)
            fa, da = b.inside_fraction_and_depth(a)   # a's samples inside b
            fb, db = a.inside_fraction_and_depth(b)   # b's samples inside a
            cross_depth = _overlap_depth(a, b, pairs) if pairs else 0.0
            depth = max(da, db, cross_depth)
            buried = (fa >= 0.98 and b.closed) or (fb >= 0.98 and a.closed)

            if pairs or buried:
                touching[a.name] = touching[b.name] = True
                nearest[a.name] = nearest[b.name] = 0.0
                if fa >= 0.98 and b.closed:
                    findings.append(("BURIED", a.name, b.name, f"{a.name} lies entirely inside {b.name}"))
                elif fb >= 0.98 and a.closed:
                    findings.append(("BURIED", b.name, a.name, f"{b.name} lies entirely inside {a.name}"))
                elif pairs and depth > tol and not allowed(a.name, b.name):
                    kind = "JOIN" if assembly(a) == assembly(b) else "INTERSECT"
                    if kind == "INTERSECT" or show_joins:
                        tag = "open-mesh/plane" if (not a.closed or not b.closed or max(da, db) <= tol) else "volume"
                        findings.append((
                            kind, a.name, b.name,
                            f"penetration {depth * 1000:.0f} mm ({tag}), {len(pairs)} tri pairs, "
                            f"{fa * 100:.0f}% of {a.name} inside / {fb * 100:.0f}% of {b.name} inside",
                        ))
            else:
                d = min(a.min_dist_to(b), b.min_dist_to(a))
                nearest[a.name] = min(nearest[a.name], d)
                nearest[b.name] = min(nearest[b.name], d)
                if d <= tol:
                    touching[a.name] = touching[b.name] = True

            if check_zfight and not allowed(a.name, b.name) and a.bbox_overlap(b, zfight_gap):
                hits = (
                    _zfight_hits(a, b, zfight_gap, max_samples)
                    + _zfight_hits(b, a, zfight_gap, max_samples)
                )
                if hits > 0:
                    findings.append((
                        "ZFIGHT", a.name, b.name,
                        f"{hits} same-facing coplanar sample(s) within {zfight_gap * 1000:.1f} mm",
                    ))

    for p in parts:
        if check_winding and p.closed and p.signed_volume is not None and p.signed_volume < -1e-9:
            findings.append((
                "INSIDE_OUT", p.name, "",
                f"inverted winding (signed volume {p.signed_volume:.6f})",
            ))
        if not touching[p.name]:
            d = nearest[p.name]
            if d < 1e8 and d <= gap:
                findings.append(("GAP", p.name, "", f"nearest surface {d * 1000:.1f} mm away (not touching)"))
            else:
                findings.append((
                    "FLOATING", p.name, "",
                    f"touches nothing (nearest {d * 1000:.0f} mm)" if d < 1e8 else "touches nothing",
                ))
        if ground_z is not None and p.mn.z < ground_z - tol:
            findings.append(("BELOWGROUND", p.name, "", f"min z = {p.mn.z:.3f} (ground {ground_z:.3f})"))
        sym_hit = _check_symmetry(p, byname, tol, sym_axis)
        if sym_hit is not None:
            findings.append(sym_hit)
        if check_organic:
            findings.extend(_organic_findings_for_part(p, max_samples=max_samples))

    order = {
        "INTERSECT": 0, "BURIED": 1, "INSIDE_OUT": 2, "ZFIGHT": 3,
        "FLOATING": 4, "GAP": 5, "THIN": 6, "FOLD": 7,
        "ASYMMETRY": 8, "BELOWGROUND": 9, "JOIN": 10,
    }
    open_parts = [p.name for p in parts if not p.closed]
    findings.sort(key=lambda f: (order[f[0]], f[1]))
    lines = [
        f"mesh_audit: {len(parts)} parts ({len(open_parts)} open/non-watertight: "
        f"{', '.join(open_parts[:12])}{'...' if len(open_parts) > 12 else ''}), "
        f"tol={tol * 1000:.0f}mm gap={gap * 1000:.0f}mm, {len(findings)} findings"
    ]
    for kind, a, b, msg in findings:
        lines.append(f"[{kind:11s}] {a}{' <-> ' + b if b else ''}: {msg}")
    text = "\n".join(lines)
    if verbose:
        print(text)
    _store_report(text)
    return {"parts": len(parts), "findings": findings, "text": text}


if __name__ == "__main__":
    result = run()
