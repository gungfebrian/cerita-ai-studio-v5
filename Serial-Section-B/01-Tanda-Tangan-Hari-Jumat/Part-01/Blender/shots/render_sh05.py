"""Sh05 SUARA DI DEPAN: mengintip lewat celah kaca; Aris bicara, sosok kedua hanya siluet di kaca buram."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sb01_set import *
S = Shot("Sh05"); e = S.ev; A, G = aris(), bagas(); Char.sample(A, ["Idle_A", "Idle_B", "Interact"]); K = build(); mode(K, "gelap"); K.desklamp.location.z = -9; K.fgrack.location = (-.33,-.86,0); K.L["siluet"].location = (2.15,3.3,1.75); K.L["siluet"].data.energy = 130; ka = light('AREA', "SorotAris", (.45,.35,2.35), AMBER, 13, .5, (-.35,1.4,1.6)); m = folder("Sita", "sita", (-.30,2.12,.74), cover=(.05,.06,.09), rz=0); a0, b0 = S.ln["L08"][0], S.ln["L09"][0]
def upd(f):
    t = (f-S.f0)/FPS; rainfall(K, f); v = S.lip("aris", f); x = ramp(f, a0+22, a0+34)-ramp(f, a0+44, a0+58); g = ramp(f, b0+4, b0+18)-ramp(f, b0+50, b0+66)
    A.set(-.60,1.40,58); A.clip("Idle_B", t/2.9, ("Idle_A", t/1.6), .5); A.tilt("spine", 3+2*v); A.tilt("chest", 0, 0, 5*math.sin(t*1.3)); A.look((.55,.75,1.62-.25*x), .9, roll=3*math.sin(t*1.7)); A.hand("l", V((-.30,1.52,1.0)).lerp(V((-.32,1.93,.84)), x), (.7,.5,-.1), w=max(x, .0)); A.hand("r", (-.12,1.06,1.10+.05*math.sin(f*.42)), (.75,-.35,.35), (-.2,.3,1), w=.9*g); A.eyes(.62-.08*g); A.mouth(v)
    G.set(.92,.86,-100); G.clip("Idle_A", .3+t/1.45); G.look((-.4,1.2,1.6), .7); G.mouth(0)
    cr.preset_parallax_truck(S.cam, f, S.f0, S.f1, (.24,-1.80,1.52), (-.16,.10,0), (.10,.4,1.50), lens=30)
S.run(upd, [A, G], K.rain+[K.debu])
