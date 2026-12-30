"""Ep2 library: primitives, pose solver (armature-space directions), keyframe baker, character/prop factories. Blender 5.3.1"""
import sys, math, random
sys.dont_write_bytecode = True
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector, Quaternion, Euler, Matrix
EP = Path(__file__).resolve().parents[1]; ROOT = EP.parent
sys.path[:0] = [str(ROOT/"V3-Bible"), str(ROOT/"Assets/Blender-V4")]
import rig_and_props_v3 as rp, cinema_12pillars_v4 as c12, render_aura_v4 as v4
M = ROOT/"Assets/CC0-Models"; PBR = ROOT/"Assets/PBR-Textures"
FONT = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
R = math.radians
def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o
_mc = {}
def mat(name, col, rough=.5, metal=0., em=0., coat=0.):
    if name in _mc: return _mc[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if em: b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = em
    _mc[name] = m; return m
def _fin(o, name, m, parent, loc, rot, smooth=True):
    o.name = name; o.location = loc; o.rotation_euler = rot
    if m: o.data.materials.append(m)
    if parent: o.parent = parent
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o
def box(name, dims, loc, m, parent=None, rot=(0,0,0), bev=.02, seg=3):
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x*dims[0], v.co.y*dims[1], v.co.z*dims[2]))
    b = min(bev, min(dims)*.48)
    if b > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=seg, profile=.5, affect='EDGES')
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); u, w = [i for i in range(3) if i != ax]
        for l in f.loops: l[uv].uv = (l.vert.co[u]*.5+.5, l.vert.co[w]*.5+.5)
    bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new(name, me)); return _fin(o, name, m, parent, loc, rot, bev > .03)
