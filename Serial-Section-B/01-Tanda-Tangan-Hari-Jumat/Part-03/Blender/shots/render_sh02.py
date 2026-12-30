"""Sh02 JAM 23:14: ketukan tiang -> Asep membuka SATU mata (kiri); kilas balik lampu jauh; kembali merem kesal."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p03 import *
S = Shot("Sh02"); e = S.ev; c, c1 = e["jam"], e["pas"]; A = Asep(); D = damar(); Char.sample(D, ["Idle_A"]); sample_jomok(A, ["Jomok_SideLounge"]); P = pos_kopi(); MB, LL = mobil_hitam((.60,5.6,0), -90); silau = [light('SPOT', f"Jauh{i}", (.60+s*.66,3.35,.72), kelvin(5600), 0, .10, (.1,-.4,1.0), spot_size=R(70), spot_blend=.6) for i, s in enumerate((-1,1))]
kc = [c12.build_volumetric_light_cone(f"KerucutJauh{i}", .12, .95, 3.4, (1.,.92,.78), .16, location=(.60+s*.66,3.2,.74)) for i, s in enumerate((-1,1))]
for o in kc: o.rotation_euler = (R(-84),0,0)
def upd(f):
    t = (f-S.f0)/FPS; v = S.lip("asep", f); m = c <= f < c1; suasana(P, m); bk = ramp(f, e["bangun"]+9, e["bangun"]+17); sl = ramp(f, e["muka"]-6, e["muka"]); tp = ramp(f, e["tumpah"]-2, e["tumpah"]+8)
    A.set(0,0,-90,.45); A.clip("Jomok_SideLounge", t/4.6); A.tilt("head", 0, -2.5*math.sin(t*1.6)-3*v, 0); A.eyes((.0 if m and f < e["muka"] else (1.0 if m else 1.0*bk)), 0 if not (m and f >= e["muka"]) else .55); A.mouth(0 if m else v)
    D.set(30 if m else -1.45,-1.30,125); D.clip("Idle_A", t/1.9); D.look((.55,-.2,.95), .9, pmax=22); D.eyes(.78)
    MB.location = (.60,8.6-3.0*ramp(f, c-4, e["muka"]),0) if m else (.6,30,0)
    for s in silau: s.data.energy = (260+900*sl)*m
    for o in LL+kc: o.hide_render = not m
    P.es.rotation_euler = (R(0),R(-82*tp) if m or f >= c1 else 0,R(20)); P.es.location = V((-1.14,-.56,.573))+V((-.02,0,.05))*tp
    if f < c: cr.preset_deadpan_breathing(S.cam, f, S.f0, c, (.36,-1.62,1.18), (.42,-.02,.93), push_in_m=.22, lens=31, handheld=.5)
    elif m: cr.preset_snap_crash_zoom(S.cam, f, e["muka"]-5, e["muka"]+12, (-1.35,-1.75,1.42), (-1.05,-1.42,1.34), (.25,.75,.92), 25, 28, dutch_deg=-4, impact_frames=[(e["muka"], .9)])
    else: cr.preset_deadpan_breathing(S.cam, f, c1, S.f1, (.80,-1.42,1.10), (.62,-.02,.96), push_in_m=.16, lens=32, handheld=.5)
S.run(upd, [A, D], [MB, P.es]+LL+kc, silau+[P.L["subuh"], P.L["rim"]], cuts=[c, c1], props=[(P.bg.inputs[1], "default_value")])
