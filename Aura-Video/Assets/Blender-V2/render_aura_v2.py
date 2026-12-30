"""
Blender 5.3.1 (Apple Silicon Metal) — PRO CC0 RIGGED CHARACTERS + DUAL-PATH POLY HAVEN HDRI + STYLIZED COSMIC SKY + PBR + VFX
Project: AURA VIDEO V2 — "ASEP: JAM TIDUR SUCI" (100% Original Surreal Cosmic Indonesian Concept)

Lookdev V2.1 (Post-Keyframe-QC Polish):
- Asep = KayKit Protagonist_B.glb (cool backwards-cap guy, backpack hidden when lying so he rests flush on lounger facing camera!)
- Dedi = KayKit Protagonist_A.glb (expressive glasses+cap+backpack nerdy best friend!)
- Dual-Path World Shader (Light Path Is Camera Ray):
    * Lighting/Reflections = Real Poly Haven 2K HDRIs (sunset / neon / cosmic)
    * Camera Sky = High-contrast Stylized Cinema Sky + procedural clouds + Voronoi stars (ZERO real-photo buildings/tourists!)
- Controlled Bloom (0.38, Threshold 1.45) + Razor-Sharp Saturated VFX (Emerald Laser, Gargantua Black Hole + Magma Meteors,
  Bone-Tracked Golden Eye Flare, Obsidian-Gold Cosmic Mecha-Titan, Thin Prismatic Shockwaves, Detailed Alien Walkie-Talkie).
"""
import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

AURA_ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video")
ASSETS = AURA_ROOT / "Assets"
MODELS_DIR = ASSETS / "CC0-Models"
HDRI_DIR = ASSETS / "HDRI"
PBR_DIR = ASSETS / "PBR-Textures"
AUDIO_V2 = ASSETS / "Audio-V2"
OUT_V2 = AURA_ROOT / "Output-V2"
QC_V2 = OUT_V2 / "QC"
FRAMES_V2 = OUT_V2 / "frames"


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


def play_action(armature, action_name, frame_in_clip):
    """Blender 5.3.1 Multi-Armature Safe NLA Strip-Time Evaluator (NO global frame_set stomping!)."""
    if armature is None or action_name not in bpy.data.actions:
        return
    act = bpy.data.actions[action_name]
    ad = armature.animation_data or armature.animation_data_create()
    ad.action = None
    tr = ad.nla_tracks[0] if len(ad.nla_tracks) > 0 else ad.nla_tracks.new()
    st = tr.strips[0] if len(tr.strips) > 0 else None
    if st is None or st.action != act:
        for old in list(tr.strips):
            tr.strips.remove(old)
        st = tr.strips.new(action_name, -100, act)
        st.frame_end = 10000
        if hasattr(act, "slots") and hasattr(st, "action_slot"):
            for sl in act.slots:
                if sl.target_id_type == 'OBJECT':
                    st.action_slot = sl
                    break
        st.use_animated_time = True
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
    return mat


def mat_fresnel_aura(name, core_col, rim_col, rim_str=14.0, r0=0.68, r1=0.94):
    """Crisp dark obsidian armor/monolith core with razor-sharp glowing rim aura (NO white washout!)."""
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
    """Dark jagged volcanic rock meteor with glowing molten orange-red magma cracks (NOT a white ball!)."""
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
    """Interstellar-style razor-sharp swirling fiery crimson-gold accretion disc (DITHERED fast Metal EEVEE!)."""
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
    noise.inputs["Scale"].default_value = 5.5; noise.inputs["Detail"].default_value = 4.0; noise.inputs["Distortion"].default_value = 4.0

    # Sharp blazing photon ring right outside black void, fading smoothly at outer rim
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
    """
    PRO STUDIO DUAL-PATH WORLD:
    - Indirect Lighting & Reflections: Real Poly Haven 2K HDRIs (sunset / neon / cosmic)
    - Camera Visible Sky: Deep high-contrast Stylized Cinema Sky + animated storm clouds + starry Voronoi cosmos
      (ZERO clashing photoreal Shanghai hotels/tourists or sunlit dirt hills!)
    """
    world = bpy.data.worlds.new("ProStudioDualWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")

    # Path A: Poly Haven 2K HDRI for authentic 3D IBL lighting & reflections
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

    # Path B: Deep Cinema Stylized Sky (Gradient + Volumetric-look Clouds + Crisp Starfield!)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    # Sky gradient ramp (horizon -> mid -> zenith)
    sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
    sky_ramp.color_ramp.elements[0].position = 0.0; sky_ramp.color_ramp.elements[0].color = (0.38, 0.14, 0.06, 1)
    el_m = sky_ramp.color_ramp.elements.new(0.18); el_m.color = (0.06, 0.07, 0.18, 1)
    sky_ramp.color_ramp.elements[2].position = 0.55; sky_ramp.color_ramp.elements[2].color = (0.012, 0.015, 0.045, 1)
    nt.links.new(sep.outputs["Z"], sky_ramp.inputs["Fac"])

    # Drifting painted twilight/storm clouds
    cld_mp = nt.nodes.new("ShaderNodeMapping")
    cld_mp.inputs["Scale"].default_value = (2.8, 2.8, 7.5)
    cld_noise = nt.nodes.new("ShaderNodeTexNoise"); cld_noise.noise_dimensions = '4D'
    cld_noise.inputs["Scale"].default_value = 2.6; cld_noise.inputs["Detail"].default_value = 5.0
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

    # Crisp pinpoint Voronoi starfield in upper sky!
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


def setup_v2_compositor(scene):
    """Tuned Cinema HDR Bloom (ZERO white blowout!) + Crisp Streaks + Chromatic Aberration + Impact Frame."""
    ng = bpy.data.node_groups.new("AuraV2Comp", "CompositorNodeTree")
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
    ramp.color_ramp.elements[1].position = 0.34; ramp.color_ramp.elements[1].color = (1.0, 0.94, 0.82, 1)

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


