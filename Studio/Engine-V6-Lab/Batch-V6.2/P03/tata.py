"""Koreksi per shot Episode 3."""
import math

import bpy
import sb01_set as stage
from mathutils import Matrix, Vector as V
from tata_dasar import Tata as Dasar, ramp

GRIP = {}  # kepalan tangan per shot: (shot, tokoh, sisi)


class Tata(Dasar):
    def __init__(s, *a):
        super().__init__(*a)
        layar = bpy.data.objects.get("Ht2")
        if layar:  # jam 23.14 dan pelat mobil V5 tertutup karet pengikat
            layar.scale = (0.84,) * 3
        if s.nn in ("02", "03"):  # pohon 431 ribu titik di belakang pagar tidak pernah masuk gambar di dua shot ini
            for o in bpy.data.objects:
                if o.name.startswith("tree_small_02"):
                    o.hide_render = o.hide_viewport = True
        pohon = [o for o in bpy.data.objects if o.name.startswith("tree_small_02")] if s.nn == "01" else []
        if pohon:  # hanya pucuk daun di sudut gambar: setengah titik sudah cukup, memori tetap di bawah batas
            m = pohon[0].modifiers.new("ringan", "DECIMATE")
            m.ratio = 0.45
            baru = bpy.data.meshes.new_from_object(pohon[0].evaluated_get(bpy.context.evaluated_depsgraph_get()))
            pohon[0].modifiers.clear()
            for o in pohon:
                o.data = baru
            bpy.data.orphans_purge(do_recursive=True)
            print("[TATA] pohon", len(baru.vertices))
        if s.nn in ("07", "08", "09"):  # Sabtu pagi tidak hujan, butir air di kaca terlihat seperti salju
            bening = stage.glass("KacaBening")
            for o in bpy.data.objects:
                for slot in o.material_slots:
                    if slot.material and slot.material.name.startswith("KacaHujan"):
                        slot.material = bening

    # ============ Sh01-03: Asep rebahan, satu tangan menyangga pipi, satu lagi lemas ============
    PIPI = V((0.62, -0.50, 0.63))

    def sh01(s, f):
        A = s.who["Asep"]
        A.grip["r"] = 0.45
        siku = A.at("lowerarm.l", False)
        if f == s.shot.f0:
            print("[TATA] siku", [round(x, 3) for x in siku], "telapak", [round(x, 3) for x in A.at("wrist.l")], "kepala", [round(x, 3) for x in A.at("head", False)], "bahu", [round(x, 3) for x in A.at("upperarm.l", False)], "sc", A.sc)
        # telapak rebah di bantal, di depan pipi. Klip asli menancapkan tangan ke dalam muka
        A.hand("l", s.PIPI, (0.95, -0.12, 0.10), (0.0, -0.25, 1.0), pole=(-0.2, -1.0, -0.6))
        A.grip["l"] = 0.22

    sh02 = sh01

    def sh03(s, f):
        s.sh01(f)
        A = s.who["Asep"]
        if f < s.shot.ev["gue"]:  # kartu memori dijepit jari Asep, tidak melayang di dekat pergelangan
            A.grip["r"] = 0.52
            kartu = bpy.data.objects["KartuMemori"]
            kartu.location = A.W @ A.P["wrist.r"] @ V((-0.070, 0.222, -0.088))

    # ============ Sh06: pena diambil dari meja, dijepit jari, ujungnya di garis tanda tangan ============
    def siap06(s):
        s.pena = s.bebaskan("Pena")
        s.pena.rotation_mode = "QUATERNION"
        A = s.who["Aris"]
        A.arm["gripR"] = 0.52
        A.arm.update_tag()
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        soket = {o.name.split(".")[0]: o.evaluated_get(dg).matrix_world.translation.copy() for o in A.hands["r"].children_recursive if "socket" in o.name}
        arm = A.arm.evaluated_get(dg)
        W = arm.matrix_world @ arm.pose.bones["wrist.r"].matrix
        s.jepit = W.inverted() @ (0.5 * (soket["thumb_socket"] + soket["tap_socket"]))
        print("[TATA] titik jepit", [round(x, 3) for x in s.jepit], {k: [round(x, 3) for x in W.inverted() @ v] for k, v in soket.items()})

    def sh06(s, f):
        A, e = s.who["Aris"], s.shot.ev
        for x in (s.pena, *s.pena.children):
            x.hide_render = False
        u = ramp(f, e["pena"], e["pena"] + 16)
        tulis = max(0, min(1, (f - e["kunci"] + 10) / max(8, e["ttd"] - e["kunci"] + 8)))
        jalan = 0 < tulis < 1
        ujung = V((0.012 - 0.084 * tulis, 2.643 + (0.011 * math.sin(f * 1.15) if jalan else 0), 0.7585 + 0.035 * (1 - ramp(f, e["kunci"] - 14, e["kunci"] - 9)) + 0.05 * ramp(f, e["ttd"] - 1, e["ttd"] + 8)))
        sumbu = V((-0.30, 0.42, 0.86)).normalized()
        d, up = V((0.30, -0.80, -0.52)).normalized(), V((-0.55, 0.10, 0.83))
        z = (up - d * up.dot(d)).normalized()
        R3 = Matrix((d.cross(z), d, z)).transposed()
        tangan = ujung + sumbu * 0.050 - R3 @ s.jepit + d * 0.17  # hand() meminta titik telapak
        if u > 0:
            C0, d0 = V((-0.22, 2.74, 0.85)), V((-0.35, -1, -0.1)).normalized()
            A.hand("r", C0.lerp(tangan, u), d0.lerp(d, u), V((0, 0, 1)).lerp(z, u))
            A.grip["r"] = 0.26 + 0.26 * u
        g = ramp(f, e["pena"] + 3, e["pena"] + 14)
        rebah, tegak = V((-0.35, 0.93, 0.02)).to_track_quat("Z", "Y"), sumbu.to_track_quat("Z", "Y")
        s.pena.rotation_quaternion = rebah.slerp(tegak, g)
        s.pena.location = V((-0.235, 2.60, 0.7495)).lerp(ujung, g)

    def siap07(s):
        s.gelas = s.bebaskan("KopiAris", hide=("KopiAris4",))
        for c in s.gelas.children:
            if c.name.split(".")[0] == "KopiAris2":
                c.location.z += 0.0135
        s.gelas.scale = (1.42,) * 3

    def sh07(s, f):
        """Om Aris menyesap kopi sambil bersandar, gelas tegak di kepalan."""
        G = s.who["Aris"]
        W = G.W.to_3x3()
        depan, kanan = (W @ V((0, -1, 0))).normalized(), (W @ V((-1, 0, 0))).normalized()
        chest, t, c = G.at("chest"), (f - s.shot.f0) / 24, s.shot.ev["tapi"]
        naik = (0.5 + 0.5 * math.sin(t * 2.2)) * (1 - ramp(f, c - 10, c))
        C = V((chest.x, chest.y, 0)) + depan * (0.40 - 0.02 * naik) + kanan * 0.13
        C.z = 1.03 + 0.10 * naik
        G.hand("l", (0.50, 2.82, 0.815), (-0.25, -1, -0.1))
        s.genggam(G, "r", s.gelas, C, depan * 0.80 - kanan * 0.60, kanan * 0.80 + depan * 0.60, 0.040, close=0.50, yaw=math.atan2(-kanan.y, -kanan.x))
