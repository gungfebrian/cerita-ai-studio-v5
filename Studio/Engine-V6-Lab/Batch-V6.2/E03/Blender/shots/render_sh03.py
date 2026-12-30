"""Sh03 ANGIN TETAP BAHAGIA: iklan parfum senja keemasan untuk kipas angin; KTP-nya terbang."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_e03 import *
S = Shot("Sh03"); e = S.ev; c = e["pinjol"]; K = kosan(); emas(K); kp, sp = Kipas(FAN, 14), Sepeda(BIKE, HD); kl = Kelopak((-1.75,1.15,1.05), 40, 3, (1.4,1.3,1.0)); kt = card("KTPAngin", .30, .188, (0,0,-3), te("KTPAngin", "ktp.png", .35)); fl = light('AREA', "Silau", (-2.9,2.6,2.0), (1.,.62,.26), 260, .7, (-1.8,1.5,1.1))
def upd(f):
    t = (f-1)/FPS; kp.pose(t*.62, nod=-3+3*math.sin(t*.9), sway=.8); kl.pose(t*.75); sp.pose(f, t, 1.); q = (f-c-20)/70
    kt.location = V((-1.78,1.30,1.02))+V((.10+1.0*q*q,-.30*q,.10*q+.20*math.sin(q*5))) if q > 0 else (0,0,-3); kt.rotation_euler = (R(90+18*math.sin(t*5)),R(-10+30*math.sin(t*3.3)),R(12+26*math.sin(t*2.7)))
    if f < c: cr.preset_deadpan_breathing(S.cam, f, S.f0, c, (-1.52,.02,1.12), (-1.85,1.65,1.02), push_in_m=.24, lens=42, handheld=.45)
    else: cr.preset_parallax_truck(S.cam, f, c, S.f1, (-2.30,.05,.98), (.36,.05,.06), (-1.78,1.60,1.00), lens=38, handheld=.45)
S.run(upd, [], kp.objs()+sp.objs()+kl.objs()+[kt], cuts=[c])
