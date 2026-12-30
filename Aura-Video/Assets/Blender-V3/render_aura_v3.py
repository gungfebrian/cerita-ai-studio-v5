"""
Blender 5.3.1 (Apple Silicon Metal) — AURA-VIDEO V3: "ASEP: AURA JOMOK ATAP LANGIT"
100% Cross-Division Locked Pipeline:
  - Division 1 Audio/Lip-Sync: reads `Assets/Audio-V3/timeline_aura_v3.json` + `lipsync_aura_v3.csv` (24 fps)
  - Division 2 Choreography Bible: 1:1 Dialogue <-> Pose <-> Prop <-> Camera lock across L01..L18 & VFX_01..VFX_03
  - Division 3 Rig & Props (`V3-Bible/rig_and_props_v3.py`):
      * Tear-free sculpted giant cartoon gyatt on Asep (`sculpt_cartoon_gyatt`)
      * 6 Blender 5.3.1 Slotted Jomok Actions (`Jomok_SideLounge`, `Jomok_BackhandSwat`,
        `Jomok_LookBackGlare`, `Jomok_SandalThrow`, `Jomok_HipSnapClimax`, `Dedi_PoleCling`)
      * Real 3D Animated Mouth Lip-Sync (`attach_lipsync_mouth` + `set_mouth_open`) on Asep, Dedi, Alien +
        pulsing Titan Vocal Grille + pulsing Alien Walkie-Talkie LED
      * Real sculpted 3D Indonesian Sandal Jepit Swallow biru-putih pair (`build_sandal_jepit_3d`)
"""
import argparse
import csv
import json
import math
import random
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

AURA_ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video")
sys.path.insert(0, str(AURA_ROOT / "V3-Bible"))
import rig_and_props_v3 as rp  # noqa: E402

ASSETS = AURA_ROOT / "Assets"
MODELS_DIR = ASSETS / "CC0-Models"
HDRI_DIR = ASSETS / "HDRI"
PBR_DIR = ASSETS / "PBR-Textures"
AUDIO_V3 = ASSETS / "Audio-V3"
OUT_V3 = AURA_ROOT / "Output-V3"
QC_V3 = OUT_V3 / "QC"
FRAMES_V3 = OUT_V3 / "frames"


def clamp01(x): return max(0.0, min(1.0, x))
def lerp(a, b, t): return a + (b - a) * t
def smooth(e0, e1, x):
    if e1 == e0: return 0.0 if x < e0 else 1.0
    t = clamp01((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)
def lerp_v(a, b, t): return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def set_vis(obj, vis):
    obj.hide_render = not vis
    obj.hide_viewport = not vis
    for ch in obj.children:
        if "Backpack" in ch.name and "Asep" in obj.name:
            ch.hide_render = True
            ch.hide_viewport = True
            continue
        set_vis(ch, vis)


def make_empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    em = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(em)
    em.location = loc; em.rotation_euler = rot
    if parent: em.parent = parent
    return em


def look_at(cam, target, roll=0.0):
    d = Vector(target) - cam.location
    e = d.to_track_quat('-Z', 'Y').to_euler()
    e.rotate_axis('Z', roll)
    cam.rotation_euler = e


def import_glb_under_root(filepath, root_name, scale=1.0, hide_substrings=()):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(filepath), import_pack_images=True, import_shading='NORMALS', bone_heuristic='BLENDER')
    new_objs = [o for o in bpy.data.objects if o not in before]
    root = make_empty(root_name)
    arm = None
    for o in new_objs:
        if o.type == 'ARMATURE' and arm is None:
            arm = o
        if o.parent is None:
            o.parent = root
        if any(sub in o.name for sub in hide_substrings):
            o.hide_render = True
            o.hide_viewport = True
    root.scale = (scale, scale, scale)
    return root, arm, new_objs


def load_kaykit_actions(glb_path):
    before_o = set(bpy.data.objects)
    before_a = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    for a in bpy.data.actions:
        if a not in before_a:
            a.use_fake_user = True
    for o in list(bpy.data.objects):
        if o not in before_o:
            bpy.data.objects.remove(o, do_unlink=True)


def play_base_action(armature, action_name, frame_in_clip):
    """Evaluates standard KayKit/Quaternius action on BaseTrack (mutes JomokOverlay if present)."""
    if armature is None or action_name not in bpy.data.actions:
        return
    rp.apply_jomok_pose_overlay(armature, "OFF")
    act = bpy.data.actions[action_name]
    ad = armature.animation_data or armature.animation_data_create()
    ad.action = None
    base_tr = None
    for tr in ad.nla_tracks:
        if tr.name != "JomokOverlay":
            base_tr = tr
            break
    if base_tr is None:
        base_tr = ad.nla_tracks.new()
        base_tr.name = "BaseTrack"
    base_tr.mute = False
    st = base_tr.strips[0] if len(base_tr.strips) > 0 else None
    if st is None or st.action != act:
        for old in list(base_tr.strips):
            base_tr.strips.remove(old)
        st = base_tr.strips.new(action_name, -100, act)
        st.frame_end = 10000
        if hasattr(act, "slots") and hasattr(st, "action_slot"):
            for sl in act.slots:
                if sl.target_id_type == 'OBJECT':
                    st.action_slot = sl
                    break
        st.use_animated_time = True
        st.use_animated_influence = False
        st.extrapolation = 'HOLD'
    fr0, fr1 = act.frame_range
    span = max(1.0, fr1 - fr0)
    st.strip_time = fr0 + (float(frame_in_clip) % span)


def make_pbr_mat(name, diff_path, rough_path, nor_path, uv_scale=4.0, tint=(0.45, 0.48, 0.56)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    img_d = bpy.data.images.load(str(diff_path), check_existing=True)
    td = nt.nodes.new("ShaderNodeTexImage"); td.image = img_d
    nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs["B"].default_value = (*tint, 1.0)
    nt.links.new(td.outputs["Color"], mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    img_r = bpy.data.images.load(str(rough_path), check_existing=True)
    img_r.colorspace_settings.name = 'Non-Color'
    tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = img_r
    nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
    nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])

    img_n = bpy.data.images.load(str(nor_path), check_existing=True)
    img_n.colorspace_settings.name = 'Non-Color'
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img_n
    nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.85
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def mat_solid(name, color, rough=0.45, metal=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color[:3], 1.0)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    return mat


