"""Koreksi per shot Episode 1."""
import math

from mathutils import Matrix, Vector as V
from tata_dasar import Tata as Dasar, ramp

GRIP = {("07", "Damar", "r"): 0.85, ("08", "Damar", "r"): 0.80}  # kepalan tangan per shot


class Tata(Dasar):
    # ============ Sh02: Om Aris tanda tangan, pena dijepit jari dan ujungnya tepat di garis ============
    def siap02(s):
        s.pena = s.bebaskan("Pena")
        s.pena.rotation_mode = "QUATERNION"
        s.jepit = V((-0.070, 0.210, -0.088))  # antara jempol dan telunjuk saat gripR 0.52, ruang tulang wrist.r

    def sh02(s, f):
        A, c = s.who["Aris"], s.shot.ev["potongDamar"]
        tulis = max(0, min(1, (f - s.shot.f0 - 4) / 34))
        jalan = 0 < tulis < 1
        ujung = V((0.012 - 0.084 * tulis, 2.643 + (0.011 * math.sin(f * 1.15) if jalan else 0), 0.7585 + 0.05 * ramp(f, s.shot.f0 + 37, s.shot.f0 + 46)))
        sumbu = V((-0.48, 0.32, 0.82)).normalized()  # miring ke kiri kamera, mata pena terlihat
        d, up = V((0.30, -0.80, -0.52)).normalized(), V((-0.55, 0.10, 0.83))
        z = (up - d * up.dot(d)).normalized()
        R3 = Matrix((d.cross(z), d, z)).transposed()
        A.hand("r", ujung + sumbu * 0.068 - R3 @ s.jepit + d * 0.17, d, z)
        A.grip["r"] = 0.52
        s.pena.rotation_quaternion = sumbu.to_track_quat("Z", "Y")
        s.pena.location = ujung if f < c else V((0, 0, -3))

    # ============ Sh06: Bagas membawa gelas kopi ============
    def siap06(s):
        s.gelas = s.bebaskan("Gelas", hide=("Gelas4",))  # tatakan dibuang, orang berjalan memegang gelas saja
        for c in s.gelas.children:
            if c.name.split(".")[0] == "Gelas2":
                c.location.z += 0.0135  # permukaan kopi V5 terkubur di dalam badan gelas
        s.gelas.scale = (1.42,) * 3  # jari-jari luar 71 mm, pas dengan jarak genggam 75 mm tangan rig V2

    def sh06(s, f):
        G = s.who["Bagas"]
        W = G.W.to_3x3()
        depan, kanan = (W @ V((0, -1, 0))).normalized(), (W @ V((-1, 0, 0))).normalized()
        chest = G.at("chest")
        t = (f - s.shot.f0) / 24
        C = V((chest.x, chest.y, 0)) + depan * 0.40 + kanan * 0.13
        C.z = 1.02 + 0.006 * math.sin(t * 2.1)
        s.genggam(G, "r", s.gelas, C, depan * 0.80 - kanan * 0.60, kanan * 0.80 + depan * 0.60, 0.040, close=0.50, yaw=math.atan2(-kanan.y, -kanan.x))
