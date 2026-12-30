"""Sh07 KELAS BOS: Dedi terharu bertepuk pelan; sepeda tegak gagah, kipas menunduk hormat, telepon pulang ke aspal."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_e03 import *
S = Shot("Sh07"); e = S.ev; c = e["hormat"]; A, D = Asep5(hp=False), dedi(); Char.sample(A, ["Idle_A"]); K = kosan(); aura(K); sp, kp, TT = Sepeda(BIKE, HD), Kipas((-.42,1.25,0), 14), TelpTanah((-.18,.10,0)); A.dz(0); am = mat("AirMata", (.75,.88,1.), .03, coat=1., em=.25); AMT = [sph(f"Mt{k}", .030, (0,0,0), am, scale=(.8,.45,1.25), seg=14) for k in (-1,1)]; [D.attach("head", o, (k*.215,-.535,1.505)) for o, k in zip(AMT, (-1,1))]
def upd(f):
    t = (f-1)/FPS; v = S.lip("dedi", f); A.set(-.12,-.30,196) if f < c else A.set(-9,0,0); A.clip("Idle_A", t/2.2); A.look((.55,1.0,1.2), .8, roll=-3); A.mouth(0); A.eyes(.5); A.angin(t, 1.5); D.set(.56,.95,-16); D.clip("Idle_A", t/2); D.tilt("chest", 3+2*math.sin(t*2), 0, 0); D.look((-.1,-.5,1.35), .85, roll=6+3*math.sin(t*1.9)); D.eyes(.88); D.mouth(v)
    b = abs(math.sin((f-S.f0-12)/FPS/.52*math.pi)); [D.hand(sd, D.W @ V((k*(.045+.15*b),-.46,1.02)), (-k*.25,-.55,.75), (k*.95,-.2,0), w=.96) for sd, k in (("l",1),("r",-1))]
    h = ramp(f, c+4, c+20); sp.pose(f, t, 0, sarung=False, awan=0); sp.e.rotation_euler = (0,0,R(HD)); kp.pose(t*.7, nod=34*h, sway=1-h); TT.pose(1-ramp(f, c+22, c+44), t, 0, yaw=10, nod=16*h)
    if f < c: cr.preset_ots_reverse(S.cam, f, S.f0, c, (.66,-1.72,1.52), (.40,.95,1.12), lens=38)
    else: cr.preset_deadpan_breathing(S.cam, f, c, S.f1, (.42,-2.15,1.04), (.52,.95,.86), push_in_m=.26, lens=29, handheld=.6)
S.run(upd, [A, D], TT.objs()+sp.objs()+kp.objs()+A.aux()+[D.root], cuts=[c])
