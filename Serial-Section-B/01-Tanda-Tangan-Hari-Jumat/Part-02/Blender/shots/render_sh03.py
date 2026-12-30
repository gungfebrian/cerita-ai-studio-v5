"""Sh03 AKTING PASRAH: Damar berbohong lesu (diaduk pelan) -> makro jempol Bagas mengetik."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p02 import *
S = Shot("Sh03"); e = S.ev; D, G = damar(True), bagas(False); Char.sample(D, ["Sit_Chair_Idle"]); K = ruang_makan(); sky("kloppenheim_06_puresky", .22, .5, (.80,.86,.92)); H, L = hp_chat(); bubur((-.13,-.34,.742)); hl = light('AREA', "CahayaHP", (.60,.80,.68), kelvin(7500), .7, .16, (.2,1.0,1.0)); c, c1 = e["semalam"], e["ketik"]; kf = light('AREA', "MataDamar", (.5,.3,2.1), DAY, 9, .6, (0,-1.0,1.6))
def upd(f):
    t = (f-S.f0)/FPS; v = S.lip("damar", f); m = f >= c1; k = f*.15; lf = ramp(f, c+4, c+16)*(1-ramp(f, c1-20, c1-6))
    D.seat(0,-1.00,180); D.clip("Sit_Chair_Idle", .2+t/3.8); D.tilt("spine", 11+2*math.sin(t*.9)); D.look((.10+.25*lf,-.20+.5*lf,.92+.45*lf), .85, pmax=22, roll=-4); D.hand("r", (.285+.022*math.cos(k),-.54+.022*math.sin(k),.90), (-.05,.9,-.45)); D.hand("l", (-.28,-.58,.80), (.4,1,-.1)); D.eyes(.05 if c-6 <= f < c-3 else .52); D.mouth(v)
    G.seat(0,1.04,0); G.clip("Sit_Chair_Idle", t/3.5); G.tilt("spine", 7); G.look((0,-.62,1.58), .9); G.eyes(.7); G.hand("r", (-.24,.62,.80), (.3,-1,-.1)); tp = .016*abs(math.sin(f*.95))*(e["jempol"] <= f < e["kirim"]); pegang_hp(G, H, tp)
    layar(L, 4 if f >= e["kirim"] else 3 if f >= e["k3"]+4 else 2 if f >= e["k2"]+3 else 1 if f >= e["k1"]+3 else 0)
    if f < c: cr.preset_ots_reverse(S.cam, f, S.f0, c, (1.0,2.0,1.78), (-.02,-.80,1.34), lens=29)
    elif not m: cr.preset_deadpan_breathing(S.cam, f, c, c1, (.46,.84,1.60), (-.02,-.98,1.42), push_in_m=.20, lens=27, handheld=.6)
    else: cr.preset_deadpan_breathing(S.cam, f, c1, S.f1, (1.29,.86,.60), (.505,.70,.57), push_in_m=.12, lens=60, handheld=.5)
S.run(upd, [D, G], L+[H, K.debu], cuts=[c, c1])
