"""Sh06 MENYALA ABANGKU: bass drop. Asep jalan slow-motion .65x, tangan kiri di saku; tepuk stang -> awan sungkem lenyap; sentil telepon -> tanah kering."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_e03 import *
S = Shot("Sh06"); e = S.ev; c = e["jalan2"]; A = Asep5(hp=False); Char.sample(A, ["Walking_A","Idle_A"]); K = kosan(); aura(K); sp, kp = Sepeda(BIKE, HD), Kipas(FAN, 20); TT = TelpTanah(TLP); A.dz(0); JL = [V((2.95,1.15,0)),V((1.98,.34,0)),V((1.25,-.12,0)),V((.78,-.42,0))]; n1 = 1/len(CLIPS["Walking_A"]); PK, TD = e["tepuk"], e["tendang"]+3
kering = cyl("AspalKering", 1.0, .004, (TLP[0],TLP[1],.0005), pbr("AspalKering", "asphalt_02", 1/2.0, tint=(1.05,.98,.88), rough_mul=.55), v=64); cc = tor("CincinKering", 1.0, .010, (TLP[0],TLP[1],.006), mat("CincinEmas", (1.,.66,.20), .4, em=14.)); kering.scale = (.001,.001,1)
L = [(JL[i+1]-JL[i]).length for i in range(3)]; TOT = sum(L)
def posisi(s):
    for i, l in enumerate(L):
        if s <= l or i == 2: return JL[i].lerp(JL[i+1], min(1, s/l))
        s -= l
def upd(f):
    t = (f-1)/FPS; v = S.lip("asep", f); u = min(1, (f-S.f0)/(TD-6-S.f0)); s = TOT*(.94*u+.06*smooth(u)); p = posisi(s); q = posisi(min(TOT, s+.35)); p0 = posisi(max(0, s-.25)); dr = (q-p0); deg = math.degrees(math.atan2(dr.x, -dr.y)); st = ramp(f, TD-14, TD-4); A.set(p.x, p.y, deg+18*ramp(f, c, c+30)); A.clip("Walking_A", (f-S.f0)*n1*.65*24/30, ("Idle_A", t/2), st)
    A.tilt("chest", -7, 3.5*math.sin(t*3.0), 0); A.tilt("head", 2, 0, 0); cm = S.cam.location; A.look((p.x-1.3,p.y-1.9,1.35), .7, roll=-5-2.5*v+2*math.sin(t*1.5)); A.eyes(.50); A.mouth(v); A.angin(t, 2.2); A.hand("l", A.W @ V((.30,-.10,.60)), (-.2,-.35,-.9), (.9,-.3,.1), w=.96)
    hb = sp.p+V((math.cos(R(HD))*.40,math.sin(R(HD))*.40-.02,1.02)); w = ramp(f, PK-9, PK)*(1-ramp(f, PK+8, PK+18)); A.hand("r", hb+V((0,0,.10*(1-ramp(f, PK-4, PK)))), (-.3,.9,-.1), (0,0,1), w=.95*w)
    k = math.exp(-((f-TD)/5.5)**2); k2 = ramp(f, TD-9, TD-4)*(1-ramp(f, TD+4, TD+14))
    if k2 > 0: A.dirb("upperleg.r", V((-.05,-.15,-1)).lerp(V((-.02,-.95,-.50)), k)); A.dirb("lowerleg.r", V((0,.35,-1)).lerp(V((0,-.95,-.30)), k)); A.dirb("foot.r", V((0,-1,-.1)).lerp(V((0,-.75,.65)), k))
    sk = ramp(f, PK+6, PK+15); aw = 1-ramp(f, PK+22, PK+31); sp.pose(f, t, 1-ramp(f, PK, PK+8), sarung=True, awan=aw, sungkem=sk, hujan=f < PK+8); kp.pose(t)
    m = ramp(f, TD+2, TD+16); TT.pose(1-m, t, .5*(f < TD), yaw=-28+240*m, nod=-26*math.sin(min(1, max(0, (f-TD)/9))*math.pi)); r = max(.001, 3.4*cr.eval_ease((f-TD-3)/26, "cubic_out")); kering.scale = (r,r,1); cc.scale = (r,r,1); cc.hide_render = not (TD+3 < f < TD+22)
    if f < c: a = ramp(f, S.f0, c); cr.apply_camera_frame(S.cam, f, S.f0, c, (1.15,-1.75,.46), (-.05,-1.55,.50), (p.x,p.y,1.06), (p.x,p.y,1.10), 27, 29, ease="linear", dutch_start_deg=-3.5, dutch_end_deg=-4.5, handheld=.8, impact_frames=[(S.f0+2, .85)], dof_fstop=3.2, seed=5.)
    else: cr.apply_camera_frame(S.cam, f, c, S.f1, (-.75,-2.00,.60), (-.25,-2.20,.66), (.72,-.30,.98), (.62,-.45,.98), 28, 30, ease="cubic_in_out", dutch_start_deg=4, dutch_end_deg=2, handheld=.8, impact_frames=[(TD, .55)], dof_fstop=3.2, seed=5.)
S.run(upd, [A], TT.objs()+sp.objs()+kp.objs()+A.aux()+[kering, cc], cuts=[c])