def mat_em(name, color, strength=14.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color[:3], 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat, em.inputs["Strength"]


def mat_fresnel_aura(name, core_col, rim_col, rim_str=14.0, r0=0.68, r1=0.94):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.40
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = r0; ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = r1; ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    core = nt.nodes.new("ShaderNodeBsdfPrincipled")
    core.inputs["Base Color"].default_value = (*core_col, 1.0)
    core.inputs["Roughness"].default_value = 0.32
    core.inputs["Metallic"].default_value = 0.82
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rim_col, 1.0); em.inputs["Strength"].default_value = rim_str
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(core.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def mat_magma_meteor():
    mat = bpy.data.materials.new("Mat_MagmaMeteor")
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs["Scale"].default_value = 5.5
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position = 0.14; ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    rock = nt.nodes.new("ShaderNodeBsdfPrincipled")
    rock.inputs["Base Color"].default_value = (0.04, 0.025, 0.02, 1.0); rock.inputs["Roughness"].default_value = 0.88
    lava = nt.nodes.new("ShaderNodeEmission")
    lava.inputs["Color"].default_value = (1.0, 0.24, 0.02, 1.0); lava.inputs["Strength"].default_value = 15.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(rock.outputs["BSDF"], mix.inputs[1])
    nt.links.new(lava.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def mat_accretion_disc():
    """Single fast-Metal DITHERED Gargantua accretion disc (Detail=3.0 -> fast 0.9s/f even in Act 2!)."""
    mat = bpy.data.materials.new("Mat_BlackHoleDisc")
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"): mat.surface_render_method = 'DITHERED'
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1, -1, 0); mp.inputs["Scale"].default_value = (2, 2, 1)
    grad = nt.nodes.new("ShaderNodeTexGradient"); grad.gradient_type = 'QUADRATIC_SPHERE'
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.noise_dimensions = '4D'
    noise.inputs["Scale"].default_value = 5.0; noise.inputs["Detail"].default_value = 3.0; noise.inputs["Distortion"].default_value = 3.2

    ring = nt.nodes.new("ShaderNodeValToRGB")
    ring.color_ramp.elements[0].position = 0.06; ring.color_ramp.elements[0].color = (0, 0, 0, 1)
    r1 = ring.color_ramp.elements.new(0.28); r1.color = (1, 1, 1, 1)
    r2 = ring.color_ramp.elements.new(0.62); r2.color = (1, 1, 1, 1)
    ring.color_ramp.elements[3].position = 0.78; ring.color_ramp.elements[3].color = (0, 0, 0, 1)

    col = nt.nodes.new("ShaderNodeValToRGB")
    col.color_ramp.elements[0].position = 0.22; col.color_ramp.elements[0].color = (0.55, 0.02, 0.01, 1)
    c1 = col.color_ramp.elements.new(0.55); c1.color = (1.0, 0.28, 0.02, 1)
    col.color_ramp.elements[2].position = 0.84; col.color_ramp.elements[2].color = (1.0, 0.82, 0.34, 1)

    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 9.5
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(grad.outputs["Fac"], ring.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], col.inputs["Fac"])
    nt.links.new(col.outputs["Color"], em.inputs["Color"])
    nt.links.new(ring.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat, noise


def setup_world_dual_path(scene):
    world = bpy.data.worlds.new("ProStudioDualWorldV3")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    imgs = {
        "sunset": bpy.data.images.load(str(HDRI_DIR / "the_sky_is_on_fire_2k.hdr"), check_existing=True),
        "neon": bpy.data.images.load(str(HDRI_DIR / "shanghai_bund_2k.hdr"), check_existing=True),
        "cosmic": bpy.data.images.load(str(HDRI_DIR / "rogland_moonlit_night_2k.hdr"), check_existing=True),
    }
    env.image = imgs["sunset"]
    bg_ibl = nt.nodes.new("ShaderNodeBackground"); bg_ibl.inputs["Strength"].default_value = 0.45
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg_ibl.inputs["Color"])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
    sky_ramp.color_ramp.elements[0].position = 0.0; sky_ramp.color_ramp.elements[0].color = (0.38, 0.14, 0.06, 1)
    el_m = sky_ramp.color_ramp.elements.new(0.18); el_m.color = (0.06, 0.07, 0.18, 1)
    sky_ramp.color_ramp.elements[2].position = 0.55; sky_ramp.color_ramp.elements[2].color = (0.012, 0.015, 0.045, 1)
    nt.links.new(sep.outputs["Z"], sky_ramp.inputs["Fac"])

    cld_mp = nt.nodes.new("ShaderNodeMapping"); cld_mp.inputs["Scale"].default_value = (2.8, 2.8, 7.5)
    cld_noise = nt.nodes.new("ShaderNodeTexNoise"); cld_noise.noise_dimensions = '4D'
    cld_noise.inputs["Scale"].default_value = 2.6; cld_noise.inputs["Detail"].default_value = 4.5
    cld_noise.inputs["Roughness"].default_value = 0.62
    cld_ramp = nt.nodes.new("ShaderNodeValToRGB")
    cld_ramp.color_ramp.elements[0].position = 0.46; cld_ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    cld_ramp.color_ramp.elements[1].position = 0.78; cld_ramp.color_ramp.elements[1].color = (0.55, 0.55, 0.55, 1)
    cld_col = nt.nodes.new("ShaderNodeRGB"); cld_col.outputs[0].default_value = (0.68, 0.28, 0.14, 1)
    mix_cld = nt.nodes.new("ShaderNodeMix"); mix_cld.data_type = 'RGBA'
    nt.links.new(tc.outputs["Generated"], cld_mp.inputs["Vector"])
    nt.links.new(cld_mp.outputs["Vector"], cld_noise.inputs["Vector"])
    nt.links.new(cld_noise.outputs["Fac"], cld_ramp.inputs["Fac"])
    nt.links.new(cld_ramp.outputs["Color"], mix_cld.inputs["Factor"])
    nt.links.new(sky_ramp.outputs["Color"], mix_cld.inputs["A"])
    nt.links.new(cld_col.outputs[0], mix_cld.inputs["B"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 140.0
    st_ramp = nt.nodes.new("ShaderNodeValToRGB")
    st_ramp.color_ramp.elements[0].position = 0.0; st_ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    st_ramp.color_ramp.elements[1].position = 0.075; st_ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    st_gain = nt.nodes.new("ShaderNodeMath"); st_gain.operation = 'MULTIPLY'; st_gain.inputs[1].default_value = 0.65
    mix_st = nt.nodes.new("ShaderNodeMix"); mix_st.data_type = 'RGBA'; mix_st.blend_type = 'ADD'
    mix_st.inputs["B"].default_value = (0.85, 0.92, 1.0, 1.0)
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], st_ramp.inputs["Fac"])
    nt.links.new(st_ramp.outputs["Color"], st_gain.inputs[0])
    nt.links.new(st_gain.outputs["Value"], mix_st.inputs["Factor"])
    nt.links.new(mix_cld.outputs["Result"], mix_st.inputs["A"])

    bg_cam = nt.nodes.new("ShaderNodeBackground"); bg_cam.inputs["Strength"].default_value = 1.0
    nt.links.new(mix_st.outputs["Result"], bg_cam.inputs["Color"])

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_w = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_w.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_w.inputs[2])
    nt.links.new(mix_w.outputs["Shader"], out.inputs["Surface"])

    return {
        "env": env, "imgs": imgs, "ibl_str": bg_ibl.inputs["Strength"],
        "sky_els": sky_ramp.color_ramp.elements, "cld_col": cld_col.outputs[0],
        "cld_w": cld_noise.inputs["W"], "star_gain": st_gain.inputs[1],
    }


def setup_v3_compositor(scene):
    ng = bpy.data.node_groups.new("AuraV3Comp", "CompositorNodeTree")
    scene.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    out = ng.nodes.new("NodeGroupOutput")
    nodes, links = ng.nodes, ng.links

    rl = nodes.new("CompositorNodeRLayers")

    bloom = nodes.new("CompositorNodeGlare")
    bloom.inputs["Type"].default_value = "Bloom"
    bloom.inputs["Quality"].default_value = "High"
    bloom.inputs["Threshold"].default_value = 1.45
    bloom.inputs["Strength"].default_value = 0.36
    bloom.inputs["Size"].default_value = 0.56

    streaks = nodes.new("CompositorNodeGlare")
    streaks.inputs["Type"].default_value = "Streaks"
    streaks.inputs["Quality"].default_value = "High"
    streaks.inputs["Threshold"].default_value = 6.0
    streaks.inputs["Strength"].default_value = 0.32
    streaks.inputs["Streaks"].default_value = 2
    streaks.inputs["Fade"].default_value = 0.86

    lens = nodes.new("CompositorNodeLensdist")
    lens.inputs["Distortion"].default_value = -0.006
    lens.inputs["Dispersion"].default_value = 0.003
    if "Fit" in lens.inputs: lens.inputs["Fit"].default_value = True

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0.01, 0.01, 0.03, 1)
    ramp.color_ramp.elements[1].position = 0.34; ramp.color_ramp.elements[1].color = (1.0, 0.94, 0.84, 1)

    mix = nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    mix.inputs["Factor"].default_value = 0.0

    links.new(rl.outputs["Image"], bloom.inputs["Image"])
    links.new(bloom.outputs["Image"], streaks.inputs["Image"])
    links.new(streaks.outputs["Image"], lens.inputs["Image"])
    links.new(lens.outputs["Image"], ramp.inputs[0])
    links.new(lens.outputs["Image"], mix.inputs["A"])
    links.new(ramp.outputs[0], mix.inputs["B"])
    links.new(mix.outputs["Result"], out.inputs[0])
    return {"lens": lens, "impact": mix.inputs["Factor"]}


