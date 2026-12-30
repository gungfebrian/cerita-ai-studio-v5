"""Mesin gambar V6.2 semua episode: skrip shot V5 + rig V2 baju B + tata.py per episode. blender ... -- P01 06 [hd]

ringan = Workbench 360p nomor ganjil (12 fps). hd = Eevee produksi 1080x1920 24 fps, dicicil: berhenti sendiri
sebelum batas waktu guard lalu lanjut dari frame yang belum ada. Kode keluar 0 = tuntas, 7 = masih ada sisa.
"""
import sys

sys.dont_write_bytecode = True
import json, math, os, random, runpy, time
from contextlib import contextmanager
from pathlib import Path

ARG = sys.argv[sys.argv.index("--") + 1 :]
EP, NN = ARG[:2]
HD = "hd" in ARG
KODE = Path(__file__).resolve().parent  # saat produksi: salinan kode yang dibekukan
BASE = Path(os.environ.get("V62_BASE") or KODE)
CWD = BASE / EP
LAB = BASE.parent
SB = LAB.parents[1] / "Serial-Section-B/01-Tanda-Tangan-Hari-Jumat"
SERIES = CWD if EP == "E03" else SB / f"Part-{EP[1:]}"
LIB = LAB / "Assets/SB01_P02/Library-B"
OUT = CWD / ("hd" if HD else "frames") / NN
SCRIPT = SERIES / f"Blender/shots/render_sh{NN}.py"
sys.argv = [str(SCRIPT), "--", "--frames-dir", str(OUT)]
sys.path[:0] = [str(LAB), str(SERIES / "Blender"), str(SB / "Part-01/Blender")]

import bmesh
import bpy
from mathutils import Euler, Vector as V
import engine_core as ec
import sb01_core as core
import sb01_set as stage
sys.path[:0] = [str(KODE / EP), str(KODE)]
import tata
from bersama import akhir, cicil, ekspor_tokoh, gagang, halus, hemat, jembatan, mata, tipis, gerak

TEX = [SERIES / "Blender/tex", *(SB / f"Part-0{i}/Blender/tex" for i in (1, 2))]
core.texp = lambda f: str(next((d / f for d in TEX if (d / f).exists()), TEX[0] / f))
core.PART, core.PN = SERIES, "e03" if EP == "E03" else EP[1:]
core.CLIPS.update(ec.CLIPS)
ec.CLIPS = core.CLIPS
if not HD:
    core.c12.setup_v4_film_compositor = lambda *a, **k: None

T0 = time.time()
NOW = {"f": 0}
STILL = [int(x) for x in os.environ.get("V62_STILL", "").split(",") if x]
SPEECH = json.loads((CWD / "ucapan.json").read_text())  # frame -> [tokoh, bukaan, bentuk], dari suara yang dipakai
ramp, R = core.ramp, math.radians
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
FACES = ("browDownL", "browDownR", "browRaise", "blinkL", "blinkR", "mouthOpen", "narrow", "smirk", "frown", "eyeLookX", "eyeLookY", "gripL", "gripR")  # fmt: skip
MOOD = {"Damar": (0.20, 0.0, 0.22), "Bagas": (0.16, 0.42, 0.0), "Aris": (0.26, 0.0, 0.0)}  # alis turun, smirk, cemberut
GRIP = getattr(tata, "GRIP", {})
REST = 0.26


# ============================ WAJAH BERSAMA ============================
def schedule(name, f0, f1, cuts):
    rng = random.Random(f"{name}/{NN}")
    out, t = [], f0 + rng.randint(14, 44)
    while t < f1 - 4:
        if all(abs(t - c) > 12 for c in cuts):
            out.append(t | 1)  # puncak kedip di frame ganjil supaya ikut terrender
        t += rng.randint(50, 98)
    edges = [f0, *cuts, f1 + 1]
    for a, b in zip(edges, edges[1:]):  # tiap potongan yang cukup panjang punya kedipan
        if b - a > 40 and not any(a + 6 < k < b - 6 for k in out):
            out.append(int(a + 0.6 * (b - a)) | 1)
    return sorted(out)


