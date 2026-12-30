"""Panggung Part 3: B (Pos Kopi Bang Asep, subuh/malam) | A (kantor garasi malam & Sabtu pagi) + Bang Asep (Master Rig, baca saja) + tamu penagih."""
import sys; from pathlib import Path
P2 = Path(__file__).resolve().parents[2]/"Part-02/Blender"; sys.path[:0] = [str(P2), str(Path(__file__).resolve().parent)]
from set_p02 import *; from sb01_set import _dress, _collar, _face, _m
import sb01_core as core
T3 = Path(__file__).resolve().parent/"tex"
def tx(name, file, rough=.6, em=0., alpha=False):
    if name in _m: return _m[name]
    m = mat(name, rough=rough); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(T3/file), check_existing=True); nt.links.new(t.outputs[0], b.inputs["Base Color"])
    if em: nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = em
    if alpha: nt.links.new(t.outputs[1], b.inputs["Alpha"]); m.surface_render_method = 'DITHERED'; b.inputs["Metallic"].default_value = .7; b.inputs["Roughness"].default_value = .4
    return m
class Asep(Char):
    """Bang Asep asli dari Studio/Master-Rigs/Master_Asep.blend (disalin ke adegan, berkas master tidak disentuh)"""
    def __init__(s, scale=.90):
        with bpy.data.libraries.load(str(ROOT/"Studio/Master-Rigs/Master_Asep.blend"), link=False) as (a, b): b.collections = ["CHAR_Asep"]
        col = b.collections[0]; bpy.context.scene.collection.children.link(col); O = list(col.all_objects); f = lambda k: next(o for o in O if k in o.name)
        s.name = "Asep"; s.sc = scale; s.root = empty("Asep"); s.arm = next(o for o in O if o.type == 'ARMATURE'); s.arm.parent = s.root; s.arm.location = (0,0,0); s.objs = {o.name.split(".")[0].split("_")[-1]: o for o in O if o.type == 'MESH' and o.name.startswith("Protagonist")}
        for o in O:
            if "Backpack" in o.name or o.name.startswith("Icosphere"): o.hide_render = True
        s.arm.animation_data_clear(); B = s.arm.data.bones; s.L = {b: B[b].matrix_local.copy() for b in core.BONES}; s.par = {b: (B[b].parent.name if B[b].parent else None) for b in core.BONES}; s.rel = {b: (s.L[s.par[b]].inverted() @ s.L[b] if s.par[b] else s.L[b].copy()) for b in core.BONES}
        for pb in s.arm.pose.bones: pb.rotation_mode = 'QUATERNION'
        s.q = {}; s.l = {}; s.ctrl = f("_Ctrl"); s.m_parts = [f(k) for k in ("_LipRim", "_Cavity", "_Tongue", "_Teeth")]; s.lids = {sd: dict(lid=f("Eyelid_"+sd), rim=f("EyelidRim_"+sd), sleep_lash=f("SleepLash_"+sd)) for sd in "LR"}
        for sd in "LR": s.lids[sd]["lid"] = next(o for o in O if o.name.split(".")[0] == "Eyelid_"+sd)
        lm = mat("Asep_bibir", tuple(x*.64 for x in s.skin()), .82, spec=.18); s.m_parts[0].data.materials.clear(); s.m_parts[0].data.materials.append(lm); s.set(0,0); s.mouth(0); s.eyes(0)
    def set(s, x, y, deg=0, z=0): super().set(x, y, deg, z); s.root.scale = (s.sc,)*3; s.W = s.W @ Matrix.Scale(s.sc, 4); s.Wi = s.W.inverted()
def sample_jomok(ch, names):
    """aksi rebahan Asep (rig_and_props_v3) -> CLIPS"""
    rp.create_all_jomok_actions(); ad = ch.arm.animation_data or ch.arm.animation_data_create()
    for n in names:
        a = bpy.data.actions[n]; ad.action = a; ad.action_slot = a.slots[0]; f0, f1 = map(int, a.frame_range); out = []
        for i in range(f0, f1+1): bpy.context.scene.frame_set(i); out.append(({b: ch.arm.pose.bones[b].rotation_quaternion.copy() for b in core.BONES}, {b: ch.arm.pose.bones[b].location.copy() for b in core.BONES}))
        core.CLIPS[n] = out
    ch.arm.animation_data_clear()
