"""Sh04 JUMAT TARUH MANA?: Dedi berlutut putus asa, galon 19 L menggelinding slow-motion menabrak ember."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from set_e03 import *
S = Shot("Sh04"); e = S.ev; c = e["kalau"]; D = dedi(); Char.sample(D, ["Sit_Floor_Idle"]); K = kosan(); G, M = Galon(), ember(); sp, kp = Sepeda(BIKE, HD), Kipas(FAN, 20)
def upd(f):
    t = (f-1)/FPS; v = S.lip("dedi", f); D.set(.62,.62,-14+4*math.sin(t*1.7)); D.clip("Sit_Floor_Idle", t/2.4); D.tilt("chest", 6+5*math.sin(t*3.3)*v, 3*math.sin(t*5), 0); D.look((-.2,-1.6,1.3) if f >= c else (.1,-.9,.55), .9, roll=7*math.sin(t*4.2)); D.eyes(1.); D.mouth(v)
    for sd, k in (("l",1),("r",-1)): D.hand(sd, D.at("head", False)+V((k*.40,-.12,.42+.03*math.sin(t*11+k))), (-k*.35,.05,.9), (k*.9,-.2,.2), w=.95)
    q = (f-e["galon"])/FPS; x = 2.25-.98*max(0, q); G.pose(x, .02, (2.25-x)/G.r, yaw=6, hop=.05*abs(math.sin(q*4)) if q > 0 else 0); h = max(0, q-1.42); M.location = (.70-1.25*h,.02+.25*h,max(.13, .13+1.75*h-1.9*h*h)); M.rotation_euler = (R(160*h),R(-420*h),0) if h > 0 else (0,0,0); sp.pose(f, t, 1.); kp.pose(t)
    if f < c: cr.preset_epic_low_angle(S.cam, f, S.f0, c, (.10,-2.05,.66), (.18,-1.85,.68), (.66,.45,.50), (.66,.45,.52), lens=28, dutch_deg=-5, impact_frames=[(e["galon"]+34, .7)])
    else: cr.preset_epic_low_angle(S.cam, f, c, S.f1, (.22,-1.42,.62), (.36,-1.02,.66), (.62,.55,.68), (.62,.55,.76), lens=29, dutch_deg=-7)
S.run(upd, [D], [G.e, M]+sp.objs()+kp.objs(), cuts=[c])