def saccade(name, f):
    """Lirikan kecil tiap 34 frame, pindah dalam 3 frame."""
    at = lambda k: V([random.Random(f"{name}/{NN}/{k}/{a}").uniform(-1, 1) for a in "xy"])
    k = f // 34
    return at(k - 1).lerp(at(k), ramp(f, k * 34, k * 34 + 3))


def expression(c):
    f = NOW["f"]
    blink = max([ramp(f, k - 2, k) * (1 - ramp(f, k, k + 4)) for k in c.blinks] or [0.0])
    c.talk += (c.v - c.talk) * 0.25
    down, smirk, frown = MOOD.get(c.name, (0.14, 0.0, 0.0))
    wave = math.sin(f * 0.047 + len(c.name))
    up = clamp(0.08 + 0.05 * wave + 2.0 * max(0, c.open - 0.78) + 0.40 * c.talk)
    down = clamp(down + 0.05 * wave + 1.7 * max(0, 0.66 - c.open) - 0.5 * up)
    gx = gy = 0.0
    if c.tgt is not None:
        q = (c.W @ c.P["head"]).to_quaternion() @ c.L["head"].to_quaternion().inverted()
        d = q.inverted() @ (c.tgt - c.W @ (c.P["head"].translation + V((0, 0, 0.38))))
        jump = saccade(c.name, f)
        gx = clamp(math.atan2(d.x, -d.y) / R(28) + 0.16 * jump.x, -1)
        gy = clamp(math.atan2(d.z, math.hypot(d.x, d.y)) / R(22) + 0.08 * jump.y, -1, 0.15)
    return dict(blink=blink, up=up, down=down, smirk=smirk, frown=frown, gx=gx * (1 - blink), gy=gy * (1 - blink))


class Face:
    """Keadaan wajah yang diisi skrip V5 lewat eyes/mouth/look."""

    open, v, talk, tgt, blinks = 0.76, 0.0, 0.0, None, ()

    def look(s, tgt, *a, **k):
        s.tgt = V(tgt)
        super().look(tgt, *a, **k)

    def eyes(s, l, r=None):
        s.open, s.kanan = l, l if r is None else r


# ============================ RIG V2 ============================
class Actor(Face, ec.LibraryChar):
    seat = core.Char.seat
    shape = ""

    def __init__(s, name, arms_only=False):
        ec.LibraryChar.__init__(s, name, LIB / f"Master_{name}.blend")
        s.ubah()
        s.grip, s.held = {"l": REST, "r": REST}, set()
        s.head = 0.001 if arms_only else 0.94
        gagang(s)
        s.mata = mata(s)
        if arms_only:
            only_arms(s)
        report(s)

    def ubah(s):
        pass

    def mouth(s, v):
        s.v = v if v > 0.07 else 0.0

    def hand(s, sd, C, d=(0, 1, 0), up=(0, 0, 1), w=1.0, pole=None):
        ec.LibraryChar.hand(s, sd, C, d, up, w, pole)
        s.grip[sd] = REST + (GRIP.get((NN, s.name, sd), REST) - REST) * clamp(w)

    def attach(s, bone, o, pos, rot=(0, 0, 0)):
        if bone.startswith("hand."):
            s.held.add(bone[-1])
        return ec.LibraryChar.attach(s, bone, o, pos, rot)

    def bake(s, B):
        ec.LibraryChar.bake(s, B)
        B.add(s.arm.pose.bones["head"], "scale", 3)
        for k in FACES:
            B.add(s.arm, f'["{k}"]')
        for o in s.mata:
            B.add(o, "scale", 3)
        for o in s.m_parts:
            if not driven(o, "hide_render"):
                B.add(o, "hide_render")

    def apply(s):
        e = expression(s)
        lid = max(0.0, 1 - s.open / 0.76)
        face = dict(
            browDownL=e["down"], browDownR=e["down"] * 0.6, browRaise=e["up"],
            blinkL=lid, blinkR=min(1.0, lid * 1.04),
            smirk=e["smirk"], frown=e["frown"], eyeLookX=e["gx"], eyeLookY=e["gy"],
            mouthOpen=clamp(s.v), narrow=(0.75 if s.shape == "narrow" else clamp((0.40 - s.v) / 0.22)) if s.v else 0.0,
            gripL=0.75 if "l" in s.held else s.grip["l"], gripR=0.75 if "r" in s.held else s.grip["r"],
        )  # fmt: skip
        for k, v in face.items():
            s.arm[k] = float(v)
        for o in s.mata:
            tipis(o, e["blink"])
        for i, o in enumerate(s.m_parts):  # garis bibir selalu ada, rongga hanya saat terbuka
            o.hide_render = i > 0 and not s.v
        s.arm.pose.bones["head"].scale = (s.head,) * 3
        ec.LibraryChar.apply(s)


