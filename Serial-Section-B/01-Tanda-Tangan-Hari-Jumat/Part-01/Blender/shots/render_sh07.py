"""Sh07 SATU DORONGAN: tangan di gagang (hening) -> lepas -> lirikan ke printer 3 lembar + akta."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sb01_set import *
S = Shot("Sh07"); e = S.ev; D, A, G = damar(), aris(), bagas(); Char.sample(D, ["Idle_A", "Interact"]); K = build(); mode(K, "gelap"); M = folder("Akta", "akta0", (.10,2.32,.74), rz=0); r0, c = e["lepas"], e["potongMeja"]
cy = light('AREA', "RimSian", (-.7,-1.2,1.3), CYAN, 16, .5, (.6,-.4,1.3)); ce = light('AREA', "TepiAmber", (1.25,-.22,2.1), AMBER, 9, .4, (.45,-.55,1.35), specular_factor=.12)
def upd(f):
    t = (f-S.f0)/FPS; rainfall(K, f); h = 1-ramp(f, r0, r0+30); g = 1+.0025*math.sin(f*2.3)*ramp(f, S.f0+20, S.ln["L13"][1])*(h > .99)
    D.set(.36,-.74,180-8); D.clip("Idle_A", t/2.1); D.tilt("spine", 5+3*h); D.look((.4,2.3,1.3), .9); p = V((.80,-.135,1.045)).lerp(V((.70,-.62,.78)), 1-h); D.hand("r", p*g, V((.42,.95,-.12)).lerp(V((.1,.4,-1)), 1-h), V((0,-.1,1)).lerp(V((.6,.6,.3)), 1-h), w=max(.0, h)); D.eyes(.60); D.mouth(0)
    K.handle.rotation_euler = (0,R(6*h*ramp(f, S.f0+10, S.f0+50)),0); A.set(-.62 if f < c else -1.35,1.62,70); A.clip("Idle_A", t/1.5); A.look((1.3,1.7,1.5), .9); A.eyes(.7); A.mouth(0); G.set(1.42,1.72,-80); G.clip("Idle_A", .4+t/1.4); G.look((-.6,1.6,1.6), .9); G.mouth(0)
    if f < c: cr.preset_deadpan_breathing(S.cam, f, S.f0, c, (1.62,-.98,1.34), (.60,-.16,1.16), push_in_m=.12, lens=26, handheld=.55)
    else: cr.preset_snap_crash_zoom(S.cam, f, c, c+26, (-.13,-.42,1.46), (-.13,-.14,1.42), (.36,2.36,.98), 36, 50, dutch_deg=0)
S.run(upd, [D, A, G], K.rain+[K.debu, K.handle], cuts=[c])
