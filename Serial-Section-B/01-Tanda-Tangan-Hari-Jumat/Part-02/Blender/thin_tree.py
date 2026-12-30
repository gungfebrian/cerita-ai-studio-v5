"""Pohon CC0 2,06 juta segitiga -> versi latar: 1 dari 5 helai daun disimpan & diperbesar 1,9x (siluet sama, RAM ~1/4)."""
import bpy, numpy as np; from pathlib import Path
H = Path(__file__).resolve().parent/"cc0"; bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(H/"tree_small_02.blend"), link=False) as (a, b): b.objects = list(a.objects)
O = list(b.objects); o = next(x for x in O if x.type == 'MESH'); me = o.data; n = len(me.polygons); nv = len(me.vertices)
vi = np.empty(n*3, np.int32); me.loops.foreach_get("vertex_index", vi); vi = vi.reshape(-1,3); mi = np.empty(n, np.int32); me.polygons.foreach_get("material_index", mi); co = np.empty(nv*3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1,3); uv = np.empty(n*6, np.float32); me.uv_layers[0].uv.foreach_get("vector", uv); uv = uv.reshape(-1,3,2)
lo = np.minimum.accumulate(vi.min(1)[::-1])[::-1]; hi = np.maximum.accumulate(vi.max(1)); k = np.flatnonzero(np.r_[True, lo[1:] > hi[:-1]]); e = np.r_[k[1:], n]; rn = np.random.default_rng(3); leaf = np.array([m.name.endswith("leaves") for m in me.materials]); keep = np.zeros(n, bool)
for a_, b_ in zip(k, e):
    if not leaf[mi[a_]]: keep[a_:b_] = True
    elif rn.random() < .20:
        keep[a_:b_] = True; v0, v1 = vi[a_:b_].min(), vi[a_:b_].max()+1; c = co[v0:v1].mean(0); co[v0:v1] = c+(co[v0:v1]-c)*1.9
F = vi[keep]; used = np.unique(F); mp = np.full(nv, -1, np.int32); mp[used] = np.arange(len(used)); F = mp[F]; N = bpy.data.meshes.new("PohonRingan"); N.vertices.add(len(used)); N.vertices.foreach_set("co", co[used].ravel()); N.loops.add(F.size); N.loops.foreach_set("vertex_index", F.ravel()); N.polygons.add(len(F)); N.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); [N.materials.append(m) for m in me.materials]; N.polygons.foreach_set("material_index", mi[keep]); N.uv_layers.new(name="UVMap").uv.foreach_set("vector", uv[keep].ravel()); N.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); N.update(calc_edges=True); N.validate(); o.data = N; bpy.data.meshes.remove(me)
print("[TRI]", len(F)); bpy.data.libraries.write(str(H/"tree_small_02_ringan.blend"), set(O), compress=True)
