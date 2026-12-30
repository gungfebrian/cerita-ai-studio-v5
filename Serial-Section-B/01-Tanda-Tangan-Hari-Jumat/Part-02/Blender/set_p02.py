"""Panggung Part 2: E-mini (makam hujan) | C1 (ruang makan) | C2 (notaris) | D (bengkel) + Pak Hendra + properti."""
import sys; from pathlib import Path
P1 = Path(__file__).resolve().parents[2]/"Part-01/Blender"; sys.path[:0] = [str(P1), str(Path(__file__).resolve().parent)]
from sb01_set import *; from sb01_set import _dress, _collar, _face, _m
DAY, SKY, NEON, WARM = kelvin(5400), kelvin(7000), kelvin(5000), kelvin(3300)
def sky(hdri, strength, sat=1., cam=None):
    """langit HDRI; cam = warna yang dilihat kamera (kabut polos) agar latar rapi"""
    sc = bpy.context.scene; w = bpy.data.worlds.new("Langit"); sc.world = w; w.use_nodes = True; nt = w.node_tree; N, K = nt.nodes, nt.links; bg = N["Background"]; e = N.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(str(ROOT/"Studio/Assets-Photoreal/HDRI"/f"{hdri}_2k.hdr"), check_existing=True); h = N.new("ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = sat; K.new(e.outputs[0], h.inputs["Color"]); K.new(h.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    if cam: b2 = N.new("ShaderNodeBackground"); b2.inputs[0].default_value = (*cam, 1); b2.inputs[1].default_value = 1; lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMixShader"); K.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); K.new(bg.outputs[0], mx.inputs[1]); K.new(b2.outputs[0], mx.inputs[2]); K.new(mx.outputs[0], N["World Output"].inputs[0])
    return bg
def drizzle(x0, x1, y0, y1, n=380, w=.0013, em=.25, seed=4):
    rn = random.Random(seed); vs, fs = [], []
    for i in range(n):
        x, y, z, l = rn.uniform(x0,x1), rn.uniform(y0,y1), rn.uniform(0,5), rn.uniform(.10,.26)
        for zz in (z, z+5): q = len(vs); vs += [(x-w,y,zz),(x+w,y,zz),(x+w,y+.015,zz+l),(x-w,y+.015,zz+l)]; fs.append((q,q+1,q+2,q+3))
    me = bpy.data.meshes.new("Gerimis"); me.from_pydata(vs, [], fs); o = link(bpy.data.objects.new("Gerimis", me)); me.materials.append(mat("GarisGerimis", (.62,.68,.76), .3, em=em)); o.visible_shadow = False; o["n"] = seed; return o
def fall(o, f): o.location.z = -((f*.34+o["n"]*1.7) % 5)
def leg4(n, dx, dy, h, m, e, t=.05): [box(n, (t,t,h), (sx*dx,sy*dy,h/2), m, e, bev=.006) for sx in (-1,1) for sy in (-1,1)]
def kursi(n, xy, deg):
    e = empty(n, (*xy,0)); e.rotation_euler = (0,0,R(deg)); w = wood("KayuTua", (.36,.22,.15), 1.1); box(n+"1", (.46,.46,.04), (0,0,.42), w, e, bev=.014, seg=3); [box(n+"2", (.045,.045,.42), (x,y,.21), w, e, bev=.006) for x in (-.19,.19) for y in (-.19,.19)]; [box(n+"3", (.045,.04,.52), (x,.205,.68), w, e, rot=(R(-5),0,0), bev=.006) for x in (-.19,.19)]; [box(n+"4", (.40,.022,.07), (0,.215+.012*i,.66+.13*i), w, e, rot=(R(-5),0,0), bev=.006) for i in range(3)]; return e
def bubur(loc, name="Bubur"):
    """bubur ayam: mangkuk ayam jago polos, bubur, suwiran, daun bawang, cakwe, kerupuk, sendok"""
    e = empty(name, loc); c = mat("MangkukPutih", (.78,.77,.72), .22, coat=.7); cone(name+"1", .055, .115, .075, (0,0,.042), c, e); tor(name+"2", .112, .008, (0,0,.080), mat("LisMangkuk", (.55,.05,.04), .3, coat=.6), e); cyl(name+"3", .106, .006, (0,0,.074), mat("BuburNasi", (.80,.74,.60), .38, coat=.3), e, v=40); rn = random.Random(3)
    for i in range(16): a, r = rn.uniform(0,6.28), rn.uniform(.0,.075); box(name+"4", (.030,.008,.007), (r*math.cos(a),r*math.sin(a),.081), mat("Suwir", (.62,.36,.15), .6), e, rot=(0,0,rn.uniform(0,3)), bev=.002)
    for i in range(20): a, r = rn.uniform(0,6.28), rn.uniform(.0,.085); cyl(name+"5", .0045, .004, (r*math.cos(a),r*math.sin(a),.082), mat("DaunBawang", (.10,.40,.07), .5), e, v=8)
    for i in range(6): cyl(name+"6", .013, .016, (-.045+.018*i,.052-.006*i,.086), mat("Cakwe", (.62,.33,.10), .7), e, rot=(R(80),R(i*31),0), v=10)
    for i in range(3): cyl(name+"7", .040, .005, (.055-.03*i,.03-.045*i,.098+.004*i), mat("Kerupuk", (.90,.70,.42), .7), e, rot=(R(24+9*i),R(20-12*i),0), v=16)
    cyl(name+"8", .005, .17, (.095,-.055,.115), mat("Krom", (.72,.74,.76), .18, 1.), e, rot=(R(28),R(58),0), v=10); return e