def load_v3_lipsync_csv(csv_path: Path):
    data = {}
    if not csv_path.is_file():
        return data
    with csv_path.open("r", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            fr = int(row["frame"])
            data[fr] = {k: float(row.get(k, 0.0)) for k in ("asep", "dedi", "alien_cmd", "titan", "radio")}
    return data


def build_v3_scene(width=1080, height=1920, fps=24, samples=16):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = width; scene.render.resolution_y = height
    scene.render.resolution_percentage = 100; scene.render.fps = fps
    scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.compression = 15
    scene.eevee.taa_render_samples = samples
    scene.eevee.use_raytracing = True
    scene.render.use_motion_blur = True; scene.render.motion_blur_shutter = 0.36
    scene.view_settings.view_transform = 'AgX'
    for lk in ('AgX - High Contrast', 'AgX - Punchy', 'None'):
        try: scene.view_settings.look = lk; break
        except TypeError: continue
    scene.view_settings.exposure = -0.04

    world = setup_world_dual_path(scene)
    comp = setup_v3_compositor(scene)

    # Load KayKit base animations + bake all 6 Division 3 Slotted Jomok Actions!
    load_kaykit_actions(MODELS_DIR / "Rig_Medium_Simulation.glb")
    load_kaykit_actions(MODELS_DIR / "Rig_Medium_General.glb")
    load_kaykit_actions(MODELS_DIR / "Rig_Medium_MovementBasic.glb")
    rp.create_all_jomok_actions()

    # --- 1. ROOFTOP OUTPOST SET ---
    env = make_empty("ENV_Rooftop")
    mat_conc = make_pbr_mat("Mat_RoofConcrete", PBR_DIR/"concrete_diff.jpg", PBR_DIR/"concrete_rough.jpg", PBR_DIR/"concrete_nor.jpg", uv_scale=4.5, tint=(0.36, 0.38, 0.48))
    mat_wood = make_pbr_mat("Mat_RoofWood", PBR_DIR/"wood_diff.jpg", PBR_DIR/"wood_rough.jpg", PBR_DIR/"wood_nor.jpg", uv_scale=2.2, tint=(0.56, 0.42, 0.34))
    mat_dark_metal = mat_solid("Mat_RailMetal", (0.06, 0.07, 0.10), rough=0.35, metal=0.85)
    mat_pillow = mat_solid("Mat_Pillow", (0.14, 0.22, 0.36), rough=0.82, metal=0.0)
    mat_skyline = mat_solid("Mat_SkylineTower", (0.025, 0.030, 0.055), rough=0.6, metal=0.2)
    mat_win_warm, _ = mat_em("Mat_WinWarm", (1.0, 0.72, 0.32), strength=2.6)
    mat_win_cyan, _ = mat_em("Mat_WinCyan", (0.28, 0.82, 1.0), strength=2.2)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -0.35))
    deck = bpy.context.active_object; deck.name = "RoofDeck"; deck.scale = (14.0, 14.0, 0.7); bpy.ops.object.transform_apply(scale=True)
    deck.data.materials.append(mat_conc); deck.parent = env

    for px, py, sx, sy in [(0, 6.6, 14.2, 0.5), (-6.8, 0, 0.5, 13.5), (6.8, 0, 0.5, 13.5)]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, 0.42))
        w = bpy.context.active_object; w.scale = (sx, sy, 0.85); bpy.ops.object.transform_apply(scale=True)
        w.data.materials.append(mat_conc); w.parent = env

    # Wooden Lounger + Navy Pillow
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.10, 0.25, 0.34))
    lounger = bpy.context.active_object; lounger.name = "AsepLounger"; lounger.scale = (2.55, 1.15, 0.22); bpy.ops.object.transform_apply(scale=True)
    lounger.data.materials.append(mat_wood); lounger.parent = env
    for lx, ly in [(-1.02, -0.22), (1.22, -0.22), (-1.02, 0.72), (1.22, 0.72)]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lx, ly, 0.14))
        lg = bpy.context.active_object; lg.scale = (0.10, 0.10, 0.28); bpy.ops.object.transform_apply(scale=True)
        lg.data.materials.append(mat_dark_metal); lg.parent = env
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.88, 0.25, 0.49))
    pil = bpy.context.active_object; pil.name = "AsepPillow"; pil.scale = (0.58, 0.74, 0.16); bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.modifier_add(type='BEVEL'); pil.modifiers["Bevel"].width = 0.06; pil.modifiers["Bevel"].segments = 3
    pil.data.materials.append(mat_pillow); pil.parent = env

    # Side Crate + Es Kopi + Detailed Alien Walkie-Talkie with dynamic RMS pulsing screen & beacon!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.78, -0.10, 0.26))
    crate = bpy.context.active_object; crate.name = "SideCrate"; crate.scale = (0.72, 0.64, 0.52); bpy.ops.object.transform_apply(scale=True)
    crate.data.materials.append(mat_wood); crate.parent = env

    kopi_root, _, _ = import_glb_under_root(MODELS_DIR / "EsKopi.glb", "Prop_EsKopi", scale=0.72)
    kopi_root.location = (1.62, -0.16, 0.52); kopi_root.parent = env

    radio = make_empty("Prop_AlienRadio", loc=(1.92, -0.08, 0.52), rot=(0, 0, -0.35), parent=env)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.11))
    rb = bpy.context.active_object; rb.scale = (0.14, 0.075, 0.22); bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.modifier_add(type='BEVEL'); rb.modifiers["Bevel"].width = 0.015; rb.modifiers["Bevel"].segments = 2
    rb.data.materials.append(mat_dark_metal); rb.parent = radio
    mat_rscr, rscr_str = mat_em("Mat_RadioScreen", (0.12, 1.0, 0.48), strength=4.5)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.039, 0.155))
    rscr = bpy.context.active_object; rscr.scale = (0.10, 0.008, 0.065); bpy.ops.object.transform_apply(scale=True)
    rscr.data.materials.append(mat_rscr); rscr.parent = radio
    mat_grille = mat_solid("Mat_Grille", (0.02, 0.025, 0.03), rough=0.5, metal=0.9)
    for gi in range(3):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.039, 0.055 + gi*0.022))
        gr = bpy.context.active_object; gr.scale = (0.095, 0.008, 0.010); bpy.ops.object.transform_apply(scale=True)
        gr.data.materials.append(mat_grille); gr.parent = radio
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.007, depth=0.26, location=(0.045, 0.0, 0.34))
    rant = bpy.context.active_object; rant.data.materials.append(mat_dark_metal); rant.parent = radio
    mat_rtip, rtip_str = mat_em("Mat_RadioTip", (0.14, 1.0, 0.50), strength=6.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.016, location=(0.045, 0.0, 0.475))
    rtip = bpy.context.active_object; rtip.data.materials.append(mat_rtip); rtip.parent = radio

    # CHEKHOV'S 3D INDONESIAN SANDAL JEPIT SWALLOW PAIR! (Actual sculpted Swallow flip-flops!)
    sandal_r = rp.build_sandal_jepit_3d("Prop_SandalSwallow_R", scale=0.72)
    sandal_l = rp.build_sandal_jepit_3d("Prop_SandalSwallow_L", scale=0.72)
    sandal_l.scale = (-0.72, 0.72, 0.72)  # mirrored left foot!

    # Warm Hanging Lantern (far left clear of Dedi)
    lantern = make_empty("Prop_WarmLantern", loc=(-3.55, 0.75, 2.85), parent=env)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.035, depth=3.0, location=(-0.35, 0, -1.4))
    pole = bpy.context.active_object; pole.data.materials.append(mat_dark_metal); pole.parent = lantern
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.025, depth=0.72, location=(0.0, 0, 0.08), rotation=(0, math.pi*0.5, 0))
    arm_p = bpy.context.active_object; arm_p.data.materials.append(mat_dark_metal); arm_p.parent = lantern
    mat_bulb, _ = mat_em("Mat_LanternBulb", (1.0, 0.66, 0.22), strength=7.5)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=(0.30, 0, -0.14))
    bulb = bpy.context.active_object; bulb.data.materials.append(mat_bulb); bulb.parent = lantern

    # Anti-Gravity Floating Props + RELOCATED BOLTED STREETLIGHT POLE FOR DEDI POLE-CLING!
    ac_root, _, _ = import_glb_under_root(MODELS_DIR / "Rooftop_AC.glb", "Prop_AC", scale=1.35)
    ac_root.location = (-4.2, 4.0, 0.35); ac_root.parent = env
    ant_root, _, _ = import_glb_under_root(MODELS_DIR / "Rooftop_Antenna.glb", "Prop_Antenna", scale=2.2)
    ant_root.location = (4.2, 5.2, 0.85); ant_root.parent = env
    # Bolted Streetlight Pole at (-3.10, 2.85, 0.0) so Dedi clings horizontally to it in Act 2!
    stlight_root, _, _ = import_glb_under_root(MODELS_DIR / "Rooftop_Streetlight.glb", "Prop_Streetlight", scale=1.35)
    stlight_root.location = (-3.10, 2.85, 0.0); stlight_root.parent = env

    # 3D City Skyline Silhouette Ring
    rng_s = random.Random(77)
    skyline_specs = [
        (-28, 28, 18, 6.5), (-19, 30, 26, 7.0), (-11, 34, 15, 6.0), (-4, 38, 22, 6.5),
        (5, 36, 17, 6.0), (13, 32, 28, 7.5), (22, 28, 20, 6.5), (30, 25, 16, 6.0),
        (-32, 16, 14, 5.5), (32, 15, 15, 5.5),
    ]
    for si, (sx, sy, sh, sw) in enumerate(skyline_specs):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, sy, sh*0.5 - 12.0))
        tw = bpy.context.active_object; tw.name = f"SkyTower_{si}"
        tw.scale = (sw, sw*0.8, sh); bpy.ops.object.transform_apply(scale=True)
        tw.data.materials.append(mat_skyline); tw.parent = env
        wmat = mat_win_warm if si % 2 == 0 else mat_win_cyan
        for wi in range(3):
            wz = -3.0 + wi * 3.8 + rng_s.uniform(-0.6, 0.6)
            if wz < sh - 13.0:
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx + rng_s.uniform(-1.2, 1.2), sy - sw*0.41, wz))
                wp = bpy.context.active_object; wp.scale = (sw*0.48, 0.15, 0.42); bpy.ops.object.transform_apply(scale=True)
                wp.data.materials.append(wmat); wp.parent = env

    # --- 2. PRO CC0 RIGGED CHARACTERS + SCULPTED GIANT CARTOON GYATT + REAL 3D LIP-SYNC MOUTHS! ---
    asep_root, asep_arm, asep_objs = import_glb_under_root(MODELS_DIR / "Protagonist_B.glb", "CHAR_Asep", scale=0.90, hide_substrings=("Backpack",))
    # SCULPT COMICALLY HUGE SMOOTH DOUBLE-CHEEK CARTOON GYATT ON ASEP!
    gyatt_rep = rp.sculpt_cartoon_gyatt(asep_objs, boost_back=0.44, boost_side=0.23, lift=0.055, subdivide=True, hide_backpack=True)
    print(f"[V3 GYATT SCULPT] {gyatt_rep}", flush=True)
    asep_mouth = rp.attach_lipsync_mouth(asep_arm, "head", "asep")

    dedi_root, dedi_arm, _ = import_glb_under_root(MODELS_DIR / "Protagonist_A.glb", "CHAR_Dedi", scale=0.84)
    dedi_mouth = rp.attach_lipsync_mouth(dedi_arm, "head", "dedi")

    alien_root, alien_arm, _ = import_glb_under_root(MODELS_DIR / "SpaceRanger.glb", "CHAR_AlienCmd", scale=0.96)
    alien_mouth = rp.attach_lipsync_mouth(alien_arm, "head", "alien")

    titan_root, titan_arm, _ = import_glb_under_root(MODELS_DIR / "Mech_George.glb", "BOSS_CosmicTitan", scale=3.8)
    titan_aura_mat = mat_fresnel_aura("Mat_TitanCosmicAura", (0.03, 0.02, 0.07), (1.0, 0.68, 0.18), rim_str=13.5, r0=0.68, r1=0.94)
    for o in bpy.data.objects:
        if o.type == 'MESH' and (o.parent == titan_root or (o.parent and o.parent.parent == titan_root)):
            for mi in range(len(o.data.materials)):
                o.data.materials[mi] = titan_aura_mat

    mat_titan_eye, _ = mat_em("Mat_TitanEye", (1.0, 0.88, 0.48), strength=22.0)
    for ex in (-0.28, 0.28):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(ex, -0.45, 5.15))
        te = bpy.context.active_object; te.data.materials.append(mat_titan_eye); te.parent = titan_root
    # Glowing Golden Titan Vocal Grille (pulses 1:1 with Titan's booming voice RMS!)
    mat_titan_vox, titan_vox_str = mat_em("Mat_TitanVocalGrille", (1.0, 0.72, 0.20), strength=4.0)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.48, 4.78))
    tvox = bpy.context.active_object; tvox.name = "Titan_VocalGrille"; tvox.scale = (0.44, 0.08, 0.16); bpy.ops.object.transform_apply(scale=True)
    tvox.data.materials.append(mat_titan_vox); tvox.parent = titan_root

    # Bone-Tracked Golden Eye Glint Star parented directly to Asep's `head` bone (100% dead-center on left pupil!)
    asep_eye_glint = make_empty("VFX_AsepEyeGlint")
    bone_h = asep_arm.data.bones["head"]
    tail_mat = bone_h.matrix_local.copy(); tail_mat.translation = bone_h.tail_local.copy()
    # Protagonist_B left eye rest coordinate in Armature space: (-0.175, -0.485, 1.59) -> right eye (+0.175)
    # Wait: CharLeft is +X! In camera front view (-Y), CharLeft (+X) appears on the viewer's RIGHT!
    eye_local = tail_mat.inverted() @ Vector((0.175, -0.495, 1.595))
    asep_eye_glint.parent = asep_arm; asep_eye_glint.parent_type = 'BONE'; asep_eye_glint.parent_bone = "head"
    asep_eye_glint.location = eye_local
    asep_eye_glint.rotation_euler = bone_h.matrix_local.to_3x3().inverted().to_euler("XYZ")
    mat_gold_glint, _ = mat_em("Mat_GoldGlint", (1.0, 0.84, 0.30), strength=17.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.022, location=(0, 0, 0))
    g1 = bpy.context.active_object; g1.data.materials.append(mat_gold_glint); g1.parent = asep_eye_glint
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    g2 = bpy.context.active_object; g2.scale = (0.42, 0.008, 0.014); bpy.ops.object.transform_apply(scale=True)
    g2.data.materials.append(mat_gold_glint); g2.parent = asep_eye_glint
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    g3 = bpy.context.active_object; g3.scale = (0.014, 0.008, 0.16); bpy.ops.object.transform_apply(scale=True)
    g3.data.materials.append(mat_gold_glint); g3.parent = asep_eye_glint

    # --- 3. UFO ARMADA & SURREAL COSMIC + JOMOK PRISMATIC VFX ---
    ufo_main, _, _ = import_glb_under_root(MODELS_DIR / "UFO_Pancake.glb", "UFO_Flagship", scale=1.22)
    ufo_esc1, _, _ = import_glb_under_root(MODELS_DIR / "Ship_Executioner.glb", "UFO_Escort1", scale=0.68)
    ufo_esc2, _, _ = import_glb_under_root(MODELS_DIR / "Ship_Omen.glb", "UFO_Escort2", scale=0.68)

    em_beam = make_empty("VFX_EmeraldBeam")
    mat_em_core, _ = mat_em("Mat_EmCore", (0.18, 1.0, 0.48), strength=14.0)
    mat_em_outer, _ = mat_em("Mat_EmOuter", (0.04, 0.92, 0.35), strength=6.5)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.14, depth=26.0, location=(0, 0, 13.0))
    ec = bpy.context.active_object; ec.data.materials.append(mat_em_core); ec.parent = em_beam
    for rz, rr in [(1.5, 0.72), (5.0, 0.95), (9.0, 1.15)]:
        bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.032, location=(0, 0, rz))
        er = bpy.context.active_object; er.data.materials.append(mat_em_outer); er.parent = em_beam

    # Fast Single-Disc + Outer Ring Gargantua Black Hole (renders in ~0.85s/frame instead of 3.2s/frame!)
    bh_grp = make_empty("VFX_BlackHole", loc=(0, 20.0, 13.5))
    mat_bh_void, _ = mat_em("Mat_EventHorizon", (0.0, 0.0, 0.0), strength=0.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.9, location=(0, 0, 0))
    eh = bpy.context.active_object; eh.data.materials.append(mat_bh_void); eh.parent = bh_grp
    mat_disc, bh_noise = mat_accretion_disc()
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0, 0, 0), rotation=(math.radians(74), 0, 0))
    disc1 = bpy.context.active_object; disc1.data.materials.append(mat_disc); disc1.parent = bh_grp
    # Crisp glowing torus photon-ring around void (zero extra alpha-raytrace slowdown!)
    mat_photon, _ = mat_em("Mat_PhotonRing", (1.0, 0.56, 0.12), strength=12.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=3.25, minor_radius=0.14, location=(0, -0.1, 0), rotation=(math.radians(90), 0, 0))
    ph_r = bpy.context.active_object; ph_r.data.materials.append(mat_photon); ph_r.parent = bh_grp

    # 6 Jagged Dark Volcanic Magma-Cracked Meteors
    mat_met = mat_magma_meteor()
    mat_tail, _ = mat_em("Mat_MeteorTail", (1.0, 0.28, 0.03), strength=5.5)
    meteors = []
    rng = random.Random(2026)
    for mi in range(6):
        mg = make_empty(f"MeteorGrp_{mi}")
        r_m = rng.uniform(0.65, 1.15)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r_m, location=(0, 0, 0))
        m = bpy.context.active_object; m.data.materials.append(mat_met); m.parent = mg
        for v in m.data.vertices:
            v.co *= rng.uniform(0.78, 1.18)
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=r_m*0.58, radius2=0.02, depth=r_m*4.8, location=(0, r_m*2.0, r_m*2.0), rotation=(math.radians(-45), 0, 0))
        tl_m = bpy.context.active_object; tl_m.data.materials.append(mat_tail); tl_m.parent = mg
        meteors.append((mg, m, rng.uniform(-7.5, 7.5), rng.uniform(11, 22), rng.uniform(13, 24)))

    # 16 Obsidian-Violet Monoliths
    mono_grp = make_empty("VFX_Monoliths")
    mat_mono = mat_fresnel_aura("Mat_Monolith", (0.03, 0.015, 0.07), (0.62, 0.20, 1.0), rim_str=12.0, r0=0.62, r1=0.92)
    monoliths = []
    for k in range(16):
        ang = k * math.tau / 16.0
        rad = rng.uniform(7.5, 16.5)
        hz = rng.uniform(3.5, 14.0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(math.cos(ang)*rad, 7.0 + math.sin(ang)*rad, hz))
        mo = bpy.context.active_object; mo.scale = (rng.uniform(0.45, 1.0), rng.uniform(0.45, 1.0), rng.uniform(2.8, 6.0))
        mo.data.materials.append(mat_mono); mo.parent = mono_grp
        monoliths.append((mo, ang, rad, hz))

    # Triple Prismatic Shockwaves: GOLD (#FFC738) + HOT JOMOK PINK (#FF4DA6) + ELECTRIC CYAN (#1EE6FF)!
    shock_rings = []
    for idx, col in enumerate([(1.0, 0.78, 0.22), (1.0, 0.30, 0.65), (0.12, 0.90, 1.0)]):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.025, location=(0, 0, 1.5))
        sr = bpy.context.active_object; sr.name = f"ShockRing_{idx}"
        sr_m, _ = mat_em(f"Mat_SR_{idx}", col, strength=14.0)
        sr.data.materials.append(sr_m)
        shock_rings.append(sr)

    spark_grp = make_empty("VFX_Sparks")
    mat_spk_gold, _ = mat_em("Mat_SpkGold", (1.0, 0.78, 0.24), strength=11.0)
    mat_spk_em, _ = mat_em("Mat_SpkEmerald", (0.12, 1.0, 0.45), strength=12.0)
    mat_spk_pink, _ = mat_em("Mat_SpkPink", (1.0, 0.32, 0.68), strength=12.0)
    sparks = []
    for k in range(140):
        ang = rng.uniform(0, math.tau); rad = rng.uniform(0.8, 6.5); hz = rng.uniform(0.5, 9.0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.015, depth=rng.uniform(0.22, 0.55),
                                            location=(math.cos(ang)*rad, math.sin(ang)*rad, hz),
                                            rotation=(rng.uniform(-1, 1), rng.uniform(-1, 1), ang))
        sp = bpy.context.active_object; sp.data.materials.append(mat_spk_gold); sp.parent = spark_grp
        sparks.append((sp, ang, rad, hz))

    # --- 4. HIGH-CONTRAST CINEMA LIGHTING ---
    lan_ld = bpy.data.lights.new("WarmLanternLight", type='POINT')
    lan_ld.energy = 440.0; lan_ld.color = (1.0, 0.66, 0.26); lan_ld.shadow_soft_size = 0.35
    lan_l = bpy.data.objects.new("WarmLanternLight", lan_ld); scene.collection.objects.link(lan_l)
    lan_l.location = (-3.25, 0.75, 2.55)

    face_ld = bpy.data.lights.new("PortraitKeyLight", type='AREA')
    face_ld.energy = 115.0; face_ld.color = (1.0, 0.82, 0.60); face_ld.size = 1.8
    face_l = bpy.data.objects.new("PortraitKeyLight", face_ld); scene.collection.objects.link(face_l)
    face_l.location = (0.8, -2.4, 2.2); look_at(face_l, (0.2, 0.25, 0.85))

    # Dedicated warm-peach rim light catching Asep's sculpted cartoon gyatt curve cleanly!
    rim_ld = bpy.data.lights.new("MoonRimKey", type='SUN')
    rim_ld.energy = 1.8; rim_ld.color = (0.60, 0.76, 1.0); rim_ld.angle = math.radians(2.2)
    rim_l = bpy.data.objects.new("MoonRimKey", rim_ld); scene.collection.objects.link(rim_l)
    rim_l.rotation_euler = (math.radians(52), math.radians(25), math.radians(150))

    vfx_ld = bpy.data.lights.new("VFXBurstLight", type='POINT')
    vfx_ld.energy = 0.0; vfx_ld.color = (0.14, 1.0, 0.45); vfx_ld.shadow_soft_size = 1.0
    vfx_l = bpy.data.objects.new("VFXBurstLight", vfx_ld); scene.collection.objects.link(vfx_l)
    vfx_l.location = (0, 2.0, 4.0)

    cam_d = bpy.data.cameras.new("AuraV3Cam")
    cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36.0
    cam_d.clip_start = 0.05; cam_d.clip_end = 260.0
    cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.4
    cam = bpy.data.objects.new("AuraV3Cam", cam_d); scene.collection.objects.link(cam)
    scene.camera = cam

    return {
        "scene": scene, "world": world, "comp": comp, "env": env, "cam": cam, "cam_d": cam_d,
        "asep": (asep_root, asep_arm, asep_mouth),
        "dedi": (dedi_root, dedi_arm, dedi_mouth),
        "alien": (alien_root, alien_arm, alien_mouth),
        "titan": (titan_root, titan_arm, titan_vox_str),
        "ufos": (ufo_main, ufo_esc1, ufo_esc2), "em_beam": em_beam, "bh": bh_grp, "bh_noise": bh_noise,
        "meteors": meteors, "sandal_r": sandal_r, "sandal_l": sandal_l,
        "mono_grp": mono_grp, "monoliths": monoliths,
        "shock_rings": shock_rings, "spark_grp": spark_grp, "sparks": sparks,
        "mat_spk_gold": mat_spk_gold, "mat_spk_em": mat_spk_em, "mat_spk_pink": mat_spk_pink,
        "eye_glint": asep_eye_glint, "radio": radio, "rscr_str": rscr_str, "rtip_str": rtip_str,
        "props_float": (ac_root, ant_root, stlight_root, crate),
        "lights": {"lan": lan_ld, "face": face_ld, "rim": rim_ld, "vfx": vfx_ld, "vfx_obj": vfx_l},
    }


