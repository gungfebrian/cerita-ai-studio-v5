"""Bagian HD yang dipakai semua episode: pembulatan bentuk, gagang kacamata, render bertahap."""
import math, os, shutil, sys, time

import bmesh
import bpy
import numpy as np

clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))


def gagang(s):
    """Gagang kacamata master berhenti di pipi. Diulur ke belakang dan keluar sampai menyentuh telinga."""
    for o in s.col.all_objects:
        if o.type == "MESH" and "Glasses" in o.name:
            o.data = o.data.copy()
            for v in o.data.vertices:
                t = clamp((v.co.y + 0.38) / 0.345)
                v.co.x += math.copysign(0.085 * t, v.co.x)
                v.co.y += 0.11 * t


BULAT = ("Head", "LegLeft", "LegRight", "_Body", "brow", "eyeL", "eyeR", "Jambul", "Wave", "Palm", "Heel", "Digit", "Tip", "Thenar", "ArmLeft", "ArmRight", "Quiff", "Hair", "Rambut", "Poni", "Glasses")  # fmt: skip


def halus(c):
    """HD: bentuk rendah-poligon dibulatkan. Titik asli tidak bergeser, jadi mata, alis, dan bibir tetap menempel."""
    pool = list(c.col.all_objects) if hasattr(c, "col") else [*c.objs.values(), *(o for o, _ in getattr(c, "pieces", {}).values()), *c.arm.children_recursive]
    todo = []
    for o in dict.fromkeys(pool):
        if o.type != "MESH" or o.data.shape_keys or not 30 < len(o.data.vertices) < 1000 or not any(k in o.name for k in BULAT) or any(k in o.name for k in ("lid", "Lash")):
            continue
        if any(m.type == "SUBSURF" for m in o.modifiers):
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        bm.to_mesh(o.data)
        bm.free()
        for p in o.data.polygons:
            p.use_smooth = True
        if o.data.has_custom_normals:
            with bpy.context.temp_override(object=o, active_object=o):
                bpy.ops.mesh.customdata_custom_splitnormals_clear()
        m = o.modifiers.new("Halus", "SUBSURF")
        m.levels = m.render_levels = 2 if "Head" in o.name else 1
        off = [q for q in o.modifiers if q != m and q.show_viewport]
        for q in off:
            q.show_viewport = False
        todo.append((o, m, off))
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    baked = [(o, bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)) for o, _, _ in todo]
    for (o, m, off), (_, me) in zip(todo, baked):  # dipanggang sekali di pose istirahat, armature tetap bekerja sesudahnya
        old = o.data
        o.modifiers.remove(m)
        for q in off:
            q.show_viewport = True
        o.data = me
        if "Head" in o.name:
            garis_rambut(o)
        if not old.users:
            bpy.data.meshes.remove(old)
    print(f"[TATA] {c.name}: {len(todo)} bagian dibulatkan")


