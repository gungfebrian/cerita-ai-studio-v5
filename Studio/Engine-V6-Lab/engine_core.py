"""Adaptor KayKit SB01 dan bake lokal. Impor Blender hanya di worker."""

import sys

sys.dont_write_bytecode = True
sys.modules.setdefault("engine_core", sys.modules[__name__])
import math, random, json
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector as V, Euler, Matrix

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
AV = ROOT / "Aura-Video"
sys.path[:0] = [str(HERE.parent / "Alat"), str(AV / "V3-Bible")]
import mixamo_nla_helper as nla, rig_and_props_v3 as rp, camera_rig_cinema as cr

R = math.radians


def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    return o


def _fin(o, name, m, parent, loc, rot, sm=True):
    o.name = name
    o.location = loc
    o.rotation_euler = rot
    if m:
        o.data.materials.append(m)
    if parent:
        o.parent = parent
    if sm:
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def box(name, dims, loc, m, parent=None, rot=(0, 0, 0), bev=0.012, seg=2, world_uv=False):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = V((v.co.x * dims[0], v.co.y * dims[1], v.co.z * dims[2]))
    b = min(bev, min(dims) * 0.45)
    if b > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=seg, profile=0.5, affect="EDGES")
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        ax = max(range(3), key=lambda i: abs(f.normal[i]))
        u, w = [i for i in range(3) if i != ax]
        for l in f.loops:
            l[uv].uv = (
                l.vert.co[u] + (loc[u] if world_uv else 0) + 0.5,
                l.vert.co[w] + (loc[w] if world_uv else 0) + 0.5,
            )
    bm.to_mesh(me)
    bm.free()
    return _fin(link(bpy.data.objects.new(name, me)), name, m, parent, loc, rot, False)


def prim(kind, name, loc, m, parent=None, rot=(0, 0, 0), scale=(1, 1, 1), flat=False, **k):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(**k)
    o = bpy.context.active_object
    _fin(o, name, m, parent, loc, rot, not flat)
    o.scale = scale
    return o