def only_arms(s):
    """Sudut pandang mata: sisakan lengan dan tangan. Lengan baju B ada di mesh Arm, jadi mesh lain dikosongkan."""
    hands = {o.name for h in s.hands.values() for o in (h, *h.children_recursive)}
    gone = []
    for o in list(s.col.all_objects):  # salin dulu, daftar Blender terpotong bila objeknya diubah saat dibaca
        if o.type == "MESH" and o.name not in hands and not o.name.split(".")[0].endswith(("_ArmLeft", "_ArmRight")) and o not in s.m_parts:
            o.hide_render = True
            o.data = o.data.copy()  # mesh dipakai bersama Damar utuh di shot yang sama
            if not o.data.shape_keys:
                o.data.clear_geometry()
            gone.append(o.name)
    if len(gone) < 30:
        raise RuntimeError(f"badan sudut pandang mata masih ada: hanya {len(gone)} bagian")
    print(f"[TATA] sudut pandang mata: {len(gone)} bagian badan disembunyikan, contoh {[g for g in gone if 'Shirt' in g or 'Body' in g or 'Leg' in g]}")


def driven(o, path):
    return bool(o.animation_data and any(d.data_path == path for d in o.animation_data.drivers))


def report(c):
    print(f"[RIG] {c.name} objek={len(c.col.all_objects)} prop={sorted(k for k in c.arm.keys())}")
    print(f"[RIG] hilang={[k for k in FACES if k not in c.arm]} driver_arm={len(c.arm.animation_data.drivers) if c.arm.animation_data else 0}")
    ids = list(c.col.all_objects) + [o.data.shape_keys for o in c.col.all_objects if o.type == "MESH" and o.data.shape_keys]
    for o in ids:
        for d in o.animation_data.drivers if o.animation_data else ():
            if not d.driver.is_valid or not d.driver.is_simple_expression and d.driver.type == "SCRIPTED":
                print("[DRIVER?]", o.name, d.data_path, d.array_index, d.driver.expression, d.driver.is_valid)


# ============================ ARIS LAMA ============================
@contextmanager
def aris_palette():
    new = dict(
        skin=ec.surface("ArisSkin", (0.80, 0.44, 0.28)), hair=ec.surface("ArisHair", (0.055, 0.050, 0.054)),
        lip=ec.surface("ArisLip", (0.46, 0.21, 0.14)), navy=ec.surface("ArisBatik", (0.24, 0.085, 0.060)),
        graphite=ec.surface("ArisPants", (0.040, 0.036, 0.042)),
    )  # fmt: skip
    old = {k: getattr(ec, k) for k in new}
    vars(ec).update(new)
    try:
        yield new
    finally:
        vars(ec).update(old)


class Classic(Face, core.Char):
    """Rig asli Aris. Mata dan alis dipisah supaya lirikan dan alis hidup, mulut V5 tetap."""

    def bake(s, B):
        core.Char.bake(s, B)
        with aris_palette():
            s.pieces = ec.split_controls(s, B)

    def mouth(s, v):
        s.v = v if v > 0.07 else 0.0
        core.Char.mouth(s, v)

    def apply(s):
        e = expression(s)
        core.Char.eyes(s, s.open)
        for key, (o, base) in s.pieces.items():
            side = 1 if key.endswith("L") else -1
            if key.startswith("brow"):
                offset, angle = V((0, -0.006 * (e["up"] + e["down"]), 0.038 * e["up"] - 0.031 * e["down"])), side * (0.19 * e["up"] - 0.34 * e["down"])
            else:
                offset, angle = V((0.022 * e["gx"], 0.006 * side * e["gx"], 0.013 * e["gy"])), 0.0
            o.matrix_basis = base @ Euler((0, angle, 0)).to_matrix().to_4x4()
            o.location = base.translation + base.to_3x3() @ offset
            if key.startswith("eye"):
                tipis(o, e["blink"])
        core.Char.apply(s)


