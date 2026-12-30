"""Sh04 JUMAT 20.30: kantor hujan; Om Aris manis palsu, Bagas berdiri di belakangnya; Damar tenang."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p03 import *
S = Shot("Sh04"); e = S.ev; c = e["daripada"]; D, A, G = damar(), aris(), bagas(False); Char.sample(D, ["Sit_Chair_Idle", "Idle_A"]); K = printer3(build()); mode(K, "office"); cup((-.66,2.17,.74)); light('AREA', "IsiBarat", (-2.0,2.3,1.9), kelvin(5200), 22, 1.2, (0,2.4,1.4)); light('AREA', "RimG", (1.6,3.9,2.4), kelvin(6500), 20, .8, (.8,3.4,1.6))
def upd(f):
    t = (f-S.f0)/FPS; rainfall(K, f); cetak(K, 0); v = S.lip("aris", f); s = ramp(f, c, c+12)
    A.seat(.10,3.30,0); A.clip("Sit_Chair_Idle", t/3.9); A.tilt("spine", 6+6*s+2*v); A.tilt("chest", 0, 0, 3*math.sin(t*1.5)); A.look((-.24,1.9,1.60), .92, roll=4+2*math.sin(t*1.3)); A.hand("r", V((-.28,2.82,.815)).lerp(V((-.24,2.66,.92)), s), V((.2,-1,-.1)).lerp(V((.1,-1,.35)), s), V((0,0,1)).lerp(V((-.7,0,-.6)), s)); A.hand("l", (.34,2.80,.815), (-.25,-1,-.1)); A.eyes(.70); A.mouth(v)
    G.set(-.42,4.02,12); G.clip("Idle_A", .3+t/1.6); G.tilt("spine", 3); G.look((-.2,1.9,1.5), .9, roll=-4); G.eyes(.66); D.seat(-.24,1.34,180); D.clip("Sit_Chair_Idle", t/3.6); D.tilt("spine", 5); D.look((.10,2.9,1.62), .94); D.hand("l", (-.46,2.02,.815), (.25,1,-.1)); D.hand("r", (.0,2.02,.815), (-.25,1,-.1)); D.eyes(.72)
    if f < c: cr.preset_ots_reverse(S.cam, f, S.f0, c, (-1.42,1.48,1.64), (-.02,3.02,1.36), lens=25)
    else: cr.preset_deadpan_breathing(S.cam, f, c, S.f1, (-1.22,1.84,1.62), (.06,2.96,1.44), push_in_m=.22, lens=30, handheld=.6)
S.run(upd, [D, A, G], K.rain+[K.debu], cuts=[c])
