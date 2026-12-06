"""polystyle: the faceted medium-poly look as code (Blender 4.x / 5.x, bpy + bmesh).  Theme-free: the SAME rules make a
space colony, a future-tech city or a Nordic village; only shapes and palette change (see ../SKILL.md, "Themes").

Two ways to use it
  A. Build new assets in the style:   b = bmesh.new(); cylinder(b, r=0.3, h=1.0); ...; obj = finish(b, "Barrel", mats)
  B. Restyle an existing scene:       stylize_scene(bpy.data.collections["Props"])   (any imported / modelled meshes)

Every number lives in STYLE.  The defaults were measured on the Mars colony (2026-12-05): a flat-shaded UV sphere of
~24 x 16 for an ordinary round part, one flat chamfer on hard edges, plants capped at ~15k triangles, faceted ground at
1 / 2 / 4 m, columnar + faceted-boulder rocks.  Change STYLE, not the functions, to push the tier lower or higher.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

STYLE = dict(
    # round sections: sides by radius (m).  The heart of the look: an ordinary part (0.04-0.5 m) gets 24 sides.
    seg_by_radius=((0.012, 12), (0.04, 16), (0.5, 24), (3.0, 32), (1e9, 48)),
    # thin swept things (cables, ropes, stems, rails): fewer sides
    sweep_by_radius=((0.006, 6), (0.015, 8), (0.05, 12), (0.3, 16), (1e9, 24)),
    sphere_rings=2.0 / 3.0,          # rings = sides x 2/3  (24 -> 16, the reference UV sphere)
    capsule_rings=4,                 # rings per rounded end
    chamfer_min=0.004,               # hard edges get ONE flat chamfer of the part's edge radius, if >= chamfer_min
    chamfer_max=0.03,                #   capped here (never a multi-segment round bevel)
    chamfer_angle=30.0,              # only edges sharper than this (deg) are chamfered when restyling
    flat=True,                       # flat (faceted) shading everywhere: the facets ARE the style
    min_part=0.012,                  # loose parts smaller than this (bounding-box diagonal, m) are dropped
    # triangle budget for one asset of bounding-box diagonal d (m): budget_k * d ** budget_p, organic assets capped
    budget_k=2500.0, budget_p=1.4, budget_min=24, organic_cap=15000,
    facet_angle=15.0,                # = 360 / 24: the facet angle of an ordinary round part (reporting / checks)
    min_facets=64,                   # restyle never goes below this many triangles
    terrain_res=(1.0, 2.0, 4.0),     # ground facet size (m): near the play area / walkable / distant scenery
)


# ------------------------------------------------------------------ the numbers
def segments(r, table=None):
    """Sides of a round section of radius r (m)."""
    for lim, n in (table or STYLE['seg_by_radius']):
        if r < lim:
            return n
    return (table or STYLE['seg_by_radius'])[-1][1]


def budget(diag, organic=False):
    """Triangle budget for an asset whose bounding box diagonal is `diag` metres."""
    t = max(STYLE['budget_min'], int(STYLE['budget_k'] * max(diag, 0.01) ** STYLE['budget_p']))
    return min(t, STYLE['organic_cap']) if organic else t


# ------------------------------------------------------------------ A. building blocks
def _m(loc=(0, 0, 0), rot=(0, 0, 0)):
    from mathutils import Euler
    return Matrix.Translation(Vector(loc)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()


def chamfer(bm, verts, width, min_angle=None):
    """ONE flat chamfer on the crease edges (dihedral > min_angle) between `verts`."""
    if width < STYLE['chamfer_min']:
        return
    width = min(width, STYLE['chamfer_max'])
    lim = math.radians(STYLE['chamfer_angle'] if min_angle is None else min_angle)
    vs = set(verts)
    bm.normal_update()
    edges = [e for e in bm.edges if e.verts[0] in vs and e.verts[1] in vs and len(e.link_faces) == 2
             and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0) > lim]
    if edges:
        try:
            bmesh.ops.bevel(bm, geom=edges, offset=width, offset_type='OFFSET', segments=1, profile=0.5,
                            affect='EDGES', clamp_overlap=True)
        except TypeError:
            bmesh.ops.bevel(bm, geom=edges, offset=width, segments=1, profile=0.5, affect='EDGES')


def box(bm, size, loc=(0, 0, 0), rot=(0, 0, 0), edge=0.015):
    """Box (centre at loc) with one chamfer on its edges."""
    M = _m(loc, rot) @ Matrix.Diagonal((*size, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=M)
    chamfer(bm, res['verts'], min(edge, 0.3 * min(size)))
    return res['verts']


def cylinder(bm, r, h, loc=(0, 0, 0), rot=(0, 0, 0), r2=None, edge=0.01, sides=None):
    """Cylinder / cone along local Z, centred at loc; sides by radius; chamfered rims."""
    n = sides or segments(max(r, r2 or 0.0))
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=r,
                                radius2=r if r2 is None else r2, depth=h, matrix=_m(loc, rot))
    rmin = r if r2 is None else min(r, r2)
    if rmin > 1e-5:
        chamfer(bm, res['verts'], min(edge, 0.3 * rmin, 0.3 * h))
    return res['verts']


def sphere(bm, r, loc=(0, 0, 0), scale=(1, 1, 1)):
    n = segments(r * max(scale))
    res = bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=max(4, int(round(n * STYLE['sphere_rings']))), radius=r,
                                    matrix=_m(loc) @ Matrix.Diagonal((*scale, 1.0)))
    return res['verts']


def lathe(bm, profile, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Surface of revolution: profile [(radius, z), ...] bottom to top (radius 0 closes a pole). Pots, posts, helmets."""
    n = segments(max(p[0] for p in profile))
    M = _m(loc, rot)
    rings = [[bm.verts.new(M @ Vector((0, 0, z)))] if rr <= 1e-6 else
             [bm.verts.new(M @ Vector((rr * math.cos(2 * math.pi * k / n), rr * math.sin(2 * math.pi * k / n), z)))
              for k in range(n)] for rr, z in profile]
    fs = []
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            k2 = (k + 1) % n
            if len(A) == 1 and len(B) > 1:
                fs.append(bm.faces.new((A[0], B[k2], B[k])))
            elif len(B) == 1 and len(A) > 1:
                fs.append(bm.faces.new((A[k], A[k2], B[0])))
            elif len(A) > 1:
                fs.append(bm.faces.new((A[k], A[k2], B[k2], B[k])))
    if len(rings[0]) > 1:
        fs.append(bm.faces.new(list(reversed(rings[0]))))
    if len(rings[-1]) > 1:
        fs.append(bm.faces.new(rings[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    return [v for r_ in rings for v in r_]


def sweep(bm, pts, r, steps=3, taper=None):
    """Tube along a path (cables, ropes, rails, branches): Catmull-Rom path, sides by radius (sweep table)."""
    P = [Vector(p) for p in pts]
    if len(P) > 2:
        Q = []
        for i in range(len(P) - 1):
            p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
            for k in range(steps):
                t = k / steps
                Q.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
        Q.append(P[-1])
        P = Q
    n = segments(r, STYLE['sweep_by_radius'])
    T = [(P[min(len(P) - 1, i + 1)] - P[max(0, i - 1)]).normalized() for i in range(len(P))]
    up = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    N = (up - T[0] * up.dot(T[0])).normalized()
    rings = []
    L = sum((P[i + 1] - P[i]).length for i in range(len(P) - 1)) or 1.0
    acc = 0.0
    for i, p in enumerate(P):
        if i:
            acc += (P[i] - P[i - 1]).length
            ax = T[i - 1].cross(T[i])
            if ax.length > 1e-9:
                N = Matrix.Rotation(T[i - 1].angle(T[i]), 3, ax.normalized()) @ N
            N = (N - T[i] * N.dot(T[i])).normalized()
        Bn = T[i].cross(N)
        s = r * (taper(acc / L) if taper else 1.0)
        rings.append([bm.verts.new(p + (N * math.cos(2 * math.pi * k / n) + Bn * math.sin(2 * math.pi * k / n)) * s)
                      for k in range(n)])
    fs = [bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k])) for A, B in zip(rings, rings[1:]) for k in range(n)]
    fs += [bm.faces.new(list(reversed(rings[0]))), bm.faces.new(rings[-1])]
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    return [v for r_ in rings for v in r_]


