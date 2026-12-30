"""SET A (kantor garasi | partisi kaca Y=0 | ruang arsip) + properti + pemeran. Meja 0,74 m; gagang (0.72,-0.04,1.00); jendela hujan."""
from sb01_core import *; from sb01_core import _m, _fin
AMBER, MOON, DESK, CYAN, SODIUM = kelvin(3500), kelvin(7200), kelvin(4600), (.35,.72,1.), (1.,.48,.13)
def glass(name="KacaBening", frosted=False, wet=False):
    if name in _m: return _m[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, K = nt.nodes, nt.links; out = N["Material Output"]; b = N["Principled BSDF"]
    if frosted:   # film buram: tembus cahaya + siluet melunak (refraksi ray-traced)
        N.remove(b); tl = N.new("ShaderNodeBsdfTranslucent"); tl.inputs[0].default_value = (.92,.95,.95,1); t = N.new("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (.85,.9,.92,1); df = N.new("ShaderNodeBsdfDiffuse"); df.inputs[0].default_value = (.35,.40,.42,1); m1 = N.new("ShaderNodeMixShader"); m1.inputs[0].default_value = .14; K.new(tl.outputs[0], m1.inputs[1]); K.new(df.outputs[0], m1.inputs[2]); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = .10; K.new(m1.outputs[0], mx.inputs[1]); K.new(t.outputs[0], mx.inputs[2]); K.new(mx.outputs[0], out.inputs[0]); m.surface_render_method = 'BLENDED'; m.use_transparent_shadow = True; _m[name] = m; return m   # film buram: siluet = bayangan nyata di film
    N.remove(b); t = N.new("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (.90,.95,.96,1); g = N.new("ShaderNodeBsdfAnisotropic"); g.inputs["Roughness"].default_value = .06; fr = N.new("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.35; mx = N.new("ShaderNodeMixShader"); K.new(fr.outputs[0], mx.inputs[0]); K.new(t.outputs[0], mx.inputs[1]); K.new(g.outputs[0], mx.inputs[2]); K.new(mx.outputs[0], out.inputs[0])
    if wet:       # butir air + alur tetes
        tc = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 34; mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1,1,.55); K.new(tc.outputs["Object"], mp.inputs[0]); K.new(mp.outputs[0], vo.inputs["Vector"]); r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .10; r.color_ramp.elements[1].position = .26; r.color_ramp.elements[0].color = (1,1,1,1); r.color_ramp.elements[1].color = (0,0,0,1); K.new(vo.outputs["Distance"], r.inputs[0])
        bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .8; bu.inputs["Distance"].default_value = .02; K.new(r.outputs[0], bu.inputs["Height"]); K.new(bu.outputs[0], g.inputs["Normal"]); K.new(bu.outputs[0], fr.inputs["Normal"]); ad = N.new("ShaderNodeMath"); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = .10; K.new(r.outputs[0], ad.inputs[0]); K.new(fr.outputs[0], ad.inputs[2]); K.new(ad.outputs[0], mx.inputs[0])
    m.surface_render_method = 'BLENDED'; m.use_transparent_shadow = True; _m[name] = m; return m
def world(strength=.05):
    sc = bpy.context.scene; w = bpy.data.worlds.new("Malam"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; e = nt.nodes.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(str(AV/"Assets/HDRI/rogland_moonlit_night_2k.hdr"), check_existing=True); nt.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength; return bg
class Set: pass
def build(rain=True, yard=True, frosted=True):
    S = Set(); S.obj = {}; S.L = {}
    con = pbr("Beton", "concrete_floor_worn_001", 1/1.6, tint=(.62,.60,.58), rough_mul=.62); wall = pbr("Tembok", "painted_plaster_wall", 1/1.8, tint=(.74,.80,.72)); wall2 = pbr("TembokBawah", "painted_plaster_wall", 1/1.8, tint=(.16,.34,.32), rough_mul=.7); ceil = mat("Plafon", (.42,.42,.40), .95)
    fr = mat("KusenAlum", (.10,.105,.11), .38, .75); wd = wood(); wdk = wood("KayuTua", (.36,.22,.15), 1.1); met = mat("Baja", (.20,.24,.25), .42, .7); blk = mat("Hitam", (.018,.018,.022), .45); chrome = mat("Krom", (.72,.74,.76), .18, 1.); wht = mat("Putih", (.86,.85,.80), .7)
    box("Lantai", (4.9,7.6,.06), (0,.5,-.03), con, bev=0, world_uv=True); box("Plafon", (4.9,7.6,.06), (0,.5,3.13), ceil, bev=0)
    def W(n, d, l): 
        """dinding dua warna khas kantor lama: bawah hijau tua, atas krem"""
        z0, z1 = l[2]-d[2]/2, l[2]+d[2]/2
        for k, a, b, m in (("b", z0, min(z1, 1.05), wall2), ("a", max(z0, 1.05), z1, wall)):
            if b > a+.01: box(f"{n}_{k}", (d[0], d[1], b-a), (l[0], l[1], (a+b)/2), m, bev=0, world_uv=True)
    def holed(axis, pos, a0, a1, h0, h1, z0, z1, n):
        for k, (u, v, p, q) in enumerate([(a0, h0, 0, 3.1), (h1, a1, 0, 3.1), (h0, h1, 0, z0), (h0, h1, z1, 3.1)]):
            d = (.12, v-u, q-p) if axis == 'x' else (v-u, .12, q-p); c = (pos, (u+v)/2, (p+q)/2) if axis == 'x' else ((u+v)/2, pos, (p+q)/2); W(f"{n}{k}", d, c)
        hw = (h1-h0)/2; m = (h0+h1)/2; zc = (z0+z1)/2; G = card(n+"_kaca", h1-h0, z1-z0, (pos,m,zc), glass("KacaHujan", wet=True), rot=(R(90),0,R(90)) if axis == 'x' else (R(90),0,0))
        for o, w_, h_ in ((-hw,.05,z1-z0), (0,.035,z1-z0), (hw,.05,z1-z0)): box(n+"_k", (.08,w_,h_), (pos,m+o,zc), fr) if axis == 'x' else box(n+"_k", (w_,.08,h_), (m+o,pos,zc), fr)
        for z in (z0, z1): box(n+"_h", (.10,2*hw+.06,.05), (pos,m,z), fr) if axis == 'x' else box(n+"_h", (2*hw+.06,.10,.05), (m,pos,z), fr)
    holed('x', 2.46, -.02, 4.26, 1.65, 3.15, 1.15, 2.45, "TimurK"); W("TimurA", (.12,3.2,3.1), (2.46,-1.62,1.55)); W("Utara", (4.9,.12,3.1), (0,4.26,1.55)); W("Selatan", (4.9,.12,3.1), (0,-3.26,1.55))
    holed('x', -2.46, -3.2, .0, -2.75, -.95, .95, 2.35, "BaratA"); holed('x', -2.46, .0, 4.26, 1.4, 3.2, 1.0, 2.4, "BaratK")
    # ---- partisi kaca Y=0: panel bawah solid, film buram dgn strip bening bawah, celah bening X -0.28..0.02
    P = S.partisi = []; pn = mat("PanelPartisi", (.22,.25,.25), .6)
    for a, b in ((-2.4,-1.30),(-1.30,-.42),(-.42,.10),(.10,.60),(1.52,2.4)):
        P.append(box("Pb", (b-a,.06,.86), ((a+b)/2,0,.43), pn, bev=.006)); clear = (a == -.42); g = glass()
        if clear or not frosted: P.append(card("KcBening", b-a, 1.34, ((a+b)/2,0,1.53), g, rot=(R(90),0,0)))
        else: P.append(card("KcStrip", b-a, .30, ((a+b)/2,0,1.01), g, rot=(R(90),0,0))); P.append(card("KcFilm", b-a, 1.04, ((a+b)/2,0,1.68), glass("KacaBuram", True), rot=(R(90),0,0)))
    for x in (-2.38,-1.30,-.42,.10,.60,1.54,2.38): P.append(box("Kusen", (.045,.075,2.24), (x,0,1.12), fr))
    for z in (.87, 2.22): P.append(box("Rel", (4.8,.08,.045), (0,0,z), fr)) if z > 1 else [P.append(box("Rel", (b-a,.08,.045), ((a+b)/2,0,z), fr)) for a, b in ((-2.4,.60),(1.54,2.4))]
    W("AtasPartisi", (4.9,.08,.86), (0,0,2.67))
    D = S.door = empty("PintuArsip", (1.50,0,0)); box("Pt1", (.86,.045,.90), (-.43,0,.45), pn, D, bev=.006); [box("Pt2", (.11,.05,1.32), (x,0,1.54), fr, D) for x in (-.80,-.055)]; box("Pt3", (.86,.05,.09), (-.43,0,2.155), fr, D); card("Pt4", .65, 1.26, (-.43,0,1.50), glass("KacaBuram", True) if frosted else glass(), D, rot=(R(90),0,0))
    H = S.handle = empty("Gagang", (-.78,-.03,1.0), D); cyl("G1", .034, .02, (0,.004,0), chrome, H, rot=(R(90),0,0)); cyl("G2", .012, .05, (0,-.022,0), chrome, H, rot=(R(90),0,0)); box("G3", (.17,.022,.028), (.065,-.048,0), chrome, H, bev=.010, seg=3); box("G4", (.06,.012,.20), (0,.006,-.04), met, H)   # sumbu (0.72,-0.03,1.00)
    # ---- kantor
    M = empty("MejaDirektur", (0,2.35,0)); box("Mj1", (1.84,.90,.045), (0,0,.7175), wd, M, bev=.012, seg=3); [box("Mj2", (.42,.78,.69), (x,0,.35), wdk, M) for x in (-.68,.68)]; box("Mj3", (.95,.03,.42), (0,0,.48), wdk, M)
    [box("Mj4", (.34,.012,.17), (x,y,z), wd, M, bev=.006) for x in (-.68,.68) for y in (-.395,.395) for z in (.16,.36,.56)]; [box("Mj5", (.10,.02,.014), (x,y,z), chrome, M, bev=.005) for x in (-.68,.68) for y in (-.41,.41) for z in (.18,.38,.58)]
    printer(S, (.62,2.42,.74)); S.L["amber"] = light('AREA', "LampuGantung", (0,2.2,2.72), AMBER, 55, .45, (0,2.2,0), shape='DISK'); S.L["amberFill"] = light('AREA', "PantulKantor", (0,2.3,.80), AMBER, 14, 1.0, (0,2.3,3)); S.L["siluet"] = light('POINT', "LampuBelakang", (.55,3.85,1.95), AMBER, 0, .10)
    LG = S.lampu = empty("KapLampu", (0,2.2,2.74)); cone("Kap", .30, .06, .22, (0,0,.10), mat("KapHijau", (.035,.12,.09), .3, coat=.6), LG); cyl("Kabel", .008, .40, (0,0,.36), blk, LG); S.bulb = sph("Bohlam", .075, (0,0,.02), mat("BohlamAmber", (1.,.62,.28), .4, em=14.), LG); S.cone = c12.build_volumetric_light_cone("KerucutLampu", .20, 1.15, 1.9, (1.,.62,.30), .10, location=(0,2.2,2.70))
    # lemari + arsip + kalender + jam + rak kunci
    cab = mat("LemariBesi", (.23,.29,.28), .45, .35); [box("Lm", (.62,.5,1.35), (x,3.92,.675), cab, bev=.015) for x in (-1.9,-1.24)]; [box("LmL", (.56,.015,.30), (x,3.665,z), cab, bev=.008) or box("LmG", (.14,.02,.025), (x,3.65,z+.06), chrome) for x in (-1.9,-1.24) for z in (.22,.55,.88,1.19)]
    binders((-2.1,3.92,1.35), 9, .115, .33, 0, 3); card("Kalender", .58, .81, (-.45,4.19,1.78), imgmat("Kalender", "kalender.png", .8), rot=(R(90),0,0)); J = empty("Jam", (.55,4.18,2.25)); cyl("Jm1", .20, .04, (0,0,0), blk, J, rot=(R(90),0,0), v=40); cyl("Jm2", .175, .045, (0,-.003,0), wht, J, rot=(R(90),0,0), v=40); box("Jm3", (.012,.01,.10), (-.028,-.03,.035), blk, J, rot=(0,R(-38),0), bev=0); box("Jm4", (.009,.01,.14), (-.06,-.032,-.03), blk, J, rot=(0,R(-118),0), bev=0)
    box("PintuDpn", (.92,.06,2.15), (1.72,4.19,1.075), wdk, bev=.01); [box("PDk", (.07,.09,2.25), (x,4.18,1.12), wd) for x in (1.22,2.22)]; box("PDa", (1.07,.09,.08), (1.72,4.18,2.24), wd); sph("PDg", .035, (1.34,4.13,1.0), chrome)
    K = empty("RakKunci", (2.38,1.30,1.75)); box("Kn", (.03,.62,.42), (0,0,0), wd, K); [(cyl("Kk", .006, .04, (-.03,y,z), chrome, K, rot=(0,R(90),0)), box("Kt", (.008,.05,.09), (-.045,y,z-.07), mat(f"TagKunci{i%3}", [(.70,.16,.08),(.85,.62,.10),(.10,.32,.5)][i%3], .5), K, bev=.004)) for i, (y, z) in enumerate((y, z) for y in (-.22,-.07,.08,.23) for z in (.10,-.09))]
    chair("KursiD", (-.24,1.34), 180); chair("KursiA", (.16,3.36), 0, True); potted(2.05, 3.75)
    # ---- arsip
    A = empty("MejaArsip", (0,-1.55,0)); box("Ma1", (1.42,.62,.04), (0,0,.72), wd, A, bev=.010, seg=3); [box("Ma2", (.05,.05,.70), (x,y,.35), met, A) for x in (-.66,.66) for y in (-.26,.26)]; box("Ma3", (.36,.55,.50), (.46,0,.45), cab, A); chair("KursiArsip", (0,-2.16), 180)
    for z in (.42,.86,1.30,1.74,2.18): box("RakT", (.40,2.3,.03), (2.18,-1.75,z), met, bev=.004)
    for y in (-.62,-1.75,-2.88): [box("RakTv", (.035,.035,2.4), (x,y,1.2), met, bev=.004) for x in (2.0,2.36)]
    for i, z in enumerate((.435,.875,1.315,1.755)): binders((2.16,-.72,z), 17, .118, .32, 90, i)
    card("PapanArsip", .74, .185, (.2,-3.19,2.35), imgmat("PapanArsip", "arsip.png", .7), rot=(R(90),0,R(180)))
    for z in (.42,.86,1.30,1.74,2.18): box("RakS", (2.2,.38,.03), (-.9,-3.0,z), met, bev=.004)
    for x in (-1.98,.18): [box("RakSv", (.035,.035,2.4), (x,y,1.2), met, bev=.004) for y in (-3.17,-2.83)]
    for i, z in enumerate((.435,.875,1.315,1.755)): binders((-1.90,-2.98,z), 17, .118, .32, 0, i+5)
    FG = S.fgrack = empty("RakDepan", (-.62,-.36,0)); [box("Rf", (.36,.46,.028), (0,0,z), met, FG, bev=.004) for z in (.5,1.0,1.5,2.0)]; [box("Rfv", (.03,.03,2.2), (x,y,1.1), met, FG, bev=.004) for x in (-.17,.17) for y in (-.21,.21)]; S.fgbind = [binders((-.62,-.52,z), 4, .105, .32, 90, i+9, dy=1) for i, z in enumerate((.515,1.015,1.515))]
    lamp(S, (.52,-1.42,.74)); S.L["moon"] = light('AREA', "RimBulan", (-2.25,-1.7,2.0), MOON, 26, 1.1, (.1,-1.7,1.3)); S.L["moon2"] = light('AREA', "RimBulanB", (1.7,-2.7,2.5), MOON, 5, .8, (.2,-1.2,1.4))
    # ---- luar: aspal basah, lampu jalan natrium, truk, hujan
    if yard:
        asp = pbr("AspalBasah", "asphalt_02", 1/2.2, wet_puddles=True, puddle_threshold=.47, tint=(.75,.78,.85)); box("Aspal", (34,30,.04), (0,2,-.10), asp, bev=0, world_uv=True)
        for i, (x, y) in enumerate(((-7.2,-.4),(7.0,3.3))): box("Tg", (.10,.10,4.6), (x,y,2.2), met); box("TgL", (.55,.16,.07), (x+(.3 if x < 0 else -.3),y,4.5), blk); sph("TgB", .13, (x+(.42 if x < 0 else -.42),y,4.42), mat("Natrium", SODIUM, .4, em=30.), scale=(1.4,.8,.5)); S.L[f"jalan{i}"] = light('SPOT', f"Jalan{i}", (x+(.4 if x < 0 else -.4),y,4.35), SODIUM, 900, .3, (x+(1.6 if x < 0 else -1.6),y+.3,0), spot_size=R(125), spot_blend=.6)
        truck((5.6,1.3,0), 90); truck((-6.4,2.9,0), -78); box("Pagar", (.1,22,1.6), (-9.6,1,.7), pbr("Karat", "rust_coarse_01", 1/2., tint=(.5,.5,.55)), bev=0, world_uv=True); box("PagarT", (.1,22,1.6), (9.6,1,.7), _m["Karat"], bev=0, world_uv=True)
    S.rain = []
    if rain:
        rn = random.Random(4); rm = mat("GarisHujan", (.55,.65,.80), .3, em=.22)
        for n, (x0, x1, y0, y1) in enumerate(((-4.3,-2.75,-4,4.5),(2.75,6.6,-.5,5.5))):
            vs, fs = [], []
            for i in range(420):
                x, y, z, l = rn.uniform(x0,x1), rn.uniform(y0,y1), rn.uniform(0,5), rn.uniform(.14,.34); w = .0012
                for zz in (z, z+5): q = len(vs); vs += [(x,y-w,zz),(x,y+w,zz),(x+.02,y+w,zz+l),(x+.02,y-w,zz+l)]; fs.append((q,q+1,q+2,q+3))
            me = bpy.data.meshes.new("Hujan"); me.from_pydata(vs, [], fs); o = link(bpy.data.objects.new(f"Hujan{n}", me)); me.materials.append(rm); o.visible_shadow = False; S.rain.append(o)
    S.bg = world(.16); S.debu = c12.build_atmospheric_particles("Debu", 60, (-1.8,.4,.5), (1.8,3.6,2.5), (1.,.75,.45), .35, (.0015,.0035)); S.debu2 = c12.build_atmospheric_particles("Debu2", 36, (-1.8,-2.9,.5), (1.6,-.3,2.4), (.5,.75,1.), .25, (.0012,.003), seed=7)
    for x in (S.debu, S.debu2): x.visible_shadow = False
    return S
def rainfall(S, f):
    for i, o in enumerate(S.rain): o.location.z = -((f*.36+i*1.7) % 5)
    S.debu.location = (.03*math.sin(f*.011), 0, .05*math.sin(f*.017)); S.debu2.location = (.03*math.sin(f*.013), 0, .04*math.cos(f*.015))
def mode(S, name, k=1.):
    """tata cahaya: office | arsip (lampu meja) | gelap (lampu meja mati, kantor menyala)"""
    on = {"office": (1,0,1), "arsip": (0,1,1), "gelap": (1,0,1)}[name]
    S.L["amber"].data.energy = 55*on[0]*k; S.L["amberFill"].data.energy = 14*on[0]*k; S.L["siluet"].data.energy = 60*(name == "gelap"); S.L["desk"].data.energy = 6*on[1]
def binders(p, n, step, h, rz, seed, dy=-1):
    rn = random.Random(seed); C = [(.05,.10,.17),(.20,.05,.045),(.07,.15,.12),(.13,.13,.14),(.26,.19,.08)]; e = empty("Binder", p); e.rotation_euler = (0,0,R(rz*dy)); 
    for i in range(n):
        if rn.random() < .08: continue
        c = rn.choice(C); hh = h*rn.uniform(.90,1.0); t = R(rn.choice([0,0,0,0,5,-4])); box("Bd", (step*.86,.26,hh), (i*step,0,hh/2+.012), mat(f"Binder{C.index(c)}", c, .62), e, rot=(0,t,0), bev=.008); box("Bl", (step*.52,.006,hh*.34), (i*step,-.132,hh*.66), mat("LabelBinder", (.78,.76,.68), .8), e, rot=(0,t,0), bev=0)
    return e
def chair(n, xy, deg, boss=False):
    e = empty(n, (*xy,0)); e.rotation_euler = (0,0,R(deg)); k = mat("Jok", (.045,.05,.055), .55) if not boss else mat("JokBos", (.10,.045,.025), .38, coat=.3); c = mat("Krom", (0,0,0)); d = -1   # depan kursi = -Y
    box(n+"1", (.56,.52,.09), (0,0,.42), k, e, bev=.04, seg=4); box(n+"2", (.52,.08,.62 if boss else .42), (0,.33,.90 if boss else .82), k, e, rot=(R(-7),0,0), bev=.036, seg=4); box(n+"3", (.06,.03,.45), (0,.32,.58), c, e, rot=(R(-7),0,0)); cyl(n+"4", .03, .30, (0,0,.24), c, e)
    for i in range(5): box(n+"5", (.04,.27,.03), (.12*math.sin(R(72*i)),.12*math.cos(R(72*i)),.08), c, e, rot=(0,0,-R(72*i)), bev=.01); sph(n+"6", .035, (.25*math.sin(R(72*i)),.25*math.cos(R(72*i)),.036), mat("Hitam"), e, seg=12)
def potted(x, y):
    try: pem.import_photoreal_model("potted_plant_02", (x,y,0), 30, 1.7)
    except Exception as e: print("tanaman dilewati", e)
def printer(S, p):
    """Chekhov #1: baki terbuka berisi TEPAT 3 lembar, tersusun kipas agar bisa dihitung"""
    e = S.printer = empty("Printer3Lembar", p); a = mat("PrinterAbu", (.36,.37,.37), .5); b = mat("Hitam"); w = mat("KertasTerang", (.93,.92,.88), .75); box("Pr1", (.50,.38,.20), (0,.03,.12), a, e, bev=.03, seg=4); box("Pr2", (.46,.34,.04), (0,.03,.235), mat("PrinterTutup", (.10,.11,.12), .4), e, bev=.014); box("Pr3", (.38,.05,.055), (0,-.155,.085), b, e, bev=.006); box("Pr4", (.40,.02,.05), (0,-.158,.175), b, e, bev=.004); sph("PrLed", .010, (.17,-.172,.178), mat("LedHijau", (.1,1.,.3), .4, em=6.), e, seg=10)
    T = S.tray = empty("BakiKertas", (0,.21,.27), e); box("PrT", (.40,.014,.36), (0,.05,.13), mat("Baki", (.14,.15,.16), .4), T, rot=(R(-20),0,0), bev=.005)
    S.sheets = [box(f"Lembar{i+1}", (.30,.0035,.40), (-.045+i*.045,.030-i*.013,.165+i*.022), w, T, rot=(R(-20),R(-7+i*7),0), bev=0) for i in range(3)]
def lamp(S, p):
    e = S.desklamp = empty("LampuMeja", p); g = mat("LampuTeal", (.03,.13,.14), .3, coat=.5); c = mat("Krom", (0,0,0)); cyl("Ld1", .095, .025, (0,0,.013), g, e); cyl("Ld2", .010, .36, (0,.03,.19), c, e, rot=(R(-10),0,0)); cyl("Ld3", .010, .26, (-.09,.06,.42), c, e, rot=(0,R(-62),0)); cone("Ld4", .105, .04, .14, (-.21,.06,.45), g, e, rot=(R(8),R(18),0)); S.deskbulb = sph("Ld5", .035, (-.225,.055,.40), mat("BohlamMeja", (1.,.80,.55), .4, em=10.), e, seg=14)
    S.sakelar = V(p)+V((.05,-.06,.03)); sph("Ld6", .018, (.05,-.05,.03), mat("Tombol", (.7,.08,.05), .4), e, seg=12); S.L["desk"] = light('AREA', "LampuMejaArsip", (p[0]-.23,p[1]+.05,p[2]+.375), DESK, 6, .16, (p[0]-.40,p[1]-.22,p[2]))
def laptop(S, loc=(0,-1.40,.742), em=1.5):
    e = S.laptop = empty("LaptopEFaktur", loc); g = mat("LaptopAbu", (.16,.17,.18), .35, .6); box("Lp1", (.60,.36,.018), (0,-.10,.009), g, e, bev=.006); box("Lp2", (.52,.17,.003), (0,-.05,.0195), mat("Hitam"), e, bev=0); box("Lp5", (.15,.09,.002), (0,-.21,.019), mat("Hitam"), e, bev=0); s = empty("LpEngsel", (0,.08,.018), e); s.rotation_euler = (R(-14),0,0)
    box("Lp3", (.62,.014,.41), (0,.008,.205), g, s, bev=.006); card("LayarEFaktur", .592, .37, (0,-.0005,.205), imgmat("LayarEFaktur", "layar.png", .25, em), s, rot=(R(90),0,0)); S.L["layar"] = light('AREA', "CahayaLayar", (loc[0],loc[1]-.02,loc[2]+.26), CYAN, 1.8, .28, (loc[0],loc[1]-.75,loc[2]+.75)); return e
def folder(name, tex, loc, cover=(.36,.05,.045), rz=0, n=3):
    """map terbuka; atas halaman = +Y lokal"""
    e = empty(name, loc); e.rotation_euler = (0,0,R(rz)); box(name+"c", (.36,.48,.008), (0,0,.004), mat("Map"+name, cover, .6), e, bev=.003); [box(f"{name}p{i}", (.30,.42,.0022), (.002*i,.002*i,.0095+.0026*i), mat("KertasTerang", (.93,.92,.88), .75), e, rot=(0,0,R(.6*i-1)), bev=0) for i in range(n)]; e["top"] = card(name+"t", .30, .42, (.004,.004,.0095+.0026*n), imgmat("Hal_"+tex, tex+".png", .75), e).name; return e
def paper(name, tex, w, h, loc, rz=0, em=0): o = card(name, w, h, loc, imgmat("Kt_"+tex, tex+".png", .75, em)); o.rotation_euler = (0,0,R(rz)); return o
def cup(loc, name="CangkirKopi"):
    e = empty(name, loc); c = mat("Keramik", (.62,.60,.54), .25, coat=.6); o = cone(name+"1", .036, .050, .10, (0,0,.056), c, e); cyl(name+"2", .044, .002, (0,0,.094), mat("Kopi", (.03,.012,.006), .12), e); tor(name+"3", .027, .008, (.058,0,.056), c, e, rot=(R(90),0,0)); cyl(name+"4", .085, .010, (0,0,.005), c, e, v=36); return e
def pen(name="Pena"): e = empty(name); cyl(name+"1", .008, .15, (0,0,.085), mat("PenaBiru", (.01,.03,.12), .2, coat=.8), e, v=14); cone(name+"2", .001, .008, .02, (0,0,0), mat("Emas", (.85,.60,.18), .2, 1.), e, v=14); cyl(name+"3", .0092, .02, (0,0,.10), _m["Emas"], e, v=14); return e
def phone():
    e = empty("PonselTanpaFlash"); box("Hp1", (.105,.014,.20), (0,0,0), mat("HpHitam", (.012,.012,.015), .2, coat=.8), e, bev=.006, seg=4); card("Hp2", .095, .182, (0,.0078,0), imgmat("HpLayar", "layar.png", .2, .5), e, rot=(R(90),0,R(180))); [cyl("Hp3", .012, .004, (-.032,-.008,.075-.03*i), mat("LensaHp", (.05,.06,.08), .05, .5), e, rot=(R(90),0,0), v=16) for i in range(2)]; return e
def siluet(n, w, loc):
    """bayangan tokoh di kaca film (tex dari make_siluet.py)"""
    m = bpy.data.materials.new("Siluet_"+n); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; N.clear(); t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(TEX/f"siluet_{n}.png")); t.extension = 'CLIP'; a = N.new("ShaderNodeMath"); a.operation = 'MULTIPLY'; a.inputs[1].default_value = .80; K.new(t.outputs[1], a.inputs[0]); tr = N.new("ShaderNodeBsdfTransparent"); d = N.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (.010,.008,.012,1); x = N.new("ShaderNodeMixShader"); K.new(a.outputs[0], x.inputs[0]); K.new(tr.outputs[0], x.inputs[1]); K.new(d.outputs[0], x.inputs[2]); o = N.new("ShaderNodeOutputMaterial"); K.new(x.outputs[0], o.inputs[0]); m.surface_render_method = 'BLENDED'
    o = card("Siluet_"+n, w, w, loc, m, rot=(R(90),0,0)); o.visible_shadow = False; return o
def truck(p, deg):
    e = empty("Truk", p); e.rotation_euler = (0,0,R(deg)); b = mat("BakTruk", (.50,.49,.44), .5); c = mat("KabinTruk", (.30,.045,.03), .3, coat=.6); k = mat("Hitam"); box("Tk1", (4.0,1.9,2.0), (-.5,0,1.75), b, e, bev=.03); box("Tk2", (1.25,1.8,1.55), (2.25,0,1.35), c, e, bev=.14, seg=4); box("Tk3", (.05,1.45,.55), (2.88,0,1.72), mat("KacaTruk", (.02,.03,.04), .08, coat=1.), e, bev=.01)
    for s in (-1, 1): card("Tk4", 3.2, .70, (-.5,s*.955,1.95), imgmat("TulisanTruk", "truk.png", .6), e, rot=(R(90),0,0 if s < 0 else R(180))); [cyl("Tk5", .42, .24, (x,s*.80,.40), k, e, rot=(R(90),0,0)) for x in (2.1,-1.5)]
# ============================ PEMERAN ============================
def _dress(c, shirt, pants, sleeve=.52, img=None, belt=(.02,.014,.01), shoes=(.025,.02,.018), skin=None, collar=None, rough=.86):
    sk = skin or c.skin()
    for part, o in c.objs.items():
        if part in ("Head", "Glasses"): continue
        restattr(o); o.data.materials.clear()
        if part.startswith("Arm"): m = cloth(f"{c.name}_lengan", shirt, [(0,sleeve,9,True,sk)], img=img, rough=rough)
        elif part == "Body": m = cloth(f"{c.name}_badan", shirt, [(2,-9,.60,False,pants),(2,.585,.632,False,belt)], img=img, rough=rough)
        else: m = cloth(f"{c.name}_kaki", pants, [(2,-9,.13,False,shoes)])
        o.data.materials.append(m)
        for p in o.data.polygons: p.material_index = 0
    c12.inject_sss_and_ao_on_character([c.objs["Head"]], sss_weight=.22); c.sk = sk
    for sd, sx in (("l",1),("r",-1)): c.attach("upperarm."+sd if sleeve < .46 else "lowerarm."+sd, tor(f"{c.name}_manset{sd}", .118, .022, (0,0,0), mat(f"{c.name}_kerahM", collar or tuple(x*1.25 for x in shirt), .85)), (sx*sleeve,0,1.105), (0,R(90),0))
def _collar(c, col, open_=.10):
    m = mat(f"{c.name}_kerah", col, .85); c.attach("chest", tor(c.name+"_krh", .20, .045, (0,0,0), m, scale=(1.05,1.0,.85)), (0,.0,1.225))
    for s in (-1, 1): c.attach("chest", box(f"{c.name}_krhd{s}", (.15,.028,.10), (0,0,0), m, bev=.012, seg=3), (s*.085,-.255,1.185), (R(-24),R(s*24),R(s*14)))
def _face(c, profile, lids=True, mouth=True):
    """mouth=False untuk tokoh yang tidak bicara di episode ini: murni bibir pahatan KayKit"""
    c.ctrl, c.m_parts = None, []
    if mouth:
        d = rp.attach_lipsync_mouth(c.arm, "head", profile, c.name+"_Mulut"); c.ctrl = d["ctrl"]; c.m_parts = [d[k] for k in ("rim", "cavity", "tongue", "teeth")]
        lm = mat(c.name+"_bibir", tuple(x*.64 for x in c.sk), .82, spec=.18); d["rim"].data.materials.clear(); d["rim"].data.materials.append(lm); c.mouth(0)
    if lids:
        c.lids = rp.attach_eyelids(c.arm, "head", c.name); b = c.lids["L"]["lid"].data.materials[0].node_tree.nodes
        for n in b:
            if n.type == 'BSDF_PRINCIPLED':
                for l in list(n.inputs["Base Color"].links): c.lids["L"]["lid"].data.materials[0].node_tree.links.remove(l)
                n.inputs["Base Color"].default_value = (*[x*.92 for x in c.sk], 1)
        c.eyes(.80)
def _quiff(c):
    m = mat("JambulBagas", (.045,.020,.010), .42); rn = random.Random(3)
    for i in range(9): x = -.30+.075*i; c.attach("head", sph(f"Jambul{i}", .1, (0,0,0), m, scale=(.62,1.75,.95), seg=16), (x,-.27+.10*abs(x)+rn.uniform(-.02,.02),2.10-.28*x*x), (R(-38+rn.uniform(-8,8)),0,R(-x*60)))
def _poni(c):
    m = mat("PoniDamar", (.018,.014,.013), .40)   # belah samping rapi, disapu ke kiri layar
    for i in range(7): x = .27-.085*i; c.attach("head", sph(f"Poni{i}", .1, (0,0,0), m, scale=(1.05,.62,1.15-.05*i), seg=20), (x-.03,-.30+.55*x*x-.012*i,2.045-.55*x*x), (R(28),R(48-4*i),R(-12)))
def _kumis(c):
    m = mat("KumisAris", (.05,.045,.045), .6)
    for k in (-1, 1): c.attach("head", sph(f"Kumis{k}", .1, (0,0,0), m, scale=(.72,.20,.17), seg=16), (k*.058-.004,-.470,1.462), (0,R(k*13),R(k*9)))
def damar(mouth=False, name="Damar", shirt=(.26,.28,.31), col=(.31,.33,.36)):
    c = Char(name, "Protagonist_A.glb", drop=("Backpack",), head="Protagonist_B.glb"); c.hair((.018,.014,.013), brow=.55, tint=(.90,.80,.72)); _poni(c); g = c.objs['Glasses'].data; g.materials[1] = glass('LensaKacamata'); g.materials[0] = mat('BingkaiKacamata', (.02,.02,.025), .3, coat=.5); _dress(c, shirt, (.09,.10,.12), .50); _collar(c, col); _face(c, "asep", mouth=mouth); b = mat("KancingD", (.75,.75,.72), .4)
    c.attach("chest", box("PlaketD", (.055,.012,.40), (0,0,0), mat(name+"_kerah", (0,0,0)), bev=.004), (0,-.302,.97), (R(-3),0,0)); [c.attach("chest", cyl(f"KcD{i}", .011, .008, (0,0,0), b, v=12), (0,-.312,1.10-.11*i), (R(90),0,0)) for i in range(4)]; c.attach("chest", box("SakuD", (.12,.014,.11), (0,0,0), mat(name+"_kerah", (0,0,0)), bev=.005), (.165,-.275,1.02), (0,0,R(20))); return c
def aris(mouth=True):
    c = Char("Aris", "Protagonist_B.glb", drop=("Backpack","Cap")); c.hair((.030,.028,.030), brow=.92, temple=(.30,.30,.32), tint=(.84,.70,.60)); _dress(c, (.18,.08,.07), (.035,.03,.035), .60, img="batik.png", collar=(.10,.035,.03)); _collar(c, (.10,.035,.03)); _face(c, "asep", mouth=mouth); _kumis(c); g = mat("EmasJam", (.85,.64,.18), .18, .9)
    J = empty("JamEmas"); c.attach("lowerarm.l", J, (.690,0,1.105)); tor("Ja1", .112, .020, (0,0,0), g, J, rot=(0,R(90),0), scale=(1,1,1.5)); cyl("Ja2", .056, .030, (0,0,.118), g, J, v=32); cyl("Ja3", .044, .034, (0,0,.120), mat("MukaJam", (.92,.90,.82), .2, coat=.6), J, v=32); return c
def bagas(mouth=True, name="Bagas", shirt=(.08,.18,.36), col=(.05,.11,.24), band=(.80,.55,.12), logo=True):
    c = Char(name, "Protagonist_A.glb", drop=("Backpack","Glasses"), head="Protagonist_B.glb"); c.hair((.045,.020,.010), brow=.62, tint=(.76,.60,.50)); _quiff(c); _dress(c, shirt, (.20,.18,.14), .42, collar=band); _collar(c, col); _face(c, "asep", mouth=mouth); logo and c.attach("chest", card("LogoB", .17, .037, (0,0,0), imgmat("TulisanTruk", "truk.png", .7)), (.15,-.292,1.06), (R(90),0,R(16))); return c
def tangan_damar():
    """hanya lengan Damar (untuk sudut pandang mata/makro)"""
    c = damar(); keep = {c.objs["ArmLeft"], c.objs["ArmRight"], c.arm, c.root}; pre = [o for o in c.arm.children_recursive if o not in keep and not o.name.startswith("Damar_manset")]
    c.lids = c.ctrl = None; c.m_parts = []; [bpy.data.objects.remove(o) for o in pre]; return c
CAST = dict(damar=damar, aris=aris, bagas=bagas)
