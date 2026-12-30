"""Sh05 SANTAI DULU: crash zoom; satu telunjuk mendorong kacamata cengdem naik, dagu +4 derajat."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_e03 import *
S = Shot("Sh05"); e = S.ev; A = Asep5(); Char.sample(A, ["Sit_Chair_Idle"]); K = kosan(); sp, kp = Sepeda(BIKE, HD), Kipas(FAN, 20); hpkan(A); A.hp.hide_render = True; [setattr(o, "hide_render", True) for o in A.hp.children]; A.jari.hide_render = False; kil = light('POINT', "Kilau", (-.9,-1.6,2.2), (1.,.80,.55), 0, .08); d0, d1, d2 = e["dorong"]-8, e["dorong"]+2, e["dorong"]+18
def upd(f):
    t = (f-1)/FPS; v = S.lip("asep", f); awal(A, K, None, t, v); up = ramp(f, d1, d2-2); A.angin(t, 1.8); A.look((-.42,-2.2,1.32+.16*up), .92, roll=-4+2*up-2*v); A.tilt("head", -4*up, 0, 0); A.eyes(.52); A.dz(-.028*(1-up)); A.mouth(v)
    H = A.W @ A.P["head"] @ A.L["head"].inverted(); w = ramp(f, d0-6, d1)*(1-ramp(f, d2+8, d2+20)); P0 = H @ V((-.375,-.60,1.520-.028*(1-up))); A.hand("r", P0, H.to_3x3() @ V((.30,.10,.95)), H.to_3x3() @ V((-.75,-.62,.1)), w=w)
    kil.data.energy = 26*math.exp(-((f-d2)/5)**2)
    h = A.at("head", False); T_ = (h.x-.02,h.y-.25,h.z+.32); cr.preset_snap_crash_zoom(S.cam, f, S.f0, S.f0+16, (-.62,-3.0,1.30), (-.40,-2.30,1.36), T_, 34, 50, dutch_deg=-2) if f <= S.f0+16 else cr.apply_camera_frame(S.cam, f, S.f0+16, S.f1, (-.40,-2.30,1.36), (-.34,-2.12,1.33), T_, T_, 50, 56, ease="cubic_in_out", dutch_start_deg=-2, dutch_end_deg=-2, handheld=.6, dof_fstop=2.4, seed=2., impact_frames=[(d2, .35)])
S.run(upd, [A], sp.objs()+kp.objs()+A.aux(), [kil])
