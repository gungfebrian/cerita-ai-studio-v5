#!/usr/bin/env python3
"""
CERITA-AI · ORGANIC CINEMA CAMERA RIG (WORKFLOW V5 — BLENDER 5.3.1)
Mengubah kamera 3D kaku/linear menjadi kamera organik bernapas ala sinema (`0%` tambahan beban GPU!).

Berdasarkan bedah teknis `Studio/Riset/RINSLY-CAMERA-AND-MOTION-BREAKDOWN.md` (hanya fisika kamera
& easing — 100% agnostik isi/genre: Komedi, Drama, Horor, Aksi):
  1. 2-Layer Handheld Breathing (gelombang napas bahu 0.32 Hz + getar mikro 1.9 Hz, deterministik)
  2. Kurva Snap-and-Settle (`expo_out` / `back_out` dengan overshoot 3-5% — DILARANG linear!)
  3. Impact Camera Shake berpeluruhan eksponensial (`exp(-8 * dt)` selesai dalam 0.4-0.55 dtk)
  4. Foreground Parallax Lateral Truck (geser samping 15-35 cm + kunci target)
  5. Dynamic Dutch-Angle (`±4°..12°`) & Kontras Lensa (`24 mm Wide ↔ 85 mm Crash-Zoom`)
  6. 6 Preset siap pakai: `preset_deadpan_breathing`, `preset_snap_crash_zoom`, `preset_whip_pan`,
     `preset_parallax_truck`, `preset_epic_low_angle`, `preset_ots_reverse`.

Contoh pemakaian di dalam skrip shot Blender:
    import sys
    sys.path.insert(0, "/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Studio/Alat")
    import camera_rig_cinema as camrig

    for f in range(start_f, end_f + 1):
        scene.frame_set(f)
        camrig.preset_snap_crash_zoom(
            cam, f, start_f, end_f,
            pos_start=(0.0, -3.2, 1.45), pos_end=(0.0, -1.65, 1.52),
            target=(0.0, 0.0, 1.52), lens_start=35.0, lens_end=78.0,
            dutch_deg=-5.0, impact_frames=[(start_f + 4, 0.8)]
        )
"""
from __future__ import annotations

import math
from typing import Iterable, Optional, Sequence, Tuple

Vec3 = Tuple[float, float, float]


# =============================================================================
# 1. EASING CURVES (ANTI-LINEAR ROBOTICS)
# =============================================================================

def clamp01(t: float) -> float:
    return 0.0 if t <= 0.0 else (1.0 if t >= 1.0 else t)


def eval_ease(t: float, mode: str = "expo_out") -> float:
    t = clamp01(t)
    if mode == "linear":
        return t
    if mode == "cubic_out":
        return 1.0 - (1.0 - t) ** 3
    if mode == "cubic_in_out":
        return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0
    if mode == "expo_out":
        return 1.0 if t >= 1.0 else 1.0 - (2.0 ** (-10.0 * t))
    if mode == "back_out":
        # Classic "Snap-and-Settle" with subtle ~4% camera shoulder overshoot
        c1 = 1.25
        c3 = c1 + 1.0
        return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)
    return 1.0 - (1.0 - t) ** 3


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp3(a: Vec3, b: Vec3, t: float) -> Vec3:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


# =============================================================================
# 2. DETERMINISTIC 2-LAYER HANDHELD BREATHING & EXPONENTIAL IMPACT SHAKE
# =============================================================================

def eval_handheld_offset(
    frame: int,
    fps: float = 24.0,
    intensity: float = 1.0,
    seed: float = 0.0,
) -> Tuple[Vec3, Vec3]:
    """
    Menghasilkan offset posisi (meter) & rotasi lokal (radian) 2-layer handheld:
      - Layer 1 (Low-freq shoulder breathing): ~0.30-0.42 Hz
      - Layer 2 (High-freq micro-tremor):      ~1.65-2.35 Hz
    100% deterministik (identik bila shot di-render ulang).
    """
    if intensity <= 0.0:
        return (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)

    t = (float(frame) / float(fps)) + seed * 3.71
    w1 = 2.0 * math.pi * 0.34 * t
    w2 = 2.0 * math.pi * 0.23 * t + 1.3
    h1 = 2.0 * math.pi * 1.85 * t + 0.7
    h2 = 2.0 * math.pi * 2.41 * t + 2.1

    dx = intensity * (0.011 * math.sin(w2) + 0.0025 * math.sin(h1))
    dy = intensity * (0.006 * math.cos(w1 * 0.8) + 0.0015 * math.cos(h2))
    dz = intensity * (0.016 * math.sin(w1) + 0.0030 * math.sin(h2))

    # Subtle natural pitch / yaw / roll micro-sway in radians
    rx = math.radians(intensity * (0.42 * math.sin(w1 + 0.4) + 0.11 * math.sin(h1)))
    ry = math.radians(intensity * (0.35 * math.cos(w2) + 0.09 * math.cos(h2)))
    rz = math.radians(intensity * (0.55 * math.sin(w2 * 1.15) + 0.13 * math.sin(h1 * 1.1)))
    return (dx, dy, dz), (rx, ry, rz)


