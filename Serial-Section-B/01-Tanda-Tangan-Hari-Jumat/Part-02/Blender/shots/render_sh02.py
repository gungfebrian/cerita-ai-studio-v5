"""Sh02 PANCINGAN BAGAS: OTS Damar -> Bagas sok peduli; profil dua orang: ramah di atas meja, ponsel menyala di bawahnya."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p02 import *
S = Shot("Sh02"); e = S.ev; D, G = damar(), bagas(); Char.sample(D, ["Sit_Chair_Idle"]); K = ruang_makan(); sky("kloppenheim_06_puresky", .22, .5, (.80,.86,.92)); H, L = hp_chat(); bubur((-.13,-.34,.742)); layar(L, 0); hl = light('AREA', "CahayaHP", (.56,.80,.66), kelvin(7500), .7, .16, (.15,1.1,1.2)); c, c1 = e["bukukas"], e["profil"]; sd = V((.10,-.20,.80))
def upd(f):
    t = (f-S.f0)/FPS; v = S.lip("bagas", f); s = ramp(f, e["sini"], e["sini"]+14); p = f >= c1; q = ramp(f, e["peluru"]-6, e["peluru"]+6)
    D.seat(0,-1.00,180); D.clip("Sit_Chair_Idle", .2+t/3.8); D.tilt("spine", 9); D.look((.05,-.34,.84), .85, pmax=24, roll=-2); k = f*.17; D.hand("r", (.285+.022*math.cos(k),-.54+.022*math.sin(k),.90), (-.05,.9,-.45)); D.hand("l", (-.30,-.58,.80), (.4,1,-.1)); D.eyes(.50)
    G.seat(0,1.04,0); G.clip("Sit_Chair_Idle", t/3.5); G.tilt("spine", 9+5*s+3*v); G.tilt("chest", 0, 0, 3*math.sin(t*1.4)); G.look((.0+.42*q*p,-.62,1.60-.62*q*p), .92, roll=5+2*math.sin(t*1.8)); G.eyes(.74 if not p else .60-.08*q)
    G.hand("r", V((-.26,.62,.80)).lerp(V((-.12,.40,.88)), s*(not p)), V((.3,-1,-.1)).lerp(V((.25,-1,.25)), s), V((0,0,1)).lerp(V((-.6,0,-1)), s*(not p))); pegang_hp(G, H); G.mouth(v)
    if f < c: cr.preset_ots_reverse(S.cam, f, S.f0, c, (-.98,-1.95,1.78), (.02,.80,1.34), lens=29)
    elif not p: cr.preset_deadpan_breathing(S.cam, f, c, c1, (-.80,-.30,1.58), (.03,.92,1.36), push_in_m=.14, lens=23, handheld=.7)
    else: cr.preset_parallax_truck(S.cam, f, c1, S.f1, (2.36,.02,1.04), (-.12,.08,.04), (.0,.04,1.06), lens=22, handheld=.6)
S.run(upd, [D, G], [K.debu], cuts=[c, c1])
