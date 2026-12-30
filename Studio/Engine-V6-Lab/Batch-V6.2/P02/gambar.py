"""Episode 2 V6.2: gerak dan kontak tangan V6 (engine_core.bake_episode) di dalam set, cahaya, hujan, dan lensa produksi V5.

blender ... -- P02 03 [hd]. Satu proses hanya memuat satu set, jadi memori tetap di bawah batas guard."""
import sys

sys.dont_write_bytecode = True
import json, os, time
from pathlib import Path

ARG = sys.argv[sys.argv.index("--") + 1 :]
NN = ARG[1]
KODE = Path(__file__).resolve().parents[1]
BASE = Path(os.environ.get("V62_BASE") or KODE)
CWD, LAB = BASE / "P02", BASE.parent
SB = LAB.parents[1] / "Serial-Section-B/01-Tanda-Tangan-Hari-Jumat"
OUT = CWD / "hd" / NN
T0 = time.time()
sys.argv = ["x", "--", "--frames-dir", str(OUT)]
sys.path[:0] = [str(KODE), str(LAB), str(SB / "Part-03/Blender"), str(SB / "Part-02/Blender"), str(SB / "Part-01/Blender")]

import bpy
import engine_core as ec
import sb01_core as core

core.PART, core.PN = SB / "Part-02", "02"
import set_p02 as v5
import set_p03 as v5c
from bersama import cicil, gagang, halus, hemat, jembatan, kedip_v6, gerak, impor_tokoh
DAY, kelvin, light = v5.DAY, v5.kelvin, v5.light

STILL = [int(x) for x in os.environ.get("V62_STILL", "").split(",") if x]
job = json.loads((CWD / f"job/{NN}.json").read_text())
shot = job["shot"]
geser = shot["start"] - 1
cuts = shot["cuts"]
CAST = []


class Actor(ec.LibraryChar):
    def __init__(s, *a):
        super().__init__(*a)
        gagang(s)
        CAST.append(s)


ec.LibraryChar = Actor
job["folder"] = str(CWD / "cek")
jembatan(ec.Bake, "P02", NN, geser)
sc, tracks, _, _, _, clear, stages = ec.bake_episode(job)
(CWD / f"cek/gerak_{NN}.json").write_text(json.dumps(dict(kamera_ke_kepala_m=clear)))
dekat = {w: round(max((r.get("miss", 0) for r in t if r), default=0) * 1000, 1) for w, t in tracks.items()}
print(f"[TATA] Sh{NN} gerak siap {time.time() - T0:.1f} dtk, selisih kontak maks mm {dekat}, kamera ke kepala {clear}", flush=True)

if os.environ.get("V62_GERAK"):
    gerak(sc, 1, sc.frame_end, {c["from"] for c in cuts}, geser)
    sys.exit(0)

# ---- satu set per proses: yang memuat frame pertama yang belum ada ----
where = lambda f: next(c for c in reversed(cuts) if c["from"] <= f)
need = STILL or [f for f in range(1, sc.frame_end + 1) if not (OUT / f"frame_{f + geser:04d}.jpg").is_file()] or [1]
STAGE = where(need[0] - (geser if STILL else 0))["stage"]
for name, (holder, _) in stages.items():  # set ringan V6 diganti set produksi V5
    for o in list(holder.children_recursive):
        if not (o.type == "LIGHT" and o.animation_data):
            bpy.data.objects.remove(o, do_unlink=True)
before = set(bpy.data.objects)
Q = {"01": (0.5, 0.25, (0.36, 0.40, 0.43)) if STAGE == "Makam" else (0.22, 0.25, (0.36, 0.40, 0.43))}.get(NN, (0.22, 0.5, (0.80, 0.86, 0.92)))
rain = []
if STAGE == "Makam":
    S = v5.makam(0.0)
    v5.kursi("KursiMakam", (0, -1.40), 180)  # V5 membiarkan Damar duduk di udara; kursi sama dengan ruang makan supaya potongannya pas
    rain = S.hujan
    v5.sky("kloppenheim_06_puresky", *Q)
elif STAGE == "RuangMakan":
    S = v5.ruang_makan()
    v5.sky("kloppenheim_06_puresky", *Q)
    hp = {"01": ((0.60, 0.80, 0.68), (0.2, 1.0, 1.0)), "02": ((0.56, 0.80, 0.66), (0.15, 1.1, 1.2)), "03": ((0.60, 0.80, 0.68), (0.2, 1.0, 1.0))}[NN]
    if NN != "01" or need[0] - (geser if STILL else 0) >= 150:
        light("AREA", "CahayaHP", hp[0], kelvin(7500), 0.7, 0.16, hp[1])
    if NN == "03":
        light("AREA", "MataDamar", (0.5, 0.3, 2.1), DAY, 9, 0.6, (0, -1.0, 1.6))