def hp_chat(name="HPBagas"):
    """ponsel Bagas; layar chat0..4 bergantian lewat hide_render"""
    e = empty(name); box(name+"1", (.110,.013,.212), (0,0,0), mat("HpHitam", (.012,.012,.015), .2, coat=.8), e, bev=.007, seg=4); e2 = []
    for i in range(5): e2.append(card(f"{name}L{i}", .098, .187, (0,-.0072-.0002*i,0), imgmat(f"Chat{i}", f"chat{i}.png", .25, 1.15), e, rot=(R(90),0,0)))
    return e, e2
_hpn = []
def pegang_hp(c, H, tp=0.):
    """ponsel di samping lutut, tangan kiri memegang dari BELAKANG supaya layar tidak tertutup"""
    p = V((.505,.70,.565)); c.hand("l", p+V((-.13,.050,.06+tp)), (.10,-.95,.20), (-1,0,.1)); print("[HP] sisa jangkauan", round(c.miss,3)) if _hpn.append(1) is None and len(_hpn) == 1 else 0; H.location = p+V((0,0,tp*.25)); H.rotation_euler = (R(-6),0,R(96))
def layar(L, k):
    for i, o in enumerate(L): o.hide_render = i != k
_cc0 = {}
def cc0(model, loc, rz=0., k=1.):
    """muat cc0/*.blend (hasil bake_cc0.py) sekali saja; berikutnya salinan yang berbagi mesh (hemat RAM: batas render_guard 2.560 MiB)"""
    if model not in _cc0:
        f = Path(__file__).resolve().parent/"cc0"/f"{model}.blend"
        with bpy.data.libraries.load(str(f), link=False) as (a_, b_): b_.objects = list(a_.objects)
        O = sorted(b_.objects, key=lambda o: not o.name.startswith("CC0_")); [bpy.context.scene.collection.objects.link(o) for o in O]; _cc0[model] = O; r = O[0]; r.location = loc; r.rotation_euler = (0,0,R(rz)); r.scale = (k,)*3; return r
    O = _cc0[model]; M = {o: o.copy() for o in O}
    for o, n in M.items(): bpy.context.scene.collection.objects.link(n); n.parent = M.get(o.parent)
    r = M[O[0]]; r.location = loc; r.rotation_euler = (0,0,R(rz)); r.scale = (k,)*3; return r