def sph(name, r, loc, m, parent=None, scale=(1, 1, 1), rot=(0, 0, 0), seg=24):
    return prim("uv_sphere", name, loc, m, parent, rot, scale, radius=r, segments=seg, ring_count=seg // 2)


def cyl(name, r, d, loc, m, parent=None, rot=(0, 0, 0), v=24):
    o = prim("cylinder", name, loc, m, parent, rot, radius=r, depth=d, vertices=v)
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return o


def tor(name, R1, r, loc, m, parent=None, rot=(0, 0, 0), scale=(1, 1, 1)):
    return prim(
        "torus",
        name,
        loc,
        m,
        parent,
        rot,
        scale,
        major_radius=R1,
        minor_radius=r,
        major_segments=36,
        minor_segments=10,
    )


def empty(name, loc=(0, 0, 0), parent=None):
    o = link(bpy.data.objects.new(name, None), parent)
    o.location = loc
    return o


def lamp(kind, name, loc, col, energy, size=0.6, tgt=None, parent=None, **k):
    d = bpy.data.lights.new(name, kind)
    d.color = col
    d.energy = energy
    if kind == "AREA":
        d.size = size
    elif kind == "SUN":
        d.angle = size
    else:
        d.shadow_soft_size = size
    for a, b in k.items():
        setattr(d, a, b)
    o = link(bpy.data.objects.new(name, d), parent)
    o.location = loc
    if tgt is not None:
        o.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


class Bake:
    """rekam nilai python tiap frame -> kunci LINEAR (motion blur nyata); frame terakhir sebelum potongan = CONSTANT"""

    def __init__(s, f0, f1):
        s.f0, s.f1, s.nf, s.ch = f0, f1, f1 - f0 + 1, {}

    def add(s, st, attr, n=0):
        s.ch[(st.id_data, st.path_from_id(attr) if not isinstance(st, bpy.types.ID) else attr)] = (
            st,
            attr,
            n,
            np.zeros((s.nf, max(1, n))),
        )

    def obj(s, o, hide=False, rot="rotation_euler"):
        for a, n in (("location", 3), (rot, 3 if rot == "rotation_euler" else 4), ("scale", 3)):
            s.add(o, a, n)
        if hide:
            s.add(o, "hide_render")

    def snap(s, f):
        for st, a, n, arr in s.ch.values():
            arr[f - s.f0] = getattr(st, a)[:] if n else (st[a[2:-2]] if a[0] == "[" else getattr(st, a))

    def write(s, cuts=()):
        last = np.zeros(s.nf, bool)
        last[-1] = True
        for c in cuts:
            if s.f0 < c <= s.f1:
                last[c - s.f0 - 1] = True
        by = {}
        fr = np.arange(s.f0, s.f1 + 1, dtype=float)
        for (idb, path), (st, a, n, arr) in s.ch.items():
            by.setdefault(idb, []).append((path, a, n, arr))
        for idb, L in by.items():
            ad = idb.animation_data or idb.animation_data_create()
            act = bpy.data.actions.new("SB_" + idb.name[:40])
            sl = act.slots.new(id_type=idb.id_type, name="s")
            cb = act.layers.new("l").strips.new(type="KEYFRAME").channelbag(sl, ensure=True)
            for path, a, n, arr in L:
                if a == "rotation_quaternion":
                    for i in range(1, s.nf):
                        if np.dot(arr[i], arr[i - 1]) < 0:
                            arr[i] *= -1
                if a == "rotation_euler":
                    for i in range(1, s.nf):
                        if not last[i - 1]:
                            arr[i] = arr[i - 1] + (arr[i] - arr[i - 1] + np.pi) % (2 * np.pi) - np.pi
                for i in range(max(1, n)):
                    v = arr[:, i]
                    fc = cb.fcurves.new(path, index=i if n else 0)
                    if a == "hide_render":
                        k = np.arange(s.nf)
                    elif np.ptp(v) < 1e-7:
                        k = np.array([0])
                    else:
                        same = np.zeros(s.nf, bool)
                        same[1:-1] = (
                            (np.abs(v[1:-1] - v[:-2]) < 1e-7) & (np.abs(v[1:-1] - v[2:]) < 1e-7) & ~last[1:-1]
                        )
                        k = np.where(~same)[0]
                    fc.keyframe_points.add(len(k))
                    co = np.empty(2 * len(k))
                    co[::2] = fr[k]
                    co[1::2] = v[k]
                    fc.keyframe_points.foreach_set("co", co)
                    fc.keyframe_points.foreach_set(
                        "interpolation", np.where(last[k] | (a == "hide_render"), 0, 1).astype(np.int32)
                    )
                    fc.update()
            ad.action = act
            ad.action_slot = sl


# ============================ RIG ============================
BONES = [
    "root",
    "hips",
    "spine",
    "chest",
    "head",
    "upperarm.l",
    "lowerarm.l",
    "wrist.l",
    "hand.l",
    "upperarm.r",
    "lowerarm.r",
    "wrist.r",
    "hand.r",
    "upperleg.l",
    "lowerleg.l",
    "foot.l",
    "toes.l",
    "upperleg.r",
    "lowerleg.r",
    "foot.r",
    "toes.r",
]
CLIPS = {}


class Char:
    """depan karakter = -Y lokal; face(deg): 0 = hadap -Y dunia, 180 = hadap +Y"""

    def __init__(s, name, glb, drop=(), head=None):
        b4 = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(AV / "Assets/CC0-Models" / glb), import_shading="NORMALS")
        new = [o for o in bpy.data.objects if o not in b4]
        s.name = name
        s.root = empty(name)
        s.arm = next(o for o in new if o.type == "ARMATURE")
        s.objs = {}
        for o in new:
            if o.type != "MESH":
                if o.parent is None:
                    o.parent = s.root
                continue
            part = o.name.split(".")[0].split("_")[-1]
            if o.name.startswith("Icosphere"):
                bpy.data.objects.remove(o)
                continue
            if part in drop:
                o.hide_render = o.hide_viewport = True
                continue  # Backpack / Cap / Glasses (kontrak kostum)
            s.objs[part] = o
        if head:  # kepala dari glb lain (rangka Rig_Medium identik), mis. rambut pendek
            b4 = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(AV / "Assets/CC0-Models" / head), import_shading="NORMALS")
            ex = [o for o in bpy.data.objects if o not in b4]
            h = next(o for o in ex if o.name.split(".")[0].endswith("_Head"))
            old = s.objs["Head"]
            h.parent = old.parent
            h.matrix_parent_inverse = old.matrix_parent_inverse.copy()
            h.matrix_basis = old.matrix_basis.copy()
            for md in h.modifiers:
                if md.type == "ARMATURE":
                    md.object = s.arm
            s.objs["Head"] = h
            [bpy.data.objects.remove(o) for o in [old] + [o for o in ex if o != h]]
        s.arm.animation_data_clear()
        s.L = {b: s.arm.data.bones[b].matrix_local.copy() for b in BONES}
        s.par = {b: (s.arm.data.bones[b].parent.name if s.arm.data.bones[b].parent else None) for b in BONES}
        s.rel = {b: (s.L[s.par[b]].inverted() @ s.L[b] if s.par[b] else s.L[b].copy()) for b in BONES}
        for pb in s.arm.pose.bones:
            pb.rotation_mode = "QUATERNION"
        s.q = {}
        s.l = {}
        s.lids = s.ctrl = None
        s.m_parts = []
        s.set(0, 0)

    def set(s, x, y, deg=0, z=0):
        s.root.location = (x, y, z)
        s.root.rotation_euler = (0, 0, R(deg))
        s.W = Matrix.Translation((x, y, z)) @ Matrix.Rotation(R(deg), 4, "Z")
        s.Wi = s.W.inverted()

    @staticmethod
    def sample(ch, names):
        nla.load_action_library(anim_dir=HERE / "Audio", include_kaykit_packs=True)
        for n in names:
            ch.arm.animation_data_clear()
            nla.push_nla_clip(ch.arm, n, 1, blend_in=0, blend_out=0)
            a = bpy.data.actions[n]
            N = max(1, int(round(a.frame_range[1])))
            out = []
            for i in range(N):
                bpy.context.scene.frame_set(1 + i)
                out.append(
                    (
                        {b: ch.arm.pose.bones[b].rotation_quaternion.normalized() for b in BONES},
                        {b: ch.arm.pose.bones[b].location.copy() for b in BONES},
                    )
                )
            CLIPS[n] = out
        ch.arm.animation_data_clear()

    def _get(s, n, ph):
        c = CLIPS[n]
        x = (ph % 1) * len(c)
        i = int(x) % len(c)
        u = x - int(x)
        a, b = c[i], c[(i + 1) % len(c)]
        return {k: a[0][k].slerp(b[0][k], u) for k in BONES}, {k: a[1][k].lerp(b[1][k], u) for k in BONES}

    def clip(s, n, ph=0.0, mix=None, w=0.0, hold=False):
        """klip dasar + campuran klip kedua (n2, fase2) berbobot w"""
        s.q, s.l = s._get(n, min(ph, 1 - 1 / len(CLIPS[n])) if hold else ph)
        if mix and w > 0:
            q, l = s._get(mix[0], mix[1])
            s.q = {k: s.q[k].slerp(q[k], w) for k in BONES}
            s.l = {k: s.l[k].lerp(l[k], w) for k in BONES}
        s.fk()

    def fk(s):
        s.P = {}
        for b in BONES:
            m = s.rel[b] @ Matrix.Translation(s.l[b]) @ s.q[b].to_matrix().to_4x4()
            s.P[b] = s.P[s.par[b]] @ m if s.par[b] else m

    def _rot(s, b, qa):
        p = s.P[s.par[b]] @ s.rel[b]
        s.q[b] = p.to_quaternion().inverted() @ qa

    def tilt(s, b, pitch=0, roll=0, yaw=0):
        s._rot(b, Euler((R(pitch), R(roll), R(yaw)), "XYZ").to_quaternion() @ s.P[b].to_quaternion())
        s.fk()  # pitch + = menunduk ke depan

    def look(s, tgt, w=1.0, ymax=65, pmax=32, dz=0, roll=0):
        o = s.P["head"].translation + V((0, 0, 0.38))
        d = s.Wi @ V(tgt) - o
        y = max(-R(ymax), min(R(ymax), math.atan2(d.x, -d.y)))
        p = max(-R(pmax), min(R(pmax), math.atan2(d.z, math.hypot(d.x, d.y))))
        q = Euler((-p, R(roll), y), "XYZ").to_quaternion() @ s.L["head"].to_quaternion()
        s._rot("head", s.P["head"].to_quaternion().slerp(q, w))
        s.fk()

    def hand(s, sd, C, d=(0, 1, 0), up=(0, 0, 1), w=1.0, pole=None):
        """telapak di titik dunia C, jari ke arah d, punggung tangan ke arah up"""
        if w <= 0:
            return
        W3 = s.Wi.to_3x3()
        Y = (W3 @ V(d)).normalized()
        U = W3 @ V(up)
        Z = (U - Y * U.dot(Y)).normalized()
        X = Y.cross(Z)
        H = Matrix((X, Y, Z)).transposed().to_quaternion()
        c = s.Wi @ V(C)
        wr = c - Y * 0.17
        ua, la, wb, hb = [f"{k}.{sd}" for k in ("upperarm", "lowerarm", "wrist", "hand")]
        old = {b: s.q[b].copy() for b in (ua, la, wb, hb)}
        S = (s.P["chest"] @ s.rel[ua]).translation
        a, b = (s.rel[la].translation.length, s.rel[wb].translation.length)
        v = wr - S
        D = min(v.length, (a + b) * 0.995)
        n = v.normalized()
        sx = 1 if sd == "l" else -1
        po = (W3 @ V(pole)) if pole else V((sx * 0.75, 0.35, -0.8))
        po = (po - n * po.dot(n)).normalized()
        k = (a * a - b * b + D * D) / (2 * D)
        h = math.sqrt(max(0, a * a - k * k))
        E = S + n * k + po * h
        wr2 = S + n * D
        s.miss = max(s.miss, (wr2 - wr).length)
        cq = s.P["chest"].to_quaternion() @ s.L["chest"].to_quaternion().inverted()
        for bn, dr in ((ua, E - S), (la, wr2 - E)):
            r0 = cq @ s.L[bn].to_quaternion()
            s._rot(bn, (r0 @ V((0, 1, 0))).rotation_difference(dr.normalized()) @ r0)
            s.fk()
        for bn in (wb, hb):
            s._rot(bn, H)
            s.fk()
        if w < 1:
            for bn in old:
                s.q[bn] = old[bn].slerp(s.q[bn], w)
            s.fk()

    def at(s, b, tail=True):
        return s.W @ s.P[b] @ V((0, s.arm.data.bones[b].length if tail else 0, 0))

    def eyes(s, l, r=None):
        rp.set_eyelids(s.lids, l, l if r is None else r)
        for sd in "LR":
            for k in ("lid", "rim", "sleep_lash"):
                s.lids[sd][k].hide_viewport = False

    def apply(s):
        for b in BONES:
            pb = s.arm.pose.bones[b]
            pb.rotation_quaternion = s.q[b].normalized()
            pb.location = s.l[b]

    def bake(s, B):
        B.obj(s.root)
        for b in BONES:
            B.add(s.arm.pose.bones[b], "rotation_quaternion", 4)
            B.add(s.arm.pose.bones[b], "location", 3)
        if s.lids:
            for sd in "LR":
                e = s.lids[sd]
                B.obj(e["lid"], True)
                B.add(e["rim"], "hide_render")
                B.add(e["sleep_lash"], "hide_render")
                B.add(e["sleep_lash"], "scale", 3)
        if s.ctrl:
            B.add(s.ctrl, "scale", 3)
            for o in s.m_parts:
                B.add(o, "hide_render")

    def attach(s, bone, o, pos, rot=(0, 0, 0)):
        """pos/rot pada ruang armature pose-istirahat (T-pose)"""
        b = s.arm.data.bones[bone]
        t = b.matrix_local.copy()
        t.translation = b.tail_local
        o.parent = s.arm
        o.parent_type = "BONE"
        o.parent_bone = bone
        m = t.inverted() @ (Matrix.Translation(pos) @ Euler(rot).to_matrix().to_4x4())
        o.location = m.translation
        o.rotation_euler = m.to_euler()
        return o


def surface(name, c, metal=0):
    m = bpy.data.materials.get("V6_" + name)
    if not m:
        m = bpy.data.materials.new("V6_" + name)
        m.diffuse_color = (*c, 1)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*c, 1)
        b.inputs["Metallic"].default_value = metal
        m.roughness = 0.53
        m.metallic = metal
    return m


hair = surface("Ink", (0.023, 0.027, 0.039))
skin = surface("Sienna", (0.995, 0.628, 0.44))
eye = surface("Eye", (0.009, 0.017, 0.032))
lip = surface("Umber", (0.54, 0.262, 0.19))
navy = surface("Flannel", (0.123, 0.204, 0.256))
cuff = surface("Cuff", (0.165, 0.265, 0.329))
light = surface("Matte", (0.54, 0.59, 0.58))
graphite = surface("Graphite", (0.041, 0.069, 0.088))
slate = surface("Slate", (0.088, 0.149, 0.18))
teal = surface("Glass", (0.071, 0.157, 0.185))
brass = surface("Brass", (0.83, 0.424, 0.144), 0.42)
paper = surface("Ivory", (0.92, 0.84, 0.67))
ice = surface("Ice", (0.23, 0.61, 0.70))


