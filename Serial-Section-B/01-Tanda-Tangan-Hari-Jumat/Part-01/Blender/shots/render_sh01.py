"""Sh01 BELUM 40 HARI: Damar mendorong map akta ke Om Aris; printer 3 lembar di antara mereka."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sb01_set import *
S = Shot("Sh01"); e = S.ev; D, A = damar(), aris(); Char.sample(D, ["Sit_Chair_Idle"]); K = build(); mode(K, "office"); cup((-.66,2.17,.74)); M = folder("Akta", "akta1", (0,2.2,.74), rz=180); P = pen(); P.location = (-.30,2.60,.752); P.rotation_euler = (R(90),0,R(70))
light('AREA', "IsiBarat", (-2.0,2.3,1.9), kelvin(5200), 22, 1.2, (0,2.4,1.4))
def upd(f):
    t = (f-S.f0)/FPS; u = ramp(f, e["dorong"], e["dorong"]+44); fy = 2.16+.26*u; M.location = (.02+.02*u, fy, .74); rainfall(K, f)
    D.seat(-.24,1.34,180); D.clip("Sit_Chair_Idle", t/3.6); D.tilt("spine", 5+9*u); D.look((.10,2.75,1.62), .9); D.hand("r", (.03+.02*u, fy-.20, .815), (0,1,-.10)); D.hand("l", (-.52,2.02,.815), (.25,1,-.1)); D.eyes(.72); D.mouth(0)
    A.seat(.16,3.36,0); A.clip("Sit_Chair_Idle", .4+t/3.9); A.tilt("spine", 4+6*u); A.look((-.02,2.2+.2*u,1.0), .7, pmax=20); A.hand("l", (.24,2.80-.10*ramp(f, e["dorong"]+30, e["dorong"]+70),.815), (-.25,-1,-.1)); A.hand("r", (-.30,2.78,.815), (.2,-1,-.1)); A.eyes(.80); A.mouth(0)
    cr.preset_parallax_truck(S.cam, f, S.f0, S.f1, (-2.30,2.06,1.62), (.05,.24,0), (.06,2.36,1.24), lens=27, handheld=.7)
S.run(upd, [D, A], [M]+K.rain+[K.debu])