class Kostum(Actor):
    """Rig berjari dari master Bagas dengan warna kostum sendiri. WARNA: nama bahan master -> warna; None = biarkan."""

    WARNA, KAIN = {}, None

    def ubah(s):
        s.ganti()
        s.pernik()

    def pernik(s):
        pass

    def ganti(s):
        s.name, baru = s.nama, {}
        for o in list(s.col.all_objects):
            if o.name.split(".")[0].startswith(("Jambul", "Wave", "Mole", "LogoB")):
                bpy.data.objects.remove(o)
                continue
            for slot in getattr(o, "material_slots", ()):
                m = slot.material
                key = m.name.split(".")[0] if m else ""
                if key not in s.WARNA and not (key == "V6_DeepPetrol" and s.KAIN):
                    continue
                if key not in baru:
                    baru[key] = n = m.copy()
                    n.name = f"{s.nama}_{key}"
                    b = next(q for q in n.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
                    if key == "V6_DeepPetrol" and s.KAIN:
                        t, c = n.node_tree.nodes.new("ShaderNodeTexImage"), n.node_tree.nodes.new("ShaderNodeTexCoord")
                        k = n.node_tree.nodes.new("ShaderNodeMapping")
                        k.inputs["Scale"].default_value = (2.2, 1.2, 2.2)
                        t.image, t.projection, t.projection_blend = bpy.data.images.load(core.texp(s.KAIN), check_existing=True), "BOX", 0.25
                        n.node_tree.links.new(c.outputs["Generated"], k.inputs["Vector"])
                        n.node_tree.links.new(k.outputs["Vector"], t.inputs["Vector"])
                        n.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
                    else:
                        b.inputs["Base Color"].default_value = (*s.WARNA[key], 1)
                slot.material = baru[key]


class Aris2(Kostum):
    """Om Aris dengan rig berjari: badan dan tangan dari master V6, wajah dan kostum Aris (kumis, batik marun, jam emas)."""

    WARNA = {
        "V6_Sienna": (0.80, 0.44, 0.28), "V6_Ink": (0.040, 0.036, 0.040), "V6_MatteLip": (0.46, 0.21, 0.14), "V6_Storm": (0.085, 0.026, 0.020),
        "V6_Stitch": (0.12, 0.045, 0.035), "V6_Shadow": (0.11, 0.035, 0.028), "LisKuning": (0.085, 0.026, 0.020), "V6_Graphite": (0.035, 0.032, 0.038), "V6_Bone": (0.62, 0.45, 0.20),
    }  # fmt: skip
    KAIN = "batik.png"

    def __init__(s):
        s.nama = "Aris"
        Actor.__init__(s, "Bagas")

    def pernik(s):
        kumis, emas = core.mat("KumisAris", (0.03, 0.027, 0.028), 0.6), core.mat("EmasJam", (0.85, 0.64, 0.18), 0.18, 0.9)
        for k in (-1, 1):
            s.attach("head", core.sph(f"Kumis{k}", 0.1, (0, 0, 0), kumis, scale=(0.72, 0.20, 0.17), seg=20), (k * 0.058 - 0.004, -0.474, 1.470), (0, R(k * 13), R(k * 9)))
        jam = core.empty("JamEmas")
        s.attach("lowerarm.l", jam, (0.676, 0, 1.107))
        core.tor("Ja1", 0.094, 0.015, (0, 0, 0), emas, jam, rot=(0, R(90), 0), scale=(1, 1, 1.5))
        core.cyl("Ja2", 0.048, 0.026, (0, 0, 0.100), emas, jam, v=32)
        core.cyl("Ja3", 0.038, 0.030, (0, 0, 0.102), core.mat("MukaJam", (0.92, 0.90, 0.82), 0.2, coat=0.6), jam, v=32)


class Tamu(Kostum):
    """Kurir dan staf penagih: kemeja polos, kartu identitas di dada."""

    def __init__(s, name, kemeja, jaket=None, kepala=(0.03, 0.025, 0.022), topi=None, tint=(0.74, 0.58, 0.48)):
        gelap = lambda k: tuple(k * x for x in kemeja)
        s.nama = name
        s.WARNA = {
            "V6_Sienna": tuple(a * b / c for a, b, c in zip((0.80, 0.46, 0.30), tint, (0.78, 0.62, 0.52))), "V6_Ink": kepala, "V6_MatteLip": (0.44, 0.21, 0.15),
            "V6_DeepPetrol": kemeja, "V6_Storm": gelap(0.62), "V6_Stitch": gelap(0.75), "V6_Shadow": gelap(0.60), "LisKuning": gelap(0.62), "V6_Graphite": (0.05, 0.055, 0.07),
        }  # fmt: skip
        Actor.__init__(s, "Bagas")

    def pernik(s):
        s.attach("chest", core.box("Idc" + s.name, (0.10, 0.008, 0.14), (0, 0, 0), core.mat("KartuId", (0.86, 0.88, 0.88), 0.4), bev=0.004), (0.10, -0.318, 0.90), (R(-4), 0, R(10)))
        s.attach("chest", core.box("Tali" + s.name, (0.016, 0.006, 0.20), (0, 0, 0), core.mat("TaliId", (0.70, 0.10, 0.06), 0.6), bev=0), (0.09, -0.316, 1.06), (R(-4), R(-8), R(10)))


def tangan_jari(c):
    """Asep dan Dedi: sarung tangan bulat diganti tangan berjari dari master V6, warna kulit masing-masing."""
    with bpy.data.libraries.load(str(LIB / "Master_Bagas.blend"), link=False) as (_, b):
        b.collections = ["CHAR_Bagas"]
    col = b.collections[0]
    c.hands = {sd: next(o for o in col.all_objects if o.name.split(".")[0] == "Hand" and o.parent_bone == "wrist." + sd) for sd in "lr"}
    pakai = {o: sd for sd, h in c.hands.items() for o in (h, *h.children_recursive)}
    warna = None
    c.jari_sendi = []  # rumus tekuk dari master, dihitung sendiri per frame (driver-nya terikat ke rig Bagas)
    for o, sd in pakai.items():
        bpy.context.scene.collection.objects.link(o)
        for d in list(o.animation_data.drivers) if o.animation_data else ():
            if d.data_path != "rotation_euler":
                raise RuntimeError(f"driver jari tak dikenal: {o.name} {d.data_path}")
            c.jari_sendi.append((o, d.array_index, compile(d.driver.expression, o.name, "eval"), sd, o.name.startswith("F0")))
        o.animation_data_clear()
        for slot in o.material_slots:
            if warna is None:
                warna = slot.material.copy()
                warna.name = "KulitTangan" + c.name
                b = next(q for q in warna.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
                [warna.node_tree.links.remove(k) for k in list(b.inputs["Base Color"].links)]
                b.inputs["Base Color"].default_value = (*c.skin(), 1)
            slot.material = warna
    for h in c.hands.values():
        inv = h.matrix_parent_inverse.copy()
        h.parent, h.parent_type = c.arm, "BONE"
        h.matrix_parent_inverse = inv
    for o in list(col.all_objects):
        if o not in pakai:
            bpy.data.objects.remove(o)
    bpy.data.collections.remove(col)
    for part in ("ArmLeft", "ArmRight"):  # lengan mengecil ke pergelangan, ujungnya masuk ke pangkal telapak
        o = c.objs[part]
        o.data = o.data.copy()
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if abs(v.co.x) > 0.79], context="VERTS")
        for v in bm.verts:
            t = clamp((abs(v.co.x) - 0.665) / 0.095)
            r = math.hypot(v.co.y, v.co.z - 1.1068)
            if t > 0 and r > 0.02:
                k = 1 + t * (min(r, 0.082) / r - 1)
                v.co.y, v.co.z = v.co.y * k, 1.1068 + (v.co.z - 1.1068) * k
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary and abs(e.verts[0].co.x) > 0.7], sides=0)
        bm.to_mesh(o.data)
        bm.free()
    if len(c.jari_sendi) < 20:
        raise RuntimeError(f"sendi jari {c.name} hanya {len(c.jari_sendi)}")
    c.grip, c.held, c.tunjuk = {"l": REST, "r": REST}, set(), {"l": 0.0, "r": 0.0}


