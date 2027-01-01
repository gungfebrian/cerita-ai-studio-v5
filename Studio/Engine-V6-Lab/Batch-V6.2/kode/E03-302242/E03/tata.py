"""Koreksi per shot Mimpi Demam."""
import math

from mathutils import Vector as V
from tata_dasar import Tata as Dasar, ramp

GRIP = {}  # kepalan tangan per shot: (shot, tokoh, sisi)
TLP = V((0.47, -0.74, 0))  # telepon tanah, di sisi kiri Asep


class Tata(Dasar):
    def hp(s, f, t, u=0.0):
        """HP karet di tangan kiri, layar ke muka Asep. u -> dibalik dan ditempelkan ke gagang telepon tanah. Tangan kanan di lutut."""
        A = s.who["Asep"]
        if u > 0:  # badan condong ke telepon, muka tetap ke gagang
            A.tilt("chest", 20 * u, 13 * u, 10 * u)
            A.look((TLP.x - 0.25, TLP.y - 0.35, 0.72), 0.85 * u, roll=-8 - 2.5 * A.v)
        bahu = A.P["chest"] @ A.rel["upperarm.l"].translation
        C0 = A.W @ (bahu + V((-0.05, -0.38, -0.03))) + V((0.008 * math.sin(t * 3.1), 0, 0.008 * math.sin(t * 2.3)))
        C1 = TLP + V((-0.045, 0.125, 0.86))
        q0 = s.arah((0.30, 0.90, 0.22), (0.12 * math.sin(t * 2.1) - 0.10, 0, 1))  # tegak, punggung HP dan karetnya terlihat kamera
        q1 = s.arah((0.34, -0.94, 0.05), (0, 0, 1))
        jauh = s.pegang(A, "l", s.telepon, C0.lerp(C1, u), q0.slerp(q1, u), close=0.55, besar=1.35)
        lutut = A.at("upperleg.r")
        A.hand("r", lutut + V((0.0, -0.03, 0.115)), A.W.to_3x3() @ V((0.10, -0.90, -0.35)), (0, -0.25, 1))
        A.grip["r"] = 0.35
        if f in (s.shot.f0, s.shot.f1):
            print("[TATA] hp f", f, "meleset", round(jauh, 3), "lutut", round(A.miss, 3))

    def siap01(s):
        s.telepon = s.bebaskan("HPKaret")
        s.telepon.rotation_mode = "QUATERNION"

    def sh01(s, f):
        e = s.shot.ev["telp"]
        s.hp(f, (f - 1) / 24, ramp(f, e - 12, e + 2))

    def siap02(s):
        s.ember = s.bebaskan("Ember")

    def sh02(s, f):
        """Ember menggantung tegak dari gagangnya, berayun sedikit. V5 menempelkannya kaku ke tulang tangan."""
        D, t = s.who["Dedi"], f / 24
        D.grip["l"] = 0.95
        tahan = D.W @ D.P["wrist.l"] @ V((0, 0.185, -0.062))
        x, y = 0.07 * math.sin(t * 3.4), 0.05 * math.sin(t * 2.7 + 1)
        s.ember.rotation_euler = (x, y, math.radians(25))
        s.ember.location = tahan - s.ember.rotation_euler.to_matrix() @ V((0, 0, 0.272))

    def sh05(s, f):
        A, d1 = s.who["Asep"], s.shot.ev["dorong"]
        A.tunjuk["r"] = 1.0
        A.grip["r"] = 0.2 + 0.7 * ramp(f, d1 - 16, d1)

    siap08 = siap01

    def sh08(s, f):
        """HP tetap di tangan kiri seperti awal Sh01 (loop). Telunjuk kanan menurunkan kacamata, lalu tangan kembali ke lutut."""
        A, g = s.who["Asep"], f - s.shot.tl["total_frames"]
        kc0, kc1 = s.shot.f0 + 4, s.shot.f0 + 20
        w, dn = 1 - ramp(f, kc1, kc1 + 14), ramp(f, kc0, kc1)
        s.hp(f, (g - 1) / 24)
        if w > 0:
            H = A.W @ A.P["head"] @ A.L["head"].inverted()
            R3 = H.to_3x3()
            A.hand("r", H @ V((-0.375, -0.60, 1.520 - 0.028 * dn)), R3 @ V((0.30, 0.10, 0.95)), R3 @ V((-0.75, -0.62, 0.1)), w=w)
            A.tunjuk["r"], A.grip["r"] = w, 0.35 + 0.55 * w