def eval_impact_shake(
    frame: int,
    impact_frames: Optional[Iterable[Tuple[int, float]]] = None,
    fps: float = 24.0,
    decay: float = 8.5,
) -> Tuple[Vec3, Vec3]:
    """
    Sentakan kamera tajam saat tumbukan/ledakan yang meluruh secara eksponensial (`exp(-8.5 * dt)`).
    `impact_frames`: daftar `(impact_frame, strength)` mis. `[(48, 1.0), (112, 1.4)]`.
    """
    if not impact_frames:
        return (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)

    sx = sy = sz = 0.0
    srx = sry = srz = 0.0
    for imp_f, strength in impact_frames:
        dt = (float(frame) - float(imp_f)) / float(fps)
        if dt < 0.0 or dt > 0.75:
            continue
        env = float(strength) * math.exp(-decay * dt)
        sx += env * 0.045 * math.sin(52.0 * dt + 0.5)
        sy += env * -0.065 * math.exp(-4.0 * dt)  # slight physical recoil kickback
        sz += env * 0.075 * math.cos(46.0 * dt)
        srx += math.radians(env * 2.6 * math.sin(49.0 * dt))
        sry += math.radians(env * 1.8 * math.cos(41.0 * dt))
        srz += math.radians(env * 4.8 * math.sin(38.0 * dt + 0.3))  # crisp dutch kick
    return (sx, sy, sz), (srx, sry, srz)


# =============================================================================
# 3. UNIVERSAL CAMERA EVALUATOR & 6 CINEMATIC PRESETS (BLENDER 5.3.1)
# =============================================================================

def apply_camera_frame(
    cam_obj,
    frame: int,
    start_frame: int,
    end_frame: int,
    pos_start: Vec3,
    pos_end: Vec3,
    target_start: Vec3,
    target_end: Vec3,
    lens_start: float = 35.0,
    lens_end: float = 35.0,
    ease: str = "expo_out",
    dutch_start_deg: float = 0.0,
    dutch_end_deg: float = 0.0,
    handheld: float = 0.85,
    impact_frames: Optional[Sequence[Tuple[int, float]]] = None,
    fps: float = 24.0,
    dof_fstop: Optional[float] = None,
    seed: float = 0.0,
):
    """Menerapkan posisi, arah pandang, lensa, dutch-angle, breathing, shake & DOF untuk 1 frame."""
    from mathutils import Euler, Matrix, Vector

    span = max(1.0, float(end_frame - start_frame))
    raw_t = clamp01((float(frame) - float(start_frame)) / span)
    et = eval_ease(raw_t, ease)

    base_pos = lerp3(pos_start, pos_end, et)
    base_tgt = lerp3(target_start, target_end, et)
    lens = lerp(lens_start, lens_end, et)
    dutch_rad = math.radians(lerp(dutch_start_deg, dutch_end_deg, et))

    hh_pos, hh_rot = eval_handheld_offset(frame, fps=fps, intensity=handheld, seed=seed)
    sh_pos, sh_rot = eval_impact_shake(frame, impact_frames=impact_frames, fps=fps)

    final_pos = Vector((
        base_pos[0] + hh_pos[0] + sh_pos[0],
        base_pos[1] + hh_pos[1] + sh_pos[1],
        base_pos[2] + hh_pos[2] + sh_pos[2],
    ))
    target_vec = Vector(base_tgt)
    direction = target_vec - final_pos
    if direction.length < 1e-5:
        direction = Vector((0.0, 1.0, 0.0))

    # Build clean look-at rotation (-Z forward, +Y up), then apply local dutch roll + handheld/shake
    rot_q = direction.to_track_quat("-Z", "Y")
    local_delta = Euler(
        (hh_rot[0] + sh_rot[0], hh_rot[1] + sh_rot[1], dutch_rad + hh_rot[2] + sh_rot[2]),
        "XYZ",
    ).to_quaternion()
    final_q = rot_q @ local_delta

    cam_obj.location = final_pos
    cam_obj.rotation_mode = "QUATERNION"
    cam_obj.rotation_quaternion = final_q
    cam_obj.data.lens = max(14.0, float(lens))

    if dof_fstop is not None:
        cam_obj.data.dof.use_dof = True
        cam_obj.data.dof.focus_distance = max(0.25, direction.length)
        cam_obj.data.dof.aperture_fstop = float(dof_fstop)
    return cam_obj


def preset_deadpan_breathing(
    cam_obj, frame: int, start_frame: int, end_frame: int,
    pos: Vec3, target: Vec3, push_in_m: float = 0.14, lens: float = 42.0,
    handheld: float = 0.65, fps: float = 24.0, seed: float = 1.0,
):
    """Momen deadpan Asep / drama tenang: slow push-in super halus + shoulder breathing lembut."""
    dx, dy, dz = target[0] - pos[0], target[1] - pos[1], target[2] - pos[2]
    dist = max(1e-4, math.sqrt(dx * dx + dy * dy + dz * dz))
    pos_end = (pos[0] + dx / dist * push_in_m, pos[1] + dy / dist * push_in_m, pos[2] + dz / dist * push_in_m)
    return apply_camera_frame(
        cam_obj, frame, start_frame, end_frame,
        pos_start=pos, pos_end=pos_end, target_start=target, target_end=target,
        lens_start=lens, lens_end=lens + 1.5, ease="cubic_in_out",
        handheld=handheld, fps=fps, dof_fstop=3.2, seed=seed,
    )


