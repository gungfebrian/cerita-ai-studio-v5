"""Sh08 BERSAMBUNG: mata Damar menyipit di bengkel -> Jumat subuh, pos kopi: hanya kaki, sandal jepit & lentera saksi yang terlihat."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[3]/"Part-03/Blender")]
from set_p03 import *
S = Shot("Sh08"); e = S.ev; c = e["pos"]; OX = 60.; D, N = damar(), hendra(False); A = Asep(); Char.sample(D, ["Idle_A", "Walking_A"]); sample_jomok(A, ["Jomok_SideLounge"])
b4 = set(bpy.data.objects); P = pos_kopi(); baru = [o for o in bpy.data.objects if o not in b4 and o.parent is None]
for o in baru: o.location.x += OX
bgP = P.bg; wP = bpy.context.scene.world; K = bengkel(); wK = bpy.context.scene.world; bpy.context.scene.world = wP; mt = light('AREA', "MataH", (-.6,.1,2.2), kelvin(5200), 14, .7, (.3,-.85,1.6))
selimut = box("SarungTidur", (.62,.62,.34), (OX+.18,-.02,.74), mat("KainSarung", (.10,.22,.20), .95), rot=(0,0,R(4)), bev=.15, seg=6)
def upd(f):
    t = (f-S.f0)/FPS; w = f < c; [fall(o, f) for o in K.hujan]; bgP.inputs[1].default_value = .06 if w else .42; u = ramp(f, S.f0+10, S.f0+30); y = (f-c)/FPS
    if w: D.set(.32,-.80,170); D.clip("Idle_A", t/1.9); D.look((-.32,.35,1.62), .92, roll=-2); D.eyes(.05 if S.f0+5 <= f < S.f0+8 else .82-.22*u)
    else: k = max(0, 1-y/1.9); D.set(OX-1.55-.55*k,-1.95-.35*k,150); D.clip("Idle_A", t/1.9, ("Walking_A", y/1.05), 1 if k > .02 else 0); D.look((OX+.1,0,.8), .9); D.eyes(.7)
    N.set(-.36,.40,25); N.clip("Idle_A", .3+t/1.7); N.look((.32,-.8,1.6), .9); N.eyes(.8)
    A.set(OX+0,0,-90,.45); A.clip("Jomok_SideLounge", t/4.6); A.eyes(0); A.mouth(0)
    if w: cr.preset_deadpan_breathing(S.cam, f, S.f0, c, (.50,.74,1.60), (.32,-.80,1.50), push_in_m=.16, lens=33, handheld=.6)
    else: cr.preset_parallax_truck(S.cam, f, c, S.f1, (OX-1.02,-3.30,1.42), (.26,.35,-.10), (OX-.58,.10,1.0), lens=30, handheld=.6)
def post(d): subprocess.check_call([str(ROOT/"01R-Empat-Menit/Audio/.venv-voxcpm/bin/python"), str(P1/"post_fx.py"), "tamat", str(d), *map(str, (S.f0, S.f1-34, S.f1-34, S.f1)), "Siapa saksi", "yang tidur di", "pos belakang?"])
S.run(upd, [D, N, A], K.hujan, cuts=[c], props=[(bgP.inputs[1], "default_value")], post=post)
