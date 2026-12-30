"""Sh02 HUJAN PILIH KASIH: Dedi panik, whip pan ke sepeda yang kehujanan sendiri; lalu makro standar yang belum makan nasi."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_e03 import *
S = Shot("Sh02"); e = S.ev; c = e["standar"]; D = dedi(); Char.sample(D, ["Running_A","Idle_B","Interact"]); K = kosan(); sp, kp = Sepeda(BIKE, HD), Kipas(FAN, 20); TT = TelpTanah(TLP); M = ember(); D.attach("hand.l", M, (.99,0,.93))
def upd(f):
    t = (f-1)/FPS; v = S.lip("dedi", f); r = 1-ramp(f, S.f0+10, S.f0+20); u = cr.eval_ease((f-S.f0)/18, "cubic_out"); D.set(-.55+1.10*u, .05+.60*u, 118*r-6*(1-r)); D.clip("Idle_B", t/1.4, ("Running_A", t/.58), r); D.tilt("chest", 4+3*math.sin(t*8)*(1-r), 0, 0); D.look((-.85,-1.95,1.2) if f < e["sepeda"]+20 or f > e["kerok"] else tuple(sp.p+V((0,0,1.2))), .85, roll=6*math.sin(t*6)*(1-r)); D.eyes(1.); D.mouth(v if f < c else 0)
    g = ramp(f, e["sepeda"]-4, e["sepeda"]+6); D.hand("r", V((1.02,.48,1.12))+V((0,0,.05))*math.sin(t*13), (.9,.35,.1), (0,0,1), w=.95*g); sp.pose(f, t, 1.); kp.pose(t); TT.pose(1, t, .5, yaw=-28)
    if f < c: cr.preset_whip_pan(S.cam, f, S.f0+2, S.f0+20, (-.80,-2.45,1.24), (.30,-.55,.62), (.98,.80,1.02), lens=31) if f < S.f0+21 else cr.preset_deadpan_breathing(S.cam, f, S.f0+20, c, (-.80,-2.45,1.24), (.98,.80,1.02), push_in_m=.30, lens=31, handheld=.9)
    else: cr.preset_deadpan_breathing(S.cam, f, c, S.f1, (.62,-.72,.62), (1.40,.92,.72), push_in_m=.34, lens=30, handheld=.6)
S.run(upd, [D], TT.objs()+sp.objs()+kp.objs(), cuts=[c])
