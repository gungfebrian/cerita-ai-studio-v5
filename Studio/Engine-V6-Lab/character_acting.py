"""Acting rig V2. Transformasi kaku hanya pada komponen mata dan alis terpisah."""

import math
from physics_contacts import ease as E, curve as C, look_and_reach
from motion_validator import CLOSED


def path(f):
    # The chair recoils as the actor plants his feet. The walking path rounds the right desk corner.
    t = E(f, 79, 104)
    q = E(f, 102, 118)
    r = E(f, 137, 155)
    x = -0.75 + 0.03 * t + 1.34 * E(f, 106, 152)
    y = -1.80 - 0.47 * t + 1.61 * E(f, 136, 182) - 0.17 * E(f, 102, 112) * (1 - E(f, 152, 178))
    return x, y, 180 - 90 * q + 90 * r


def posture(d, f, m):
    from mathutils import Vector as V

    start = E(f, 77, 84)
    stand = min(1.0, max(0.0, (f - 80) / 24))
    x, y, a = path(f)
    if f < 84:
        d.clip("Sit_Chair_Idle", f / 86.4, ("Sit_Chair_StandUp", stand), start)
    elif f < 105:
        d.clip("Sit_Chair_StandUp", stand, ("Idle_A", 0.02), E(f, 98, 104), hold=True)
    else:
        d.clip("Idle_A", (f - 105) / 54, ("Walking_A", (f - 105) / 23.5), E(f, 104, 112) * (1 - E(f, 172, 184)))
    if f >= 184:
        # Freeze just the lower chain. Keep Idle_A alive in shoulders and arms.
        q, l = d._get("Idle_A", (184 - 105) / 54)
        for bone in q:
            if bone in ("hips", "root") or bone.startswith(("upperleg.", "lowerleg.", "foot.", "toes.")):
                d.q[bone], d.l[bone] = q[bone], l[bone]
        d.fk()
    d.set(x, y, a)
    push = look_and_reach(f)[2] * (1 - E(f, 296, 319))
    amp = m.tension[f]
    breath = math.sin(f * 0.107 - 0.7) * (1 - 0.92 * E(f, 203, 219) * (1 - E(f, 280, 313)))
    recoil = m.startle[f]
    lean = 8 * (1 - start) + 4 * push + 1.5 * math.sin(f * 0.069) * (1 - start)
    lean += (
        5 * E(f, 6, 35) * (1 - E(f, 37, 45))
        - 5 * recoil
        + 3 * amp
        + breath * 1.25
        + 6 * E(f, 70, 79) * (1 - E(f, 80, 87))
    )
    d.l["chest"].y += 0.004 * breath + 0.011 * amp
    d.fk()
    d.tilt("spine", lean, roll=1.1 * amp, yaw=-2.8 * amp)
    if f < 102:
        t = E(f, 50, 66)
        target = V((-0.75, -1.29, 0.97)).lerp(V((0.93, 0, 1.54)), t)
    else:
        t = look_and_reach(f)[1] * (1 - E(f, 211, 227))
        target = V((0.97, 0, 1.59)).lerp(V((0.89, -0.14, 1.01)), t)
        target.x -= 0.64 * E(f, 220, 232)
        target.x += 0.8 * E(f, 269, 281) - 0.53 * E(f, 326, 352)
        target.z += 0.16 * E(f, 263, 279) - 0.3 * E(f, 336, 356)
    d.look(target, 0.84 if f < 100 or f >= 156 else 0.47, pmax=24, roll=-2 + recoil * 4 - amp * 2)
    d.tilt("head", pitch=-4.6 * recoil + 0.38 * breath, yaw=-m.glance[f] * 5.6)
    # Counter-swing in local actor space; opposite arms move out of phase.
    if f > 94:
        for side, sign in [("l", 1), ("r", -1)]:
            e = E(f, 94, 106) * (1 - E(f, 165, 180) if side == "r" else 1 - E(f, 172, 192))
            if e > 0:
                u = math.sin((f - 105) * math.tau / 23.5) * sign
                target = d.W @ V((sign * 0.426, -0.042 - 0.20 * u, 0.50 + 0.066 * abs(u)))
                aim = d.W.to_3x3() @ V((0, -0.09 - 0.28 * u, -1))
                back = d.W.to_3x3() @ V((sign, -0.1, 0))
                d.hand(side, target, aim, back, w=0.89 * e)

    if f <= 100:
        w = 1 - E(f, 73, 92)
        for side, dx in [("l", -0.155), ("r", 0.155)]:
            d.hand(
                side,
                (
                    -0.75 + dx,
                    -1.64,
                    0.838 + 0.013 * abs(math.sin(0.58 * f + dx * 9)) * (1 - E(f, 28, 37)) + 0.055 * recoil,
                ),
                (-dx * 0.57, 1, -0.09),
                w=w,
            )


