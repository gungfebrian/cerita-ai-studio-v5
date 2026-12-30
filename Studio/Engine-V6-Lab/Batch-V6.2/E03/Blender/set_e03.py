"""Asep Ep3 "Mimpi Demam": halaman kosan senja ungu-oranye, Asep V5 Jamet Cool, Dedi, dan properti mimpi demam. Mesin render = inti SB01 (dipakai baca saja)."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; H3 = Path(__file__).resolve().parent; RT = H3.parents[4]
sys.path[:0] = [str(RT/"Serial-Section-B/01-Tanda-Tangan-Hari-Jumat"/p/"Blender") for p in ("Part-03", "Part-02", "Part-01")]
from set_p03 import *; from sb01_set import _dress, _m
import sb01_core as core; core.PN = "e03"
def te(name, file, rough=.6, em=0., rep=False):
    if name in _m: return _m[name]
    m = mat(name, rough=rough); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(H3/"tex"/file), check_existing=True); nt.links.new(t.outputs[0], b.inputs["Base Color"])
    if em: nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = em
    return m
def tube(name, P, rad, m, parent=None, seg=14, flat=1., cap=True):
    """selongsong halus menyusuri titik P (Catmull-Rom) dengan jari-jari rad per titik"""
    P = [V(p) for p in P]; Q, Rr = [], []
    for i in range(len(P)-1):
        a, b, c, d = P[max(0,i-1)], P[i], P[i+1], P[min(len(P)-1,i+2)]
        for k in range(8): u = k/8; Q.append(.5*((2*b)+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3)); Rr.append(rad[i]+(rad[i+1]-rad[i])*u)
    Q.append(P[-1]); Rr.append(rad[-1]); vs, fs = [], []; up = V((0,0,1))
    for i, (q, r) in enumerate(zip(Q, Rr)):
        t = (Q[min(i+1,len(Q)-1)]-Q[max(0,i-1)]).normalized(); x = t.cross(up); x = (x if x.length > .05 else t.cross(V((0,1,0)))).normalized(); up2 = x.cross(t).normalized(); up = up2
        for j in range(seg): a = math.tau*j/seg; vs.append(q+x*math.cos(a)*r+up2*math.sin(a)*r*flat)
    for i in range(len(Q)-1): fs += [(i*seg+j, i*seg+(j+1) % seg, (i+1)*seg+(j+1) % seg, (i+1)*seg+j) for j in range(seg)]
    if cap: fs += [tuple(range(seg))[::-1], tuple(range((len(Q)-1)*seg, len(Q)*seg))]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in vs], [], fs); me.update(); o = link(bpy.data.objects.new(name, me)); _fin(o, name, m, parent, (0,0,0), (0,0,0)); return o
from sb01_core import _fin
# ============================ PEMERAN ============================
class Master(Char):
    """rig dari Studio/Master-Rigs (disalin ke adegan; berkas master tidak disentuh)"""
    def __init__(s, nm, prot, scale=.90):
        with bpy.data.libraries.load(str(ROOT/f"Studio/Master-Rigs/Master_{nm}.blend"), link=False) as (a, b): b.collections = [f"CHAR_{nm}"]
        col = b.collections[0]; bpy.context.scene.collection.children.link(col); O = list(col.all_objects); base = lambda o: o.name.split(".")[0]; f = lambda k: next(o for o in O if base(o).endswith(k))
        s.name = nm; s.sc = scale; s.root = empty(nm); s.arm = next(o for o in O if o.type == 'ARMATURE'); s.arm.parent = s.root; s.arm.location = (0,0,0); s.objs = {}
        for o in O:
            if o.type == 'MESH' and base(o).startswith(prot): s.objs[base(o).split("_")[-1] + ("2" if base(o).split("_")[-1] in s.objs else "")] = o
            if "Backpack" in o.name or o.name.startswith("Icosphere"): o.hide_render = True
        s.objs.pop("Backpack", None); s.arm.animation_data_clear(); B = s.arm.data.bones; s.L = {b: B[b].matrix_local.copy() for b in core.BONES}; s.par = {b: (B[b].parent.name if B[b].parent else None) for b in core.BONES}; s.rel = {b: (s.L[s.par[b]].inverted() @ s.L[b] if s.par[b] else s.L[b].copy()) for b in core.BONES}
        for pb in s.arm.pose.bones: pb.rotation_mode = 'QUATERNION'
        s.q = {}; s.l = {}; s.ctrl = f("_Ctrl"); s.m_parts = [f(k) for k in ("_LipRim", "_Cavity", "_Tongue", "_Teeth")]; s.lids = None; s.O = O; s.set(0, 0)
    def set(s, x, y, deg=0, z=0): super().set(x, y, deg, z); s.root.scale = (s.sc,)*3; s.W = s.W @ Matrix.Scale(s.sc, 4); s.Wi = s.W.inverted()
    def seat(s, x, y, deg, z=0): d = R(deg); k = .42*s.sc; s.set(x+k*math.sin(d), y-k*math.cos(d), deg, z)
    def bibir(s): lm = mat(s.name+"_bibir", tuple(x*.64 for x in s.skin()), .82, spec=.18); s.m_parts[0].data.materials.clear(); s.m_parts[0].data.materials.append(lm); s.mouth(0)
    def dirb(s, bone, d):
        """arahkan satu tulang ke arah d (ruang karakter: -Y depan, +X kiri tokoh, +Z atas)"""
        cq = s.P["hips"].to_quaternion() @ s.L["hips"].to_quaternion().inverted(); r0 = cq @ s.L[bone].to_quaternion(); s._rot(bone, (r0 @ V((0,1,0))).rotation_difference(V(d).normalized()) @ r0); s.fk()
class Asep5(Master):
    """ASEP V5 - JAMET COOL: comma hair belah tengah, kacamata cengdem (dz -.028 / 0), rantai perak, telunjuk, celana pendek, Swallow, plester demam"""
    def __init__(s, hp=True):
        super().__init__("Asep", "Protagonist_B"); s.hair((.010,.009,.011), brow=.66, tint=(.86,.71,.61)); s.sk = s.skin(); s.bibir(); sk = s.sk; K = mat("RambutKoma", (.008,.007,.010), .20, coat=.55)
        for part, o in s.objs.items():
            if part == "Head": continue
            restattr(o); o.data.materials.clear(); tee, ung, cln = (.018,.017,.022), (.16,.05,.26), (.030,.036,.060)
            if part.startswith("Arm"): m = cloth("Jmt_lengan", ung, [(0,.42,9,True,sk),(0,.385,.42,True,(.70,.66,.74))])
            elif part == "Body": m = cloth("Jmt_badan", ung, [(0,-.125,.125,False,tee),(2,-9,.60,False,cln),(2,.585,.625,False,(.02,.014,.01))])
            else: m = cloth("Jmt_kaki", cln, [(2,-9,.235,False,sk),(2,.235,.262,False,(.62,.60,.66))])
            o.data.materials.append(m)
            for p in o.data.polygons: p.material_index = 0
        L = {sd: dict(lid=next(o for o in s.O if o.name.split(".")[0] == "Eyelid_"+sd), rim=next(o for o in s.O if o.name.startswith("EyelidRim_"+sd)), sleep_lash=next(o for o in s.O if o.name.startswith("SleepLash_"+sd))) for sd in "LR"}; s.lids = L
        for n in L["L"]["lid"].data.materials[0].node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                nt = L["L"]["lid"].data.materials[0].node_tree; [nt.links.remove(l) for l in list(n.inputs["Base Color"].links)]; n.inputs["Base Color"].default_value = (*[x*.92 for x in sk], 1)
        s.eyes(.52)
        # --- rambut: tempurung + dua lengkung poni koma (belah tengah) + lapisan samping
        sph("Rb_cap", .5, (0,0,0), K, scale=(1.045,1.07,.60), seg=48); s.attach("head", bpy.data.objects["Rb_cap"], (0,.045,1.975)); s.poni = {}
        for k, sd in ((1,"L"),(-1,"R")):
            e = empty("Poni"+sd); s.attach("head", e, (k*.02,-.44,2.17)); s.poni[sd] = e; g = lambda P: [(k*x-k*.02, y+.44, z-2.17) for x, y, z in P]
            tube("Koma1"+sd, g([(.015,-.40,2.20),(.12,-.55,2.185),(.27,-.61,2.08),(.375,-.565,1.93),(.385,-.525,1.815),(.335,-.535,1.765)]), [.055,.082,.088,.070,.040,.006], K, e, flat=.62)
            tube("Koma2"+sd, g([(.03,-.30,2.235),(.20,-.46,2.215),(.37,-.50,2.09),(.475,-.42,1.94),(.500,-.36,1.80),(.470,-.37,1.72)]), [.070,.095,.095,.075,.045,.008], K, e, flat=.62)
            tube("Koma3"+sd, g([(.02,-.43,2.17),(.075,-.565,2.13),(.165,-.615,2.03),(.225,-.60,1.93),(.215,-.585,1.875)]), [.030,.046,.044,.028,.004], K, e, flat=.62)
            s.attach("head", tube("Smp"+sd, [(k*.05,-.05,0),(k*.30,-.08,-.03),(k*.50,-.04,-.20),(k*.535,.02,-.40),(k*.50,.05,-.50)], [.10,.13,.12,.075,.015], K, flat=.7), (0,0,2.24)); s.attach("head", tube("Blk"+sd, [(k*.04,.05,0),(k*.24,.30,-.05),(k*.36,.45,-.24),(k*.34,.48,-.46),(k*.28,.44,-.60)], [.12,.17,.17,.12,.03], K, flat=.75), (0,0,2.22))
        # --- kacamata cengdem
        E = empty("CengdemInduk"); s.attach("head", E, (0,0,0)); C = s.kaca = empty("Cengdem", parent=E); f = mat("CengdemHitam", (.006,.006,.008), .08, coat=1.); ls = mat("LensaCengdem", (.012,.010,.020), .05, coat=1., spec=.8)
        for k in (1,-1): box("Cg_l", (.255,.022,.088), (k*.158,-.560,1.592), ls, C, rot=(R(4),0,R(k*12)), bev=.010, seg=3); box("Cg_a", (.272,.030,.020), (k*.158,-.562,1.638), f, C, rot=(R(4),0,R(k*12)), bev=.008, seg=3); box("Cg_g", (.022,.50,.022), (k*.415,-.285,1.632), f, C, rot=(0,0,R(k*17)), bev=.007)
        box("Cg_j", (.080,.026,.018), (0,-.590,1.628), f, C, bev=.007)
        # --- rantai perak
        sl = mat("RantaiPerak", (.78,.79,.82), .14, .96); J = s.rantai = empty("Rantai"); s.attach("chest", J, (0,0,1.17)); n = 34
        for i in range(n): a = math.tau*i/n; fr = max(0, -math.sin(a)); tor("Rt", .021, .0062, (.245*math.cos(a), .235*math.sin(a)-.075*fr, .030-.175*fr**1.6), sl, J, rot=(R(90 if i % 2 else 20),0,a+R(90)), scale=(1.25,.85,1))
        # --- telunjuk (sarung tangan KayKit tidak punya jari terpisah)
        s.jari = sph("Telunjuk", .034, (0,0,0), mat("KulitJari", sk, .55), scale=(2.1,.95,.95), seg=20); s.attach("hand.r", s.jari, (-.985,-.055,1.115)); s.jari.hide_render = True
        # --- plester demam di dahi (di balik poni)
        s.plester = box("Plester", (.36,.020,.125), (0,0,0), mat("GelBiru", (.10,.38,.72), .35, coat=.5), bev=.009, seg=3); s.attach("head", s.plester, (.055,-.520,1.905), (R(-20),0,R(2))); pc = card("PlesterTeks", .33, .115, (0,-.0115,0), te("PlesterTex", "plester.png", .4), s.plester, rot=(R(90),0,0)); s.plester2 = pc; s.fever(False)
        # --- sandal Swallow di kedua kaki
        for sd, k in (("l",1),("r",-1)): o = rp.build_sandal_jepit_3d("SwallowKaki"+sd, .98); s.attach("foot."+sd, o, (k*.17,.055-.05,.012), (0,0,0)); setattr(s, "sandal_"+sd, o)
        s.set(0,0); s.dz(-.028); s.hp = None
        if hp: s.hp = hp_karet()
    def dz(s, z, slide=0.): s.kaca.location = (0,-.012*(z/-.028),z*1.); s.kaca.rotation_euler = (0,0,0)
    def fever(s, on): s.plester.hide_render = s.plester2.hide_render = not on
    def angin(s, t, k=1., buka=0.):
        """poni bergoyang halus; buka>0 = tersibak ke samping"""
        for sd, q in (("L",1),("R",-1)): b0 = s._pr.setdefault(sd, s.poni[sd].rotation_euler.copy()) if hasattr(s, "_pr") else setattr(s, "_pr", {sd: s.poni[sd].rotation_euler.copy()}) or s._pr[sd]; m = b0.to_matrix() @ Euler((R(k*1.6*math.sin(t*2.1+q)), R(q*(k*1.4*math.sin(t*1.7+.6*q))-q*24*buka), 0)).to_matrix(); s.poni[sd].rotation_euler = m.to_euler()
    def aux(s): return [s.poni["L"], s.poni["R"], s.kaca]
def hp_karet():
    e = empty("HPKaret"); box("Hk1", (.092,.016,.182), (0,0,0), mat("HpKentang", (.03,.03,.034), .35, coat=.3), e, bev=.012, seg=4); card("Hk2", .080, .164, (0,-.0086,0), te("LayarRetak", "layar_retak.png", .15, 1.0), e, rot=(R(90),0,0)); y = mat("KaretKuning", (.95,.62,.04), .45)
    for z in (-.046,.050): [box("Hk3", d, l, y, e, bev=.0028) for d, l in (((.104,.0055,.0085),(0,-.0125,z)),((.104,.0055,.0085),(0,.0125,z)),((.0055,.026,.0085),(.0505,0,z)),((.0055,.026,.0085),(-.0505,0,z)))]
    return e
def dedi():
    c = Master("Dedi", "Protagonist_A"); c.tint = (1,1,1); c.sk = c.skin(); c.bibir(); c.lids = rp.attach_eyelids(c.arm, "head", "Dedi"); mt = c.lids["L"]["lid"].data.materials[0]
    for n in mt.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED': [mt.node_tree.links.remove(l) for l in list(n.inputs["Base Color"].links)]; n.inputs["Base Color"].default_value = (*[x*.92 for x in c.sk], 1)
    c.eyes(1.); return c
def ember(name="Ember"): e = empty(name); m = mat("EmberMerah", (.62,.05,.04), .35, coat=.4); cone(name+"1", .125, .165, .26, (0,0,0), m, e); cyl(name+"2", .150, .01, (0,0,.126), mat("EmberDalam", (.22,.015,.012), .6), e); tor(name+"3", .165, .010, (0,0,.13), m, e); tor(name+"4", .150, .006, (0,0,.13), mat("Krom", (.72,.74,.76), .18, 1.), e, rot=(R(78),0,0)); return e
# ============================ PROPERTI MIMPI ============================
class TelpTanah:
    """gagang merah klasik + kabel spiral, muncul dari retakan aspal basah; tinggi 0 (terkubur) .. 1 (berdiri)"""
    def __init__(s, p):
        s.p = V(p); r = mat("TelpMerah", (.62,.012,.010), .16, coat=1.); k = mat("KabelMerah", (.40,.012,.012), .38, coat=.3); s.e = empty("TelpTanah", p); G = s.g = empty("Gagang", (0,0,.72), s.e)
        tube("Gg1", [(0,.030,-.155),(0,-.022,-.075),(0,-.038,0),(0,-.022,.075),(0,.030,.155)], [.030,.034,.030,.034,.030], r, G, flat=.75)
        for z, a in ((.150,1),(-.150,-1)): cyl("Gg2", .062, .052, (0,.046,z), r, G, rot=(R(90-14*a),0,0), v=36); cyl("Gg3", .052, .012, (0,.076,z+.006*a), mat("Hitam", (.018,.018,.022), .45), G, rot=(R(90-14*a),0,0), v=30); [sph("Gg4", .005, (.024*math.cos(q),.083,z+.024*math.sin(q)), mat("Krom", (.72,.74,.76), .18, 1.), G, seg=8) for q in (0,1.26,2.51,3.77,5.03)]
        N = 340; P = []
        for i in range(N): u = i/(N-1); a = u*math.tau*21; c = V((.060*math.sin(u*3.4)*(1-u),.02*math.sin(u*5)*(1-u),-.60+u*1.135)); P.append(c+V((math.cos(a)*.030,math.sin(a)*.030,0)))
        cu = bpy.data.curves.new("Spiral", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .0068; cu.bevel_resolution = 3; sp = cu.splines.new('POLY'); sp.points.add(N-1); [setattr(sp.points[i], "co", (*q, 1)) for i, q in enumerate(P)]; cu.materials.append(k); link(bpy.data.objects.new("Spiral", cu), s.e)
        s.rt = empty("Retakan", (p[0],p[1],.004)); rn = random.Random(5); vs = [(0,0,0)]; n = 22
        for i in range(n): a = math.tau*i/n; q = (.24 if i % 2 else .105)*rn.uniform(.75,1.25); vs.append((math.cos(a)*q*1.25,math.sin(a)*q,0))
        me = bpy.data.meshes.new("Rt"); me.from_pydata(vs, [], [(0,i,i % n+1) for i in range(1,n+1)]); o = link(bpy.data.objects.new("Rt", me), s.rt); me.materials.append(mat("LubangTanah", (.012,.009,.008), .9))
        asp = pbr("AspalBongkah", "asphalt_02", 1/.8); s.bong = [box("Bk", (rn.uniform(.07,.12),rn.uniform(.05,.09),.035), (math.cos(a)*.16,math.sin(a)*.12,.018), asp, s.rt, rot=(R(rn.uniform(-28,28)),R(rn.uniform(-28,28)),a), bev=.008) for a in [math.tau*i/9+.2 for i in range(9)]]
    def pose(s, u, t=0, ring=0., yaw=0, nod=0., lift=0.):
        s.e.location = s.p+V((0,0,-.98*(1-u)+lift)); s.e.rotation_euler = (R(nod+2.*math.sin(t*2.3)),R(2.5*math.sin(t*1.9)),R(yaw)); s.g.rotation_euler = (R(-6),R(8+ring*9*math.sin(t*2*math.pi*11)),0); s.g.location = (ring*.006*math.sin(t*2*math.pi*13),0,.72); k = max(.001, min(1., u*1.6)); s.rt.scale = (k,k,1 if u > .01 else .001); s.rt.location.z = .004 if u > .005 else -.08
    def objs(s): return [s.e, s.g, s.rt]
class Sepeda:
    """sepeda jengki; heading sudut hd; sarung membungkus badan; awan hujan pribadi 1 m"""
    def __init__(s, p, hd):
        s.p = V(p); s.hd = hd; e = s.e = empty("Sepeda", p); e.rotation_euler = (0,0,R(hd)); b = mat("RangkaBiru", (.03,.16,.34), .22, .2, coat=.8); k = mat("Karet", (.022,.022,.024), .82); c = mat("Krom", (.72,.74,.76), .18, 1.); j = mat("JokCoklat", (.16,.07,.035), .6); s.stang = empty("Stang", (.50,0,.93), e)
        for x in (-.50,.56): w = empty("RodaSpd", (x,0,.335), e); tor("Sp1", .315, .024, (0,0,0), k, w, rot=(R(90),0,0)); tor("Sp2", .290, .010, (0,0,0), c, w, rot=(R(90),0,0)); cyl("Sp3", .030, .09, (0,0,0), c, w, rot=(R(90),0,0), v=16); [cyl("Sp4", .0028, .57, (0,0,0), c, w, rot=(0,R(i*180/7),0), v=6) for i in range(7)]; o = tor("Sp5", .355, .022, (x,0,.335), b, e, rot=(R(90),0,0), scale=(1,1,1.6)); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > .06], context='VERTS') if False else None; bm.free(); o.scale = (1,1,1.4)
        pipa = lambda n, a, z, r=.018: tube(n, [a, tuple((V(a)+V(z))/2), z], [r]*3, b, e); pipa("R1", (-.12,0,.78), (.42,0,.80)); pipa("R2", (-.06,0,.33), (.43,0,.72)); pipa("R3", (-.14,0,.88), (-.04,0,.31)); pipa("R4", (-.50,0,.335), (-.04,0,.31), .013); pipa("R5", (-.50,0,.335), (-.12,0,.78), .012); pipa("R6", (.40,0,.88), (.56,0,.335), .017)
        cyl("Pd1", .075, .012, (-.04,-.045,.31), c, e, rot=(R(90),0,0), v=30); [box("Pd2", (.09,.06,.022), (-.04+dx,dy,.31+dz), k, e, bev=.005) for dx, dy, dz in ((.13,-.11,-.07),(-.13,.11,.07))]; sph("Jok", .1, (-.17,0,.91), j, e, scale=(1.35,.85,.42)); G = s.stang; tube("St1", [(-.10,-.31,-.01),(.02,-.24,.045),(.02,-.08,.05),(.02,.08,.05),(.02,.24,.045),(-.10,.31,-.01)], [.013]*6, c, G); [cyl("St2", .020, .12, (-.115,y,-.018), k, G, rot=(0,R(78),0), v=14) for y in (-.31,.31)]; cyl("St3", .015, .16, (0,0,-.03), c, G); sph("St4", .055, (.095,0,-.02), mat("LampuSpd", (.95,.90,.72), .15, coat=1., em=.6), G, scale=(.6,1,1)); sph("Bel", .030, (.0,-.15,.075), c, G, scale=(1,1,.7)); box("Boncengan", (.34,.13,.014), (-.50,0,.715), c, e, bev=.004); tube("Standar", [(-.10,.02,.30),(-.14,.10,.15),(-.16,.19,.01)], [.011]*3, c, e)
        # sarung: kain membungkus rangka seperti orang meriang
        n, m_ = 44, 18; vs, fs, uv = [], [], []; rn = random.Random(2)
        for i in range(n+1):
            u = i/n; x = -.34+u*.80; top = .955+.05*math.sin(u*math.pi)+.10*math.exp(-((u-.93)/.10)**2)
            for q in range(m_+1): v = (q/m_-.5)*2; a = v*math.pi*.5; sp_ = .135+.05*math.sin(u*math.pi); hem = .36+.035*math.sin(u*31)+.025*math.sin(u*17+2*v); z = top-(top-hem)*abs(v)**1.55; y = math.copysign(sp_*min(1, abs(v)*1.9)**.7, v)+.028*math.sin(u*24+v*2)*abs(v)**1.3; vs.append((x+.012*math.sin(q*1.7),y,z)); uv.append((u*1.1,q/m_*1.7))
        for i in range(n): fs += [(i*(m_+1)+q, (i+1)*(m_+1)+q, (i+1)*(m_+1)+q+1, i*(m_+1)+q+1) for q in range(m_)]
        me = bpy.data.meshes.new("SarungSepeda"); me.from_pydata(vs, [], fs); l = me.uv_layers.new(name="UVMap"); [setattr(l.data[lp.index], "uv", uv[lp.vertex_index]) for lp in me.loops]; s.sar = link(bpy.data.objects.new("SarungSepeda", me), e); me.materials.append(te("KainSarungKotak", "sarung.png", .92)); [setattr(p_, "use_smooth", True) for p_ in me.polygons]; md = s.sar.modifiers.new("tebal", 'SOLIDIFY'); md.thickness = .014
        # awan pribadi 1 m + hujannya sendiri
        A = s.aw = empty("AwanPribadi", (p[0],p[1],1.98)); cm = bpy.data.materials.get("AwanMendung") or mat("AwanMendung", (.30,.31,.40), 1., em=.0); b_ = cm.node_tree.nodes["Principled BSDF"]; b_.inputs["Subsurface Weight"].default_value = .6; b_.inputs["Subsurface Radius"].default_value = (.3,.3,.35)
        for x, y, z, r in ((0,0,0,.25),(.24,.03,-.03,.20),(-.25,-.02,-.02,.21),(.12,-.13,.05,.19),(-.11,-.12,.07,.20),(.05,.12,.09,.21),(.39,0,-.07,.125),(-.40,.02,-.07,.13),(-.02,-.05,.18,.17)): sph("Aw", r, (x,y,z), cm, A, seg=28)
        [sph("AwMt", .024, (k_*.085,-.315,.045), mat("Hitam", (.018,.018,.022), .45), A, scale=(1,.5,1.25), seg=14) for k_ in (-1,1)]; tube("AwMlt", [(-.045,-.318,-.035),(0,-.325,-.018),(.045,-.318,-.035)], [.007]*3, mat("Hitam", (0,0,0)), A)
        vs, fs = [], []
        for i in range(230):
            x, y, z, h = rn.uniform(-.42,.42), rn.uniform(-.24,.24), rn.uniform(0,1.8), rn.uniform(.07,.17)
            for zz in (z, z+1.8): q = len(vs); vs += [(x-.0022,y,zz),(x+.0022,y,zz),(x+.0022,y+.01,zz+h),(x-.0022,y+.01,zz+h)]; fs.append((q,q+1,q+2,q+3))
        me = bpy.data.meshes.new("HujanPribadi"); me.from_pydata(vs, [], fs); s.hj = link(bpy.data.objects.new("HujanPribadi", me)); me.materials.append(mat("TetesHujan", (.66,.80,1.), .2, em=1.1)); s.hj.visible_shadow = False; s.hj.rotation_euler = (0,0,R(hd))
        # hujan dipotong di bawah awan dan di atas tanah lewat bidang pemotong bahan (posisi dunia)
        nt = me.materials[0].node_tree; g = nt.nodes.new("ShaderNodeNewGeometry"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["Position"], sx.inputs[0]); lt = nt.nodes.new("ShaderNodeMath"); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 1.95; nt.links.new(sx.outputs[2], lt.inputs[0]); ml = nt.nodes.new("ShaderNodeMath"); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = .62; nt.links.new(lt.outputs[0], ml.inputs[0]); nt.links.new(ml.outputs[0], nt.nodes["Principled BSDF"].inputs["Alpha"]); me.materials[0].surface_render_method = 'DITHERED'
        s.cip = [sph("Ciprat", .012, (0,0,-1), mat("TetesHujan", (0,0,0)), seg=8) for _ in range(12)]
    def pose(s, f, t, gigil=1., sarung=True, awan=1., sungkem=0., hujan=True):
        a = .014*gigil; s.e.location = s.p+V((a*math.sin(t*2*math.pi*9.3),a*.5*math.sin(t*2*math.pi*11.1+1),0)); s.e.rotation_euler = (R(-4+1.6*gigil*math.sin(t*2*math.pi*8.7)),0,R(s.hd)); s.stang.rotation_euler = (0,0,R(6*gigil*math.sin(t*2*math.pi*7.9)))
        for o in [s.sar]: o.hide_render = not sarung
        on = awan > .01; k = max(.001, awan); s.aw.scale = (k,k,k*(1-.25*sungkem)); s.aw.location = s.p+V((.03*math.sin(t*1.3),-.05-.18*sungkem,2.02+.03*math.sin(t*2.)-.22*sungkem)); s.aw.rotation_euler = (R(58*sungkem),0,R(3*math.sin(t*1.1))); 
        for o in s.aw.children: o.hide_render = not on
        s.hj.hide_render = not (hujan and awan > .55); s.hj.location = s.p+V((0,-.04,-((f*.21) % 1.8)))
        for i, c in enumerate(s.cip): r = random.Random(i*77+f//3); c.hide_render = s.hj.hide_render; c.location = s.p+V((r.uniform(-.5,.5),r.uniform(-.3,.3),.01+.03*(f % 3)))
    def objs(s): return [s.e, s.stang, s.aw, s.hj, s.sar]+s.cip+list(s.aw.children)
class Kipas:
    def __init__(s, p, deg=0):
        s.p = V(p); s.deg = deg; w = mat("KipasKrem", (.80,.74,.60), .32, coat=.6); c = mat("Krom", (.72,.74,.76), .18, 1.); h = mat("Hitam", (.018,.018,.022), .45); e = s.e = empty("Kipas", p); e.rotation_euler = (0,0,R(deg)); cyl("Kp1", .21, .045, (0,0,.025), w, e, v=48); cyl("Kp2", .020, 1.02, (0,.02,.52), c, e); s.kep = empty("KepalaKipas", (0,0,1.10), e); K = s.kep; sph("Kp3", .095, (0,.09,0), w, K, scale=(1,1.35,1)); s.bil = empty("Baling", (0,-.045,0), K)
        for i in range(3): a = math.tau*i/3; o = box("Bl", (.115,.012,.185), (math.sin(a)*.130,0,math.cos(a)*.130), mat("BalingToska", (.05,.50,.52), .22, coat=.8), s.bil, rot=(R(0),a,0), bev=.035, seg=4); o.rotation_euler = (0,a,R(16))
        sph("Kp4", .052, (0,-.055,0), w, K, scale=(1,.55,1)); [tor("Kp5", r, .0075 if r > .25 else .004, (0,y,0), c, K, rot=(R(90),0,0)) for r, y in ((.270,-.045),(.262,-.085),(.200,-.112),(.130,-.128),(.070,-.134),(.262,-.005))]; [tube("Kw", [(0,-.134,0),(math.sin(a)*.14,-.126,math.cos(a)*.14),(math.sin(a)*.262,-.085,math.cos(a)*.262)], [.0028]*3, c, K, seg=6) for a in [math.tau*i/20 for i in range(20)]]
        f = mat("CengdemHitam", (.006,.006,.008), .08, coat=1.); [box("Kk1", (.150,.016,.062), (k*.092,-.158,.060), f, K, rot=(0,0,R(k*8)), bev=.012, seg=3) for k in (-1,1)]; box("Kk2", (.05,.014,.012), (0,-.163,.078), f, K, bev=.004); r = mat("PitaSenyum", (.90,.12,.24), .4, coat=.4)
        tube("Senyum", [(-.105,-.150,-.055),(-.060,-.160,-.100),(0,-.164,-.116),(.060,-.160,-.100),(.105,-.150,-.055)], [.007,.012,.013,.012,.007], r, K, flat=.6); s.pita = [empty("Pita", (k*.265,-.05,.0), K) for k in (-1,1)]; [tube("Pt", [(0,0,0),(k*.10,-.05,.03),(k*.19,-.02,-.02),(k*.30,-.06,.03)], [.012,.016,.016,.006], r, q, flat=.25) for k, q in zip((-1,1), s.pita)]
    def pose(s, t, nod=0., sway=1.): s.kep.rotation_euler = (R(-4+nod),R(2.5*sway*math.sin(t*1.5)),R(16*sway*math.sin(t*1.05))); s.bil.rotation_euler = (0,t*math.tau*2.7,0); s.e.location = s.p+V((0,0,.010*abs(math.sin(t*1.5)))); [setattr(q, "rotation_euler", (R(14*math.sin(t*5+i)),R(10*math.sin(t*6.2+i)),0)) for i, q in enumerate(s.pita)]
    def objs(s): return [s.e, s.kep, s.bil]+s.pita
class Galon:
    def __init__(s):
        m = mat("GalonCyan", (.10,.50,.86), .06, coat=1.); b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Alpha"].default_value = .55; m.surface_render_method = 'DITHERED'; e = s.e = empty("Galon19L"); s.r = .165; cyl("Ga1", .150, .42, (0,0,0), m, e, v=48); [tor("Ga2", .150, .016, (0,0,z), m, e) for z in (-.20,-.10,0,.10,.20)]; cone("Ga3", .150, .050, .09, (0,0,.255), m, e, v=48); cyl("Ga4", .046, .07, (0,0,.330), m, e, v=30); cyl("Ga5", .050, .035, (0,0,.372), mat("TutupGalon", (.88,.90,.94), .4), e, v=30); box("Ga6", (.001,.17,.13), (.166,0,0), mat("LabelGalon", (.92,.95,1.), .5), e, bev=0)
    def pose(s, x, y, ang, yaw=0, hop=0.): s.e.location = (x,y,s.r+hop); s.e.rotation_euler = Euler((R(90),0,0)).to_matrix().to_4x4().to_euler(); s.e.rotation_euler = (Matrix.Rotation(R(yaw),4,'Z') @ Matrix.Rotation(ang,4,'Y') @ Matrix.Rotation(R(90),4,'X')).to_euler()
class Kelopak:
    def __init__(s, c, n=34, seed=3, span=(1.5,1.3,1.7)):
        rn = random.Random(seed); s.c = V(c); s.it = []; ms = [mat(f"Kelopak{i}", q, .55) for i, q in enumerate(((.95,.42,.55),(.98,.70,.76),(.98,.62,.22)))]
        for i in range(n): o = sph("Klp", .028, (0,0,0), ms[i % 3], scale=(1,.62,.10), seg=12); o.visible_shadow = False; s.it.append((o, rn.uniform(0,1), rn.uniform(-.5,.5)*span[1], rn.uniform(.2,1)*span[2], rn.uniform(.10,.19), rn.uniform(0,6), span[0]))
    def pose(s, t):
        for o, u, y, z, v, p, w in s.it: q = (u+t*v) % 1; o.location = s.c+V(((q-.5)*2*w,y+.10*math.sin(t*1.4+p),z+.14*math.sin(t*1.9+p)-.35*q)); o.rotation_euler = (t*2.1+p,t*1.6+p*2,p); k = min(1, q*8, (1-q)*8); o.scale = (k,.62*k,.10*max(.05, k))
    def objs(s): return [x[0] for x in s.it]
# ============================ PANGGUNG ============================
def kosan(mode="mendung"):
    """halaman kosan sehabis hujan: aspal basah memantul, deretan kamar, jemuran, plang, dipan"""
    S = Set(); wet = mode != "aura2"; asp = pbr("AspalKos", "asphalt_02", 1/2.0, wet_puddles=True, puddle_threshold=.50, tint=(.62,.58,.72)); wl = pbr("TembokKos", "painted_plaster_wall", 1/1.7, tint=(.60,.72,.62)); wl2 = pbr("TembokKos2", "painted_plaster_wall", 1/1.7, tint=(.30,.36,.34)); wd = wood("KayuPos", (.58,.40,.26), 1.2); wdk = wood("KayuTua", (.36,.22,.15), 1.1); blk = mat("Hitam", (.018,.018,.022), .45); wh = mat("LisPutih", (.74,.72,.66), .6); con = pbr("SemenKos", "concrete_floor_worn_001", 1/1.6, tint=(.70,.68,.70))
    box("Aspal", (16,13,.05), (0,-.4,-.027), asp, bev=0, world_uv=True); y = 3.7; box("Teras", (13,1.1,.16), (0,y-.45,.08), con, bev=.02, world_uv=True); box("Dinding", (13,.2,2.0), (0,y+.2,2.1), wl, bev=0, world_uv=True); box("DindingB", (13,.21,1.0), (0,y+.2,.60), wl2, bev=0, world_uv=True); box("Atap", (13.4,1.9,.10), (0,y-.45,3.12), mat("GentengMerah", (.26,.09,.06), .8), rot=(R(12),0,0), bev=.02); box("Lisplang", (13.4,.05,.18), (0,y-1.42,2.88), wh, bev=.01)
    S.jdl = mat("JendelaHangat", (1.,.62,.28), .5, em=2.6)
    for i, x in enumerate((-4.3,-1.65,1.0,3.65)):
        box("Pintu", (.86,.07,1.95), (x,y+.09,1.13), mat(f"Pintu{i%2}", ((.04,.17,.19),(.22,.08,.05))[i%2], .5), bev=.01); sph("Gagang", .03, (x+.32,y+.03,1.10), mat("Krom", (.72,.74,.76), .18, 1.), seg=12); box("Kusen", (1.02,.05,.08), (x,y+.08,2.15), wh, bev=.008); box("Jend", (.80,.04,.80), (x+1.15,y+.10,1.55), S.jdl if i in (0,2,3) else mat("JendelaMati", (.03,.05,.08), .1, coat=1.), bev=0); [box("Tr", (.022,.05,.80), (x+1.15+k*.2,y+.07,1.55), blk, bev=.004) for k in (-1,0,1)]; [box("JK", d, (x+1.15,y+.08,z), wh, bev=.006) for d, z in (((.92,.05,.06),1.98),((.92,.09,.06),1.12))]; [box("Nomor", (.16,.02,.16), (x,y+.04,1.86), wh, bev=.01)]
    [box("Tiang", (.13,.13,2.75), (x,y-1.28,1.52), wh, bev=.012) for x in (-5.6,-2.85,-.05,2.5,5.2)]
    # jemuran + kaus warna, motor tetangga berselimut, pot, plang, lampu, tiang listrik
    tube("Tali", [(-5.0,2.35,2.18),(-2.9,2.30,2.02),(-.9,2.35,2.16)], [.006]*3, wh, seg=6); [box(f"Jemur{i}", (.40 if i % 2 else .52,.018,.50 if i % 2 else .62), (-4.55+.62*i,2.325,1.78-.05*math.sin(i*.9)), mat(f"Kaus{i%5}", ((.55,.10,.12),(.80,.78,.70),(.08,.22,.42),(.75,.46,.10),(.16,.34,.20))[i%5], .95), rot=(R(3*math.sin(i)),0,R(2*math.cos(i*2))), bev=.008) for i in range(6)]
    pl = empty("Plang", (3.05,2.05,0)); [cyl("PlT", .025, 1.75, (x,0,.87), mat("Baja", (.20,.24,.25), .42, .7), pl) for x in (-.42,.42)]; box("PlB", (1.12,.04,.72), (0,.015,1.42), blk, pl, bev=.01); card("PlK", 1.08, .68, (0,-.008,1.42), te("PlangKos", "plang.png", .7), pl, rot=(R(90),0,0)); pl.rotation_euler = (0,0,R(-10))
    [pem.import_photoreal_model("potted_plant_02", (x,2.95,.0), r, k) for x, r, k in ((-2.35,20,.85),(.55,140,.95),(4.55,60,.9))]; [pem.import_photoreal_model("grass_medium_01", (x,yy,0), r, .8) for x, yy, r in ((-4.2,1.2,0),(4.4,.6,90))]
    TL = empty("TiangListrik", (-3.6,1.5,0)); cyl("Tl1", .06, 5.2, (0,0,2.6), con, TL); cyl("Tl2", .02, .9, (.42,0,4.3), blk, TL, rot=(0,R(80),0)); cone("Tl3", .17, .05, .14, (.85,0,4.33), blk, TL); S.boh = sph("Tl4", .07, (.85,0,4.25), mat("BohlamJalan", (1.,.62,.24), .4, em=30.), TL)
    # dipan (Z .45) menghadap kamera
    D = S.dipan = empty("Dipan", (0,0,0)); [box("Dp1", (1.75,.110,.035), (0,-.33+.118*i,.432), wd, D, bev=.006) for i in range(7)]; [box("Dp2", (.07,.07,.42), (sx*.80,sy*.33,.21), wdk, D, bev=.008) for sx in (-1,1) for sy in (-1,1)]; box("Dp3", (1.75,.04,.09), (0,-.385,.385), wdk, D, bev=.006); [box("Dp4", (.06,.06,1.0), (x,.44,.50), wdk, D, bev=.006) for x in (-.82,0,.82)]; [box("Dp5", (1.75,.03,.09), (0,.42,z), wd, D, bev=.006) for z in (.66,.82,.96)]
    K = kelvin; S.bg = sky("kiara_1_dawn", .75, 1.25); nt = bpy.context.scene.world.node_tree; h = next(n for n in nt.nodes if n.type == 'HUE_SAT'); h.inputs["Hue"].default_value = .47
    S.L = {"matahari": light('AREA', "SenjaOranye", (4.6,2.4,2.7), (1.,.46,.18), 620, 1.6, (0,0,.9)), "ungu": light('AREA', "LangitUngu", (-3.6,-2.2,3.6), (.52,.36,1.), 190, 3.0, (0,.2,.8)), "muka": light('AREA', "MukaHangat", (-.7,-2.9,2.1), (1.,.80,.66), 70, 1.5, (.1,0,1.0)), "rim": light('AREA', "RimUngu", (-2.2,2.4,2.8), (.70,.34,1.), 170, 1.2, (.1,.1,1.0)), "teras": light('AREA', "LampuTeras", (.3,2.5,2.65), K(2900), 60, 1.4, (.3,2.9,0)), "jalan": light('SPOT', "LampuJalan", (-2.75,1.5,4.2), (1.,.62,.28), 420, .12, (-.6,.2,0), spot_size=R(78), spot_blend=.7)}
    S.debu = c12.build_atmospheric_particles("DebuSenja", 90, (-3,-2.2,.2), (3.2,2.4,3.0), (1.,.72,.40), 2.4, (.003,.007), 11); return S
def emas(S):
    """Sh03: senja keemasan ala iklan parfum"""
    k = S.L; k["matahari"].data.energy = 1500; k["matahari"].data.color = (1.,.60,.22); k["ungu"].data.energy = 45; k["muka"].data.energy = 110; k["muka"].data.color = (1.,.72,.42); k["rim"].data.color = (1.,.55,.25); k["rim"].data.energy = 320; S.bg.inputs[1].default_value = .9
def aura(S):
    """Sh06-07: godray volumetrik ungu-emas dari belakang"""
    k = S.L; k["matahari"].data.energy = 900; k["matahari"].data.color = (1.,.56,.14); k["ungu"].data.energy = 260; k["rim"].data.energy = 520; k["rim"].data.color = (.66,.22,1.); k["muka"].data.energy = 80; S.bg.inputs[1].default_value = .42; S.sinar = []
    for i, (x, y, rx, ry, c, s, r) in enumerate(((-1.5,2.5,16,-14,(.62,.24,1.),.34,1.25),(-.2,2.7,20,-4,(1.,.66,.20),.40,1.35),(1.2,2.6,18,8,(.62,.24,1.),.34,1.25),(2.5,2.4,15,17,(1.,.66,.20),.36,1.3),(.5,2.9,24,2,(.85,.40,1.),.24,1.7))): S.sinar.append(c12.build_volumetric_light_cone(f"Godray{i}", .16, r, 4.9, c, s, location=(x,y,4.7), rotation=(R(-rx),R(ry),0)))
    S.emasdebu = c12.build_atmospheric_particles("DebuEmas", 220, (-2.2,-1.8,.1), (3.4,2.4,2.8), (1.,.70,.22), 7., (.004,.011), 23)
# pose dasar: slouch duduk di dipan, satu kaki naik
def slouch(A, t, v=0., lihat=(-1.15,-2.1,.95), w=.55):
    A.seat(.02,-.02,8,.085); A.clip("Sit_Chair_Idle", t/3.2); A.tilt("chest", -9+.8*math.sin(t*1.5), -5, 0); A.dirb("upperleg.r", (-.62,-.70,.36)); A.dirb("lowerleg.r", (.40,-.52,-.72)); A.dirb("foot.r", (.05,-1,-.10)); A.dirb("upperleg.l", (.22,-1,.04)); A.dirb("lowerleg.l", (.05,-.28,-1)); A.dirb("foot.l", (.10,-1,-.02)); A.look(lihat, w, dz=0, roll=-5+1.2*math.sin(t*1.1)-2.2*v); A.angin(t); A.mouth(v)
CAM1 = dict(pos_start=(-1.05,-2.55,1.02), lateral_offset=(.32,.08,.04), target=(.07,-.10,.80), lens=34)
def awal(A, S, TT, t, v=0.):
    """keadaan bersama Sh01 <-> Sh08 (sambungan loop): t kontinu melewati potongan"""
    slouch(A, t, v); A.eyes(.52); A.dz(-.028); A.hand("l", A.W @ V((.52,-.02,.50)), (.4,-.8,0), (0,0,1), w=.75)
BIKE, HD, FAN, TLP = (1.45,.95,0), -38, (-1.85,1.65,0), (.47,-.74,0)
def hpkan(A):
    """HP karet gelang melekat di tangan kanan (tulang hand.r)"""
    A.attach("hand.r", A.hp, (-1.00,-.045,1.115), (R(78),0,R(6)))
def diam(sp, kp, f, t):
    sp.pose(f, t, 0, sarung=False, awan=0); kp.pose(t)
def tangan_hp(A, t, u=0., tgt=None):
    """tangan kanan santai di lutut memutar HP; u -> menempelkan HP ke gagang telepon tanah"""
    c0 = A.W @ V((-.40,-.52,.80))+V((.012*math.sin(t*3.1),0,.012*math.sin(t*2.3))); c = c0.lerp(V(tgt), u) if tgt else c0; d = V((.45,-.80,.25)).lerp(V((.75,-.55,.10)), u); A.hand("r", c, d, V((-.35,-.25,.9)).lerp(V((-.2,-.5,.8)), u), w=.95)