def glb(file, loc, rz=0, h=None, parent=None):
    """impor GLB (baca saja), diletakkan di dasar & diskalakan ke tinggi h"""
    b4 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(AV/"Assets/CC0-Models"/file)); new = [o for o in bpy.data.objects if o not in b4]; bpy.context.view_layer.update(); P = [o.matrix_world @ V(c) for o in new if o.type == 'MESH' for c in o.bound_box]; lo, hi = [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]; k = h/(hi[2]-lo[2]) if h else 1; e = empty("GLB_"+file, loc, parent); e.rotation_euler = (0,0,R(rz)); g = empty("GLBi", (-k*(lo[0]+hi[0])/2, -k*(lo[1]+hi[1])/2, -k*lo[2]), e); g.scale = (k,)*3
    for o in new:
        if o.parent is None: o.parent = g
    return e
def pagar_kawat(y, x0, x1, z1=2.1):
    w, h = x1-x0, z1-.08; c = card("PagarKawat", w, h, ((x0+x1)/2,y,.08+h/2), tx("Kawat", "kawat.png", alpha=True), rot=(R(90),0,0)); k = 1.15
    for i, (u, v) in enumerate([(0,0),(w*k,0),(w*k,h*k),(0,h*k)]): c.data.uv_layers.active.data[i].uv = (u, v)
    g = mat("TiangPagar", (.30,.34,.33), .45, .7); n = int(w/1.6)+1; [cyl("Tgk", .030, z1+.1, (x0+w*i/n,y,(z1+.1)/2), g, v=16) for i in range(n+1)]; [cyl("Tgk", .018, w, ((x0+x1)/2,y,z), g, rot=(0,R(90),0), v=12) for z in (.08,z1)]; return c
def mobil_hitam(p, deg):
    """mobil gelap paman: hidung = +X lokal; pelat W 1417 AR"""
    e = empty("MobilAris", p); e.rotation_euler = (0,0,R(deg)); c = mat("CatHitam", (.008,.009,.012), .14, .2, coat=1.); k = mat("Hitam", (.018,.018,.022), .45); kc = mat("KacaMobil", (.02,.03,.04), .05, coat=1.); box("Mb1", (4.3,1.80,.62), (0,0,.62), c, e, bev=.16, seg=5); box("Mb2", (2.5,1.56,.62), (-.35,0,1.18), kc, e, bev=.22, seg=5); box("Mb2b", (2.0,1.50,.10), (-.35,0,1.48), c, e, bev=.05, seg=3); box("Mb3", (.06,1.1,.22), (2.14,0,.62), k, e, bev=.02); [cyl("Mb4", .34, .22, (x,y,.34), k, e, rot=(R(90),0,0), v=36) for x in (-1.35,1.35) for y in (-.82,.82)]; [cyl("Mb5", .20, .24, (x,y,.34), mat("Velg", (.28,.29,.30), .4, .8), e, rot=(R(90),0,0), v=24) for x in (-1.35,1.35) for y in (-.82,.82)]
    box("Pelat", (.02,.46,.13), (2.17,0,.42), mat("PelatHitam", (.012,.012,.014), .4), e, bev=.004); im = TEX  # huruf pelat dibaca di rekaman HP
    L = [sph("Lampu", .13, (2.10,s*.66,.68), mat("LampuJauh", (1.,.93,.78), .3, em=60.), e, scale=(.35,1.2,.75)) for s in (-1,1)]; return e, L