def set_sky_palette(world, hdri_key, ibl_str, hor_c, mid_c, zen_c, cld_c, stars, t):
    world["env"].image = world["imgs"][hdri_key]
    world["ibl_str"].default_value = ibl_str
    world["sky_els"][0].color = (*hor_c, 1.0)
    world["sky_els"][1].color = (*mid_c, 1.0)
    world["sky_els"][2].color = (*zen_c, 1.0)
    world["cld_col"].default_value = (*cld_c, 1.0)
    world["star_gain"].default_value = stars
    world["cld_w"].default_value = t * 0.04


def apply_v3_frame(S, fr, t, B, LS):
    scene = S["scene"]; world = S["world"]; comp = S["comp"]
    asep_r, asep_a, asep_m = S["asep"]
    dedi_r, dedi_a, dedi_m = S["dedi"]
    alien_r, alien_a, alien_m = S["alien"]
    titan_r, titan_a, titan_vox_str = S["titan"]
    ufo_m, ufo_e1, ufo_e2 = S["ufos"]
    cam = S["cam"]; cam_d = S["cam_d"]
    lights = S["lights"]

    # 1. Drive 1:1 24fps Lip-Sync Mouths & Audio-Reactive LEDs FIRST!
    lv = LS.get(fr, {"asep": 0.0, "dedi": 0.0, "alien_cmd": 0.0, "titan": 0.0, "radio": 0.0})
    rp.set_mouth_open(asep_m["ctrl"], lv["asep"])
    rp.set_mouth_open(dedi_m["ctrl"], lv["dedi"])
    rp.set_mouth_open(alien_m["ctrl"], lv["alien_cmd"])
    titan_vox_str.default_value = 3.5 + 22.0 * lv["titan"]
    S["rscr_str"].default_value = 3.5 + 10.5 * lv["radio"]
    S["rtip_str"].default_value = 5.0 + 12.0 * lv["radio"]

    # Reset scene state cleanly each frame
    for obj in (ufo_m, ufo_e1, ufo_e2, alien_r, titan_r, S["em_beam"], S["bh"], S["mono_grp"], S["spark_grp"], S["eye_glint"]):
        set_vis(obj, False)
    for m, _, _, _, _ in S["meteors"]: set_vis(m, False)
    for sr in S["shock_rings"]: set_vis(sr, False)

    # Park Chekhov's 3D Sandal Jepit Swallow pair neatly beside daybed on rooftop deck!
    set_vis(S["sandal_r"], True); set_vis(S["sandal_l"], True)
    S["sandal_r"].location = (0.55, -0.58, 0.02); S["sandal_r"].rotation_euler = (0, 0, 0.18); S["sandal_r"].scale = (0.72, 0.72, 0.72)
    S["sandal_l"].location = (0.88, -0.62, 0.02); S["sandal_l"].rotation_euler = (0, 0, -0.10); S["sandal_l"].scale = (-0.72, 0.72, 0.72)

    ac_r, ant_r, stl_r, crate = S["props_float"]
    ac_r.location = (-4.2, 4.0, 0.35); ac_r.rotation_euler = (0, 0, 0)
    ant_r.location = (4.2, 5.2, 0.85); ant_r.rotation_euler = (0, 0, 0)
    stl_r.location = (-3.10, 2.85, 0.0); stl_r.rotation_euler = (0, 0, 0)
    crate.location = (1.78, -0.10, 0.26)

    set_sky_palette(world, "sunset", 0.44,
                    (0.36, 0.13, 0.05), (0.05, 0.06, 0.16), (0.010, 0.012, 0.038),
                    (0.58, 0.22, 0.10), 0.35, t)
    lights["lan"].energy = 440.0
    lights["face"].energy = 115.0
    lights["rim"].energy = 1.8; lights["rim"].color = (0.60, 0.76, 1.0)
    lights["vfx"].energy = 0.0
    comp["lens"].inputs["Dispersion"].default_value = 0.003
    comp["impact"].default_value = 0.0
    scene.view_settings.exposure = -0.04
    S["bh_noise"].inputs["W"].default_value = t * 0.65

    # Default Asep lounging on wooden daybed in `Jomok_SideLounge` (huge sculpted gyatt perched proudly!)
    asep_r.location = (0.12, 0.25, 0.45)
    asep_r.rotation_euler = (0.0, 0.0, -math.pi * 0.5)
    rp.apply_jomok_pose_overlay(asep_a, "Jomok_SideLounge", phase=(t * 0.42) % 1.0, loop=True)

    # Default Dedi standing cleanly at (-2.05, 1.95, 0.0)
    dedi_r.location = (-2.05, 1.95, 0.0)
    dedi_r.rotation_euler = (0.0, 0.0, -0.18)
    play_base_action(dedi_a, "Idle_A", fr)

    # Read exact measured beats from timeline_aura_v3.json
    t_ufo = B["ufo_in"]
    t_l03e = B["l03_e"]; t_l04s = B["l04_s"]; t_l04e = B["l04_e"]
    t_l05s = B["l05_s"]; t_l05e = B["l05_e"]; t_l06s = B["l06_s"]
    t_laser = B["laser_fire"]; t_swat = B["sass_swat"]; t_boom = B["ufo_reflect_boom"]
    t_s1s = B["sil1_start"]; t_s1e = B["sil1_end"]
    t_l09s = B["l09_s"]; t_bh = B["blackhole_rip"]; t_pole = B["dedi_pole_cling_start"]
    t_eye = B["hip_pop_one_eye"]; t_fling = B["sandal_grab_fling"]; t_cork = B["sandal_cork_thwomp"]
    t_s2s = B["sil2_start"]; t_s2e = B["sil2_end"]; t_l12e = B["l12_e"]
    t_tf = B["time_freeze"]; t_l14s = B["l14_s"]; t_l14e = B["l14_e"]
    t_stand = B["asep_stand_start"]; t_sway = B["jomok_mini_sway_start"]
    t_s3s = B["sil3_start"]; t_snap = B["jomok_hip_snap"]; t_pend = B["prismatic_end"]
    t_rad = B["radio_tag"]; t_br = B["loop_bridge"]; t_end = B["loop_end"]

    cam_pos = (1.35, -2.15, 1.45); cam_tgt = (0.30, 0.25, 0.78); cam_fl = 44.0; cam_fstop = 2.2; shake = 0.0

    # =========================================================================
    # ACT 0: HOOK (L01-L02) — Sleeping Asep's Giant Cartoon Gyatt + Sandal Swallow Pair!
    # =========================================================================
    if t < t_ufo:
        u = smooth(0.0, t_ufo, t)
        if t < t_ufo * 0.52:
            # L01: Close warm twilight portrait showcasing 100% of sleeping face + giant plush gyatt + Sandal Swallow!
            u1 = smooth(0.0, t_ufo * 0.52, t)
            cam_pos = lerp_v((0.92, -2.55, 1.48), (0.55, -2.75, 1.55), u1)
            cam_tgt = (0.26, 0.25, 0.76); cam_fl = lerp(38.0, 35.0, u1); cam_fstop = 2.2
        else:
            # L02: Pull-back revealing Sandal Swallow pair on concrete + Dedi + looming storm sky!
            u2 = smooth(t_ufo * 0.52, t_ufo, t)
            cam_pos = lerp_v((0.65, -2.45, 1.52), (-0.75, -3.35, 1.78), u2)
            cam_tgt = lerp_v((0.20, 0.25, 0.78), (0.10, 1.0, 1.25), u2)
            cam_fl = lerp(40.0, 32.0, u2); cam_fstop = 2.8

    # =========================================================================
    # ACT 1: ALIEN UFO ARMADA & DEDI BANTER (L03-L06) -> SASSY BACKHAND SWAT!
    # =========================================================================
    elif t < t_laser:
        set_sky_palette(world, "neon", 0.36,
                        (0.03, 0.20, 0.14), (0.015, 0.05, 0.10), (0.005, 0.012, 0.032),
                        (0.06, 0.35, 0.22), 0.55, t)
        lights["rim"].color = (0.16, 1.0, 0.52); lights["rim"].energy = 2.2
        for uo in (ufo_m, ufo_e1, ufo_e2): set_vis(uo, True)
        ufo_m.location = (0.0, 12.0, lerp(22.0, 11.2, smooth(t_ufo, t_ufo + 1.8, t)))
        ufo_m.rotation_euler = (0.15, 0.0, t * 0.45)
        ufo_e1.location = (-9.5, 16.0, 13.5 + math.sin(t*1.5)*0.6); ufo_e1.rotation_euler = (0.1, 0, -0.35)
        ufo_e2.location = (9.5, 16.0, 13.0 + math.cos(t*1.5)*0.6); ufo_e2.rotation_euler = (0.1, 0, 0.35)

        # EXACT 1:1 CAMERA CUTS LOCKED TO WHO IS ACTUALLY SPEAKING!
        if t <= t_l03e + 0.08 or (t >= t_l05s - 0.08 and t <= t_l05e + 0.08):
            # L03 / L05: Alien Commander speaking -> face & 3D mouth framed cleanly below UFO!
            set_vis(alien_r, True)
            alien_r.location = (0.0, 5.5, 4.2 + math.sin(t*2.5)*0.22); alien_r.rotation_euler = (0, 0, 0.0)
            play_base_action(alien_a, "Waving", fr)
            lights["vfx_obj"].location = (0, 4.2, 4.8); lights["vfx"].color = (0.14, 1.0, 0.48); lights["vfx"].energy = 950.0
            cam_pos = (0.30, 1.65, 3.65) if t <= t_l03e + 0.1 else (-0.28, 2.05, 3.85)
            cam_tgt = (0.0, 5.5, 5.25); cam_fl = 38.0 if t <= t_l03e + 0.1 else 42.0
        else:
            # L04 ("putar balik!" waving) / L06 ("Bukan. Gua kasihan sama kapal lu." deadpan!)
            dedi_r.location = (-2.05, 1.95, 0.0); dedi_r.rotation_euler = (0, 0, -0.15)
            if t < t_l05s:
                play_base_action(dedi_a, "Waving", fr * 1.5)
                cam_pos = (-2.70, -1.25, 1.52); cam_tgt = (-2.05, 1.95, 1.42); cam_fl = 46.0
            else:
                play_base_action(dedi_a, "Idle_A", fr)
                cam_pos = (-2.55, -0.95, 1.50); cam_tgt = (-2.00, 1.95, 1.42); cam_fl = 52.0

    elif t < t_s1s:
        # VFX_01: EMERALD LASER -> ASEP STAYS LOUNGING + SASSY BACKHAND SWAT -> GOLD-PINK SHOCKWAVE BLOWS UFO!
        set_sky_palette(world, "neon", 0.30,
                        (0.02, 0.16, 0.10), (0.01, 0.04, 0.08), (0.004, 0.008, 0.024),
                        (0.04, 0.28, 0.16), 0.65, t)
        for uo in (ufo_m, ufo_e1, ufo_e2): set_vis(uo, True)
        ufo_e1.location = (-9.5, 16.0, 13.5); ufo_e2.location = (9.5, 16.0, 13.0)
        if t < t_swat:
            ufo_m.location = (0.0, 11.5, 11.2); ufo_m.rotation_euler = (0.15, 0, t*0.5)
            set_vis(S["em_beam"], True)
            S["em_beam"].location = (0.15, 0.25, 0.72); S["em_beam"].rotation_euler = (-0.75, 0, 0)
            lights["vfx_obj"].location = (0.15, 0.25, 2.2); lights["vfx"].color = (0.10, 1.0, 0.42); lights["vfx"].energy = 1200.0
            shake = 0.07
            cam_pos = (3.4, -4.0, 2.6); cam_tgt = (0.0, 4.5, 4.5); cam_fl = 28.0
        else:
            pa = t - t_swat
            # Asep NEVER stands up — stays lounging and fires `Jomok_BackhandSwat`!
            rp.apply_jomok_pose_overlay(asep_a, "Jomok_BackhandSwat", phase=clamp01(pa / 1.15), loop=False)
            # Twin Gold + Hot Jomok Pink shockwaves reflecting the blast into the UFO!
            for si in (0, 1):
                set_vis(S["shock_rings"][si], True)
                S["shock_rings"][si].location = (0.0, 3.2 + pa*5.5, 4.2 + pa*4.2)
                S["shock_rings"][si].rotation_euler = (math.radians(52), 0, 0)
                sr = 0.8 + max(0.0, pa - si*0.07) * 9.5; S["shock_rings"][si].scale = (sr, sr, 1.0)
            set_vis(S["spark_grp"], True)
            for k_i, (sp, ang, rad, hz) in enumerate(S["sparks"]):
                sp.data.materials[0] = S["mat_spk_em"] if k_i % 3 != 0 else S["mat_spk_pink"]
                d = 1.0 + pa * (5.5 + rad)
                sp.location = (math.cos(ang)*d, 11.0 + math.sin(ang)*d*0.5, 11.2 + math.cos(hz)*d)
            if pa > 0.35: set_vis(ufo_m, False)
            else: ufo_m.location = (0.0, 11.5, 11.2 + pa*5.0); ufo_m.rotation_euler = (pa*6, pa*4, 0)
            lights["vfx_obj"].location = (0, 8.0, 10.0); lights["vfx"].color = (1.0, 0.42, 0.72); lights["vfx"].energy = 1800.0 * math.exp(-pa*1.5)
            comp["lens"].inputs["Dispersion"].default_value = 0.032 * math.exp(-pa*2.5) + 0.003
            if pa < 0.09: comp["impact"].default_value = 1.0
            shake = 0.14 * math.exp(-pa*2.0)
            cam_pos = (0.8, -4.8, 2.2); cam_tgt = (0.0, 8.5, 7.6); cam_fl = 26.0

    elif t < t_s1e:
        # VACUUM SILENCE #1 (L07): "Duh, nyamuk zaman sekarang makin ganjen aja."
        # Frames 100% of BOTH Asep's sleepy lip-synced face AND massive rim-lit gyatt!
        cam_pos = lerp_v((0.95, -2.48, 1.44), (0.80, -2.30, 1.38), smooth(t_s1s, t_s1e, t))
        cam_tgt = (0.28, 0.24, 0.78); cam_fl = 39.0; cam_fstop = 2.0

    # =========================================================================
    # ACT 2: GARGANTUA BLACK HOLE + DEDI POLE CLING + 3D SANDAL JEPIT CORK!
    # =========================================================================
    elif t < t_eye:
        set_sky_palette(world, "sunset", 0.38,
                        (0.45, 0.07, 0.02), (0.12, 0.02, 0.03), (0.022, 0.006, 0.015),
                        (0.55, 0.12, 0.03), 0.25, t)
        lights["rim"].color = (1.0, 0.36, 0.10); lights["rim"].energy = 2.8
        if t < t_l09s:
            # L08: "Padahal matanya aja belum kebuka." -> crimson transition pulling out from sleeping Asep
            u = smooth(t_s1e, t_l09s, t)
            cam_pos = lerp_v((1.08, -1.95, 1.36), (0.45, -3.30, 1.65), u)
            cam_tgt = (0.20, 0.25, 0.80); cam_fl = lerp(46.0, 36.0, u); cam_fstop = 2.4
        else:
            set_vis(S["bh"], True)
            bhs = smooth(t_l09s, t_bh + 1.0, t) * 1.18
            S["bh"].scale = (bhs, bhs, bhs); S["bh"].rotation_euler = (0, 0, t * 0.5)
            lift = smooth(t_bh, t_eye, t)
            ac_r.location = (-4.2, 4.0, 0.35 + lift*3.8); ac_r.rotation_euler = (lift*1.2, lift*0.8, 0)
            ant_r.location = (4.2, 5.2, 0.85 + lift*4.5); ant_r.rotation_euler = (lift*0.9, -lift*1.1, 0)
            for mg, m_rock, mx, my, mz in S["meteors"]:
                set_vis(mg, True)
                prog = ((t * 0.65 + abs(mx)*0.1) % 1.0)
                mg.location = (mx, my - prog*12.0, mz - prog*14.0)
                mg.rotation_euler = (0.0, 0.0, 0.0)
                m_rock.rotation_euler = (t*1.4, t*0.9, mx)
            if t < t_pole:
                # L09: Wide apocalyptic vista of Gargantua Black Hole + Magma Meteors + floating props!
                dedi_r.location = (-2.6, 2.3, 0.0)
                play_base_action(dedi_a, "Running_A", fr * 1.4)
                shake = 0.045 * lift
                cam_pos = (0.0, -5.6, 2.0); cam_tgt = (0.0, 15.0, 11.2); cam_fl = 24.0; cam_fstop = 4.0
            else:
                # L10 ("Asep! Atap mau kesedot! Gua terbang nih!"):
                # LITERAL 1:1! Dedi clings horizontally to bolted Prop_Streetlight (-3.10, 2.85, 0.0) flapping skyward!
                dedi_r.location = (-3.10, 2.58, 1.05)
                dedi_r.rotation_euler = (0.0, 0.0, -0.35)
                rp.apply_jomok_pose_overlay(dedi_a, "Dedi_PoleCling", phase=((t - t_pole) * 1.8) % 1.0, loop=True)
                shake = 0.06
                cam_pos = (-1.65, -1.65, 1.78); cam_tgt = (-2.55, 2.85, 2.25); cam_fl = 32.0; cam_fstop = 2.8

    elif t < t_s2s:
        # VFX_02: ICONIC JOMOK LOOK-BACK GLARE (GIANT GYATT + 1 GOLDEN EYE) -> 3D SANDAL SWALLOW CORKS BLACK HOLE!
        set_sky_palette(world, "sunset", 0.36,
                        (0.42, 0.08, 0.02), (0.10, 0.02, 0.04), (0.018, 0.006, 0.018),
                        (0.48, 0.14, 0.04), 0.30, t)
        if t < t_fling:
            # ICONIC `Jomok_LookBackGlare`: Giant double-cheek gyatt popped in foreground + 1 glowing golden eye over shoulder!
            set_vis(S["bh"], True); S["bh"].scale = (1.18, 1.18, 1.18)
            asep_r.location = (0.0, 0.25, 0.45)
            asep_r.rotation_euler = (0.0, 0.0, math.radians(150)) # 3/4 rear showcasing massive gyatt + over-shoulder glare!
            rp.apply_jomok_pose_overlay(asep_a, "Jomok_LookBackGlare", phase=((t - t_eye) * 0.6) % 1.0, loop=True)
            set_vis(S["eye_glint"], True)
            cam_pos = (0.95, -1.75, 1.65); cam_tgt = (-0.05, 0.30, 1.38); cam_fl = 48.0; cam_fstop = 2.0
        elif t < t_cork:
            # `Jomok_SandalThrow` launches REAL 3D BLUE-WHITE SANDAL JEPIT SWALLOW spinning into Black Hole!
            set_vis(S["bh"], True); S["bh"].scale = (1.18, 1.18, 1.18)
            asep_r.location = (0.0, 0.25, 0.45); asep_r.rotation_euler = (0.0, 0.0, math.pi)
            tu = smooth(t_fling, t_cork, t)
            rp.apply_jomok_pose_overlay(asep_a, "Jomok_SandalThrow", phase=clamp01(tu * 1.15), loop=False)
            # 3D Sandal Jepit Swallow launches from Asep's right hand straight onto front of Black Hole (0, 15.6, 13.5)!
            S["sandal_r"].location = lerp_v((0.45, 0.65, 1.85), (0.0, 15.6, 13.5), tu)
            S["sandal_r"].rotation_euler = (tu * 18.0, tu * 9.0, tu * 12.0)
            sc_s = lerp(0.85, 7.5, tu)
            S["sandal_r"].scale = (sc_s, sc_s, sc_s)
            lights["vfx_obj"].location = (0.0, 13.0, 13.5); lights["vfx"].color = (1.0, 0.90, 0.72); lights["vfx"].energy = 1600.0
            cam_pos = (1.8, -4.6, 2.0); cam_tgt = lerp_v((0.0, 5.0, 5.0), (0.0, 16.5, 13.0), tu); cam_fl = 28.0
        else:
            # THWOMP-POP! Giant 3D Sandal Jepit Swallow holds 0.26s PHYSICALLY CORKING FRONT OF BLACK HOLE -> POP!
            pa = t - t_cork
            if pa < 0.26:
                set_vis(S["bh"], True); S["bh"].scale = (1.15, 1.15, 1.15)
                S["sandal_r"].location = (0.0, 15.4, 13.5) # Cleanly IN FRONT of 3.3m event horizon!
                S["sandal_r"].rotation_euler = (math.radians(98), math.radians(-14), math.radians(18))
                S["sandal_r"].scale = (10.5, 10.5, 10.5) # Unmistakable blue-white Swallow flip-flop corking the Black Hole!
                lights["vfx_obj"].location = (0.0, 11.5, 13.5); lights["vfx"].color = (1.0, 0.92, 0.78); lights["vfx"].energy = 3200.0
            else:
                pb = pa - 0.26
                s_col = max(0.001, 1.15 * (1.0 - smooth(0.0, 0.22, pb)))
                set_vis(S["bh"], s_col > 0.02); S["bh"].scale = (s_col, s_col, s_col)
                set_vis(S["sandal_r"], False) # Sandal vanished plugging the wormhole!
                set_vis(S["shock_rings"][0], True)
                S["shock_rings"][0].location = (0.0, 18.0, 13.5); S["shock_rings"][0].rotation_euler = (math.pi*0.5, 0, 0)
                rs = 1.2 + pb * 14.0; S["shock_rings"][0].scale = (rs, rs, 1.0)
                set_vis(S["spark_grp"], True)
                for sp, ang, rad, hz in S["sparks"]:
                    sp.data.materials[0] = S["mat_spk_gold"]
                    sp.location = (math.cos(ang)*rad*2.2, 12.0 + math.sin(ang)*5.0, max(0.5, 14.0 - pb*2.5 + math.sin(hz)*3.0))
                comp["lens"].inputs["Dispersion"].default_value = 0.034 * math.exp(-pb*2.8) + 0.003
                if pb < 0.09: comp["impact"].default_value = 1.0
                shake = 0.14 * math.exp(-pb*2.5)
            cam_pos = (0.0, -5.8, 2.2); cam_tgt = (0.0, 17.5, 13.0); cam_fl = 26.0

    elif t < t_s2e:
        # VACUUM SILENCE #2 (L11): "Tutup pintunya dong, Mas. Masuk angin nih pantat."
        # Right sandal is gone; warm close-up frames 100% of BOTH Asep's talking 3D mouth AND massive plush gyatt!
        set_vis(S["sandal_r"], False)
        rp.apply_jomok_pose_overlay(asep_a, "Jomok_SideLounge", phase=(0.25 + (t - t_s2s) * 0.9) % 1.0, loop=True)
        cam_pos = lerp_v((0.48, -2.48, 1.44), (0.65, -2.32, 1.40), smooth(t_s2s, t_s2e, t))
        cam_tgt = (0.28, 0.24, 0.78); cam_fl = 39.0; cam_fstop = 2.0

    elif t < t_tf:
        # L12: "Lubang hitam aja kalah sama sandal jepit." -> lone left Swallow sandal on concrete proof!
        set_vis(S["sandal_r"], False)
        u = smooth(t_s2e, t_tf, t)
        cam_pos = lerp_v((1.15, -2.75, 1.45), (0.85, -3.15, 1.55), u)
        cam_tgt = (0.55, -0.35, 0.35); cam_fl = 36.0; cam_fstop = 2.6

    # =========================================================================
    # ACT 3: COSMIC MECHA-TITAN -> STANDS UP -> GOYANG DIKIT -> HIP SNAP NUKE!
    # =========================================================================
    elif t < t_stand:
        set_vis(S["sandal_r"], False)
        set_sky_palette(world, "cosmic", 0.35,
                        (0.10, 0.04, 0.20), (0.03, 0.02, 0.10), (0.005, 0.004, 0.022),
                        (0.24, 0.09, 0.42), 0.95, t)
        lights["rim"].color = (0.68, 0.34, 1.0); lights["rim"].energy = 2.6
        set_vis(S["mono_grp"], True)
        for mo, ang, rad, hz in S["monoliths"]:
            mo.location = (math.cos(ang + t*0.18)*rad, 9.0 + math.sin(ang + t*0.18)*rad, hz + math.sin(t*1.2+ang)*0.35)
            mo.rotation_euler = (t*0.2, ang, t*0.15)
        set_vis(titan_r, True)
        tu = smooth(t_tf, t_tf + 1.8, t)
        titan_r.location = (0.0, 23.0, lerp(-14.0, -1.0, tu))
        titan_r.rotation_euler = (0.0, 0.0, 0.0)
        play_base_action(titan_a, "Shoot", fr * 0.6)
        if t < t_l14s:
            # L13: "Seketika, seluruh waktu berhenti total."
            cam_pos = lerp_v((0.0, -5.2, 2.0), (0.0, -6.4, 2.3), smooth(t_tf, t_l14s, t))
            cam_tgt = (0.0, 20.0, 11.8); cam_fl = 26.0; cam_fstop = 4.0
        else:
            # L14: "Dunia ini selesai malam ini." -> Hero shot on Titan blazing eyes & pulsing golden vocal grille!
            shake = 0.045 * lv["titan"]
            cam_pos = (0.0, -4.5, 2.8); cam_tgt = (0.0, 22.5, 16.5); cam_fl = 32.0; cam_fstop = 4.0

    elif t < t_snap:
        set_vis(S["sandal_r"], False)
        set_sky_palette(world, "cosmic", 0.34,
                        (0.08, 0.03, 0.18), (0.025, 0.015, 0.09), (0.004, 0.004, 0.020),
                        (0.20, 0.08, 0.38), 1.0, t)
        set_vis(S["mono_grp"], True); set_vis(titan_r, True)
        titan_r.location = (0.0, 23.0, -1.0); titan_r.rotation_euler = (0, 0, 0.0)
        asep_r.location = (0.0, 0.25, 0.45)

        if t < t_sway:
            # L15: "Untuk pertama kalinya malam ini, Asep berdiri."
            # Iconic hand-on-hip popped giant gyatt silhouette centered in lower-mid frame facing 28m Titan!
            asep_r.rotation_euler = (0.0, 0.0, math.radians(156))
            rp.apply_jomok_pose_overlay(asep_a, "Jomok_LookBackGlare", phase=((t - t_stand) * 0.5) % 1.0, loop=True)
            cam_pos = (1.15, -3.15, 1.48); cam_tgt = (0.0, 2.5, 2.2); cam_fl = 30.0; cam_fstop = 2.8
        elif t < t_s3s:
            # L16: "Terus goyang dikit." -> LITERAL CHEEKY 2-BEAT SIDE-TO-SIDE JOMOK HIP SWAY CENTER-STAGE!!
            sw = math.sin((t - t_sway) * math.tau * 2.2)
            asep_r.location = (sw * 0.14, 0.25, 0.45)
            asep_r.rotation_euler = (0.0, sw * 0.10, math.radians(156) + sw * 0.22)
            rp.apply_jomok_pose_overlay(asep_a, "Jomok_LookBackGlare", phase=((t - t_sway) * 2.2) % 1.0, loop=True)
            cam_pos = (1.05, -2.85, 1.46); cam_tgt = (0.0, 1.6, 1.75); cam_fl = 32.0; cam_fstop = 2.4
        else:
            # VACUUM SILENCE #3 (Tension hold): Hip cocked, right hand poised high overhead ready to SNAP!
            asep_r.rotation_euler = (0.0, 0.0, math.radians(164))
            rp.apply_jomok_pose_overlay(asep_a, "Jomok_HipSnapClimax", phase=0.28, loop=False)
            cam_pos = (0.95, -2.65, 1.58); cam_tgt = (0.0, 3.2, 2.45); cam_fl = 32.0; cam_fstop = 2.2

    elif t < t_rad:
        # VFX_03: NUCLEAR HIP-BUMP + OVERHEAD FINGER SNAP -> GOLD + HOT PINK + CYAN SHOCKWAVES BLAST TITAN!
        set_vis(S["sandal_r"], False)
        set_sky_palette(world, "cosmic", 0.44,
                        (0.14, 0.08, 0.28), (0.04, 0.03, 0.14), (0.006, 0.006, 0.028),
                        (0.32, 0.16, 0.56), 1.0, t)
        pa = t - t_snap
        set_vis(S["mono_grp"], True); set_vis(titan_r, True); set_vis(S["spark_grp"], True)
        asep_r.location = (0.0, 0.25, 0.45); asep_r.rotation_euler = (0.0, 0.0, math.radians(164))
        rp.apply_jomok_pose_overlay(asep_a, "Jomok_HipSnapClimax", phase=clamp01(0.35 + pa * 0.75), loop=False)
        titan_r.location = (0.0, 23.0 + pa*22.0, -1.0 + pa*17.0)
        titan_r.rotation_euler = (pa*2.4, pa*3.0, pa*2.0)
        for mo, ang, rad, hz in S["monoliths"]:
            mo.location = (math.cos(ang)*(rad + pa*12.0), 9.0 + math.sin(ang)*rad + pa*16.0, hz + pa*8.0)
            mo.rotation_euler = (pa*3.5, pa*2.5, ang)
        for si, sr in enumerate(S["shock_rings"]):
            set_vis(sr, True)
            s_rad = 1.6 + max(0.0, pa - si*0.09) * 14.5
            sr.location = (0.0, 6.0 + pa*7.0, 4.5 + pa*4.0)
            sr.rotation_euler = (math.radians(78), 0, 0)
            sr.scale = (s_rad, s_rad, 1.0)
        for ki, (sp, ang, rad, hz) in enumerate(S["sparks"]):
            sp.data.materials[0] = S["mat_spk_pink"] if ki % 2 == 0 else S["mat_spk_gold"]
            d = 2.0 + rad + pa * 11.0
            sp.location = (math.cos(ang)*d, 6.0 + math.sin(ang)*d*0.5, 4.0 + (hz - 3.0)*pa*2.5)
        lights["vfx_obj"].location = (0, 4.0, 5.0); lights["vfx"].color = (1.0, 0.42, 0.72); lights["vfx"].energy = 1700.0 * math.exp(-pa*1.4)
        comp["lens"].inputs["Dispersion"].default_value = 0.036 * math.exp(-pa*2.2) + 0.004
        if pa < 0.09: comp["impact"].default_value = 1.0
        shake = 0.16 * math.exp(-pa*1.8)
        cam_pos = (0.55, -5.2, 2.1); cam_tgt = (0.0, 17.0, 9.8); cam_fl = 24.0; cam_fstop = 4.0

    # =========================================================================
    # ACT 4: PULSING ALIEN RADIO APOLOGY (L17) -> SEAMLESS LOOP TO FRAME 0 (L18)!
    # =========================================================================
    elif t < t_br:
        u = smooth(t_rad, t_br, t)
        cam_pos = lerp_v((1.72, -1.24, 0.96), (1.76, -1.04, 0.90), u)
        cam_tgt = (1.77, -0.12, 0.68); cam_fl = 54.0; cam_fstop = 2.0

    else:
        u = smooth(t_br, t_end, t)
        cam_pos = lerp_v((1.75, -2.75, 1.62), (0.92, -2.55, 1.48), u)
        cam_tgt = (0.26, 0.25, 0.76)
        cam_fl = lerp(36.0, 38.0, u); cam_fstop = 2.2

    if shake > 1e-4:
        cam_pos = (cam_pos[0] + math.sin(fr*13.7)*shake, cam_pos[1], cam_pos[2] + math.cos(fr*17.3)*shake*0.85)

    cam.location = cam_pos
    cam_d.lens = cam_fl
    cam_d.dof.aperture_fstop = cam_fstop
    cam_d.dof.focus_distance = max(0.5, (Vector(cam_tgt) - Vector(cam_pos)).length)
    look_at(cam, cam_tgt)
    scene.frame_set(fr)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["keyframes", "render"], required=True)
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--start-frame", type=int, default=0)
    args = ap.parse_args(argv)

    tl = json.loads((AUDIO_V3 / "timeline_aura_v3.json").read_text())
    ls = load_v3_lipsync_csv(AUDIO_V3 / "lipsync_aura_v3.csv")
    B = tl["beats"]; fps = int(tl["fps"]); total_f = int(tl["total_frames_24fps"])
    H = args.width * 16 // 9
    S = build_v3_scene(width=args.width, height=H, fps=fps, samples=args.samples)
    scene = S["scene"]

    blend_out = ASSETS / "Blender-V3" / "Asep_Jomok_Aura_V3.blend"
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    print(f"[BLEND V3 SAVED] {blend_out}", flush=True)

    if args.mode == "keyframes":
        QC_V3.mkdir(parents=True, exist_ok=True)
        shots = [
            ("01_HookGyattLounge", 1.1),
            ("02_AlienTalkLipSync", B["l03_s"] + 0.65),
            ("03_DediTalkLipSync", B["l04_s"] + 0.70),
            ("04_SassBackhandSwat", B["sass_swat"] + 0.25),
            ("05_SleepyAsepMouth", B["sil1_start"] + 0.85),
            ("06_DediPoleCling", B["l10_s"] + 0.85),
            ("07_LookBackGyattEye", B["hip_pop_one_eye"] + 0.35),
            ("08_SandalCorkBlackHole", B["sandal_cork_thwomp"] + 0.10),
            ("09_PatGyattSleep", B["l11_s"] + 0.85),
            ("10_TitanVocalGrille", B["l14_s"] + 1.00),
            ("11_GoyangDikit", B["jomok_mini_sway_start"] + 0.35),
            ("12_HipSnapPrismatic", B["jomok_hip_snap"] + 0.35),
        ]
        t0 = time.perf_counter()
        for name, kt in shots:
            fr = max(0, min(total_f - 1, int(round(kt * fps))))
            apply_v3_frame(S, fr, kt, B, ls)
            scene.render.filepath = str(QC_V3 / f"KF_{name}.png")
            f0 = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            print(f"[KF V3] {name} (t={kt:.2f}s) -> {time.perf_counter()-f0:.2f}s", flush=True)
        print(f"[KF V3 DONE] 12 keyframes in {time.perf_counter()-t0:.2f}s", flush=True)
        return

    FRAMES_V3.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    for fr in range(args.start_frame, total_f):
        op = FRAMES_V3 / f"f_{fr:05d}.png"
        if op.is_file() and op.stat().st_size > 10000:
            continue
        kt = fr / float(fps)
        apply_v3_frame(S, fr, kt, B, ls)
        scene.render.filepath = str(op)
        bpy.ops.render.render(write_still=True)
        if fr == args.start_frame or fr % 48 == 0 or fr == total_f - 1:
            el = time.perf_counter() - t0
            print(f"[RENDER V3] f={fr+1}/{total_f} ({(fr-args.start_frame+1)/max(0.1,el):.2f} fps, {el:.1f}s)", flush=True)


if __name__ == "__main__":
    main()