def paint(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.material_index = 0


def _quiff(c):
    m = hair
    rn = random.Random(3)
    for i in range(9):
        x = -0.30 + 0.075 * i
        c.attach(
            "head",
            sph(f"Jambul{i}", 0.1, (0, 0, 0), m, scale=(0.62, 1.75, 0.95), seg=16),
            (x, -0.27 + 0.10 * abs(x) + rn.uniform(-0.02, 0.02), 2.10 - 0.28 * x * x),
            (R(-38 + rn.uniform(-8, 8)), 0, R(-x * 60)),
        )


def _poni(c):
    m = hair  # belah samping rapi, disapu ke kiri layar
    for i in range(7):
        x = 0.27 - 0.085 * i
        c.attach(
            "head",
            sph(f"Poni{i}", 0.1, (0, 0, 0), m, scale=(1.05, 0.62, 1.15 - 0.05 * i), seg=20),
            (x - 0.03, -0.30 + 0.55 * x * x - 0.012 * i, 2.045 - 0.55 * x * x),
            (R(28), R(48 - 4 * i), R(-12)),
        )


def islands(me):
    weld = {}
    indices = [weld.setdefault(tuple(round(c, 4) for c in v.co), len(weld)) for v in me.vertices]
    root = list(range(len(weld)))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i

    for p in me.polygons:
        v = [find(indices[j]) for j in p.vertices]
        for k in v[1:]:
            root[k] = v[0]
    groups = {}
    for i, j in enumerate(indices):
        groups.setdefault(find(j), []).append(i)
    for group in groups.values():
        pts = np.array([me.vertices[i].co[:] for i in group])
        yield group, pts.min(0), pts.max(0)


def flat_rig(ch):
    ob = ch.objs["Head"]
    me = ob.data
    paint(ob, skin)
    for m in [eye, hair, lip]:
        me.materials.append(m)
    ixmap = {}
    for ix, lo, hi in islands(me):
        x, y, z = (lo + hi) / 2
        if abs(abs(x) - 0.188) < 0.025 and abs(z - 1.606) < 0.025 and hi[0] - lo[0] < 0.13 and y < -0.33:
            val = 1
        elif (abs(abs(x) - 0.21) < 0.03 and 1.69 < z < 1.79 and hi[1] < -0.25) or (lo[2] > 1.72 and hi[2] > 1.93):
            val = 2
        else:
            val = 0
        for j in ix:
            ixmap[j] = val
    for p in me.polygons:
        c = p.center
        p.material_index = ixmap[p.vertices[0]]
        u, v = np.mean([me.uv_layers.active.data[l].uv[:] for l in p.loop_indices], axis=0)
        if 0.17 < u < 0.275 and c.z > 1.47:
            p.material_index = 2
        if abs(c.x) < 0.17 and 1.355 < c.z < 1.455 and c.y < -0.31 and 0.77 < v < 0.81:
            p.material_index = 3
    if "Glasses" in ch.objs:
        ob = ch.objs["Glasses"]
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[p for p in bm.faces if p.material_index == 1], context="FACES")
        bm.to_mesh(ob.data)
        bm.free()
        paint(ob, hair)
    for name, ob in ch.objs.items():
        if name == "Body":
            paint(ob, navy)
            ob.data.materials.append(graphite)
            for p in ob.data.polygons:
                p.material_index = int(p.center.z < 0.62)
        if name.startswith("Leg"):
            paint(ob, graphite)
            ob.data.materials.append(hair)
            for p in ob.data.polygons:
                p.material_index = int(p.center.z < 0.13)
    for sd in "LR":
        for k in ("lid", "rim", "sleep_lash"):
            paint(ch.lids[sd][k], skin if k == "lid" else hair)


def stage(b):
    box("Floor", (7, 6, 0.08), (0, -1.2, -0.04), slate)
    box("Back", (6, 0.08, 3.5), (0, -3.5, 1.75), teal)
    box("West", (0.08, 5, 3.5), (-2.8, -1.4, 1.75), slate)
    for x in (-2.3, -1.39, -0.48, 0.43, 1.34, 2.25):
        box("WallPanel", (0.86, 0.042, 2.68), (x, -3.435, 1.48), slate, bev=0.01)
        box("WallTrim", (0.85, 0.05, 0.025), (x, -3.40, 1.05), graphite)
    for i in range(3):
        z = 0.57 + 0.54 * i
        box("Shelf", (0.43, 2.36, 0.026), (-2.44, -1.86, z), graphite)
        for k in range(15):
            h = 0.316 + 0.055 * math.sin(12 * i + k * 18)
            box(
                "File",
                (0.3, 0.134, h),
                (-2.45, -2.86 + 0.14 * k, z + h * 0.5 + 0.02),
                [navy, slate, cuff, graphite][(k + 3 * i) % 4],
            )
            box("Label", (0.009, 0.083, 0.09), (-2.297, -2.86 + 0.14 * k, z + 0.15), light)
    for x in (-2.4, -1.29, -0.18, 0.61, 1.56, 2.4):
        box("Frame", (0.055, 0.08, 2.6), (x, 0, 1.3), graphite, bev=0.008)
    for z in (0.85, 2.3):
        box("Rail", (5, 0.055, 0.041), (0, 0, z), graphite)
    box("Panel", (5, 0.036, 0.84), (0, 0.014, 0.42), navy)
    box("Corridor", (6, 0.05, 3.2), (0, 1.84, 1.6), teal)
    for x in (-1.4, -0.4, 0.6, 1.6, 2.6):
        box("Mullion", (0.09, 0.05, 3.1), (x, 1.78, 1.55), graphite)
    for z in (0.06, 0.81, 2.28):
        box("Trim", (5, 0.06, 0.03), (0, 1.78, z), slate)
    box("Door", (0.085, 0.056, 2.34), (0.72, -0.015, 1.17), slate)
    box("BaseJamb", (0.085, 0.056, 1.12), (0.72, -0.015, 0.56), slate)
    box("Plate", (0.11, 0.042, 0.28), (0.72, -0.052, 0.976), graphite, bev=0.019, seg=4)
    for z in (0.895, 1.074):
        cyl("Bolt", 0.009, 0.008, (0.72, -0.077, z), brass, rot=(R(90), 0, 0))
    H = empty("Lever pivot", (0.72, -0.075, 1))
    b.obj(H)
    cyl("Pivot", 0.045, 0.081, (0, -0.0405, 0), brass, H, (R(90), 0, 0))
    cyl("Lever", 0.026, 0.36, (0.158, -0.085, 0), brass, H, (0, R(90), 0))
    for x in (-0.022, 0.338):
        sph("LeverEnd", 0.026, (x, -0.085, 0), brass, H)
    cyl("Groove", 0.027, 0.012, (0.294, -0.085, 0), graphite, H, (0, R(90), 0))
    box("Table", (1.42, 0.62, 0.05), (-0.75, -1.55, 0.715), cuff, bev=0.018)
    for x in (-1.41, -0.09):
        for y in (-1.29, -1.81):
            box("Leg", (0.045, 0.045, 0.69), (x, y, 0.345), graphite)
    seat = empty("DeskChair", (-0.75, -2.22, 0))
    b.obj(seat)
    box("Cushion", (0.72, 0.68, 0.12), (0, 0, 0.49), graphite, seat, bev=0.05)
    box("Backrest", (0.69, 0.10, 0.88), (0, -0.34, 0.91), graphite, seat, bev=0.04)
    cyl("Pedestal", 0.056, 0.44, (0, 0, 0.22), graphite, seat)
    cyl("Base", 0.30, 0.048, (0, 0, 0.024), graphite, seat)
    for o in seat.children:
        if o.type == "MESH":
            paint(o, graphite)
    box("Computer", (0.61, 0.354, 0.019), (-0.75, -1.52, 0.752), graphite)
    lid = empty("Hinge", (-0.75, -1.352, 0.76))
    lid.rotation_euler.x = R(-14)
    box("Lid", (0.63, 0.019, 0.413), (0, 0, 0.207), graphite, lid)
    box("Screen", (0.584, 0.007, 0.368), (0, -0.012, 0.21), slate, lid)
    for j in range(6):
        z = 0.351 - j * 0.055
        box("Column", (0.042, 0.006, 0.025), (-0.24, -0.02, z), brass if j == 3 else ice, lid, bev=0.002)
        box("Line", (0.27 - j % 3 * 0.033, 0.005, 0.016), (-0.053, -0.02, z), light, lid, bev=0.002)
        box("Sum", (0.123, 0.005, 0.025), (0.194, -0.02, z), brass if j == 3 else light, lid, bev=0.003)
    for j in range(3):
        box("FilePaper", (0.27, 0.36, 0.004), (-1.23, -1.57, 0.745 + j * 0.005), paper, rot=(0, 0, R(7 * j)))
    cyl("Mug", 0.072, 0.16, (-0.26, -1.44, 0.822), navy)
    tor("Loop", 0.048, 0.012, (-0.186, -1.44, 0.82), navy, rot=(R(90), 0, 0))
    cyl("Coffee", 0.063, 0.004, (-0.26, -1.44, 0.902), hair)
    socket = empty("grip_socket", (0.168, -0.085, 0), H)
    return H, socket, seat


