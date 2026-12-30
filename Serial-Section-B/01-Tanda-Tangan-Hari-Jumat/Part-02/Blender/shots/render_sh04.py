"""Sh04 DUA MAP: kantor notaris; Map Biru tipis & Map Merah Bata tebal (Chekhov #5) -> pasal -> rumah & mobil."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p02 import *
S = Shot("Sh04"); e = S.ev; D, N = damar(), notaris_orang(); Char.sample(D, ["Sit_Chair_Idle"]); K = notaris(); c0, c, c1 = e["jebakan"]-10, e["buka"], e["rumah"]; P = folder("Pasal", "pasal", (0,0,-3), cover=(.42,.085,.045), n=8); bay = card("BayangUtang", .9, .5, (0,0,-3), mat("Bayang", (0,0,0)))
def upd(f):
    t = (f-S.f0)/FPS; u = ramp(f, e["draf"], e["draf"]+26); D.seat(0,-.80,180,0 if f < c0 else -30); D.clip("Sit_Chair_Idle", t/3.8); D.tilt("spine", 6); D.look((.05,.6,1.45) if f < e["draf"]-8 else (.10,-.05,.80), .85, pmax=20); D.eyes(.78)
    g = V((.24,-.42,.86)).lerp(V((.20,-.30,.86)), u); K.merah.location = (.22,-.10-.10*(1-u),.742); D.hand("r", (.24,-.40+.08*u,.835), (-.1,1,-.12)); D.hand("l", (-.26,-.38,.80), (.2,1,-.1))
    N.seat(.40,.92,0); N.clip("Sit_Chair_Idle", .4+t/3.6); N.tilt("spine", 6); N.look((0,-.7,1.5), .9); N.hand("r", (.12,.42,.80), (.2,-1,-.1)); N.hand("l", (.62,.42,.80), (-.2,-1,-.1)); op = f >= c; P.location = (.18,-.10,.742) if op else (0,0,-3); K.merah.location.z = .742 if not op else -3
    if f < c0: cr.preset_parallax_truck(S.cam, f, S.f0, c0, (-.95,1.75,1.86), (.26,-.05,-.04), (.02,-.50,1.22), lens=28, handheld=.6)
    elif not op: cr.preset_deadpan_breathing(S.cam, f, c0, c, (.0,-.86,1.72), (0,.04,.76), push_in_m=.20, lens=31, handheld=.5)
    elif f < c1: cr.preset_deadpan_breathing(S.cam, f, c, c1, (.12,-.66,1.40), (.18,-.03,.75), push_in_m=.20, lens=34, handheld=.5)
    else: cr.preset_parallax_truck(S.cam, f, c1, S.f1, (.10,-.80,1.00), (.10,.05,.02), (.56,.02,.80), lens=38, handheld=.6)
S.run(upd, [D, N], [K.merah, P]+list(P.children)+list(K.merah.children), cuts=[c0, c, c1])
