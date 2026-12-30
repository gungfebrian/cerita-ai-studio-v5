"""Gate deterministik untuk sampel rig yang sudah di-bake. Satuan meter, derajat."""

import math
import unittest

MISS = 0.015
SLIP = 0.010
CLOSED = 0.025
CLIP = 0.012  # tangan boleh menekan permukaan lunak, tidak menembus benda
JUMP = 45.0  # batas lokal per 1/24 detik, termasuk gerakan saat preview


class MotionError(ValueError):
    pass


def finite(x):
    if isinstance(x, bool) or not math.isfinite(x):
        raise MotionError(f"Nilai tidak valid {x}")
    return x


def jump(a, b):
    """q dan -q mendeskripsikan orientasi yang sama."""
    for q in (a, b):
        if len(q) != 4 or abs(finite(math.hypot(*q)) - 1) > 0.001:
            raise MotionError("Kuaternion tidak normal")
    dot = sum(x * y for x, y in zip(a, b)) / (math.hypot(*a) * math.hypot(*b))
    return math.degrees(2 * math.acos(min(1.0, abs(dot))))


def validate(rows, count, *, speaker=False):
    if not count or len(rows) != count:
        raise MotionError("Jumlah frame tidak cocok")
    peaks = dict(miss_m=0.0, slip_m=0.0, jump_deg=0.0, socket_m=0.0)
    totals = dict(contact=0, stance=0, closed=0, wide=0, narrow=0)
    prev = None
    for i, r in enumerate(rows, 1):

        def check(ok, msg):
            if not ok:
                raise MotionError(f"frame {i}: {msg}")

        def observe(name, v, limit):
            check(0 <= finite(v) <= limit + 1e-9, f"{name} {v:.6f} > {limit}")
            peaks[name] = max(peaks[name], v)

        check(r["frame"] == i, "urutan frame lokal")
        observe("miss_m", r["miss"], MISS)
        if r["socket"] is not None:
            observe("socket_m", r["socket"], MISS)
            totals["contact"] += 1
        for point, anchor in r["stance"].values():
            check(len(point) == len(anchor) == 3, "format posisi")
            observe("slip_m", math.dist(point, anchor), SLIP)
            totals["stance"] += 1
        q = r["bones"]
        check(q and (prev is None or q.keys() == prev.keys()), "tulang tidak lengkap")
        for bone, rot in q.items():
            deg = jump(prev[bone] if prev else rot, rot)
            check(deg <= JUMP, f"{bone} meloncat {deg:.2f}°")
            observe("jump_deg", deg, JUMP)
        prev = q
        v = finite(r["v"])
        check(0 <= v <= 1, "bukaan mulut")
        check(r["role"] in ("dialogue", "narration", "inner", "silent"), "peran")
        hidden = r["hidden"]
        check(len(hidden) == 4 and all(type(h) == bool for h in hidden), "4 objek mulut")
        if "gap_m" in r:
            check(finite(r["gap_m"]) >= 0, f"clipping {r['gap_m']}")
        if not speaker or r["role"] != "dialogue":
            check(v <= CLOSED, "narasi atau monolog ikut bicara")
        if v <= CLOSED:
            check(hidden == [False, True, True, True] and r["shape"] == "closed", "double lip saat diam")
        else:
            check(not any(hidden) and r["shape"] in ("wide", "narrow"), "viseme aktif")
        totals[r["shape"]] += 1
    return dict(frames=count, **peaks, **totals)


def inside(points, triangles):
    """Bilangan lilit umum. Tahan terhadap mesh berlapis atau sedikit terbuka, tidak bergantung arah normal terdekat."""
    import numpy as np

    out = []
    for p in points:
        a, b, c = (triangles[:, i] - p for i in range(3))
        la, lb, lc = (np.linalg.norm(x, axis=1) for x in (a, b, c))
        top = np.einsum("ij,ij->i", a, np.cross(b, c))
        low = la * lb * lc + (a * b).sum(1) * lc + (b * c).sum(1) * la + (c * a).sum(1) * lb
        out.append(abs(np.arctan2(top, low).sum() / (2 * np.pi)) > 0.5)
    return np.array(out, bool)


