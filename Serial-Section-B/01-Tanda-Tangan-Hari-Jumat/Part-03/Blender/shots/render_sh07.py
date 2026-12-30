"""Sh07 SABTU PAGI: Om Aris menikmati kursi almarhum -> whip pan ke pintu: kurir & staf penagih."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p03 import *
S = Shot("Sh07"); e = S.ev; c = e["tapi"]; A = aris(False); K1 = tamu("Kurir", (.52,.10,.07)); K2 = tamu("Legal", (.62,.66,.70), kepala=(.05,.045,.04), tint=(.86,.74,.64)); Char.sample(A, ["Sit_Chair_Idle", "Idle_A", "Walking_A"]); K = kantor_pagi(); C = cup((0,0,0), "KopiAris"); A.attach("hand.r", C, (-.945,-.02,.985), (0,0,0)); AM = amplop_merah(); K1.attach("hand.r", AM, (-.98,-.05,1.02), (R(90),0,R(0)))
light('AREA', "PintuTerang", (1.72,3.95,1.9), kelvin(6000), 26, .8, (1.4,3.0,1.4))
def upd(f):
    t = (f-S.f0)/FPS; tw = .5+.5*math.sin(t*2.6); k = 1-ramp(f, c-2, c+34); wk = 1 if k > .04 else 0
    A.seat(.16,3.40,0); A.clip("Sit_Chair_Idle", t/3.9); A.tilt("spine", -7+2.0*math.sin(t*7)*(f < c-10)); r_ = ramp(f, c-4, c+6); A.look(V((-.5,1.6,1.85)).lerp(V((1.7,3.0,1.6)), r_), .92, roll=5*(1-r_)); A.hand("r", V((-.26,2.90,1.05)).lerp(V((-.20,2.86,1.22)), tw*(1-r_)), (.45,-.9,.15), (-.2,.1,1)); A.hand("l", (.52,2.96,.86), (-.1,-1,0)); A.eyes(.62+.3*r_)
    K1.set(1.42-.02*k,3.02+.85*k,-72+30*k); K1.clip("Idle_A", t/1.6, ("Walking_A", t/1.05), wk); K1.look((.2,2.9,1.55), .9); K1.hand("r", (.92,2.92,1.18), (-.95,-.1,.15), (0,-.3,1), w=ramp(f, c+18, c+34)); K1.eyes(.80); K2.set(2.02,2.62+1.2*k,-80+20*k); K2.clip("Idle_A", .4+t/1.6, ("Walking_A", .5+t/1.05), wk); K2.look((.2,2.9,1.55), .9); K2.eyes(.78)
    if f < c: cr.preset_parallax_truck(S.cam, f, S.f0, c, (-1.05,1.55,1.40), (.26,.06,.03), (.10,3.02,1.36), lens=27, handheld=.6)
    else: cr.preset_whip_pan(S.cam, f, c, c+16, (-.62,1.62,1.62), (.10,3.02,1.40), (1.32,3.02,1.42), lens=27)
S.run(upd, [A, K1, K2], [K.debu], cuts=[])