# ---------------------------- SET E-mini
def makam(ox=0.):
    S = Set(); g = pbr("Rumput", "forrest_ground_01", 1/1.6, tint=(.52,.58,.56), rough_mul=.55); mud = pbr("TanahMakam", "brown_mud_leaves_01", 1/1.1, tint=(.60,.55,.52), rough_mul=.45); box("TanahM", (26,26,.06), (ox,6,-.03), g, bev=0, world_uv=True)
    me = sph("Gundukan", 1., (ox+.45,1.62,-.02), mud, scale=(.52,1.05,.20), seg=40); w = wood("KayuNisan", (.42,.28,.19), 1.4); N = S.nisan = empty("NisanWiryo", (ox+.50,1.0,0)); box("Ns1", (.74,.07,.98), (0,0,.49), w, N, bev=.03, seg=4); box("Ns2", (.84,.10,.07), (0,0,1.0), w, N, bev=.02, seg=3); card("Ns3", .66, .513, (0,-.037,.66), imgmat("Nisan", "nisan.png", .7), N, rot=(R(90),0,0))
    rn = random.Random(5)
    for i in range(150): a, r = rn.uniform(0,6.28), rn.uniform(0,1)**.6; x, y = .50*r*math.cos(a), 1.0*r*math.sin(a); sph("Kelopak", .024, (ox+.45+x,1.62+y,.185*math.sqrt(max(0,1-r*r))+.012), mat(f"Kelopak{i%3}", [(.62,.03,.05),(.86,.82,.76),(.80,.30,.36)][i%3], .6), scale=(1,.7,.22), seg=8)
    for i in range(40): sph("Kelopak", .022, (ox+rn.uniform(-.7,.9),rn.uniform(.35,2.6),.012), mat(f"Kelopak{i%3}", (0,0,0)), scale=(1,.7,.2), seg=8)
    for x, y, h in ((-1.7,3.2,.60),(1.6,3.6,.66),(-.7,5.4,.6),(2.7,5.8,.62),(-3.0,6.0,.6)): b = box("NisanLain", (.46,.07,h), (ox+x,y,h/2), mat("BatuNisan", (.30,.32,.32), .8), bev=.03, seg=3)
    for x, y, r_, s in ((-2.6,7.5,20,2.1),(2.2,8.2,140,2.4),(.2,10.5,80,2.7),(-4.6,9.6,200,2.6),(4.8,10.4,10,2.5)):
        try: cc0("tree_small_02_ringan", (ox+x,y,0), r_, s)
        except Exception as ex: print("dilewati pohon", ex)
    for i, y in enumerate((4.6,7.0,9.4)):   # lapis kabut
        m = bpy.data.materials.new(f"Kabut{i}"); m.use_nodes = True; n, k = m.node_tree.nodes, m.node_tree.links; n.clear(); em = n.new("ShaderNodeEmission"); em.inputs[0].default_value = (.36,.40,.43,1); em.inputs[1].default_value = .55; tr = n.new("ShaderNodeBsdfTransparent"); mx = n.new("ShaderNodeMixShader"); mx.inputs[0].default_value = .30+.10*i; k.new(tr.outputs[0], mx.inputs[1]); k.new(em.outputs[0], mx.inputs[2]); o = n.new("ShaderNodeOutputMaterial"); k.new(mx.outputs[0], o.inputs[0]); m.surface_render_method = 'BLENDED'; c = card(f"KabutL{i}", 26, 8, (ox,y,3.6), m, rot=(R(90),0,0)); c.visible_shadow = False
    S.key = light('AREA', "MendungAtas", (ox-1.6,-1.2,3.6), SKY, 95, 2.6, (ox-.1,.0,1.0)); S.fill = light('AREA', "MendungDepan", (ox+1.6,1.6,2.6), SKY, 40, 2.2, (ox-.2,-.3,1.3)); S.hujan = [drizzle(ox-1.6, ox+1.6, -.9, 3.2, 300), drizzle(ox-.8, ox+.8, -1.7, -1.1, 26, w=.0010, em=.12, seed=7)]; return S
def airmata(c):
    m = mat("AirMata", (.75,.86,.95), .04, coat=1.); 
    for sx in (-1, 1): [c.attach("head", sph("Tetes", .02, (0,0,0), m, scale=s, seg=12), p) for p, s in (((sx*.205,-.452,1.50),(.55,.35,1.35)), ((sx*.215,-.446,1.415),(.42,.30,1.0)))]