def validate_episode(tracks, count, cuts, roles):
    """Satu shot, banyak aktor. Setiap potongan kamera adalah gerakan kontinu tersendiri."""
    edges = [*cuts, count + 1]
    if cuts[0] != 1 or edges != sorted(set(edges)):
        raise MotionError("Titik cut tidak valid")
    actors, contacts, clips = {}, {}, {}
    for who, rows in tracks.items():
        for r in rows:
            if r["role"] != roles[who][r["frame"] - 1]:
                raise MotionError(f"{who} frame {r['frame']}: salah pembicara")
            for name, group, limit in (("contacts", contacts, MISS), ("clips", clips, CLIP)):
                for label, value in r.get(name, {}).items():
                    if finite(value) > limit:
                        raise MotionError(f"{who} frame {r['frame']}: {name} {label} {value:.4f} > {limit}")
                    entry = group.setdefault(f"{who} {label}", dict(frames=0, max_m=value))
                    entry["frames"] += 1
                    entry["max_m"] = max(entry["max_m"], value)
        total = None
        for a, b in zip(edges, edges[1:]):
            part = [{**r, "frame": r["frame"] - a + 1} for r in rows if a <= r["frame"] < b]
            if not part:
                continue
            try:
                q = validate(part, b - a, speaker="dialogue" in roles[who])
            except MotionError as error:
                raise MotionError(f"{who} mulai frame {a}: {error}") from None
            if total is None:
                total = q
            else:
                for k, v in q.items():
                    total[k] = max(total[k], v) if k.endswith(("_m", "_deg")) else total[k] + v
        actors[who] = total
    return dict(frames=count, actors=actors, contacts=contacts, clips=clips)


class ValidatorTests(unittest.TestCase):
    def sample(self, **kw):
        r = dict(
            frame=1,
            miss=0.0,
            socket=None,
            stance={},
            bones={"head": [1.0, 0, 0, 0]},
            role="dialogue",
            hidden=[False, True, True, True],
            v=0.025,
            shape="closed",
        )
        return {**r, **kw}

    def bad(self, **kw):
        with self.assertRaises(MotionError):
            validate([self.sample(**kw)], 1, speaker=True)

    def test_limits(self):
        r = self.sample(miss=MISS, socket=MISS, stance={"heel": ((0, 0, 0), (SLIP, 0, 0))})
        validate([r], 1, speaker=True)
        self.bad(miss=0.01501)
        self.bad(socket=0.01501)
        self.bad(stance={"heel": ((0.0101, 0, 0), (0, 0, 0))})

    def test_nonfinite(self):
        self.bad(miss=math.nan)
        self.bad(bones={"head": [0] * 4})
        self.bad(v=math.inf)

    def test_rotation(self):
        self.assertEqual(jump((1, 0, 0, 0), (-1, 0, 0, 0)), 0)
        with self.assertRaises(MotionError):
            validate([self.sample(), self.sample(frame=2, bones={"head": [0, 1, 0, 0]})], 2, speaker=True)

    def test_lips(self):
        for role in ("narration", "inner", "silent"):
            self.bad(role=role, v=0.026, shape="wide", hidden=[False] * 4)
        for i in range(4):
            self.bad(hidden=[(j != 0) != (j == i) for j in range(4)])
        self.bad(hidden=[])
        self.bad(v=0.026)
        for shape in ("wide", "narrow"):
            validate([self.sample(v=0.026, shape=shape, hidden=[False] * 4)], 1, speaker=True)

    def test_no_mouth(self):
        validate([self.sample(role="narration")], 1)
        self.bad(gap_m=-0.0001)
        self.bad(frame=2)
        with self.assertRaises(MotionError):
            validate([], 0)


if __name__ == "__main__":
    unittest.main()
