"""Sh05 TIGA LEMBAR: printer mengeluarkan tepat 3 lembar, LED habis kertas berkedip (Chekhov #1); Damar menawarkan halaman keempat."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p03 import *
S = Shot("Sh05"); e = S.ev; c, c1 = e["habis"], e["mau"]; D, A = damar(True), aris(False); Char.sample(D, ["Sit_Chair_Idle"]); K = printer3(build()); mode(K, "office"); light('AREA', "IsiBarat", (-2.0,2.3,1.9), kelvin(5200), 22, 1.2, (0,2.4,1.4)); MR = map_tutup("MapNotaris", "map_merah.png", (0,0,-3), (.42,.085,.045), .040); light('AREA', "MukaD", (.6,2.9,2.2), kelvin(5000), 12, .6, (-.24,1.8,1.6)); lp = light('AREA', "IsiPrinter", (.15,1.75,1.5), kelvin(5200), 7, .4, (.6,2.3,.85))
def upd(f):
    t = (f-S.f0)/FPS; rainfall(K, f); v = S.lip("damar", f); cetak(K, 3*max(0, (f-e["cetak"]))/max(1, e["kosong"]-e["cetak"])); K.ledK.hide_render = not (f >= e["kosong"] and ((f-e["kosong"])//5) % 2 == 0); q = ramp(f, c1-4, c1+12); s = ramp(f, e["sisanya"]-4, e["sisanya"]+8)
    A.seat(.16,3.36,0); A.clip("Sit_Chair_Idle", .4+t/3.9); A.tilt("spine", 6); A.look((-.2,1.9,1.5), .9); A.eyes(.7); A.hand("l", (.34,2.80,.815), (-.25,-1,-.1)); A.hand("r", (-.24,2.80,.815), (.2,-1,-.1))
    D.seat(-.24,1.34,180); D.clip("Sit_Chair_Idle", t/3.6); D.tilt("spine", 6+3*q); D.look((.55,2.35,1.0) if f < c+16 else (.12,2.9,1.62), .92, pmax=22); D.eyes(.05 if c+30 <= f < c+33 else .74); D.mouth(v); mp = V((-.42,2.12,.742)).lerp(V((-.14,2.36,.742)), q); MR.location = mp if f >= c else (0,0,-3); MR.rotation_euler = (0,0,R(180-6*q))
    D.hand("l", mp+V((-.05,-.22,.10)), (.15,1,-.15)); D.hand("r", V((.04,2.02,.815)).lerp(V((.30,2.10,.95)), s*(1-q)), V((-.25,1,-.1)).lerp(V((.7,.7,.15)), s*(1-q)))
    if f < c: cr.preset_parallax_truck(S.cam, f, S.f0, c, (.52,1.36,1.40), (.10,.10,-.06), (.61,2.22,.86), lens=30, handheld=.5)
    elif f < c1: cr.preset_ots_reverse(S.cam, f, c, c1, (1.05,3.00,1.62), (-.16,1.82,1.42), lens=27)
    else: cr.preset_deadpan_breathing(S.cam, f, c1, S.f1, (.98,2.88,1.78), (-.16,1.96,1.24), push_in_m=.20, lens=28, handheld=.6)
S.run(upd, [D, A], K.rain+[K.debu, MR, K.ledK]+K.keluar, cuts=[c, c1])
