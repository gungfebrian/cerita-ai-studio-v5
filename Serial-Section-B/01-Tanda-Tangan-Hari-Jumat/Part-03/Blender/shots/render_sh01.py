"""Sh01 POS BELAKANG 05.15: Damar & Pak Hendra tiba di pos kopi; saksi tidur di dipan; HP tua di tiang."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p03 import *
S = Shot("Sh01"); e = S.ev; c = e["lupa"]; D, N, A = damar(), hendra(False), Asep(); Char.sample(D, ["Idle_A", "Walking_A"]); sample_jomok(A, ["Jomok_SideLounge"]); P = pos_kopi()
def upd(f):
    t = (f-S.f0)/FPS; k = 1-ramp(f, S.f0+20, S.f0+66); wk = 1 if k > .03 else 0
    D.set(-1.30-.55*k,-1.55-.9*k,150 if f < c else 128); D.clip("Idle_A", t/1.9, ("Walking_A", t/1.05), wk); D.look((.2,0,.9), .9, pmax=20); D.eyes(.72)
    N.set(-2.25-.45*k,-1.15-.9*k,140); N.clip("Idle_A", .3+t/1.7, ("Walking_A", .4+t/1.1), wk); N.look((.1,.1,.95) if f < c else (-.90,.95,1.62), .9, pmax=20); N.eyes(.80)
    A.set(0,0,-90,.45); A.clip("Jomok_SideLounge", t/4.6); A.eyes(0); A.mouth(0); P.lentera.rotation_euler = (R(2.2*math.sin(t*1.3)),R(1.6*math.sin(t*1.1)),0)
    if f < c: cr.preset_parallax_truck(S.cam, f, S.f0, c, (.75,-3.95,1.52), (-.45,.20,-.04), (-.20,.10,1.22), lens=25, handheld=.6)
    else: cr.preset_deadpan_breathing(S.cam, f, c, S.f1, (.10,-1.95,1.16), (.10,.08,.86), push_in_m=.26, lens=26, handheld=.6)
S.run(upd, [D, N, A], [P.lentera], cuts=[c])