# ---------------------------- SET C1
def ruang_makan():
    S = Set(); wall = pbr("TembokKrem", "painted_plaster_wall", 1/1.8, tint=(.96,.90,.76)); low = pbr("TembokKremB", "painted_plaster_wall", 1/1.8, tint=(.52,.66,.62)); fl = pbr("LantaiC1", "concrete_floor_worn_001", 1/1.5, tint=(.80,.70,.62), rough_mul=.7); wd = wood("KayuMeja", (.66,.43,.27), 1.1); wdk = wood("KayuTua", (.36,.22,.15), 1.1); wht = mat("Putih", (.86,.85,.80), .7); chrome = mat("Krom", (.72,.74,.76), .18, 1.)
    box("Lantai", (4.6,5.4,.06), (.2,0,-.03), fl, bev=0, world_uv=True); [box("Nat", (.008,5.4,.002), (-2.1+.45*i,0,.001), mat("Nat", (.20,.17,.15), .9), bev=0) for i in range(11)]; [box("Nat", (4.6,.008,.002), (.2,-2.7+.45*i,.001), mat("Nat", (0,0,0)), bev=0) for i in range(13)]; box("Plafon", (4.6,5.4,.06), (.2,0,2.95), mat("Plafon", (.62,.60,.55), .95), bev=0)
    def W(n, d, l):
        z0, z1 = l[2]-d[2]/2, l[2]+d[2]/2
        for a, b, m in ((z0, min(z1, 1.0), low), (max(z0, 1.0), z1, wall)):
            if b > a+.01: box(n, (d[0], d[1], b-a), (l[0], l[1], (a+b)/2), m, bev=0, world_uv=True)
    W("Utara", (4.6,.1,2.95), (.2,2.7,1.475)); W("Selatan", (4.6,.1,2.95), (.2,-2.7,1.475)); W("Timur", (.1,5.4,2.95), (2.5,0,1.475)); W("BaratA", (.1,1.7,2.95), (-2.0,-1.85,1.475)); W("BaratB", (.1,1.5,2.95), (-2.0,1.95,1.475)); W("BaratC", (.1,2.2,.95), (-2.0,.1,.475)); W("BaratD", (.1,2.2,.5), (-2.0,.1,2.70))
    for y in (-1.0,-.27,.47,1.2): box("KusenC1", (.08,.05,1.5), (-1.98,y,1.70), wd, bev=.006)
    for z in (.95,1.95,2.45): box("KusenC1", (.08,2.2,.05), (-1.98,.1,z), wd, bev=.006)
    gd = mat("Gorden", (.86,.62,.36), .9)
    for y0 in (-1.12, 1.30): [cyl("Gorden", .035, 1.55, (-1.86,y0+.055*i,1.66), gd, v=12) for i in range(-3,4)]
    M = S.meja = empty("MejaMakan", (0,0,0)); box("Mm1", (1.24,1.36,.04), (0,0,.72), wd, M, bev=.012, seg=3); leg4("Mm2", .55, .44, .70, wdk, M, .055); [box("Mm3", (1.06,.022,.07), (0,y,.66), wdk, M, bev=.004) for y in (-.62,.62)]
    S.kD = kursi("KursiD", (0,-1.40), 180); S.kB = kursi("KursiB", (0,1.40), 0)
    t = empty("ToplesKerupuk", (.46,.10,.74)); cyl("Tp1", .085, .19, (0,0,.095), glass("KacaBening"), t, v=36); [cyl("Tp2", .055, .006, (.012*math.sin(i*2.1),.012*math.cos(i*1.7),.02+.021*i), mat("Kerupuk", (.90,.70,.42), .7), t, rot=(R(9*math.sin(i)),R(8*math.cos(i*2)),0), v=14) for i in range(8)]; cyl("Tp3", .088, .03, (0,0,.205), mat("TutupToples", (.70,.06,.04), .35, coat=.5), t, v=36)
    # dinding: foto almarhum + jam + rak piring + kulkas kecil
    box("BgFoto", (.52,.03,.66), (.62,2.63,1.92), wdk, bev=.012); card("FotoAyah", .43, .55, (.62,2.612,1.92), imgmat("FotoAyah", "foto.png", .6), rot=(R(90),0,0)); J = empty("JamC1", (-.55,2.63,2.15)); cyl("Jc1", .19, .04, (0,0,0), mat("HijauJam", (.06,.24,.20), .4), J, rot=(R(90),0,0), v=40); cyl("Jc2", .165, .045, (0,-.003,0), wht, J, rot=(R(90),0,0), v=40); box("Jc3", (.012,.01,.09), (-.03,-.03,.03), mat("Hitam", (.018,.018,.022), .45), J, rot=(0,R(-45),0), bev=0); box("Jc4", (.009,.01,.13), (.0,-.032,.06), _m["Hitam"], J, bev=0)
    K = empty("LemariDapur", (1.55,2.40,0)); box("Ld", (1.5,.48,.86), (0,0,.43), mat("LemariToska", (.12,.34,.32), .5, coat=.3), K, bev=.012); box("LdT", (1.56,.54,.04), (0,-.01,.88), wd, K, bev=.01); [box("LdP", (.44,.02,.66), (x,-.245,.43), mat("PintuToska", (.16,.42,.38), .45, coat=.3), K, bev=.01) for x in (-.49,0,.49)]; [sph("LdG", .016, (x+.15,-.265,.52), chrome, K, seg=10) for x in (-.49,0,.49)]
    cyl("Termos", .075, .34, (1.10,2.34,1.07), mat("TermosMerah", (.62,.08,.05), .3, coat=.6), v=30); cyl("TermosT", .05, .07, (1.10,2.34,1.27), wht, v=24); [cyl("PiringT", .11, .012, (1.62,2.36,.915+.014*i), wht, v=30) for i in range(6)]; box("Rice", (.30,.28,.24), (2.02,2.36,1.02), wht, bev=.07, seg=5); potted(-1.45, 2.2)
    box("RakKecil", (.9,.22,.03), (2.38,.1,1.75), wd, rot=(0,0,R(90)), bev=.006); [cyl("Botol", .034, .17, (2.38,-.25+.12*i,1.85), mat(f"Botol{i%3}", [(.16,.06,.02),(.60,.36,.08),(.08,.22,.08)][i%3], .2, coat=.8), v=18) for i in range(6)]
    cup((.30,-.40,.742), "KopiDamar"); cup((-.34,.40,.742), "KopiBagas")
    S.L = {"sun": light('AREA', "MatahariPagi", (-3.6,-.9,3.3), kelvin(4700), 420, .55, (.05,.15,.9)), "langit": light('AREA', "LangitJendela", (-1.82,.1,1.75), SKY, 34, 1.6, (.6,.0,1.2)), "isi": light('AREA', "PantulC1", (1.9,-.9,2.3), DAY, 26, 1.8, (0,0,1.2)), "atas": light('AREA', "PantulC1b", (.3,.2,2.86), DAY, 20, 2.4, (.3,.2,0))}
    S.debu = c12.build_atmospheric_particles("DebuPagi", 50, (-1.6,-1.2,.8), (.9,1.2,2.4), (1.,.88,.66), .5, (.0014,.0032)); S.debu.visible_shadow = False; return S