def split_controls(ch, b):
    """Copy disconnected islands with their original UVs and leave skin vertices intact."""
    me = ch.objs["Head"].data
    remove = set()
    pieces = {}

    def trim(mesh, indices):
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in indices], context="VERTS")
        bm.to_mesh(mesh)
        bm.free()

    for ix, lo, hi in islands(me):
        x, y, z = (lo + hi) / 2
        if (
            hi[2] > 2.22
            or lo[1] > 0.3
            or (lo[2] > 1.84 and hi[2] < 2.10 and hi[1] < 0 and lo[1] > -0.46)
            or (lo[0] > 0.44 and hi[2] - lo[2] < 0.12)
            or (lo[2] > 1.76 and lo[1] < -0.5)
            or (abs(lo[0] + hi[0]) > 0.8 and hi[1] > 0.19 and hi[1] < 0.25)
        ):
            remove.update(ix)
            continue
        if abs(abs(x) - 0.188) < 0.025 and abs(z - 1.606) < 0.025 and hi[0] - lo[0] < 0.13 and y < -0.33:
            kind = "eye"
        elif abs(abs(x) - 0.21) < 0.03 and 1.69 < z < 1.79 and hi[1] < -0.25:
            kind = "brow"
        else:
            continue
        key = kind + ("L" if x > 0 else "R")
        copy = me.copy()
        trim(copy, set(range(len(me.vertices))) - set(ix))
        center = V((x, y, z))
        for vertex in copy.vertices:
            vertex.co -= center
            if kind == "brow":
                vertex.co.z *= 0.58
        piece = link(bpy.data.objects.new(key, copy))
        paint(piece, eye if kind == "eye" else hair)
        ch.attach("head", piece, center)
        b.obj(piece)
        pieces[key] = (piece, piece.matrix_basis.copy())
        remove.update(ix)
    if len(pieces) != 4:
        raise ValueError("Unexpected KayKit facial islands")
    trim(me, remove)
    return pieces


