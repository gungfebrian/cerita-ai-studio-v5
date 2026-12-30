"""Sh06 DI ATAS MATERAI: Om Aris menepis halaman 4, merebut pena, tanda tangan; Damar menatap dingin."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p03 import *
S = Shot("Sh06"); e = S.ev; c, c1 = e["kesempatan"], e["tepat"]; D, A, G = damar(), aris(), bagas(False); Char.sample(D, ["Sit_Chair_Idle", "Idle_A"]); K = printer3(build()); mode(K, "office"); light('AREA', "IsiBarat", (-2.0,2.3,1.9), kelvin(5200), 22, 1.2, (0,2.4,1.4)); kl = light('AREA', "KilauMata", (.7,3.0,2.2), AMBER, 16, .5, (-.24,1.9,1.7)); MR = map_tutup("MapNotaris", "map_merah.png", (-.52,2.36,.742), (.42,.085,.045), .040, 172)
M1 = folder("Akta", "akta1", (.04,2.52,.74), rz=180); M2 = folder("Akta2", "akta2", (.04,2.52,.74), rz=180); P = pen(); A.attach("hand.r", P, (-1.0,-.035,.995), (R(10),R(28),0)); mk = light('AREA', "IsiAkta", (-.5,1.9,1.7), kelvin(4600), 8, .4, (.0,2.5,.75))
def upd(f):
    t = (f-S.f0)/FPS; rainfall(K, f); cetak(K, 0); v = S.lip("aris", f); d2 = f >= e["ttd"]-2; tp = ramp(f, S.f0+6, S.f0+18)*(1-ramp(f, S.f0+30, S.f0+42)); pn = ramp(f, e["pena"], e["pena"]+16)
    for m, h in ((M1, d2), (M2, not d2)):
        for x in [m]+list(m.children): x.hide_render = h
    sg = max(0, min(1, (f-e["kunci"]+10)/max(8, e["ttd"]-e["kunci"]+8))); sx, sy = -.11+.13*sg, 2.63+.018*math.sin(f*1.15)*(0 < sg < 1); P.hide_render = f < e["pena"]
    for x in P.children: x.hide_render = f < e["pena"]
    MR.location = V((-.36,2.42,.742))+V((-.24,-.06,0))*ramp(f, S.f0+12, S.f0+22)
    A.seat(.16,3.36,0); A.clip("Sit_Chair_Idle", t/3.9); A.tilt("spine", 7+5*pn+2*v); A.look((-.24,1.95,1.62) if f < e["pena"] else (.0,2.5,.9), .9, pmax=24, roll=3+2*math.sin(t*1.4)); base = V((-.22,2.74,.85)).lerp(V((-.48,2.56,.95)), tp); A.hand("r", base.lerp(V((-sx-.02,sy+.10,.86+.008*math.sin(f*1.9)*(0 < sg < 1))), pn), V((-.35,-1,-.1)).lerp(V((.10,-1,-.30)), pn)); A.hand("l", (.40,2.78,.815), (-.3,-1,-.1)); A.eyes(.66); A.mouth(v)
    G.set(-.42,4.02,12); G.clip("Idle_A", .3+t/1.6); G.look((0,2.5,.9), .9, pmax=20); G.eyes(.66); u = ramp(f, c+4, c+34); D.seat(-.24,1.34,180); D.clip("Sit_Chair_Idle", .3+t/3.6); D.tilt("spine", 6); D.look((.45,2.9,1.62), .95); D.hand("l", (-.46,2.02,.815), (.3,1,-.1)); D.hand("r", (.02,2.02,.815), (-.3,1,-.1)); D.eyes(.74-.18*u)
    if f < c: cr.preset_deadpan_breathing(S.cam, f, S.f0, c, (-1.24,1.80,1.70), (.04,2.92,1.38), push_in_m=.18, lens=27, handheld=.7)
    elif f < c1: cr.preset_snap_crash_zoom(S.cam, f, c, c+34, (1.05,3.00,1.60), (.72,2.72,1.66), (-.18,1.80,1.62), 26, 34, dutch_deg=-3)
    else: cr.preset_snap_crash_zoom(S.cam, f, e["ttd"]-8, e["ttd"]+6, (-.80,2.30,1.46), (-.64,2.40,1.30), (.0,2.62,.80), 29, 33, dutch_deg=-2.5, impact_frames=[(e["ttd"], .6)])
S.run(upd, [D, A, G], K.rain+[K.debu, M1, M2, P, MR]+list(M1.children)+list(M2.children)+list(P.children), cuts=[c, c1])
