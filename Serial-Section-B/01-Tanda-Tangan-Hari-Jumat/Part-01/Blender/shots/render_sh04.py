"""Sh04 REKENING SIAPA?: jari ke kode cabang -> slip -> whip-pan saat pintu dibuka -> lampu meja mati."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sb01_set import *
S = Shot("Sh04"); e = S.ev; D, T, A = damar(), tangan_damar(), aris(); Char.sample(D, ["Sit_Chair_Idle", "Sit_Chair_StandUp", "Idle_A", "Walking_A"]); K = build(); mode(K, "arsip"); laptop(K, (0,-1.35,.742)); paper("Slip", "slip", .34, .21, (-.04,-1.585,.766), -4); w0, c, kl = e["pintu"]+8, e["potongLampu"], e["klik"]; on = e["pintu"]+10
rm = light('AREA', "CelahAmber", (.10,.45,2.0), AMBER, 0, .5, (.05,-2.1,1.5))
def upd(f):
    t = (f-S.f0)/FPS; rainfall(K, f); d = 0 if f >= kl else 6; K.L["desk"].data.energy = d; K.deskbulb.hide_render = d == 0; fl = (0 if f < on else (.6 if f < on+2 else (.15 if f < on+4 else 1))); K.L["amber"].data.energy = 55*fl; K.L["amberFill"].data.energy = 14*fl; K.L["siluet"].data.energy = 60*fl; rm.data.energy = 5*fl; K.bulb.hide_render = K.cone.hide_render = fl < .5
    D.seat(0,-2.18,180,0 if f >= c else -30); T.seat(0,-2.18,180,-30 if f >= c else 0); X = D; D_ = T if f < c else X
    for q in (D, T): q.clip("Sit_Chair_Idle", t/3.6); q.tilt("spine", 9)
    wk = ramp(f, on+2, on+34); A.set(2.05-1.15*wk,.95,-90 if wk < .98 else -70); A.clip("Idle_A", t/1.5, ("Walking_A", t/1.05), 1 if wk < .93 else 0); A.eyes(.7); A.mouth(0)
    if f < c:
        u = ramp(f, e["kode"]-4, e["kode"]+12); a, b = V((-.37,-1.52,.90)), V((-.33,-1.60,.85)); p = a.lerp(b, u)+V((.02*math.sin(f*.12),0,.05*math.sin(math.pi*u))); T.hand("l", p, (.35-.1*u,1,.05-.40*u)); T.hand("r", (.36,-1.66,.825), (-.15,1,-.15))
    else:
        u = ramp(f, kl-12, kl-2)-ramp(f, kl+6, kl+20); s = ramp(f, kl+8, kl+30); D.look((.42*u,-.9,1.62), .85, pmax=14); D.hand("r", V((.20,-1.62,.83)).lerp(K.sakelar+V((-.01,-.10,.075)), u), (.12*u,1,-.25)); D.hand("l", (-.18,-1.62,.83), (.15,1,-.15)); D.eyes(.95-.15*s)
    D.mouth(0); hz = -9 if f >= c else 0; K.fgrack.location.z = hz
    for b_, z_ in zip(K.fgbind, (.515,1.015,1.515)): b_.location.z = z_+hz
    if f < w0: cr.preset_deadpan_breathing(S.cam, f, S.f0, w0, (0,-2.13,1.62), (0,-1.60,.83), push_in_m=.06, lens=24, handheld=.7)
    elif f < c: cr.preset_whip_pan(S.cam, f, w0, w0+15, (0,-2.08,1.57), (0,-1.58,.84), (.22,0,1.46), lens=27)
    else: cr.preset_deadpan_breathing(S.cam, f, c, S.f1, (-.46,-.44,1.62), (.06,-1.95,1.44), push_in_m=.14, lens=29, handheld=.6)
S.run(upd, [D, T, A], K.rain+[K.debu2, K.deskbulb, K.bulb, K.cone, K.fgrack, *K.fgbind], [K.L["desk"], K.L["amber"], K.L["amberFill"], K.L["siluet"], rm], cuts=[c])