def prism(bm, pts2d, h, loc=(0, 0, 0), rot=(0, 0, 0), edge=0.01):
    """Extrude a 2D outline [(x, y)] along Z by h: brackets, gables, carved planks, hull plates."""
    M = _m(loc, rot)
    A = [bm.verts.new(M @ Vector((x, y, 0))) for x, y in pts2d]
    B = [bm.verts.new(M @ Vector((x, y, h))) for x, y in pts2d]
    n = len(A)
    fs = [bm.faces.new(list(reversed(A))), bm.faces.new(B)] + [bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i])) for i in range(n)]
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    chamfer(bm, A + B, edge)
    return A + B


def finish(bm, name, materials=(), collection=None, organic=False):
    """bmesh -> flat-shaded mesh object; organic assets are capped to their budget.  Returns the object."""
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in materials:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(ob)
    if organic:
        cap_triangles(ob, budget(_diag(ob), organic=True))
    flat_shade(ob.data)
    return ob


# ------------------------------------------------------------------ B. restyling existing meshes
def _diag(ob):
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return (Vector([max(v[i] for v in bb) for i in range(3)]) - Vector([min(v[i] for v in bb) for i in range(3)])).length


def tris(me):
    me.calc_loop_triangles()
    return len(me.loop_triangles)


def flat_shade(me):
    """Faceted shading: flat polygons, no custom split normals."""
    me.polygons.foreach_set('use_smooth', [False] * len(me.polygons))
    for nm in ('custom_normal',):
        a = me.attributes.get(nm)
        if a is not None:
            try:
                me.attributes.remove(a)
            except Exception:
                pass
    me.update()


