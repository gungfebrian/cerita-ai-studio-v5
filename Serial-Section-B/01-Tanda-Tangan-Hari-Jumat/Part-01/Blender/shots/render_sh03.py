"""Sh03 SELISIH SOLAR: dari luar jendela hujan -> balik bahu Damar ke layar e-Faktur."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sb01_set import *
S = Shot("Sh03"); e = S.ev; D = damar(); Char.sample(D, ["Sit_Chair_Idle"]); K = build(); mode(K, "arsip"); laptop(K); c = e["potongOTS"]; bl = (S.ln["L05"][0]+S.ln["L05"][1])//2; paper("Slip", "slip", .30, .19, (-.47,-1.62,.746), 8); cup((-.52,-1.38,.74))
def upd(f):
    t = (f-S.f0)/FPS; rainfall(K, f); D.seat(.10,-2.18,180); D.clip("Sit_Chair_Idle", t/3.6); u = ramp(f, e["server"]-10, e["server"]+14); D.tilt("spine", 6+5*u); D.look((.02,-1.42,1.02), .8, pmax=22); k = f*.9
    D.hand("l", (-.15+.02*math.sin(k*.31),-1.60,.825+.012*max(0, math.sin(k))), (.15,1,-.15)); D.hand("r", (.15+.02*math.sin(k*.27),-1.60,.825+.012*max(0, math.sin(k+2))), (-.15,1,-.15)); D.eyes(.05 if bl <= f < bl+3 else .80); D.mouth(0)
    if f < c: cr.preset_parallax_truck(S.cam, f, S.f0, c, (-5.5,-3.0,1.15), (0,.40,.03), (-1.0,-1.90,1.32), lens=33, handheld=.6)
    else: cr.preset_ots_reverse(S.cam, f, c, S.f1, (-1.02,-2.68,1.70), (.0,-1.42,1.07), lens=36, dutch_deg=0)
S.run(upd, [D], K.rain+[K.debu2], cuts=[c])
