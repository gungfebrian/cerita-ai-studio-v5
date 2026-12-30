"""SB01 inti: primitif, rig (NLA -> sampel -> IK tangan analitik -> bake), kamera, render. Dipakai semua shot & Part berikutnya. Blender 5.3.1"""
import sys, math, json, random, subprocess, time, argparse
sys.dont_write_bytecode = True
from pathlib import Path
import bpy, bmesh, numpy as np
from mathutils import Vector, Quaternion, Euler, Matrix
HERE = Path(__file__).resolve().parent; PART = next((Path(a).resolve().parents[2] for a in sys.argv if "render_sh" in a and a.endswith(".py")), HERE.parent); PN = PART.name[-2:]; ROOT = HERE.parents[3]; AV = ROOT/"Aura-Video"; TEX = HERE/"tex"   # Aura-Video: BACA SAJA
sys.path[:0] = [str(ROOT/"Studio/Alat"), str(AV/"V3-Bible")]
import photoreal_eevee_mac as pem, camera_rig_cinema as cr, mixamo_nla_helper as nla, rig_and_props_v3 as rp, cinema_12pillars_v4 as c12
def texp(f): p = PART/"Blender/tex"/f; return str(p if p.exists() else TEX/f)   # tekstur Part ini dulu, lalu tekstur bersama Part-01
R = math.radians; V = Vector; FPS = 24
smooth = lambda u: (lambda x: x*x*(3-2*x))(min(1, max(0, u)))
def ramp(f, a, b): return smooth((f-a)/max(1e-6, b-a))
def L3(a, b, u): return tuple(x+(y-x)*u for x, y in zip(a, b))
_m = {}
def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o
def mat(name, col=(1,1,1), rough=.5, metal=0., em=0., coat=0., spec=.5):
    if name in _m: return _m[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; I = b.inputs
    I["Base Color"].default_value = (*col, 1); I["Roughness"].default_value = rough; I["Metallic"].default_value = metal; I["Coat Weight"].default_value = coat; I["Specular IOR Level"].default_value = spec
    if em: I["Emission Color"].default_value = (*col, 1); I["Emission Strength"].default_value = em
    _m[name] = m; return m
def imgmat(name, file, rough=.6, em=0., tint=None):
    if name in _m: return _m[name]
    m = mat(name, rough=rough); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(texp(file), check_existing=True); t.extension = 'EXTEND'
    nt.links.new(t.outputs[0], b.inputs["Base Color"])
    if em: nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = em
    return m
def pbr(name, tex, uv=2., tint=None, rough_mul=None, **k):
    if name in _m: return _m[name]
    m = pem.build_photoreal_pbr(name, tex, uv_scale=uv, **k); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if tint:
        s = b.inputs["Base Color"].links[0].from_socket; x = nt.nodes.new("ShaderNodeMix"); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; q = [i for i in x.inputs if i.type == 'RGBA']; nt.links.new(s, q[0]); q[1].default_value = (*tint, 1); nt.links.new([o for o in x.outputs if o.type == 'RGBA'][0], b.inputs["Base Color"])
    if rough_mul:
        s = b.inputs["Roughness"].links[0].from_socket; x = nt.nodes.new("ShaderNodeMath"); x.operation = 'MULTIPLY'; x.inputs[1].default_value = rough_mul; nt.links.new(s, x.inputs[0]); nt.links.new(x.outputs[0], b.inputs["Roughness"])
    _m[name] = m; return m
def wood(name="Kayu", tint=(.62,.40,.26), uv=1.3):
    if name not in _m: P = AV/"Assets/PBR-Textures"; _m[name] = c12.make_ao_pbr_mat(name, P/"wood_diff.jpg", P/"wood_rough.jpg", P/"wood_nor.jpg", uv_scale=uv, tint=tint, ao_dist=.25, normal_strength=.6)
    return _m[name]
def _fin(o, name, m, parent, loc, rot, sm=True):
    o.name = name; o.location = loc; o.rotation_euler = rot
    if m: o.data.materials.append(m)
    if parent: o.parent = parent
    if sm:
        for p in o.data.polygons: p.use_smooth = True
    return o
def box(name, dims, loc, m, parent=None, rot=(0,0,0), bev=.012, seg=2, world_uv=False):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = V((v.co.x*dims[0], v.co.y*dims[1], v.co.z*dims[2]))
    b = min(bev, min(dims)*.45)
    if b > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=seg, profile=.5, affect='EDGES')
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        ax = max(range(3), key=lambda i: abs(f.normal[i])); u, w = [i for i in range(3) if i != ax]
        for l in f.loops: l[uv].uv = (l.vert.co[u]+(loc[u] if world_uv else 0)+.5, l.vert.co[w]+(loc[w] if world_uv else 0)+.5)
    bm.to_mesh(me); bm.free(); return _fin(link(bpy.data.objects.new(name, me)), name, m, parent, loc, rot, False)
