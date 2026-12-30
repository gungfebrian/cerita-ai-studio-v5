"""Sh08 REKENING BEKU: amplop merah diserahkan ke tangan Om Aris -> surat penagihan atas namanya -> wajah pucat."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p03 import *
S = Shot("Sh08"); e = S.ev; c, c1, c2 = e["rekening"], e["tagihan"], e["sah"]; A = aris(False); K1 = tamu("Kurir", (.52,.10,.07)); Char.sample(A, ["Sit_Chair_Idle", "Idle_A"]); K = kantor_pagi(); AM = amplop_merah(); SR = empty("Surat"); box("Sr1", (.30,.42,.003), (0,0,0), mat("KertasTerang", (.93,.92,.88), .75), SR, bev=0); card("Sr2", .298, .417, (0,0,.002), tx("Surat", "surat.png", .75), SR); cup((-.62,2.40,.74))
def upd(f):
    t = (f-S.f0)/FPS; g = ramp(f, S.f0+6, S.f0+26); op = f >= c1; sh = (f >= c2)*(.006*math.sin(f*2.3)); k = ramp(f, e["beku"]-4, e["beku"]+4); am = V((.66,2.92,1.20)).lerp(V((.16,2.62,1.08)), g)
    K1.set(1.36,3.02 if not c1 <= f < c2 else 30,-74); K1.clip("Idle_A", t/1.6); K1.look((.2,2.9,1.5), .9); K1.eyes(.8); K1.hand("r", am+V((.20,.02,.0)), (-.98,-.1,.05), (0,-.2,1), w=1-ramp(f, S.f0+30, S.f0+46))
    A.seat(.16,3.36,0); A.clip("Sit_Chair_Idle", t/3.9); A.tilt("spine", 5+4*op); A.eyes(.70 if f < c else .74+.26*max(k, float(op))); A.look(V((1.3,2.9,1.6)).lerp(V((.12,2.55,1.0)), ramp(f, S.f0+14, S.f0+28)) if f < c2 else (.02,1.9,1.42), .92, pmax=24, roll=-3*(f >= c2)); 
    p = am if not op else V((.08,2.47+sh,1.06)); AM.location = p if not op else (0,0,-3); AM.rotation_euler = (R(58),0,R(6)); SR.location = p if op else (0,0,-3); SR.rotation_euler = (R(50),0,R(118+60*sh)) if op else (0,0,0)
    A.hand("l", p+V((.17,.05,-.02)), (-.5,-.85,.15), (.5,.2,.8), w=g); A.hand("r", p+V((-.17,.05,-.02)), (.5,-.85,.15), (-.5,.2,.8), w=max(.0, ramp(f, S.f0+22, S.f0+40)))
    if f < c: cr.preset_parallax_truck(S.cam, f, S.f0, c, (-.70,1.45,1.62), (.22,.05,-.02), (.42,2.95,1.30), lens=27, handheld=.6)
    elif not op: cr.preset_snap_crash_zoom(S.cam, f, e["beku"]-4, e["beku"]+14, (-.36,1.66,1.56), (-.14,2.02,1.54), (.14,3.00,1.46), 28, 33, dutch_deg=-4, impact_frames=[(e["beku"], .5)])
    elif f < c2: cr.preset_deadpan_breathing(S.cam, f, c1, c2, (1.05,2.72,1.72), (.08,2.48,1.06), push_in_m=.24, lens=31, handheld=.6)
    else: cr.preset_snap_crash_zoom(S.cam, f, e["aris"]-2, e["aris"]+18, (-.42,1.70,1.40), (-.10,2.16,1.52), (.14,3.02,1.52), 28, 34, dutch_deg=-5, impact_frames=[(e["aris"]+4, .9)])
S.run(upd, [A, K1], [AM, SR, K.debu], cuts=[c, c1, c2])
