"""Sh02 TINTA ITU KERING: Aris tanda tangan -> crash zoom mata Damar -> PAUSE + REW (pos-proses membalik frame shot ini)."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sb01_set import *
S = Shot("Sh02"); e = S.ev; D, A = damar(), aris(); Char.sample(D, ["Sit_Chair_Idle"]); K = build(); mode(K, "office"); M = folder("Akta", "akta1", (.04,2.52,.74), rz=180); M2 = folder("Akta2", "akta2", (.04,2.52,.74), rz=180); P = pen(); A.attach("hand.r", P, (-1.0,-.035,.995), (R(10),R(28),0)); c = e["potongDamar"]
light('AREA', "IsiBarat", (-2.0,2.3,1.9), kelvin(5200), 22, 1.2, (0,2.4,1.4)); kl = light('AREA', "KilauMata", (.7,3.0,2.2), AMBER, 16, .5, (-.24,1.9,1.7))
def upd(f):
    t = (f-S.f0)/FPS; rainfall(K, f); M.location = M2.location = (.04,2.52,.74); w = f < c; M.hide_render = not w; M2.hide_render = w
    for o, h in ((M, not w), (M2, w)): 
        for x in o.children: x.hide_render = h
    sg = max(0, min(1, (f-S.f0-4)/34)); sx, sy = -.06+.13*sg-.05, 2.63+.018*math.sin(f*1.15)
    A.seat(.16,3.36,0); A.clip("Sit_Chair_Idle", t/3.9); A.tilt("spine", 10); A.look((-.24,1.95,1.7) if f > S.f0+40 else (0,2.5,.9), .85, pmax=24, roll=3); A.hand("r", (-sx-.02, sy+.10, .86+.008*math.sin(f*1.9)), (.10,-1,-.30)); A.hand("l", (.40,2.78,.815), (-.3,-1,-.1)); A.eyes(.66); A.mouth(0)
    u = ramp(f, c+10, c+70); D.seat(-.24,1.34,180); D.clip("Sit_Chair_Idle", .3+t/3.6); D.tilt("spine", 6); D.look((.45,2.9,1.62), .95); D.hand("l", (-.42,2.02,.815), (.3,1,-.1)); D.hand("r", (.0,2.02,.815), (-.3,1,-.1)); D.eyes(.72-.14*u);
    if w: cr.preset_snap_crash_zoom(S.cam, f, S.f0, c+30, (-1.45,1.62,1.66), (-1.20,1.80,1.62), (.02,2.84,1.24), 26, 29, dutch_deg=1.5)
    else: cr.preset_snap_crash_zoom(S.cam, f, c, c+34, (1.05,3.00,1.60), (.72,2.72,1.66), (-.18,1.80,1.68), 26, 36, dutch_deg=-3, impact_frames=[(c+3, .35)])
def post(d): subprocess.check_call([str(ROOT/"01R-Empat-Menit/Audio/.venv-voxcpm/bin/python"), str(HERE/"post_fx.py"), "vhs", str(d), *map(str, (S.f0, e["jeda"], e["rew"], S.f1))])
S.run(upd, [D, A], [M, M2]+list(M.children)+list(M2.children)+K.rain+[K.debu], cuts=[c], last3d=e["jeda"], post=post)