def spectral_visemes(wav, words, fps=24, lead=0.0):
    """Mono PCM24. Split 650 Hz, energi per frame dan bias penutupan awal B/M/P. lead = detik hening di depan."""
    import wave

    with wave.open(str(wav), "rb") as src:
        rate = src.getframerate()
        if (rate % fps, src.getnchannels(), src.getsampwidth()) != (0, 1, 3):
            raise ValueError("Gunakan PCM mono 24 bit dengan sample rate kelipatan fps")
        hop = rate // fps
        alpha = 1 - math.exp(-math.tau * 650 / rate)
        state = 0.0
        levels = []
        pad = bytes(3 * round(lead * rate))
        while buf := pad + src.readframes(hop - len(pad) // 3):
            pad = b""
            power = low = high = 0.0
            for j in range(0, len(buf), 3):
                x = int.from_bytes(buf[j : j + 3], "little", signed=True) / 8388608
                state += alpha * (x - state)
                power += x * x
                low += state * state
                high += (x - state) ** 2
            levels.append((math.sqrt(power / hop), low / (low + high + 1e-12)))
    ref = 0.18  # fixed WAV calibration prevents an edit changing other shots
    seals = {
        round(w["start"] * fps) + d
        for w in words
        if w["word"].lower().lstrip("-").startswith(("b", "m", "p"))
        for d in (-1, 0)
    }
    rows = []
    for i, (power, ratio) in enumerate(levels):
        v = 0 if i in seals or power < ref * 0.045 else min(1, power / ref)
        rows.append([round(v, 5), "closed" if v <= CLOSED else ("narrow" if ratio > 0.79 else "wide")])
    # Coarticulation, preserving consonant closures and silence.
    for i in range(1, len(rows) - 1):
        if rows[i][0] > CLOSED:
            rows[i][0] = round(0.18 * rows[i - 1][0] + 0.64 * rows[i][0] + 0.18 * rows[i + 1][0], 5)
            if rows[i][0] <= CLOSED:
                rows[i] = [0, "closed"]
    return rows


def face_controls(f, m, bagas):
    blink = max(E(f, k - 2, k) * (1 - E(f, k, k + 3)) for k in (23, 66, 98, 173, 245, 267, 315, 343))
    startle = m.startle[f]
    look = look_and_reach(f)[0]
    focus = E(f, 244, 261) - E(f, 263, 276) + 0.82 * E(f, 328, 354)
    gx = C(
        f,
        (0, 0.27),
        (14, -0.41),
        (21, 0.07),
        (37, 0.05),
        (41, -0.96),
        (60, -0.60),
        (87, 0),
        (218, 0),
        (221, 0.72),
        (254, 0.53),
        (262, 0.52),
        (266, -0.98),
        (289, -0.85),
        (325, -0.85),
        (345, 0.05),
    )
    gy = (
        -0.52
        + 0.74 * E(f, 39, 42)
        - 0.22 * E(f, 81, 113)
        - 0.91 * look
        + 1.02 * E(f, 190, 211)
        + 0.5 * E(f, 218, 223)
        - 0.85 * E(f, 236, 255)
        + 0.5 * E(f, 255, 265)
        - 0.55 * E(f, 337, 353)
    )
    if bagas:
        gx, gy, focus, startle = 0.34 - 0.9 * E(f, 263, 270), 0, 0.35, 0.12 + 0.41 * E(f, 266, 281)
    grief = 0 if bagas else 0.27 * (1 - E(f, 37, 45)) + 0.94 * E(f, 228, 248) * (1 - E(f, 328, 347))
    resolve = 0 if bagas else E(f, 328, 354)
    anger = 0 if bagas else 0.72 * E(f, 281, 310) * (1 - E(f, 328, 351))
    smirk = 0.24 if bagas else 0.40 * E(f, 346, 358)
    focus = max(focus, anger, 0.35 * (1 - E(f, 35, 41)))
    gx += 0.16 * (E(f, 233, 235) - E(f, 240, 244))
    return dict(
        Surprise=startle,
        Focus=focus,
        Grief=grief,
        Anger=anger,
        Resolve=resolve,
        Smirk=smirk,
        GazeX=gx * (1 - blink),
        GazeZ=gy * (1 - blink),
        blink=blink,
        browDownL=focus * 0.91,
        browDownR=focus * 0.52,
        browRaise=startle + 0.32 * grief + 0.25 * smirk,
        eyeLookX=gx * (1 - blink),
        eyeLookY=gy * (1 - blink),
    ), (1 - blink) * min(1, 0.74 + 0.3 * startle - 0.21 * focus - 0.14 * grief)


def act(ch, parts, f, m, speech):
    from mathutils import Vector as V, Euler

    v, shape = speech
    params, op = face_controls(f, m, ch.name == "Bagas")
    ch.eyes(op, op * (1 - 0.09 * params["browDownL"]))
    for key, (obj, base) in parts.items():
        side = 1 if key.endswith("L") else -1
        if key.startswith("brow"):
            down = params["browDown" + key[-1]]
            up = params["browRaise"]
            offset = V((0, -0.006 * (up + down), (0.038 + 0.005 * side) * up - 0.031 * down))
            angle = side * (0.19 * up - 0.34 * down + 0.34 * params["Grief"] - 0.19 * params["Anger"])
        else:
            gx = params["eyeLookX"]
            offset = V((0.022 * gx, 0.006 * side * gx, 0.013 * params["eyeLookY"]))
            angle = 0
        obj.matrix_basis = base @ Euler((0, angle, 0)).to_matrix().to_4x4()
        obj.location = base.translation + base.to_3x3() @ offset
    ch.flat.pose(params, v, shape)
    return params


def round_link(name, length, radius, parent, material):
    from engine_core import sph

    return sph(
        name,
        1,
        (0, length * 0.5, 0),
        material,
        parent,
        scale=(radius, length * 0.5 + radius * 0.84, radius),
        seg=16,
    )


class Grip:
    """The forearm is dressed separately. Sculpted palm and four stylized digits use the solved wrist frame."""

    def __init__(self, ch, b, side="r"):
        from engine_core import empty, sph, skin

        self.side = side
        self.root = root = empty("Hand." + side)
        root.rotation_mode = "QUATERNION"
        b.obj(root, rot="rotation_quaternion")
        sph("Heel", 1, (0, 0.041, 0), skin, root, scale=(0.091, 0.093, 0.081))
        sph("Palm", 1, (0, 0.103, 0.003), skin, root, scale=(0.105, 0.101, 0.058))
        self.digits = []
        for j, (x, L) in enumerate([(-0.066, 0.92), (0, 1.0), (0.066, 0.85)]):
            p = root
            links = []
            prev = 0.0
            for k, length in enumerate((0.062, 0.057, 0.039)):
                q = empty(
                    "F%d_%d" % (j, k),
                    (x, [0.163, 0.159, 0.166][j] if side == "r" else 0.147, 0.006) if k == 0 else (0, prev, 0),
                    p,
                )
                prev = length * L
                round_link("Digit", prev, (0.033, 0.032, 0.03)[k], q, skin)
                links.append(q)
                b.add(q, "rotation_euler", 3)
                p = q
            self.digits.append(links)
        self.thumb = empty("Thumb", (-0.069 if side == "r" else 0.069, 0.06, -0.023), root)
        b.add(self.thumb, "rotation_euler", 3)
        round_link("Thenar", 0.082, 0.043, self.thumb, skin)
        self.tip = empty("ThumbTip", (0, 0.081, 0), self.thumb)
        b.add(self.tip, "rotation_euler", 3)
        round_link("Tip", 0.068, 0.036, self.tip, skin)

    def pose(self, ch, f, m):
        R = math.radians
        T = ch.W @ ch.P["wrist." + self.side]
        self.root.location = T.translation
        self.root.rotation_quaternion = T.to_quaternion()
        reach = E(f, 164, 182) * (1 - E(f, 313, 330)) if self.side == "r" and ch.name == "Damar" else 0.0
        grip = E(f, 190, 198) * (1 - E(f, 290, 298)) * reach
        # Match the handle radius in its radial plane. Keep finger spacing at 93%.
        self.root.scale = (0.93, 0.93 + 0.07 * reach, 0.93 + 0.07 * reach)
        rest = 0.48 * (1 - reach)
        for j, chain in enumerate(self.digits):
            curl = rest + reach * E(f, 190 + j, 198 + j) * (1 - E(f, 288 + j * 2, 296 + j * 2))
            if ch.name == "Damar" and f < 85:
                curl = (
                    0.12
                    + 0.17
                    * (0.5 + 0.5 * math.sin(f * 1.28 + j * 2 + (0 if self.side == "l" else 2.4)))
                    * (1 - E(f, 28, 36))
                ) * (1 - E(f, 69, 85)) + rest * E(f, 69, 85)
            for k, o in enumerate(chain):
                o.rotation_euler = (
                    R(-[6, 9, 5][k] - [4, 60, [24.0, 29.0, 20.0][j]][k] * curl),
                    0,
                    R((1 - j) * 3 * (1 - grip)) if k == 0 else 0,
                )
        self.thumb.rotation_euler = (
            R(-36 - 26 * grip - (9.8 + 20 * (1 - grip)) * reach),
            0,
            R((31 - 26 * grip) * (1 if self.side == "r" else -1)),
        )
        self.tip.rotation_euler = (R(1 + 49 * grip - (10.0 + 13 * (1 - grip)) * reach), 0, R(-16 - 12 * grip))
        return T


class FlatMouth:
    """One continuous silhouette on the smoothed head. Cache curved strips per local frame."""

    def __init__(self, ch, b):
        from engine_core import bpy, bmesh, skin, surface, paper, link
        from mathutils.bvhtree import BVHTree

        me = ch.objs["Head"].data
        for p in me.polygons:
            if p.material_index == 3:
                p.material_index = 0
        for vert in me.vertices:
            x, y, z = vert.co
            if abs(x) < 0.23 and y < -0.34 and 1.30 < z < 1.49:
                projected = -0.448 + 1.59 * x * x - 0.13 * (z - 1.41) + 3 * (z - 1.41) ** 2
                blend = 1 - E(abs(x), 0.125, 0.217)
                blend *= 1 - E(abs(z - 1.411), 0.035, 0.077)
                vert.co.y += (projected - y) * blend
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
        me.update()
        self.tree = BVHTree.FromPolygons([v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])
        rim = surface("MatteLip", tuple(0.58 * x for x in skin.diffuse_color[:3]))
        rim.roughness = 0.85
        shader = rim.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Roughness"].default_value = 0.85
        shader.inputs["Specular IOR Level"].default_value = 0.15
        self.frames = []
        self.layers = []
        for name, mat in zip(
            ("Line", "Inside", "Tongue", "Teeth"),
            (rim, surface("MouthInk", (0.046, 0.009, 0.018)), surface("Coral", (0.78, 0.21, 0.16)), paper),
        ):
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata([(0, 0, 0)] * 82, [], [(j, j + 2, j + 3, j + 1) for j in range(0, 80, 2)])
            mesh.materials.append(mat)
            obj = link(bpy.data.objects.new(ch.name + "_" + name, mesh))
            ch.attach("head", obj, (0, 0, 0))
            b.add(obj, "hide_render")
            self.layers.append(obj)
        ch.m_parts = self.layers

    def pose(self, p, v, shape):
        from mathutils import Vector as V

        opened = v > CLOSED
        amount = 0.045 * v**0.70 if opened else 0.0
        width = (
            (0.115 if shape == "wide" else 0.069) + 0.007 * v
            if opened
            else 0.087 + 0.018 * p["Smirk"] - 0.008 * p["Surprise"]
        )
        smile = (
            -0.041 * p["Grief"]
            - 0.020 * p["Anger"]
            + 0.009 * p["Resolve"]
            + 0.025 * p["Smirk"]
            - 0.012 * p["Surprise"]
        )
        layers = []
        for layer, ob in enumerate(self.layers):
            ob.hide_render = layer != 0 and not opened
            pts = []
            for k in range(41):
                u = (k / 20 - 1) * (1, 0.974, 0.59, 0.67)[layer]
                x = width * u
                y = 1.407 + smile * (u * u - 0.34) + 0.016 * u * p["Smirk"]
                a = math.sqrt(max(0, 1 - u * u))
                low = y - 1.42 * amount * a
                high = y + 0.58 * amount * a
                coords = (
                    (low - 0.009 * a, high + 0.009 * a),
                    (low, high),
                    (low + 0.05 * amount, low + 0.05 * amount + 0.63 * amount * (1 - (u / 0.59) ** 2)),
                    (
                        high - 0.05 * amount - min(0.009, 0.28 * amount) * (1 - (u / 0.67) ** 4),
                        high - 0.05 * amount,
                    ),
                )[layer]
                for z in coords:
                    hit = self.tree.ray_cast(V((x, -0.8, z)), V((0, 1, 0)))[0]
                    pts.extend((x, hit.y - 0.003 - 0.0016 * layer, z))
            layers.append(pts)
        self.frames.append(layers)

    def apply(self, frame):
        for ob, coords in zip(self.layers, self.frames[frame - 1]):
            ob.data.vertices.foreach_set("co", coords)
            ob.data.update()


# ---------------------------------------------------------------- mode episode
MOOD = ("raise", "down", "smirk", "frown")


def smooth(values, radius=2):
    n = len(values)
    return [
        sum(values[max(0, i - radius) : i + radius + 1]) / len(values[max(0, i - radius) : i + radius + 1])
        for i in range(n)
    ]


def mood_at(keys, f):
    from physics_contacts import fold

    full = lambda k: {"lid": 0.76, **{m: 0.0 for m in MOOD}, **k[1]}
    return fold(keys, f, full, lambda a, b, w: {m: a[m] + (b[m] - a[m]) * w for m in a}, 8)


def blink_times(seed, a, b, gaze, extra):
    """Jadwal kedip tetap per aktor dan potongan, ditambah kedip pada perpindahan pandang besar."""
    import random

    rng = random.Random(seed)
    held = [k[0] for k in gaze if len(k) > 2 and isinstance(k[2], dict) and k[2].get("blink") is False]
    out = [k[0] for k in extra] + [k[0] + 1 for k in gaze[1:] if a + 4 < k[0] < b - 4 and k[0] not in held]
    t = a + rng.randint(18, 60)
    while t < b - 4:
        if all(abs(t - x) > 20 for x in out + held):
            out.append(t)
        t += rng.randint(52, 105)
    return sorted(out)


def look_points(keys, f, locate, ch):
    """Mata pindah dalam 3 frame. Kepala menyusul mulai frame ke-3, badan mulai frame ke-7.

    Interpolasi memakai sudut terhadap badan, jadi pindah pandang tidak pernah berputar lewat punggung.
    """
    from mathutils import Vector as V

    head = ch.P["head"].translation
    origin = V((head.x, head.y, 1.62))
    limit = lambda x, m: max(-math.radians(m), min(math.radians(m), x))

    def at(k):
        p = ch.Wi @ locate(k[1]) - origin
        flat = math.hypot(p.x, p.y)
        return V((limit(math.atan2(p.x, -p.y), 78), limit(math.atan2(p.z, flat), 60), max(0.3, flat)))

    def point(a):
        return ch.W @ (origin + V((math.sin(a.x) * a.z, -math.cos(a.x) * a.z, math.tan(a.y) * a.z)))

    share = lambda k: k[2].get("head", 1.0) if len(k) > 2 and isinstance(k[2], dict) else 1.0
    eyes = head = body = at(keys[0])
    for k in keys[1:]:
        p = at(k)
        eyes = eyes.lerp(p, E(f, k[0], k[0] + 3))
        head = head.lerp(p, share(k) * E(f, k[0] + 3, k[0] + 15))
        body = body.lerp(p, share(k) * E(f, k[0] + 7, k[0] + 24))
    return point(eyes), point(head), point(body)


def perform(ch, act, f, speech, energy, locate, blinks):
    """Pose badan sebelum tangan. Mengembalikan kontrol wajah."""
    from mathutils import Vector as V
    from physics_contacts import fold

    phase = act.get("phase", 0) + (f - 1) / 24 / act.get("period", 3.6)
    ch.clip(act["clip"], phase)
    breath = math.sin(math.tau * (f / 24 / 3.7 + act.get("phase", 0)))
    ch.l["chest"].y += 0.004 * breath
    ch.fk()
    lean = fold(act["lean"], f, lambda k: V(k[1]), lambda a, b, w: a.lerp(b, w), 14)
    eyes, head, body = look_points(act["gaze"], f, locate, ch)
    local = ch.Wi @ body
    turn = max(-9.0, min(9.0, 0.16 * math.degrees(math.atan2(local.x, -local.y))))
    talk = energy[f - 1]
    ch.tilt("spine", lean.x + 2.2 * talk + 0.7 * breath, lean.y, lean.z + turn)
    ch.tilt("chest", 0.8 * talk, 1.1 * math.sin(f * 0.043 + act.get("phase", 0) * 9), 0)
    return dict(eyes=eyes, head=head, talk=talk, mood=mood_at(act["mood"], f), blinks=blinks)


def finish_face(ch, state, f, speech):
    """Kepala dan mata dihitung setelah badan membantu jangkauan, supaya arah pandang tetap benar."""
    from mathutils import Vector as V

    talk = state["talk"]
    ch.look(state["head"], 0.92, pmax=28, roll=1.4 * math.sin(f * 0.037) - 1.2)
    ch.tilt("head", pitch=3.2 * talk)
    q = (ch.W @ ch.P["head"]).to_quaternion() @ ch.L["head"].to_quaternion().inverted()
    origin = ch.W @ (ch.P["head"].translation + V((0, 0, 0.38)))
    d = q.inverted() @ (state["eyes"] - origin)
    clamp = lambda x: max(-1.0, min(1.0, x))
    drift = 0.05 * math.sin(f * 0.9) * (math.sin(f * 0.11) > 0.6)
    gx = clamp(math.atan2(d.x, -d.y) / math.radians(28) + drift)
    gy = clamp(math.atan2(d.z, math.hypot(d.x, d.y)) / math.radians(22))
    gy = min(gy, 0.15)  # di atas ini bola mata menembus kelopak yang setengah turun
    mood = state["mood"]
    blink = max([E(f, k - 2, k) * (1 - E(f, k, k + 4)) for k in state["blinks"]] or [0])
    lid = max(0.0, 1 - mood["lid"] / 0.76)
    v, shape = speech[:2]
    raised = min(1.0, mood["raise"] + 0.16 * talk)
    return dict(
        browDownL=mood["down"], browDownR=mood["down"] * 0.57, browRaise=raised,
        blinkL=max(blink, lid), blinkR=max(blink, min(1.0, lid * 1.04)),
        smirk=mood["smirk"], frown=mood["frown"] if mood["smirk"] < 0.02 else 0.0,
        eyeLookX=gx, eyeLookY=gy, mouthOpen=v, narrow=1.0 if shape == "narrow" else 0.0,
    )  # fmt: skip