class Asli(Face, core.Char):
    """Asep, Dedi, dan tamu: rig master, ditambah kedipan di atas bukaan mata dari skrip dan tangan berjari."""

    hands = None

    def mouth(s, v):
        s.v = v if v > 0.07 else 0.0
        core.Char.mouth(s, v)

    def hand(s, sd, C, d=(0, 1, 0), up=(0, 0, 1), w=1.0, pole=None):
        core.Char.hand(s, sd, C, d, up, w, pole)
        if s.hands:
            s.grip[sd] = REST + (GRIP.get((NN, s.name, sd), REST) - REST) * clamp(w)
            s.tunjuk[sd] = 0.0

    def bake(s, B):
        core.Char.bake(s, B)
        if s.hands:
            for o in dict.fromkeys(q[0] for q in s.jari_sendi):
                B.add(o, "rotation_euler", 3)

    def apply(s):
        if s.hands:
            for o, i, rumus, sd, telunjuk in s.jari_sendi:
                o.rotation_euler[i] = eval(rumus, {"g": s.grip[sd] * (1 - s.tunjuk[sd] if telunjuk else 1)})
        if s.lids:
            k = 1 - expression(s)["blink"]
            core.Char.eyes(s, s.open * k, s.kanan * k)
        core.Char.apply(s)


