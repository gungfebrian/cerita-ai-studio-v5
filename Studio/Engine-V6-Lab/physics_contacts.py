"""Gerak lokal klip pada 24 Hz. Tidak ada cloth, rigid body, atau simulasi lintas shot."""

import math


def ease(f, a, b):
    t = max(0.0, min(1.0, (f - a) / (b - a)))
    return t * t * (3.0 - 2 * t)


def curve(f, *points):
    return points[0][1] + sum((y - x) * ease(f, a, b) for (a, x), (b, y) in zip(points, points[1:]))


def spring(targets, hz, damping, substeps=10):
    """Integrasi semi-implisit, massa 1. F = -k(x-target) - c*v."""
    w = math.tau * hz
    k, c = w * w, 2 * damping * w
    dt = 1 / (24 * substeps)
    x, v = targets[0], 0.0
    out = []
    for target in targets:
        for _ in range(substeps):
            v += (-k * (x - target) - c * v) * dt
            x += v * dt
        out.append(x)
    return out


def look_and_reach(f, onset=159):
    return tuple(
        ease(f, onset + offset, onset + offset + length) for offset, length in [(0, 4), (3, 14), (6, 16), (8, 19)]
    )


class Motion:
    def __init__(self, n=360):
        # Sample immutable source curves, independent of edit offsets.
        frames = range(n)
        effort = [(17.5 * ease(f, 197, 208) - 5 * ease(f, 262, 290)) * (1 - ease(f, 293, 296)) for f in frames]
        self.angle = spring(effort, 3.65, 0.51)
        self.startle = spring(
            [
                curve(f, (0, 0), (40, 0), (44, 1), (57, 0.3), (73, 0), (217, 0), (224, 1.2), (247, 0.42), (270, 0))
                for f in frames
            ],
            3.4,
            0.63,
        )
        self.tension = spring(
            [
                look_and_reach(f)[2]
                * (1 - 0.54 * ease(f, 220, 249) - 0.62 * ease(f, 292, 306) + 0.16 * ease(f, 306, 334))
                for f in frames
            ],
            2.7,
            0.72,
        )
        self.glance = spring(
            [
                curve(
                    f,
                    (0, 0),
                    (47, 0),
                    (60, 1),
                    (84, 1),
                    (103, 0),
                    (223, 0),
                    (233, -0.48),
                    (259, -0.48),
                    (279, 1),
                    (330, 1),
                    (350, 0.3),
                )
                for f in frames
            ],
            4.1,
            0.77,
        )


def grip_object(actor, lever, socket, f):
    """IK mengikuti sumbu lokal grip_socket, lalu lepas tanpa mengunci orientasi."""
    from mathutils import Vector as V

    if f <= 167 or f >= 325:
        return False
    transform = lever.matrix_basis @ socket.matrix_basis
    rotation = transform.to_3x3()
    target = transform.translation + rotation @ V((0, 0.004, 0.075))
    target += V((0.04, -0.285, -0.108)) * (1 - ease(f, 167, 192))
    target += V((0, 0, 0.145)) * ease(f, 167, 177) * (1 - ease(f, 186, 192))
    target += V((0.016, -0.012, 0.134)) * ease(f, 291, 301) + V((0.055, -0.34, -0.24)) * ease(f, 300, 318)
    weight = look_and_reach(f)[3] * (1 - ease(f, 316, 325))
    actor.hand("r", target, (0, 1, -0.16 * ease(f, 296, 318)), rotation @ V((0, 0, 1)), w=weight)
    return 192 <= f <= 291