def preset_snap_crash_zoom(
    cam_obj, frame: int, start_frame: int, end_frame: int,
    pos_start: Vec3, pos_end: Vec3, target: Vec3,
    lens_start: float = 34.0, lens_end: float = 78.0,
    dutch_deg: float = -4.5, impact_frames: Optional[Sequence[Tuple[int, float]]] = None,
    fps: float = 24.0, seed: float = 2.0,
):
    """Crash-zoom dramatis dengan Snap-and-Settle (`back_out` overshoot 4%) untuk twist/reaksi tajam."""
    return apply_camera_frame(
        cam_obj, frame, start_frame, end_frame,
        pos_start=pos_start, pos_end=pos_end, target_start=target, target_end=target,
        lens_start=lens_start, lens_end=lens_end, ease="back_out",
        dutch_start_deg=0.0, dutch_end_deg=dutch_deg,
        handheld=0.85, impact_frames=impact_frames, fps=fps, dof_fstop=2.4, seed=seed,
    )


def preset_whip_pan(
    cam_obj, frame: int, start_frame: int, end_frame: int,
    pos: Vec3, target_start: Vec3, target_end: Vec3,
    lens: float = 32.0, fps: float = 24.0, seed: float = 3.0,
):
    """Whip-pan cepat (`expo_out`) dari Subjek A ke Ancaman B — menyatu indah dengan Motion Blur 0.55."""
    return apply_camera_frame(
        cam_obj, frame, start_frame, end_frame,
        pos_start=pos, pos_end=pos, target_start=target_start, target_end=target_end,
        lens_start=lens, lens_end=lens, ease="expo_out",
        dutch_start_deg=3.5, dutch_end_deg=0.0, handheld=0.95, fps=fps, seed=seed,
    )


def preset_parallax_truck(
    cam_obj, frame: int, start_frame: int, end_frame: int,
    pos_start: Vec3, lateral_offset: Vec3, target: Vec3,
    lens: float = 38.0, handheld: float = 0.75, fps: float = 24.0, seed: float = 4.0,
):
    """Geser samping (`lateral truck`) sambil mengunci subjek -> ilusi 3D parallax tajam dgn foreground."""
    pos_end = (pos_start[0] + lateral_offset[0], pos_start[1] + lateral_offset[1], pos_start[2] + lateral_offset[2])
    return apply_camera_frame(
        cam_obj, frame, start_frame, end_frame,
        pos_start=pos_start, pos_end=pos_end, target_start=target, target_end=target,
        lens_start=lens, lens_end=lens, ease="cubic_in_out",
        handheld=handheld, fps=fps, dof_fstop=2.8, seed=seed,
    )


def preset_epic_low_angle(
    cam_obj, frame: int, start_frame: int, end_frame: int,
    pos_start: Vec3, pos_end: Vec3, target_start: Vec3, target_end: Vec3,
    lens: float = 25.0, dutch_deg: float = -7.5,
    impact_frames: Optional[Sequence[Tuple[int, float]]] = None,
    fps: float = 24.0, seed: float = 5.0,
):
    """Wide low-angle mendongak (`24-28 mm`) + Dutch tilt + Impact Shake untuk ancaman raksasa / aksi."""
    return apply_camera_frame(
        cam_obj, frame, start_frame, end_frame,
        pos_start=pos_start, pos_end=pos_end, target_start=target_start, target_end=target_end,
        lens_start=lens, lens_end=lens + 2.0, ease="expo_out",
        dutch_start_deg=dutch_deg * 0.6, dutch_end_deg=dutch_deg,
        handheld=1.15, impact_frames=impact_frames, fps=fps, seed=seed,
    )


def preset_ots_reverse(
    cam_obj, frame: int, start_frame: int, end_frame: int,
    pos: Vec3, target: Vec3, lens: float = 52.0, dutch_deg: float = 2.5,
    fps: float = 24.0, seed: float = 6.0,
):
    """Over-the-Shoulder (`48-62 mm`, shallow DOF `f/2.6`) untuk dialog shot/reverse-shot natural."""
    return preset_parallax_truck(
        cam_obj, frame, start_frame, end_frame,
        pos_start=pos, lateral_offset=(0.12, 0.04, 0.0), target=target,
        lens=lens, handheld=0.75, fps=fps, seed=seed,
    )


if __name__ == "__main__":
    p, r = eval_handheld_offset(24)
    sp, sr = eval_impact_shake(50, [(48, 1.0)])
    print(f"CAMERA_RIG_OK | ease_back(0.5)={eval_ease(0.5, 'back_out'):.3f} | hh_dz={p[2]:.4f}m | shake_dz={sp[2]:.4f}m")
