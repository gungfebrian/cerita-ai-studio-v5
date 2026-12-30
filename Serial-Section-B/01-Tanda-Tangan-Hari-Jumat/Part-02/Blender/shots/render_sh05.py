"""Sh05 PASAL 18 CV: Damar menyiapkan dua akta; tangan di Map Biru, lalu mendorong Map Merah ke lensa."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p02 import *
S = Shot("Sh05"); e = S.ev; D = damar(True); Char.sample(D, ["Sit_Chair_Idle"]); K = notaris(); a, c, m = e["biru"], e["tapi"], e["merah"]; light('AREA', "MataD5", (.8,.6,2.2), DAY, 14, .6, (0,-.8,1.6))
def upd(f):
    t = (f-S.f0)/FPS; v = S.lip("damar", f); b = ramp(f, a-4, a+8)*(1-ramp(f, m-14, m-2)); r = ramp(f, m-4, m+6); d = ramp(f, m+6, m+20); K.merah.location = (.22-.10*d,-.10+.17*d,.742); K.merah.rotation_euler = (0,0,R(177)); K.biru.rotation_euler = (0,0,R(183)); K.biru.location = (-.22,-.10,.742)
    D.seat(0,-.80,180); D.clip("Sit_Chair_Idle", t/3.8); D.tilt("spine", 6+7*max(b*.5, d)); D.look(V((.15,.9,1.60)).lerp(V((-.1,.1,1.1)), .45*b), .92, pmax=20, roll=-2); D.eyes(.05 if S.f0+20 <= f < S.f0+23 else .76-.14*d); D.mouth(v)
    D.hand("l", V((-.30,-.38,.80)).lerp(V((-.24,-.27,.80)), b), (.1,1,-.12)); D.hand("r", V((.28,-.38,.80)).lerp(V((.22-.10*d,-.30+.17*d,.845)), r), (-.05,1,-.12))
    if f < a: cr.preset_deadpan_breathing(S.cam, f, S.f0, a, (.52,.62,1.60), (-.02,-.80,1.52), push_in_m=.16, lens=32, handheld=.6)
    elif f < c: cr.preset_parallax_truck(S.cam, f, a, c, (-.30,.98,1.66), (.10,-.06,-.02), (-.04,-.48,1.14), lens=28, handheld=.6)
    else: cr.preset_snap_crash_zoom(S.cam, f, m+2, m+26, (.34,1.12,1.52), (.18,.78,1.36), (.05,-.44,1.18), 28, 32, dutch_deg=-2, impact_frames=[(m+18, .3)])
S.run(upd, [D], [K.merah, K.biru], cuts=[a, c])