# ---------------------------- SET C2
def map_tutup(name, tex, loc, col, tebal, rz=0):
    e = empty(name, loc); e.rotation_euler = (0,0,R(rz)); m = mat("Kulit"+name, col, .5, coat=.25); box(name+"a", (.33,.45,.007), (0,0,.004), m, e, bev=.003); box(name+"b", (.33,.45,.007), (0,0,tebal), m, e, bev=.003); box(name+"c", (.012,.45,tebal), (-.162,0,tebal/2+.002), m, e, bev=.004); n = max(2, int(tebal/.007)); [box(name+"d", (.295,.42,.0045), (.006+.003*((i*7) % 3-1),.002*((i*5) % 3-1),.010+(tebal-.014)*i/max(1, n-1)), mat("KertasTerang", (.93,.92,.88), .75), e, bev=0) for i in range(n)]; card(name+"L", .275, .128, (0,.075,tebal+.0045), imgmat("Lb"+name, tex, .6), e); return e
def notaris():
    S = Set(); wd = wood("KayuGelap", (.40,.23,.14), 1.0); wdk = wood("KayuTua", (.36,.22,.15), 1.1); pan = wood("PanelKayu", (.50,.31,.20), .8); wall = pbr("TembokNot", "painted_plaster_wall", 1/1.8, tint=(.66,.74,.70)); fl = pbr("LantaiC2", "concrete_floor_worn_001", 1/1.6, tint=(.52,.42,.36), rough_mul=.5); br = mat("Kuningan", (.80,.56,.20), .22, 1.); wht = mat("Putih", (.86,.85,.80), .7)
    box("Lantai", (5,5.6,.06), (0,0,-.03), fl, bev=0, world_uv=True); box("Plafon", (5,5.6,.06), (0,0,3.0), mat("Plafon", (.62,.60,.55), .95), bev=0); box("Utara", (5,.1,3), (0,2.15,1.5), wall, bev=0, world_uv=True); box("Selatan", (5,.1,3), (0,-2.75,1.5), wall, bev=0, world_uv=True); box("Barat", (.1,5.6,3), (-2.45,0,1.5), wall, bev=0, world_uv=True); box("Timur", (.1,5.6,3), (2.45,0,1.5), wall, bev=0, world_uv=True)
    [box("Lambris", (.60,.03,1.05), (-2.1+.62*i,-2.685,.55), pan, bev=.012) for i in range(8)]
    M = empty("MejaNotaris"); box("Mn1", (1.80,.92,.05), (0,0,.715), wd, M, bev=.014, seg=3); [box("Mn2", (.42,.80,.68), (x,0,.34), wdk, M, bev=.01) for x in (-.66,.66)]; box("Mn3", (1.0,.03,.50), (0,.30,.44), wdk, M); card("AlasMeja", .92, .60, (0,-.10,.7415), mat("KulitHijau", (.035,.10,.075), .55, coat=.2), M)
    S.kD = kursi("KursiD", (0,-1.17), 180)
    for y0, rz in ((1.95, 0), (-2.55, 180)):   # rak buku hukum utara & selatan
        if rz: x_ = (-1.55, 1.55); w_ = 1.15
        else: x_ = (0,); w_ = 4.4
        for x0 in x_:
            [box("RakN", (w_,.30,.035), (x0,y0,z), wdk, bev=.004) for z in (.12,.58,1.04,1.50,1.96,2.42)]; [box("RakNv", (.04,.30,2.35), (x0+s*w_/2,y0,1.25), wdk, bev=.004) for s in (-1,1)]
            for i, z in enumerate((.14,.60,1.06,1.52,1.98)): binders((x0-w_/2+.09,y0,z) if not rz else (x0+w_/2-.09,y0,z), int((w_-.12)/.105), .105, .36, 0 if not rz else 180, i+int(20+x0*3), dy=1)
    b = S.biru = map_tutup("MapBiru", "map_biru.png", (-.22,-.10,.742), (.05,.16,.42), .020, 3); r = S.merah = map_tutup("MapMerah", "map_merah.png", (.22,-.10,.742), (.42,.085,.045), .062, -3)
    rumah = S.rumah = empty("MiniaturRumah", (.62,.14,.742)); box("Rm1", (.17,.13,.09), (0,0,.047), mat("DindingMini", (.80,.72,.56), .6), rumah, bev=.004); [box("Rm2", (.20,.095,.008), (0,s*.036,.118), mat("GentingMini", (.52,.14,.07), .6), rumah, rot=(R(s*-36),0,0), bev=.002) for s in (-1,1)]; box("Rm3", (.034,.004,.055), (0,-.066,.031), wdk, rumah, bev=0); [box("Rm4", (.030,.004,.028), (x,-.066,.055), mat("KacaMini", (.18,.36,.50), .1, coat=1.), rumah, bev=0) for x in (-.052,.052)]
    mb = S.mobil = empty("MiniaturMobil", (.62,-.14,.742)); mb.rotation_euler = (0,0,R(-24)); c = mat("CatMini", (.02,.02,.025), .12, .3, coat=1.); box("Mo1", (.19,.078,.036), (0,0,.034), c, mb, bev=.012, seg=4); box("Mo2", (.10,.068,.034), (-.008,0,.066), mat("KacaMini", (0,0,0)), mb, bev=.012, seg=4); [cyl("Mo3", .017, .014, (x,y,.017), mat("Hitam", (.018,.018,.022), .45), mb, rot=(R(90),0,0), v=16) for x in (-.058,.058) for y in (-.036,.036)]
    s = empty("Stempel", (-.62,.16,.742)); cyl("St1", .032, .022, (0,0,.011), mat("Hitam"), s); cyl("St2", .012, .05, (0,0,.045), wdk, s); sph("St3", .024, (0,0,.078), wdk, s); n = empty("PapanNama", (-.60,-.18,.742)); box("Pn1", (.05,.012,.03), (0,0,0), br, n)
    LG = empty("LampuBankir", (-.62,.30,.742)); cyl("Lb1", .07, .018, (0,0,.009), br, LG); cyl("Lb2", .008, .30, (0,0,.16), br, LG); cyl("Lb3", .055, .26, (0,-.02,.32), mat("KacaHijau", (.02,.22,.12), .15, em=.10, coat=1.), LG, rot=(0,R(90),0), v=30); S.L = {"meja": light('AREA', "CahayaBankir", (-.58,.24,1.02), WARM, 7, .22, (-.1,-.15,.74)), "jendela": light('AREA', "JendelaSiang", (-2.2,-.2,2.2), DAY, 85, 1.5, (.0,-.4,1.1)), "isi": light('AREA', "IsiC2", (1.9,1.0,2.4), kelvin(4600), 38, 1.6, (0,-.5,1.2)), "rim": light('AREA', "RimC2", (1.3,-2.2,2.5), kelvin(6800), 26, 1.0, (0,-.9,1.6))}
    sky("canary_wharf", .10); return S
