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
