"""
Blender 5.3.1 (Apple Silicon Metal) Director & Frame Renderer
Project: AURA VIDEO — "JANGAN BANGUNIN ASEP"
Reads Assets/Audio/timeline_aura.json & lipsync_aura.csv (24 fps)
Supports:
  --mode keyframes  -> Renders 12 hero QC keyframes + saves Assets/Blender/Asep_Aura_Master.blend
  --mode render     -> Renders full 1080x1920 24fps PNG sequence for FFmpeg + Serif Subtitles + Audio mux
"""
import argparse
import csv
import json
import math
import os
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import aura_assets as AA

AURA_ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video")
AUDIO_DIR = AURA_ROOT / "Assets" / "Audio"
TEX_DIR = AURA_ROOT / "Assets" / "Textures"
OUT_DIR = AURA_ROOT / "Output"
QC_DIR = OUT_DIR / "QC"
FRAMES_DIR = OUT_DIR / "frames"


def clamp01(x): return max(0.0, min(1.0, x))
def lerp(a, b, t): return a + (b - a) * t
def smooth(e0, e1, x):
    if e1 == e0: return 0.0 if x < e0 else 1.0
    t = clamp01((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)
def lerp_v(a, b, t): return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def set_vis(obj, visible):
    obj.hide_render = not visible
    obj.hide_viewport = not visible
    for ch in obj.children:
        set_vis(ch, visible)


def look_at(cam_obj, target_xyz, roll=0.0):
    direction = Vector(target_xyz) - cam_obj.location
    rot_quat = direction.to_track_quat('-Z', 'Y')
    eul = rot_quat.to_euler()
    eul.rotate_axis('Z', roll)
    cam_obj.rotation_euler = eul


def set_asep_eyes(asep, state):
    """state: 'closed' | 'one_eye' | 'both_open'"""
    set_vis(asep["eye_closed_L"], state in ("closed", "one_eye"))
    set_vis(asep["eye_closed_R"], state == "closed")
    set_vis(asep["eye_open_L"], state == "both_open")
    set_vis(asep["eye_open_R"], state in ("one_eye", "both_open"))
    set_vis(asep["eye_flare"], state == "one_eye")


def setup_lights(scene):
    # Warm Golden Afternoon Key Sun (Front-Side 3/4 so faces, sweaters & golden paddy fields glow richly!)
    sun_data = bpy.data.lights.new("KeySun", type='SUN')
    sun_data.energy = 4.6
    sun_data.color = (1.0, 0.92, 0.76)
    sun_data.angle = math.radians(3.0)
    sun = bpy.data.objects.new("KeySun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(48), math.radians(-22), math.radians(28))

    # Soft Sky Rim Fill
    fill_data = bpy.data.lights.new("FillSun", type='SUN')
    fill_data.energy = 1.65
    fill_data.color = (0.76, 0.88, 1.0)
    fill = bpy.data.objects.new("FillSun", fill_data)
    scene.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(44), math.radians(24), math.radians(-145))

    # Dynamic Aura Point Light (spikes golden/cyan on VFX explosions!)
    aura_ld = bpy.data.lights.new("AuraBurstLight", type='POINT')
    aura_ld.energy = 0.0
    aura_ld.color = (1.0, 0.84, 0.42)
    aura_ld.shadow_soft_size = 1.5
    aura_l = bpy.data.objects.new("AuraBurstLight", aura_ld)
    scene.collection.objects.link(aura_l)
    aura_l.location = (0, -1.0, 2.2)

    return {"sun": sun, "sun_d": sun_data, "fill_d": fill_data, "aura_l": aura_l, "aura_d": aura_ld}


def build_director_scene(width=1080, height=1920, fps=24, samples=16):
    AA.clear_scene()
    scene = bpy.context.scene
    AA.configure_eevee_metal(scene, width=width, height=height, fps=fps, samples=samples)
    comp = AA.setup_vfx_compositor(scene)
    sky = AA.build_world_and_sky(scene)
    lights = setup_lights(scene)
    env = AA.build_valley_environment(TEX_DIR / "sign_jangan_bangunin.png")
    asep = AA.build_asep()
    ujang = AA.build_ujang()
    boss1 = AA.build_boss1_pendekar()
    boss3 = AA.build_boss3_raksasa()
    vfx = AA.build_vfx_arsenal()

    # Main 9:16 Cinema Camera with Physical Depth of Field!
    cam_data = bpy.data.cameras.new("AuraCam")
    cam_data.sensor_fit = 'VERTICAL'
    cam_data.sensor_height = 36.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 250.0
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 2.8
    cam_obj = bpy.data.objects.new("AuraCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    return {
        "scene": scene, "comp": comp, "sky": sky, "lights": lights, "env": env,
        "asep": asep, "ujang": ujang, "boss1": boss1, "boss3": boss3,
        "vfx": vfx, "cam": cam_obj, "cam_d": cam_data,
    }


def apply_frame(S, frame, t, B, lip):
    scene = S["scene"]
    comp = S["comp"]
    sky = S["sky"]
    lights = S["lights"]
    env = S["env"]
    asep = S["asep"]
    ujang = S["ujang"]
    boss1 = S["boss1"]
    boss3 = S["boss3"]
    vfx = S["vfx"]
    cam = S["cam"]
    cam_d = S["cam_d"]

    # Reset defaults cleanly each frame
    set_vis(env["root"], True)
    set_vis(env["cloud_crater"], False)
    set_vis(env["sign"], True)
    set_vis(asep["root"], True)
    set_vis(asep["mouth_straw"], True)
    set_vis(asep["finger_glow"], False)
    set_vis(ujang["root"], True)
    set_vis(boss1["root"], False)
    set_vis(boss1["blade"], True)
    set_vis(boss3["root"], False)
    set_vis(vfx["pillar"], False)
    set_vis(vfx["rune"], False)
    set_vis(vfx["meteor"], False)
    set_vis(vfx["galaxy"], False)
    set_vis(vfx["spark_grp"], False)
    set_vis(vfx["hero_straw"], False)
    for sr in vfx["shock_rings"]:
        set_vis(sr, False)

    # Reset world & VFX compositor defaults (rich golden-hour contrast, ZERO washed-out pale haze!)
    sky["sky_eclipse_fac"].default_value = 0.0
    sky["bg_strength"].default_value = 0.92
    lights["sun_d"].energy = 3.4
    lights["sun_d"].color = (1.0, 0.88, 0.68)
    lights["aura_d"].energy = 0.0
    lights["aura_l"].location = (0, -1.0, 2.2)
    comp["lens"].inputs["Dispersion"].default_value = 0.004
    comp["impact_fac"].default_value = 0.0
    scene.view_settings.exposure = -0.35

    # Default Asep cozy reclining nap pose (arms relaxed calmly by his sides/lap — ZERO awkward \o/ raised arms!)
    asep["root"].location = (0.0, -0.35, 1.15)
    asep["root"].rotation_euler = (0.28, 0.0, 0.0)
    asep["torso"].rotation_euler = (0.0, 0.0, 0.0)
    asep["head"].rotation_euler = (-0.16, 0.0, math.sin(t * 1.4) * 0.03)
    asep["arms"]["L"][0].rotation_euler = (0.22, 0.0, 0.28)
    asep["arms"]["L"][1].rotation_euler = (0.55, 0.0, 0.0)
    asep["arms"]["R"][0].rotation_euler = (0.22, 0.0, -0.28)
    asep["arms"]["R"][1].rotation_euler = (0.55, 0.0, 0.0)
    asep["legs"][0].rotation_euler = (0.85, 0, 0.14)
    asep["legs"][1].rotation_euler = (0.72, 0, -0.14)
    set_asep_eyes(asep, "closed")

    # Default Ujang standing guard near haystack left
    ujang["root"].location = (-1.65, -0.75, 0.0)
    ujang["root"].rotation_euler = (0.0, 0.0, 0.25)
    ujang["head"].rotation_euler = (0.0, 0.0, 0.0)
    ujang["arms"]["L"][0].rotation_euler = (0.2, 0, 0.15)
    ujang["arms"]["R"][0].rotation_euler = (0.2, 0, -0.15)

    # Default planted wooden sign in front of haystack
    env["sign"].parent = None
    env["sign"].location = (0.55, -1.75, 0.0)
    env["sign"].rotation_euler = (0.0, 0.0, -0.14)

    # Animate 4D shader noise drivers smoothly
    vfx["beam_noise"].inputs["W"].default_value = t * 1.8
    vfx["magma_noise"].inputs["W"].default_value = t * 0.9
    vfx["gal_noise"].inputs["W"].default_value = t * 0.45

    # Clean dedicated visual windows locked to audio beats (every iconic VFX gets glorious full screen time!)
    t_hook_beam = 1.45
    t_b1 = B["boss1_start"]             # 7.14
    t_clash = B["sword_clash"]          # 16.05
    t_al1 = B["asep_line1"]             # 18.43
    t_rune = B["magic_circle"]          # 20.33
    t_rune_end = t_rune + 3.40          # 23.73 (full 3.4s glowing 8-pointed magic circle + launch!)
    t_b2 = B["boss2_meteor"] - 2.10     # 26.61 (full 3.2s blazing meteor descent + Ujang sign!)
    t_eye = B["asep_eye"]               # 29.84
    t_gal = B["galaxy_portal"]          # 30.85
    t_b3 = B["boss3_titan"]             # 40.76
    t_stand = B["asep_stand"]           # 45.77
    t_al3 = B["asep_line3"]             # 48.52
    t_flick = B["straw_flick"]          # 52.05
    t_crater = t_flick + 2.35           # 54.40 (full 2.35s shockwave blast + 4.5s cloud crater!)
    t_flip = B["backflip"]              # 58.94
    t_sorry = B["titan_sorry"]          # 60.60
    t_shush = B["shush"]                # 63.15
    t_bridge = B["loop_bridge"]         # 64.48
    t_end = B["loop_end"]               # 65.79

    cam_pos = (0.0, -3.5, 2.2)
    cam_tgt = (0.0, 0.0, 1.8)
    cam_fl = 48.0
    cam_fstop = 2.8
    shake = 0.0

    # =========================================================================
    # ACT 0: HOOK (00:00 -> boss1_start)
    # =========================================================================
    if t < t_hook_beam:
        # Exact Loop-Start Framing: Crisp cozy CU of Asep's full sleepy face, straw in mouth, red bell scarf & green knit sweater!
        u = smooth(0.0, t_hook_beam, t)
        cam_pos = lerp_v((0.08, -2.65, 2.95), (0.05, -2.42, 2.90), u)
        cam_tgt = (0.0, -0.10, 2.68)
        cam_fl = 54.0; cam_fstop = 2.4

    elif t < t_b1 - 1.2:
        # BOOM!! SKY-PIERCING GOLDEN AURA BEAM + SWIRLING VORTEX + FLYING SPARKS + UJANG BLOWN BACK!
        age = t - t_hook_beam
        set_vis(vfx["pillar"], True)
        set_vis(vfx["spark_grp"], True)
        set_vis(vfx["shock_rings"][0], True)
        vfx["pillar"].location = (0.0, 0.1, 0.6)
        vfx["pillar"].rotation_euler = (0, 0, t * 2.4)
        sc_r = 1.2 + age * 4.5
        vfx["shock_rings"][0].location = (0.0, 0.1, 1.6)
        vfx["shock_rings"][0].scale = (sc_r, sc_r, 1.0)
        for sp, ang, rad, hz in vfx["sparks"]:
            r_cur = 1.5 + rad + age * 2.6
            sp.location = (math.cos(ang + t*1.5)*r_cur, math.sin(ang + t*1.5)*r_cur, (hz + age*3.5) % 10.0)
        ujang["root"].location = (-1.6 - min(1.5, age*0.6), -1.4 - min(0.8, age*0.3), 0.7 + math.sin(min(1, age)*3.14)*0.7)
        ujang["root"].rotation_euler = (0.75, 0.4 + age*1.4, 0.3)
        lights["aura_d"].energy = 1400.0; lights["aura_d"].color = (1.0, 0.84, 0.38)
        comp["lens"].inputs["Dispersion"].default_value = 0.028 * math.exp(-age * 2.2) + 0.004
        if age < 0.09: comp["impact_fac"].default_value = 1.0
        shake = 0.12 * math.exp(-age * 1.8)
        cam_pos = lerp_v((0.0, -8.5, 3.8), (0.0, -11.2, 5.2), smooth(0.0, 3.5, age))
        cam_tgt = (0.0, 0.5, 4.6)
        cam_fl = 24.0; cam_fstop = 4.5

    elif t < t_b1:
        sub_t = t - (t_b1 - 1.2)
        if sub_t < 0.6:
            set_vis(boss1["root"], True)
            boss1["root"].location = (0.0, 1.5, 0.0)
            cam_pos = (0.0, -0.85, 2.25); cam_tgt = (0.0, 1.5, 2.15); cam_fl = 58.0
        else:
            sky["sky_eclipse_fac"].default_value = 0.95
            set_vis(boss3["root"], True)
            boss3["root"].location = (0.0, 46.0, -3.5)
            cam_pos = (0.0, 12.0, 13.5); cam_tgt = (0.0, 46.0, 19.5); cam_fl = 42.0

    # =========================================================================
    # ACT 1: BOSS 1 — PENDEKAR TANDUK EMAS VS SEBATANG JERAMI!
    # =========================================================================
    elif t < t_clash:
        set_vis(boss1["root"], True)
        if t < t_b1 + 3.2:
            boss1["root"].location = (0.0, lerp(6.8, 3.4, smooth(t_b1, t_b1+2.8, t)), 0.0)
            boss1["root"].rotation_euler = (0, 0, 0)
            boss1["arms"]["R"][0].rotation_euler = (lerp(0.6, 2.1, smooth(t_b1+0.6, t_b1+2.5, t)), 0, -0.3)
            cam_pos = lerp_v((0.45, -0.4, 2.1), (0.35, 0.3, 2.15), smooth(t_b1, t_b1+3.2, t))
            cam_tgt = (0.0, boss1["root"].location.y, 1.85)
            cam_fl = 36.0
        elif t < t_clash - 1.3:
            mid = t_b1 + 5.0
            boss1["root"].location = (0.0, 3.2, 0.0)
            if t < mid or t > mid + 1.5:
                ujang["root"].location = (-1.15, -0.9, 0.0); ujang["root"].rotation_euler = (0, 0, -0.25)
                ujang["arms"]["L"][0].rotation_euler = (1.6 + math.sin(t*14)*0.25, 0, 0.35)
                ujang["arms"]["R"][0].rotation_euler = (1.6 - math.sin(t*14)*0.25, 0, -0.35)
                cam_pos = (-1.4, -3.4, 1.65); cam_tgt = (-0.85, -0.6, 1.45); cam_fl = 44.0
            else:
                boss1["arms"]["R"][0].rotation_euler = (1.9, 0, -0.2)
                cam_pos = (0.25, 0.7, 2.20); cam_tgt = (0.0, 3.2, 2.05); cam_fl = 48.0
        else:
            lu = smooth(t_clash - 1.3, t_clash, t)
            boss1["root"].location = (0.0, lerp(3.2, -1.6, lu), math.sin(lu * math.pi) * 2.1)
            boss1["root"].rotation_euler = (0, 0, math.pi)
            boss1["arms"]["R"][0].rotation_euler = (lerp(2.8, 0.75, lu), 0, -0.2)
            cam_pos = (-2.4, -3.2, 2.5); cam_tgt = (0.0, -0.4, 1.95); cam_fl = 34.0

    elif t < t_al1:
        # CLANG!! Giant sword blade stops DEAD on the SINGLE GOLDEN STRAW in Asep's mouth!
        age = t - t_clash
        set_vis(boss1["root"], True)
        boss1["root"].location = (0.0, -1.75, 0.05)
        boss1["root"].rotation_euler = (0, 0, math.pi)
        boss1["arms"]["R"][0].rotation_euler = (1.15, 0, -0.15)
        set_vis(vfx["spark_grp"], True)
        set_vis(vfx["shock_rings"][0], True)
        vfx["shock_rings"][0].location = (0.04, -0.58, 2.18)
        vfx["shock_rings"][0].rotation_euler = (math.pi*0.5, 0, 0)
        sr_s = 0.25 + age * 2.8
        vfx["shock_rings"][0].scale = (sr_s, sr_s, 1.0)
        # Keep sparks exploding radially in the X-Z plane behind the blade so camera view is 100% unobstructed!
        for sp, ang, rad, hz in vfx["sparks"]:
            d = 0.55 + age * (2.2 + rad * 0.35)
            sp.location = (0.04 + math.cos(ang)*d, -0.58 + math.sin(hz)*0.35, 2.18 + math.sin(ang)*d)
        lights["aura_d"].energy = 900.0 * math.exp(-age*2.2)
        comp["lens"].inputs["Dispersion"].default_value = 0.030 * math.exp(-age*3.5) + 0.004
        if age < 0.09: comp["impact_fac"].default_value = 1.0
        shake = 0.09 * math.exp(-age*3.0)
        if age < 0.75:
            # Crisp 3/4 side hero framing showing Boss 1's steel blade halted DEAD on Asep's golden mouth straw!
            cam_pos = (2.85, -2.15, 2.75); cam_tgt = (0.0, -0.85, 2.45); cam_fl = 38.0
        else:
            cam_pos = (0.15, 0.35, 2.18); cam_tgt = (0.0, -1.75, 2.08); cam_fl = 52.0

    elif t < t_rune:
        # DEAD SILENCE! Tight calm CU of Asep STILL SLEEPING: "Bangunin gua kalau lu udah mulai."
        set_vis(boss1["root"], True)
        boss1["root"].location = (0.0, -1.75, 0.05); boss1["root"].rotation_euler = (0, 0, math.pi)
        u = smooth(t_al1, t_rune, t)
        cam_pos = lerp_v((0.26, -2.55, 2.92), (0.18, -2.35, 2.88), u)
        cam_tgt = (0.02, -0.10, 2.68)
        cam_fl = 56.0; cam_fstop = 2.2

    elif t < t_rune_end:
        # DROP 1 HIT!! GIANT GLOWING 8-POINTED GOLDEN MAGIC RUNE CIRCLE FROM TOP-DOWN DRONE + BOSS 1 LAUNCH!
        age = t - t_rune
        set_vis(vfx["rune"], True)
        set_vis(vfx["spark_grp"], True)
        set_vis(vfx["shock_rings"][0], True)
        set_vis(boss1["root"], True)
        set_vis(boss1["blade"], False)
        vfx["rune"].rotation_euler = (0, 0, age * 1.1)
        rs = smooth(0.0, 0.35, age) * 1.15
        vfx["rune"].scale = (rs, rs, 1.0)
        sr_s = 0.8 + age * 6.5
        vfx["shock_rings"][0].location = (0, 0, 0.4)
        vfx["shock_rings"][0].scale = (sr_s, sr_s, 1.0)
        boss1["root"].location = (0.0, -1.2 + age*6.5, 0.3 + age*8.5)
        boss1["root"].rotation_euler = (age*7.0, age*4.5, age*3.0)
        for sp, ang, rad, hz in vfx["sparks"]:
            sp.location = (math.cos(ang+age)*rad*1.4, math.sin(ang+age)*rad*1.4, (hz + age*5.5) % 10.0)
        lights["aura_d"].energy = 1800.0
        comp["lens"].inputs["Dispersion"].default_value = 0.036 * math.exp(-age*2.2) + 0.004
        if age < 0.09: comp["impact_fac"].default_value = 1.0
        shake = 0.14 * math.exp(-age*1.8)
        if age < 2.2:
            cam_pos = lerp_v((0.0, -1.2, 13.5), (0.0, -1.8, 17.5), smooth(0, 2.2, age))
            cam_tgt = (0.0, 0.0, 0.2); cam_fl = 30.0; cam_fstop = 5.6
        else:
            # Boss 1 flying spinning over the pine mountains!
            cam_pos = (0.0, -3.5, 2.8); cam_tgt = (0.0, 18.0, 11.0); cam_fl = 32.0

    elif t < t_b2:
        # Asep peacefully chilling on haystack ("Dia bahkan belum buka mata.")
        cam_pos = lerp_v((0.0, -4.6, 2.5), (0.0, -3.8, 2.4), smooth(t_rune_end, t_b2, t))
        cam_tgt = (0.0, -0.1, 2.0); cam_fl = 40.0

    # =========================================================================
    # ACT 2: BOSS 2 — METEOR API RAKSASA VS 1 MATA + 1 JARI -> PORTAL GALAKSI!
    # =========================================================================
    elif t < t_eye:
        age = t - t_b2
        u = smooth(t_b2, t_eye, t)
        set_vis(vfx["meteor"], True)
        vfx["meteor"].location = (0.0, lerp(26.0, 18.0, u), lerp(20.0, 12.5, u))
        vfx["meteor"].rotation_euler = (t*0.6, t*0.8, 0)
        lights["sun_d"].color = (1.0, 0.68, 0.34); lights["sun_d"].energy = 5.2
        if age < 1.9:
            cam_pos = (0.0, -5.2, 2.6); cam_tgt = (0.0, 22.0, 14.5); cam_fl = 28.0; shake = 0.04
        else:
            ujang["root"].location = (1.05, -1.65, 0.0); ujang["root"].rotation_euler = (0, 0, 0)
            ujang["arms"]["R"][0].rotation_euler = (2.8, 0, -0.15)
            env["sign"].parent = ujang["arms"]["R"][1]
            env["sign"].location = (0.0, 0.0, -0.15); env["sign"].rotation_euler = (-2.8, 0, 0)
            cam_pos = (0.2, -5.5, 2.1); cam_tgt = (0.2, -0.4, 2.1); cam_fl = 36.0; shake = 0.05

    elif t < t_gal:
        # DEAD SILENCE! Asep opens ONE BLAZING CYAN EYE ("Salah planet.") -> raises ONE GLOWING FINGER!
        age = t - t_eye
        set_vis(vfx["meteor"], True)
        vfx["meteor"].location = (0.0, 18.0, 12.5)
        set_asep_eyes(asep, "one_eye")
        if age < 0.72:
            cam_pos = lerp_v((0.08, -2.55, 2.94), (0.06, -2.30, 2.90), smooth(0, 0.70, age))
            cam_tgt = (0.04, -0.10, 2.70); cam_fl = 56.0; cam_fstop = 2.2
        else:
            asep["arms"]["R"][0].rotation_euler = (1.95, 0, -0.15)
            asep["arms"]["R"][1].rotation_euler = (0.15, 0, 0)
            set_vis(asep["finger_glow"], True)
            set_vis(vfx["shock_rings"][0], True)
            vfx["shock_rings"][0].location = (0.4, -0.35, 2.75)
            vfx["shock_rings"][0].scale = (0.45 + (age-0.72)*2.2, 0.45 + (age-0.72)*2.2, 1.0)
            cam_pos = (0.0, -3.8, 2.25); cam_tgt = (0.0, 2.0, 4.2); cam_fl = 30.0

    elif t < t_b3:
        # DROP 2 HIT!! GIGANTIC SWIRLING BLUE-WHITE STARRY GALAXY PORTAL DOMINATING THE SKY + STARDUST RAIN!
        age = t - t_gal
        set_asep_eyes(asep, "one_eye")
        set_vis(vfx["galaxy"], True)
        set_vis(vfx["spark_grp"], True)
        gs = smooth(0.0, 0.42, age) * 1.35
        vfx["galaxy"].scale = (gs, gs, 1.0)
        vfx["galaxy"].rotation_euler = (math.pi*0.46, age*0.35, 0)
        if age < 0.45:
            set_vis(vfx["pillar"], True)
            vfx["pillar"].location = (0.0, -0.1, 2.0)
            vfx["pillar"].rotation_euler = (-0.52, 0, 0)
        for sp, ang, rad, hz in vfx["sparks"]:
            sp.location = (math.cos(ang)*rad*2.2, 6.0 + math.sin(ang)*5.0, max(0.3, (12.0 - age*2.0 + hz) % 13.0))
        lights["aura_d"].energy = 1600.0; lights["aura_d"].color = (0.42, 0.72, 1.0)
        comp["lens"].inputs["Dispersion"].default_value = 0.032 * math.exp(-age*2.4) + 0.004
        if age < 0.09: comp["impact_fac"].default_value = 1.0
        shake = 0.12 * math.exp(-age*2.0)
        if age < 6.4:
            cam_pos = lerp_v((0.0, -5.8, 2.6), (0.0, -6.8, 2.9), smooth(0, 6.0, age))
            cam_tgt = (0.0, 18.0, 11.5); cam_fl = 26.0; cam_fstop = 4.0
        else:
            cam_pos = (0.06, -1.92, 2.62); cam_tgt = (0.02, -0.05, 2.32); cam_fl = 58.0; cam_fstop = 2.0

    # =========================================================================
    # ACT 3: BOSS 3 — RAKSASA AKHIR DUNIA VS 1 JENTIKAN JERAMI!
    # =========================================================================
    elif t < t_stand:
        age = t - t_b3
        u = smooth(t_b3, t_b3 + 2.0, t)
        sky["sky_eclipse_fac"].default_value = u
        sky["bg_strength"].default_value = lerp(1.35, 1.05, u)
        lights["sun_d"].energy = lerp(4.6, 2.6, u)
        lights["sun_d"].color = (1.0, 0.72, 0.45)
        set_vis(boss3["root"], True)
        boss3["root"].location = (0.0, 46.0, lerp(-16.0, -1.5, u))
        boss3["mouth"].scale = (1.0, 1.0, 0.3 + lip.get("raksasa", 0.0)*1.4)
        shake = 0.07 * math.sin(t*18.0) * (1.0 - smooth(2.0, 4.0, age))
        cam_pos = lerp_v((0.0, -4.8, 2.4), (0.0, -6.2, 2.7), smooth(t_b3, t_stand, t))
        cam_tgt = (0.0, 42.0, 15.5)
        cam_fl = 28.0; cam_fstop = 4.0

    elif t < t_al3:
        age = t - t_stand
        sky["sky_eclipse_fac"].default_value = 1.0
        lights["sun_d"].energy = 2.8; lights["sun_d"].color = (1.0, 0.72, 0.45)
        set_vis(boss3["root"], True); boss3["root"].location = (0.0, 46.0, -1.5)
        set_vis(vfx["spark_grp"], True)
        asep["root"].location = (0.0, -1.55, 0.0)
        asep["root"].rotation_euler = (0.0, 0.0, math.pi)
        asep["head"].rotation_euler = (-0.12, 0.0, 0.0)
        asep["arms"]["L"][0].rotation_euler = (0.15, 0, 0.15); asep["arms"]["L"][1].rotation_euler = (0.1, 0, 0)
        asep["arms"]["R"][0].rotation_euler = (0.15, 0, -0.15); asep["arms"]["R"][1].rotation_euler = (0.1, 0, 0)
        asep["legs"][0].rotation_euler = (0, 0, 0); asep["legs"][1].rotation_euler = (0, 0, 0)
        set_asep_eyes(asep, "both_open")
        for sp, ang, rad, hz in vfx["sparks"]:
            sp.location = (math.cos(ang)*rad*0.8, -1.55 + math.sin(ang)*rad*0.8, (hz*0.4 + age*3.5) % 4.5)
        if age < 1.15:
            cam_pos = (0.0, -3.15, 0.60); cam_tgt = (0.0, -1.55, 0.45); cam_fl = 42.0; shake = 0.08*math.exp(-age*3.0)
        else:
            cam_pos = (0.0, -4.6, 1.90); cam_tgt = (0.0, 42.0, 14.5); cam_fl = 28.0

    elif t < t_flick:
        age = t - t_al3
        dur = max(0.5, t_flick - t_al3)
        sky["sky_eclipse_fac"].default_value = 1.0
        lights["sun_d"].energy = 3.0
        set_vis(boss3["root"], True); boss3["root"].location = (0.0, 46.0, -1.5)
        set_vis(vfx["spark_grp"], True)
        asep["root"].location = (0.0, -1.55, 0.0); asep["root"].rotation_euler = (0.0, 0.0, math.pi)
        asep["legs"][0].rotation_euler = (0, 0, 0); asep["legs"][1].rotation_euler = (0, 0, 0)
        set_asep_eyes(asep, "both_open")
        for sp, ang, rad, hz in vfx["sparks"]:
            sp.location = (math.cos(ang+t*0.6)*rad*1.2, -1.4 + math.sin(ang+t*0.6)*rad*1.2, 0.6 + hz*0.7 + math.sin(t*3+ang)*0.25)

        if age < dur * 0.55:
            cam_pos = (0.0, 0.25, 1.85); cam_tgt = (0.0, -1.55, 1.80); cam_fl = 56.0; cam_fstop = 2.0
        else:
            # ICONIC MACRO CLOSE-UP: Glowing Golden Straw poised right in foreground center vs Colossal Titan towering behind!
            set_vis(asep["mouth_straw"], False)
            set_vis(vfx["hero_straw"], True)
            vfx["hero_straw"].location = (0.78, -0.55, 2.02)
            vfx["hero_straw"].rotation_euler = (0.18, 0.28, 0.0)
            vfx["hero_straw"].scale = (1.35, 1.35, 1.35)
            asep["arms"]["R"][0].rotation_euler = (1.55, 0, -0.1)
            cam_pos = (1.02, -1.55, 1.82); cam_tgt = (0.15, 16.0, 6.2); cam_fl = 42.0; cam_fstop = 2.4
            cam_d.dof.focus_distance = 1.05

    elif t < t_crater:
        # DROP 3 NUCLEAR CLIMAX!! DOUBLE BLINDING GOLDEN SHOCKWAVE RINGS + TITAN BLASTED ACROSS SKY!
        age = t - t_flick
        sky["sky_eclipse_fac"].default_value = max(0.25, 1.0 - age*0.30)
        lights["sun_d"].energy = 3.6
        set_vis(boss3["root"], True)
        boss3["root"].location = (0.0, 46.0 + age*14.0, -1.5 + age*16.0)
        boss3["root"].rotation_euler = (age*2.2, age*1.8, age*1.4)
        set_vis(vfx["spark_grp"], True)
        for si, sr in enumerate(vfx["shock_rings"]):
            set_vis(sr, True)
            s_rad = 0.8 + max(0, age - si*0.14) * 11.0
            sr.location = (0.0, 3.0 + age*4.5, 3.2)
            sr.rotation_euler = (math.pi*0.5, 0, 0)
            sr.scale = (s_rad, s_rad, 1.0)
        for sp, ang, rad, hz in vfx["sparks"]:
            r_out = 1.5 + rad + age * 10.0
            sp.location = (math.cos(ang)*r_out, 2.0 + math.sin(ang)*r_out*0.5, 2.5 + (hz - 3.0)*age*2.2)
        asep["root"].location = (0.0, -1.55, 0.0); asep["root"].rotation_euler = (0.0, 0.0, math.pi)
        asep["arms"]["R"][0].rotation_euler = (1.75, 0, -0.1)
        set_asep_eyes(asep, "both_open")
        lights["aura_d"].energy = 2600.0; lights["aura_d"].color = (1.0, 0.90, 0.52)
        comp["lens"].inputs["Dispersion"].default_value = 0.044 * math.exp(-age*2.2) + 0.005
        if age < 0.11: comp["impact_fac"].default_value = 1.0
        shake = 0.20 * math.exp(-age*1.6)
        cam_pos = (0.0, -5.6, 2.1); cam_tgt = (0.0, 22.0, 10.5); cam_fl = 24.0; cam_fstop = 4.0

    elif t < t_flip:
        # EPIC STRATOSPHERE SHOT ABOVE SEA OF CLOUDS: GIANT CLOUD-PARTING CRATER + GOLDEN FIREWORKS!
        age = t - t_crater
        set_vis(env["root"], False)
        set_vis(asep["root"], False)
        set_vis(ujang["root"], False)
        set_vis(env["sign"], False)
        set_vis(env["cloud_crater"], True)
        set_vis(vfx["spark_grp"], True)
        sky["sky_eclipse_fac"].default_value = 0.30
        lights["sun_d"].energy = 4.5; lights["sun_d"].color = (1.0, 0.84, 0.58)
        env["cloud_crater"].scale = (1.0 + age*0.14, 1.0 + age*0.14, 1.0)
        for sp, ang, rad, hz in vfx["sparks"]:
            sp.location = (math.cos(ang)*rad*1.4, math.sin(ang)*rad*1.4, 44.0 + ((hz*1.5 + age*7.5) % 16.0))
        lights["aura_l"].location = (0, 0, 46.0); lights["aura_d"].energy = 3200.0
        cam_pos = lerp_v((0.0, -18.0, 56.0), (0.0, -22.0, 61.0), smooth(0, 3.8, age))
        cam_tgt = (0.0, 0.0, 45.0); cam_fl = 30.0; cam_fstop = 5.6

    elif t < t_sorry:
        age = t - t_flip
        fu = smooth(0.0, 1.25, age)
        set_vis(vfx["spark_grp"], True)
        for sp, ang, rad, hz in vfx["sparks"]:
            sp.location = (math.cos(ang)*rad*1.6, math.sin(ang)*rad*1.6, max(0.2, 8.5 - ((age*1.4 + hz) % 8.5)))
        if age < 1.25:
            asep["root"].location = (0.0, lerp(-1.5, -0.35, fu), 1.15 + math.sin(fu*math.pi)*2.4)
            asep["root"].rotation_euler = (lerp(0.0, math.tau + 0.36, fu), 0.0, 0.0)
        cam_pos = (0.0, -5.8, 2.4); cam_tgt = (0.0, -0.1, 1.95); cam_fl = 36.0

    elif t < t_shush:
        age = t - t_sorry
        set_vis(boss3["root"], True)
        boss3["root"].location = (0.0, 46.0, lerp(-16.5, -10.5, smooth(0, 0.55, age)))
        boss3["mouth"].scale = (0.4, 1.0, 0.3)
        cam_pos = (0.0, -3.5, 2.3); cam_tgt = (0.0, 44.0, 13.5); cam_fl = 34.0

    elif t < t_bridge:
        ujang["root"].location = (0.0, -2.1, 0.0); ujang["root"].rotation_euler = (0, 0, 0)
        ujang["arms"]["R"][0].rotation_euler = (1.65, 0.0, 0.45)
        cam_pos = (0.0, -3.75, 1.62); cam_tgt = (0.0, -2.1, 1.58); cam_fl = 56.0; cam_fstop = 2.0

    else:
        # SEAMLESS INFINITE LOOP BRIDGE -> matches Frame 0 IDENTICALLY!
        u = smooth(t_bridge, t_end, t)
        cam_pos = lerp_v((0.08, -3.10, 3.05), (0.08, -2.65, 2.95), u)
        cam_tgt = (0.0, -0.10, 2.68)
        cam_fl = lerp(46.0, 54.0, u); cam_fstop = 2.4

    # Apply procedural decaying cinema camera shake on bass/impact beats!
    if shake > 1e-4:
        cam_pos = (
            cam_pos[0] + math.sin(frame * 13.7) * shake,
            cam_pos[1],
            cam_pos[2] + math.cos(frame * 17.3) * shake * 0.85,
        )

    cam.location = cam_pos
    cam_d.lens = cam_fl
    cam_d.dof.aperture_fstop = cam_fstop
    if cam_d.dof.focus_distance <= 0.1 or abs(t - t_flick) > 2.5:
        cam_d.dof.focus_distance = max(0.4, (Vector(cam_tgt) - Vector(cam_pos)).length)
    look_at(cam, cam_tgt)


def load_lipsync(csv_path):
    out = []
    if not csv_path.is_file():
        return out
    with open(csv_path, newline="") as f:
        r = csv.DictReader(f)
        for row in r:
            out.append({
                "asep": float(row.get("asep_mouth", 0)),
                "ujang": float(row.get("ujang_mouth", 0)),
                "pendekar": float(row.get("pendekar_mouth", 0)),
                "raksasa": float(row.get("raksasa_mouth", 0)),
            })
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["keyframes", "render"], required=True)
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--start-frame", type=int, default=0)
    ap.add_argument("--end-frame", type=int, default=-1)
    args = ap.parse_args(argv)

    tl = json.loads((AUDIO_DIR / "timeline_aura.json").read_text())
    B = tl["beats"]
    fps = int(tl.get("fps", 24))
    total_frames = int(tl.get("total_frames_24fps", int(round(tl["total_duration"] * fps))))
    lips = load_lipsync(AUDIO_DIR / "lipsync_aura.csv")

    H = args.width * 16 // 9
    S = build_director_scene(width=args.width, height=H, fps=fps, samples=args.samples)
    scene = S["scene"]

    # Save reusable master Blender file to Assets/Blender/ so user has full editable project!
    blend_path = SCRIPT_DIR / "Asep_Aura_Master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"[BLEND SAVED] {blend_path}", flush=True)

    if args.mode == "keyframes":
        QC_DIR.mkdir(parents=True, exist_ok=True)
        shots = [
            ("01_HookAsepNap", 0.55),
            ("02_HookSkyBeam", 2.25),
            ("03_Boss1Pendekar", B["boss1_start"] + 1.5),
            ("04_SwordOnStraw", B["sword_clash"] + 0.30),
            ("05_MagicRuneTop", B["magic_circle"] + 0.85),
            ("06_Boss2Meteor", B["boss2_meteor"] - 1.2),
            ("07_AsepOneEye", B["asep_eye"] + 0.35),
            ("08_GalaxyPortal", B["galaxy_portal"] + 1.35),
            ("09_Boss3Titan", B["boss3_titan"] + 2.4),
            ("10_MacroStrawFlick", B["straw_flick"] - 0.55),
            ("11_FlickShockwave", B["straw_flick"] + 0.65),
            ("12_CloudCrater", B["straw_flick"] + 3.4),
        ]
        t0 = time.perf_counter()
        for name, kt in shots:
            fr = max(0, min(total_frames - 1, int(round(kt * fps))))
            lip = lips[fr] if fr < len(lips) else {}
            scene.frame_set(fr)
            apply_frame(S, fr, kt, B, lip)
            scene.render.filepath = str(QC_DIR / f"KF_{name}.png")
            f0 = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            print(f"[KF] {name} (t={kt:.2f}s, f={fr}) rendered in {time.perf_counter()-f0:.2f}s", flush=True)
        print(f"[KF DONE] 12 keyframes in {time.perf_counter()-t0:.2f}s", flush=True)
        return

    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    sf = max(0, args.start_frame)
    ef = total_frames if args.end_frame < 0 else min(total_frames, args.end_frame)
    t0 = time.perf_counter()
    for fr in range(sf, ef):
        out_png = FRAMES_DIR / f"f_{fr:05d}.png"
        if out_png.is_file() and out_png.stat().st_size > 10000:
            continue # resumable checkpoint!
        kt = fr / float(fps)
        lip = lips[fr] if fr < len(lips) else {}
        scene.frame_set(fr)
        apply_frame(S, fr, kt, B, lip)
        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        if fr == sf or fr % 48 == 0 or fr == ef - 1:
            el = time.perf_counter() - t0
            done = fr - sf + 1
            print(f"[RENDER] f={fr+1}/{ef} ({done/max(0.1,el):.2f} fps, elapsed={el:.1f}s)", flush=True)


if __name__ == "__main__":
    main()