def garis_rambut(o):
    """Batas rambut dan kulit mengikuti garis lengkung, bukan tepi poligon: nilai per titik dihaluskan lalu dicampur di shader."""
    me = o.data
    idx = {m.name.split(".")[0]: i for i, m in enumerate(me.materials) if m}
    kulit = next((i for k, i in idx.items() if "Sienna" in k or k.endswith("Skin")), None)
    rambut = next((i for k, i in idx.items() if "Ink" in k or k.endswith("Hair")), None)
    if kulit is None or rambut is None:
        return
    nv = len(me.vertices)
    use = [p for p in me.polygons if p.material_index in (kulit, rambut)]
    total, hair = np.zeros(nv), np.zeros(nv)
    u = np.zeros(2 * len(me.loops))
    me.uv_layers.active.data.foreach_get("uv", u)
    u = u[::2]
    for p in use:  # rig V6 mengecat rambut hanya di atas 1,47 m; pita bawahnya di tengkuk dikenali dari kolom rambut di tekstur asli
        gelap = p.material_index == rambut or p.center.y > -0.05 and 0.17 < u[p.loop_start : p.loop_start + p.loop_total].mean() < 0.275
        for v in p.vertices:
            total[v] += 1
            hair[v] += gelap
    h = hair / np.maximum(total, 1)
    e = np.array([x.vertices[:] for x in me.edges])
    n = np.maximum(np.bincount(e.ravel(), minlength=nv), 1)
    for _ in range(3):
        h = 0.4 * h + 0.6 * (np.bincount(e[:, 0], h[e[:, 1]], nv) + np.bincount(e[:, 1], h[e[:, 0]], nv)) / n
    a = me.attributes.new("rambut", "FLOAT", "POINT")
    a.data.foreach_set("value", h.astype(np.float32))
    bsdf = lambda m: next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    m = me.materials[kulit].copy()
    m.name = o.name + "_kepala"
    nt, b, tua = m.node_tree, bsdf(m), bsdf(me.materials[rambut])
    at, ramp = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeMapRange")
    at.attribute_name, ramp.interpolation_type = "rambut", "SMOOTHSTEP"
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.44, 0.56
    nt.links.new(at.outputs["Fac"], ramp.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    side = lambda n: next(x for x in mix.inputs if x.name == n and x.type == "RGBA")
    side("A").default_value, side("B").default_value = b.inputs["Base Color"].default_value, tua.inputs["Base Color"].default_value
    nt.links.new(ramp.outputs["Result"], next(x for x in mix.inputs if x.name == "Factor" and x.type == "VALUE"))
    nt.links.new(next(x for x in mix.outputs if x.type == "RGBA"), b.inputs["Base Color"])
    me.materials.append(m)
    k = len(me.materials) - 1
    for p in use:
        p.material_index = k


def mata(c):
    return [next(o for o in c.col.all_objects if o.name.split(".")[0] == "eye" + sd) for sd in "LR"]


def tipis(o, b):
    """Kedip: mata menipis jadi garis. Kelopak master berbentuk bola, jadi hanya dipakai untuk mata setengah terbuka."""
    o.scale = (1 + 0.10 * b, 1, 1 - 0.90 * b)


def kedip_v6(c, f0, f1, Bake, cuts):
    """Adegan V6: kedipan sudah tercampur dengan kelopak. Dipisah lagi: bagian tetap di kelopak, bagian sekejap di mata."""
    ad = c.arm.animation_data
    bag = ad.action.layers[0].strips[0].channelbag(ad.action_slot)
    B, F = Bake(f0, f1), np.arange(f0, f1 + 1)
    eyes, dyn = mata(c), []
    for sd, o in zip("LR", eyes):
        B.add(o, "scale", 3)
        fc = bag.fcurves.find(f'["blink{sd}"]')
        v = np.array([fc.evaluate(f) for f in F])
        edges = [f0, *[x for x in cuts if f0 < x <= f1], f1 + 1]
        base = np.empty_like(v)
        for a, z in zip(edges, edges[1:]):  # di dalam satu potongan saja
            q = v[a - f0 : z - f0]
            base[a - f0 : z - f0] = [np.percentile(q[max(0, i - 16) : i + 17], 30) for i in range(len(q))]
        d = np.clip((v - base) / np.maximum(1 - base, 0.05), 0, 1)
        d = np.where(d > 0.12, d, 0)
        dyn.append(d)
        fc.keyframe_points.clear()
        fc.keyframe_points.add(len(F))
        fc.keyframe_points.foreach_set("co", np.stack([F, np.minimum(v, np.where(d > 0, base, v))], 1).ravel())
        fc.update()
    for i, f in enumerate(F):
        for o, d in zip(eyes, dyn):
            tipis(o, d[i])
        B.snap(int(f))
    B.write(cuts)


def cicil(sc, OUT, label, f0, f1, T0, geser=0, tiap=None):
    """HD bertahap: 8 frame per langkah, berhenti di anggaran waktu, lanjut dari frame yang belum ada.
    geser = nomor frame episode dikurangi nomor frame adegan. tiap(f) dipanggil sebelum tiap langkah dan mengembalikan frame akhir potongan."""
    budget = float(os.environ.get("V62_ANGGARAN", "235"))
    name = lambda f: OUT / f"frame_{f + geser:04d}.jpg"
    OUT.mkdir(parents=True, exist_ok=True)
    todo, done, t1 = [f for f in range(f0, f1 + 1) if not name(f).is_file()], 0, time.time()
    sc.frame_step, sc.render.use_overwrite = 1, True
    part = OUT / "_"
    part.mkdir(exist_ok=True)
    while todo:
        stop = tiap(todo[0]) if tiap else f1
        if stop is None:
            break  # potongan berikutnya memakai set lain: proses baru
        run_ = [todo[0]]
        while len(run_) < 8 and len(todo) > len(run_) and todo[len(run_)] == run_[-1] + 1 and run_[-1] < stop:
            run_.append(todo[len(run_)])
        pace = (time.time() - t1) / done if done else 4.0
        if time.time() - T0 + pace * len(run_) > budget and done:
            break
        sc.frame_start, sc.frame_end = run_[0], run_[-1]
        sc.render.filepath = str(part / "frame_####")
        bpy.ops.render.render(animation=True)
        for f in run_:  # nama jadi hanya untuk frame yang utuh
            (part / f"frame_{f:04d}.jpg").replace(name(f))
        todo, done = todo[len(run_) :], done + len(run_)
    print(f"[HD] Sh{label} +{done} frame, sisa {len(todo)}, {(time.time() - t1) / max(done, 1):.2f} dtk/frame, siap {t1 - T0:.0f} dtk", flush=True)
    if todo:
        sys.stdout.flush()
        os._exit(7)
    print(f"[SELESAI] Sh{label} HD", flush=True)


def akhir(OUT, post):
    """Efek akhir V5 selalu dari salinan, frame asli tetap."""
    if post and not (OUT / "post.ok").is_file():
        jadi = OUT.with_name(OUT.name + "_post")
        shutil.rmtree(jadi, ignore_errors=True)
        shutil.copytree(OUT, jadi, ignore=shutil.ignore_patterns("_"))
        post(jadi)
        (OUT / "post.ok").write_text("ok")


def hemat():
    """Kurangi memori tanpa mengubah gambar: mesh model yang diimpor berkali-kali dipakai bersama, peta bayangan dan kekasaran 2K jadi 1K."""
    utama, sama = {}, 0
    for o in bpy.data.objects:
        if o.type != "MESH" or len(o.data.vertices) < 3000 or o.data.shape_keys or o.modifiers:
            continue
        m = o.data
        n = len(m.vertices)
        sidik = (m.name.split(".")[0], n, len(m.polygons), *(round(x, 5) for i in (0, n // 3, n // 2, n - 1) for x in m.vertices[i].co))
        if sidik in utama and utama[sidik] != m:
            o.data, sama = utama[sidik], sama + 1
        utama.setdefault(sidik, m)
    kecil = 0
    for i in bpy.data.images:
        if i.size[0] >= 2048 and i.name.lower().split(".")[0] in ("ao", "rough", "wood_rough", "nor"):
            i.scale(1024, 1024)
            kecil += 1
    bpy.data.orphans_purge(do_recursive=True)
    print(f"[HEMAT] mesh dipakai bersama={sama} peta 1K={kecil}")


# Gerak patah satu frame bawaan skrip asli -> gerak mengalir. (episode, shot): [(rig, bagian, dari, sampai)], nomor frame episode.
# bagian: "kepala" = kepala saja, "badan" = semua kecuali jari, "semua" = semua tulang.
JEMBATAN = {
    ("P01", "02"): [("RIG_Bagas", "kepala", 181, 192)],  # Om Aris mengangkat muka setelah tanda tangan
    ("P02", "01"): [("RIG_BagasH", "badan", 6, 14), ("RIG_BagasH", "badan", 58, 67), ("RIG_BagasH", "badan", 67, 73), ("RIG_Bagas", "badan", 83, 92), ("RIG_Bagas", "badan", 92, 97)],  # menepuk bahu Damar
    ("P02", "02"): [("RIG_Bagas", "badan", 430, 435)],  # sentakan badan tanpa alasan
    ("P02", "03"): [("RIG_Bagas", "badan", 759, 766), ("RIG_Bagas", "badan", 767, 773)],  # tangan bergeser supaya jempol sampai ke tombol kirim
    ("P03", "01"): [("RIG_Damar", "semua", 57, 69), ("RIG_Hendra", "semua", 57, 69)],  # berjalan lalu berhenti
    ("P03", "05"): [("RIG_Damar", "kepala", 1148, 1160)],
    ("P03", "06"): [("RIG_Bagas", "kepala", 1353, 1367)],
    ("P03", "07"): [("RIG_Bagas.001", "semua", 1712, 1724), ("RIG_Bagas.002", "semua", 1712, 1724)],
    ("E03", "02"): [("Arm_Dedi", "kepala", 297, 309), ("Arm_Dedi", "kepala", 334, 346)],
}


def jembatan(Bake, ep, nn, geser=0):
    """Pasang di Bake.write: di dalam jendela, pose mengalir dari pose awal ke pose akhir jendela."""
    daftar, asli = JEMBATAN.get((ep, nn), []), Bake.write

    def campur(a, arr, i, j):
        x, y = arr[i].copy(), arr[j].copy()
        if a == "rotation_quaternion":
            x, y = x / np.linalg.norm(x), y / np.linalg.norm(y)
            y = -y if np.dot(x, y) < 0 else y
        elif a == "rotation_euler":
            y = x + (y - x + np.pi) % (2 * np.pi) - np.pi
        for k in range(i + 1, j):
            u = (k - i) / (j - i)
            u = u * u * (3 - 2 * u)
            v = x + (y - x) * u
            if a == "rotation_quaternion":
                th = math.acos(min(1.0, float(np.dot(x, y))))
                v = v / np.linalg.norm(v) if th < 1e-4 else (math.sin((1 - u) * th) * x + math.sin(u * th) * y) / math.sin(th)
            arr[k] = v

    def write(s, cuts=()):
        for (idb, path), (st, a, n, arr) in s.ch.items():
            for rig, bagian, dari, sampai in daftar:
                tulang = path.split('"')[1] if path.startswith("pose.bones") else ""
                i, j = dari - geser - s.f0, sampai - geser - s.f0
                if idb.name != rig or not tulang or i < 0 or j >= s.nf or (bagian == "kepala" and tulang != "head"):
                    continue
                if bagian == "badan" and not tulang.split(".")[0] in ("root", "hips", "spine", "chest", "neck", "head", "upperarm", "lowerarm", "wrist", "hand", "upperleg", "lowerleg", "foot", "toes"):
                    continue
                campur(a, arr, i, j)
                s.jembatan = getattr(s, "jembatan", 0) + 1
        if getattr(s, "jembatan", 0):
            print(f"[TATA] gerak dihaluskan: {s.jembatan} kanal", flush=True)
        return asli(s, cuts)

    Bake.write = write


def gerak(sc, f0, f1, cuts, geser=0):
    """V62_GERAK=1: pindai kepala dan tangan semua tokoh tiap frame, laporkan lompatan yang bukan pergantian kamera. Tidak merender."""
    from math import degrees
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_viewport = True
    rig = [o for o in bpy.data.objects if o.type == "ARMATURE" and "head" in o.pose.bones]
    data = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for o in rig:
            e = o.evaluated_get(dg)
            for b in ("head", "chest", "hand.l", "hand.r", "wrist.l", "wrist.r"):
                if b in e.pose.bones:
                    m = e.matrix_world @ e.pose.bones[b].matrix
                    data.setdefault((o.name, b), []).append((m.to_quaternion(), m.to_translation()))
    n = 0
    for (o, b), d in data.items():
        put = [degrees(2 * math.acos(min(1, abs(x[0].dot(y[0]))))) for x, y in zip(d, d[1:])]
        jrk = [(x[1] - y[1]).length for x, y in zip(d, d[1:])]
        for i in range(len(put)):
            f = f0 + i + 1
            if f in cuts:
                continue
            w = lambda v: sorted(v[max(0, i - 5):i] + v[i + 1:i + 6])[-3:][0] if len(v) > 6 else 0
            if (b == "head" and put[i] > 7 and put[i] > 2.5 * w(put)) or (b != "head" and jrk[i] > .05 and jrk[i] > 2.5 * w(jrk)):
                n += 1
                print(f"[LOMPAT] f{f + geser} {o} {b} {put[i]:.0f} derajat {jrk[i] * 100:.0f} cm")
    for f in [int(x) - geser for x in os.environ["V62_GERAK"].split(",") if int(x) > 1]:  # deret angka di sekitar satu frame
        for (o, b), d in data.items():
            if b in ("head", "chest", "wrist.l", "wrist.r"):
                r = range(max(0, f - f0 - 9), min(len(d) - 1, f - f0 + 9))
                print(f"[LOMPAT] deret f{f + geser} {o} {b}", " ".join(f"{degrees(2 * math.acos(min(1, abs(d[i][0].dot(d[i + 1][0]))))):.0f}/{(d[i][1] - d[i + 1][1]).length * 100:.0f}" for i in r), "mulai", f0 + r[0] + 1 + geser)
    print(f"[GERAK] {len(rig)} rig, {f1 - f0 + 1} frame, {n} lompatan", flush=True)


def ringankan_pohon(rasio=0.45):
    """Set pos kopi: pohon 431 ribu titik hanya terlihat sebagai pucuk daun. Setengah titik cukup, memori di bawah batas."""
    pohon = [o for o in bpy.data.objects if o.name.startswith("tree_small_02")]
    if pohon:
        m = pohon[0].modifiers.new("ringan", "DECIMATE")
        m.ratio = rasio
        baru = bpy.data.meshes.new_from_object(pohon[0].evaluated_get(bpy.context.evaluated_depsgraph_get()))
        pohon[0].modifiers.clear()
        for o in pohon:
            o.data = baru
        bpy.data.orphans_purge(do_recursive=True)
        print("[TATA] pohon", len(baru.vertices))


def ekspor_tokoh(c, file):
    """Tokoh yang sudah dibake (gerak, jari, kedipan) disimpan sebagai aset, supaya episode lain memakai orang yang sama persis."""
    file.parent.mkdir(parents=True, exist_ok=True)
    semua = {c.root, c.arm, *c.root.children_recursive, *c.arm.children_recursive}
    semua |= {o for o in bpy.data.objects if o.parent in semua}
    bpy.data.libraries.write(str(file), semua, fake_user=True, compress=True)
    print(f"[TATA] ekspor {c.name}: {len(semua)} objek, {file.stat().st_size / 1e6:.0f} MB")


def impor_tokoh(file, geser_frame):
    with bpy.data.libraries.load(str(file), link=False) as (a, b):
        b.objects = a.objects
    aksi = set()
    for o in b.objects:
        bpy.context.scene.collection.objects.link(o)
        for d in (o, o.data, getattr(o.data, "shape_keys", None)):
            if d and getattr(d, "animation_data", None) and d.animation_data.action:
                aksi.add(d.animation_data.action)
        for slot in o.material_slots:
            if slot.material and slot.material.node_tree and slot.material.node_tree.animation_data and slot.material.node_tree.animation_data.action:
                aksi.add(slot.material.node_tree.animation_data.action)
    for a in aksi:
        for lapis in a.layers:
            for strip in lapis.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for k in fc.keyframe_points:
                            k.co.x += geser_frame
                            k.handle_left.x += geser_frame
                            k.handle_right.x += geser_frame
                        fc.update()
    print(f"[TATA] impor {file.name}: {len(b.objects)} objek, {len(aksi)} gerak")
    return list(b.objects)