v5_aris = stage.aris


def aris(*a, **k):
    c = v5_aris(*a, **k)
    with aris_palette() as p:
        ec.flat_rig(c)
        for part in ("ArmLeft", "ArmRight"):
            o = c.objs[part]
            ec.paint(o, p["navy"])
            o.data.materials.append(p["skin"])
            for q in o.data.polygons:
                q.material_index = int(abs(q.center.x) > 0.60)
    return c


stage.Char = Classic
stage.aris = aris
stage.damar = lambda *a, **k: Actor("Damar")
stage.bagas = lambda *a, **k: Actor("Bagas")
stage.tangan_damar = lambda: Actor("Damar", arms_only=True)
stage.CAST.update(damar=stage.damar, aris=stage.aris, bagas=stage.bagas)
stage.aris = stage.CAST["aris"] = lambda *a, **k: Aris2()  # semua episode memakai Om Aris yang sama
if EP != "P01":  # set_p03 dan set_e03 mengambil nama-nama ini dari set_p02
    sys.path.insert(1, str(SB / "Part-02/Blender"))
    import set_p02

    set_p02.Char = Asli
    set_p02.hendra = lambda *a, **k: Actor("Hendra")
    if EP == "P03":
        import set_p03

        set_p03.tamu = Tamu

        class AsepPos(set_p03.Asep):
            def __init__(s, *a, **k):
                super().__init__(*a, **k)
                tangan_jari(s)

        set_p03.Asep = AsepPos
    if EP == "E03":
        sys.path.insert(0, str(SERIES / "Blender"))
        import set_e03

        class AsepJari(set_e03.Asep5):
            def __init__(s, *a, **k):
                super().__init__(*a, **k)
                tangan_jari(s)
                s.jari.hide_render = True
                s.jari = core.empty("TelunjukLama")
                kacamata(s)

        def kacamata(s):
            """Gagang V5 mengarah ke dalam pipi. Diganti gagang yang menyusuri pelipis dari sudut bingkai ke telinga."""
            for o in [o for o in s.kaca.children if o.name.split(".")[0] == "Cg_g"]:
                bpy.data.objects.remove(o)
            H = s.objs["Head"]
            for k in (1, -1):
                P = [(k * 0.272, -0.540, 1.634)]
                for i, y in enumerate((-0.44, -0.33, -0.22, -0.11, -0.03)):
                    kena, p, *_ = H.ray_cast((k * 1.2, y, 1.640), (-k, 0, 0))
                    lurus = 0.272 + (0.50 - 0.272) * (i + 1) / 5
                    P.append((k * max(lurus, abs(p.x) + 0.016 if kena else 0), y, 1.638))
                set_e03.tube("GagangCengdem", P, [0.0115] * len(P), core.mat("CengdemHitam", (0, 0, 0)), s.kaca, seg=10)
                print("[TATA] gagang", [tuple(round(x, 3) for x in p) for p in P])

        def dedi(asli=set_e03.dedi):
            c = asli()
            tangan_jari(c)
            return c

        set_e03.Asep5, set_e03.dedi = AsepJari, dedi


