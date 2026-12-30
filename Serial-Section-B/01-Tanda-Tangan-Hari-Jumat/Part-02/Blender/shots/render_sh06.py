"""Sh06 DIPECAT SEPIHAK: Pak Hendra mengemasi kunci; menoleh kiri-kanan; mengadu ke Damar; hening."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p02 import *
S = Shot("Sh06"); e = S.ev; D, N = damar(), hendra(); Char.sample(D, ["Idle_A", "Idle_B"]); K = bengkel(); c, c1, vk = e["pecat"], e["padahal"], e["vak1"]; Q = kunci("KunciInggris", (0,0,0), L=.24); N.attach("hand.r", Q, (-.94,-.03,1.02), (R(90),0,0)); mt = light('AREA', "MataH", (.7,-1.0,2.2), kelvin(5200), 24, .7, (-.3,.3,1.6))
def upd(f):
    t = (f-S.f0)/FPS; [fall(o, f) for o in K.hujan]; v = S.lip("hendra", f); w = f < c; k = max(0, math.sin((f-S.f0)*.11)); tl = ramp(f, c-34, c-20); ln = ramp(f, vk-4, vk+4)
    if w: N.set(-.36,.42,150-0*tl); N.clip("Idle_A", t/1.6); N.tilt("spine", 9); N.look((.0,.95,.95) if f < c-34 else (1.6*math.cos((f-c+34)*.16),-1.4,1.6), .85, pmax=22); N.hand("r", (-.10,.86,1.06+.16*k), (.4,1,-.25)); N.hand("l", (.06,.86,1.00), (-.3,1,-.2)); N.eyes(.62)
    else: N.set(-.34,.35,40); N.clip("Idle_A", t/1.6, ("Idle_B", t/3.), .35); N.tilt("spine", 6+4*v); N.tilt("chest", 0, 0, 4*math.sin(t*1.5)); N.look(V((.80,-.80,1.62)).lerp(V((.1,-1.2,1.0)), ln), .92, roll=3*math.sin(t*1.2)); N.hand("r", (-.60,-.02,1.16+.06*math.sin(t*2.1)), (.35,-.9,.35), (-.5,0,1)); N.hand("l", (-.02,-.02,1.05), (-.3,-.9,.1), w=.6); N.eyes(.66 if f < vk else .40)
    N.mouth(v); D.set(*((-1.02,-.62,140) if w else (.20,-1.00,172))); D.clip("Idle_A", .3+t/1.9); D.look((-.30,.40,1.62), .92); D.eyes(.82)
    if w: cr.preset_epic_low_angle(S.cam, f, S.f0, c, (1.72,-.62,.98), (1.50,-.50,1.02), (-.22,.36,1.22), (-.22,.36,1.27), lens=25, dutch_deg=-3)
    elif f < c1: cr.preset_ots_reverse(S.cam, f, c, c1, (1.50,-.60,1.66), (-.42,.20,1.42), lens=28)
    else: cr.preset_deadpan_breathing(S.cam, f, c1, S.f1, (1.28,-.44,1.58), (-.40,.26,1.50), push_in_m=.24, lens=31, handheld=.7)
S.run(upd, [D, N], K.hujan, cuts=[c, c1])