def notaris_orang():
    c = Char("Notaris", "Protagonist_A.glb", drop=("Backpack","Glasses"), head="Protagonist_B.glb"); c.hair((.10,.10,.11), brow=.8, tint=(.80,.68,.58)); _dress(c, (.06,.07,.10), (.04,.04,.05), .64); _collar(c, (.72,.72,.70)); return c
# ---------------------------- SET D
def roda(n, loc, rot=(0,0,0)): e = empty(n, loc); e.rotation_euler = rot; k = mat("Karet", (.022,.022,.024), .82); tor(n+"1", .26, .085, (0,0,0), k, e); tor(n+"2", .20, .05, (0,0,0), k, e); cyl(n+"3", .16, .07, (0,0,0), mat("Velg", (.28,.29,.30), .4, .8), e, v=30); return e
def kunci(n, loc, rot=(0,0,0), L=.26, parent=None): e = empty(n, loc, parent); e.rotation_euler = rot; c = mat("BajaKunci", (.50,.52,.54), .28, 1.); box(n+"1", (.026,L,.010), (0,0,0), c, e, bev=.004); tor(n+"2", .026, .008, (0,-L/2-.018,0), c, e); [box(n+"3", (.012,.045,.011), (sx*.018,L/2+.018,0), c, e, rot=(0,0,R(-sx*14)), bev=.003) for sx in (-1,1)]; return e
def bengkel():
    S = Set(); fl = pbr("LantaiOli", "concrete_floor_worn_001", 1/1.7, wet_puddles=True, puddle_threshold=.56, tint=(.46,.45,.46)); seng = pbr("Seng", "rust_coarse_01", 1/1.5, tint=(.50,.60,.62), rough_mul=.9); wd = wood("KayuBengkel", (.50,.34,.22), 1.2); bj = mat("BajaMeja", (.18,.21,.22), .45, .8); red = mat("KotakMerah", (.52,.035,.025), .32, .3, coat=.5); blk = mat("Hitam", (.018,.018,.022), .45); chrome = mat("Krom", (.72,.74,.76), .18, 1.)
    box("Lantai", (5.2,9,.06), (0,-1.2,-.03), fl, bev=0, world_uv=True); box("Atap", (5.2,5.2,.05), (0,-.4,2.95), seng, bev=0, world_uv=True)
    def gel(n, a, b, y=None, x=None, z0=0, z1=2.95):   # dinding seng bergelombang
        k = int(abs(b-a)/.09)
        for i in range(k): u = a+(b-a)*(i+.5)/k; cyl(n, .052, z1-z0, (u,y,(z0+z1)/2) if y is not None else (x,u,(z0+z1)/2), seng, v=10)
    gel("SengU", -2.4, 2.4, y=1.62); gel("SengB", -2.9, 1.6, x=-2.3); gel("SengT", -2.9, 1.6, x=2.3); [box("Tiang", (.10,.10,2.95), (x,y,1.47), wd, bev=.01) for x in (-2.2,2.2) for y in (1.5,-.7,-2.85)]; box("BalokPintu", (4.6,.14,.22), (0,-2.85,2.75), wd, bev=.01)
    M = empty("MejaBesi", (0,1.05,0)); box("Mb1", (2.3,.62,.05), (0,0,.795), bj, M, bev=.008); leg4("Mb2", 1.08, .26, .77, bj, M, .06); box("Mb3", (2.1,.5,.03), (0,0,.25), wd, M); box("Ragum1", (.16,.24,.10), (-.92,-.06,.87), mat("RagumBiru", (.04,.13,.26), .4, .5), M, bev=.015); box("Ragum2", (.14,.04,.10), (-.92,-.22,.94), bj, M, bev=.006); cyl("Ragum3", .010, .22, (-.92,-.29,.87), chrome, M, rot=(0,R(90),0))
    T = S.kotak = empty("KotakKunci", (.02,.98,.822)); box("Kt1", (.46,.24,.015), (0,0,.008), red, T, bev=.003); [box("Kt2", (.46,.012,.15), (0,s*.114,.085), red, T, bev=.003) for s in (-1,1)]; [box("Kt3", (.012,.24,.15), (s*.224,0,.085), red, T, bev=.003) for s in (-1,1)]; box("Kt4", (.46,.24,.03), (0,.20,.22), red, T, rot=(R(62),0,0), bev=.008); [kunci(f"KnK{i}", (-.14+.07*i,0,.10+.012*(i % 2)), (R(8),R(20*i),R(78+7*i)), .22, T) for i in range(5)]
    [cyl("Oli", .055, .20, (.62+.13*i,1.16,.92), mat(f"KalengOli{i}", [(.70,.42,.05),(.05,.20,.34),(.55,.06,.04)][i], .35, .4, coat=.5), v=26) for i in range(3)]; box("Lap", (.26,.18,.02), (-.52,.90,.835), mat("LapOli", (.36,.13,.09), .95), rot=(0,0,R(18)), bev=.008)
    P = empty("PapanAlat", (0,1.53,1.62)); box("Pa1", (2.1,.03,.86), (0,0,0), wood("KayuPapan", (.58,.42,.28), 1.0), P, bev=.006); [kunci(f"Pk{i}", (-.88+.17*i,-.035,.10), (R(90),0,0), .16+.026*i, P) for i in range(8)]; [(cyl("Ob1", .016, .10, (.52+.12*i,-.04,.12), mat(f"Obeng{i%2}", [(.80,.36,.04),(.60,.05,.04)][i%2], .35), P, v=14), cyl("Ob2", .006, .15, (.52+.12*i,-.04,0), chrome, P, v=8)) for i in range(4)]; card("PlangBengkel", 1.15, .314, (.30,1.545,2.36), imgmat("PlangBengkel", "bengkel.png", .7), rot=(R(90),0,0))
    for i in range(4): roda(f"Ban{i}", (-1.72,.95,.10+.19*i)); 
    roda("BanS", (1.86,.72,.36), (0,R(76),R(10))); d = empty("Drum", (1.72,-.35,0)); cyl("Dr1", .29, .86, (0,0,.43), mat("DrumBiru", (.05,.17,.27), .45, .6), d, v=44); [tor("Dr2", .292, .014, (0,0,z), _m["DrumBiru"], d) for z in (.28,.58,.85)]
    E = empty("MesinDiesel", (-1.60,-.55,0)); box("Ms1", (.62,.42,.50), (0,0,.42), mat("BesiMesin", (.16,.20,.17), .5, .7), E, bev=.03, seg=3); [cyl("Ms2", .055, .16, (-.21+.14*i,0,.74), _m["BesiMesin"], E) for i in range(4)]; cyl("Ms3", .17, .05, (.34,0,.42), blk, E, rot=(0,R(90),0), v=36); box("Ms4", (.80,.55,.16), (0,0,.08), wd, E)
    [ (cyl("Tb", .020, 1.15, (x,.05,2.70), mat("TabungNeon", (.90,1.,.95), .4, em=11.), rot=(R(90),0,0), v=16), box("TbK", (.09,1.22,.05), (x,.05,2.755), mat("KapNeon", (.55,.57,.56), .5))) for x in (-.55,)]
    S.L = {"neon": light('AREA', "Neon", (-.55,.05,2.64), NEON, 62, .7, (-.2,.1,0)), "pintu": light('AREA', "JalanOranye", (.5,-3.5,2.2), SODIUM, 60, 1.2, (0,0,1.1)), "isi": light('AREA', "IsiD", (1.9,-1.4,2.2), kelvin(5600), 16, 1.3, (0,.1,1.4)), "sorot": light('SPOT', "SorotMobil", (3.2,-5.0,1.0), kelvin(6200), 0, .12, (-.3,.35,1.6), spot_size=R(38), spot_blend=.5)}
    asp = pbr("AspalBasah", "asphalt_02", 1/2.2, wet_puddles=True, puddle_threshold=.47, tint=(.75,.78,.85)); box("AspalD", (16,8,.04), (0,-6.8,-.07), asp, bev=0, world_uv=True); box("PagarD", (14,.1,1.9), (0,-9.4,.95), pbr("Karat", "rust_coarse_01", 1/2., tint=(.5,.5,.55)), bev=0, world_uv=True); box("TgD", (.09,.09,4.4), (1.9,-7.6,2.2), bj); sph("TgDb", .12, (1.55,-7.55,4.2), mat("Natrium", SODIUM, .4, em=30.)); light('POINT', "JalanD", (1.55,-7.5,4.0), SODIUM, 420, .4)
    S.hujan = [drizzle(-2.6, 2.6, -6.5, -3.0, 420, em=.35)]; world(.20); return S