def card(name, w, h, loc, m, parent=None, rot=(0,0,0)):
    """bidang bertekstur: normal +Z lokal, atas gambar = +Y lokal"""
    me = bpy.data.meshes.new(name); me.from_pydata([(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)], [], [(0,1,2,3)]); uv = me.uv_layers.new(name="UVMap")
    for i, c in enumerate([(0,0),(1,0),(1,1),(0,1)]): uv.data[i].uv = c
    return _fin(link(bpy.data.objects.new(name, me)), name, m, parent, loc, rot, False)
def prim(kind, name, loc, m, parent=None, rot=(0,0,0), scale=(1,1,1), flat=False, **k):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(**k); o = bpy.context.active_object; _fin(o, name, m, parent, loc, rot, not flat); o.scale = scale; return o
def sph(name, r, loc, m, parent=None, scale=(1,1,1), rot=(0,0,0), seg=24): return prim("uv_sphere", name, loc, m, parent, rot, scale, radius=r, segments=seg, ring_count=seg//2)
def cyl(name, r, d, loc, m, parent=None, rot=(0,0,0), v=24):
    o = prim("cylinder", name, loc, m, parent, rot, radius=r, depth=d, vertices=v)
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return o
def cone(name, r1, r2, d, loc, m, parent=None, rot=(0,0,0), v=32): return prim("cone", name, loc, m, parent, rot, radius1=r1, radius2=r2, depth=d, vertices=v)
def tor(name, R1, r, loc, m, parent=None, rot=(0,0,0), scale=(1,1,1)): return prim("torus", name, loc, m, parent, rot, scale, major_radius=R1, minor_radius=r, major_segments=36, minor_segments=10)
def empty(name, loc=(0,0,0), parent=None): o = link(bpy.data.objects.new(name, None), parent); o.location = loc; return o
def light(kind, name, loc, col, energy, size=.6, tgt=None, parent=None, **k):
    d = bpy.data.lights.new(name, kind); d.color = col; d.energy = energy
    if kind == 'AREA': d.size = size
    elif kind == 'SUN': d.angle = size
    else: d.shadow_soft_size = size
    for a, b in k.items(): setattr(d, a, b)
    o = link(bpy.data.objects.new(name, d), parent); o.location = loc
    if tgt is not None: o.rotation_euler = (V(tgt)-V(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
def kelvin(k):
    t = k/100; r = 255 if t <= 66 else 329.7*(t-60)**-.1332; g = 99.47*math.log(t)-161.1 if t <= 66 else 288.1*(t-60)**-.0755; b = 255 if t >= 66 else 138.5*math.log(max(1.1, t-10))-305
    return tuple((min(255, max(0, c))/255)**2.2 for c in (r, g, b))
# ============================ BAKER ============================
class Bake:
    """rekam nilai python tiap frame -> kunci LINEAR (motion blur nyata); frame terakhir sebelum potongan = CONSTANT"""
    def __init__(s, f0, f1): s.f0, s.f1, s.nf, s.ch = f0, f1, f1-f0+1, {}
    def add(s, st, attr, n=0): s.ch[(st.id_data, st.path_from_id(attr) if not isinstance(st, bpy.types.ID) else attr)] = (st, attr, n, np.zeros((s.nf, max(1, n))))
    def obj(s, o, hide=False, rot="rotation_euler"):
        for a, n in (("location", 3), (rot, 3 if rot == "rotation_euler" else 4), ("scale", 3)): s.add(o, a, n)
        if hide: s.add(o, "hide_render")
    def snap(s, f):
        for st, a, n, arr in s.ch.values(): arr[f-s.f0] = getattr(st, a)[:] if n else getattr(st, a)
    def write(s, cuts=()):
        last = np.zeros(s.nf, bool); last[-1] = True
        for c in cuts:
            if s.f0 < c <= s.f1: last[c-s.f0-1] = True
        by = {}; fr = np.arange(s.f0, s.f1+1, dtype=float)
        for (idb, path), (st, a, n, arr) in s.ch.items(): by.setdefault(idb, []).append((path, a, n, arr))
        for idb, L in by.items():
            ad = idb.animation_data or idb.animation_data_create(); act = bpy.data.actions.new("SB_"+idb.name[:40]); sl = act.slots.new(id_type=idb.id_type, name="s"); cb = act.layers.new("l").strips.new(type='KEYFRAME').channelbag(sl, ensure=True)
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
                    fc.keyframe_points.foreach_set("interpolation", np.where(last[k] | (a == "hide_render"), 0, 1).astype(np.int32)); fc.update()
            ad.action = act; ad.action_slot = sl
# ============================ RIG ============================
BONES = ["root","hips","spine","chest","head","upperarm.l","lowerarm.l","wrist.l","hand.l","upperarm.r","lowerarm.r","wrist.r","hand.r","upperleg.l","lowerleg.l","foot.l","toes.l","upperleg.r","lowerleg.r","foot.r","toes.r"]
CLIPS = {}
class Char:
    """depan karakter = -Y lokal; face(deg): 0 = hadap -Y dunia, 180 = hadap +Y"""
    def __init__(s, name, glb, drop=(), head=None):
        b4 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(AV/"Assets/CC0-Models"/glb), import_shading='NORMALS'); new = [o for o in bpy.data.objects if o not in b4]
        s.name = name; s.root = empty(name); s.arm = next(o for o in new if o.type == 'ARMATURE'); s.objs = {}
        for o in new:
            if o.type != 'MESH': 
                if o.parent is None: o.parent = s.root
                continue
            part = o.name.split(".")[0].split("_")[-1]
            if o.name.startswith("Icosphere"): bpy.data.objects.remove(o); continue
            if part in drop: o.hide_render = o.hide_viewport = True; continue     # Backpack / Cap / Glasses (kontrak kostum)
            s.objs[part] = o
        if head:   # kepala dari glb lain (rangka Rig_Medium identik), mis. rambut pendek
            b4 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(AV/"Assets/CC0-Models"/head), import_shading='NORMALS'); ex = [o for o in bpy.data.objects if o not in b4]; h = next(o for o in ex if o.name.split(".")[0].endswith("_Head")); old = s.objs["Head"]; h.parent = old.parent; h.matrix_parent_inverse = old.matrix_parent_inverse.copy(); h.matrix_basis = old.matrix_basis.copy()
            for md in h.modifiers:
                if md.type == 'ARMATURE': md.object = s.arm
            s.objs["Head"] = h; [bpy.data.objects.remove(o) for o in [old]+[o for o in ex if o != h]]
        s.arm.animation_data_clear(); s.L = {b: s.arm.data.bones[b].matrix_local.copy() for b in BONES}; s.par = {b: (s.arm.data.bones[b].parent.name if s.arm.data.bones[b].parent else None) for b in BONES}
        s.rel = {b: (s.L[s.par[b]].inverted() @ s.L[b] if s.par[b] else s.L[b].copy()) for b in BONES}
        for pb in s.arm.pose.bones: pb.rotation_mode = 'QUATERNION'
        s.q = {}; s.l = {}; s.lids = s.ctrl = None; s.m_parts = []; s.set(0, 0)
    def hair(s, col, keep_locks=False, brow=1., temple=None, tint=(1,1,1)):
        """buang topi/kuncir/pin (komponen mesh terpisah), warnai ulang rambut & alis (piksel biru/toska) jadi warna rambut asli"""
        o = s.objs["Head"]; me = o.data; key = {}; vid = [key.setdefault(tuple(round(c, 4) for c in v.co), len(key)) for v in me.vertices]; par = list(range(len(key)))
        def F(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        for p in me.polygons:
            a = [F(vid[i]) for i in p.vertices]
            for b in a[1:]: par[b] = a[0]
        comp = {}
        for p in me.polygons: comp.setdefault(F(vid[p.vertices[0]]), set()).update(p.vertices)
        kill = set()
        for vs in comp.values():
            P = np.array([me.vertices[i].co for i in vs]); lo, hi = P.min(0), P.max(0); hat = hi[2] > 2.22; tail = lo[1] > .3; pin = lo[2] > 1.84 and hi[2] < 2.10 and hi[1] < 0 and lo[1] > -.46; bead = lo[0] > .44 and hi[2]-lo[2] < .12
            lock = (lo[2] > 1.76 and lo[1] < -.5) or (abs(lo[0]+hi[0]) > .8 and hi[1] > .19 and hi[1] < .25)
            if brow != 1 and .1 < hi[2]-lo[2] < .2 and lo[2] > 1.6 and hi[2] < 1.85 and hi[1] < 0:
                for i in vs: v = me.vertices[i].co; v.z = (lo[2]+hi[2])/2+.004+(v.z-(lo[2]+hi[2])/2)*brow
            if hat or tail or pin or bead or (lock and not keep_locks): kill |= vs
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in kill], context='VERTS'); bm.to_mesh(me); bm.free()
        m = me.materials[0].copy(); me.materials[0] = m; nt = m.node_tree; N, K = nt.nodes, nt.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); src = b.inputs["Base Color"].links[0].from_socket; sp = N.new("ShaderNodeSeparateColor"); K.new(src, sp.inputs[0])
        def ma(op, x, y): n = N.new("ShaderNodeMath"); n.operation = op; K.new(x, n.inputs[0]); (K.new(y, n.inputs[1]) if hasattr(y, "links") else setattr(n.inputs[1], "default_value", y)); return n.outputs[0]
        fac = ma('GREATER_THAN', ma('SUBTRACT', sp.outputs[2], sp.outputs[0]), .03); mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; q = [i for i in mx.inputs if i.type == 'RGBA']; K.new(fac, mx.inputs[0]); hc = N.new("ShaderNodeValToRGB"); tc = N.new("ShaderNodeTexCoord"); xyz = N.new("ShaderNodeSeparateXYZ"); K.new(tc.outputs["Object"], xyz.inputs[0]); mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 1.55; mr.inputs[2].default_value = 2.05; K.new(xyz.outputs[2], mr.inputs[0]); K.new(mr.outputs[0], hc.inputs[0]); hc.color_ramp.elements[0].color = (*(temple or col), 1); hc.color_ramp.elements[1].color = (*col, 1); K.new(hc.outputs[0], q[1])
        sk = N.new("ShaderNodeMix"); sk.data_type = 'RGBA'; sk.blend_type = 'MULTIPLY'; sk.inputs[0].default_value = 1; z = [i for i in sk.inputs if i.type == 'RGBA']; K.new(src, z[0]); z[1].default_value = (*tint, 1); K.new([x for x in sk.outputs if x.type == 'RGBA'][0], q[0]); K.new([x for x in mx.outputs if x.type == 'RGBA'][0], b.inputs["Base Color"]); s.tint = tint
        rg = N.new("ShaderNodeMix"); rg.data_type = 'FLOAT'; K.new(fac, rg.inputs[0]); rg.inputs[2].default_value = .55; rg.inputs[3].default_value = .42; K.new(rg.outputs[0], b.inputs["Roughness"]); s.haircol = col
    def set(s, x, y, deg=0, z=0): s.root.location = (x, y, z); s.root.rotation_euler = (0, 0, R(deg)); s.W = Matrix.Translation((x, y, z)) @ Matrix.Rotation(R(deg), 4, 'Z'); s.Wi = s.W.inverted()
    def seat(s, x, y, deg, z=0): d = R(deg); s.set(x+.42*math.sin(d), y-.42*math.cos(d), deg, z)      # klip duduk: pinggul 0,42 m di belakang akar
    @staticmethod
    def sample(ch, names):
        nla.load_action_library(include_kaykit_packs=True)
        for n in names:
            ch.arm.animation_data_clear(); nla.push_nla_clip(ch.arm, n, 1, blend_in=0, blend_out=0); a = bpy.data.actions[n]; N = max(1, int(round(a.frame_range[1]))); out = []
            for i in range(N):
                bpy.context.scene.frame_set(1+i); out.append(({b: ch.arm.pose.bones[b].rotation_quaternion.copy() for b in BONES}, {b: ch.arm.pose.bones[b].location.copy() for b in BONES}))
            CLIPS[n] = out
        ch.arm.animation_data_clear()
    def _get(s, n, ph):
        c = CLIPS[n]; x = (ph % 1)*len(c); i = int(x) % len(c); u = x-int(x); a, b = c[i], c[(i+1) % len(c)]; return {k: a[0][k].slerp(b[0][k], u) for k in BONES}, {k: a[1][k].lerp(b[1][k], u) for k in BONES}
    def clip(s, n, ph=0., mix=None, w=0., hold=False):
        """klip dasar + campuran klip kedua (n2, fase2) berbobot w"""
        s.q, s.l = s._get(n, min(ph, .999) if hold else ph)
        if mix and w > 0: q, l = s._get(mix[0], mix[1]); s.q = {k: s.q[k].slerp(q[k], w) for k in BONES}; s.l = {k: s.l[k].lerp(l[k], w) for k in BONES}
        s.fk()
    def fk(s):
        s.P = {}
        for b in BONES: m = s.rel[b] @ Matrix.Translation(s.l[b]) @ s.q[b].to_matrix().to_4x4(); s.P[b] = s.P[s.par[b]] @ m if s.par[b] else m
    def _rot(s, b, qa): p = s.P[s.par[b]] @ s.rel[b]; s.q[b] = p.to_quaternion().inverted() @ qa
    def tilt(s, b, pitch=0, roll=0, yaw=0): s._rot(b, Euler((R(pitch), R(roll), R(yaw)), 'XYZ').to_quaternion() @ s.P[b].to_quaternion()); s.fk()   # pitch + = menunduk ke depan
    def look(s, tgt, w=1., ymax=65, pmax=32, dz=0, roll=0):
        o = s.P["head"].translation+V((0,0,.38)); d = s.Wi @ V(tgt)-o; y = max(-R(ymax), min(R(ymax), math.atan2(d.x, -d.y))); p = max(-R(pmax), min(R(pmax), math.atan2(d.z, math.hypot(d.x, d.y))))
        q = Euler((-p, R(roll), y), 'XYZ').to_quaternion() @ s.L["head"].to_quaternion(); s._rot("head", s.P["head"].to_quaternion().slerp(q, w)); s.fk()
    def hand(s, sd, C, d=(0,1,0), up=(0,0,1), w=1., pole=None):
        """telapak di titik dunia C, jari ke arah d, punggung tangan ke arah up"""
        if w <= 0: return
        W3 = s.Wi.to_3x3(); Y = (W3 @ V(d)).normalized(); U = W3 @ V(up); Z = (U-Y*U.dot(Y)).normalized(); X = Y.cross(Z); H = Matrix((X, Y, Z)).transposed().to_quaternion(); c = s.Wi @ V(C); wr = c-Y*.17
        ua, la, wb, hb = [f"{k}.{sd}" for k in ("upperarm", "lowerarm", "wrist", "hand")]; old = {b: s.q[b].copy() for b in (ua, la, wb, hb)}
        S = (s.P["chest"] @ s.rel[ua]).translation; a, b = .243, .256; v = wr-S; D = min(v.length, (a+b)*.995); n = v.normalized(); sx = 1 if sd == "l" else -1; po = (W3 @ V(pole)) if pole else V((sx*.75, .35, -.8)); po = (po-n*po.dot(n)).normalized()
        k = (a*a-b*b+D*D)/(2*D); h = math.sqrt(max(0, a*a-k*k)); E = S+n*k+po*h; wr2 = S+n*D; s.miss = (wr2-wr).length
        cq = s.P["chest"].to_quaternion() @ s.L["chest"].to_quaternion().inverted()
        for bn, dr in ((ua, E-S), (la, wr2-E)): r0 = cq @ s.L[bn].to_quaternion(); s._rot(bn, (r0 @ V((0,1,0))).rotation_difference(dr.normalized()) @ r0); s.fk()
        for bn in (wb, hb): s._rot(bn, H); s.fk()
        if w < 1:
            for bn in old: s.q[bn] = old[bn].slerp(s.q[bn], w)
            s.fk()
    def at(s, b, tail=True): return s.W @ s.P[b] @ V((0, s.arm.data.bones[b].length if tail else 0, 0))
    def eyes(s, l, r=None):
        rp.set_eyelids(s.lids, l, l if r is None else r)
        for sd in "LR":
            for k in ("lid", "rim", "sleep_lash"): s.lids[sd][k].hide_viewport = False
    def mouth(s, v):
        """diam (v <= .07, lebih ketat dari kontrak .025): semua bagian mulut tempelan disembunyikan -> hanya bibir pahatan asli yang terlihat (nol bibir ganda)"""
        if not s.ctrl: return
        for o in s.m_parts: o.hide_render = v <= .07
        rp.set_mouth_open(s.ctrl, min(max(v, .20), .72)*.82); s.ctrl.scale.x *= 1.16   # menutup ujung bibir pahatan
    def apply(s):
        for b in BONES: pb = s.arm.pose.bones[b]; pb.rotation_quaternion = s.q[b]; pb.location = s.l[b]
    def bake(s, B):
        B.obj(s.root)
        for b in BONES: B.add(s.arm.pose.bones[b], "rotation_quaternion", 4); B.add(s.arm.pose.bones[b], "location", 3)
        if s.lids:
            for sd in "LR": e = s.lids[sd]; B.obj(e["lid"], True); B.add(e["rim"], "hide_render"); B.add(e["sleep_lash"], "hide_render"); B.add(e["sleep_lash"], "scale", 3)
        if s.ctrl:
            B.add(s.ctrl, "scale", 3)
            for o in s.m_parts: B.add(o, "hide_render")
    def attach(s, bone, o, pos, rot=(0,0,0)):
        """pos/rot pada ruang armature pose-istirahat (T-pose)"""
        b = s.arm.data.bones[bone]; t = b.matrix_local.copy(); t.translation = b.tail_local; o.parent = s.arm; o.parent_type = 'BONE'; o.parent_bone = bone; m = t.inverted() @ (Matrix.Translation(pos) @ Euler(rot).to_matrix().to_4x4()); o.location = m.translation; o.rotation_euler = m.to_euler(); return o
    def skin(s, p=(0,-.5,1.62)):
        o = s.objs["Head"]; me = o.data; i = min(range(len(me.vertices)), key=lambda k: (me.vertices[k].co-V(p)).length); l = next(l for l in me.loops if l.vertex_index == i); u, v = me.uv_layers.active.data[l.index].uv
        img = next(n.image for n in me.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE'); w, h = img.size; k = (int((v % 1)*h) % h*w+int((u % 1)*w) % w)*4; c = img.pixels[k:k+3]; return tuple((x/12.92 if x < .04045 else ((x+.055)/1.055)**2.4)*k for x, k in zip(c, getattr(s, 'tint', (1,1,1))))
def restattr(o):
    a = o.data.attributes.new("rest", 'FLOAT_VECTOR', 'POINT'); v = np.empty(3*len(o.data.vertices)); o.data.vertices.foreach_get("co", v); a.data.foreach_set("vector", v)
def cloth(name, base, zones=(), rough=.86, img=None, img_scale=3., weave=120, bump=.10):
    """kain: warna dasar/gambar + zona [(sumbu, lo, hi, abs, warna)] di posisi ISTIRAHAT + anyaman (bump) + AO"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, K = nt.nodes, nt.links; b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Sheen Weight"].default_value = .18
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "rest"; sp = N.new("ShaderNodeSeparateXYZ"); K.new(at.outputs["Vector"], sp.inputs[0]); G = lambda S, n: next(x for x in S if x.name == n and x.type == 'RGBA')
    def rgb(c): n = N.new("ShaderNodeRGB"); n.outputs[0].default_value = (*c, 1); return n.outputs[0]
    def mix(f, a, c, bt='MIX'): n = N.new("ShaderNodeMix"); n.data_type = 'RGBA'; n.blend_type = bt; (K.new(f, n.inputs[0]) if not isinstance(f, float) else setattr(n.inputs[0], "default_value", f)); K.new(a, G(n.inputs, "A")); K.new(c, G(n.inputs, "B")); return G(n.outputs, "Result")
    def math_(op, x, y): n = N.new("ShaderNodeMath"); n.operation = op; K.new(x, n.inputs[0]); (K.new(y, n.inputs[1]) if hasattr(y, "links") else setattr(n.inputs[1], "default_value", y)) if y is not None else None; return n.outputs[0]
    col = rgb(base)
    if img: mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (img_scale,)*3; K.new(at.outputs["Vector"], mp.inputs[0]); t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(texp(img), check_existing=True); t.projection = 'BOX'; t.projection_blend = .25; K.new(mp.outputs[0], t.inputs[0]); col = t.outputs[0]
    for ax, lo, hi, ab, c in zones:
        x = sp.outputs[ax]; x = math_('ABSOLUTE', x, None) if ab else x; col = mix(math_('MULTIPLY', math_('GREATER_THAN', x, lo), math_('LESS_THAN', x, hi)), col, rgb(c))
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 7; nz.inputs["Detail"].default_value = 5; K.new(at.outputs["Vector"], nz.inputs["Vector"]); mr = N.new("ShaderNodeMapRange"); mr.inputs[3].default_value = .80; mr.inputs[4].default_value = 1.14; K.new(nz.outputs[0], mr.inputs[0]); col = mix(1., col, mr.outputs[0], 'MULTIPLY')
    ao = N.new("ShaderNodeAmbientOcclusion"); ao.samples = 4; ao.inputs["Distance"].default_value = .2; rp_ = N.new("ShaderNodeValToRGB"); rp_.color_ramp.elements[0].color = (.30,.32,.40,1); K.new(ao.outputs["AO"], rp_.inputs[0]); col = mix(.55, col, rp_.outputs[0], 'MULTIPLY'); K.new(col, b.inputs["Base Color"])
    wv = N.new("ShaderNodeTexNoise"); wv.inputs["Scale"].default_value = weave; bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = bump; bu.inputs["Distance"].default_value = .01; K.new(at.outputs["Vector"], wv.inputs["Vector"]); K.new(wv.outputs[0], bu.inputs["Height"]); K.new(bu.outputs[0], b.inputs["Normal"]); return m
# ============================ SHOT ============================
class Shot:
    """argumen render_multishot: --frames-dir --start-frame --end-frame; pratinjau: --still 12,80 --w 540"""
    def __init__(s, sid):
        ap = argparse.ArgumentParser(); ap.add_argument("--frames-dir"); ap.add_argument("--start-frame", type=int); ap.add_argument("--end-frame", type=int); ap.add_argument("--still", default=""); ap.add_argument("--w", type=int, default=1080); ap.add_argument("--samples", type=int, default=0)
        s.a = ap.parse_args(sys.argv[sys.argv.index("--")+1:]); s.sid = sid; s.tl = json.loads((PART/f"Audio/timeline_p{PN}.json").read_text()); q = next(x for x in s.tl["shots"] if x["id"] == sid); s.f0, s.f1 = q["start_frame"], q["end_frame"]
        if s.a.start_frame: assert (s.a.start_frame, s.a.end_frame) == (s.f0, s.f1), "manifest beda dengan timeline"
        s.ev = {k: int(round(v*FPS))+1 for k, v in s.tl["beats"].items()}; s.ln = {l["id"]: (int(l["start"]*FPS)+1, int(l["end"]*FPS)+1) for l in s.tl["lines"]}
        s.t0 = time.time(); sc = s.sc = bpy.context.scene
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = 100; sc.render.fps = FPS; sc.frame_start, sc.frame_end = s.f0, s.f1
        pem.configure_photoreal_eevee_mac(sc); sc.render.motion_blur_position = 'START'; sc.eevee.shadow_pool_size = '1024'; c = bpy.data.cameras.new("Kamera"); s.cam = link(bpy.data.objects.new("Kamera", c)); sc.camera = s.cam; c.clip_start = .02; c.clip_end = 80; s.cam.rotation_mode = 'QUATERNION'
        if s.a.samples: sc.eevee.taa_render_samples = s.a.samples
        s.comp = c12.setup_v4_film_compositor(sc, bloom_threshold=1.2, bloom_strength=.30, streak_strength=.12, vignette_strength=.30); sc.view_settings.exposure = .85
    def lip(s, who, f):
        if not hasattr(s, "_lip"): import csv; s._lip = {int(r["frame"]): r for r in csv.DictReader(open(PART/f"Audio/lipsync_p{PN}.csv"))}
        return float(s._lip.get(f, {}).get(who, 0))
    def run(s, upd, chars=(), objs=(), lights=(), cuts=(), props=(), last3d=None, post=None):
        """upd(f) mengeset semuanya -> bake -> render. last3d: frame 3D terakhir (sisanya dibuat pos-proses). post(dir)"""
        B = Bake(s.f0, s.f1); [c.bake(B) for c in chars]
        for o in objs: B.obj(o, True)
        for l in lights: B.add(l.data, "energy")
        for q in props: B.add(*q)
        B.obj(s.cam, rot="rotation_quaternion"); B.add(s.cam.data, "lens"); B.add(s.cam.data.dof, "focus_distance"); B.add(s.cam.data.dof, "aperture_fstop")
        for f in range(s.f0, s.f1+1):
            upd(f); [c.apply() for c in chars]; bpy.context.view_layer.update() if f == s.f0 else None; B.snap(f)
        B.write(cuts); sc = s.sc; print(f"[SIAP] {s.sid} {time.time()-s.t0:.1f}s obj={len(bpy.data.objects)}", flush=True)
        if s.a.still:
            sc.render.resolution_percentage = round(s.a.w/10.8); out = Path(s.a.frames_dir); out.mkdir(parents=True, exist_ok=True)
            for f in map(int, s.a.still.split(",")): t = time.time(); sc.frame_set(f); sc.render.filepath = str(out/f"{s.sid}_{f:04d}.jpg"); bpy.ops.render.render(write_still=True); print(f"[STILL] {f} {time.time()-t:.1f}s", flush=True)
            return
        sc.render.filepath = str(Path(s.a.frames_dir)/"frame_####"); sc.frame_end = last3d or s.f1; bpy.ops.render.render(animation=True)
        if post: post(Path(s.a.frames_dir))
        n = len(list(Path(s.a.frames_dir).glob("frame_*.jpg"))); assert n == s.f1-s.f0+1, f"{n} frame, harusnya {s.f1-s.f0+1}"; print(f"[RENDER] {s.sid} {n}f {time.time()-s.t0:.0f}s", flush=True)
def camkey(s, f, preset, a, b, **k): getattr(cr, "preset_"+preset)(s.cam, f, a, b, **k)
