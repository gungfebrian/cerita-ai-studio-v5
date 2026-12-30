"""Sh03 REKAMAN POS KOPI: Asep menunjuk HP tiang malas-malasan -> whip pan -> layar rekaman 23:14."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p03 import *
S = Shot("Sh03"); e = S.ev; c0, c, c1, w = e["gue"], e["bilangin"], e["layar"], e["pelat"]; A, D = Asep(), damar(); Char.sample(D, ["Idle_A"]); sample_jomok(A, ["Jomok_SideLounge", "Jomok_BackhandSwat"]); P = pos_kopi(); ks = box("KartuMemori", (.030,.004,.024), (0,0,0), mat("MicroSD", (.02,.02,.025), .3), bev=.002); box("KmL", (.018,.0045,.010), (0,0,.004), mat("LisSD", (.80,.10,.06), .4), ks, bev=0)
def upd(f):
    t = (f-S.f0)/FPS; v = S.lip("asep", f); sw = max(0, min(.999, (f-e["melayang"]+8)/30)); z = ramp(f, c1-3, c1+10); slm = f >= c1
    A.set(0,0,-90,.45); A.clip("Jomok_SideLounge", t/4.6, ("Jomok_BackhandSwat", sw), 1 if 0 < sw < .999 else 0); A.tilt("head", 0, -3*math.sin(t*1.7)-3*v, 0); A.eyes(.62*(1-z)); A.mouth(0 if slm else v)
    if f < e["melayang"]-10: A.hand("r", V((-.05,-.52,1.12))+V((-.10,0,.05))*math.sin(t*2.2), (-.75,-.2,.6), (0,-.5,.6), w=.85*ramp(f, S.f0+2, S.f0+14)*(1-ramp(f, e["melayang"]-20, e["melayang"]-10)))
    D.set(-1.28,-1.05,128) if not slm else D.set(-1.55,.02,170); D.clip("Idle_A", t/1.9); D.look((.5,-.1,.95) if f < c0 else (-.90,.95,1.62), .92, pmax=22); D.eyes(.74); g = ramp(f, c1+2, c1+16)
    D.hand("r", (-.78,-.50,1.10), (.8,.4,.1), w=.85*(1-ramp(f, c0, c0+12))) if not slm else D.hand("r", V((-1.12,.45,1.15)).lerp(V((-.99,.80,1.50)), g), (.35,.9,.3), (.6,-.2,.6), w=g)
    ks.location = (.02,-.60,1.16) if f < c0 else (0,0,-3); P.sandal[1].rotation_euler = (R(90),0,R(3*math.sin(t*2.4)*(f > e["melayang"])))
    if f < c0: cr.preset_deadpan_breathing(S.cam, f, S.f0, c0, (-.10,-2.05,1.28), (.12,.0,.96), push_in_m=.18, lens=28, handheld=.6)
    elif f < c: cr.preset_whip_pan(S.cam, f, c0, c0+14, (.10,-1.35,1.50), (.55,0,.95), (-.98,.95,1.40), lens=27)
    elif not slm: cr.preset_deadpan_breathing(S.cam, f, c, c1, (.42,-1.72,1.14), (.30,.05,.98), push_in_m=.20, lens=28, handheld=.6)
    elif f < w: cr.preset_ots_reverse(S.cam, f, c1, w, (-.42,-.62,1.86), (-.96,.80,1.56), lens=30)
    else: cr.preset_deadpan_breathing(S.cam, f, w, S.f1, (-.83,.40,1.665), (-.90,.945,1.605), push_in_m=.07, lens=33, handheld=.35+1.2*(e["banting"] <= f < e["banting"]+8))
S.run(upd, [A, D], [ks]+P.sandal, cuts=[c0, c, c1, w])