def build_v2_scene(width=1080, height=1920, fps=24, samples=16):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = width; scene.render.resolution_y = height
    scene.render.resolution_percentage = 100; scene.render.fps = fps
    scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.compression = 15
    scene.eevee.taa_render_samples = samples
    scene.eevee.use_raytracing = True
    scene.render.use_motion_blur = True; scene.render.motion_blur_shutter = 0.38
    scene.view_settings.view_transform = 'AgX'
    for lk in ('AgX - High Contrast', 'AgX - Punchy', 'None'):
        try: scene.view_settings.look = lk; break
        except TypeError: continue
    scene.view_settings.exposure = -0.05

    world = setup_world_dual_path(scene)
    comp = setup_v2_compositor(scene)

    load_kaykit_actions(MODELS_DIR / "Rig_Medium_Simulation.glb")
    load_kaykit_actions(MODELS_DIR / "Rig_Medium_General.glb")
    load_kaykit_actions(MODELS_DIR / "Rig_Medium_MovementBasic.glb")

    # --- 1. ROOFTOP OUTPOST SET (Poly Haven 2K PBR + Horizontal Lounger + Cozy Pillow + Stylized Night Skyline!) ---
    env = make_empty("ENV_Rooftop")
    mat_conc = make_pbr_mat("Mat_RoofConcrete", PBR_DIR/"concrete_diff.jpg", PBR_DIR/"concrete_rough.jpg", PBR_DIR/"concrete_nor.jpg", uv_scale=4.5, tint=(0.36, 0.38, 0.48))
    mat_wood = make_pbr_mat("Mat_RoofWood", PBR_DIR/"wood_diff.jpg", PBR_DIR/"wood_rough.jpg", PBR_DIR/"wood_nor.jpg", uv_scale=2.2, tint=(0.56, 0.42, 0.34))
    mat_dark_metal = mat_solid("Mat_RailMetal", (0.06, 0.07, 0.10), rough=0.35, metal=0.85)
    mat_pillow = mat_solid("Mat_Pillow", (0.14, 0.22, 0.36), rough=0.82, metal=0.0)
    mat_skyline = mat_solid("Mat_SkylineTower", (0.025, 0.030, 0.055), rough=0.6, metal=0.2)
    mat_win_warm = mat_em("Mat_WinWarm", (1.0, 0.72, 0.32), strength=2.6)
    mat_win_cyan = mat_em("Mat_WinCyan", (0.28, 0.82, 1.0), strength=2.2)

    # Concrete Rooftop Deck (14m x 14m)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -0.35))
    deck = bpy.context.active_object; deck.name = "RoofDeck"; deck.scale = (14.0, 14.0, 0.7); bpy.ops.object.transform_apply(scale=True)
    deck.data.materials.append(mat_conc); deck.parent = env

    # Parapet Ledges
    for px, py, sx, sy in [(0, 6.6, 14.2, 0.5), (-6.8, 0, 0.5, 13.5), (6.8, 0, 0.5, 13.5)]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, 0.42))
        w = bpy.context.active_object; w.scale = (sx, sy, 0.85); bpy.ops.object.transform_apply(scale=True)
        w.data.materials.append(mat_conc); w.parent = env

    # HORIZONTAL Wooden Rooftop Lounger (2.5m wide along X so Asep faces camera cleanly!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.10, 0.25, 0.34))
    lounger = bpy.context.active_object; lounger.name = "AsepLounger"; lounger.scale = (2.55, 1.15, 0.22); bpy.ops.object.transform_apply(scale=True)
    lounger.data.materials.append(mat_wood); lounger.parent = env
    for lx, ly in [(-1.02, -0.22), (1.22, -0.22), (-1.02, 0.72), (1.22, 0.72)]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lx, ly, 0.14))
        lg = bpy.context.active_object; lg.scale = (0.10, 0.10, 0.28); bpy.ops.object.transform_apply(scale=True)
        lg.data.materials.append(mat_dark_metal); lg.parent = env
    # Soft Navy Pillow under Asep's head (+X end of lounger)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.88, 0.25, 0.49))
    pil = bpy.context.active_object; pil.name = "AsepPillow"; pil.scale = (0.58, 0.74, 0.16); bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.modifier_add(type='BEVEL'); pil.modifiers["Bevel"].width = 0.06; pil.modifiers["Bevel"].segments = 3
    pil.data.materials.append(mat_pillow); pil.parent = env

    # Side Wooden Crate right next to Asep's head (+X side) holding Es Kopi & Detailed Alien Radio!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.78, -0.10, 0.26))
    crate = bpy.context.active_object; crate.name = "SideCrate"; crate.scale = (0.72, 0.64, 0.52); bpy.ops.object.transform_apply(scale=True)
    crate.data.materials.append(mat_wood); crate.parent = env

    kopi_root, _, _ = import_glb_under_root(MODELS_DIR / "EsKopi.glb", "Prop_EsKopi", scale=0.72)
    kopi_root.location = (1.62, -0.16, 0.52); kopi_root.parent = env

    # Detailed Beveled Alien Walkie-Talkie Radio grounded cleanly at z=0.52 ON the wooden crate!
    radio = make_empty("Prop_AlienRadio", loc=(1.92, -0.08, 0.52), rot=(0, 0, -0.35), parent=env)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.11))
    rb = bpy.context.active_object; rb.scale = (0.14, 0.075, 0.22); bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.modifier_add(type='BEVEL'); rb.modifiers["Bevel"].width = 0.015; rb.modifiers["Bevel"].segments = 2
    rb.data.materials.append(mat_dark_metal); rb.parent = radio
    # Glowing soft emerald status screen (strength=5.5 -> clearly emerald green, NOT white!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.039, 0.155))
    rscr = bpy.context.active_object; rscr.scale = (0.10, 0.008, 0.065); bpy.ops.object.transform_apply(scale=True)
    rscr.data.materials.append(mat_em("Mat_RadioScreen", (0.12, 1.0, 0.48), strength=5.5)); rscr.parent = radio
    # 3 metallic speaker grille bars
    mat_grille = mat_solid("Mat_Grille", (0.02, 0.025, 0.03), rough=0.5, metal=0.9)
    for gi in range(3):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.039, 0.055 + gi*0.022))
        gr = bpy.context.active_object; gr.scale = (0.095, 0.008, 0.010); bpy.ops.object.transform_apply(scale=True)
        gr.data.materials.append(mat_grille); gr.parent = radio
    # Tall whip antenna + pulsing emerald beacon tip
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.007, depth=0.26, location=(0.045, 0.0, 0.34))
    rant = bpy.context.active_object; rant.data.materials.append(mat_dark_metal); rant.parent = radio
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.016, location=(0.045, 0.0, 0.475))
    rtip = bpy.context.active_object; rtip.data.materials.append(mat_em("Mat_RadioTip", (0.14, 1.0, 0.50), strength=9.0)); rtip.parent = radio

    # Warm Glowing Hanging Amber Lantern placed cleanly at far-left edge (100% clear of Dedi's sightline!)
    lantern = make_empty("Prop_WarmLantern", loc=(-3.35, 0.75, 2.85), parent=env)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.035, depth=3.0, location=(-0.35, 0, -1.4))
    pole = bpy.context.active_object; pole.data.materials.append(mat_dark_metal); pole.parent = lantern
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.025, depth=0.72, location=(0.0, 0, 0.08), rotation=(0, math.pi*0.5, 0))
    arm_p = bpy.context.active_object; arm_p.data.materials.append(mat_dark_metal); arm_p.parent = lantern
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=(0.30, 0, -0.14))
    bulb = bpy.context.active_object; bulb.data.materials.append(mat_em("Mat_LanternBulb", (1.0, 0.66, 0.22), strength=7.5)); bulb.parent = lantern

    # Anti-Gravity Floating Rooftop Props
    ac_root, _, _ = import_glb_under_root(MODELS_DIR / "Rooftop_AC.glb", "Prop_AC", scale=1.35)
    ac_root.location = (-4.0, 3.8, 0.35); ac_root.parent = env
    ant_root, _, _ = import_glb_under_root(MODELS_DIR / "Rooftop_Antenna.glb", "Prop_Antenna", scale=2.2)
    ant_root.location = (4.2, 5.2, 0.85); ant_root.parent = env
    stlight_root, _, _ = import_glb_under_root(MODELS_DIR / "Rooftop_Streetlight.glb", "Prop_Streetlight", scale=1.35)
    stlight_root.location = (4.4, 2.0, 0.0); stlight_root.parent = env

    # Stylized 3D Metropolis Silhouette Skyline Ring wrapping the horizon (cohesive with our 3D world!)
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
        # Glowing neon/warm window strips facing rooftop
        wmat = mat_win_warm if si % 2 == 0 else mat_win_cyan
        for wi in range(3):
            wz = -3.0 + wi * 3.8 + rng_s.uniform(-0.6, 0.6)
            if wz < sh - 13.0:
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx + rng_s.uniform(-1.2, 1.2), sy - sw*0.41, wz))
                wp = bpy.context.active_object; wp.scale = (sw*0.48, 0.15, 0.42); bpy.ops.object.transform_apply(scale=True)
                wp.data.materials.append(wmat); wp.parent = env

    # --- 2. REAL PRO CC0 RIGGED CHARACTERS (SWAPPED SO ASEP = COOL CAP GUY, DEDI = GLASSES SIDEKICK!) ---
    asep_root, asep_arm, _ = import_glb_under_root(MODELS_DIR / "Protagonist_B.glb", "CHAR_Asep", scale=0.90, hide_substrings=("Backpack",))
    dedi_root, dedi_arm, _ = import_glb_under_root(MODELS_DIR / "Protagonist_A.glb", "CHAR_Dedi", scale=0.84)
    alien_root, alien_arm, _ = import_glb_under_root(MODELS_DIR / "SpaceRanger.glb", "CHAR_AlienCmd", scale=0.96)
    titan_root, titan_arm, _ = import_glb_under_root(MODELS_DIR / "Mech_George.glb", "BOSS_CosmicTitan", scale=3.8)

    # Colossal Cosmic Titan: Dark Obsidian-Violet Armor Core with SHARP Golden Rim Aura (NO white wash!)
    titan_aura_mat = mat_fresnel_aura("Mat_TitanCosmicAura", (0.03, 0.02, 0.07), (1.0, 0.68, 0.18), rim_str=13.5, r0=0.68, r1=0.94)
    for o in bpy.data.objects:
        if o.type == 'MESH' and (o.parent == titan_root or (o.parent and o.parent.parent == titan_root)):
            for mi in range(len(o.data.materials)):
                o.data.materials[mi] = titan_aura_mat

    # Two Blazing Titan Eyes attached cleanly to Titan root!
    mat_titan_eye = mat_em("Mat_TitanEye", (1.0, 0.88, 0.48), strength=24.0)
    for ex in (-0.28, 0.28):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(ex, -0.45, 5.15))
        te = bpy.context.active_object; te.data.materials.append(mat_titan_eye); te.parent = titan_root

    # Delicate Anamorphic Golden Eye Glint Star (bone-tracked right onto Asep's eye!)
    asep_eye_glint = make_empty("VFX_AsepEyeGlint")
    mat_gold_glint = mat_em("Mat_GoldGlint", (1.0, 0.84, 0.30), strength=16.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.020, location=(0, 0, 0))
    g1 = bpy.context.active_object; g1.data.materials.append(mat_gold_glint); g1.parent = asep_eye_glint
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    g2 = bpy.context.active_object; g2.scale = (0.36, 0.008, 0.012); bpy.ops.object.transform_apply(scale=True)
    g2.data.materials.append(mat_gold_glint); g2.parent = asep_eye_glint
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    g3 = bpy.context.active_object; g3.scale = (0.012, 0.008, 0.14); bpy.ops.object.transform_apply(scale=True)
    g3.data.materials.append(mat_gold_glint); g3.parent = asep_eye_glint

    # --- 3. REAL CC0 UFO ARMADA & TUNED SATURATED COSMIC VFX ---
    ufo_main, _, _ = import_glb_under_root(MODELS_DIR / "UFO_Pancake.glb", "UFO_Flagship", scale=1.22)
    ufo_esc1, _, _ = import_glb_under_root(MODELS_DIR / "Ship_Executioner.glb", "UFO_Escort1", scale=0.68)
    ufo_esc2, _, _ = import_glb_under_root(MODELS_DIR / "Ship_Omen.glb", "UFO_Escort2", scale=0.68)

    # Razor-Sharp Saturated Emerald Alien Disintegration Beam
    em_beam = make_empty("VFX_EmeraldBeam")
    mat_em_core = mat_em("Mat_EmCore", (0.18, 1.0, 0.48), strength=14.0)
    mat_em_outer = mat_em("Mat_EmOuter", (0.04, 0.92, 0.35), strength=6.5)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.14, depth=26.0, location=(0, 0, 13.0))
    ec = bpy.context.active_object; ec.data.materials.append(mat_em_core); ec.parent = em_beam
    for rz, rr in [(1.5, 0.72), (5.0, 0.95), (9.0, 1.15)]:
        bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.032, location=(0, 0, rz))
        er = bpy.context.active_object; er.data.materials.append(mat_em_outer); er.parent = em_beam

    # Interstellar Gargantua Black Hole (Pitch-black Void + Horizontal Accretion Disc + Vertical Gravitational Lensing Halo!)
    bh_grp = make_empty("VFX_BlackHole", loc=(0, 20.0, 13.5))
    mat_bh_void = mat_em("Mat_EventHorizon", (0.0, 0.0, 0.0), strength=0.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.9, location=(0, 0, 0))
    eh = bpy.context.active_object; eh.data.materials.append(mat_bh_void); eh.parent = bh_grp
    mat_disc, bh_noise = mat_accretion_disc()
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0, 0, 0), rotation=(math.radians(74), 0, 0))
    disc1 = bpy.context.active_object; disc1.data.materials.append(mat_disc); disc1.parent = bh_grp
    bpy.ops.mesh.primitive_plane_add(size=12.8, location=(0, 0.4, 0), rotation=(math.radians(4), 0, 0))
    disc2 = bpy.context.active_object; disc2.data.materials.append(mat_disc); disc2.parent = bh_grp

    # 6 Jagged Dark Volcanic Rock Meteors with Molten Orange-Red Magma Cracks & Fire Tails!
    mat_met = mat_magma_meteor()
    mat_tail = mat_em("Mat_MeteorTail", (1.0, 0.28, 0.03), strength=5.5)
    meteors = []
    rng = random.Random(2026)
    for mi in range(6):
        mg = make_empty(f"MeteorGrp_{mi}")
        r_m = rng.uniform(0.65, 1.15)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r_m, location=(0, 0, 0))
        m = bpy.context.active_object; m.data.materials.append(mat_met); m.parent = mg
        # Displace slightly for rocky asteroid silhouette
        for v in m.data.vertices:
            v.co *= rng.uniform(0.78, 1.18)
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=r_m*0.58, radius2=0.02, depth=r_m*4.8, location=(0, r_m*2.0, r_m*2.0), rotation=(math.radians(-45), 0, 0))
        tl_m = bpy.context.active_object; tl_m.data.materials.append(mat_tail); tl_m.parent = mg
        meteors.append((mg, m, rng.uniform(-7.5, 7.5), rng.uniform(11, 22), rng.uniform(13, 24)))

    # Compact Glowing Golden Energy Sandal/Orb
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(0, 0, 1.5))
    sandal_orb = bpy.context.active_object; sandal_orb.name = "VFX_SandalOrb"
    sandal_orb.data.materials.append(mat_em("Mat_SandalOrb", (1.0, 0.78, 0.20), strength=14.0))

    # 16 Obsidian-Violet Time-Freeze Monoliths (sharp violet Fresnel rims!)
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

    # Thin Razor-Sharp Triple Prismatic Shockwave Rings (Gold / Cyan / Violet — NO thick white blob!)
    shock_rings = []
    for idx, col in enumerate([(1.0, 0.78, 0.22), (0.12, 0.90, 1.0), (0.76, 0.26, 1.0)]):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.024, location=(0, 0, 1.5))
        sr = bpy.context.active_object; sr.name = f"ShockRing_{idx}"
        sr.data.materials.append(mat_em(f"Mat_SR_{idx}", col, strength=14.0))
        shock_rings.append(sr)

    spark_grp = make_empty("VFX_Sparks")
    mat_spk_gold = mat_em("Mat_SpkGold", (1.0, 0.78, 0.24), strength=11.0)
    mat_spk_em = mat_em("Mat_SpkEmerald", (0.12, 1.0, 0.45), strength=12.0)
    sparks = []
    for k in range(140):
        ang = rng.uniform(0, math.tau); rad = rng.uniform(0.8, 6.5); hz = rng.uniform(0.5, 9.0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.015, depth=rng.uniform(0.22, 0.55),
                                            location=(math.cos(ang)*rad, math.sin(ang)*rad, hz),
                                            rotation=(rng.uniform(-1, 1), rng.uniform(-1, 1), ang))
        sp = bpy.context.active_object; sp.data.materials.append(mat_spk_gold); sp.parent = spark_grp
        sparks.append((sp, ang, rad, hz))

    # --- 4. HIGH-CONTRAST CINEMA LIGHTING (Warm Practical Lantern + Sharp Rim Key + Accent Rim) ---
    lan_ld = bpy.data.lights.new("WarmLanternLight", type='POINT')
    lan_ld.energy = 420.0; lan_ld.color = (1.0, 0.66, 0.26); lan_ld.shadow_soft_size = 0.35
    lan_l = bpy.data.objects.new("WarmLanternLight", lan_ld); scene.collection.objects.link(lan_l)
    lan_l.location = (-3.05, 0.75, 2.55)

    # Subtle cozy key light on Asep's face so portrait pops cleanly against deep twilight!
    face_ld = bpy.data.lights.new("PortraitKeyLight", type='AREA')
    face_ld.energy = 95.0; face_ld.color = (1.0, 0.80, 0.56); face_ld.size = 1.6
    face_l = bpy.data.objects.new("PortraitKeyLight", face_ld); scene.collection.objects.link(face_l)
    face_l.location = (0.6, -2.2, 2.3); look_at(face_l, (0.3, 0.25, 0.8))

    rim_ld = bpy.data.lights.new("MoonRimKey", type='SUN')
    rim_ld.energy = 1.6; rim_ld.color = (0.55, 0.72, 1.0); rim_ld.angle = math.radians(2.2)
    rim_l = bpy.data.objects.new("MoonRimKey", rim_ld); scene.collection.objects.link(rim_l)
    rim_l.rotation_euler = (math.radians(52), math.radians(25), math.radians(150))

    vfx_ld = bpy.data.lights.new("VFXBurstLight", type='POINT')
    vfx_ld.energy = 0.0; vfx_ld.color = (0.14, 1.0, 0.45); vfx_ld.shadow_soft_size = 1.0
    vfx_l = bpy.data.objects.new("VFXBurstLight", vfx_ld); scene.collection.objects.link(vfx_l)
    vfx_l.location = (0, 2.0, 4.0)

    cam_d = bpy.data.cameras.new("AuraV2Cam")
    cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36.0
    cam_d.clip_start = 0.05; cam_d.clip_end = 260.0
    cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.4
    cam = bpy.data.objects.new("AuraV2Cam", cam_d); scene.collection.objects.link(cam)
    scene.camera = cam

    return {
        "scene": scene, "world": world, "comp": comp, "env": env, "cam": cam, "cam_d": cam_d,
        "asep": (asep_root, asep_arm), "dedi": (dedi_root, dedi_arm),
        "alien": (alien_root, alien_arm), "titan": (titan_root, titan_arm),
        "ufos": (ufo_main, ufo_esc1, ufo_esc2), "em_beam": em_beam, "bh": bh_grp, "bh_noise": bh_noise,
        "meteors": meteors, "sandal_orb": sandal_orb, "mono_grp": mono_grp, "monoliths": monoliths,
        "shock_rings": shock_rings, "spark_grp": spark_grp, "sparks": sparks,
        "mat_spk_gold": mat_spk_gold, "mat_spk_em": mat_spk_em,
        "eye_glint": asep_eye_glint, "radio": radio,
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


def apply_v2_frame(S, fr, t, B):
    scene = S["scene"]; world = S["world"]; comp = S["comp"]
    asep_r, asep_a = S["asep"]; dedi_r, dedi_a = S["dedi"]
    alien_r, alien_a = S["alien"]; titan_r, titan_a = S["titan"]
    ufo_m, ufo_e1, ufo_e2 = S["ufos"]
    cam = S["cam"]; cam_d = S["cam_d"]
    lights = S["lights"]

    for obj in (ufo_m, ufo_e1, ufo_e2, alien_r, titan_r, S["em_beam"], S["bh"], S["sandal_orb"], S["mono_grp"], S["spark_grp"], S["eye_glint"]):
        set_vis(obj, False)
    for m, _, _, _, _ in S["meteors"]: set_vis(m, False)
    for sr in S["shock_rings"]: set_vis(sr, False)

    ac_r, ant_r, stl_r, crate = S["props_float"]
    ac_r.location = (-4.0, 3.8, 0.35); ac_r.rotation_euler = (0, 0, 0)
    ant_r.location = (4.2, 5.2, 0.85); ant_r.rotation_euler = (0, 0, 0)
    stl_r.location = (4.4, 2.0, 0.0); stl_r.rotation_euler = (0, 0, 0)
    crate.location = (1.78, -0.10, 0.26)

    # Default Twilight Rooftop Palette (Deep Indigo-Violet Zenith + Warm Burnt-Amber Sunset Horizon!)
    set_sky_palette(world, "sunset", 0.42,
                    (0.36, 0.13, 0.05), (0.05, 0.06, 0.16), (0.010, 0.012, 0.038),
                    (0.58, 0.22, 0.10), 0.35, t)
    lights["lan"].energy = 420.0
    lights["face"].energy = 95.0
    lights["rim"].energy = 1.6; lights["rim"].color = (0.55, 0.72, 1.0)
    lights["vfx"].energy = 0.0
    comp["lens"].inputs["Dispersion"].default_value = 0.003
    comp["impact"].default_value = 0.0
    scene.view_settings.exposure = -0.05
    S["bh_noise"].inputs["W"].default_value = t * 0.65

    # Default Asep sleeping peacefully ON HIS SIDE facing CAMERA (-Y) with head on pillow at +X!
    asep_r.location = (0.05, 0.25, 0.45)
    asep_r.rotation_euler = (0.0, 0.0, -math.pi * 0.5)
    play_action(asep_a, "Lie_Idle", fr)

    # Default Dedi standing cleanly clear of lantern pole on the left!
    dedi_r.location = (-2.35, 2.25, 0.0)
    dedi_r.rotation_euler = (0.0, 0.0, -0.25) # facing toward camera / right
    play_action(dedi_a, "Idle_A", fr)

    t_ufo = B["ufo_in"]; t_laser = B["laser"]; t_swat = B["swat"]
    t_s1s = B["sil1_start"]; t_s1e = B["sil1_end"]
    t_bh = B["blackhole"]; t_eye = B["one_eye"]; t_plug = B["sandal_plug"]
    t_s2s = B["sil2_start"]; t_s2e = B["sil2_end"]
    t_tf = B["time_freeze"]; t_sit = B["asep_situp"]; t_s3s = B["sil3_start"]
    t_snap = B["snap"]; t_pend = B["prismatic_end"]; t_rad = B["radio"]
    t_br = B["loop_bridge"]; t_end = B["loop_end"]

    cam_pos = (0.4, -3.2, 1.6); cam_tgt = (0.2, 0.25, 0.8); cam_fl = 42.0; cam_fstop = 2.4; shake = 0.0

    # =========================================================================
    # ACT 0: HOOK — Cozy Twilight Rooftop Portrait of Sleeping Asep!
    # =========================================================================
    if t < t_ufo:
        u = smooth(0.0, t_ufo, t)
        cam_pos = lerp_v((1.35, -2.15, 1.45), (-0.75, -3.25, 1.75), u)
        cam_tgt = (0.35, 0.25, 0.78)
        cam_fl = lerp(46.0, 36.0, u); cam_fstop = 2.2

    # =========================================================================
    # ACT 1: ALIEN UFO ARMADA & EMERALD DEATH BEAM -> LAZY MOSQUITO SWAT!
    # =========================================================================
    elif t < t_laser:
        set_sky_palette(world, "neon", 0.36,
                        (0.03, 0.20, 0.14), (0.015, 0.05, 0.10), (0.005, 0.012, 0.032),
                        (0.06, 0.35, 0.22), 0.55, t)
        lights["rim"].color = (0.16, 1.0, 0.52); lights["rim"].energy = 2.2
        for uo in (ufo_m, ufo_e1, ufo_e2): set_vis(uo, True)
        u = smooth(t_ufo, t_laser, t)
        ufo_m.location = (0.0, 12.0, lerp(22.0, 11.2, smooth(t_ufo, t_ufo+2.0, t)))
        ufo_m.rotation_euler = (0.15, 0.0, t * 0.45)
        ufo_e1.location = (-9.5, 16.0, 13.5 + math.sin(t*1.5)*0.6); ufo_e1.rotation_euler = (0.1, 0, -0.35)
        ufo_e2.location = (9.5, 16.0, 13.0 + math.cos(t*1.5)*0.6); ufo_e2.rotation_euler = (0.1, 0, 0.35)

        if t < t_ufo + 2.8 or (t > t_ufo + 5.0 and t < t_ufo + 7.2):
            set_vis(alien_r, True)
            alien_r.location = (0.0, 5.5, 4.2 + math.sin(t*2.5)*0.25); alien_r.rotation_euler = (0, 0, 0.0) # facing camera!
            play_action(alien_a, "Waving", fr)
            lights["vfx_obj"].location = (0, 4.2, 4.8); lights["vfx"].color = (0.14, 1.0, 0.48); lights["vfx"].energy = 950.0
            cam_pos = lerp_v((0.4, -0.8, 2.0), (-0.4, -0.2, 2.4), u)
            cam_tgt = (0.0, 8.5, 7.6); cam_fl = 30.0
        else:
            # Clean Dedi warning shot — ZERO pole obstruction, glowing UFOs behind!
            dedi_r.location = (-2.2, 2.0, 0.0); dedi_r.rotation_euler = (0, 0, -0.15)
            play_action(dedi_a, "Waving", fr * 1.4)
            cam_pos = (-2.85, -1.65, 1.55); cam_tgt = (-2.05, 2.0, 1.45); cam_fl = 44.0

    elif t < t_s1s:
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
            asep_r.location = (0.05, 0.25, 0.45); asep_r.rotation_euler = (0, 0, math.pi) # facing UFO!
            play_action(asep_a, "Waving", fr * 1.2)
            set_vis(S["shock_rings"][0], True)
            S["shock_rings"][0].location = (0.0, 3.5 + pa*5.0, 4.5 + pa*4.0); S["shock_rings"][0].rotation_euler = (math.radians(52), 0, 0)
            sr = 0.8 + pa * 9.0; S["shock_rings"][0].scale = (sr, sr, 1.0)
            set_vis(S["spark_grp"], True)
            for sp, ang, rad, hz in S["sparks"]:
                sp.data.materials[0] = S["mat_spk_em"]
                d = 1.0 + pa * (5.5 + rad)
                sp.location = (math.cos(ang)*d, 11.0 + math.sin(ang)*d*0.5, 11.2 + math.cos(hz)*d)
            if pa > 0.38: set_vis(ufo_m, False)
            else: ufo_m.location = (0.0, 11.5, 11.2 + pa*5.0); ufo_m.rotation_euler = (pa*6, pa*4, 0)
            lights["vfx_obj"].location = (0, 8.0, 10.0); lights["vfx"].color = (0.14, 1.0, 0.48); lights["vfx"].energy = 1800.0 * math.exp(-pa*1.5)
            comp["lens"].inputs["Dispersion"].default_value = 0.032 * math.exp(-pa*2.5) + 0.003
            if pa < 0.09: comp["impact"].default_value = 1.0
            shake = 0.14 * math.exp(-pa*2.0)
            cam_pos = (0.6, -5.2, 2.3); cam_tgt = (0.0, 9.5, 8.8); cam_fl = 26.0

    elif t < t_s1e:
        # VACUUM SILENCE #1! Clean intimate close-up of sleeping Asep's FACE under warm lantern (full cap+pillow framed)!
        cam_pos = lerp_v((1.35, -2.05, 1.38), (1.18, -1.85, 1.32), smooth(t_s1s, t_s1e, t))
        cam_tgt = (0.48, 0.22, 0.78); cam_fl = 48.0; cam_fstop = 1.9

    # =========================================================================
    # ACT 2: GARGANTUA BLACK HOLE & VOLCANIC MAGMA METEORS -> ONE GOLDEN EYE!
    # =========================================================================
    elif t < t_eye:
        # Deep Apocalyptic Crimson-Charcoal Sky!
        set_sky_palette(world, "sunset", 0.38,
                        (0.45, 0.07, 0.02), (0.12, 0.02, 0.03), (0.022, 0.006, 0.015),
                        (0.55, 0.12, 0.03), 0.25, t)
        lights["rim"].color = (1.0, 0.36, 0.10); lights["rim"].energy = 2.8
        set_vis(S["bh"], True)
        u = smooth(t_s1e, t_eye, t)
        bhs = smooth(t_s1e, t_bh + 1.2, t) * 1.15
        S["bh"].scale = (bhs, bhs, bhs); S["bh"].rotation_euler = (0, 0, t * 0.5)
        lift = smooth(t_bh, t_eye, t)
        ac_r.location = (-4.0, 3.8, 0.35 + lift*3.8); ac_r.rotation_euler = (lift*1.2, lift*0.8, 0)
        ant_r.location = (4.2, 5.2, 0.85 + lift*4.5); ant_r.rotation_euler = (lift*0.9, -lift*1.1, 0)
        stl_r.location = (4.4, 2.0, lift*3.2); stl_r.rotation_euler = (lift*0.7, 0.5*lift, 0)
        for mg, m_rock, mx, my, mz in S["meteors"]:
            set_vis(mg, True)
            prog = ((t * 0.65 + abs(mx)*0.1) % 1.0)
            mg.location = (mx, my - prog*12.0, mz - prog*14.0)
            mg.rotation_euler = (0.0, 0.0, 0.0) # Fire tail always streams cleanly opposite fall vector!
            m_rock.rotation_euler = (t*1.4, t*0.9, mx)
        dedi_r.location = (-2.0, 1.5 + math.sin(t*3)*0.5, 0.0)
        play_action(dedi_a, "Running_A", fr * 1.3)
        shake = 0.055 * lift
        cam_pos = lerp_v((0.0, -5.6, 2.0), (0.5, -6.2, 2.4), u)
        cam_tgt = (0.0, 15.0, 11.2); cam_fl = 24.0; cam_fstop = 4.0

    elif t < t_s2s:
        set_sky_palette(world, "sunset", 0.36,
                        (0.42, 0.08, 0.02), (0.10, 0.02, 0.04), (0.018, 0.006, 0.018),
                        (0.48, 0.14, 0.04), 0.30, t)
        if t < t_plug:
            set_vis(S["bh"], True); S["bh"].scale = (1.15, 1.15, 1.15)
            # Asep sits up FACING CAMERA (rot_z = 0.25 3/4 portrait!) -> ONE GLOWING GOLDEN EYE!
            asep_r.location = (0.05, 0.25, 0.45); asep_r.rotation_euler = (0.0, 0.0, 0.22)
            tu = smooth(t_eye + 0.35, t_plug, t)
            if tu < 0.20:
                play_action(asep_a, "Sit_Chair_Idle", fr)
                set_vis(S["eye_glint"], True)
                # Dead-center on Protagonist_B's left black eye pupil!
                S["eye_glint"].location = (0.21, 0.24, 1.97)
                S["eye_glint"].rotation_euler = (0, 0, 0.22)
                cam_pos = (0.55, -1.65, 1.98); cam_tgt = (0.08, 0.45, 1.82); cam_fl = 62.0; cam_fstop = 1.8
            else:
                asep_r.rotation_euler = (0.0, 0.0, math.pi) # turns toward Black Hole and throws golden sandal orb!
                play_action(asep_a, "Throw", (t - (t_eye + 0.35)) * 36.0)
                set_vis(S["sandal_orb"], True)
                S["sandal_orb"].location = lerp_v((0.35, 1.2, 1.85), (0.0, 20.0, 13.5), tu)
                cam_pos = (1.8, -4.8, 2.0); cam_tgt = (0.0, 15.0, 11.2); cam_fl = 28.0
        else:
            pa = t - t_plug
            s_col = max(0.001, 1.15 * (1.0 - smooth(0.0, 0.28, pa)))
            set_vis(S["bh"], s_col > 0.02); S["bh"].scale = (s_col, s_col, s_col)
            set_vis(S["shock_rings"][0], True)
            S["shock_rings"][0].location = (0.0, 18.0, 13.5); S["shock_rings"][0].rotation_euler = (math.pi*0.5, 0, 0)
            rs = 1.2 + pa * 13.0; S["shock_rings"][0].scale = (rs, rs, 1.0)
            set_vis(S["spark_grp"], True)
            for sp, ang, rad, hz in S["sparks"]:
                sp.data.materials[0] = S["mat_spk_gold"]
                sp.location = (math.cos(ang)*rad*2.2, 12.0 + math.sin(ang)*5.0, max(0.5, 14.0 - pa*2.5 + math.sin(hz)*3.0))
            comp["lens"].inputs["Dispersion"].default_value = 0.034 * math.exp(-pa*2.8) + 0.003
            if pa < 0.09: comp["impact"].default_value = 1.0
            shake = 0.13 * math.exp(-pa*2.5)
            cam_pos = (0.0, -5.8, 2.2); cam_tgt = (0.0, 17.0, 12.5); cam_fl = 26.0

    elif t < t_s2e:
        # VACUUM SILENCE #2! Cozy warm close-up of sleeping Asep's face (full head+pillow nicely framed)!
        cam_pos = lerp_v((0.05, -2.05, 1.38), (0.22, -1.88, 1.32), smooth(t_s2s, t_s2e, t))
        cam_tgt = (0.48, 0.22, 0.78); cam_fl = 48.0; cam_fstop = 1.9

    # =========================================================================
    # ACT 3: OBSIDIAN-GOLD COSMIC MECHA-TITAN -> ASEP STANDS & SNAPS ONCE!
    # =========================================================================
    elif t < t_sit:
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
        titan_r.rotation_euler = (0.0, 0.0, 0.0) # check Mech_George front facing camera!
        play_action(titan_a, "Shoot", fr * 0.6)
        shake = 0.06 * math.sin(t*16) * (1.0 - smooth(t_tf+1.5, t_sit, t))
        cam_pos = lerp_v((0.0, -5.2, 2.0), (0.0, -6.5, 2.4), smooth(t_s2e, t_sit, t))
        cam_tgt = (0.0, 20.0, 12.0); cam_fl = 26.0; cam_fstop = 4.0

    elif t < t_snap:
        set_sky_palette(world, "cosmic", 0.32,
                        (0.08, 0.03, 0.18), (0.025, 0.015, 0.09), (0.004, 0.004, 0.020),
                        (0.20, 0.08, 0.38), 1.0, t)
        set_vis(S["mono_grp"], True); set_vis(titan_r, True)
        titan_r.location = (0.0, 23.0, -1.0); titan_r.rotation_euler = (0, 0, 0.0)
        asep_r.location = (0.0, 0.25, 0.45); asep_r.rotation_euler = (0, 0, math.pi) # facing Cosmic Titan (+Y)!
        if t < t_s3s:
            play_action(asep_a, "Sit_Chair_StandUp", (t - t_sit) * 24.0)
            cam_pos = (2.0, -3.4, 1.9); cam_tgt = (0.0, 7.0, 5.0); cam_fl = 32.0
        else:
            play_action(asep_a, "Idle_A", fr)
            cam_pos = (-1.1, -2.4, 2.0); cam_tgt = (0.0, 19.0, 10.5); cam_fl = 36.0; cam_fstop = 2.0

    elif t < t_rad:
        # NUCLEAR PRISMATIC FINGER SNAP! Over-the-shoulder hero view as thin gold-cyan-violet rings blast Titan into deep space!
        set_sky_palette(world, "cosmic", 0.44,
                        (0.14, 0.08, 0.28), (0.04, 0.03, 0.14), (0.006, 0.006, 0.028),
                        (0.32, 0.16, 0.56), 1.0, t)
        pa = t - t_snap
        set_vis(S["mono_grp"], True); set_vis(titan_r, True); set_vis(S["spark_grp"], True)
        asep_r.location = (0.0, 0.25, 0.45); asep_r.rotation_euler = (0, 0, math.pi) # facing Titan (+Y) hero silhouette!
        play_action(asep_a, "Waving", fr)
        titan_r.location = (0.0, 23.0 + pa*20.0, -1.0 + pa*16.0)
        titan_r.rotation_euler = (pa*2.2, pa*2.8, pa*1.8)
        for mo, ang, rad, hz in S["monoliths"]:
            mo.location = (math.cos(ang)*(rad + pa*12.0), 9.0 + math.sin(ang)*rad + pa*16.0, hz + pa*8.0)
            mo.rotation_euler = (pa*3.5, pa*2.5, ang)
        for si, sr in enumerate(S["shock_rings"]):
            set_vis(sr, True)
            s_rad = 1.6 + max(0.0, pa - si*0.10) * 14.0
            sr.location = (0.0, 6.0 + pa*7.0, 4.5 + pa*4.0)
            sr.rotation_euler = (math.radians(78), 0, 0)
            sr.scale = (s_rad, s_rad, 1.0)
        for sp, ang, rad, hz in S["sparks"]:
            sp.data.materials[0] = S["mat_spk_gold"]
            d = 2.0 + rad + pa * 11.0
            sp.location = (math.cos(ang)*d, 6.0 + math.sin(ang)*d*0.5, 4.0 + (hz - 3.0)*pa*2.5)
        lights["vfx_obj"].location = (0, 4.0, 5.0); lights["vfx"].color = (1.0, 0.80, 0.34); lights["vfx"].energy = 1600.0 * math.exp(-pa*1.4)
        comp["lens"].inputs["Dispersion"].default_value = 0.036 * math.exp(-pa*2.2) + 0.004
        if pa < 0.09: comp["impact"].default_value = 1.0
        shake = 0.16 * math.exp(-pa*1.8)
        cam_pos = (0.0, -5.6, 2.3); cam_tgt = (0.0, 17.0, 10.0); cam_fl = 24.0; cam_fstop = 4.0

    # =========================================================================
    # ACT 4: DETAILED ALIEN WALKIE-TALKIE APOLOGY -> SEAMLESS LOOP TO FRAME 0!
    # =========================================================================
    elif t < t_br:
        u = smooth(t_rad, t_br, t)
        cam_pos = lerp_v((1.72, -1.24, 0.96), (1.76, -1.04, 0.90), u)
        cam_tgt = (1.77, -0.12, 0.68); cam_fl = 54.0; cam_fstop = 2.0

    else:
        # Smooth glide straight back to EXACT Frame 0 framing!
        u = smooth(t_br, t_end, t)
        cam_pos = lerp_v((2.05, -2.85, 1.75), (1.35, -2.15, 1.45), u)
        cam_tgt = (0.35, 0.25, 0.78)
        cam_fl = lerp(40.0, 46.0, u); cam_fstop = 2.2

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

    tl = json.loads((AUDIO_V2 / "timeline_aura_v2.json").read_text())
    B = tl["beats"]; fps = int(tl["fps"]); total_f = int(tl["total_frames_24fps"])
    H = args.width * 16 // 9
    S = build_v2_scene(width=args.width, height=H, fps=fps, samples=args.samples)
    scene = S["scene"]

    blend_out = ASSETS / "Blender-V2" / "Asep_Cosmic_Aura_V2.blend"
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    print(f"[BLEND V2 SAVED] {blend_out}", flush=True)

    if args.mode == "keyframes":
        QC_V2.mkdir(parents=True, exist_ok=True)
        shots = [
            ("01_HookRooftop", 1.2),
            ("02_UFOArmada", B["ufo_in"] + 1.4),
            ("03_DediWarning", B["ufo_in"] + 3.6),
            ("04_EmeraldBeam", B["laser"] + 0.25),
            ("05_SwatBoom", B["swat"] + 0.25),
            ("06_SleepyAsep1", B["sil1_start"] + 0.8),
            ("07_BlackHoleMeteors", B["blackhole"] + 2.2),
            ("08_OneGoldenEye", B["one_eye"] + 0.25),
            ("09_BlackHolePlug", B["sandal_plug"] + 0.25),
            ("10_CosmicMechaTitan", B["time_freeze"] + 2.4),
            ("11_PrismaticSnap", B["snap"] + 0.35),
            ("12_AlienRadioEnd", B["radio"] + 1.2),
        ]
        t0 = time.perf_counter()
        for name, kt in shots:
            fr = max(0, min(total_f - 1, int(round(kt * fps))))
            apply_v2_frame(S, fr, kt, B)
            scene.render.filepath = str(QC_V2 / f"KF_{name}.png")
            f0 = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            print(f"[KF V2] {name} (t={kt:.2f}s) -> {time.perf_counter()-f0:.2f}s", flush=True)
        print(f"[KF V2 DONE] 12 keyframes in {time.perf_counter()-t0:.2f}s", flush=True)
        return

    FRAMES_V2.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    for fr in range(args.start_frame, total_f):
        op = FRAMES_V2 / f"f_{fr:05d}.png"
        if op.is_file() and op.stat().st_size > 10000:
            continue
        kt = fr / float(fps)
        apply_v2_frame(S, fr, kt, B)
        scene.render.filepath = str(op)
        bpy.ops.render.render(write_still=True)
        if fr == args.start_frame or fr % 48 == 0 or fr == total_f - 1:
            el = time.perf_counter() - t0
            print(f"[RENDER V2] f={fr+1}/{total_f} ({(fr-args.start_frame+1)/max(0.1,el):.2f} fps, {el:.1f}s)", flush=True)


if __name__ == "__main__":
    main()