elif STAGE == "Notaris":
    S = v5.notaris()
    for e in (S.biru, S.merah):  # map digerakkan versi V6
        for o in [*e.children_recursive, e]:
            before.discard(o)
            bpy.data.objects.remove(o, do_unlink=True)
    if NN == "05":
        light("AREA", "MataD5", (0.8, 0.6, 2.2), DAY, 14, 0.6, (0, -0.8, 1.6))
elif STAGE == "Bengkel":
    S = v5.bengkel()
    rain = S.hujan
    at, to, power = ((-0.6, 0.1, 2.2), (0.3, -0.85, 1.6), 14) if NN == "08" else ((0.7, -1.0, 2.2), (-0.3, 0.3, 1.6), 24)
    light("AREA", "MataH", at, kelvin(5200), power, 0.7, to)
    if any(o.type == "LIGHT" and o.name.startswith("SorotMobil") and o not in set(bpy.data.objects) - before for o in stages[STAGE][0].children_recursive):
        bpy.data.objects.remove(S.L["sorot"], do_unlink=True)  # lampu mobil yang bergerak sudah dari V6
else:
    S = v5c.pos_kopi()
if STAGE == "PosKopi":
    # boneka abu-abu set ringan V6 -> Bang Asep yang sama dengan pembuka Episode 3 (P03 Sh01), pose dan napas sama
    saksi = bpy.data.objects["ROOT_Saksi"]
    lain = [c for c in CAST if c.name not in {w for q in cuts if q["stage"] == STAGE for w in q["actors"]}]
    buang = {saksi, *saksi.children_recursive, *(o for c in lain for o in c.col.all_objects), *(o for o in bpy.data.objects if o.name.startswith("tree_small_02"))}  # pohon tidak masuk gambar di sini
    for c in lain:
        CAST.remove(c)
    for o in buang:
        bpy.data.objects.remove(o, do_unlink=True)
    potong = next(q["from"] for q in cuts if q["stage"] == STAGE)
    impor_tokoh(CWD / "aset/Asep_tidur.blend", potong - 1)
    bpy.data.orphans_purge(do_recursive=True)
    hemat()
new = [o for o in bpy.data.objects if o not in before]
B = ec.Bake(1, sc.frame_end)
for o in rain:
    B.obj(o)
if rain:
    for f in range(1, sc.frame_end + 1):
        for o in rain:
            v5.fall(o, f + geser)
        B.snap(f)
    B.write([c["from"] for c in cuts])
for name, (holder, _) in stages.items():
    if name != STAGE:
        for o in holder.children_recursive:
            o.hide_render = True
pakai = {w for c in cuts if c["stage"] == STAGE for w in c["actors"]}
for c in CAST:
    if c.name in pakai:
        halus(c)
        kedip_v6(c, 1, sc.frame_end, ec.Bake, [x["from"] for x in cuts])
    else:
        for o in c.col.all_objects:
            o.animation_data_clear() if o.type == "MESH" else None
            o.hide_render = True

if os.environ.get("V62_ISI"):
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o.type in ("MESH", "ARMATURE") and not o.hide_render and max(o.dimensions) > 0.15:
            print("[ISI]", o.name, o.type, tuple(round(x, 2) for x in o.matrix_world.translation), tuple(round(x, 2) for x in o.dimensions), o.parent and o.parent.name, [m.name for m in o.data.materials][:2] if o.type == "MESH" else "", "baru" if o in new else "lama")
# ---- lensa dan render sama dengan Shot V5 ----
v5.pem.configure_photoreal_eevee_mac(sc)
sc.render.motion_blur_position = "START"
sc.eevee.shadow_pool_size = "1024"
sc.view_settings.view_transform = "AgX"
v5.c12.setup_v4_film_compositor(sc, bloom_threshold=1.2, bloom_strength=0.30, streak_strength=0.12, vignette_strength=0.30)
sc.view_settings.exposure = 0.85
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.camera.data.clip_start, sc.camera.data.clip_end = 0.02, 80
sc.camera.data.dof.use_dof = True
print(f"[SIAP] Sh{NN} set {STAGE} obj={len(bpy.data.objects)} lampu={sum(o.type == 'LIGHT' for o in bpy.data.objects)} {time.time() - T0:.1f} dtk", flush=True)
if STILL:
    sc.render.resolution_percentage = round(int(os.environ.get("V62_LEBAR", "1080")) / 10.8)
    for f in STILL:
        if where(f - geser)["stage"] != STAGE:
            print(f"[STILL] {f} dilewati, set lain")
            continue
        sc.frame_set(f - geser)
        sc.render.filepath = str(CWD / f"cek/hd_{NN}_{f:04d}.jpg")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[STILL] {f} {time.time() - t:.1f} dtk", flush=True)
else:
    ends = {c["from"]: c["to"] for c in cuts}
    cicil(sc, OUT, NN, 1, sc.frame_end, T0, geser, lambda f: where(f)["to"] if where(f)["stage"] == STAGE else None)
