"""Sh01 HARI PEMAKAMAN -> UMPAN PERTAMA: match-cut tepukan bahu (pose, bahu, tangan, kamera identik) lalu kamera turun ke kolong meja."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p02 import *
S = Shot("Sh01"); e = S.ev; OX = 40.; c1, c2 = e["cocok"], e["kolong"]
DH, GH = damar(name="DamarH", shirt=(.012,.012,.014), col=(.02,.02,.022)), bagas(False, "BagasH", (.012,.012,.015), (.02,.02,.022), (.03,.03,.034), False); D, G = damar(), bagas(False); Char.sample(D, ["Sit_Chair_Idle", "Idle_A"]); airmata(GH)
M = makam(OX); K = ruang_makan(); bg = sky("kloppenheim_06_puresky", .5, .25, (.36,.40,.43)); H, L = hp_chat(); B = bubur((0,0,0)); hl = light('AREA', "CahayaHP", (0,0,-5), kelvin(7500), 5, .16)
def adegan(d, g, ox, f, t, duduk):
    """pose bersama untuk kedua sisi match-cut"""
    d.seat(ox, -.98, 180); d.clip("Sit_Chair_Idle", .2+t/3.8); d.tilt("spine", 9); d.look((ox+.06,.05,.80), .85, pmax=26, roll=-2); d.hand("r", (ox+.24,-.54,.80), (-.4,1,-.1)); d.hand("l", (ox-.18,-.52,.80), (.5,1,-.1)); d.eyes(.45)
    pat = abs(math.sin(max(0, f-(c1-26 if f < c1 else c1-4))*.21))*(1 if (c1-26 <= f < c1+26) else 0); g.set(ox-.94,-.54,82); g.clip("Idle_A", t/1.7); g.tilt("spine", 10); g.tilt("chest", 0, 5, -8); g.look((ox-.02,-1.35,1.46), .95, ymax=70, roll=5+1.5*math.sin(t*5)*(f < c1)); g.hand("r", (ox-.33,-.94,1.235+.035*pat), (1,-.25,-.10), (0,0,1)); g.eyes(.42 if f < c1 else .74)
def upd(f):
    t = (f-S.f0)/FPS; w = f < c1; [fall(o, f) for o in M.hujan]; bg.inputs[1].default_value = .5 if w else .22
    adegan(DH, GH, OX, f, t, False); GH.hand("l", (OX-.62,-.50,1.05), (.7,-.4,.5), w=.8)
    if f < c2:
        adegan(D, G, 0, f, t, True); u = ramp(f, c1+4, c1+20); bx = V((-.44,-.20,1.02)).lerp(V((-.13,-.34,.742)), u); B.location = bx; G.hand("l", bx+V((-.13,.03,.05)), (1,-.1,-.15), w=1-.8*ramp(f, c1+30, c1+44)); H.location = (0,0,-5); hl.location = (0,0,-5)
    else:
        B.location = (-.13,-.34,.742); D.seat(0,-.98,180); D.clip("Sit_Chair_Idle", .2+t/3.8); D.tilt("spine", 7); D.look((-.1,-.33,.80), .85, pmax=24); D.hand("r", (.24,-.56,.80), (-.4,1,-.1)); D.hand("l", (-.26,-.56,.80), (.4,1,-.1)); D.eyes(.5)
        G.seat(0,1.02,0); G.clip("Sit_Chair_Idle", .1+t/3.5); G.tilt("spine", 6); G.look((0,-.6,1.60), .9); G.eyes(.72); G.hand("r", (-.24,.60,.80), (.3,-1,-.1)); pegang_hp(G, H); hl.location = (.60,.80,.68); hl.rotation_euler = (V((.56,.78,.66))-V((.2,1.0,1.0))).to_track_quat('Z', 'Y').to_euler(); hl.data.energy = .7*ramp(f, c2+18, c2+24)
    layar(L, 0)
    if f < c1: q = OX
    else: q = 0
    cp, ct = (q+.62,-2.66,1.82), (q-.16,-.40,1.30)
    if f < c2: cr.preset_deadpan_breathing(S.cam, f, S.f0, c2, cp, ct, push_in_m=.14, lens=26, handheld=.55)
    else: v = smooth((f-c2-4)/30); cr.preset_parallax_truck(S.cam, f, c2, S.f1, tuple(V((1.55,-.10,1.22)).lerp(V((1.29,.86,.60)), v)), (.05,-.02,-.01), tuple(V((0,.25,.90)).lerp(V((.505,.70,.575)), v)), lens=30+26*v, handheld=.5)
S.run(upd, [D, G, DH, GH], [H, B, hl]+L+M.hujan+[K.debu], [hl], cuts=[c1, c2], props=[(bg.inputs[1], "default_value")])