def _uban(c):
    m = mat("KumisHendra", (.34,.34,.35), .6)
    for k in (-1, 1): c.attach("head", sph(f"KumisH{k}", .1, (0,0,0), m, scale=(.66,.20,.20), seg=16), (k*.052,-.468,1.468), (0,R(k*15),R(k*9)))
def hendra(mouth=True):
    """Pak Hendra (52): wearpack biru pudar, rambut & pelipis beruban, kumis abu, noda oli, lap di bahu"""
    c = Char("Hendra", "Protagonist_A.glb", drop=("Backpack","Glasses"), head="Protagonist_B.glb"); c.hair((.17,.17,.18), brow=.80, temple=(.46,.46,.48), tint=(.72,.56,.46)); _dress(c, (.16,.26,.34), (.15,.245,.32), .50, belt=(.13,.21,.28), rough=.78); _collar(c, (.13,.22,.29)); _face(c, "asep", mouth=mouth); _uban(c); z = mat("Resleting", (.55,.55,.52), .3, .9); c.attach("chest", box("RslH", (.014,.010,.42), (0,0,0), z, bev=.002), (0,-.305,.98), (R(-3),0,0))
    for sx in (-1, 1): c.attach("chest", box(f"SakuH{sx}", (.14,.016,.12), (0,0,0), mat("Hendra_kerah", (0,0,0)), bev=.006), (sx*.165,-.275,1.00), (0,0,R(sx*20)))
    for i, (x, z_) in enumerate(((.05,.80),(-.10,.72),(.13,.70))): c.attach("chest", sph(f"NodaH{i}", .04, (0,0,0), mat("NodaOli", (.03,.032,.034), .5), scale=(1.2,.12,.8), seg=12), (x,-.300,z_))
    c.attach("chest", box("LapH", (.17,.34,.03), (0,0,0), mat("LapOli", (.36,.13,.09), .95), bev=.012, seg=3), (-.21,-.02,1.255), (R(4),R(-12),0)); return c
