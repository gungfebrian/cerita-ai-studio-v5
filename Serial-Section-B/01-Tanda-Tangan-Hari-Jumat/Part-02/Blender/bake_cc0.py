"""Model CC0 (.gltf berat) -> .blend ringkas di Part-02/Blender/cc0/ ; dipanggil sekali per model, mesh disederhanakan & digabung."""
import bpy, sys; from pathlib import Path
A = sys.argv[sys.argv.index("--")+1:]; model, rasio = A[0], float(A[1]); H = Path(__file__).resolve().parent; ROOT = H.parents[3]; sys.dont_write_bytecode = True; sys.path.insert(0, str(ROOT/"Studio/Alat")); import photoreal_eevee_mac as pem
bpy.ops.wm.read_factory_settings(use_empty=True); O = pem.import_photoreal_model(model); M = [o for o in O[1:] if o.type == 'MESH']; print("[TRI]", model, len(M), sum(len(o.data.polygons) for o in M), flush=True)
if rasio < 1:
    for o in M: d = o.modifiers.new("d", 'DECIMATE'); d.ratio = rasio; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="d")
print("[TRI2]", sum(len(o.data.polygons) for o in M), flush=True)
for im in bpy.data.images:
    if im.size[0] > 1024: im.scale(1024, 1024)
    if im.size[0]: im.pack()
(H/"cc0").mkdir(exist_ok=True); bpy.data.libraries.write(str(H/"cc0"/f"{model}.blend"), set(O), compress=True)