def pos_kopi(malam=False):
    """SET B: dipan Z .45, pagar Y 1.40, tiang HP (-.90,.95,1.65), sandal & es kopi di atas zona subtitel"""
    S = Set(); wd = wood("KayuPos", (.58,.40,.26), 1.2); wdk = wood("KayuTua", (.36,.22,.15), 1.1); asp = pbr("AspalBasah", "asphalt_02", 1/2.2, wet_puddles=True, puddle_threshold=.47, tint=(.75,.78,.85)); mud = pbr("TanahPos", "brown_mud_leaves_01", 1/1.4, tint=(.62,.58,.56), rough_mul=.6); blk = mat("Hitam", (.018,.018,.022), .45); chrome = mat("Krom", (.72,.74,.76), .18, 1.)
    box("TanahPos", (12,7,.05), (0,-1.9,-.03), mud, bev=0, world_uv=True); box("JalurBelakang", (16,6.4,.05), (0,4.75,-.02), asp, bev=0, world_uv=True)
    D = S.dipan = empty("DipanAsep", (.10,.05,0)); [box("Dp1", (2.3,.115,.035), (0,-.42+.122*i,.432), wd, D, bev=.006) for i in range(8)]; [box("Dp2", (.07,.07,.42), (sx*1.08,sy*.42,.21), wdk, D, bev=.008) for sx in (-1,1) for sy in (-1,1)]; box("Dp3", (2.3,.04,.10), (0,-.47,.38), wdk, D, bev=.006); [box("Dp4", (.06,.06,1.02), (x,.52,.51), wdk, D, bev=.006) for x in (-1.08,0,1.08)]; [box("Dp5", (2.3,.03,.10), (0,.50,z), wd, D, bev=.006) for z in (.68,.86,1.00)]
    box("Bantal", (.42,.62,.13), (.80,.0,.51), mat("KainBantal", (.60,.16,.14), .92), bev=.06, seg=5); box("Sarung", (.95,.80,.012), (-.55,.03,.457), mat("KainSarung", (.10,.22,.20), .95), bev=.004); [box("SarungG", (.03,.80,.013), (-.95+.16*i,.03,.458), mat("GarisSarung", (.70,.55,.20), .95), bev=0) for i in range(6)]
    # tiang + atap seng + lentera + HP tua
    [box("TiangPos", (.10,.10,2.65), (x,y,1.32), wdk, bev=.01) for x, y in ((-.90,1.02),(1.55,1.02),(-1.75,-.95),(1.75,-.95))]; at = pbr("Seng", "rust_coarse_01", 1/1.5, tint=(.50,.60,.62), rough_mul=.9); box("AtapPos", (4.0,2.7,.035), (.1,.05,2.72), at, rot=(R(7),0,0), bev=0, world_uv=True); box("LisAtap", (4.0,.05,.12), (.1,-1.27,2.53), wdk, bev=.006)
    LN = S.lentera = empty("Lentera", (.18,-.30,2.02)); cyl("Ln0", .006, .55, (0,0,.38), blk, LN, v=8); cone("Ln1", .10, .03, .07, (0,0,.13), blk, LN); cyl("Ln2", .062, .16, (0,0,.02), glass("KacaBening"), LN, v=24); S.api = sph("Ln3", .034, (0,0,.0), mat("ApiLentera", (1.,.55,.18), .4, em=26.), LN, scale=(1,1,1.6), seg=16); cyl("Ln4", .078, .035, (0,0,-.08), blk, LN)
    H = S.hp = empty("HPTiang", (-.90,.955,1.62)); H.rotation_euler = (R(6),0,0); box("Ht1", (.150,.020,.280), (0,0,0), mat("HpTua", (.05,.05,.055), .35, coat=.4), H, bev=.014, seg=4); S.rek = card("Ht2", .132, .251, (0,-.0115,0), tx("Rekaman", "rekaman.png", .25, 1.1), H, rot=(R(90),0,0)); [box("Ht3", (.19,.028,.022), (0,-.001,z), mat("KaretHP", (.70,.42,.05), .6), H, bev=.006) for z in (-.118,.118)]; sph("Ht4", .007, (.055,-.013,.130), mat("LedMerah", (1.,.05,.03), .4, em=10.), H, seg=10)
    # sandal swallow di sandaran + es kopi
    S.sandal = [rp.build_sandal_jepit_3d(f"Sandal{i}", .92) for i in (0, 1)]
    for i, o in enumerate(S.sandal): o.location = (-.60+.235*i,.505,1.10); o.rotation_euler = (R(90),0,R(0))
    m = empty("MejaKecil", (-1.18,-.52,0)); cyl("Mk1", .25, .035, (0,0,.555), wd, m, v=36); leg4("Mk2", .13, .13, .54, wdk, m, .04); S.es = glb("EsKopi.glb", (-1.14,-.56,.573), 20, .24)
    # tabung gas 3 kg hijau + galon (yang dijaga HP tiang)
    g = S.gas = empty("TabungGas", (-1.32,.92,0)); gm = mat("HijauMelon", (.18,.48,.10), .38, coat=.5); sph("Tg1", .165, (0,0,.20), gm, g, scale=(1,1,1.05)); cyl("Tg2", .10, .05, (0,0,.03), gm, g); tor("Tg3", .095, .014, (0,0,.415), gm, g); [cyl("Tg4", .010, .07, (.09*math.cos(a),.09*math.sin(a),.38), gm, g, v=10) for a in (.5,2.6,4.7)]; cyl("Tg5", .022, .06, (0,0,.39), mat("Kuningan", (.80,.56,.20), .22, 1.), g)
    q = empty("Galon", (-1.72,.80,0)); cyl("Gl0", .17, .36, (0,0,.18), mat("DispenserPutih", (.80,.80,.76), .4), q, v=36); cyl("Gl1", .135, .30, (0,0,.52), mat("GalonBiru", (.12,.38,.62), .12, coat=1.), q, v=36); cone("Gl2", .135, .05, .09, (0,0,.71), mat("GalonBiru", (0,0,0)), q)
    # etalase kopi sachet + termos + plang + ban
    R_ = empty("RakKopi", (1.62,.55,0)); box("Rk1", (.62,.42,.92), (0,0,.46), wd, R_, bev=.01); cyl("Rk2", .072, .33, (.12,.0,1.09), mat("TermosMerah", (.62,.08,.05), .3, coat=.6), R_, v=30); [box("Rk3", (.055,.006,.13), (-.24+.065*(i % 6),-.14+.0*i,1.55-.16*(i//6)), mat(f"Saset{i%4}", [(.62,.10,.06),(.10,.28,.12),(.72,.50,.08),(.28,.12,.06)][i%4], .35, coat=.6), R_, bev=.002) for i in range(18)]; [box("Rk4", (.42,.008,.008), (-.08,-.14,1.62-.16*i), blk, R_, bev=0) for i in range(3)]
    card("PlangPos", 1.02, .52, (.55,-1.31,2.30), tx("PlangPos", "pos.png", .7), rot=(R(90),0,0)); [cyl("PlTali", .004, .16, (x,-1.29,2.62), blk, v=6) for x in (.15,.95)]; [roda(f"BanP{i}", (2.15,-.30,.10+.19*i)) for i in range(3)]; card("PlangTambal", .56, .40, (2.12,-.62,.86), tx("PlangTambal", "tambal.png", .7), rot=(R(84),0,R(-8)))
    pagar_kawat(1.40, -6, 6); gb = pbr("TembokGarasi", "painted_plaster_wall", 1/1.8, tint=(.62,.66,.62)); box("GarasiBlk", (16,.2,3.6), (0,7.2,1.8), gb, bev=0, world_uv=True); box("PintuBlk", (.95,.08,2.05), (-1.6,7.06,1.02), mat("PintuToskaTua", (.05,.16,.15), .5), bev=.01); box("RolBlk", (2.8,.06,2.5), (1.7,7.07,1.25), mat("RolDor", (.26,.28,.28), .5, .6), bev=0); [box("RolBlkG", (2.8,.03,.02), (1.7,7.03,.12+.17*i), mat("RolDorG", (.14,.15,.15), .6), bev=0) for i in range(14)]
    cap = sph("LampuBlk", .09, (-1.6,6.98,2.45), mat("BohlamBlk", (1.,.72,.40), .4, em=16.)); [box("Dos", (.5,.4,.36), (3.6+.1*i,6.5,.18+.36*i), mat("Kardus", (.42,.28,.16), .9), rot=(0,0,R(8*i)), bev=.01) for i in range(3)]
    for x, y, r, s in ((-4.6,-.6,30,1.7),(4.5,.3,200,1.9)):
        try: cc0("tree_small_02_ringan", (x,y,0), r, s)
        except Exception as ex: print("dilewati pohon", ex)
    [cc0("grass_medium_01", (x,y,0), r, .9) for x, y, r in ((-2.4,.9,0),(2.7,1.0,90),(-2.3,-1.5,40))]
    S.L = {"lentera": light('POINT', "CahayaLentera", (.18,-.34,2.0), kelvin(3000), 34, .10), "kunci": light('AREA', "IsiLentera", (.55,-1.55,1.95), kelvin(3300), 20, .7, (.45,.0,.85)), "subuh": light('AREA', "LangitSubuh", (-2.2,-2.6,3.2), kelvin(9500), 60, 2.6, (0,.2,.8)), "rim": light('AREA', "RimSubuh", (1.2,2.6,2.6), (.62,.56,1.), 55, 1.4, (.2,0,.9)), "belakang": light('POINT', "CahayaBlk", (-1.6,6.6,2.3), kelvin(3200), 70, .2)}
    S.cone = c12.build_volumetric_light_cone("KerucutLentera", .10, .85, 1.5, (1.,.62,.30), .09, location=(.18,-.30,1.98)); S.bg = sky("kiara_1_dawn", .42, .9); return S
def suasana(S, malam):
    """subuh <-> malam 23:14 (kilas balik lampu jauh); dipanggil tiap frame, energi & langit di-bake"""
    k = S.L; k["subuh"].data.energy = 10 if malam else 60; k["rim"].data.energy = 14 if malam else 55; S.bg.inputs[1].default_value = .035 if malam else .42
# ---------------------------- SET A pagi
def kantor_pagi():
    K = build(rain=False); sky("spruit_sunrise", .55, .8)
    for n in ("amber","amberFill","siluet","desk","moon","moon2","jalan0","jalan1"): K.L[n].data.energy = 0
    for o in (K.bulb, K.cone, K.deskbulb): o.hide_render = True
    for o in bpy.data.objects:
        if o.name.startswith("TgB"): o.hide_render = True
    K.L["sun"] = light('AREA', "MatahariSabtu", (-5.2,.9,3.9), kelvin(4900), 900, .7, (.1,2.7,.9)); K.L["langitB"] = light('AREA', "LangitB", (-2.3,2.3,1.75), kelvin(7000), 48, 1.6, (.4,2.6,1.2)); K.L["langitT"] = light('AREA', "LangitT", (2.3,2.4,1.85), kelvin(6500), 40, 1.3, (0,2.6,1.2)); K.L["atas"] = light('AREA', "PantulPagi", (0,1.9,2.95), DAY, 34, 2.4, (0,2.3,0)); K.L["muka"] = light('AREA', "MukaPagi", (-.5,1.0,2.2), DAY, 20, 1.0, (.1,2.9,1.5)); return K
def tamu(name, kemeja, jaket=None, kepala=(.03,.025,.022), topi=None, tint=(.74,.58,.48)):
    c = Char(name, "Protagonist_A.glb", drop=("Backpack","Glasses"), head="Protagonist_B.glb"); c.hair(kepala, brow=.75, tint=tint); _dress(c, kemeja, (.05,.055,.07), .52 if not jaket else .64); _collar(c, tuple(min(1, x*1.15) for x in kemeja)); _face(c, "asep", mouth=False)
    c.attach("chest", box("Idc"+name, (.10,.008,.14), (0,0,0), mat("KartuId", (.86,.88,.88), .4), bev=.004), (.0,-.318,.92)); c.attach("chest", box("Tali"+name, (.018,.006,.24), (0,0,0), mat("TaliId", (.70,.10,.06), .6), bev=0), (0,-.312,1.10)); return c
def amplop_merah(): e = empty("AmplopMerah"); box("Am1", (.34,.218,.010), (0,0,0), mat("KertasMerah", (.40,.02,.016), .6), e, bev=.002); card("Am2", .335, .214, (0,0,.0058), tx("Amplop", "amplop.png", .6), e); return e
def printer3(K):
    """Chekhov #1: baki kosong; tepat 3 lembar keluar dari mulut depan -> LED habis kertas berkedip"""
    for o in K.sheets: o.hide_render = True
    e = K.printer; K.keluar = [card(f"Keluar{i}", .27, .382, (0,0,-3), tx(f"Hal{i}", f"hal{i}.png", .75), e) for i in (1, 2, 3)]; K.ledK = sph("LedKuning", .016, (.17,-.176,.178), mat("LedHabis", (1.,.42,.03), .4, em=22.), e, seg=12); K.ledK.hide_render = True; K.baki = box("BakiDepan", (.36,.30,.010), (0,-.30,.035), mat("PrinterTutup", (.10,.11,.12), .4), e, rot=(R(6),0,0), bev=.003); return K
def cetak(K, u):
    """u 0..3: lembar ke-n meluncur keluar dan menumpuk (sedikit miring supaya terhitung)"""
    for i, o in enumerate(K.keluar):
        v = smooth(max(0, min(1, u-i))); o.location = (.012*(i-1),.02-.36*v,.088-.030*v+.0035*i+.012*math.sin(math.pi*v)); o.rotation_euler = (R(5*v),0,R((i-1)*7*v)); o.hide_render = u <= i
