"""Sh09 BERSAMBUNG: ponsel bergetar (Bagas); Om Aris pucat -> matanya menyipit keji."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_p03 import *
S = Shot("Sh09"); e = S.ev; c, c1 = e["sadar"]+34, e["bukannya"]; A = aris(False); Char.sample(A, ["Sit_Chair_Idle"]); K = kantor_pagi(); HA = empty("HPAris"); box("Ha1", (.105,.200,.013), (0,0,0), mat("HpHitam", (.012,.012,.015), .2, coat=.8), HA, bev=.006, seg=4); card("Ha2", .095, .182, (0,0,.0072), tx("HpBagas", "hp_bagas.png", .25, 1.1), HA); SR = empty("Surat"); box("Sr1", (.30,.42,.003), (0,0,0), mat("KertasTerang", (.93,.92,.88), .75), SR, bev=0); card("Sr2", .298, .417, (0,0,.002), tx("Surat", "surat.png", .75), SR); cup((-.62,2.40,.74)); rs = light('AREA', "SisiGelap", (-1.2,2.4,1.9), kelvin(6500), 0, .5, (.1,3.0,1.5))
def upd(f):
    t = (f-S.f0)/FPS; bz = (f % 24 < 13)*(f < c1); HA.location = (-.12+.003*math.sin(f*2.9)*bz,2.36,.752); HA.rotation_euler = (0,0,R(8+1.6*math.sin(f*2.3)*bz)); SR.location = (.24,2.44,.744); SR.rotation_euler = (0,0,R(-12)); z = ramp(f, c1+2, c1+24)
    A.seat(.16,3.36,0); A.clip("Sit_Chair_Idle", t/3.9); A.tilt("spine", 9+3*z); A.look(V((-.10,2.36,.80)).lerp(V((-.02,1.9,1.56)), ramp(f, c1-8, c1+8)), .92, pmax=26, roll=-3+5*z); A.eyes(.98-.46*z if f >= c1 else .92); A.hand("l", (.42,2.80,.815), (-.3,-1,-.1)); A.hand("r", (-.32,2.76,.815), (.2,-1,-.1)); rs.data.energy = 16*z; K.L["muka"].data.energy = 20-14*z; K.L["atas"].data.energy = 34-20*z
    if f < c: cr.preset_deadpan_breathing(S.cam, f, S.f0, c, (-.10,1.92,1.42), (-.02,2.42,.80), push_in_m=.12, lens=30, handheld=.5)
    elif f < c1: cr.preset_deadpan_breathing(S.cam, f, c, c1, (-.62,1.74,1.40), (.12,3.02,1.44), push_in_m=.16, lens=30, handheld=.7)
    else: cr.preset_deadpan_breathing(S.cam, f, c1, S.f1, (.02,1.92,1.54), (.14,3.02,1.54), push_in_m=.26, lens=33, handheld=.6)
def post(d): subprocess.check_call([str(ROOT/"01R-Empat-Menit/Audio/.venv-voxcpm/bin/python"), str(P1/"post_fx.py"), "tamat", str(d), *map(str, (S.f0, S.f1-34, S.f1-34, S.f1)), "Fitnah keji apa", "di depan makam", "ayah Damar?"])
S.run(upd, [A], [HA, K.debu], [rs, K.L["muka"], K.L["atas"]], cuts=[c, c1], post=post)