def foot_plant(d, f, old):
    # Solve both legs relative to planted ankles. Lift and unlock on swing.
    from mathutils import Vector as V

    E = ease
    report = {}
    # Follow the planted side before solving the knee. A locked ankle at full extension
    # cannot be reached by twisting the knee farther. Translate hips toward its support.
    for sd, (anchor, k, orientation) in list(old.items()):
        if anchor is None:
            continue
        if f < 111 or f > 177:
            continue
        ankle = d.at("foot." + sd, False)
        if ankle.z > 0.185 or f - k >= 10 or (anchor - ankle).length > 0.16:
            continue
        hip = d.at("upperleg." + sd, False)
        a = d.rel["lowerleg." + sd].translation.length
        b = d.rel["foot." + sd].translation.length
        w = E(f - k, 0, 2) * (1 - E(f - k, 6, 10)) * (1 - E(ankle.z, 0.157, 0.185))
        reach = ankle.lerp(anchor, w) - hip
        correction = min(0.055, max(0, reach.length - (a + b) * 0.997))
        if correction > 0:
            offset = reach.normalized() * correction
            d.set(
                d.root.location.x + offset.x,
                d.root.location.y + offset.y,
                math.degrees(d.root.rotation_euler.z),
                d.root.location.z + offset.z,
            )
    for sd in "lr":
        thigh, shin, foot = [n + "." + sd for n in ("upperleg", "lowerleg", "foot")]
        ankle = d.at(foot, False)
        hip = d.at(thigh, False)
        prev = old.get(sd)
        if f < 111 or f > 177:
            old.pop(sd, None)
            continue
        if prev and prev[0] is None:
            if ankle.z > 0.19:
                old.pop(sd, None)
            continue
        if prev is None:
            if ankle.z > 0.155 or f < 116:
                continue
            prev = (ankle.copy(), f, (d.W @ d.P[foot]).to_quaternion())
        lock, k, orientation = prev
        if ankle.z > 0.185 or f - k >= 10 or (lock - ankle).length > 0.16:
            old[sd] = (None, f, None)
            continue
        old[sd] = prev
        w = E(f - k, 0, 2) * (1 - E(f - k, 6, 10)) * (1 - E(ankle.z, 0.157, 0.185))
        tgt = ankle.lerp(lock, w)
        a = d.rel[shin].translation.length
        b = d.rel[foot].translation.length
        dist = min((tgt - hip).length, (a + b) * 0.999)
        n = (tgt - hip).normalized()
        pole = d.W.to_3x3() @ V((0.08 if sd == "l" else -0.08, -1, 0))
        p = pole - n * pole.dot(n)
        if p.length < 0.001:
            continue
        h = (a * a - b * b + dist * dist) / (2 * dist)
        kp = hip + n * h + p.normalized() * math.sqrt(max(0, a * a - h * h))
        q0 = d.P[foot].to_quaternion()
        for bone, child, to in ((thigh, shin, kp), (shin, foot, hip + n * dist)):
            origin = d.at(bone, False)
            cur = d.at(child, False) - origin
            rot = d.Wi.to_3x3()
            d._rot(bone, (rot @ cur).rotation_difference(rot @ (to - origin)) @ d.P[bone].to_quaternion())
            d.fk()
        d._rot(foot, q0.slerp(d.Wi.to_quaternion() @ orientation, w))
        d.fk()
        if w > 0.95:
            report[sd] = (lock, orientation)
    return report


def smooth_swing(baker, rows):
    """Symmetric quaternion filter only on the free leg. Never move a stance anchor."""
    from mathutils import Quaternion

    for (obj, key), (bone, channel, _, data) in baker.ch.items():
        if channel != "rotation_quaternion" or not bone.name.startswith(("upperleg.", "lowerleg.", "foot.")):
            continue
        side = bone.name[-1]
        for _ in range(2):
            source = [Quaternion(v).normalized() for v in data]
            for k in range(1, len(rows) - 1):
                if side in rows[k]["lock"]:
                    continue
                mean = source[k - 1].slerp(source[k + 1], 0.5)
                data[k] = source[k].slerp(mean, 0.5)


# ---------------------------------------------------------------- mode episode
# jarak sumbu telapak ke titik sentuh, meter. rest = bertumpu di bidang datar pada tumit tangan dan ujung jari
SIT = {"palm": 0.056, "grip": 0.075, "rest": 0.076}
REACH = 0.166
THUMB = 0.030  # soket ibu jari berada di tengah ruas, bukan di kulitnya


