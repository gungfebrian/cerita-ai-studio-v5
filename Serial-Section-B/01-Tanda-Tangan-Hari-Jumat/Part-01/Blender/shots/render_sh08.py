"""Sh08 ATURAN PERTAMA: Damar memotret bukti tanpa flash, siluet dua orang di kaca buram -> kartu BERSAMBUNG."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sb01_set import *
S = Shot("Sh08"); e = S.ev; D, A, G = damar(), aris(), bagas(); Char.sample(D, ["Idle_A", "Use_Item"]); K = build(); mode(K, "gelap"); L = laptop(K, (.10,-1.52,.742)); L.rotation_euler = (0,0,R(180)); paper("Draf", "akta0", .26, .36, (.52,-1.50,.746), 172)
K.L["layar"].location = (.10,-1.46,1.02); K.L["layar"].rotation_euler = (V((.28,-.72,1.55))-V((.10,-1.46,1.02))).to_track_quat('-Z','Y').to_euler(); K.L["layar"].data.energy = 5; K.desklamp.location.z = -9; K.fgrack.location.z = -9; [setattr(b.location, 'z', -9) for b in K.fgbind]; K.L['amber'].data.energy = 10; K.L['amberFill'].data.energy = 2; K.L["siluet"].data.energy = 0; sp = light('SPOT', "SorotSiluet", (-1.3,3.0,1.62), AMBER, 170, .03, (-1.3,0,1.58)); sp.data.spot_size = R(62); sp.data.spot_blend = .5; Z = [siluet(n, .88, (x,-.035,1.59)) for n, x in (("aris",-1.70),("bagas",-1.13))]; H = phone(); q = e["foto"]
def upd(f):
    t = (f-S.f0)/FPS; rainfall(K, f); u = ramp(f, S.f0+2, S.f0+30); D.set(.26,-.72,8); D.clip("Idle_A", t/2.1); D.tilt("spine", 6); p = V((-.14,-1.10,.92)).lerp(V((-.21,-1.27,1.11)), u); D.look((-.10,-1.5,1.20), .8, pmax=16); D.hand("r", p+V((-.03,.06,-.06)), (.42,-.55,.72), (-.55,-.75,-.25)); D.eyes(.82-.26*ramp(f, S.f0+8, S.f0+50)); D.mouth(0)
    H.location = p+V((.055,-.025,.075)); H.rotation_euler = (R(-22),0,R(-6)); K.L["layar"].data.energy = 5+.25*math.sin(f*.31)
    Z[0].location.x = -1.70+.012*math.sin(t*1.3); Z[0].rotation_euler.y = R(1.6*math.sin(t*2.1)); Z[1].location.x = -1.13+.03*ramp(f, S.f0+40, S.f0+90)+.010*math.sin(t*1.1+1); Z[1].rotation_euler.y = R(2.2*math.sin(t*2.6+.8))
    A.set(40,1.6,90); A.clip("Idle_A", t/1.5); A.look((.9,1.6,1.7), .9); A.eyes(.7); A.mouth(0); G.set(42,1.6,-90); G.clip("Idle_A", .4+t/1.4); G.look((-3,1.6,1.7), .9); G.mouth(0)
    cr.preset_deadpan_breathing(S.cam, f, S.f0, S.f1, (.60,-2.72,1.56), (-.04,-1.18,1.50), push_in_m=.12, lens=26, handheld=.5)
def post(d): subprocess.check_call([str(ROOT/"01R-Empat-Menit/Audio/.venv-voxcpm/bin/python"), str(HERE/"post_fx.py"), "tamat", str(d), *map(str, (S.f0, e["tamat"], 0, S.f1))])
S.run(upd, [D, A, G], K.rain+[K.debu2, H, *Z], [K.L["layar"]], post=post)
