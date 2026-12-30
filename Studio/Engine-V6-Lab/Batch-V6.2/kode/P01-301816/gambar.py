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
SERIES = LAB.parents[1] / "Aura-Video/Episode-03-Mimpi-Demam" if EP == "E03" else SB / f"Part-{EP[1:]}"
LIB = LAB / "Assets/SB01_P02/Library-B"
OUT = CWD / ("hd" if HD else "frames") / NN
SCRIPT = SERIES / f"Blender/shots/render_sh{NN}.py"
sys.argv = [str(SCRIPT), "--", "--frames-dir", str(OUT)]
sys.path[:0] = [str(LAB), str(SERIES / "Blender"), str(SB / "Part-01/Blender")]

import bpy
from mathutils import Euler, Vector as V
import engine_core as ec
import sb01_core as core
import sb01_set as stage
sys.path[:0] = [str(KODE / EP), str(KODE)]
import tata
from bersama import akhir, cicil, gagang, halus, mata, tipis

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
    down, smirk, frown = MOOD[c.name]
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
        s.open = l


# ============================ RIG V2 ============================
class Actor(Face, ec.LibraryChar):
    seat = core.Char.seat
    shape = ""

    def __init__(s, name, arms_only=False):
        ec.LibraryChar.__init__(s, name, LIB / f"Master_{name}.blend")
        s.grip, s.held = {"l": REST, "r": REST}, set()
        s.head = 0.001 if arms_only else 0.94
        gagang(s)
        s.mata = mata(s)
        if arms_only:
            only_arms(s)
        report(s)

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
    B = ec.Bake(s.f0, s.f1)
    if HD:
        for l in lights:
            B.add(l.data, "energy")
        B.add(s.cam.data.dof, "focus_distance")
        B.add(s.cam.data.dof, "aperture_fstop")
    fix = tata.Tata(NN, s, chars, cuts)
    objs = [*objs, *fix.objs]
    for c in chars:
        c.blinks = schedule(c.name, s.f0, s.f1, cuts)
        c.bake(B)
    for o in objs:
        B.obj(o, True)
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
    print(f"[SIAP] Sh{NN} f{s.f0}-{s.f1} cuts={list(cuts)} obj={len(bpy.data.objects)} {time.time() - T0:.1f}s", flush=True)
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