# ============================ WORKBENCH ============================
FLAT = {
    "Beton": (0.20, 0.19, 0.18), "Tembok": (0.47, 0.50, 0.44), "TembokBawah": (0.075, 0.18, 0.17), "AspalBasah": (0.045, 0.050, 0.062),
    "Karat": (0.16, 0.085, 0.055), "Kayu": (0.30, 0.155, 0.080), "KayuTua": (0.155, 0.080, 0.048), "KacaBuram": (0.42, 0.52, 0.52),
}  # fmt: skip
GONE = ("KacaBening", "KacaHujan", "LensaKacamata")  # kaca bening menutup pandangan di Workbench


def plain_scene():
    for o in bpy.data.objects:
        names = {m.name.split(".")[0] for m in getattr(o.data, "materials", ()) if m}
        if o.type == "MESH" and (names & set(GONE) or o.name.startswith(("Kerucut", "Debu"))):
            o.data.clear_geometry()  # tetap hilang walau skrip shot mengubah hide_render
    for m in bpy.data.materials:
        nt, name = m.node_tree, m.name.split(".")[0]
        if not nt:
            continue
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        base = bsdf.inputs["Base Color"] if bsdf else None
        source = base.links[0].from_node if base and base.links else None
        if name.startswith("Siluet_"):
            source = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
        if name not in FLAT and source and source.type == "TEX_IMAGE" and source.image:
            nt.nodes.active = source
            continue
        if name in FLAT:
            m.diffuse_color = (*FLAT[name], 0.55 if name == "KacaBuram" else 1)
        elif base and not base.links:
            m.diffuse_color = (*base.default_value[:3], 1)
        elif max(abs(x - 0.8) for x in m.diffuse_color[:3]) < 1e-3:
            print("[WARNA?]", m.name)
            m.diffuse_color = (0.33, 0.33, 0.32, 1)
        nt.nodes.clear()  # Workbench hanya memakai diffuse_color, tekstur 2k tidak perlu dimuat


def workbench(sc):
    r = sc.render
    r.engine = "BLENDER_WORKBENCH"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 360, 640, 100
    r.use_motion_blur = r.use_compositing = r.use_sequencer = r.film_transparent = False
    r.use_overwrite, r.use_file_extension = True, True
    r.image_settings.file_format = "JPEG"
    r.image_settings.quality = 93
    sc.view_settings.view_transform, sc.view_settings.look = "Standard", "None"
    sc.view_settings.exposure, sc.view_settings.gamma = 0, 1
    sc.world.color = (0.020, 0.036, 0.060)
    shade = sc.display.shading
    shade.light, shade.color_type, shade.studio_light = "STUDIO", "TEXTURE", "paint.sl"
    shade.show_shadows = shade.show_cavity = True
    shade.cavity_type, shade.background_type, shade.shadow_intensity = "BOTH", "WORLD", 0.22
    sc.display.render_aa = "5"


