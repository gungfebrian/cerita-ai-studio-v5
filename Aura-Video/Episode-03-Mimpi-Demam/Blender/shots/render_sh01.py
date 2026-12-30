"""Sh01 JAM 15.04: tanah menelpon. Frame 1 = lanjutan frame terakhir Sh08 (loop)."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_e03 import *
S = Shot("Sh01"); e = S.ev; A = Asep5(); Char.sample(A, ["Sit_Chair_Idle"]); K = kosan(); TT = TelpTanah(TLP); sp, kp = Sepeda(BIKE, HD), Kipas(FAN, 20); hpkan(A); A.fever(True); l1 = S.ln["L01"]
def upd(f):
    t = (f-1)/FPS; v = S.lip("asep", f); u = .06+.94*cr.eval_ease((f-3)/13, "back_out") if f > 3 else .06; j = ramp(f, e["telp"]-12, e["telp"]+2); ring = 1-ramp(f, e["telp"]-4, e["telp"])
    lk = ramp(f, 6, 16); awal(A, K, TT, t, v); A.look(tuple(V((-1.15,-2.1,.95)).lerp(V((TLP[0],TLP[1],.55)), .85*lk)), .55+.30*lk, roll=-5-3*lk-2.5*v); tangan_hp(A, t, j, (TLP[0]-.20,TLP[1]+.10,.86)); TT.pose(u, t, ring if f > 3 else .3, yaw=-28, nod=3*math.sin(t*9)*j, lift=.012*ring*math.sin(t*40)); diam(sp, kp, f, t)
    cr.preset_parallax_truck(S.cam, f, 1, S.f1, **CAM1)
S.run(upd, [A], TT.objs()+sp.objs()+kp.objs()+A.aux())