def _apply_mod(ob, kind, **kw):
    md = ob.modifiers.new('_ps', kind)
    for k, v in kw.items():
        setattr(md, k, v)
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    ob.modifiers.remove(md)
    old = ob.data
    ob.data = new
    if old.users == 0:
        bpy.data.meshes.remove(old)


def cap_triangles(ob, target):
    """Collapse-decimate to at most `target` triangles (faceted planes, the stylized-foliage look)."""
    n = tris(ob.data)
    if n > target > 0:
        _apply_mod(ob, 'DECIMATE', decimate_type='COLLAPSE', ratio=target / n, use_collapse_triangulate=True)


def drop_micro_parts(ob, min_diag=None):
    """Delete loose mesh islands smaller than min_diag (screws, rivets, specks)."""
    min_diag = STYLE['min_part'] if min_diag is None else min_diag
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    seen, kill = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        stack, isl = [v], []
        seen.add(v)
        while stack:
            u = stack.pop()
            isl.append(u)
            for e in u.link_edges:
                w = e.other_vert(u)
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
        lo = Vector([min(u.co[i] for u in isl) for i in range(3)])
        hi = Vector([max(u.co[i] for u in isl) for i in range(3)])
        if (hi - lo).length < min_diag:
            kill.extend(isl)
    if kill:
        bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
    return len(kill)