def fold(keys, f, value, mix, default_blend=10, lead=0):
    """Nilai kontinu dari kunci [frame, isi, blend]. Kunci berikutnya selalu mulai dari pose yang sedang berjalan."""
    out = value(keys[0])
    for k in keys[1:]:
        blend = next((x for x in k[2:] if isinstance(x, (int, float))), default_blend)
        w = ease(f, k[0] + lead, k[0] + lead + max(1, blend))
        if w > 0:
            out = mix(out, value(k), w)
    return out


def settled(keys, f, default_blend=10):
    """Kunci aktif jika transisinya sudah selesai, selain itu None. Kontak hanya dinilai saat menempel."""
    active = [k for k in keys if k[0] <= f] or [keys[0]]
    k = active[-1]
    if len(active) == 1:
        return k
    blend = next((x for x in k[2:] if isinstance(x, (int, float))), default_blend)
    return k if f >= k[0] + blend else None


def hand_goal(spec, sd, ch, world, f):
    """(titik telapak C, orientasi tangan, genggaman) di ruang dunia. Objek yang menentukan, tangan mengikuti."""
    from mathutils import Matrix, Vector as V

    sign = 1 if sd == "l" else -1
    if "hang" in spec:
        W3 = ch.W.to_3x3()
        x, y, z = spec["hang"]
        C = ch.W @ V((x, y, z + 0.004 * math.sin(f * 0.11 + sign)))
        d = W3 @ V(spec.get("d", (0.11 * sign, -0.19, -1)))
        up = W3 @ V(spec.get("up", (0.81 * sign, -0.55, 0.025)))
        return C, frame_of(d, up), spec.get("grip", 0.32)
    T, normal, M = world(spec)
    d = V(spec["d"])
    if "axis" in spec:
        X = (M.to_3x3() @ V(spec["axis"])).normalized()
        Y = (d - X * d.dot(X)).normalized()
        H = Matrix((X, Y, X.cross(Y))).transposed()
    else:
        H = frame_of(d, normal if spec["up"] == "normal" else V(spec["up"]))
    lift = SIT[spec.get("sit", "palm")] + spec.get("off", 0)
    return T + H @ V((0, 0.17 - REACH, lift)), H, spec.get("grip", 0.3)


def frame_of(d, up):
    from mathutils import Matrix

    Y = d.normalized()
    Z = (up - Y * up.dot(Y)).normalized()
    return Matrix((Y.cross(Z), Y, Z)).transposed()


def shoulder(ch, sd):
    return ch.W @ (ch.P["chest"] @ ch.rel["upperarm." + sd]).translation


def arm_length(ch, sd):
    return ch.rel["lowerarm." + sd].translation.length + ch.rel["wrist." + sd].translation.length


def reach_assist(ch, goals):
    """Badan membantu lengan: condong, miring, memutar bahu, lalu menggeser pinggul. Fungsi mulus dari target."""
    from mathutils import Vector as V

    left = dict(pitch=18.0, roll=14.0, yaw=16.0, shift=0.12)
    for _ in range(16):
        need = V((0, 0, 0))
        turn = 0.0
        for sd, wrist in goals:
            v = wrist - shoulder(ch, sd)
            over = v.length - 0.985 * arm_length(ch, sd)
            if over > 0:
                n = ch.Wi.to_3x3() @ (v.normalized() * over)
                need += n
                turn += (-1 if sd == "l" else 1) * max(0, -n.y)
        if need.length < 2e-4:
            break
        step = {}
        for key, want in (
            ("pitch", math.degrees((-need.y - 0.45 * need.z) / 0.62)),
            ("roll", math.degrees(need.x / 0.62)),
            ("yaw", math.degrees(turn * 0.6 / 0.22)),
        ):
            step[key] = max(-left[key], min(left[key], want))
            left[key] -= abs(step[key])
        ch.tilt("spine", step["pitch"], step["roll"], step["yaw"])
        rest = need * 0.35
        if rest.length > left["shift"]:
            rest *= left["shift"] / max(rest.length, 1e-9)
        left["shift"] -= rest.length
        if rest.length > 0:
            move_root(ch, ch.W.to_3x3() @ V((rest.x, rest.y, min(0, rest.z) * 0.3)))


