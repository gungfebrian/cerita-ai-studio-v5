"""Sh07 MALAM BAPAK WAFAT: Hendra berbisik; crash zoom; lampu mobil lewat menyapu wajahnya di kata 'sorot'."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p02 import *
S = Shot("Sh07"); e = S.ev; D, N = damar(), hendra(); Char.sample(D, ["Idle_A", "Idle_B"]); K = bengkel(); z, c, so = e["zum"], e["saksi"], e["sorot"]; mt = light('AREA', "MataH", (.7,-1.0,2.2), kelvin(5200), 24, .7, (-.3,.3,1.6)); sp = K.L["sorot"]; sp.location = (2.6,-4.2,1.5)
def upd(f):
    t = (f-S.f0)/FPS; [fall(o, f) for o in K.hujan]; v = S.lip("hendra", f); b = ramp(f, S.f0+4, S.f0+18)*(1-ramp(f, z-8, z)); u = max(0, min(1, (f-so+14)/34)); a = 1.7-3.4*u; sp.rotation_euler = (V((-.3+a,.35,1.55))-sp.location).to_track_quat('-Z', 'Y').to_euler(); sp.data.energy = 1500*math.sin(math.pi*u)**.7 if 0 < u < 1 else 0
    N.set(-.34,.35,40 if f < c else 24); N.clip("Idle_A", t/1.6, ("Idle_B", t/3.), .25); N.tilt("spine", 9+3*v); N.look(V((.85,-.80,1.62)).lerp(V((1.6,-1.6,1.5)), b*.8) if f < c else V((.30,-.95,1.64)).lerp(V((1.4,-2.2,1.6)), ramp(f, so-4, so+6)*.6), .94, roll=2*math.sin(t*1.3)); N.eyes(.95 if f < so+4 else .55); N.hand("r", (-.42,-.10,1.20), (.6,-.7,.6), (-.5,.4,.6)); N.hand("l", (-.02,.02,1.02), (-.3,-.9,.1), w=.5); N.mouth(v)
    D.set(*((.20,-1.00,172) if f < c else (.34,-.85,172))); D.clip("Idle_A", .3+t/1.9); D.look((-.30,.40,1.62), .92); D.eyes(.82)
    if f < c: cr.preset_snap_crash_zoom(S.cam, f, z, z+20, (1.40,-.55,1.62), (1.02,-.32,1.58), (-.42,.24,1.50), 28, 35, dutch_deg=-3.5, impact_frames=[(z+4, .35)])
    else: cr.preset_parallax_truck(S.cam, f, c, S.f1, (-1.55,-1.70,1.56), (.22,.06,.02), (.02,-.10,1.50), lens=27, handheld=.7)
S.run(upd, [D, N], K.hujan+[sp], [sp], cuts=[c])