def run(s, upd, chars=(), objs=(), lights=(), cuts=(), props=(), last3d=None, post=None):
    jembatan(ec.Bake, EP, NN)
    B = ec.Bake(s.f0, s.f1)
    if HD:
        for l in lights:
            B.add(l.data, "energy")
        B.add(s.cam.data.dof, "focus_distance")
        B.add(s.cam.data.dof, "aperture_fstop")
    if HD and EP != "P01":
        hemat()
    fix = tata.Tata(NN, s, chars, cuts)
    objs = [*objs, *fix.objs]
    for c in chars:
        c.blinks = schedule(c.name, s.f0, s.f1, cuts)
        c.bake(B)
    for o in objs:
        B.obj(o, True, "rotation_quaternion" if o.rotation_mode == "QUATERNION" else "rotation_euler")
    for q in props:
        B.add(*q)
    B.obj(s.cam, rot="rotation_quaternion")
    B.add(s.cam.data, "lens")
    trace = {c.name: [] for c in chars}
    for f in range(s.f0, s.f1 + 1):
        NOW["f"] = f
        upd(f)
        fix.pose(f)
        for c in chars:
            c.apply()
        if f == s.f0:
            bpy.context.view_layer.update()
        fix.check(f)
        B.snap(f)
        for c in chars:
            trace[c.name].append((f, round(c.v, 2), round(getattr(c, "miss", 0.0), 3)))
    for c in chars:
        talk = [f for f, v, _ in trace[c.name] if v]
        pause = [f for f, v, _ in trace[c.name] if not v and talk and talk[0] < f < talk[-1]]
        print(f"[WAJAH] {c.name} kedip={c.blinks} bicara={talk[:1] + talk[-1:]} jeda={pause[:24]} miss={max(m for *_, m in trace[c.name])}")
    B.write(cuts)
    (CWD / "cek").mkdir(exist_ok=True)
    (CWD / f"cek/gerak_{NN}.json").write_text(json.dumps(fix.report(), indent=1))
    sc = s.sc
    if os.environ.get("V62_GERAK"):
        return gerak(sc, s.f0, s.f1, set(cuts))
    if HD:
        if os.environ.get("V62_KASAR") != "1":
            for c in chars:
                halus(c)
        sc.render.use_overwrite = True
        if STILL and os.environ.get("V62_LEBAR"):
            sc.render.resolution_percentage = round(int(os.environ["V62_LEBAR"]) / 10.8)
    else:
        plain_scene()
        workbench(sc)
        sc.frame_start, sc.frame_end, sc.frame_step = s.f0 | 1, s.f1, 2
    OUT.mkdir(parents=True, exist_ok=True)
    sc.render.filepath = str(OUT / "frame_####")
    if os.environ.get("V62_ISI"):
        ev = sc.eevee
        print("[SETEL]", {k: getattr(ev, k) for k in dir(ev) if any(x in k for x in ("pool", "shadow", "volum", "fast_gi", "ray", "samples")) and not k.startswith("_") and not callable(getattr(ev, k))})
        for i in sorted(bpy.data.images, key=lambda i: -i.size[0] * i.size[1])[:40]:
            print("[GAMBAR]", i.name, tuple(i.size), "float" if i.is_float else "", "pakai", i.users)
        dg = bpy.context.evaluated_depsgraph_get()
        berat = sorted(((len(o.data.vertices), o.name, len(o.modifiers)) for o in bpy.data.objects if o.type == "MESH"), reverse=True)
        print("[POHON]", [(o.name, o.data.name, o.data.users, len(o.modifiers), bool(o.data.shape_keys), o.data.library, [round(x, 3) for x in o.location], o.hide_render) for o in bpy.data.objects if o.name.startswith("tree")])
        print("[MESH]", sum(b[0] for b in berat), berat[:14], "yatim", sum(m.users == 0 for m in bpy.data.meshes), len(bpy.data.meshes))
    print(f"[SIAP] Sh{NN} f{s.f0}-{s.f1} cuts={list(cuts)} obj={len(bpy.data.objects)} {time.time() - T0:.1f}s", flush=True)
    if os.environ.get("V62_EKSPOR"):
        nama, file = os.environ["V62_EKSPOR"].split("=")
        return ekspor_tokoh(next(c for c in chars if c.name == nama), BASE / file)
    if STILL:
        for f in STILL:
            sc.frame_set(f)
            sc.render.filepath = str(CWD / f"cek/{'hd' if HD else 'still'}_{NN}_{f:04d}.jpg")
            t = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"[STILL] {f} {time.time() - t:.1f} dtk", flush=True)
        return
    if HD:
        cicil(sc, OUT, NN, s.f0, last3d or s.f1, T0)
        return akhir(OUT, post)
    bpy.ops.render.render(animation=True)
    want = range(s.f0 | 1, s.f1 + 1, 2)
    lost = [f for f in want if not (OUT / f"frame_{f:04d}.jpg").is_file()]
    if lost:
        raise RuntimeError(f"frame hilang: {lost[:8]}")
    print(f"[SELESAI] Sh{NN} {len(want)} frame {time.time() - T0:.1f}s", flush=True)


def lip(s, who, f):
    who_now, v, shape = SPEECH.get(str(f), ("", 0.0, ""))
    if who_now != who:
        return 0.0
    Actor.shape = shape
    return float(v)


core.Shot.lip = lip
core.Shot.run = run
runpy.run_path(str(SCRIPT), run_name="__main__")