def dress_arm(ch, side, length):
    """One skinned surface per arm. KayKit Rig_Medium rest pose, dimensions in metres."""
    if length not in ("long", "short"):
        raise ValueError("sleeve must be long or short")
    sign = 1 if side == "l" else -1
    arm = ch.objs["ArmLeft" if sign > 0 else "ArmRight"]
    # Contour from shoulder to hand. The hem folds inward into the exposed skin.
    rings = [(.102,.022),(.130,.084),(.184,.124),(.231,.145),(.280,.156),
             (.324,.157),(.355,.154),(.380,.149)]
    if length == "long":
        rings += [(.415,.142),(.451,.138),(.482,.136),(.517,.135),(.55,.131),
                  (.586,.125),(.625,.119),(.655,.114),(.689,.108),(.713,.104),
                  (.725,.100),(.728,.094),(.728,.084),(.725,.077)]
    else:
        rings += [(.410,.145),(.425,.144),(.434,.141),(.438,.136),(.438,.120),
                  (.434,.113)]
    skin_start = len(rings) - 1
    if length == "short":
        rings += [(.434,.109),(.457,.108),(.489,.109),(.529,.108),(.57,.103),
                  (.610,.097),(.645,.090),(.674,.084),(.692,.079),(.710,.076),(.725,.075)]
    rings += [(.737,.073),(.756,.066),(.775,.054),(.79,.021)]
    mesh = bpy.data.meshes.new("Sleeve."+length+"."+side)
    count = 32
    verts, faces = [], []
    for row, (x, radius) in enumerate(rings):
        center = .014 * max(0, 1 - abs(x-.454)/.26)
        for i in range(count):
            a = 2 * math.pi * i / count
            verts.append((sign*x, center+radius*math.cos(a), 1.1068+radius*math.sin(a)))
            if row:
                j, k = (row-1)*count+i, (row-1)*count+(i+1)%count
                faces.append((j,k,k+count,j+count)[::sign])
    faces += [tuple(range(count))[::-sign], tuple(range(len(verts)-count,len(verts)))[::sign]]
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(navy)
    mesh.materials.append(skin)
    for poly in mesh.polygons:
        poly.use_smooth = True
        poly.material_index = int(min(poly.vertices)//count >= skin_start)
    arm.data = mesh
    arm.vertex_groups.clear()
    upper, lower, wrist = [arm.vertex_groups.new(name=k+"."+side) for k in ("upperarm","lowerarm","wrist")]
    def smooth(t):
        t = max(0, min(1, t))
        return t*t*(3-2*t)
    for row, (x, _) in enumerate(rings):
        elbow = smooth((x-.321)/.269)
        palm = smooth((x-.634)/.116)
        indices = list(range(row*count,(row+1)*count))
        for group, weight in ((upper,1-elbow),(lower,elbow-palm),(wrist,palm)):
            if weight > 0:
                group.add(indices, weight, "REPLACE")
    next(m for m in arm.modifiers if m.type == "ARMATURE").use_deform_preserve_volume = True
    mesh.update()


def actor(name, b, sleeve=None):
    speaker = name == "Bagas"
    drop = ("Backpack", "Cap") + (("Glasses",) if speaker else ())
    c = Char(name, "Protagonist_A.glb", drop=drop, head="Protagonist_B.glb")
    c.lids = rp.attach_eyelids(c.arm, "head", name)
    (_quiff if speaker else _poni)(c)
    flat_rig(c)
    pieces = split_controls(c, b)
    c.attach("chest", tor("Collar", 0.20, 0.045, (0, 0, 0), cuff, scale=(1.05, 1, 0.85)), (0, 0, 1.225))
    for side in (-1, 1):
        c.attach(
            "chest",
            box("CollarPoint", (0.15, 0.028, 0.10), (0, 0, 0), cuff),
            (0.085 * side, -0.255, 1.185),
            (R(-24), R(24 * side), R(14 * side)),
        )
    from character_acting import Grip, FlatMouth

    c.flat = FlatMouth(c, b)
    c.grips = [Grip(c, b, sd) for sd in ("r", "l")]
    c.arm.pose.bones["head"].scale = (0.94,) * 3
    for v in c.objs["Body"].data.vertices:
        v.co.x *= 1 + 0.12 * max(0, min(1, (v.co.z - 0.77) / 0.34))
    for side in "lr":
        dress_arm(c, side, sleeve if sleeve is not None else ("long" if name == "Damar" else "short"))
    if not speaker:
        c.attach("chest", box("Placket", (0.055, 0.012, 0.40), (0, 0, 0), cuff), (0, -0.302, 0.97))
        for i in range(4):
            c.attach(
                "chest",
                cyl("Button", 0.011, 0.008, (0, 0, 0), paper, v=12),
                (0, -0.312, 1.10 - 0.11 * i),
                (R(90), 0, 0),
            )
        c.attach("chest", box("Pocket", (0.12, 0.014, 0.11), (0, 0, 0), cuff), (0.165, -0.275, 1.02))
    Char.sample(c, ["Idle_A"] if speaker else ["Sit_Chair_Idle", "Sit_Chair_StandUp", "Idle_A", "Walking_A"])
    c.bake(b)
    return c, pieces


def camera_pose(cam, shot, f, i):
    from physics_contacts import ease
    from character_acting import path

    a, b, c, d, l0, l1 = shot["camera"]
    u = ease(i, 1, shot["duration_frames"])
    pos = V(a).lerp(V(b or a), u)
    if isinstance(c, str):
        x, y, _ = path(f)
        if c == "side":
            pos.y += y
        aim = V((x, y + (0.1 if c == "side" else 0), 1.10 if c == "side" else 1.045))
    else:
        aim = V(c).lerp(V(d or c), u)
    shift, rot = cr.eval_handheld_offset(i, 24, 0.18)
    cam.location = pos + V(shift)
    cam.rotation_quaternion = (aim - cam.location).to_track_quat("-Z", "Y") @ Euler(rot).to_quaternion()
    cam.data.lens = l0 + (l1 - l0) * u


def setup(shot, preview, lightweight):
    sc = bpy.context.scene
    for obj in list(sc.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    sc.render.engine = "BLENDER_WORKBENCH" if lightweight else "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = (360, 640) if preview else (1080, 1920)
    sc.render.resolution_percentage = 100
    sc.render.fps = 24
    sc.frame_start = 1
    sc.frame_end = shot["duration_frames"]
    sc.frame_step = 2 if preview else 1
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 96
    sc.view_settings.view_transform = "Standard" if preview else "AgX"
    sc.world.color = (0.032, 0.064, 0.093)
    shade = sc.display.shading
    shade.light = "STUDIO"
    shade.color_type = "MATERIAL"
    shade.show_shadows = shade.show_cavity = True
    shade.cavity_type = "BOTH"
    shade.studio_light = "paint.sl"
    shade.background_type = "WORLD"
    shade.shadow_intensity = 0.17
    sc.display.render_aa = "FXAA"
    sc.eevee.taa_render_samples = 4 if preview else 16
    sc.eevee.use_raytracing = not preview
    lamp("SUN", "Key", (2, 1, 4), (1, 0.8, 0.65), shot["lighting"]["sun"], 0.1, (0, -1, 1))
    lamp("AREA", "Fill", (-1, 0, 2.4), (0.42, 0.74, 1), shot["lighting"]["fill"], 1.8, (0.4, -1, 1))
    cam = link(bpy.data.objects.new("Dolly", bpy.data.cameras.new("Lens")))
    sc.camera = cam
    cam.rotation_mode = "QUATERNION"
    cam.data.clip_start = 0.025
    cam.data.clip_end = 40
    return sc, cam


def bake(shot, preview, lightweight):
    import character_acting as acting
    from physics_contacts import Motion, foot_plant, grip_object, ease

    sc, cam = setup(shot, preview, lightweight)
    n = sc.frame_end
    b = Bake(1, n)
    c, parts = actor(shot["actor"], b, shot.get("sleeve"))
    lever, socket, seat = stage(b)
    b.obj(cam, rot="rotation_quaternion")
    b.add(cam.data, "lens")
    f0 = shot["source"]
    talking = c.name == "Bagas"
    lip = shot["lipsync"].get(c.name, [[0, "closed"]] * n)
    if len(lip) != n:
        raise ValueError("Slice lipsync harus sepanjang shot")
    for o in sc.objects:
        if o.name.startswith(("Frame", "Rail", "Door", "Panel", "Plate", "Bolt", "BaseJamb")) or o.parent == lever:
            o.hide_render = (
                talking
                or f0 >= 324
                or (220 <= f0 < 282 and o.name.startswith(("Frame", "Door")))
                or (o.name.startswith("Frame") and (f0 < 78 or (146 <= f0 < 180 and o.location.x > 1.1)))
            )
    m = Motion(max(360, f0 + n))
    feet = {}
    # Plant both legs throughout the door hold. Use an independent reference
    # sampled once at the end of the walk, including when rendering a late shot.
    fixed = {}
    if not talking and f0 + n > 184:
        c.miss = 0.0
        acting.posture(c, 184, m)
        fixed = {side: (c.at("foot." + side, False), (c.W @ c.P["foot." + side]).to_quaternion()) for side in "lr"}
    # Reconstruct contact state at source in, even when earlier shots are cache hits.
    for f in range(110, f0 if 110 < f0 <= 177 else 110):
        c.miss = 0.0
        acting.posture(c, f, m)
        foot_plant(c, f, feet)
    rows = []
    for j in range(n):
        i = j + 1
        f = f0 + j
        c.miss = 0.0
        lock = {}
        contact = False
        if talking:
            c.set(0, 0, 180)
            c.clip("Idle_A", f / 58)
            c.tilt("spine", 3 + 2.5 * ease(f, 265, 293), roll=1.7 * math.sin(f * 0.061))
            c.look((0.06, 2, 1.52), 0.88, roll=-3 + 4 * ease(f, 261, 278))
            c.tilt("head", pitch=0.85 * lip[j][0] + 3.6 * ease(f, 255, 264) - 4 * ease(f, 267, 276))
        else:
            acting.posture(c, f, m)
            seat.location.y = -2.22 - 0.45 * ease(f, 78, 102)
            lock = fixed if f >= 184 else foot_plant(c, f, feet)
            lever.rotation_euler.y = R(m.angle[f])
            contact = grip_object(c, lever, socket, f)
        params = acting.act(c, parts, f, m, lip[j])
        camera_pose(cam, shot, f, i)
        for grip in c.grips:
            grip.pose(c, f, m)
        c.apply()
        b.snap(i)
        rows.append(
            dict(
                frame=i,
                miss=c.miss,
                contact=contact,
                lock=lock,
                role=shot["role"],
                v=lip[j][0],
                shape=lip[j][1],
                controls=params,
                lever_deg=m.angle[f],
            )
        )
    from physics_contacts import smooth_swing

    smooth_swing(b, rows)
    b.write()
    # Read actual baked transforms, not desired targets.
    probes = {
        o: np.array([(*v.co, 1) for v in o.data.vertices]).T
        for o in c.grips[0].root.children_recursive
        if o.type == "MESH"
    }
    for row in rows:
        sc.frame_set(row["frame"])
        bones = c.arm.pose.bones
        row["bones"] = {name: list(bones[name].rotation_quaternion) for name in BONES}
        row["hidden"] = [o.hide_render for o in c.m_parts]
        if not talking and 180 <= f0 + row["frame"] - 1 <= 313:
            inv = np.linalg.inv(np.array(lever.matrix_world))
            gaps = []
            for o, vs in probes.items():
                x, y, z, _ = inv @ np.array(o.matrix_world) @ vs
                gaps.append(
                    float((np.sqrt((x - x.clip(-0.022, 0.338)) ** 2 + (y + 0.085) ** 2 + z * z) - 0.026).min())
                )
            row["gap_m"] = min(gaps)
        row["stance"] = {}
        for side, (anchor, rot) in row.pop("lock").items():
            transform = c.arm.matrix_world @ bones["foot." + side].matrix
            for name, length in [("heel", 0.0), ("toe", 0.14)]:
                offset = V((0, length, 0))
                row["stance"][name + side] = [list(transform @ offset), list(anchor + rot @ offset)]
        row["socket"] = None
        if row.pop("contact"):
            wrist = c.arm.matrix_world @ bones["wrist.r"].matrix
            row["socket"] = (wrist @ V((0, 0.166, -0.075)) - socket.matrix_world.translation).length
    return sc, rows, c.flat


def worker(job):
    from motion_validator import validate

    sc, rows, mouth = bake(job["shot"], job["preview"], job.get("lightweight", True))
    dest = Path(job["folder"]).resolve()
    if job.get("pilot"):
        sc.render.resolution_x, sc.render.resolution_y = 720, 1280
        sc.frame_step = 1
        sc.display.render_aa = "5"
        sc.display.shading.show_cavity = False
    if not dest.is_relative_to(HERE / "Output"):
        raise ValueError("Lab output only")
    (dest / "motion.json").write_text(json.dumps(rows))
    metrics = validate(rows, sc.frame_end, speaker=job["shot"]["actor"] == "Bagas")
    print("QC OK", metrics, flush=True)
    (dest / "qc.json").write_text(json.dumps(metrics, indent=2))
    for i in job["missing"]:
        if not 1 <= i <= (sc.frame_end + sc.frame_step - 1) // sc.frame_step:
            raise ValueError("Invalid local frame")
        sc.frame_set(1 + (i - 1) * sc.frame_step)
        mouth.apply(sc.frame_current)
        sc.render.filepath = str(dest / f"frame_{i:04d}.jpg")
        bpy.ops.render.render(write_still=True)


# ============================ MODE EPISODE ============================
FAR = V((0, 0, -60))


def collect(file, name):
    """Salin satu koleksi dari pustaka baca-saja ke adegan ini."""
    with bpy.data.libraries.load(str(file), link=False) as (src, dst):
        if name not in src.collections:
            raise ValueError(f"{file.name} tidak memuat {name}")
        dst.collections = [name]
    col = dst.collections[0]
    bpy.context.scene.collection.children.link(col)
    return col


def pick(col, name):
    return next(o for o in col.all_objects if o.name == name or o.name.rsplit(".", 1)[0] == name and o.name.rsplit(".", 1)[1].isdigit())


class LibraryChar(Char):
    """Aktor dari Master_<Nama>.blend. Wajah, tangan, dan soket sudah terpasang, tidak ada rig kedua."""

    def __init__(s, name, file):
        s.name = name
        s.col = collect(file, "CHAR_" + name)
        s.root, s.arm = pick(s.col, "ROOT_" + name), pick(s.col, "RIG_" + name)
        s.arm.animation_data_clear() if s.arm.animation_data and s.arm.animation_data.action else None
        B = s.arm.data.bones
        s.L = {b: B[b].matrix_local.copy() for b in BONES}
        s.par = {b: (B[b].parent.name if B[b].parent else None) for b in BONES}
        s.rel = {b: (s.L[s.par[b]].inverted() @ s.L[b] if s.par[b] else s.L[b].copy()) for b in BONES}
        for pb in s.arm.pose.bones:
            pb.rotation_mode = "QUATERNION"
        s.q, s.l, s.lids, s.ctrl = {}, {}, None, None
        s.m_parts = [pick(s.col, f"{name}_{k}") for k in ("Line", "Inside", "Tongue", "Teeth")]
        s.hands = {sd: pick(s.col, "Hand." + sd) for sd in "lr"}
        s.pats = {sd: pick(s.col, "pat_socket." + sd) for sd in "lr"}
        s.miss = 0.0
        s.set(0, 0)

    def thumb(s, sd):
        kids = {o.name.split(".")[0]: o for o in s.hands[sd].children_recursive}
        return kids["Thumb"], kids["ThumbTip"], kids["thumb_socket"]

    def pat_point(s, sd):
        o = s.pats[sd]
        b = o.parent_bone
        tail = s.W @ s.P[b] @ Matrix.Translation((0, s.arm.data.bones[b].length, 0))
        p = (tail @ o.matrix_parent_inverse @ o.matrix_basis).translation
        a, e = s.at(b, False), s.at(b, True)
        axis = (e - a).normalized()
        return p, (p - a - axis * (p - a).dot(axis)).normalized()

    def eyes_point(s):
        return s.W @ (s.P["head"].translation + V((0, -0.42, 0.38)))


def direction_matrix(loc, y):
    Y = V(y).normalized()
    X = Y.cross(V((0, 0, 1))).normalized()
    return Matrix.Translation(loc) @ Matrix((X, Y, X.cross(Y))).transposed().to_4x4()


class Prop:
    def __init__(s, name, file):
        s.name, s.col = name, collect(file, "PROP_" + name)
        s.root = pick(s.col, "ROOT_" + name)
        s.root.rotation_mode = "QUATERNION"
        s.sockets = {o["socket"]: o for o in s.col.all_objects if "socket" in o}
        s.M = Matrix()

    def key(s, k):
        rot = k[2] if len(k) > 2 else (0, 0, 0)
        if isinstance(rot, dict):
            return V(k[1]), direction_matrix((0, 0, 0), rot["y"]).to_quaternion()
        return V(k[1]), Euler([R(a) for a in rot]).to_quaternion()

    def place(s, spec, f, props):
        from physics_contacts import fold

        if "stir" in spec or "rest" in spec:
            q = spec.get("rest") or spec["stir"]
            home = props[q["in"]].M
            tip = s.sockets["Spoon.tip"].location if "Spoon.tip" in s.sockets else V((0, 0, 0))
            if "rest" in spec:
                at, y = home @ V(q["at"]), q["y"]
            else:
                a = f * q["rate"]
                swirl = V((math.cos(a), math.sin(a), 0))
                at = home @ props[q["in"]].sockets[q["socket"]].location + swirl * q["radius"] - V((0, 0, 0.010))
                y = V(q["handle"]) - swirl * 0.10
            s.M = direction_matrix((0, 0, 0), y)
            s.M.translation = at - s.M.to_3x3() @ tip
        else:
            numeric = [[k[0], k[1:3], *k[3:]] for k in spec["path"]]
            loc, q = fold(
                numeric, f, lambda k: s.key([0, *k[1]]), lambda a, b, w: (a[0].lerp(b[0], w), a[1].slerp(b[1], w)), 10
            )
            s.M = Matrix.Translation(loc) @ q.to_matrix().to_4x4()
        s.root.location = s.M.translation
        s.root.rotation_quaternion = s.M.to_quaternion()
        if "screen" in spec:
            s.root["screen"] = float([k for k in spec["screen"] if k[0] <= f][-1][1])


def box_depth(points, inv, lo, hi):
    """Kedalaman titik terdalam di dalam kotak, dalam meter. Nol jika di luar."""
    p = (inv @ points)[:3]
    d = np.minimum(p - np.array(lo)[:, None], np.array(hi)[:, None] - p).min(0)
    return float(max(0.0, d.max()))


class HeadSolid:
    """Kepala dan rambut asli sebagai benda padat, dalam ruang istirahat armature."""

    def __init__(s, ch):
        from mathutils.bvhtree import BVHTree

        o = next(o for o in ch.col.all_objects if o.name.split(".")[0].endswith("_Head"))
        s.rest = ch.L["head"].inverted()
        s.points = [v.co.copy() for v in list(o.data.vertices)[::4]]
        s.tree = BVHTree.FromPolygons([v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
        o.data.calc_loop_triangles()
        s.tris = np.array([[o.data.vertices[i].co[:] for i in t.vertices] for t in o.data.loop_triangles])
        glasses = [o for o in ch.col.all_objects if o.name.split(".")[0].endswith("_Glasses")]
        s.points += [v.co.copy() for g in glasses for v in list(g.data.vertices)[::4]]
        s.lo = V([min(p[i] for p in s.points) for i in range(3)])
        s.hi = V([max(p[i] for p in s.points) for i in range(3)])

    def place(s, ch):
        s.M = ch.arm.matrix_world @ ch.arm.pose.bones["head"].matrix @ s.rest
        s.inv = s.M.inverted()

    def depth(s, points):
        """Titik dunia terdalam di dalam kepala, meter."""
        from motion_validator import inside

        near = [p for p in (s.inv @ q for q in points) if all(s.lo[i] <= p[i] <= s.hi[i] for i in range(3))]
        # Uji dari yang terdalam. Begitu satu titik terbukti di dalam, itulah kedalamannya.
        for dist, p in sorted(((s.tree.find_nearest(p)[3], p[:]) for p in near), reverse=True):
            if dist < 0.004:
                break
            if inside([np.array(p)], s.tris)[0]:
                return dist
        return 0.0


def setup_camera(cam, spec, f):
    k = {a: (tuple(b) if isinstance(b, list) and b and not isinstance(b[0], list) else b) for a, b in spec.items() if a not in ("preset", "from", "to")}
    if spec["preset"] == "track":
        ease = k.pop("ease")
        cr.apply_camera_frame(cam, f, spec["from"], spec["to"], ease=ease, **k)
    else:
        getattr(cr, "preset_" + spec["preset"])(cam, f, spec["from"], spec["to"], **k)


def bake_episode(job):
    import character_acting as acting
    from bpy_extras.object_utils import world_to_camera_view
    from physics_contacts import SIT, REACH, THUMB, ease, fold, hand_goal, hold_feet, reach_assist
    from physics_contacts import settled, shoulder, arm_length, solve_thumb, walk_feet, move_root

    shot = {**job["shot"], "lighting": dict(sun=0, fill=0)}
    sc, cam = setup(shot, job["preview"], job["lightweight"])
    for name in ("Key", "Fill"):
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    n = sc.frame_end
    library = HERE / shot["assets"] / "Library"
    b = Bake(1, n)
    cuts = shot["cuts"]
    chars = {who: LibraryChar(who, library / f"Master_{who}.blend") for who in sorted({w for c in cuts for w in c["actors"]})}
    props = {p: Prop(p, library / shot["prop_file"]) for p in sorted({p for c in cuts for p in c["props"]})}
    stages, lamps, rain = {}, {}, []
    for name in sorted({c["stage"] for c in cuts}):
        file = library / f"Stage_{name}.blend"
        col = collect(file, "SET_" + name)
        holder = empty("PANGGUNG_" + name)
        for o in col.all_objects:
            if o.parent is None:
                o.parent = holder
            if o.type == "LIGHT":
                lamps[name, o.name.split(".")[0]] = o
            if o.name.startswith("Gerimis") and "n" in o:
                rain.append(o)
        with bpy.data.libraries.load(str(file), link=False) as (src, dst):
            dst.worlds = src.worlds[:1]
        stages[name] = (holder, dst.worlds[0] if dst.worlds else None)
        b.obj(holder)
    extras = {}
    for c in cuts:
        for name, file in c.get("extras", {}).items():
            if name not in extras:
                col = collect(library / file, name)
                extras[name] = empty("EKSTRA_" + name)
                for o in col.all_objects:
                    if o.parent is None:
                        o.parent = extras[name]
                b.obj(extras[name])
    Char.sample(next(iter(chars.values())), sorted({a["clip"] for c in cuts for a in c["actors"].values()}))
    faces = ("browDownL", "browDownR", "browRaise", "blinkL", "blinkR", "mouthOpen", "narrow", "smirk", "frown", "eyeLookX", "eyeLookY", "gripL", "gripR")  # fmt: skip
    thumbs = {}
    for who, ch in chars.items():
        ch.bake(b)
        b.add(ch.arm.pose.bones["head"], "scale", 3)
        for k in faces:
            b.add(ch.arm, f'["{k}"]')
        # Sudut pandang orang pertama: kepala dan badan hilang, lengan serta tangan tetap terlihat.
        ch.trunk = []
        if any(c["actors"].get(who, {}).get("pov") for c in cuts):
            ch.trunk = [
                o for o in ch.col.all_objects
                if o.type == "MESH" and (o.parent_bone == "chest" or o.name.split(".")[0].endswith(("_Body", "_LegLeft", "_LegRight")))
            ]  # fmt: skip
            for o in ch.trunk:
                b.add(o, "hide_render")
        for sd in "lr":
            if any("type" in h[1] or h[1].get("sit") == "rest" for c in cuts for h in c["actors"].get(who, {"hands": {sd: []}})["hands"][sd]):
                thumb, tip, socket = ch.thumb(sd)
                for o in (thumb, tip):
                    o.animation_data_clear()
                    b.add(o, "rotation_euler", 3)
                thumbs[who, sd] = (thumb, tip, socket)
    for p in props.values():
        b.obj(p.root, rot="rotation_quaternion")
        if "screen" in p.root:
            b.add(p.root, '["screen"]')
    for o in rain:
        b.obj(o)
    lit = {}
    for c in cuts:
        for name, spec in c["lights"].items():
            o = lamps.get((c["stage"], name))
            if o is None:
                continue  # lampu tambahan hanya untuk mode HD
            lit[o] = o.data.energy
            o.rotation_mode = "QUATERNION"
            b.add(o.data, "energy")
            b.add(o, "rotation_quaternion", 4)
    b.obj(cam, rot="rotation_quaternion")
    b.add(cam.data, "lens")
    b.add(cam.data.dof, "focus_distance")
    b.add(cam.data.dof, "aperture_fstop")
    energy = {w: acting.smooth([x[0] for x in shot["speech"][w]]) for w in chars}
    plans = {w: [None] * (n + 1) for w in chars}
    errors = {}
    for index, cut in enumerate(cuts):
        first, last = cut["from"], cut["to"]
        anchors, blinks = {}, {}
        for who, act in cut["actors"].items():
            ch = chars[who]
            if "seat" in act:  # pinggul klip duduk berada 0,42 m di belakang akar
                x, y, deg = act["seat"]
                act["home"] = (x + 0.42 * math.sin(R(deg)), y - 0.42 * math.cos(R(deg)), deg)
            else:
                act["home"] = tuple(act["stand"])
            ch.set(*act["home"])
            ch.clip(act["clip"], act.get("phase", 0))
            anchors[who] = {
                sd: (ch.at("foot." + sd, False), (ch.W @ ch.P["foot." + sd]).to_quaternion(), True) for sd in "lr"
            }
            blinks[who] = acting.blink_times(f"{who}/{index}", first, last, act["gaze"], act["blink"])
        for f in range(first, last + 1):
            for name, (holder, _) in stages.items():
                holder.location = (0, 0, 0) if name == cut["stage"] else FAR
            for name, o in extras.items():
                o.location = (0, 0, 0) if name in cut.get("extras", {}) else FAR
            for o in rain:
                o.location.z = -((f * 0.34 + o["n"] * 1.7) % 5)
            order = sorted(cut["props"], key=lambda p: "stir" in cut["props"][p] or "rest" in cut["props"][p])
            for name in order:
                props[name].place(cut["props"][name], f, props)
            for name, p in props.items():
                if name not in cut["props"]:
                    p.root.location = FAR
            for who, ch in chars.items():
                if who not in cut["actors"]:
                    ch.set(0, 0, 0, -60)
                    ch.clip(cuts[0]["actors"].get(who, {}).get("clip") or next(iter(CLIPS)), 0)
                    ch.apply()

            def locate(target):
                if not isinstance(target, str):
                    return V(target)
                return chars[target].eyes_point() if target in chars else props[target].M.translation.copy()

            def world(spec):
                to = spec["to"]
                if not isinstance(to, str):
                    return V(to), V((0, 0, 1)), Matrix()
                name, _, socket = to.partition(":")
                if name in chars:
                    p, normal = chars[name].pat_point(socket[-1])
                    arm = chars[name].W @ chars[name].P["upperarm." + socket[-1]]
                    return p + (arm.to_3x3() @ V((0, 1, 0))) * spec.get("along", 0), normal, chars[name].W
                p = props[name]
                local = V(spec["local"]) if "local" in spec else p.sockets[socket].location
                return p.M @ local, p.M.to_3x3() @ V((0, 0, 1)), p.M

            # Dua putaran: putaran pertama menempatkan semua kepala agar pandangan timbal balik memakai posisi benar.
            for who, act in cut["actors"].items():
                if f == first:
                    ch = chars[who]
                    ch.set(*act["home"])
                    ch.clip(act["clip"], act.get("phase", 0))
            for who, act in cut["actors"].items():
                ch = chars[who]
                x, y, deg = act["home"]
                feet = anchors[who]
                if "walk" in act:
                    w = act["walk"]
                    delta = V((x, y, 0)) - V((*w["start"], 0))
                    feet, u = walk_feet(feet, delta, w["from"], w["to"], w["steps"], f)
                    x, y = x - delta.x * (1 - u), y - delta.y * (1 - u)
                sway = 0.010 * math.sin(f * 0.031 + len(who)) if "stand" in act else 0.0
                ch.set(x + sway * math.cos(R(deg)), y + sway * math.sin(R(deg)), deg, -0.012 if "stand" in act else 0)
                speech = shot["speech"][who][f - 1]
                state = acting.perform(ch, act, f, speech, energy[who], locate, blinks[who])
                hold_feet(ch, feet)

                def goals():
                    out = {}
                    for sd in "lr":
                        keys = act["hands"][sd]
                        C, H, grip = fold(
                            keys, f, lambda k: hand_goal(k[1], sd, ch, world, f),
                            lambda a, c, w: (a[0].lerp(c[0], w), a[1].to_quaternion().slerp(c[1].to_quaternion(), w).to_matrix(), a[2] + (c[2] - a[2]) * w),
                        )  # fmt: skip
                        now = settled(keys, f)
                        touching = now is not None and "hang" not in now[1] and now[1].get("contact", True)
                        out[sd] = (C, H, grip, now[1] if touching else None)
                    return out

                g = goals()
                reach_assist(ch, [(sd, C - H @ V((0, 0.17, 0))) for sd, (C, H, _, spec) in g.items() if spec])
                hold_feet(ch, feet)
                face = acting.finish_face(ch, state, f, speech)
                g = goals()
                ch.miss = 0.0
                contact = {}
                for sd, (C, H, grip, spec) in g.items():
                    d, up = H @ V((0, 1, 0)), H @ V((0, 0, 1))
                    if spec is None:  # gerak bebas dibatasi panjang lengan, bukan kontak
                        S = shoulder(ch, sd)
                        v = C - d * 0.17 - S
                        limit = 0.985 * arm_length(ch, sd)
                        if v.length > limit:
                            C = S + v.normalized() * limit + d * 0.17
                    before = ch.miss
                    ch.hand(sd, C, d, up)
                    if spec is None:
                        ch.miss = before
                    else:
                        contact[sd] = spec
                    face["grip" + sd.upper()] = max(0.0, min(1.0, grip))
                    if (who, sd) in thumbs:
                        thumb, tip, socket = thumbs[who, sd]
                        side = 1 if sd == "r" else -1
                        rest = [-R(36 + 26 * grip), side * 0.54 * (1 - grip), R(1 + 49 * grip), R(-16)]
                        angles = rest
                        flat = fold(act["hands"][sd], f, lambda k: float(k[1].get("sit") == "rest"), lambda a, c, w: a + (c - a) * w)
                        if flat > 0:
                            links = (thumb.location, tip.location, socket.location)
                            spread, _ = solve_thumb(Matrix.Scale(0.93, 4), rest, links, V((-side * 0.135, 0.120, 0.006)))
                            angles = [p + (q - p) * flat for p, q in zip(rest, spread)]
                        if spec and "type" in spec:
                            a, z = spec["type"]
                            on = ease(f, a - 7, a) * (1 - ease(f, z, z + 7))
                            if on > 0:
                                phone = props[spec["to"].split(":")[0]]
                                out = phone.M.to_3x3() @ V((0, -1, 0))
                                press = max(0.0, math.sin((f - a) * math.tau / 5.0)) if z - a > 8 else 1.0
                                drift = phone.M.to_3x3() @ V((0.012 * math.sin(f * 1.7), 0, 0.008 * math.cos(f * 2.3))) * (z - a > 8)
                                key = phone.M @ phone.sockets[spec["key"]].location + drift + out * (THUMB + 0.016 * (1 - press))
                                hand = ch.W @ ch.P["wrist." + sd] @ Matrix.Scale(0.93, 4)
                                links = (thumb.location, tip.location, socket.location)
                                solved, _ = solve_thumb(hand, rest, links, key)
                                angles = [p + (q - p) * on for p, q in zip(rest, solved)]
                                if on == 1:
                                    contact["jempol"] = key.copy()
                        thumb.rotation_euler = (angles[0], 0, angles[1])
                        tip.rotation_euler = (angles[2], 0, angles[3])
                for k, v in face.items():
                    ch.arm[k] = float(v)
                for o in ch.trunk:
                    o.hide_render = bool(act.get("pov"))
                ch.arm.pose.bones["head"].scale = (0.001 if act.get("pov") else 0.94,) * 3
                ch.apply()
                plans[who][f] = dict(miss=ch.miss, contact=contact, feet=feet, speech=speech, pov=bool(act.get("pov")))
            for name, spec in cut["lights"].items():
                o = lamps.get((cut["stage"], name))
                if o is None:
                    continue
                o.data.energy = fold(spec["energy"], f, lambda k: k[1], lambda a, c, w: a + (c - a) * w)
                if "aim" in spec:
                    aim = fold(spec["aim"], f, lambda k: V(k[1]), lambda a, c, w: a.lerp(c, w))
                    o.rotation_quaternion = (aim - o.location).to_track_quat("-Z", "Y")
            for o, base in lit.items():
                if not any(lamps.get((cut["stage"], k)) == o for k in cut["lights"]):
                    o.data.energy = base
            setup_camera(cam, cut["camera"], f)
            cam.data.dof.use_dof = not job["preview"]
            b.snap(f)
    b.write([c["from"] for c in cuts[1:]])
    # ------------- ukur dari adegan yang sudah di-bake, bukan dari target
    tracks = {w: [] for w in chars}
    screen = []
    clear = {}
    skins = {
        (w, sd): [(o, np.array([(*v.co, 1) for v in list(o.data.vertices)[::3]]).T) for o in ch.hands[sd].children_recursive if o.type == "MESH"]
        for w, ch in chars.items()
        for sd in "lr"
    }
    solids = job["solids"]
    heads = {w: HeadSolid(ch) for w, ch in chars.items()}
    for cut in cuts:
        for f in range(cut["from"], cut["to"] + 1):
            sc.frame_set(f)
            boxes = {}
            if f % 3 == 1:
                for who in cut["actors"]:
                    heads[who].place(chars[who])
            shown = [w for w, a in cut["actors"].items() if not a.get("pov")]
            for who in cut["actors"]:
                ch, plan = chars[who], plans[who][f]
                bones = ch.arm.pose.bones
                M = ch.arm.matrix_world
                v, shape, role = plan["speech"]
                row = dict(frame=f, miss=plan["miss"], socket=None, role=role, v=v, shape=shape, stance={}, contacts={}, clips={})
                row["bones"] = {k: list(bones[k].rotation_quaternion) for k in BONES}
                row["hidden"] = [bool(o.hide_render) for o in ch.m_parts]
                for sd, (anchor, q, planted) in plan["feet"].items():
                    if planted:
                        T = M @ bones["foot." + sd].matrix
                        for name, length in (("heel", 0.0), ("toe", 0.14)):
                            offset = V((0, length, 0))
                            row["stance"][name + sd] = [list(T @ offset), list(anchor + q @ offset)]
                for sd, spec in plan["contact"].items():
                    if sd == "jempol":
                        hand = next(s for w, s in thumbs if w == who)
                        row["contacts"]["jempol HPBagas"] = (thumbs[who, hand][2].matrix_world.translation - spec).length
                        continue
                    point = M @ bones["wrist." + sd].matrix @ V((0, REACH, -SIT[spec.get("sit", "palm")]))
                    to = spec["to"]
                    if not isinstance(to, str):
                        target, label = V(to), "meja"
                    else:
                        label, _, socket = to.partition(":")
                        if label in chars:
                            other = chars[label].arm
                            arm = other.matrix_world @ other.pose.bones["upperarm." + socket[-1]].matrix
                            target = chars[label].pats[socket[-1]].matrix_world.translation
                            target = target + (arm.to_3x3() @ V((0, 1, 0))) * spec.get("along", 0)
                        elif "local" in spec:
                            target = props[label].root.matrix_world @ V(spec["local"])
                        else:
                            target = props[label].sockets[socket].matrix_world.translation
                    if spec.get("off"):
                        continue
                    row["contacts"][f"{sd} {label}"] = (point - target).length
                if row["contacts"]:
                    row["socket"] = max(row["contacts"].values())
                if f % 3 == 1:
                    for other in shown:
                        if other != who and who in shown:
                            head = [heads[who].M @ p for p in heads[who].points]
                            row["clips"][f"kepala {other}"] = heads[other].depth(head)
                    for sd in "lr":
                        pts = np.concatenate([np.array(o.matrix_world) @ p for o, p in skins[who, sd]], axis=1)
                        for other in shown:
                            row["clips"][f"{sd} kepala {other}"] = heads[other].depth([V(x) for x in pts[:3].T])
                        for lo, hi, label in solids["stage"].get(cut["stage"], []):
                            row["clips"][f"{sd} {label}"] = box_depth(pts, np.eye(4), lo, hi)
                        for name in cut["props"]:
                            if name in solids["props"]:
                                lo, hi = solids["props"][name]
                                inv = np.linalg.inv(np.array(props[name].root.matrix_world))
                                row["clips"][f"{sd} {name}"] = box_depth(pts, inv, lo, hi)
                tracks[who].append(row)
                if plan["pov"]:
                    continue
                H = M @ bones["head"].matrix @ ch.L["head"].inverted()
                centre = H @ V((0, 0, 1.62))
                eye = cam.matrix_world.translation
                clear[who] = min(clear.get(who, 9.0), (centre - eye).length)
                facing = (H.to_3x3() @ V((0, -1, 0))).normalized().dot((eye - centre).normalized())
                if facing > 0.25:
                    pts = [world_to_camera_view(sc, cam, H @ V(p)) for p in ((-0.27, -0.45, 1.70), (0.27, -0.45, 1.70), (-0.13, -0.46, 1.37), (0.13, -0.46, 1.37))]
                    if all(p.z > 0.05 for p in pts):
                        boxes[who] = [min(p.x for p in pts), 1 - max(p.y for p in pts), max(p.x for p in pts), 1 - min(p.y for p in pts), round(facing, 3)]
            for name in cut["props"]:
                if name in solids["props"] and name in solids["evidence"]:
                    lo, hi = solids["props"][name]
                    pts = [world_to_camera_view(sc, cam, props[name].root.matrix_world @ V((x, y, z))) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
                    if all(p.z > 0.05 for p in pts):
                        boxes[name] = [min(p.x for p in pts), 1 - max(p.y for p in pts), max(p.x for p in pts), 1 - min(p.y for p in pts), 1]
            screen.append(boxes)
    return sc, tracks, [c["from"] for c in cuts], {w: [x[2] for x in shot["speech"][w]] for w in chars}, screen, clear, stages


def episode_worker(job):
    from motion_validator import validate_episode

    sc, tracks, cuts, roles, screen, clear, stages = bake_episode(job)
    dest = Path(job["folder"]).resolve()
    if not dest.is_relative_to(HERE / "Output"):
        raise ValueError("Lab output only")
    (dest / "motion.json").write_text(json.dumps(dict(tracks=tracks, screen=screen, clear=clear)))
    if job.get("probe"):
        print("PROBE: tanpa gerbang, hanya untuk melihat", flush=True)
    else:
        metrics = validate_episode(tracks, sc.frame_end, cuts, roles)
        metrics["camera_to_head_m"] = clear
        if clear and min(clear.values()) < 0.60:
            raise ValueError(f"Kamera menembus kepala: {clear}")
        (dest / "qc.json").write_text(json.dumps(metrics, indent=2))
        print("QC OK", json.dumps(metrics), flush=True)
    for shade in bpy.data.materials:  # hanya gambar yang langsung menjadi warna dasar yang tampil sebagai tekstur
        if shade.use_nodes and shade.node_tree:
            bsdf = next((x for x in shade.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
            links = bsdf.inputs["Base Color"].links if bsdf else ()
            source = links[0].from_node if links else bsdf
            if bsdf and not links and max(abs(c - 0.8) for c in shade.diffuse_color[:3]) < 1e-3:
                shade.diffuse_color = bsdf.inputs["Base Color"].default_value  # warna viewport belum diisi di aset
            if source:
                shade.node_tree.nodes.active = source if source.type == "TEX_IMAGE" else bsdf
    sc.display.shading.color_type = "TEXTURE"
    if job.get("width"):
        sc.render.resolution_x, sc.render.resolution_y = job["width"], job["width"] * 16 // 9
    if job.get("pilot"):
        sc.render.resolution_x, sc.render.resolution_y = 720, 1280
        sc.display.render_aa = "5"
    for i in job["missing"]:
        f = job["samples"][i - 1]
        stage = next(c["stage"] for c in reversed(job["shot"]["cuts"]) if c["from"] <= f)
        world = stages[stage][1]
        if world:
            sc.world = world
        sc.frame_set(f)
        sc.render.filepath = str(dest / f"frame_{i:04d}.jpg")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    job = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text())
    (episode_worker if job.get("episode") else worker)(job)
