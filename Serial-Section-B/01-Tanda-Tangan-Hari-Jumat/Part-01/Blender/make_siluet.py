"""siluet Om Aris & Bagas (dari rig asli) -> tex/siluet_*.png (alpha), dipakai sebagai bayangan di kaca film Sh08"""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
from sb01_set import *
import subprocess
S = Shot("Sh01"); sc = bpy.context.scene; A, G = aris(), bagas(); Char.sample(A, ["Idle_A", "Idle_B"]); sc.render.film_transparent = True; sc.use_nodes = False; sc.render.use_compositing = False; sc.render.use_motion_blur = False
cam = bpy.data.objects.new("Orto", bpy.data.cameras.new("Orto")); sc.collection.objects.link(cam); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.7; cam.location = (0,-6,1.55); cam.rotation_euler = (R(90),0,0); sc.camera = cam; sc.render.resolution_x = sc.render.resolution_y = 512; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
for n, c, o, d in (("aris", A, G, 68), ("bagas", G, A, -68)):
    c.set(0,0,d); o.set(40,0,0); [q.clip("Idle_A", .3) for q in (c, o)]; c.look((3 if d > 0 else -3,-1.0,1.7), .9); [q.apply() for q in (A, G)]; bpy.context.view_layer.update(); sc.render.filepath = str(HERE/f"tex/siluet_{n}.png"); bpy.ops.render.render(write_still=True)
