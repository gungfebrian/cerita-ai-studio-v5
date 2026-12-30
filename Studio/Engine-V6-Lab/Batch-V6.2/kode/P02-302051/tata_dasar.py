"""Dasar koreksi per shot di atas skrip V5. Tiap episode menurunkan Tata dan menambah metode shNN(f), dipanggil setelah upd V5 dan sebelum pose ditulis."""
import math

import bpy
from mathutils import Matrix, Vector as V
from physics_contacts import REACH, SIT





def ramp(f, a, b):
    u = max(0.0, min(1.0, (f - a) / max(1e-6, b - a)))
    return u * u * (3 - 2 * u)


class Tata:
    def __init__(s, nn, shot, chars, cuts):
        s.nn, s.shot, s.cuts = nn, shot, cuts
        s.who = {c.name: c for c in chars}
        s.objs, s.grips, s.rows = [], {}, []
        s.fn = getattr(s, "sh" + nn, None)
        if s.fn:
            getattr(s, "siap" + nn, lambda: None)()

    def pose(s, f):
        if s.fn:
            s.fn(f)

    # ---- cangkir selalu tegak, tepat di telapak ----
    def bebaskan(s, name, hide=()):
        """Lepas properti dari tulang V5. Posisinya ditulis per frame, jadi tidak bisa rebah atau tertinggal."""
        o = bpy.data.objects[name]
        o.parent = None
        o.matrix_parent_inverse = Matrix()
        o.rotation_mode = "XYZ"
        for c in o.children:
            if c.name.split(".")[0] in hide:
                c.data.clear_geometry()
        s.objs.append(o)
        return o

    def genggam(s, c, sd, o, C, d, up, height, close=0.62, yaw=0.0):
        """Tangan sd menggenggam o yang tegak di titik dunia C. height = titik genggam di atas alas o."""
        import mathutils

        d, up = V(d).normalized(), V(up)
        z = (up - d * up.dot(d)).normalized()
        palm = V(C) + z * SIT["grip"]  # sumbu cangkir berjarak satu genggaman dari poros tangan
        c.hand(sd, palm - d * (REACH - 0.17), d, up)
        c.grip[sd] = close
        o.location = V(C) - V((0, 0, height))
        o.rotation_euler = (0, 0, yaw)
        s.grips[o.name] = (c, sd, o, height)

    @staticmethod
    def arah(layar, atas):
        """Orientasi HP: layar = -Y lokal, atas = +Z lokal."""
        n, a = V(layar).normalized(), V(atas)
        a = (a - n * a.dot(n)).normalized()
        return Matrix((a.cross(n), -n, a)).transposed().to_quaternion()

    def pegang(s, c, sd, o, C, q, close=0.42, besar=1.0):
        """HP bersandar di telapak, jari melingkari sisi seberang, jempol di tepi. C = tengah HP yang diminta.
        HP lalu diletakkan di telapak yang benar-benar tercapai, jadi tidak pernah tertinggal di udara."""
        k = getattr(c, "sc", 1.0)
        m = 1 if sd == "l" else -1
        R3 = q.to_matrix()
        r, n, a = R3 @ V((1, 0, 0)), R3 @ V((0, -1, 0)), R3 @ V((0, 0, 1))
        geser = n * (0.008 * besar + SIT["palm"]) * k + a * 0.088 * k * besar + r * m * 0.012 * k
        c.hand(sd, V(C) - geser, r * m * 0.62 + a * 0.78, -n)
        c.grip[sd] = close
        o.location = c.W @ c.P["wrist." + sd] @ V((0, 0.17, 0)) + geser
        o.rotation_quaternion = q
        o.scale = (k * besar,) * 3
        return (o.location - V(C)).length

    def check(s, f):
        """Setelah pose diterapkan: jarak cangkir ke telapak, kemiringan, dan tangan/lengan terhadap mebel padat."""
        for name, (c, sd, o, height) in s.grips.items():
            M = c.W @ c.P["wrist." + sd]
            hold = M @ V((0, REACH, -SIT["grip"]))
            axis = o.rotation_euler.to_matrix() @ V((0, 0, 1))
            row = dict(f=f, benda=name, jarak_mm=round(1000 * (hold - (o.location + axis * height)).length, 2), miring_deg=round(math.degrees(axis.angle(V((0, 0, 1)))), 2))
            low, solid = 9.0, ""
            for p in (c.at("wrist." + sd, False), hold, M @ V((0, 0.26, -0.03)), c.at("lowerarm." + sd, False), o.location.copy()):
                for label, lo, hi in s.padat():
                    q = [max(lo[i] - p[i], p[i] - hi[i]) for i in range(3)]
                    gap = max(q)
                    if gap < low:
                        low, solid = gap, label
            row.update(jarak_mebel_mm=round(1000 * low), mebel=solid)
            s.rows.append(row)

    _solid = None

    def padat(s):
        """Kotak dunia semua mebel kayu/logam di sekitar lantai kantor, langsung dari mesh set V5."""
        if s._solid is None:
            s._solid = []
            for o in bpy.data.objects:
                if o.type != "MESH" or not o.data.vertices or not o.name.startswith(("Mj", "Ma", "Lm", "Rk")):
                    continue
                p = [o.matrix_world @ V(b) for b in o.bound_box]
                s._solid.append((o.name, [min(q[i] for q in p) for i in range(3)], [max(q[i] for q in p) for i in range(3)]))
        return s._solid

    def report(s):
        r = s.rows
        return dict(shot=s.nn, frame=len(r), jarak_maks_mm=max((q["jarak_mm"] for q in r), default=0), miring_maks_deg=max((q["miring_deg"] for q in r), default=0), mebel_terdekat_mm=min((q["jarak_mebel_mm"] for q in r), default=None), mebel=min(r, key=lambda q: q["jarak_mebel_mm"])["mebel"] if r else "")