def curved_angle(me):
    """Length-weighted mean angle (deg) between neighbouring faces over the CURVED edges (0.5-40 deg: not the flat
    interiors, not the hard creases).  A 96-segment sphere reads ~3.8; the 24 x 16 reference sphere ~15."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    s = w = 0.0
    for e in bm.edges:
        if len(e.link_faces) == 2:
            a = math.degrees(e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0))
            if 0.5 < a < 40.0:
                L = e.calc_length()
                s += a * L
                w += L
    bm.free()
    return s / w if w else 0.0


def facet_target(me):
    """Triangles that give every curved region the style's density, in ONE pass (re-measuring a decimated mesh
    under-reads: collapses leave near-flat edges).  Per curved edge: local radius r = length / angle, wanted edge
    length = 2 pi r / segments(r) (the same side table as built parts: 12 / 16 / 24 / 32 / 48), and the mesh scales by
    the length-weighted mean of (length / wanted)^2."""
    n = tris(me)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    acc = wsum = 0.0
    for e in bm.edges:
        if len(e.link_faces) != 2:
            continue
        a = e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0)
        if not (math.radians(0.5) < a < math.radians(40.0)):
            continue
        L = e.calc_length()
        r = L / a
        want = 2 * math.pi * r / segments(r)
        acc += L * min(1.0, (L / want) ** 2)
        wsum += L
    bm.free()
    if wsum == 0.0:
        return n
    return max(STYLE['min_facets'], int(n * acc / wsum))


def stylize_object(ob, organic=None, chamfer_width=None):
    """Bring ONE existing mesh to the tier: drop micro parts, decimate curved surfaces to the style's facet density
    (facet_angle, i.e. ~24 sides round a circle), never above the size budget, add one chamfer on hard edges (hard
    surface only), flat shade.  organic=None guesses (thin, many-faced meshes: foliage, cloth)."""
    if ob.type != 'MESH' or not ob.data.polygons:
        return {}
    before = tris(ob.data)
    d = _diag(ob)
    dropped = drop_micro_parts(ob)
    if organic is None:      # foliage / cloth: lots of faces relative to its volume
        dims = sorted(ob.dimensions)
        organic = before > budget(d) and dims[0] < 0.08 * max(dims[2], 1e-3)
    cap_triangles(ob, min(facet_target(ob.data), budget(d, organic=organic)))
    if not organic:
        w = chamfer_width if chamfer_width is not None else min(STYLE['chamfer_max'], 0.012 * d)
        if w >= STYLE['chamfer_min']:
            _apply_mod(ob, 'BEVEL', width=w, segments=1, limit_method='ANGLE',
                       angle_limit=math.radians(STYLE['chamfer_angle']), harden_normals=False)
    flat_shade(ob.data)
    return {'name': ob.name, 'tris_before': before, 'tris_after': tris(ob.data), 'organic': organic, 'dropped_verts': dropped}


def stylize_scene(collection=None):
    """Restyle every mesh in `collection` (or the scene).  Linked duplicates are processed once."""
    obs = [o for o in (collection.all_objects if collection else bpy.context.scene.objects) if o.type == 'MESH']
    done, out = set(), []
    for o in obs:
        if o.data.name in done:
            continue
        done.add(o.data.name)
        out.append(stylize_object(o))
    return out


# ------------------------------------------------------------------ terrain and scenery generators
def faceted_terrain(height_fn, x0, y0, x1, y1, res=None, name='Terrain', collection=None, materials=()):
    """Ground as flat facets of `res` metres (default: the near size).  height_fn(x, y) -> z (numpy-friendly scalars)."""
    res = res or STYLE['terrain_res'][0]
    nx, ny = max(1, int(round((x1 - x0) / res))), max(1, int(round((y1 - y0) / res)))
    bm = bmesh.new()
    V = [[bm.verts.new((x0 + i * res, y0 + j * res, float(height_fn(x0 + i * res, y0 + j * res)))) for i in range(nx + 1)]
         for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            a, b, c, d = V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]
            if (i + j) % 2:        # alternate the diagonal: facets read as a crafted mesh, not a regular grid
                bm.faces.new((a, b, c)); bm.faces.new((a, c, d))
            else:
                bm.faces.new((a, b, d)); bm.faces.new((b, c, d))
    return finish(bm, name, materials, collection)


def rock_boulder(seed=1, npts=18, squash=0.75, edge=0.07):
    """Faceted boulder (unit radius): convex hull, merged near-coplanar facets, one chamfer, flat bottom.  ~80-260 tris."""
    import random
    rnd = random.Random(seed)
    bm = bmesh.new()
    for _ in range(npts):
        v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() * (0.8 + 0.3 * rnd.random())
        bm.verts.new((v.x, v.y, v.z * squash))
    bmesh.ops.convex_hull(bm, input=list(bm.verts))
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(9), verts=list(bm.verts), edges=list(bm.edges))
    chamfer(bm, list(bm.verts), edge, min_angle=1.0)
    for v in bm.verts:
        v.co.z = max(v.co.z, -0.42)
    return bm


def rock_columns(seed=1, n=(5, 9), sides=(5, 6), edge=0.05):
    """Columnar cluster (unit box): chamfered polygonal columns of different heights with slanted broken tops.
    Basalt on Mars, standing stones / rune pillars in a Nordic theme, crystal clusters in sci-fi."""
    import random
    rnd = random.Random(seed)
    bm = bmesh.new()
    placed = []
    k = rnd.randint(*n)
    for _ in range(300):
        if len(placed) >= k:
            break
        a, rr = rnd.random() * 2 * math.pi, 0.75 * math.sqrt(rnd.random())
        x, y, cr = math.cos(a) * rr, math.sin(a) * rr, 0.2 + 0.14 * rnd.random()
        if all(math.hypot(x - px, y - py) >= (cr + pr) * 0.82 for px, py, pr in placed):
            placed.append((x, y, cr))
    for x, y, cr in placed:
        sd = rnd.randint(*sides)
        h = (0.55 + 0.75 * rnd.random()) * (1.15 - 0.45 * math.hypot(x, y))
        sp = rnd.random() * 2 * math.pi
        tilt = Vector((rnd.gauss(0, 0.35), rnd.gauss(0, 0.35), 1.0)).normalized()
        ring = [(x + math.cos(sp + 2 * math.pi * j / sd) * cr * (0.9 + 0.2 * rnd.random()),
                 y + math.sin(sp + 2 * math.pi * j / sd) * cr * (0.9 + 0.2 * rnd.random())) for j in range(sd)]
        A = [bm.verts.new((px, py, -0.45)) for px, py in ring]
        T = [bm.verts.new((px, py, h - (tilt.x * (px - x) + tilt.y * (py - y)) / max(tilt.z, 0.3))) for px, py in ring]
        fs = [bm.faces.new(list(reversed(A))), bm.faces.new(T)] + [bm.faces.new((A[j], A[(j + 1) % sd], T[(j + 1) % sd], T[j])) for j in range(sd)]
        bmesh.ops.recalc_face_normals(bm, faces=fs)
        chamfer(bm, T, min(edge, cr * 0.3), min_angle=1.0)
    return bm


def stacked_cone_tree(height=6.0, tiers=6, radius=1.6, trunk_r=0.18, seed=1):
    """Stylized conifer from the landscape reference: a trunk and stacked faceted cone tiers with jagged, drooping rims."""
    import random
    rnd = random.Random(seed)
    bm = bmesh.new()
    cylinder(bm, trunk_r, height * 0.35, loc=(0, 0, height * 0.175), r2=trunk_r * 0.7, edge=0.0)
    for t in range(tiers):
        f = t / max(1, tiers - 1)
        z0 = height * (0.22 + 0.68 * f)
        r = radius * (1.0 - 0.75 * f) * (0.92 + 0.16 * rnd.random())
        n = max(8, segments(r) // 2)           # foliage tiers: half the sides of a solid part, rims jagged
        rim = [bm.verts.new((math.cos(2 * math.pi * k / n) * r * (0.85 if k % 2 else 1.0),
                             math.sin(2 * math.pi * k / n) * r * (0.85 if k % 2 else 1.0),
                             z0 - (0.25 if k % 2 else 0.4) * r)) for k in range(n)]
        tip = bm.verts.new((0, 0, z0 + r * 0.9))
        fs = [bm.faces.new((rim[k], rim[(k + 1) % n], tip)) for k in range(n)] + [bm.faces.new(list(reversed(rim)))]
        bmesh.ops.recalc_face_normals(bm, faces=fs)
    return bm
