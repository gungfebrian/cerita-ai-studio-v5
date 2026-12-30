"""Sh08 DEMAM 39,4: kembali ke dipan, plester demam terlihat; frame terakhir = frame 0 Sh01 (waktu & kamera fungsi yang sama)."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_e03 import *
S = Shot("Sh08"); e = S.ev; NF = S.tl["total_frames"]; F1 = next(q["end_frame"] for q in S.tl["shots"] if q["id"] == "Sh01"); A = Asep5(); Char.sample(A, ["Sit_Chair_Idle"]); K = kosan(); TT = TelpTanah(TLP); sp, kp = Sepeda(BIKE, HD), Kipas(FAN, 20); hpkan(A); A.fever(True); kc0, kc1 = S.f0+4, S.f0+20; b0 = e["plester"]; b1 = e["dering2"]-8
def upd(f):
    g = f-NF; t = (g-1)/FPS; awal(A, K, TT, t, 0); tangan_hp(A, t); w = 1-ramp(f, kc1, kc1+14); dn = ramp(f, kc0, kc1); A.dz(-.028*dn)
    if w > 0: H = A.W @ A.P["head"] @ A.L["head"].inverted(); A.hand("r", H @ V((-.375,-.60,1.520-.028*dn)), H.to_3x3() @ V((.30,.10,.95)), H.to_3x3() @ V((-.75,-.62,.1)), w=w)
    bk = ramp(f, b0, b0+10)*(1-ramp(f, b1, b1+14)); A.angin(t, 1+1.5*bk, bk); r = ramp(f, e["dering2"], e["dering2"]+8); TT.pose(.06*r, t, .3, yaw=-28, lift=0.); diam(sp, kp, f, t); cr.preset_parallax_truck(S.cam, g, 1, F1, **CAM1)
S.run(upd, [A], TT.objs()+sp.objs()+kp.objs()+A.aux())