def prim(kind, name, loc, m, parent=None, rot=(0,0,0), scale=(1,1,1), **k):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(**k); o = bpy.context.active_object; _fin(o, name, m, parent, loc, rot); o.scale = scale; return o
def sph(name, r, loc, m, parent=None, scale=(1,1,1), rot=(0,0,0), seg=24): return prim("uv_sphere", name, loc, m, parent, rot, scale, radius=r, segments=seg, ring_count=seg//2)
def cyl(name, r, d, loc, m, parent=None, rot=(0,0,0), v=20): 
    o = prim("cylinder", name, loc, m, parent, rot, radius=r, depth=d, vertices=v)
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return o
def cone(name, r1, r2, d, loc, m, parent=None, rot=(0,0,0), v=32): return prim("cone", name, loc, m, parent, rot, radius1=r1, radius2=r2, depth=d, vertices=v)
def tor(name, R1, r, loc, m, parent=None, rot=(0,0,0), scale=(1,1,1)): return prim("torus", name, loc, m, parent, rot, scale, major_radius=R1, minor_radius=r, major_segments=36, minor_segments=10)
def text(name, s, size, loc, m, parent=None, rot=(R(90),0,0), ext=.015, align='CENTER', space=1.0):
    c = bpy.data.curves.new(name, 'FONT'); c.body = s; c.size = size; c.extrude = ext; c.bevel_depth = ext*.25; c.align_x = align; c.align_y = 'CENTER'; c.space_line = space
    c.font = bpy.data.fonts.load(FONT, check_existing=True); c.materials.append(m); o = link(bpy.data.objects.new(name, c), parent); o.location = loc; o.rotation_euler = rot; return o
def empty(name, loc=(0,0,0), parent=None): o = link(bpy.data.objects.new(name, None), parent); o.location = loc; return o
def light(kind, name, loc, col, energy, size=.6, tgt=None, parent=None, **k):
    d = bpy.data.lights.new(name, kind); d.color = col; d.energy = energy
    if kind == 'AREA': d.size = size
    elif kind == 'SUN': d.angle = size
    else: d.shadow_soft_size = size
    for a, b in k.items(): setattr(d, a, b)
    o = link(bpy.data.objects.new(name, d), parent); o.location = loc
    if tgt is not None: o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
def tree(o):
    yield o
    for c in o.children: yield from tree(c)
# ================= POSE SOLVER =================
ORDER = ["hips","spine","chest","head","upperarm.l","lowerarm.l","wrist.l","hand.l","upperarm.r","lowerarm.r","wrist.r","hand.r","upperleg.l","lowerleg.l","foot.l","upperleg.r","lowerleg.r","foot.r"]
KEY = {"ua":"upperarm","la":"lowerarm","h":"hand","ul":"upperleg","ll":"lowerleg","ft":"foot"}
class Rig:
    def __init__(s, root, arm, objs):
        s.root, s.arm, s.objs = root, arm, objs; ad = arm.animation_data
        if ad:
            ad.action = None
            for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
        s.Rb = {b.name: b.matrix_local.to_3x3().to_quaternion() for b in arm.data.bones}
        s.par = {b.name: b.parent.name if b.parent else None for b in arm.data.bones}
        s.dir = {b.name: (b.tail_local-b.head_local).normalized() for b in arm.data.bones}
        for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
        s.bones = [b for b in ORDER if b in s.Rb]; s.lib = {}
    def sample(s, action, n):
        """bake existing slotted action to per-frame quats"""
        a = bpy.data.actions[action]; ad = s.arm.animation_data or s.arm.animation_data_create(); ad.action = a
        for sl in a.slots:
            if sl.target_id_type == 'OBJECT': ad.action_slot = sl; break
        f0, f1 = a.frame_range; out = []
        for i in range(n):
            f = f0+(f1-f0)*i/n; bpy.context.scene.frame_set(int(f), subframe=f-int(f))
            out.append({b: s.arm.pose.bones[b].rotation_quaternion.copy() for b in s.bones} | {"_loc": s.arm.pose.bones["hips"].location.copy()})
        ad.action = None; s.lib[action] = out
    def play(s, action, phase, mix=None):
        L = s.lib[action]; x = (phase % 1)*len(L); i = int(x); u = x-i; a, b = L[i], L[(i+1) % len(L)]
        for k in s.bones: s.arm.pose.bones[k].rotation_quaternion = a[k].slerp(b[k], u)
        s.arm.pose.bones["hips"].location = a["_loc"].lerp(b["_loc"], u)
    def pose(s, P):
        """P: hips/spine/chest/head = (pitch+fwd, roll, yaw) deg relative to parent; 'ua.l' etc = armature-space direction; loc=(x,y,z)"""
        D = {}
        for b in s.bones:
            base, side = (b.split(".")+[""])[:2]; short = next((k for k, v in KEY.items() if v == base), None); key = f"{short}.{side}" if short else base
            p = s.par[b]
            while p and p not in D: p = s.par[p]
            Dp = D[p] if p else Quaternion()
            if key in P and short: d = Vector(P[key]).normalized(); D[b] = s.dir[b].rotation_difference(d) if len(P[key]) == 3 else Quaternion(d, 0)
            elif key in P: x, y, z = P[key]; D[b] = Dp @ Euler((R(x), R(y), R(z)), 'XYZ').to_quaternion()
            elif base == "foot": D[b] = Quaternion()
            else: D[b] = Dp
            q = s.Rb[b].inverted() @ (Dp.inverted() @ D[b]) @ s.Rb[b]; s.arm.pose.bones[b].rotation_quaternion = q
        s.arm.pose.bones["hips"].location = s.Rb["hips"].inverted() @ Vector(P.get("loc", (0,0,0)))
def mixp(a, b, u):
    if u <= 0: return a
    if u >= 1: return b
    o = {}
    for k in set(a) | set(b):
        n = 3; x = a.get(k, b.get(k) if len(k.split(".")) > 1 else (0,)*n); y = b.get(k, x if len(k.split(".")) > 1 else (0,)*n); o[k] = tuple(p+(q-p)*u for p, q in zip(x, y))
    return o
def seq(t, keys):
    """keys: [(time, pose)], eased blending"""
    if t <= keys[0][0]: return keys[0][1]
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if t < b: u = (t-a)/(b-a); return mixp(p, q, u*u*(3-2*u))
    return keys[-1][1]
# Arah: +x = kiri karakter, -y = depan, +z = atas
STAND = {"ua.l":(.42,-.02,-1),"la.l":(.22,-.25,-1),"h.l":(.1,-.25,-1),"ua.r":(-.42,-.02,-1),"la.r":(-.22,-.25,-1),"h.r":(-.1,-.25,-1),"ul.l":(.06,0,-1),"ll.l":(0,.04,-1),"ul.r":(-.06,0,-1),"ll.r":(0,.04,-1)}
def P(**k): return {**STAND, **{a.replace("_", "."): b for a, b in k.items()}}
HIPL = dict(ua_l=(1,.05,-.55), la_l=(-.10,-.45,-.9), h_l=(-.5,-.4,-.6)); HIPR = dict(ua_r=(-1,.05,-.55), la_r=(.10,-.45,-.9), h_r=(.5,-.4,-.6))
# ================= BAKER =================
class Bake:
    """records python-set values for every frame then writes LINEAR keys; last frame of each shot = CONSTANT so motion blur never smears a cut"""
    def __init__(s, nf): s.nf = nf; s.ch = {}; s.f = 0
    def add(s, st, attr, n=0):
        s.ch[(st.id_data, st.path_from_id(attr) if not isinstance(st, bpy.types.ID) else attr)] = (st, attr, n, np.zeros((s.nf, max(1, n))))
    def obj(s, o, hide=False):
        o.rotation_mode = 'XYZ'
        for a in ("location","rotation_euler","scale"): s.add(o, a, 3)
        if hide: s.add(o, "hide_render", 0)
    def rig(s, r):
        for b in r.bones: s.add(r.arm.pose.bones[b], "rotation_quaternion", 4)
        s.add(r.arm.pose.bones["hips"], "location", 3)
    def snap(s, f):
        for st, a, n, arr in s.ch.values(): arr[f] = getattr(st, a)[:] if n else getattr(st, a)
    def write(s, cuts):
        last = np.zeros(s.nf, bool)
        for c in cuts: last[max(0, c-1)] = True
        last[-1] = True; by = {}
        for (idb, path), (st, a, n, arr) in s.ch.items(): by.setdefault(idb, []).append((path, a, n, arr))
        fr = np.arange(s.nf, dtype=float); nk = 0
        for idb, L in by.items():
            ad = idb.animation_data or idb.animation_data_create(); act = bpy.data.actions.new("E2_"+idb.name[:40]); sl = act.slots.new(id_type=idb.id_type, name="s"); cb = act.layers.new("l").strips.new(type='KEYFRAME').channelbag(sl, ensure=True)
            for path, a, n, arr in L:
                if a == "rotation_quaternion":
                    for i in range(1, s.nf):
                        if np.dot(arr[i], arr[i-1]) < 0: arr[i] *= -1
                if a == "rotation_euler":
                    for i in range(1, s.nf):
                        if not last[i-1]: arr[i] = arr[i-1]+(arr[i]-arr[i-1]+np.pi) % (2*np.pi)-np.pi
                for i in range(max(1, n)):
                    v = arr[:, i]; fc = cb.fcurves.new(path, index=i if n else 0)
                    if np.ptp(v) < 1e-7: k = np.array([0])
                    else: same = np.zeros(s.nf, bool); same[1:-1] = (np.abs(v[1:-1]-v[:-2]) < 1e-7) & (np.abs(v[1:-1]-v[2:]) < 1e-7) & ~last[1:-1]; k = np.where(~same)[0]
                    fc.keyframe_points.add(len(k)); co = np.empty(2*len(k)); co[::2] = fr[k]; co[1::2] = v[k]; fc.keyframe_points.foreach_set("co", co)
                    ip = np.where(last[k] | (a == "hide_render"), 0, 1).astype(np.int32); fc.keyframe_points.foreach_set("interpolation", ip); fc.update(); nk += len(k)
            ad.action = act; ad.action_slot = sl
        return nk
# ================= CHARACTERS =================
def import_char(glb, name, scale):
    root, arm, objs = v4.import_glb_under_root(M/glb, name, scale=scale, hide_substrings=("Backpack","Icosphere"))
    for o in list(objs):
        if "Icosphere" in o.name or "Backpack" in o.name: objs.remove(o); bpy.data.objects.remove(o)
    return Rig(root, arm, objs)
def bone_attach(rig, bone, o, pos, rot=(0,0,0)):
    b = rig.arm.data.bones[bone]; t = b.matrix_local.copy(); t.translation = b.tail_local
    o.parent = rig.arm; o.parent_type = 'BONE'; o.parent_bone = bone; m = t.inverted() @ (Matrix.Translation(pos) @ Euler(rot).to_matrix().to_4x4()); o.location = m.translation; o.rotation_euler = m.to_euler(); return o
def skin_at(rig, part, p):
    o = next(x for x in rig.objs if x.type == 'MESH' and part in x.name); me = o.data; i = min(range(len(me.vertices)), key=lambda k: (me.vertices[k].co-Vector(p)).length)
    l = next(l for l in me.loops if l.vertex_index == i); u, v = me.uv_layers.active.data[l.index].uv
    img = next(n.image for n in me.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE'); w, h = img.size; px = img.pixels; k = (int((v % 1)*h) % h*w+int((u % 1)*w) % w)*4; c = px[k:k+3]
    return tuple(x/12.92 if x < .04045 else ((x+.055)/1.055)**2.4 for x in c)
def restattr(o):
    a = o.data.attributes.new("rest", 'FLOAT_VECTOR', 'POINT'); v = np.empty(3*len(o.data.vertices)); o.data.vertices.foreach_get("co", v); a.data.foreach_set("vector", v)
def zone_mat(name, base, zones, rough=.85, sss=0.):
    """base colour + zones [(axis,lo,hi,abs?,col,emission)] evaluated on REST position (crisp stripes on low-poly mesh)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "rest"; sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(at.outputs["Vector"], sp.inputs[0])
    def rgb(c): n = nt.nodes.new("ShaderNodeRGB"); n.outputs[0].default_value = (*c, 1); return n.outputs[0]
    def mix(f, a, c): n = nt.nodes.new("ShaderNodeMix"); n.data_type = 'RGBA'; g = lambda S, nm: next(x for x in S if x.name == nm and x.type == 'RGBA'); nt.links.new(f, n.inputs[0]); nt.links.new(a, g(n.inputs, "A")); nt.links.new(c, g(n.inputs, "B")); return g(n.outputs, "Result")
    col = rgb(base); emi = rgb((0,0,0))
    for ax, lo, hi, ab, c, e in zones:
        x = sp.outputs[ax]
        if ab: n = nt.nodes.new("ShaderNodeMath"); n.operation = 'ABSOLUTE'; nt.links.new(x, n.inputs[0]); x = n.outputs[0]
        g = nt.nodes.new("ShaderNodeMath"); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = lo; nt.links.new(x, g.inputs[0]); l = nt.nodes.new("ShaderNodeMath"); l.operation = 'LESS_THAN'; l.inputs[1].default_value = hi; nt.links.new(x, l.inputs[0])
        q = nt.nodes.new("ShaderNodeMath"); q.operation = 'MULTIPLY'; nt.links.new(g.outputs[0], q.inputs[0]); nt.links.new(l.outputs[0], q.inputs[1])
        col = mix(q.outputs[0], col, rgb(c)); emi = mix(q.outputs[0], emi, rgb(tuple(z*e for z in c)))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 4; ao.inputs["Distance"].default_value = .22; nt.links.new(col, ao.inputs["Color"]); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.inputs[0].default_value = .45
    g = lambda S, nm: next(x for x in S if x.name == nm and x.type == 'RGBA'); nt.links.new(col, g(mx.inputs, "A")); nt.links.new(ao.outputs["Color"], g(mx.inputs, "B")); nt.links.new(g(mx.outputs, "Result"), b.inputs["Base Color"])
    nt.links.new(emi, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 90; bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .12; nt.links.new(at.outputs["Vector"], nz.inputs["Vector"]); nt.links.new(nz.outputs[0], bu.inputs["Height"]); nt.links.new(bu.outputs[0], b.inputs["Normal"]); return m
def tint_head(rig, t):
    h = next(o for o in rig.objs if "Head" in o.name); m = h.data.materials[0].copy(); h.data.materials[0] = m; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; src = b.inputs["Base Color"].links[0].from_socket
    n = nt.nodes.new("ShaderNodeMix"); n.data_type = 'RGBA'; n.blend_type = 'MULTIPLY'; n.inputs[0].default_value = 1; g = lambda S, nm: next(x for x in S if x.name == nm and x.type == 'RGBA'); nt.links.new(src, g(n.inputs, "A")); g(n.inputs, "B").default_value = (*t, 1); nt.links.new(g(n.outputs, "Result"), b.inputs["Base Color"]); return h
def make_parkir(name, scale=.9, hat="topi", shirt=(.05,.09,.22), vest=(1.,.23,.02), glow=.35, tint=(.80,.62,.50), boss=False, whistle_col=(1.,.62,.05)):
    r = import_char("SpaceRanger.glb", name, scale); skin = tuple(a*b for a, b in zip(skin_at(r, "Head", (0,-.5,1.62)), tint)); tint_head(r, tint)
    refl = (.86,.92,.80); jeans = (.05,.075,.15) if not boss else (.03,.03,.05)
    for o in [x for x in r.objs if x.type == 'MESH']:
        if "Head" in o.name: continue
        restattr(o); o.data.materials.clear()
        if "Arm" in o.name: o.data.materials.append(zone_mat(name+"_arm", shirt, [(0,.50,9,True,skin,0)]))
        elif "Body" in o.name: o.data.materials.append(zone_mat(name+"_body", shirt, [(2,-9,.66,False,jeans,0),(2,.60,.665,False,(.02,.015,.01),0)]))
        else: o.data.materials.append(zone_mat(name+"_leg", jeans, [(2,-9,.13,False,(.02,.02,.025),0),(2,-9,.05,False,(.7,.7,.68),0)]))
    c12.inject_sss_and_ao_on_character([o for o in r.objs if "Head" in o.name], sss_weight=.24, ao_dist=.22)
    # rompi: cangkang elips bersih, bobot tulang disalin dari titik badan terdekat
    body = next(o for o in r.objs if "Body" in o.name); bv = [v.co.copy() for v in body.data.vertices]; from mathutils import kdtree; kd = kdtree.KDTree(len(bv)); [kd.insert(c, i) for i, c in enumerate(bv)]; kd.balance()
    zs = np.linspace(.60, 1.185, 14); na = 57; vs = []; fs = []
    for z in zs:
        ring = [c for c in bv if abs(c.z-z) < .07]; rx = max(abs(c.x) for c in ring); ry = max(abs(c.y) for c in ring); k = 1-.42*max(0, (z-1.08)/.105)**2
        for j in range(na): th = -math.pi/2+R(13)+(2*math.pi-R(26))*j/(na-1); vs.append(((rx+.045)*k*math.copysign(abs(math.cos(th))**.88, math.cos(th)), (ry+.045)*k*math.copysign(abs(math.sin(th))**.88, math.sin(th)), z))
    for i in range(len(zs)-1):
        for j in range(na-1): q = i*na+j; fs.append((q, q+1, q+na+1, q+na))
    me = bpy.data.meshes.new(name+"_Rompi"); me.from_pydata(vs, [], fs); v = link(bpy.data.objects.new(name+"_Rompi", me)); v.parent = body.parent
    for p_ in me.polygons: p_.use_smooth = True
    for g in body.vertex_groups: v.vertex_groups.new(name=g.name)
    for i, c in enumerate(vs):
        w = {}
        for _, bi, d in kd.find_n(Vector(c), 6):
            for g in body.data.vertices[bi].groups: w[g.group] = w.get(g.group, 0)+g.weight/(d+.01)
        t = sum(w.values()); [v.vertex_groups[g].add([i], x/t, 'REPLACE') for g, x in w.items()]
    am = v.modifiers.new("arm", 'ARMATURE'); am.object = r.arm; restattr(v)
    e_ = .55 if not boss else 2.4; me.materials.append(zone_mat(name+"_rompi", vest, [(0,.165,.235,True,refl,e_),(2,.70,.765,False,refl,e_),(2,.86,.915,False,refl,e_)], rough=.7))
    so = v.modifiers.new("tebal", 'SOLIDIFY'); so.thickness = .028; so.offset = 1; r.objs.append(v)
    # wajah: kumis + alis galak
    blk = mat("Rambut", (.012,.009,.008), .6)
    for s in (-1, 1): bone_attach(r, "head", sph(f"{name}_kumis{s}", .1, (0,0,0), blk, scale=(1.15,.42,.44)), (s*.088,-.515,1.488), (0,s*R(17),s*R(12))); bone_attach(r, "head", box(f"{name}_alis{s}", (.30,.075,.105), (0,0,0), blk, bev=.036), (s*.185,-.505,1.755), (0,-s*R(16),s*R(16)))
    # handuk leher
    hd = mat("Handuk", (.90,.90,.86), .95); bone_attach(r, "chest", tor(name+"_handuk", .235, .062, (0,0,0), hd, scale=(1.1,1.0,.9)), (0,.0,1.215)); bone_attach(r, "chest", box(name+"_handuk2", (.13,.05,.30), (0,0,0), hd, bev=.024), (.17,-.31,1.05), (R(6),0,0))
    # topi
    H = empty(name+"_Topi"); bone_attach(r, "head", H, (0,.02,1.93))
    if hat == "topi":
        mt = mat("TopiOranye", (.95,.20,.03), .8); sph(name+"_t1", .60, (0,.0,.0), mt, H, scale=(1.02,1.04,.78), seg=40)
        sph(name+"_t2", .5, (0,-.48,.0), mat("TopiLidah", (.75,.13,.02), .75), H, scale=(.86,.80,.07), rot=(R(9),0,0)); text(name+"_t3", "P", .32, (0,-.60,.22), mat("PutihKain", (.95,.95,.92), .8), H, rot=(R(72),0,0))
    elif hat == "caping":
        cone(name+"_t1", .92, .03, .66, (0,0,.30), mat("Caping", (.72,.50,.22), .85), H); tor(name+"_t2", .91, .02, (0,0,-.03), mat("CapingTepi", (.35,.2,.08), .8), H)
        for i in (.3,.55): tor(f"{name}_t3{i}", .92*(1-i)+.01, .012, (0,0,-.03+.66*i), mat("CapingTepi", (0,0,0)), H)
    elif hat == "kupluk":
        k = mat("Kupluk", (.05,.42,.30), .95); sph(name+"_t1", .60, (0,.03,.0), k, H, scale=(.98,.96,.80), seg=40); tor(name+"_t2", .555, .07, (0,.02,-.03), mat("Kupluk2", (.95,.75,.1), .95), H, scale=(1,1,.9)); sph(name+"_t4", .13, (0,.03,.52), mat("Kupluk2", (0,0,0)), H)
    elif hat == "bos":
        k = mat("TopiBos", (.035,.045,.12), .6); cyl(name+"_t1", .57, .26, (0,.02,.02), k, H, v=40); sph(name+"_t2", .66, (0,.0,.20), k, H, scale=(1.05,1.05,.30), seg=64); g = mat("EmasBos", (1.,.60,.08), .25, .8, em=.5); tor(name+"_t3", .575, .035, (0,.02,-.03), g, H)
        sph(name+"_t5", .5, (0,-.44,-.06), mat("LidahBos", (.015,.015,.02), .15, coat=1.), H, scale=(.90,.78,.07), rot=(R(14),0,0)); cyl(name+"_t6", .19, .07, (0,-.69,.19), mat("LencanaBos", (.42,.20,.025), .62), H, rot=(R(80),0,0), v=32); text(name+"_t7", "P", .28, (0,-.745,.19), mat("MerahP", (.75,.02,.02), .4, em=.6), H, rot=(R(80),0,0))
    # peluit di mulut + tangan
    W = empty(name+"_Peluit"); w = mat("PeluitEmas" if boss else "PeluitKuning", whistle_col, .22, .75 if boss else 0., em=.25, coat=1.); bone_attach(r, "head", W, (0,-.52,1.40)); box(name+"_p1", (.075,.15,.06), (0,-.05,0), w, W, bev=.014); cyl(name+"_p2", .072, .075, (0,-.155,-.02), w, W, rot=(0,R(90),0))
    mouth = rp.attach_lipsync_mouth(r.arm, "head", "alien", name+"_Mulut")
    for k, c in (("rim",(.30,.10,.07)),("cavity",(.05,.01,.01)),("tongue",(.75,.20,.18))): b = mouth[k].data.materials[0].node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1)
    r.mouth, r.whistle, r.hat = mouth["ctrl"], W, H; r.skin = skin; return r
def wand(name, col=(1.,.05,.02), em=9.): 
    e = empty(name); cyl(name+"_g", .045, .22, (0,0,-.05), mat("Hitam", (.02,.02,.025), .5), e); cyl(name+"_l", .055, .62, (0,0,.37), mat(f"Tongkat{col}", col, .4, em=em), e); sph(name+"_u", .055, (0,0,.68), mat(f"Tongkat{col}", col), e, seg=12); return e
# ================= PROPS =================
def sign(name, lines, size, dims, face, ink, parent=None, pole=True, h=1.7, border=None):
    e = empty(name, parent=parent); box(name+"_b", (dims[0]+.10, .07, dims[1]+.10), (0,.02,h), border or mat("BingkaiPapan", (.03,.03,.035), .5), e, bev=.03); box(name+"_f", (dims[0], .05, dims[1]), (0,-.03,h), face, e, bev=.02)
    text(name+"_t", "\n".join(lines), size, (0,-.075,h-.02), ink, e, space=.88)
    if pole:
        for s in ((-1, 1) if pole == 2 else (0,)): cyl(f"{name}_p{s}", .045, h, (s*dims[0]*.38,.06,h/2), mat("Tiang", (.35,.37,.40), .35, .8), e)
    return e
def motor(name, col=(.02,.42,.75)):
    e = empty(name); c = mat("MotorCat", col, .22, .1, coat=1.); k = mat("Hitam2", (.02,.02,.022), .55); g = mat("KromMotor", (.75,.77,.80), .2, .9); w = mat("PutihMotor", (.88,.88,.86), .3, coat=1.); wh = []
    for y in (-.72, .66): W = empty(f"{name}_roda{y}", (0,y,.27), e); wh.append(W); tor(f"{name}_ban{y}", .205, .068, (0,0,0), k, W, rot=(0,R(90),0)); cyl(f"{name}_velg{y}", .15, .06, (0,0,0), g, W, rot=(0,R(90),0)); [box(f"{name}_jari{y}{i}", (.075,.27,.035), (0,0,0), k, W, rot=(i*R(60),0,0), bev=.008) for i in range(3)]
    box(name+"_bodi", (.36,.92,.34), (0,.44,.56), c, e, rot=(R(8),0,0), bev=.15, seg=6); box(name+"_ekor", (.24,.34,.15), (0,.92,.70), c, e, rot=(R(18),0,0), bev=.07); box(name+"_jok", (.32,.86,.13), (0,.36,.80), k, e, rot=(R(5),0,0), bev=.06, seg=5)
    box(name+"_dek", (.38,.52,.12), (0,-.20,.33), k, e, bev=.05); box(name+"_tameng", (.46,.13,.74), (0,-.55,.63), c, e, rot=(R(-17),0,0), bev=.062, seg=5); box(name+"_tameng2", (.30,.05,.42), (0,-.635,.66), w, e, rot=(R(-17),0,0), bev=.022)
    box(name+"_spakbor", (.20,.52,.10), (0,-.74,.52), c, e, rot=(R(-6),0,0), bev=.048); cyl(name+"_garpu", .04, .5, (0,-.66,.52), g, e, rot=(R(-17),0,0)); box(name+"_kepala", (.40,.22,.20), (0,-.48,1.02), c, e, bev=.09, seg=5)
    cyl(name+"_stang", .025, .82, (0,-.42,1.07), k, e, rot=(0,R(90),0)); [cyl(f"{name}_grip{s}", .038, .16, (s*.36,-.42,1.07), k, e, rot=(0,R(90),0)) for s in (-1,1)]; [cyl(f"{name}_sp{s}", .012, .24, (s*.27,-.44,1.19), k, e, rot=(0,s*R(20),0)) or sph(f"{name}_spk{s}", .075, (s*.31,-.44,1.31), k, e, scale=(1.1,.35,.8)) for s in (-1,1)]
    sph(name+"_lampu", .11, (0,-.585,1.02), mat("LampuMotor", (1.,.93,.75), .2, em=9.), e, scale=(1.2,.5,.8)); sph(name+"_rem", .07, (0,1.09,.74), mat("LampuRem", (1.,.03,.02), .3, em=5.), e, scale=(1.3,.5,.7))
    box(name+"_plat", (.34,.02,.13), (0,-.83,.70), k, e, rot=(R(-12),0,0), bev=.005); text(name+"_platt", "B 4 YAR", .085, (0,-.845,.70), w, e, rot=(R(78),0,0), ext=.003); return e, wh