def move_root(ch, offset):
    p = ch.root.location + offset
    ch.set(p.x, p.y, math.degrees(ch.root.rotation_euler.z), p.z)


def solve_leg(d, sd, target, orientation):
    """IK dua ruas ke pergelangan kaki yang terkunci."""
    from mathutils import Vector as V

    thigh, shin, foot = [n + "." + sd for n in ("upperleg", "lowerleg", "foot")]
    hip = d.at(thigh, False)
    a, b = d.rel[shin].translation.length, d.rel[foot].translation.length
    v = target - hip
    dist = min(v.length, (a + b) * 0.9995)
    n = v.normalized()
    knee = d.at(shin, False) - hip
    knee += d.W.to_3x3() @ V((0, -0.12, 0))  # lutut selalu condong ke depan, arah tekuk tidak pernah berbalik
    pole = knee - n * knee.dot(n)
    h = (a * a - b * b + dist * dist) / (2 * dist)
    bend = hip + n * h + pole.normalized() * math.sqrt(max(0, a * a - h * h))
    inv = d.Wi.to_3x3()
    for bone, child, to in ((thigh, shin, bend), (shin, foot, hip + n * dist)):
        origin = d.at(bone, False)
        now = d.at(child, False) - origin
        d._rot(bone, (inv @ now).rotation_difference(inv @ (to - origin)) @ d.P[bone].to_quaternion())
        d.fk()
    d._rot(foot, d.Wi.to_quaternion() @ orientation)
    d.fk()


def hold_feet(ch, feet):
    """Pinggul mengalah lebih dulu bila kaki terkunci berada di luar jangkauan tungkai."""
    for _ in range(4):
        for sd, (anchor, q, _) in feet.items():
            v = anchor - ch.at("upperleg." + sd, False)
            over = v.length - 0.997 * (
                ch.rel["lowerleg." + sd].translation.length + ch.rel["foot." + sd].translation.length
            )
            if over > 0:
                move_root(ch, v.normalized() * over)
    for sd, (anchor, q, _) in feet.items():
        solve_leg(ch, sd, anchor, q)


def walk_feet(feet, delta, a, b, steps, f):
    """Langkah bergantian. feet = posisi akhir; delta = vektor dari titik mulai ke titik akhir."""
    from mathutils import Vector as V

    place = {sd: 0.0 for sd in feet}
    lift = {sd: 0.0 for sd in feet}
    down = {sd: True for sd in feet}
    span = (b - a) / steps
    for k in range(steps):
        sd = "rl"[k % 2]
        goal = min(1.0, (k + 1) / (steps - 1))
        u = max(0.0, min(1.0, (f - a - k * span) / span))
        place[sd] += (goal - place[sd]) * ease(u, 0, 1)
        if 0 < u < 1:
            lift[sd] = 0.075 * math.sin(math.pi * u)
            down[sd] = False
    out = {
        sd: (p - delta * (1 - place[sd]) + V((0, 0, lift[sd])), q, down[sd]) for sd, (p, q, _) in feet.items()
    }
    return out, sum(place.values()) / len(place)


def solve_thumb(hand, base, links, target):
    """Putar dua ruas ibu jari agar soketnya sampai ke tombol. Koordinat turun, mulai dari pose genggam."""
    from mathutils import Euler, Matrix

    p0, p1, p2 = links

    def tip(a):
        m = hand @ Matrix.Translation(p0) @ Euler((a[0], 0, a[1])).to_matrix().to_4x4()
        return m @ Matrix.Translation(p1) @ Euler((a[2], 0, a[3])).to_matrix().to_4x4() @ p2

    cost = lambda a: (tip(a) - target).length + 0.002 * sum((x - y) ** 2 for x, y in zip(a, base))
    angles, best, step = list(base), cost(base), 0.35
    while step > 0.002:
        improved = False
        for i in range(4):
            for sign in (1, -1):
                trial = list(angles)
                trial[i] = max(base[i] - 1.35, min(base[i] + 1.35, trial[i] + sign * step))
                c = cost(trial)
                if c < best - 1e-7:
                    angles, best, improved = trial, c, True
        if not improved:
            step *= 0.5
    return angles, (tip(angles) - target).length
