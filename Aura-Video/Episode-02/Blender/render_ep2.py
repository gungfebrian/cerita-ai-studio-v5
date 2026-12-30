"""ASEP EP 2 - JURU PARKIR SEMESTA. Blender 5.3.1 Metal. -- --mode kf|range|still [--frames a,b] [--w 1080]"""
import sys, json, csv, argparse, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ep2_lib import *
from ep2_lib import _mc
TL = json.loads((EP/"Audio/timeline_ep2.json").read_text()); B = TL["beats"]; NF = TL["total_frames"]; FPS = 24; END = B["end"]
L = {l["id"]: (l["start"], l["end"]) for l in TL["lines"]}
WT = {l["id"]: l["words"] for l in json.loads((EP/"Audio/word_timestamps_ep2.json").read_text())["lines"]}
P7 = next(w["start"] for w in WT["L07"] if w["word"].lower().startswith("belum"))-.08; P8 = [w["start"] for w in WT["L08"] if w["word"].lower().startswith("delapan")][-1]-.08
LS = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(EP/"Audio/lipsync_ep2.csv"))]
sm = v4.smooth; lerp = v4.lerp; cl = v4.clamp01; sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau
def lv(a, b, u): return tuple(x+(y-x)*u for x, y in zip(a, b))
def pop(t, t0, d=.32): # overshoot 0->1
    x = cl((t-t0)/d); return 0 if x <= 0 else 1+2.2*(x-1)**3+1.2*(x-1)**2
