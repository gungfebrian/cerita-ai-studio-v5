"""Sh06 ORANG KEDUA: Bagas melangkah ke cahaya (crash zoom) -> mata Damar di celah kaca -> Bagas bicara."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sb01_set import *
S = Shot("Sh06"); e = S.ev; D, A, G = damar(), aris(), bagas(); Char.sample(D, ["Idle_A", "Idle_B", "Walking_A"]); K = build(); mode(K, "gelap"); c1, c2, im, w0 = e["potongMata"], e["potongBagas"], e["terang"], e["langkah"]
gl = cup((0,0,0), "Gelas"); G.attach("hand.r", gl, (-.93,-.02,.90), (0,0,0)); ce = light('AREA', "CelahAmber", (-.05,1.3,1.9), AMBER, 0, .35, (-.16,-.4,1.62), specular_factor=0); rv = light('AREA', "SorotBagas", (.15,.75,2.5), AMBER, 0, .5, (.95,1.55,1.6)); cy = light('AREA', "RimSian", (-.9,-1.3,1.5), CYAN, 9, .6, (-.13,-.5,1.6))
def upd(f):
    t = (f-S.f0)/FPS; rainfall(K, f); u = ramp(f, w0, im+4); wk = ramp(f, w0-4, w0+4)*(1-ramp(f, im-2, im+6)); v = S.lip("bagas", f)
    G.set(1.72-.74*u, 1.42+.16*u, -88+40*u-(22*ramp(f, c2-1, c2))); G.clip("Idle_A", t/1.45, ("Walking_A", t/1.05), wk); G.tilt("spine", 2+2*v); G.look((-.05,.4,1.62) if f < c1 else (-.1,.9,1.66), .75, roll=-3+2*math.sin(t*1.9)); G.hand("r", (G.at("chest").x-.30, G.at("chest").y-.34, 1.02+.03*math.sin(f*.3)*v), (-.75,-.55,.15), (-.2,-.1,1), w=ramp(f, im, im+18)*.0); G.mouth(v); rv.data.energy = 15*ramp(f, im-8, im+1)*(f < c1)+13*(f >= c2)
    A.set(.10 if f < c2 else -.14,1.98 if f < c2 else 1.90,60 if f < c2 else 95); A.clip("Idle_A", .5+t/1.5); A.look((1.0,1.6,1.6), .9); A.eyes(.7); A.mouth(0)
    s = ramp(f, c1+2, c1+6); z = ramp(f, c1+22, c1+34); D.set(-.16,-.78,180); D.clip("Idle_A", t/1.5); D.tilt("spine", 5); D.look((-.10,2.0,1.60), .95); D.eyes(.72+.28*s-.38*z); D.mouth(0); ce.data.energy = 11*(c1 <= f < c2)
    if f < c1: cr.preset_snap_crash_zoom(S.cam, f, im-3, im+22, (-.62,.42,1.60), (-.10,.78,1.62), (.70,1.22,1.50), 28, 31, dutch_deg=-4.5, impact_frames=[(im, .7)])
    elif f < c2: cr.preset_deadpan_breathing(S.cam, f, c1, c2, (-.16,1.00,1.60), (-.16,-.32,1.62), push_in_m=.16, lens=34, handheld=.6)
    else: cr.preset_ots_reverse(S.cam, f, c2, S.f1, (-.25,.38,1.62), (.66,1.26,1.50), lens=30)
S.run(upd, [D, A, G], K.rain+[K.debu], [ce, rv], cuts=[c1, c2])