SX, RX = 200., 300.   # offset set minimarket & jalan
def windows(name, base, warm=(1.,.62,.25), cool=(.35,.75,1.), sc=.55, em=2.4):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; b = N["Principled BSDF"]; b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = .5
    tc = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); a = N.new("ShaderNodeMath"); c = N.new("ShaderNodeCombineXYZ"); nt.links.new(tc.outputs["Object"], s.inputs[0]); nt.links.new(s.outputs[0], a.inputs[0]); nt.links.new(s.outputs[1], a.inputs[1]); nt.links.new(a.outputs[0], c.inputs[0]); nt.links.new(s.outputs[2], c.inputs[1])
    br = N.new("ShaderNodeTexBrick"); br.offset = 0; br.inputs["Scale"].default_value = sc; br.inputs["Mortar Size"].default_value = .10; br.inputs["Brick Width"].default_value = .55; br.inputs["Row Height"].default_value = .72; br.inputs["Color1"].default_value = (0,0,0,1); br.inputs["Color2"].default_value = (1,1,1,1); br.inputs["Mortar"].default_value = (0,0,0,1); nt.links.new(c.outputs[0], br.inputs["Vector"])
    r = N.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position = .50; e[0].color = (0,0,0,1); e[1].position = .56; e[1].color = (*warm, 1); q = e.new(.86); q.color = (*warm, 1); q = e.new(.90); q.color = (*cool, 1); nt.links.new(br.outputs["Color"], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = em; return m
def outline_text(name, s, size, col, parent=None):
    e = empty(name, parent=parent); a = text(name+"_a", s, size, (0,-.03,0), mat("TeksPrit", col, .4, em=1.5), e, ext=.05); b = text(name+"_b", s, size, (0,.05,0), mat("TeksGaris", (.02,.01,.02), .6), e, ext=.05); b.data.offset = .035*size/.5; return e

def build(w, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True); _mc.clear(); sc = bpy.context.scene; S = {"sc": sc}
    c12.configure_cinema_eevee_v4(sc, w, w*16//9, FPS, samples, .5, .0); sc.eevee.motion_blur_steps = 1; sc.render.motion_blur_position = 'START'; sc.frame_start = 0; sc.frame_end = NF-1
    S["world"] = v4.setup_world_dual_path(sc); S["world"]["env"].image = S["world"]["imgs"]["neon"]; S["comp"] = c12.setup_v4_film_compositor(sc, bloom_strength=.28, vignette_strength=.20)
    v4.load_kaykit_actions(M/"Rig_Medium_MovementBasic.glb"); v4.load_kaykit_actions(M/"Rig_Medium_Simulation.glb"); rp.create_all_jomok_actions()
    conc = c12.make_wet_puddle_pbr_concrete(PBR/"concrete_diff.jpg", PBR/"concrete_rough.jpg", PBR/"concrete_nor.jpg", uv_scale=4.5, tint=(.42,.44,.54), puddle_scale=1.9, puddle_coverage=.48)
    asph = c12.make_wet_puddle_pbr_concrete(PBR/"concrete_diff.jpg", PBR/"concrete_rough.jpg", PBR/"concrete_nor.jpg", name="Mat_Aspal", uv_scale=9, tint=(.20,.21,.26), puddle_scale=.9, puddle_coverage=.42)
    wall = c12.make_ao_pbr_mat("Mat_Tembok", PBR/"concrete_diff.jpg", PBR/"concrete_rough.jpg", PBR/"concrete_nor.jpg", uv_scale=3.5, tint=(.42,.42,.50)); wood = c12.make_ao_pbr_mat("Mat_Kayu", PBR/"wood_diff.jpg", PBR/"wood_rough.jpg", PBR/"wood_nor.jpg", uv_scale=1.4, tint=(.95,.70,.50))
    # ---------------- ATAP
    A = empty("ENV_Atap"); S["str"] = empty("LampuGantung"); box("Dak", (14,14,.7), (0,0,-.35), conc, A, bev=.01); S["probe"] = c12.add_rooftop_planar_reflection(sc, z_level=.005, size=14., parent=A)
    for px, py, sx, sy in [(0,6.6,14.2,.5), (-6.8,0,.5,13.5), (6.8,0,.5,13.5)]: box("Parapet", (sx,sy,.85), (px,py,.42), wall, A, bev=.04)
    for i in range(5): box(f"Papan{i}", (2.55,.215,.07), (.10,.25-.46+i*.23,.415), wood, A, bev=.012)
    for y in (-.25,.75): box("Rangka", (2.45,.08,.12), (.10,y,.33), wood, A, bev=.012)
    [box("Kaki", (.12,.12,.36), (x,y,.18), wood, A, bev=.015) for x in (-1.0,1.2) for y in (-.20,.70)]
    S["bantal"] = box("Bantal", (.62,.80,.17), (.88,.25,.505), mat("KainBantal", (.10,.28,.62), .9), A, bev=.08, seg=6); box("Seprai", (1.7,1.12,.02), (-.25,.25,.452), mat("Seprai", (.78,.30,.22), .92), A, bev=.009)
    kr = empty("Krat", (1.78,-.05,0), A); [box(f"kr{i}", (.70,.60,.10), (0,0,.07+i*.17), wood, kr, bev=.01) for i in range(3)]; ko, _, _ = v4.import_glb_under_root(M/"EsKopi.glb", "EsKopiAtap", scale=.72); ko.location = (1.70,-.08,.47); [bpy.data.objects.remove(o) for o in list(tree(ko)) if "Icosphere" in o.name]
    for nm, x, r, s in (("R",-.95,.25,.72),("L",-.62,.05,-.72)): d = rp.build_sandal_jepit_3d("Sandal"+nm, scale=.72); d.location = (x,-.62,.02); d.rotation_euler = (0,0,r); d.scale = (s,.72,.72)
    yel = mat("PapanKuning", (1.,.70,.03), .5, em=.22); ink = mat("TintaHitam", (.01,.01,.012), .5)
    S["karcis"] = sign("PapanKarcis", ["TANPA","KARCIS","= GRATIS"], .31, (1.36,1.06), yel, ink, A, h=2.18); S["karcis"].location = (1.12,1.75,0); S["karcis"].rotation_euler = (0,0,R(-7))
    # lampu bohlam gantung
    for k, (p, q) in enumerate([((-4.2,3.4,3.6),(3.9,3.6,3.75)), ((-4.2,3.4,3.6),(-3.4,-2.6,3.3))]):
        for i in range(9): u = i/8; x = lv(p, q, u); z = x[2]-.55*4*u*(1-u); sph(f"Bohlam{k}{i}", .065, (x[0],x[1],z-.09), mat("Bohlam", (1.,.62,.22), .3, em=9.), S["str"], seg=12)
        cu = bpy.data.curves.new("Kabel", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .012; sp = cu.splines.new('POLY'); sp.points.add(16); [setattr(sp.points[i], "co", (*lv(p, q, i/16)[:2], lv(p, q, i/16)[2]-.55*4*(i/16)*(1-i/16), 1)) for i in range(17)]; cu.materials.append(mat("Hitam2", (.02,.02,.022), .55)); link(bpy.data.objects.new("Kabel", cu), S["str"])
        cyl("TiangKabel", .04, 3.7, (p[0],p[1],1.85), mat("Tiang", (.35,.37,.40), .35, .8), A)
    ac, _, ob = v4.import_glb_under_root(M/"Rooftop_AC.glb", "AC", scale=1.35); ac.location = (-4.6,4.6,.35); an, _, _ = v4.import_glb_under_root(M/"Rooftop_Antenna.glb", "Antena", scale=2.2); an.location = (4.4,5.2,.85)
    win = [windows("Gedung0", (.030,.036,.075)), windows("Gedung1", (.045,.030,.070), sc=.42), windows("Gedung2", (.022,.045,.070), sc=.7)]
    rg = random.Random(5)
    for i in range(34):
        a = R(-62+124*i/33); d = rg.choice((34,42,52)) if abs(a) < R(24) else rg.uniform(24,46); h = rg.uniform(10,19) if abs(a) < R(24) else rg.uniform(14,27); wd = rg.uniform(4,6.5); box(f"Gedung_{i}", (wd,wd,h), (sin(a)*d, cos(a)*d, h/2-14), win[i % 3], A, bev=.05)
    S["motes"] = c12.build_atmospheric_particles("Debu", 70, (-4.5,-3.5,.35), (4.5,5.5,4.2), (1.,.84,.5), 4., parent=A)
    # ---------------- BULAN berwajah
    mo = empty("Bulan"); m = bpy.data.materials.new("MatBulan"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.feature = 'SMOOTH_F1'; vo.inputs["Scale"].default_value = .55; tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], vo.inputs["Vector"]); rr = nt.nodes.new("ShaderNodeValToRGB"); rr.color_ramp.elements[0].position = .12; rr.color_ramp.elements[0].color = (.52,.50,.40,1); rr.color_ramp.elements[1].position = .42; rr.color_ramp.elements[1].color = (1.,.95,.76,1); nt.links.new(vo.outputs["Distance"], rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs["Base Color"]); nt.links.new(rr.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .95; b.inputs["Roughness"].default_value = .9
    sph("BulanBola", 4., (0,0,0), m, mo, seg=64); bk = mat("MataBulan", (.015,.012,.02), .15, coat=1.); wt = mat("PutihMata", (1,1,1), .3, em=2.5); S["moon"] = mo; S["meyes"] = empty("MataBulanGrp", parent=mo)
    for s in (-1,1): sph(f"mb{s}", .52, (s*1.25,-3.72,.35), bk, S["meyes"], scale=(.8,.45,1.15)); sph(f"mk{s}", .15, (s*1.25+.16,-4.0,.72), wt, S["meyes"], scale=(1,.4,1)); box(f"ma{s}", (1.25,.30,.34), (s*1.35,-3.66,1.70), bk, mo, rot=(R(-12),s*R(20),0), bev=.09)
    S["mmouth"] = sph("mulutbulan", .5, (0,-3.92,-1.05), mat("MulutBulan", (.16,.03,.05), .5), mo, scale=(1.1,.3,.55)); S["sweat"] = [sph(f"keringat{i}", .34, (0,0,0), mat("Keringat", (.08,.42,1.), .08, em=.5, coat=1.), mo, scale=(.75,.6,1.15)) for i in range(2)]
    # ---------------- MINIMARKET
    Z = empty("ENV_Toko", (SX,0,0)); teal = mat("TokoTeal", (.01,.36,.38), .35, coat=.6, em=.25); mag = mat("TokoMagenta", (.85,.03,.26), .35, coat=.6, em=.35); ye = mat("TokoKuning", (1.,.62,.02), .35, coat=.6, em=.35); wh = mat("TokoPutih", (.93,.94,.92), .45); whe = mat("TeksToko", (1,1,1), .4, em=1.6)
    box("Aspal", (60,30,.4), (0,-6,-.2), asph, Z, bev=0); box("Teras", (10.4,3.2,.12), (0,3.6,.06), mat("Keramik", (.62,.64,.66), .18, coat=.5), Z, bev=.02)
    for x in (-2.7,-.1,2.5): box("GarisParkir", (.09,3.0,.012), (x,.1,.006), mat("CatPutih", (.85,.85,.8), .7), Z, bev=0)
    box("DindingBlk", (9.4,.15,3.4), (0,8.2,1.7), wh, Z); box("Plafon", (9.4,4.2,.12), (0,6.2,3.05), wh, Z); [box("DindingSmp", (.25,4.3,4.2), (s*4.7,6.1,2.1), teal, Z) for s in (-1,1)]; box("LantaiToko", (9.4,4.2,.05), (0,6.2,.10), mat("Keramik", (0,0,0)), Z)
    for i, (mm, z, h) in enumerate(((teal,3.42,1.15),(ye,2.80,.11),(mag,2.66,.17))): box(f"Papan{mm.name}", (9.9,.5+.04*i,h), (0,4.0,z), mm, Z, bev=.03)
    text("INDOAPRIL", "INDOAPRIL", .92, (0,3.70,3.45), whe, Z, ext=.04)
    for x in (-4.45,-2.7,-.95,.55,2.1,4.45): box("Kusen", (.09,.09,2.5), (x,4.05,1.35), mat("Kusen", (.75,.77,.78), .3, .6), Z, bev=.01)
    pal = [(.9,.12,.08),(.98,.55,.05),(.1,.5,.85),(.1,.6,.25),(.95,.85,.2),(.75,.15,.55),(.95,.95,.9),(.35,.18,.08)]
    for sh, (x0, x1, y) in enumerate(((-4.3,-1.1,6.0),(2.2,4.3,6.0),(-4.3,4.3,7.9))):
        for z in (.25,.85,1.45,2.05):
            box("Rak", (x1-x0,.42,.04), ((x0+x1)/2,y,z), wh, Z, bev=0); x = x0+.14
            while x < x1-.1: c = rg.choice(pal); ww = rg.uniform(.16,.30); hh = rg.uniform(.25,.46); box("Brg", (ww*.9,.24,hh), (x,y-.06,z+.02+hh/2), mat(f"Barang{pal.index(c)}", c, .45, em=.35), Z, bev=.015, seg=2); x += ww
    for x in (-3,0,3): box("LampuTL", (1.8,.18,.05), (x,5.6,2.96), mat("LampuTL", (.92,1.,1.), .4, em=10.), Z)
    box("Poster", (.95,.03,.70), (-3.6,3.98,1.75), mag, Z); text("PosterT", "PROMO\nKOPI 9RB", .19, (-3.6,3.955,1.75), whe, Z)
    S["gratis"] = sign("PapanGratis", ["PARKIR","GRATIS"], .42, (1.62,1.0), mat("PapanBiru", (.01,.13,.62), .4, em=.25), mat("TeksToko", (1,1,1)), Z, h=1.22); S["gratis"].location = (-1.05,1.5,0)
    S["motor"], S["roda"] = motor("Motor")
    # ---------------- JALAN KAMPUNG
    J = empty("ENV_Jalan", (RX,0,0)); box("Jalan", (90,9,.4), (0,-1.2,-.2), asph, J, bev=0); box("Trotoar", (90,2.6,.18), (0,3.9,.04), wall, J, bev=.03)
    cols = [(.12,.42,.50),(.72,.32,.16),(.62,.52,.20),(.45,.16,.28),(.16,.36,.22)]
    for i in range(18):
        x = -40+i*4.6; c = mat(f"Rumah{i%5}", cols[i % 5], .85); h = 3.2+.7*((i*7) % 3); box("Rumah", (4.5,3,h), (x,6.7,h/2), c, J, bev=.04); box("Atap", (4.9,3.6,.22), (x,6.5,h+.1), mat("Genteng", (.30,.09,.05), .8), J, rot=(R(-9),0,0), bev=.04)
        box("Jendela", (1.05,.08,.95), (x-.95,5.18,1.75), mat("JendelaHangat", (1.,.66,.28), .4, em=2.6), J); box("Pintu", (.95,.08,2.0), (x+.9,5.18,1.1), mat("Pintu", (.16,.08,.05), .6), J)
        if i % 2 == 0: cyl("TiangListrik", .09, 6.5, (x+2.3,3.1,3.2), mat("BetonTiang", (.45,.45,.48), .8), J); box("LampuJln", (.10,.9,.07), (x+2.3,2.7,5.2), mat("Hitam2", (0,0,0)), J); sph("BohlamJln", .14, (x+2.3,2.28,5.12), mat("BohlamJln", (1.,.68,.30), .3, em=14.), J)
    cy = mat("TongHijau", (.02,.34,.16), .4, coat=.4); BN = empty("Tong", (0,2.2,0), J); S["bin"] = BN; tn = bpy.data.meshes.new("tong"); n = 40; vs = [(cos(k*tau/n)*r, sin(k*tau/n)*r, z) for r, z in ((.50,0),(.62,1.05),(.56,1.05),(.45,.05)) for k in range(n)]; fs = [(j*n+k, j*n+(k+1) % n, (j+1)*n+(k+1) % n, (j+1)*n+k) for j in range(3) for k in range(n)]; tn.from_pydata(vs, [], fs); tn.materials.append(cy); [setattr(p, "use_smooth", True) for p in tn.polygons]; link(bpy.data.objects.new("TongB", tn), BN); tor("TongR", .60, .045, (0,0,1.05), cy, BN); text("TongT", "SAMPAH", .20, (0,-.63,.83), wh, BN, rot=(R(84),0,0))
    S["lid"] = empty("TutupTong", parent=J); cyl("Tutup", .64, .07, (0,0,0), cy, S["lid"], v=40); tor("TutupG", .12, .03, (0,0,.06), cy, S["lid"], rot=(R(90),0,0))
    # ---------------- KARAKTER
    S["tp"] = [make_parkir("TP1"), make_parkir("TP2", hat="caping", shirt=(.30,.03,.05)), make_parkir("TP3", hat="kupluk", shirt=(.36,.36,.34))]
    S["bos"] = make_parkir("BOS", scale=9., hat="bos", shirt=(.02,.022,.04), boss=True); S["bosk"] = make_parkir("BOSK", scale=.9, hat="bos", shirt=(.02,.022,.04), boss=True)
    pl = mat("Plester", (.93,.72,.52), .8); [bone_attach(S["bosk"], "head", box(f"plester{i}", (.24,.03,.075), (0,0,0), pl, bev=.014), (.27,-.44,1.60), (0,a,R(30))) for i, a in enumerate((R(40),R(-40)))]; S["bosk"].hat.rotation_euler.rotate_axis('Y', R(13))
    D = import_char("Protagonist_A.glb", "Dedi", .84); c12.inject_sss_and_ao_on_character(D.objs, .25, ao_dist=.22); D.mouth = rp.attach_lipsync_mouth(D.arm, "head", "dedi")["ctrl"]; ds = skin_at(D, "Head", (.2,-.45,1.42)); print("DEDI SKIN", ds)
    cm = mat("PipiDedi", (min(1, ds[0]*1.05), ds[1]*.62, ds[2]*.60), .5); D.cheeks = [bone_attach(D, "head", sph(f"pipi{s}", .20, (0,0,0), cm), (s*.235,-.35,1.405)) for s in (-1,1)]; S["dedi"] = D
    kd, _, _ = v4.import_glb_under_root(M/"EsKopi.glb", "EsKopiDedi", scale=.75); [bpy.data.objects.remove(o) for o in list(tree(kd)) if "Icosphere" in o.name]; S["kopi"] = kd; bone_attach(D, "hand.l", kd, (.90,-.10,1.0))
    X = import_char("Protagonist_B.glb", "Asep", .90); c12.inject_sss_and_ao_on_character(X.objs, .26, ao_dist=.22); X.mouth = rp.attach_lipsync_mouth(X.arm, "head", "asep")["ctrl"]; X.lids = rp.attach_eyelids(X.arm, "head", "Asep"); S["asep"] = X
    pw = mat("PeluitKuning", (0,0,0)); X.whistle = empty("AsepPeluit"); bone_attach(X, "head", X.whistle, (0,-.50,1.36)); box("ap1", (.075,.15,.06), (0,-.05,0), pw, X.whistle, bev=.014); cyl("ap2", .072, .075, (0,-.155,-.02), pw, X.whistle, rot=(0,R(90),0))
    S["wands"] = [bone_attach(X, f"hand.{s}", wand(f"TongkatA{s}", (1.,.10,.02), 1.8), (k*.90,-.02,1.11), (0,k*R(90),0)) for s, k in (("l",1),("r",-1))]; S["bwands"] = [bone_attach(S["bos"], "hand.l", wand("TongkatB", (1.,.05,.02), 1.6), (.90,-.02,1.11), (0,R(90),0))]
    X.sample("Jomok_SideLounge", 48); D.sample("Walking_A", 24); S["bos"].sample("Walking_A", 24)
    # wajah Asep saat tidur (untuk kamera makro)
    X.root.location = rp.ASEP_LOUNGE_LOC; X.root.rotation_euler = rp.ASEP_LOUNGE_ROT; X.play("Jomok_SideLounge", 0); bpy.context.view_layer.update(); hb = X.arm.matrix_world @ X.arm.pose.bones["head"].matrix; rm = X.arm.matrix_world.to_3x3() @ (X.arm.pose.bones["head"].matrix.to_3x3() @ X.arm.data.bones["head"].matrix_local.to_3x3().inverted())
    piv = [X.lids[s]["pivot"].matrix_world.translation.copy() for s in "LR"]; S["eye"] = {"L": piv[0], "R": piv[1]}; S["fdir"] = (rm @ Vector((0,-1,0))).normalized(); print("EYES", [tuple(round(c, 2) for c in p) for p in piv], "FDIR", tuple(round(c, 2) for c in S["fdir"]))
    # ---------------- FX
    S["prit"] = [outline_text(f"PRIT{i}", "PRIT!", s, (1.,.80,.05)) for i, s in enumerate((.52,.52,.42,.60))]; S["pritb"] = outline_text("PRITB", "PRIIIT!", 3.6, (1.,.35,.04))
    gm = mat("Koin", (1.,.66,.12), .22, 1., em=.35); rg2 = random.Random(8); S["coins"] = [(cyl(f"Koin{i}", .085, .02, (0,0,-90), gm), rg2.uniform(-2.6,2.6), rg2.uniform(-1.4,3.5), rg2.uniform(0,tau), rg2.uniform(5,12), rg2.uniform(0,.5)) for i in range(40)]
    dm = mat("Debu", (.80,.66,.56), .95, em=.10); nt = dm.node_tree; N = nt.nodes; pb = N["Principled BSDF"]; lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = .5; no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.6; no.inputs["Detail"].default_value = 5; tc = N.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
    iv = N.new("ShaderNodeMapRange"); iv.interpolation_type = 'SMOOTHSTEP'; iv.inputs[1].default_value = .92; iv.inputs[2].default_value = .25; nt.links.new(lw.outputs["Facing"], iv.inputs[0]); mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = .32; mr.inputs[2].default_value = .62; nt.links.new(no.outputs[0], mr.inputs[0]); mu = N.new("ShaderNodeMath"); mu.operation = 'MULTIPLY'; nt.links.new(iv.outputs[0], mu.inputs[0]); nt.links.new(mr.outputs[0], mu.inputs[1]); m2 = N.new("ShaderNodeMath"); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = .8; nt.links.new(mu.outputs[0], m2.inputs[0]); nt.links.new(m2.outputs[0], pb.inputs["Alpha"]); dm.surface_render_method = 'BLENDED'
    S["dust"] = [(sph(f"DebuB{i}", 1., (0,0,-90), dm, seg=16), i*tau/44+rg2.uniform(-.2,.2), rg2.uniform(.45,1.3)) for i in range(44)]; S["ring"] = tor("Gelombang", 1., .035, (0,0,-90), mat("GelombangM", (1.,.75,.35), .4, em=8.))
    S["glint"] = empty("Kilau"); gl = mat("KilauM", (1.,.85,.35), .3, em=14.); [box(f"kl{i}", d, (0,0,0), gl, S["glint"], rot=(0,a,0), bev=0) for i, (d, a) in enumerate((((.34,.006,.012),0),((.012,.006,.22),0),((.12,.006,.008),R(45)),((.12,.006,.008),R(-45))))]
    S["sboss"] = [sph(f"KeringatBos{i}", .07, (0,0,0), mat("Keringat", (0,0,0)), scale=(.75,.6,1.2)) for i in range(2)]; [bone_attach(S["bos"], "head", o, (.47*k,-.30,1.72)) for o, k in zip(S["sboss"], (1,-1))]
    # ---------------- LAMPU
    S["l"] = dict(key=light('AREA', "KunciAtap", (-1.6,-3.4,3.1), (1.,.86,.68), 210, 1.8, (.3,.4,1.)), lan=light('POINT', "Bohlam", (-2.3,2.2,2.9), (1.,.62,.26), 300, .5), rim=light('SUN', "RimBulan", (0,0,10), (.55,.70,1.), 1.7, R(3.2)), sgn=light('AREA', "SorotPapan", (1.0,.3,3.6), (1.,.92,.75), 45, .7, (1.12,1.7,2.1)))
    S["l"]["rim"].rotation_euler = (R(52),R(22),R(155))
    bl = [light('AREA', "KunciBos", (-4,2.,13), (1.,.80,.62), 9500, 6, (0,17,4)), light('AREA', "RimBosKi", (-13,29,12), (1.,.30,.10), 42000, 8, (0,18,5)), light('AREA', "RimBosKa", (14,29,14), (.35,.55,1.), 42000, 8, (0,18,5))]; S["bl"] = bl
    ex = bpy.data.collections.new("TanpaLantai"); ex.objects.link(bpy.data.objects["Dak"]); ex.collection_objects[0].light_linking.link_state = 'EXCLUDE'
    for o in bl[1:]: o.light_linking.receiver_collection = ex
    S["l"]["sgn"].data.specular_factor = 0.; S["l"]["lan"].data.specular_factor = .3; S["l"]["rim"].data.specular_factor = .06
    for o in bl+[S["l"]["key"]]: o.data.specular_factor = .22
    light('AREA', "TokoDalam", (SX,3.5,2.9), (.90,.98,1.), 420, 5, (SX,-.5,.6)); light('AREA', "TokoKunci", (SX+1.6,-3.8,3.4), (1.,.90,.78), 230, 2.2, (SX-.2,.8,1.3)); light('AREA', "TokoRim", (SX-3.6,2.6,3.6), (1.,.35,.55), 160, 1.6, (SX,.5,1.2)); light('AREA', "TokoFasad", (SX,.2,5.2), (1.,.95,.9), 90, 5, (SX,4,3.2))
    S["bant"] = light('AREA', "KunciBantal", (2.9,-2.6,1.5), (1.,.88,.72), 0, 1.2, (1.8,.7,1.5)); S["bant"].data.specular_factor = .2
    S["jk"] = [light('AREA', "JalanKunci", (0,0,0), (1.,.84,.64), 300, 2.), light('AREA', "JalanRim", (0,0,0), (.35,.60,1.), 260, 2.)]
    for x in (-10,0,10): light('SPOT', "LampuJalan", (RX+x,2.3,5.0), (1.,.68,.32), 900, .45, (RX+x,1.6,0), spot_size=R(95), spot_blend=.8)
    S["vol"] = c12.build_volumetric_light_cone("KerucutLampu", .15, 1.7, 4.6, (1.,.70,.34), .30, location=(RX,2.28,5.05))
    cd = bpy.data.cameras.new("Kam"); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36.; cd.clip_start = .05; cd.clip_end = 260; cd.dof.use_dof = True; S["cd"] = cd; S["cam"] = link(bpy.data.objects.new("Kam", cd)); sc.camera = S["cam"]; return S

TPS = P(**HIPL, ua_r=(-.55,-.75,-.15), la_r=(-.10,-1,.10), h_r=(0,-1,-.1), head=(5,0,0), chest=(5,0,0))        # tangan minta uang
TPB = P(ua_l=(.9,-.1,.35), la_l=(.35,-.2,1), h_l=(.1,0,1), ua_r=(-.9,-.1,.35), la_r=(-.35,-.2,1), h_r=(-.1,0,1), head=(-6,0,0))   # muncul "BA!"
AKI = P(**HIPL, **HIPR, head=(6,0,0))
SIL = P(ua_l=(.75,-.25,.6), la_l=(-.25,-.35,1), h_l=(-.3,-.3,.9), **HIPR)      # stop tangan
RIDE = P(loc=(0,0,.32), chest=(10,0,0), head=(-6,0,0), ua_l=(.35,-.8,-.55), la_l=(0,-1,.05), h_l=(0,-1,0), ua_r=(-.35,-.8,-.55), la_r=(0,-1,.05), h_r=(0,-1,0), ul_l=(.35,-.9,-.25), ll_l=(0,-.15,-1), ul_r=(-.35,-.9,-.25), ll_r=(0,-.15,-1))
MOONP = P(**HIPR, ua_l=(.85,-.10,.45), la_l=(.50,-.10,1), h_l=(.9,0,.6), head=(-6,0,14), chest=(-3,0,6))
DOWNP = P(**HIPL, ua_r=(-.8,-.55,.15), la_r=(-.25,-1,-.15), h_r=(-.1,-1,-.25), chest=(6,0,0), spine=(2,0,0), head=(-3,0,0))
def patp(t, amp=1.): k = sin(t*tau*3.3); return P(ua_l=(.85,-.1,-.75), la_l=(-.05-.15*k*amp,-.5,-.75+.25*k*amp), h_l=(-.45,-.4,-.7), ua_r=(-.85,-.1,-.75), la_r=(.05-.15*k*amp,-.5,-.75-.25*k*amp), h_r=(.45,-.4,-.7), head=(20,0,16*sin(t*tau*1.6)), chest=(8,0,5*k))
SHY = P(ua_l=(.75,-.35,-.75), la_l=(-.75,-.75,.05), h_l=(-.7,-.6,.1), ua_r=(-.75,-.35,-.75), la_r=(.75,-.75,.05), h_r=(.7,-.6,.1), head=(14,0,10), chest=(8,0,0))
SIT = P(loc=(0,0,-.30), ul_l=(.30,-1,-.02), ll_l=(.05,-.12,-1), ul_r=(-.30,-1,-.02), ll_r=(-.05,-.12,-1), ua_l=(.75,.35,-.75), la_l=(.35,.25,-.9), h_l=(.3,0,-1), ua_r=(-.6,-.35,-.75), la_r=(.10,-.9,-.2), h_r=(.1,-1,0), head=(4,-6,0))
SITP = P(loc=(0,0,-.30), ul_l=(.30,-1,-.02), ll_l=(.05,-.12,-1), ul_r=(-.30,-1,-.02), ll_r=(-.05,-.12,-1), ua_r=(-.75,.35,-.75), la_r=(-.35,.25,-.9), h_r=(-.3,0,-1), ua_l=(.85,.05,.30), la_l=(.40,.25,1), h_l=(.4,.4,1), head=(4,6,10))
def mundur(t): k = .5+.5*sin(t*tau*1.55); return P(ua_l=(.85,-.45,.15+.25*k), la_l=(.25,-.35-.9*k,1-.7*k), h_l=(.15,-.35-.9*k,1-.7*k), ua_r=(-.85,-.45,.15+.25*k), la_r=(-.25,-.35-.9*k,1-.7*k), h_r=(-.15,-.35-.9*k,1-.7*k), head=(-10,0,0), hips=(0,4*sin(t*tau*.78),0))
KNEEL = P(loc=(0,0,-.20), chest=(16,0,0), spine=(10,0,0), head=(4,0,0), ua_l=(.40,-.85,-.35), la_l=(.05,-1,-.35), h_l=(0,-1,-.35), ua_r=(-.40,-.85,-.35), la_r=(-.05,-1,-.35), h_r=(0,-1,-.35), ul_l=(.12,-.8,-.6), ll_l=(.05,.7,-.7), ul_r=(-.12,-.3,-.95), ll_r=(-.05,1,-.25))
FIX = P(chest=(4,0,0), spine=(2,0,0), head=(-10,0,0), ua_l=(.35,-.80,-.55), la_l=(-.05,-1,-.30), h_l=(0,-1,-.3), ua_r=(-.35,-.80,-.55), la_r=(.05,-1,-.30), h_r=(0,-1,-.3))
BEG = P(ua_l=(.55,-.80,-.25), la_l=(-.20,-.95,.35), h_l=(-.2,-.8,.6), ua_r=(-.55,-.80,-.25), la_r=(.20,-.95,.35), h_r=(.2,-.8,.6), chest=(4,0,0), head=(-6,10,0))
HID = (0,0,-120.)

def F(S, f):
    t = f/FPS; ls = LS[min(f, NF-1)]; X, D = S["asep"], S["dedi"]; T = S["tp"]; bos, bk = S["bos"], S["bosk"]; W = S["world"]; n = 0.
    # ---- default
    for r in T+[bos, bk, D]: r.root.location = HID; r.root.rotation_euler = (0,0,0)
    for r in T+[bos, bk]: r.whistle.scale = (0,0,0)
    for r in T: r.root.scale = (.9,.9,.9); r.pose(AKI)
    bos.pose(AKI); bk.pose(AKI); D.pose(STAND); D.root.scale = (.84,)*3; D.root.parent = None
    for r, k in zip(T, ("tp","tp2","tp3")): rp.set_mouth_open(r.mouth, ls[k])
    rp.set_mouth_open(bos.mouth, ls["bos"]); rp.set_mouth_open(bk.mouth, ls["bos"]); rp.set_mouth_open(D.mouth, ls["dedi"]); rp.set_mouth_open(X.mouth, ls["asep"]*.85)
    for c in D.cheeks: c.scale = (.05,)*3
    S["kopi"].scale = (0,0,0); S["motor"].location = (SX+1.05,.35,0); S["motor"].rotation_euler = (0,0,R(28))
    for p in S["prit"]+[S["pritb"]]: p.location = HID; p.scale = (0,0,0)
    for c in S["coins"]: c[0].location = HID
    for d in S["dust"]: d[0].location = HID
    S["bantal"].location = (.88,.25,.505); S["ring"].location = HID; S["glint"].scale = (0,0,0); X.whistle.scale = (0,0,0); [setattr(w, "scale", (0,0,0)) for w in S["wands"]+S["sboss"]]; S["lid"].location = (-1.6,2.2,.05); S["lid"].rotation_euler = (0,0,0)
    S["motes"].location = (sin(t*tau/END*2)*.18, cos(t*tau/END*2)*.14, sin(t*tau/END*3)*.1)
    X.root.location = rp.ASEP_LOUNGE_LOC; X.root.rotation_euler = rp.ASEP_LOUNGE_ROT; X.play("Jomok_SideLounge", t/END*14); eyes = (0., 0.)
    S["str"].location = (0,0,0); S["bwands"][0].scale = (1,1,1); S["moon"].location = (9.3,42,22); S["moon"].rotation_euler = (R(14),0,R(13)); S["meyes"].location = (0,0,0); S["mmouth"].scale = (1.1,.3,.10); [setattr(s, "location", HID) for s in S["sweat"]]
    sky = ((.26,.12,.20),(.045,.06,.19),(.010,.014,.055),(.34,.18,.30),.5,.42); key = 210.; bosl = 0.; imp = 0.; ca = .0035; shake = 0.; roll = 0.; fs = 2.4; probe = True; volw = t*.4
    def prit(i, t0, loc, dur=.62, size=1., ob=None):
        o = ob or S["prit"][i]
        if t0-.001 <= t < t0+dur: k = pop(t, t0-.04, .2)*(1-sm(t0+dur-.12, t0+dur, t)); o.location = (loc[0]+sin(f*9.1)*.02*size, loc[1], loc[2]+cos(f*7.7)*.02*size); o.rotation_euler = (0, R(-9)+.05*sin(f*5.), 0); o.scale = (k,)*3
    HOOK = ((-.02,-4.55,1.62),(.22,.6,1.27),31.)
    # ============ HOOK
    if t < B["T1"]:
        r = T[0]; u = pop(t, B["pop0"]-.02, .34); r.root.location = (-.52,1.28,lerp(-2.3,.10,u)); talk = L["L01"][0]
        r.pose(seq(t, [(0, TPB), (.32, TPB), (.55, AKI), (1.25, AKI), (1.5, TPS)])); r.root.rotation_euler = (0,.05*sin(t*5),.12); r.whistle.scale = (1,1,1) if t < .47 else (0,0,0); prit(0, B["prit0"], (-.42,.9,2.72), .72)
        cam, tgt, fl = lv(HOOK[0], (.02,-4.05,1.58), sm(0, B["T1"], t)), HOOK[1], HOOK[2]
    # ============ MINIMARKET
    elif t < B["T2"]:
        S["motor"].location = (SX+1.30,.25,0); S["kopi"].scale = (.75,)*3; D.root.location = (SX+.42,.55,0)
        pr = B["prit1"]; r = T[0]; u = pop(t, pr-.02, .34); r.root.location = (SX-1.02,2.45 if t < B["T1c"] else .55,lerp(-2.6,.78 if t < B["T1c"] else 0,u)); r.root.rotation_euler = (0,0,.10)
        if t < B["T1b"]:
            w = cl((t-B["T1"])/(pr-B["T1"]+.05)); D.root.location = (SX+lerp(.95,.42,w),lerp(4.6,.75,w),.12*(1-sm(.35,.5,w)))
            if w < 1: D.play("Walking_A", (t-B["T1"])*1.35); D.root.rotation_euler = (0,0,R(-8))
            else: D.pose(mixp(STAND, P(ua_l=(.8,-.3,.3), la_l=(.5,-.3,1), ua_r=(-.8,-.3,.3), la_r=(-.5,-.3,1), chest=(-8,0,0), head=(0,0,-32)), sm(pr, pr+.15, t))); D.root.location = (SX+.42,.75,.16*sin(pi*cl((t-pr)/.25)))
            r.pose(TPB); r.whistle.scale = (1,)*3; prit(1, pr, (SX-.95,1.2,3.95), .62); cam, tgt, fl = (SX-.1,lerp(-7.4,-6.7,sm(B["T1"], B["T1b"], t)),1.55), (SX-.05,2.,1.82), 31.
        elif t < B["T1c"]:
            q = t-B["T1b"]; pt = P(ua_r=(-.95,.05,.15), la_r=(-1,.15,.25+.05*sin(t*22)), h_r=(-1,.1,.2), ua_l=(.6,-.4,-.7), la_l=(.1,-.8,.4), head=(-2,0,-10+20*(sin(t*3)*.3)), chest=(0,0,-6)); D.pose(mixp(STAND, pt, sm(0,.2,q))); D.root.location = (SX+.55,.6,.03*abs(sin(t*11))*ls["dedi"]); r.pose(AKI); r.whistle.scale = (1,)*3
            cam, tgt, fl = (SX+.10,lerp(-3.9,-3.6,q/2.2),1.52), (SX-.12,1.0,1.50), 32.; fs = 3.2
        else:
            q = t-B["T1c"]; r.pose(seq(q, [(0, AKI), (.25, mixp(AKI, TPS, .3)), (1.25, mixp(AKI, TPS, .3)), (1.5, TPS), (2.1, TPS), (2.3, {**TPS, "la.r": (-.10,-1,.35)}), (2.5, TPS)])); r.root.location = (SX-.72,.35-.18*sm(1.2,1.6,q),0); r.root.rotation_euler = (0,0,.10+.05*sin(t*4)); D.root.location = (SX+1.5,.7,0)
            v = sm(1.15,1.4,q); cam, tgt, fl = lv((SX-.42,-2.55,1.38), (SX-.45,-2.15,1.36), v), lv((SX-.66,.5,1.42), (SX-.70,.4,1.50), v), 36.; fs = 2.6
        probe = False
    # ============ JALAN
    elif t < B["T3"]:
        probe = False; x0 = RX-1.7; D.root.rotation_euler = (0,0,R(90)); jk = (RX,0)
        if t < B["popA"]:
            q = t-B["T2"]; x = RX-13+q*6.2; S["motor"].location = (x,-.6,.02*sin(t*31)); S["motor"].rotation_euler = (R(-5)*sm(0,.4,q),.03*sin(t*7),R(90)); [setattr(w, "rotation_euler", (q*24,0,0)) for w in S["roda"]]
            D.pose({**RIDE, "head": (-8+6*sin(t*9),0,-24*sm(.35,.5,q)+40*sm(.9,1.1,q)), "chest": (14,0,0)}); D.root.location = (x-.28,-.6,.02*sin(t*31)); cam, tgt, fl = (x+3.1-.35*q,-2.55,1.35), (x-.05,-.55,1.36), 32.; roll = R(-5); shake = .012; jk = (x+1,0)
        elif t < B["T2c"]:
            q = t-B["popA"]; r = T[1]; u = pop(t, B["popA"]-.02, .32); r.root.location = (RX,2.2,lerp(-1.9,.34,u)); r.pose(seq(q, [(0, TPB), (.35, TPB), (.6, TPS), (1.9, TPS)])); r.root.rotation_euler = (0,.06*sin(t*6),.08); r.whistle.scale = (1,)*3 if q < .3 else (0,0,0); prit(2, B["popA"]+.08, (RX-.9,1.6,2.98), .5)
            a = cl(q/.75); S["lid"].location = (RX*0+.35+1.5*a,2.2-.5*a,1.2+2.6*a-3.7*a*a); S["lid"].rotation_euler = (a*9,a*4,0); cam, tgt, fl = (RX-.15,-2.75+.35*sm(.3,1.8,q),1.45), (RX-.05,2.2,1.72), 31.; S["motor"].location = (RX-13,-.6,0)
        elif t < B["sil1_s"]:
            q = t-B["popB"]; r = T[2]; u = pop(t, B["popB"]-.02, .30); pole = RX+8.3; r.root.location = (pole+lerp(0,.62,u),3.42-.45*cl(u),.16); r.root.scale = (.9*max(.10, u if u < 1.2 else 1.2),.9*lerp(.2,1,cl(u)),.9); r.pose(seq(q, [(0, TPB), (.28, TPB), (.5, TPS), (1.9, TPS)])); r.root.rotation_euler = (0,R(6)*sin(t*5),-.05)
            cam, tgt, fl = (pole+.15,-1.35+.35*sm(.2,1.8,q),1.55), (pole+.30,3.1,1.62), 32.; jk = (pole,1)
        else:
            q = t-B["sil1_s"]; x = RX+6.; S["motor"].location = (x,-.6,0); S["motor"].rotation_euler = (0,0,0); D.root.rotation_euler = (0,0,0); D.root.location = (x,-.32,0); D.pose({**RIDE, "head": (-4,0,2.5*sin(t*30)*sm(.5,1.2,q)), "chest": (4,0,0)}); k = sm(.02,.42,q); [setattr(c, "scale", (.35+.45*k,.35+.45*k,.35+.42*k)) for c in D.cheeks]; rp.set_mouth_open(D.mouth, 0.); D.mouth.scale = (.42,1,.16)
            for r, s in ((T[1],-1),(T[2],1)): e = pop(t, B["sil1_s"]+.18+.12*(s > 0), .4); r.root.location = (x+s*lerp(2.4,.92,e),.45,-.12); r.root.rotation_euler = (0,s*R(-9),s*R(-26)); r.pose({**TPS, "head": (6,0,0)})
            cam, tgt, fl = (x+.02,lerp(-4.25,-3.75,sm(0,1.4,q)),1.72), (x,0,1.60), 34.; jk = (x,0)
        a, b = S["jk"]; a.location = (jk[0]-1.3,jk[1]-4.2,3.1); a.rotation_euler = (Vector((jk[0],1.2,1.2))-a.location).to_track_quat('-Z','Y').to_euler(); b.location = (jk[0]+2.8,jk[1]+3.2,3.4); b.rotation_euler = (Vector((jk[0],.3,1.3))-b.location).to_track_quat('-Z','Y').to_euler()
    # ============ BOS
    elif t < B["T5c"]:
        bosl = 1.; S["str"].location = HID; sky = ((.62,.17,.10),(.20,.055,.17),(.030,.014,.070),(.70,.24,.20),.35,.36); BY = 20.; BZ = -9.; bos.root.location = (0,BY,BZ); br = .05*sin(t*2.2)
        if t < B["T3b"]:
            q = t-B["T3"]; u = 1-(1-cl((q+.10)/.80))**3; bos.root.location = (-2.9,BY,lerp(-19,BZ+1.2,u)+.25*abs(sin(q*5))*(1-u)); bos.whistle.scale = (1,)*3 if q < 1.6 else (0,0,0); bos.pose(seq(t, [(B["T3"], AKI), (L["L07"][0]-.15, AKI), (L["L07"][0]+.2, MOONP), (L["L07"][1]-.9, {**MOONP, "la.l": (.8,-.1,.8)}), (L["L07"][1], MOONP)])); shake = .05*(1-u)+.02*ls["bos"]
            prit(0, B["T3"]+1.0, (-1.2,BY-4,15.2), .62, 6, S["pritb"]); c2 = L["L07"][0]+1.05; S["meyes"].location = (-.25*sm(c2-.5,c2,t),0,-.15)
            if t < c2: cam, tgt, fl = (0,lerp(-5.4,-4.9,sm(0,2.5,q)),1.5), (.2,18,8.2), 25.
            else: v = sm(c2,B["T3b"],t); cam, tgt, fl = (.2,4.2,3.4), (1.1,20,9.3+.3*v), 27.+1.2*v; roll = R(-3); probe = False
            if t >= P7: v = sm(P7,P7+.12,t); cam, tgt, fl = (.2,4.2,3.4), (-1.75,20,8.7), 35.+1.5*sm(P7,B["T3b"],t); roll = R(4)
        elif t < B["T3c"]:
            q = t-B["T3b"]; k = sm(.42,.85,q); bos.root.location = HID; S["moon"].location = (9.3+sin(t*42)*.10*(1-k),42,22-9.5*k); S["moon"].rotation_euler = (R(20),0,R(10)+.04*sin(t*40)); S["mmouth"].scale = (1.25+.2*sin(t*38),.3,.95); S["meyes"].location = (.22*cos(t*5),0,-.12)
            for i, s in enumerate(S["sweat"]): y = (q*1.5+i*.45) % 1.; s.location = ((2.5 if i else -2.35)+(.3*y if i else -.3*y),-3.05,2.2-2.2*y)
            cam, tgt, fl = (0,4.2,3), (9.3,42,21.6), 92.; probe = False; fs = 8
        elif t < B["sil2_s"]:
            q = t-B["T3c"]; bos.root.location = (-1.9,19,BZ+.5); S["bwands"][0].scale = (0,0,0); bos.pose(seq(q, [(0, AKI), (.22, DOWNP), (1.9, DOWNP), (2.1, {**DOWNP, "la.r": (-.25,-.8,.5)}), (2.3, DOWNP), (4, DOWNP)])); shake = .035*ls["bos"]+.08*math.exp(-q*6)
            w8 = t < P8; bos.root.location = (7.4,19,BZ-.5) if w8 else (-1.9,19,BZ+.5); bos.root.rotation_euler = (0,0,R(-20) if w8 else 0); cam, tgt, fl = lv((-1.75,-3.75,3.25), (-1.55,-3.40,3.05), sm(0,2.6,q)), (1.75,4.2,1.05), 23.
            if t >= P8: cam, tgt, fl = (.2,3.6,2.3), (-1.5,19,7.6), 33.+2*sm(P8,B["sil2_s"],t); roll = R(-4); probe = False; shake *= 1.5
        elif t < B["T4b"]:
            q = t-B["sil2_s"]; o = sm(B["eye"]-.02, B["eye"]+.18, t); eyes = (o, 0.); c = (S["eye"]["L"]+S["eye"]["R"])/2; dr = S["fdir"]; v = sm(B["eye"]+.3, B["T4b"], t); d = lerp(1.55,1.95,v)-.12*sm(0,.9,q); up = Vector((0,0,-.10)); cam = tuple(c+dr*d+Vector((0,-.15,.06))); tgt = tuple(c+up*.6); fl = 42.; fs = 2.8; probe = False; bosl = .35; key = 150.
            ey = S["eye"]["L"]+dr*.15; k = sm(B["eye"]+.05, B["eye"]+.16, t)*(1-sm(B["eye"]+.35, B["eye"]+.62, t)); S["glint"].location = ey; S["glint"].rotation_euler = (0,.5+t,0); S["glint"].scale = (k,)*3
        elif t < B["T4c"]:
            q = t-B["T4b"]; bos.pose({**patp(t), "head": (-3,0,14*sin(t*tau*1.3))}); bos.root.location = (0,20,BZ+1.8); S["bwands"][0].scale = (0,0,0); [setattr(s, "scale", (1,)*3) for s in S["sboss"]]
            for i, r in enumerate(T): r.root.location = ((-1.22,0.0,1.22)[i],5.55,0); r.pose(patp(t+.13*i+.07)); r.root.rotation_euler = (0,0,(.12,0,-.12)[i])
            cam, tgt, fl = (.0,lerp(.55,.75,q/1.3),2.05), (0,9,3.35), 20.5; probe = True
        elif t < B["T4d"]:
            S["bwands"][0].scale = (0,0,0); bos.root.location = (0,20,BZ+1.); bos.pose(mixp({**SHY, "head": (-2,0,8)}, {**SHY, "head": (3,0,-14)}, sm(B["T4c"]+.5, B["T4c"]+.9, t))); bos.root.rotation_euler = (0,0,.08*sin(t*3)); [setattr(s, "scale", (1.2,1.2,1.2+.3*sin(t*9))) for s in S["sboss"]]
            cam, tgt, fl = (0,4.2,4.2), (0,20,5.6), 33.; probe = False; fs = 5
        elif t < B["T5"]:
            q = t-B["T4d"]; X.root.location = (.05,.12,.45); X.root.rotation_euler = (0,0,R(6)); X.pose(seq(q, [(0, SIT), (.35, SIT), (.75, SITP), (4, SITP)])); eyes = (.62,.62); bos.pose({**SHY, "head": (0,0,0)}); bos.root.location = (-3.4,22,BZ+1.); S["bwands"][0].scale = (0,0,0); cam, tgt, fl = (.55,lerp(-3.75,-3.45,q/3),1.62), (.50,.6,1.52), 31.; fs = 3.
        else:
            q = t-B["T5"]; X.root.location = (-.35,.25,.45+.25*sin(pi*cl(q/.3))); X.root.rotation_euler = (0,0,R(158)); eyes = (.62,.62); [setattr(w, "scale", (1,)*3) for w in S["wands"]]; blow = t < L["L12"][0]-.05; S["bwands"][0].scale = (0,0,0)
            X.pose(mixp(P(ua_l=(.8,-.3,.7), la_l=(.25,-.2,1), h_l=(.2,-.2,1), ua_r=(-.8,-.3,.7), la_r=(-.25,-.2,1), h_r=(-.2,-.2,1), head=(-10,0,0)), mundur(t), sm(L["L12"][0]-.3, L["L12"][0], t))); X.whistle.scale = (1,)*3 if blow else (0,0,0); prit(3, B["prit2"], (-1.42,.6,2.36), .75)
            w0 = B["prit2"]+.65; v = sm(w0, B["sil3_s"]-.1, t); by = lerp(17.,27.,v); bos.root.location = (1.2+.25*sin(t*6)*(v < 1),by,BZ+.35*abs(sin((t-w0)*pi/.62))*(0 < v < 1)); 
            if 0 < v < 1: bos.play("Walking_A", -(t-w0)*.8)
            else: bos.pose({**SHY, "head": (-2,0,0)} if v <= 0 else AKI)
            cam, tgt, fl = (-1.15,-4.3,2.35), (.05,8,lerp(3.9,4.1,v)), 27.; [setattr(s, "scale", (1,)*3) for s in S["sboss"]]
            if t >= B["sil3_s"]:
                q3 = t-B["sil3_s"]; k = t*tau*2.1; wob = R(10)*sin(q3*7.)*sm(0,.3,q3); fq = max(0, t-B["fall"]); g = P(ua_l=(1,.55*cos(k),.75*sin(k)), la_l=(.7,.7*cos(k),.9*sin(k)), h_l=(.7,.7*cos(k),.9*sin(k)), ua_r=(-1,-.55*cos(k),-.75*sin(k)), la_r=(-.7,-.7*cos(k),-.9*sin(k)), h_r=(-.7,-.7*cos(k),-.9*sin(k)), ul_l=(.1,-.7*sm(.2,.6,q3),-1), head=(-8,0,0))
                bos.pose(g); bos.root.location = (1.2,27+fq*5,BZ+.4-22*fq*fq); bos.root.rotation_euler = (-R(8)*sm(0,.4,q3)-wob*.5-1.25*fq,wob*.6,0); X.pose(P(**HIPL, ua_r=(-.8,-.45,-.1), la_r=(-.3,-1,.3), h_r=(-.2,-1,.3), head=(-6,0,0)))
                cam, tgt, fl = lv(cam, (-1.0,-3.9,2.3), sm(0,1,q3)), lv(tgt, (.25,8,4.05), sm(0,1,q3)), 28.+1.5*sm(0,1,q3)
            if t >= B["boom"]:
                p = t-B["boom"]; bos.root.location = HID; shake = .20*math.exp(-p*3.2); imp = 1. if p < .07 else 0.; ca = .0035+.03*math.exp(-p*3); sky = ((1.,.42,.14),(.34,.10,.17),(.045,.02,.075),(.95,.42,.25),.3,.42)
                e = 1-math.exp(-p*3.4)
                for o, a, z in S["dust"]: rr = e*11*z; o.location = (1.2+cos(a)*rr,31+sin(a)*rr*.5,-3.0+7.5*e*z*abs(sin(a*1.5+z))+1.5*p); q4 = 2.7*e*z*(1-.45*sm(.5,1.1,p)); o.scale = (q4,q4,q4*.9)
                rr = 1+26*e; S["ring"].location = (1.2,30,1.5); S["ring"].rotation_euler = (R(76),0,0); q5 = rr*(1-sm(.5,.85,p)); S["ring"].scale = (q5,q5,max(.01, 14*(1-sm(.1,.8,p))))
    # ============ STOP + ENDING
    else:
        sky = ((.62,.26,.18),(.12,.085,.23),(.016,.018,.065),(.62,.30,.28),.45,.42)
        if t < B["T6"]:
            q = t-B["T5c"]; X.root.location = (-.05,.25,.45); X.root.rotation_euler = (0,0,R(8)); X.pose(mixp(P(**HIPL, ua_r=(-.55,-.7,.1), la_r=(-.15,-.55,1), h_r=(-.1,-.35,1), head=(2,0,0)), P(**HIPL, ua_r=(-.55,-.7,-.05), la_r=(-.15,-.75,.9), h_r=(-.1,-.6,.9), head=(8,-5,0)), sm(.2,.45,q))); eyes = (.5,.5)
            cam, tgt, fl = (.05,lerp(-3.35,-3.05,q/1.6),1.92), (.0,.25,1.80), 36.; probe = False
            for o, x, y, a, sp, dl in S["coins"]: z = 3.9+dl*4-(q+.35)*3.6; o.location = (x*.8,y*.7+.6,z) if z > .05 else HID; o.rotation_euler = (a+q*sp,q*sp*.7,a)
        else:
            q = t-B["T6"]; l15 = L["L15"][0]-.12
            if t < l15:
                nud = sin(cl((t-L["L14"][0]-.1)/1.3)*pi*4)*.05*(t < L["L14"][0]+1.5); pas = sm(L["L14"][1]-.95, L["L14"][1]-.7, t); bk.root.location = (1.86+nud,.80,0); bk.root.rotation_euler = (0,0,R(-30)); bk.pose(mixp(FIX, {**FIX, "head": (-8,8,0), "ua.r": (-.75,-.5,.1), "la.r": (-.2,-.5,1), "h.r": (0,-.4,1)}, pas)); S["bantal"].location = (.88+nud*.8,.25,.505)
                cam, tgt, fl = lv((1.22,-3.75,1.78), (1.20,-3.45,1.72), q/3.2), (1.16,.6,1.28), 32.; fs = 3.
            else:
                u = sm(B["T7"], END, t); dk = cl((t-B["T7"]-.42)/.62)**1.6; bk.root.location = (1.80+2.4*dk,.72,.07*abs(sin(t*26))*(0 < dk < 1)) if dk < 1 else HID; bk.root.rotation_euler = (0,R(6)*(dk > 0),R(-18)+R(75)*sm(0,.2,dk)); bk.pose(BEG)
                o = sm(B["T7"]+.05, B["T7"]+.17, t)*(1-sm(END-.42, END-.12, t)); eyes = (o, o); c1 = ((1.02,-3.75,1.50),(1.04,.6,1.30),32.); v = sm(B["T7"]+.45, END-1/FPS, t); cam, tgt, fl = lv(c1[0], HOOK[0], v), lv(c1[1], HOOK[1], v), lerp(c1[2], HOOK[2], v)
                z = sm(B["T7"]+.55, END-1/FPS, t); sky = tuple(lv(a, b, z) if isinstance(a, tuple) else lerp(a, b, z) for a, b in zip(sky, ((.26,.12,.20),(.045,.06,.19),(.010,.014,.055),(.34,.18,.30),.5,.42)))
    # ---- terapkan
    rp.set_eyelids(X.lids, *eyes); ho, mi, ze, cc, st, ib = sky
    W["ibl_str"].default_value = ib; W["sky_els"][0].color = (*ho,1); W["sky_els"][1].color = (*mi,1); W["sky_els"][2].color = (*ze,1); W["cld_col"].default_value = (*cc,1); W["star_gain"].default_value = st; W["cld_w"].default_value = 1.2*sin(t*pi/END)
    S["l"]["key"].data.energy = key; S["bant"].data.energy = 0 if t < B["T6"] else 95*(1-sm(B["T7"]+.5, END-.1, t)); [setattr(l.data, "energy", e*bosl) for l, e in zip(S["bl"], (6500,24000,26000))]; S["comp"]["impact"].default_value = imp; S["comp"]["lens"].inputs["Dispersion"].default_value = ca; S["probe"].hide_render = not probe
    S["cam"].location = tuple(a+shake*b for a, b in zip(cam, (sin(f*13.7),0,cos(f*17.3)))); v4.look_at(S["cam"], tgt, roll); S["cd"].lens = fl; S["cd"].dof.aperture_fstop = fs; S["cd"].dof.focus_distance = max(.4, (Vector(tgt)-Vector(cam)).length)

def bake(S):
    b = Bake(NF); X = S["asep"]
    for r in S["tp"]+[S["bos"], S["bosk"], S["dedi"], X]: b.rig(r); b.obj(r.root); b.obj(r.mouth); hasattr(r, "whistle") and b.obj(r.whistle)
    for o in S["dedi"].cheeks+[S["kopi"], S["motor"], S["lid"], S["moon"], S["meyes"], S["mmouth"], S["cam"], S["ring"], S["glint"], S["motes"], S["pritb"], S["str"], S["bantal"]]+S["bwands"]+S["roda"]+S["prit"]+S["sweat"]+S["sboss"]+S["wands"]+S["jk"]+[c[0] for c in S["coins"]]+[d[0] for d in S["dust"]]: b.obj(o)
    for s in "LR": [b.obj(X.lids[s][k], True) for k in ("lid","rim","sleep_lash")]
    W = S["world"]; b.add(W["ibl_str"], "default_value"); b.add(W["cld_w"], "default_value"); b.add(W["star_gain"], "default_value"); b.add(W["cld_col"], "default_value", 4); [b.add(e, "color", 4) for e in W["sky_els"]]
    for l in [S["l"]["key"], S["bant"]]+S["bl"]: b.add(l.data, "energy")
    b.add(S["comp"]["impact"], "default_value"); b.add(S["comp"]["lens"].inputs["Dispersion"], "default_value"); b.add(S["probe"], "hide_render"); b.add(S["cd"], "lens"); b.add(S["cd"].dof, "aperture_fstop"); b.add(S["cd"].dof, "focus_distance")
    for f in range(NF): F(S, f); b.snap(f)
    l7 = L["L07"][0]+1.05; l15 = L["L15"][0]-.12
    cuts = sorted(math.ceil(x*FPS-1e-6) for x in [B[k] for k in ("T1","T1b","T1c","T2","popA","T2c","sil1_s","T3","T3b","T3c","sil2_s","T4b","T4c","T4d","T5","boom","T5c","T6")]+[l7, l15, P7, P8]); return b.write(cuts), cuts
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--mode", default="kf"); ap.add_argument("--frames", default=""); ap.add_argument("--w", type=int, default=1080); ap.add_argument("--samples", type=int, default=16); ap.add_argument("--out", default=str(EP/"Output/QC")); ap.add_argument("--save", action="store_true")
    a = ap.parse_args(sys.argv[sys.argv.index("--")+1:]); t0 = time.time(); S = build(a.w, a.samples); print(f"BUILD {time.time()-t0:.1f}s", flush=True); nk, cuts = bake(S); print(f"BAKE {nk} keys {time.time()-t0:.1f}s cuts={cuts}", flush=True); sc = S["sc"]; out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.save: bpy.ops.file.make_paths_relative() if False else None; bpy.ops.wm.save_as_mainfile(filepath=str(EP/"Blender/Asep_Ep2_JuruParkir.blend"))
    if a.mode == "range": s, e = map(int, a.frames.split("-")); fr = range(s, e)
    else: fr = [int(x) for x in a.frames.split(",")]
    if a.mode == "range": sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 96
    for i, f in enumerate(fr):
        p = out/f"f_{f:05d}.{'jpg' if a.mode == 'range' else 'png'}"
        if a.mode == "range" and p.exists() and p.stat().st_size > 20000: continue
        t1 = time.time(); sc.frame_set(f); tmp = out/f"_tmp_{f:05d}{p.suffix}"; sc.render.filepath = str(tmp); bpy.ops.render.render(write_still=True); tmp.replace(p)
        if a.mode != "range" or i % 24 == 0: print(f"[F] {f} {time.time()-t1:.2f}s  total {time.time()-t0:.0f}s", flush=True)
