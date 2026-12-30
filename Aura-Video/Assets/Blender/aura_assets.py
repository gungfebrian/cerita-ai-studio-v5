"""
Blender 5.3.1 (Apple Silicon Metal) Procedural 3D Asset & VFX Library
Project: AURA VIDEO — "JANGAN BANGUNIN ASEP"
Saved in: Cerita-AI/Aura-Video/Assets/Blender/aura_assets.py

Builds:
- Version-safe Blender 5.3 EEVEE Metal + AgX + Compositor (Bloom + Streaks + Chromatic Aberration + Impact Frames)
- Rich stylized Golden Paddy/Wheat Valley + Pine Mountains + Distant Village Spires + Haystack + Cloud Sea Crater
- 4 Iconic Characters: Asep (knit sweater, red-gold scarf & bell, swappable eye states, mouth straw),
  Ujang (white beanie, apron, hand-linked "JANGAN BANGUNIN ASEP" sign),
  Boss 1 Pendekar Tanduk Emas (navy-gold armor, horned jewel helm, beard, shatterable broadsword),
  Boss 2 Meteor Api Raksasa (4D noise magma fire shader),
  Boss 3 Raksasa Akhir Dunia (colossal obsidian body + blazing golden Fresnel rim + solar crown + blazing eyes)
- God-Tier Aura VFX: Sky-Piercing Golden Pillar, Swirling Sky Vortex, 8-Pointed Golden Magic Circle,
  Cosmic Starry Galaxy Portal, Levitating Straw/Spark Burst, Double Expanding Shockwave Rings!
"""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Euler

IS_B5 = bpy.app.version >= (5, 0, 0)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_mat_alpha_blend(mat):
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = 'BLENDED'
    elif hasattr(mat, "blend_method"):
        mat.blend_method = 'BLEND'


def configure_eevee_metal(scene, width=1080, height=1920, fps=24, samples=24):
    scene.render.engine = 'BLENDER_EEVEE' if IS_B5 else 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.compression = 15

    scene.eevee.taa_render_samples = samples
    scene.eevee.use_raytracing = True
    if hasattr(scene.eevee, "volumetric_tile_size"):
        scene.eevee.volumetric_tile_size = '4'
    if hasattr(scene.eevee, "volumetric_samples"):
        scene.eevee.volumetric_samples = 48

    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.42

    # AgX Filmic Punchy tone-mapping — stops bright gold/cyan aura from muddying!
    scene.view_settings.view_transform = 'AgX'
    for lk in ('AgX - Punchy', 'AgX - High Contrast', 'Punchy', 'None'):
        try:
            scene.view_settings.look = lk
            break
        except TypeError:
            continue
    scene.view_settings.exposure = -0.35
    scene.view_settings.gamma = 1.0


def setup_vfx_compositor(scene):
    """Blender 5.3.1 verified Compositor: HDR Bloom + Anamorphic Streaks + Chromatic Aberration + Impact Frame."""
    if IS_B5:
        ng = bpy.data.node_groups.new("AuraComp", "CompositorNodeTree")
        scene.compositing_node_group = ng
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        out_node = ng.nodes.new("NodeGroupOutput")
        out_in = out_node.inputs[0]
        nodes, links = ng.nodes, ng.links
    else:
        scene.use_nodes = True
        ng = scene.node_tree
        ng.nodes.clear()
        out_node = ng.nodes.new("CompositorNodeComposite")
        out_in = out_node.inputs["Image"]
        nodes, links = ng.nodes, ng.links

    rl = nodes.new("CompositorNodeRLayers")

    # 1. Soft HDR Bloom (Fog Glow / Bloom on all emissive aura > 0.95)
    bloom = nodes.new("CompositorNodeGlare")
    if IS_B5:
        bloom.inputs["Type"].default_value = "Bloom"
        bloom.inputs["Quality"].default_value = "High"
        bloom.inputs["Threshold"].default_value = 0.92
        bloom.inputs["Strength"].default_value = 0.85
        bloom.inputs["Size"].default_value = 0.68
    else:
        bloom.glare_type = 'FOG_GLOW'
        bloom.quality = 'HIGH'
        bloom.threshold = 0.92

    # 2. Horizontal Anamorphic Streaks (sleek cinema lens glint — never overpowering!)
    streaks = nodes.new("CompositorNodeGlare")
    if IS_B5:
        streaks.inputs["Type"].default_value = "Streaks"
        streaks.inputs["Quality"].default_value = "High"
        streaks.inputs["Threshold"].default_value = 5.5
        streaks.inputs["Strength"].default_value = 0.42
        streaks.inputs["Streaks"].default_value = 2
        streaks.inputs["Streaks Angle"].default_value = 0.0
        streaks.inputs["Fade"].default_value = 0.85
    else:
        streaks.glare_type = 'STREAKS'
        streaks.threshold = 5.5
        streaks.streaks = 2

    # 3. Chromatic Aberration (Lens Distortion — spikes on aura hits!)
    lens = nodes.new("CompositorNodeLensdist")
    lens.inputs["Distortion"].default_value = -0.008
    lens.inputs["Dispersion"].default_value = 0.004
    if "Fit" in lens.inputs:
        lens.inputs["Fit"].default_value = True

    # 4. Impact Frame Mix (B&W high-contrast anime punch for 1-2 frames on massive drops!)
    ramp = nodes.new("ShaderNodeValToRGB" if IS_B5 else "CompositorNodeValToRGB")
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.02, 0.02, 0.04, 1.0)
    ramp.color_ramp.elements[1].position = 0.36
    ramp.color_ramp.elements[1].color = (1.0, 0.96, 0.86, 1.0)

    if IS_B5:
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        mix_fac, mix_a, mix_b, mix_out = mix.inputs["Factor"], mix.inputs["A"], mix.inputs["B"], mix.outputs["Result"]
    else:
        mix = nodes.new("CompositorNodeMixRGB")
        mix_fac, mix_a, mix_b, mix_out = mix.inputs["Fac"], mix.inputs[1], mix.inputs[2], mix.outputs["Image"]
    mix_fac.default_value = 0.0

    links.new(rl.outputs["Image"], bloom.inputs["Image"])
    links.new(bloom.outputs["Image"], streaks.inputs["Image"])
    links.new(streaks.outputs["Image"], lens.inputs["Image"])
    links.new(lens.outputs["Image"], ramp.inputs[0])
    links.new(lens.outputs["Image"], mix_a)
    links.new(ramp.outputs[0], mix_b)
    links.new(mix_out, out_in)
    return {"bloom": bloom, "streaks": streaks, "lens": lens, "impact_fac": mix_fac}


# MARK: - Procedural Material Library (Tactile Knit, Warm Skin, Gold Armor, Magma, Nebula, Golden Aura!)

def mat_principled(name, color, rough=0.55, metal=0.0, coat=0.0, emit_col=None, emit_str=0.0, bump_scale=0.0, bump_str=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color[:3], 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emit_col is not None and emit_str > 0:
        bsdf.inputs["Emission Color"].default_value = (*emit_col[:3], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    if bump_scale > 0 and bump_str > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 8.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def mat_knit_sweater(name, color, scale=42.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.55

    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'X'
    wave.inputs["Scale"].default_value = scale
    wave.inputs["Distortion"].default_value = 3.2
    wave.inputs["Detail"].default_value = 4.0

    mixc = nt.nodes.new("ShaderNodeMix")
    mixc.data_type = 'RGBA'
    mixc.inputs["A"].default_value = (color[0]*0.74, color[1]*0.74, color[2]*0.74, 1.0)
    mixc.inputs["B"].default_value = (min(1, color[0]*1.14), min(1, color[1]*1.14), min(1, color[2]*1.14), 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.012

    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], mixc.inputs["Factor"])
    nt.links.new(mixc.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def mat_emission(name, color, strength=25.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color[:3], 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def mat_titan_gold_aura(name="Mat_TitanAura"):
    """Obsidian-black silhouette with BLAZING GOLDEN FRESNEL EDGE AURA (exact Boss 3 look!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.46
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    dark = nt.nodes.new("ShaderNodeBsdfPrincipled")
    dark.inputs["Base Color"].default_value = (0.015, 0.012, 0.022, 1.0)
    dark.inputs["Roughness"].default_value = 0.85

    gold_em = nt.nodes.new("ShaderNodeEmission")
    gold_em.inputs["Color"].default_value = (1.0, 0.72, 0.16, 1.0)
    gold_em.inputs["Strength"].default_value = 26.0

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(dark.outputs["BSDF"], mix.inputs[1])
    nt.links.new(gold_em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def mat_meteor_magma(name="Mat_MeteorMagma"):
    """Blazing 4D-Noise Fiery Molten Meteor Shader!"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = '4D'
    noise.inputs["Scale"].default_value = 3.8
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Distortion"].default_value = 1.6

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.24
    ramp.color_ramp.elements[0].color = (0.08, 0.01, 0.0, 1.0)
    e1 = ramp.color_ramp.elements.new(0.48)
    e1.color = (0.95, 0.22, 0.02, 1.0)
    ramp.color_ramp.elements[2].position = 0.72
    ramp.color_ramp.elements[2].color = (1.0, 0.88, 0.35, 1.0)

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 16.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat, noise


def mat_galaxy_portal(name="Mat_GalaxyPortal"):
    """Swirling GIGANTIC Deep Indigo + Glowing White-Blue Starry Nebula Ring Portal (DITHERED for 14x faster Metal EEVEE!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = 'DITHERED'
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Map Generated [0..1] -> [-1..1] centered on plane so QUADRATIC_SPHERE fills the ENTIRE 24m disc!
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    mp.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = 'QUADRATIC_SPHERE'

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = '4D'
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Distortion"].default_value = 2.2

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 26.0
    star_ramp = nt.nodes.new("ShaderNodeValToRGB")
    star_ramp.color_ramp.elements[0].position = 0.0
    star_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    star_ramp.color_ramp.elements[1].position = 0.14
    star_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.25
    col_ramp.color_ramp.elements[0].color = (0.02, 0.05, 0.26, 1.0)
    m1 = col_ramp.color_ramp.elements.new(0.60)
    m1.color = (0.18, 0.54, 1.0, 1.0)
    col_ramp.color_ramp.elements[2].position = 0.86
    col_ramp.color_ramp.elements[2].color = (0.96, 0.98, 1.0, 1.0)

    edge_ramp = nt.nodes.new("ShaderNodeValToRGB")
    edge_ramp.color_ramp.elements[0].position = 0.02
    edge_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_hi = edge_ramp.color_ramp.elements.new(0.14)
    e_hi.color = (1.0, 1.0, 1.0, 1.0)
    edge_ramp.color_ramp.elements[2].position = 0.28
    edge_ramp.color_ramp.elements[2].color = (0.0, 0.0, 0.0, 1.0)

    alpha_ramp = nt.nodes.new("ShaderNodeValToRGB")
    alpha_ramp.color_ramp.elements[0].position = 0.02
    alpha_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    alpha_ramp.color_ramp.elements[1].position = 0.12
    alpha_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    add1 = nt.nodes.new("ShaderNodeVectorMath"); add1.operation = 'ADD'
    add2 = nt.nodes.new("ShaderNodeVectorMath"); add2.operation = 'ADD'
    sc_edge = nt.nodes.new("ShaderNodeVectorMath"); sc_edge.operation = 'SCALE'; sc_edge.inputs["Scale"].default_value = 1.65

    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.85
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mixs = nt.nodes.new("ShaderNodeMixShader")

    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], star_ramp.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], col_ramp.inputs["Fac"])
    nt.links.new(grad.outputs["Fac"], edge_ramp.inputs["Fac"])
    nt.links.new(grad.outputs["Fac"], alpha_ramp.inputs["Fac"])

    nt.links.new(col_ramp.outputs["Color"], add1.inputs[0])
    nt.links.new(star_ramp.outputs["Color"], add1.inputs[1])
    nt.links.new(edge_ramp.outputs["Color"], sc_edge.inputs[0])
    nt.links.new(add1.outputs["Vector"], add2.inputs[0])
    nt.links.new(sc_edge.outputs["Vector"], add2.inputs[1])
    nt.links.new(add2.outputs["Vector"], em.inputs["Color"])

    nt.links.new(alpha_ramp.outputs["Color"], mixs.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mixs.inputs[1])
    nt.links.new(em.outputs["Emission"], mixs.inputs[2])
    nt.links.new(mixs.outputs["Shader"], out.inputs["Surface"])
    return mat, noise


def mat_aura_beam(name="Mat_AuraBeam", color=(1.0, 0.86, 0.48), strength=24.0):
    """Translucent Fresnel-edged glowing energy column / shockwave aura."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    set_mat_alpha_blend(mat)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.noise_dimensions = '4D'; noise.inputs["Scale"].default_value = 4.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color[:3], 1.0)
    em.inputs["Strength"].default_value = strength
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(lw.outputs["Facing"], mul.inputs[0])
    nt.links.new(noise.outputs["Fac"], mul.inputs[1])
    nt.links.new(mul.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat, noise


def mat_image_texture(name, img_path, emit_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    img = bpy.data.images.load(str(img_path), check_existing=True)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.78
    if emit_strength > 0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


# MARK: - Geometry Helpers (Beveled Blocky-Sculpted Viral Charm!)

def add_bevel_cyl(name, r, h, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None, segs=32, bevel=0.045):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", 'BEVEL')
        mod.width = bevel
        mod.segments = 4
    bpy.ops.object.shade_smooth()
    if mat: obj.data.materials.append(mat)
    if parent: obj.parent = parent
    return obj


def add_bevel_box(name, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", 'BEVEL')
        mod.width = bevel
        mod.segments = 4
    bpy.ops.object.shade_smooth()
    if mat: obj.data.materials.append(mat)
    if parent: obj.parent = parent
    return obj


def add_sphere(name, r, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None, segs=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=16, radius=r, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.shade_smooth()
    if mat: obj.data.materials.append(mat)
    if parent: obj.parent = parent
    return obj


def make_empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    em = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(em)
    em.location = loc
    em.rotation_euler = rot
    if parent: em.parent = parent
    return em


# MARK: - World & Epic Landscape (Golden Paddy Field, Pine Mountains, Haystack, Cloud Crater!)

def build_world_and_sky(scene):
    world = bpy.data.worlds.new("AuraSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.15

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    # Day Sky Ramp (rich sunlit coastal blue zenith -> luminous warm golden-hour horizon!)
    day_r = nt.nodes.new("ShaderNodeValToRGB")
    day_r.color_ramp.elements[0].position = 0.0
    day_r.color_ramp.elements[0].color = (0.98, 0.78, 0.42, 1.0)
    m_d = day_r.color_ramp.elements.new(0.24)
    m_d.color = (0.56, 0.74, 0.94, 1.0)
    day_r.color_ramp.elements[2].position = 0.62
    day_r.color_ramp.elements[2].color = (0.14, 0.34, 0.68, 1.0)

    # Eclipse Twilight Ramp (dramatic purple-amber Boss 3 sky — luminous & cinematic, NEVER pitch black!)
    ecl_r = nt.nodes.new("ShaderNodeValToRGB")
    ecl_r.color_ramp.elements[0].position = 0.0
    ecl_r.color_ramp.elements[0].color = (0.88, 0.46, 0.24, 1.0)
    m_e = ecl_r.color_ramp.elements.new(0.24)
    m_e.color = (0.36, 0.18, 0.44, 1.0)
    ecl_r.color_ramp.elements[2].position = 0.65
    ecl_r.color_ramp.elements[2].color = (0.08, 0.05, 0.18, 1.0)

    mix_sky = nt.nodes.new("ShaderNodeMix")
    mix_sky.data_type = 'RGBA'
    mix_sky.inputs["Factor"].default_value = 0.0

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], day_r.inputs["Fac"])
    nt.links.new(sep.outputs["Z"], ecl_r.inputs["Fac"])
    nt.links.new(day_r.outputs["Color"], mix_sky.inputs["A"])
    nt.links.new(ecl_r.outputs["Color"], mix_sky.inputs["B"])
    nt.links.new(mix_sky.outputs["Result"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # IMPORTANT: Do NOT connect VolumeScatter to infinite World.Volume (swallows sunlight in EEVEE!).
    return {"sky_eclipse_fac": mix_sky.inputs["Factor"], "bg_strength": bg.inputs["Strength"]}


def build_valley_environment(sign_img_path):
    """Golden paddy field + haystack + misty mountains + pine silhouette trees + blazing sun + cloud crater!"""
    env = make_empty("ENV_Root")

    # 1. Rolling Golden Wheat/Paddy Valley Ground
    mat_field = mat_principled("Mat_GoldField", (0.62, 0.42, 0.10), rough=0.88, bump_scale=28.0, bump_str=0.65)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=48, y_subdivisions=48, size=90.0, location=(0, 12, 0))
    ground = bpy.context.active_object
    ground.name = "ValleyGround"
    for v in ground.data.vertices:
        d = math.hypot(v.co.x, v.co.y)
        if d > 6.5:
            v.co.z += (math.sin(v.co.x * 0.12) * math.cos(v.co.y * 0.10)) * 0.85
    bpy.ops.object.shade_smooth()
    ground.data.materials.append(mat_field)
    ground.parent = env

    # 2. Lush Golden Wheat / Paddy Stalk Clumps scattered densely around the foreground & midground!
    mat_stalk = mat_principled("Mat_WheatStalk", (0.84, 0.62, 0.16), rough=0.72, emit_col=(0.85, 0.58, 0.12), emit_str=0.06)
    bm = bmesh.new()
    rng = random.Random(42)
    for _ in range(1600):
        ang = rng.uniform(0, math.tau)
        rad = rng.uniform(2.1, 24.0)
        x = math.cos(ang) * rad
        y = math.sin(ang) * rad + 4.5
        if y < -6.0: continue
        h = rng.uniform(0.65, 1.35)
        lean_x = rng.uniform(-0.18, 0.18)
        lean_y = rng.uniform(-0.18, 0.18)
        w = 0.032
        v0 = bm.verts.new((x - w, y, 0.0))
        v1 = bm.verts.new((x + w, y, 0.0))
        v2 = bm.verts.new((x + lean_x, y + lean_y, h))
        bm.faces.new((v0, v1, v2))
    wheat_mesh = bpy.data.meshes.new("WheatStalksMesh")
    bm.to_mesh(wheat_mesh); bm.free()
    wheat_obj = bpy.data.objects.new("WheatStalks", wheat_mesh)
    bpy.context.scene.collection.objects.link(wheat_obj)
    wheat_obj.data.materials.append(mat_stalk)
    wheat_obj.parent = env

    # 3. Giant Golden Haystack Mound (Asep's royal nap throne!)
    mat_hay = mat_principled("Mat_Haystack", (0.88, 0.66, 0.18), rough=0.92, bump_scale=36.0, bump_str=0.85)
    hay = add_sphere("HaystackMound", r=1.85, scale=(1.25, 1.05, 0.78), loc=(0.0, 0.0, 0.55), mat=mat_hay, parent=env, segs=36)
    for v in hay.data.vertices:
        v.co.x += math.sin(v.co.z * 9.0 + v.co.y * 7.0) * 0.08
        v.co.y += math.cos(v.co.x * 8.0) * 0.08
        if v.co.z < -0.7: v.co.z = -0.7

    # Radiating hay tuft spikes around haystack edges for authentic @idlemerchantrng fluff!
    bm_h = bmesh.new()
    for _ in range(420):
        u = rng.uniform(0, math.tau)
        v_a = rng.uniform(0.05, 1.35)
        bx = math.cos(u) * math.sin(v_a) * 2.15
        by = math.sin(u) * math.sin(v_a) * 1.85
        bz = max(0.05, math.cos(v_a) * 1.32 + 0.55)
        dx = math.cos(u) * 0.28 + rng.uniform(-0.1, 0.1)
        dy = math.sin(u) * 0.28 + rng.uniform(-0.1, 0.1)
        dz = rng.uniform(0.06, 0.26)
        p0 = bm_h.verts.new((bx - 0.02, by, bz))
        p1 = bm_h.verts.new((bx + 0.02, by, bz))
        p2 = bm_h.verts.new((bx + dx, by + dy, bz + dz))
        bm_h.faces.new((p0, p1, p2))
    ht_m = bpy.data.meshes.new("HayTuftsMesh"); bm_h.to_mesh(ht_m); bm_h.free()
    ht_o = bpy.data.objects.new("HayTufts", ht_m)
    bpy.context.scene.collection.objects.link(ht_o)
    ht_o.data.materials.append(mat_stalk); ht_o.parent = env

    # 4. Distant Misty Mountain Range + Pine Forest Silhouettes + Fantasy Castle/Village Towers
    mat_mtn = mat_principled("Mat_Mountain", (0.58, 0.50, 0.44), rough=0.95)
    for mx, my, rx, rz in [(-18, 46, 22, 13), (0, 50, 26, 15.5), (19, 45, 22, 12.5)]:
        add_sphere(f"Mtn_{mx}", r=1.0, scale=(rx, 11.0, rz), loc=(mx, my, 1.0), mat=mat_mtn, parent=env, segs=24)

    # Pine tree silhouettes along mountain base (direct verts, 100% version-safe!)
    mat_pine = mat_principled("Mat_Pine", (0.20, 0.17, 0.12), rough=0.95)
    bm_p = bmesh.new()
    for _ in range(190):
        px = rng.uniform(-28.0, 28.0)
        py = rng.uniform(22.0, 41.0)
        pz = max(0.0, (py - 26.0) * 0.25)
        ph = rng.uniform(1.5, 3.8)
        pr = ph * 0.25
        top = bm_p.verts.new((px, py, pz + ph))
        ring = [bm_p.verts.new((px + math.cos(k*math.tau/5)*pr, py + math.sin(k*math.tau/5)*pr, pz)) for k in range(5)]
        for k in range(5):
            bm_p.faces.new((ring[k], ring[(k+1)%5], top))
    pm = bpy.data.meshes.new("PinesMesh"); bm_p.to_mesh(pm); bm_p.free()
    po = bpy.data.objects.new("PineForest", pm); bpy.context.scene.collection.objects.link(po)
    po.data.materials.append(mat_pine); po.parent = env

    # Distant Silhouette Castle/Village Towers on Left Horizon (gives epic fantasy scale!)
    mat_cast = mat_principled("Mat_Castle", (0.14, 0.14, 0.20), rough=0.85)
    for tx, ty, tw, th in [(-11.5, 25, 1.4, 5.5), (-9.6, 26, 1.1, 4.2), (-13.2, 26, 1.2, 4.8)]:
        add_bevel_box(f"Tower_{tx}", size=(tw, tw, th), loc=(tx, ty, th*0.5), mat=mat_cast, parent=env, bevel=0.05)
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=tw*0.85, depth=2.2, location=(tx, ty, th + 1.1))
        roof = bpy.context.active_object; roof.data.materials.append(mat_cast); roof.parent = env

    # 5. Blazing Golden Sun Orb behind mountains!
    mat_sun = mat_emission("Mat_SunOrb", (1.0, 0.90, 0.62), strength=22.0)
    sun_orb = add_sphere("SunOrb", r=3.4, loc=(0.0, 62.0, 20.0), mat=mat_sun, parent=env)

    # 6. Wooden Sign: "JANGAN BANGUNIN ASEP" (Plantable in haystack OR parent-linkable to Ujang's hand!)
    sign_root = make_empty("Sign_JanganBangunin", loc=(0.62, -1.55, 0.0))
    mat_wood = mat_principled("Mat_SignWood", (0.28, 0.17, 0.09), rough=0.88)
    add_bevel_cyl("SignPost", r=0.04, h=1.15, loc=(0, 0, 0.55), mat=mat_wood, parent=sign_root, segs=12, bevel=0.008)
    board = add_bevel_box("SignBoard", size=(0.92, 0.06, 0.52), loc=(0, 0, 1.05), mat=mat_wood, parent=sign_root, bevel=0.015)
    # Front readable plane with crisp "JANGAN BANGUNIN ASEP" texture
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, -0.035, 1.05), rotation=(math.pi*0.5, 0, 0))
    sf = bpy.context.active_object; sf.name = "SignFace"; sf.scale = (0.88, 0.48, 1.0)
    sf.data.materials.append(mat_image_texture("Mat_SignTex", sign_img_path, emit_strength=0.18))
    sf.parent = sign_root

    # 7. Epic Stratosphere Cloud-Sea Crater Group (Warm Sunset Peach-Lavender Clouds + Glowing Golden Valley Core!)
    cloud_grp = make_empty("CloudCraterGroup", loc=(0, 0, 45.0))
    mat_cloud = mat_principled("Mat_FluffyCloud", (0.78, 0.56, 0.54), rough=0.96, bump_scale=3.2, bump_str=0.55)
    for ci in range(44):
        ang = ci * math.tau / 44.0
        for ring_r, z_off, sz in [(4.2, 0.0, 2.3), (7.5, 0.4, 3.0), (12.0, 0.8, 4.2)]:
            cx = math.cos(ang + ring_r*0.1) * ring_r
            cy = math.sin(ang + ring_r*0.1) * ring_r
            add_sphere(f"Cloud_{ci}_{ring_r}", r=sz, scale=(1.2, 1.2, 0.65), loc=(cx, cy, z_off), mat=mat_cloud, parent=cloud_grp, segs=12)
    mat_cval = mat_emission("Mat_CraterValley", (1.0, 0.68, 0.18), strength=3.6)
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=6.0, fill_type='NGON', location=(0, 0, -2.5))
    cv = bpy.context.active_object; cv.name = "CraterValleyGlow"; cv.data.materials.append(mat_cval); cv.parent = cloud_grp
    cloud_grp.hide_render = True; cloud_grp.hide_viewport = True

    return {"root": env, "sun_orb": sun_orb, "sign": sign_root, "cloud_crater": cloud_grp}


# MARK: - 4 Iconic Character Rigs (Asep, Ujang, Boss 1 Pendekar, Boss 3 Raksasa!)

def build_asep():
    """ASEP — Sleepy, cozy, ridiculously OP protagonist with green knitted sweater, red-gold scarf & bell, mouth straw & 3 eye states!"""
    root = make_empty("ASEP_Root")
    skin = mat_principled("Mat_AsepSkin", (0.82, 0.60, 0.46), rough=0.58, coat=0.05)
    hair = mat_principled("Mat_AsepHair", (0.18, 0.11, 0.07), rough=0.48, coat=0.18, bump_scale=28.0, bump_str=0.25)
    sweater = mat_knit_sweater("Mat_AsepSweater", (0.16, 0.42, 0.12), scale=44.0)
    scarf = mat_knit_sweater("Mat_AsepScarf", (0.78, 0.10, 0.10), scale=50.0)
    gold = mat_principled("Mat_GoldBell", (0.96, 0.76, 0.20), rough=0.22, metal=0.92)
    pants = mat_knit_sweater("Mat_AsepPants", (0.34, 0.21, 0.11), scale=38.0)
    boots = mat_principled("Mat_AsepBoots", (0.28, 0.16, 0.09), rough=0.65)
    straw_m = mat_principled("Mat_StrawMouth", (0.94, 0.80, 0.34), rough=0.55, emit_col=(0.95, 0.82, 0.35), emit_str=0.25)
    black_m = mat_principled("Mat_FaceInk", (0.04, 0.03, 0.03), rough=0.4)
    glow_eye_m = mat_emission("Mat_AsepGlowEye", (0.78, 0.94, 1.0), strength=42.0)
    sclera_m = mat_emission("Mat_AsepSclera", (0.94, 0.96, 1.0), strength=1.4)
    iris_m = mat_emission("Mat_AsepIris", (0.42, 0.72, 1.0), strength=3.5)

    pelvis = make_empty("Asep_Pelvis", loc=(0, 0, 0.72), parent=root)
    legs = []
    for side, sx in [("L", -0.17), ("R", 0.17)]:
        hip = make_empty(f"Asep_Hip_{side}", loc=(sx, 0, 0), parent=pelvis)
        add_bevel_cyl(f"Asep_Leg_{side}", 0.135, 0.62, loc=(0, 0, -0.31), mat=pants, parent=hip, bevel=0.035)
        add_bevel_box(f"Asep_Boot_{side}", (0.25, 0.34, 0.18), loc=(0, -0.05, -0.63), mat=boots, parent=hip, bevel=0.04)
        legs.append(hip)

    torso = make_empty("Asep_Torso", loc=(0, 0, 0.06), parent=pelvis)
    add_bevel_box("Asep_Chest", (0.64, 0.38, 0.68), loc=(0, 0, 0.34), mat=sweater, parent=torso, bevel=0.08)
    # Cozy red-gold scarf & gold bell!
    bpy.ops.mesh.primitive_torus_add(major_radius=0.25, minor_radius=0.085, location=(0, 0, 0.68))
    sc_ring = bpy.context.active_object; sc_ring.data.materials.append(scarf); sc_ring.parent = torso
    bpy.ops.object.shade_smooth()
    add_bevel_box("Asep_ScarfTail", (0.16, 0.08, 0.34), loc=(-0.18, -0.22, 0.50), rot=(0.15, 0, 0.22), mat=scarf, parent=torso, bevel=0.03)
    add_sphere("Asep_GoldBell", 0.058, loc=(-0.15, -0.26, 0.58), mat=gold, parent=torso)

    # Articulated Arms + Right Hand Socket (for pointing 1 glowing finger & flicking golden straw!)
    arms = {}
    for side, sx in [("L", -0.42), ("R", 0.42)]:
        sh = make_empty(f"Asep_Sh_{side}", loc=(sx, 0, 0.58), parent=torso)
        add_bevel_cyl(f"Asep_UpArm_{side}", 0.115, 0.36, loc=(0, 0, -0.16), mat=sweater, parent=sh, bevel=0.04)
        el = make_empty(f"Asep_El_{side}", loc=(0, 0, -0.34), parent=sh)
        add_bevel_cyl(f"Asep_FoArm_{side}", 0.10, 0.30, loc=(0, 0, -0.14), mat=sweater, parent=el, bevel=0.035)
        add_sphere(f"Asep_Hand_{side}", 0.095, loc=(0, 0, -0.31), mat=skin, parent=el)
        sock = make_empty(f"Asep_Sock_{side}", loc=(0, -0.05, -0.35), parent=el)
        arms[side] = (sh, el, sock)

    # Glowing Aura Finger Tip (Hidden until Boss 2 Meteor 1-Finger Blast!)
    finger_glow = add_sphere("Asep_FingerGlow", 0.075, loc=(0, -0.08, -0.05), mat=glow_eye_m, parent=arms["R"][2])
    finger_glow.hide_render = True; finger_glow.hide_viewport = True

    # Sculpted Beveled Head (matches @idlemerchantrng charm!)
    head = make_empty("Asep_Head", loc=(0, 0, 0.76), parent=torso)
    add_bevel_cyl("Asep_HeadMesh", 0.255, 0.46, loc=(0, 0, 0.23), mat=skin, parent=head, segs=36, bevel=0.085)

    # Swept sculpted brown hair tufts
    add_sphere("Asep_HairCap", 0.285, scale=(1.04, 1.05, 0.65), loc=(0, 0.02, 0.42), mat=hair, parent=head)
    for hx, hy, hz, rx, ry, rz, sx, sy, sz in [
        (-0.08, -0.16, 0.46, 0.2, 0.15, -0.2, 0.18, 0.14, 0.10),
        (0.11, -0.15, 0.45, 0.2, -0.18, 0.25, 0.16, 0.13, 0.09),
        (-0.24, 0.02, 0.30, 0, 0, 0, 0.08, 0.14, 0.16),
        (0.24, 0.02, 0.30, 0, 0, 0, 0.08, 0.14, 0.16),
        (0.0, 0.18, 0.26, 0, 0, 0, 0.26, 0.12, 0.20),
    ]:
        add_sphere(f"Asep_Hair_{hx:.2f}", 1.0, scale=(sx, sy, sz), loc=(hx, hy, hz), rot=(rx, ry, rz), mat=hair, parent=head)

    # Eyebrows & relaxed mouth
    add_bevel_box("Asep_BrowL", (0.09, 0.02, 0.02), loc=(-0.09, -0.25, 0.31), rot=(0, 0, 0.08), mat=hair, parent=head, bevel=0.005)
    add_bevel_box("Asep_BrowR", (0.09, 0.02, 0.02), loc=(0.09, -0.25, 0.31), rot=(0, 0, -0.08), mat=hair, parent=head, bevel=0.005)
    add_bevel_box("Asep_Mouth", (0.08, 0.016, 0.014), loc=(0.0, -0.255, 0.13), mat=black_m, parent=head, bevel=0.004)

    # Iconic Golden Straw in Mouth!
    mouth_straw = add_bevel_cyl("Asep_MouthStraw", 0.014, 0.38, loc=(0.06, -0.40, 0.09), rot=(1.22, 0, -0.35), mat=straw_m, parent=head, segs=10, bevel=0.003)

    # 3 Swappable Eye Groups (Closed Sleepy, Right Eye Blazing One-Eye, Both Sleepy Cold Eyes Open!)
    eye_closed_L = add_bevel_box("Asep_EyeClosedL", (0.085, 0.016, 0.015), loc=(-0.09, -0.256, 0.24), mat=black_m, parent=head, bevel=0.003)
    eye_closed_R = add_bevel_box("Asep_EyeClosedR", (0.085, 0.016, 0.015), loc=(0.09, -0.256, 0.24), mat=black_m, parent=head, bevel=0.003)

    eye_open_L = make_empty("Asep_EyeOpenL", loc=(-0.09, -0.254, 0.24), parent=head)
    add_bevel_box("Asep_EOL_W", (0.09, 0.018, 0.048), mat=sclera_m, parent=eye_open_L, bevel=0.006)
    add_sphere("Asep_EOL_I", 0.022, scale=(1, 0.5, 1), loc=(0, -0.012, -0.004), mat=iris_m, parent=eye_open_L)
    add_bevel_box("Asep_EOL_Lid", (0.096, 0.024, 0.022), loc=(0, -0.004, 0.020), mat=black_m, parent=eye_open_L, bevel=0.003)

    eye_open_R = make_empty("Asep_EyeOpenR", loc=(0.09, -0.254, 0.24), parent=head)
    add_bevel_box("Asep_EOR_W", (0.09, 0.018, 0.048), mat=sclera_m, parent=eye_open_R, bevel=0.006)
    add_sphere("Asep_EOR_I", 0.022, scale=(1, 0.5, 1), loc=(0, -0.012, -0.004), mat=iris_m, parent=eye_open_R)
    add_bevel_box("Asep_EOR_Lid", (0.096, 0.024, 0.022), loc=(0, -0.004, 0.020), mat=black_m, parent=eye_open_R, bevel=0.003)

    # Blazing Horizontal Eye Lens Flare (Boss 2 One-Eye Reveal — sleek anime glint!)
    eye_flare = make_empty("Asep_EyeFlare", loc=(0.09, -0.270, 0.24), parent=head)
    add_sphere("Asep_FlareCore", 0.026, mat=glow_eye_m, parent=eye_flare)
    add_bevel_box("Asep_FlareBar", (0.26, 0.008, 0.012), mat=glow_eye_m, parent=eye_flare, bevel=0.003)

    return {
        "root": root, "pelvis": pelvis, "torso": torso, "head": head, "legs": legs, "arms": arms,
        "mouth_straw": mouth_straw, "finger_glow": finger_glow,
        "eye_closed_L": eye_closed_L, "eye_closed_R": eye_closed_R,
        "eye_open_L": eye_open_L, "eye_open_R": eye_open_R, "eye_flare": eye_flare,
    }


def build_ujang():
    """UJANG — Village sidekick in white knit beanie & baker apron who frantically holds 'JANGAN BANGUNIN ASEP'."""
    root = make_empty("UJANG_Root")
    skin = mat_principled("Mat_UjangSkin", (0.64, 0.42, 0.28), rough=0.60)
    apron = mat_knit_sweater("Mat_UjangApron", (0.86, 0.85, 0.80), scale=54.0)
    beanie = mat_knit_sweater("Mat_UjangBeanie", (0.90, 0.89, 0.85), scale=46.0)
    leather = mat_principled("Mat_UjangLeather", (0.42, 0.24, 0.12), rough=0.72)
    ink = mat_principled("Mat_UjangInk", (0.04, 0.03, 0.03), rough=0.4)

    pelvis = make_empty("Ujang_Pelvis", loc=(0, 0, 0.68), parent=root)
    for sx in [-0.16, 0.16]:
        add_bevel_cyl(f"Ujang_Leg_{sx}", 0.12, 0.64, loc=(sx, 0, -0.32), mat=leather, parent=pelvis, bevel=0.03)
    torso = make_empty("Ujang_Torso", loc=(0, 0, 0.04), parent=pelvis)
    add_bevel_box("Ujang_Chest", (0.58, 0.34, 0.64), loc=(0, 0, 0.32), mat=apron, parent=torso, bevel=0.07)
    add_bevel_box("Ujang_Belt", (0.60, 0.37, 0.08), loc=(0, 0, 0.10), mat=leather, parent=torso, bevel=0.02)

    arms = {}
    for side, sx in [("L", -0.38), ("R", 0.38)]:
        sh = make_empty(f"Ujang_Sh_{side}", loc=(sx, 0, 0.54), parent=torso)
        add_bevel_cyl(f"Ujang_Arm_{side}", 0.10, 0.52, loc=(0, 0, -0.24), mat=apron, parent=sh, bevel=0.035)
        add_sphere(f"Ujang_Hand_{side}", 0.09, loc=(0, 0, -0.52), mat=skin, parent=sh)
        sock = make_empty(f"Ujang_Sock_{side}", loc=(0, -0.05, -0.54), parent=sh)
        arms[side] = (sh, sock)

    head = make_empty("Ujang_Head", loc=(0, 0, 0.70), parent=torso)
    add_bevel_cyl("Ujang_HeadM", 0.24, 0.44, loc=(0, 0, 0.22), mat=skin, parent=head, segs=32, bevel=0.08)
    add_sphere("Ujang_BeanieCap", 0.265, scale=(1.04, 1.04, 0.58), loc=(0, 0.02, 0.40), mat=beanie, parent=head)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.245, minor_radius=0.052, location=(0, 0.01, 0.38))
    b_rim = bpy.context.active_object; b_rim.data.materials.append(beanie); b_rim.parent = head; bpy.ops.object.shade_smooth()
    for sx in [-0.08, 0.08]:
        add_sphere(f"Ujang_Eye_{sx}", 0.026, scale=(1, 0.5, 1.2), loc=(sx, -0.24, 0.25), mat=ink, parent=head)
    add_bevel_box("Ujang_Mouth", (0.10, 0.016, 0.018), loc=(0, -0.24, 0.14), mat=ink, parent=head, bevel=0.004)
    return {"root": root, "torso": torso, "head": head, "arms": arms}


def build_boss1_pendekar():
    """BOSS 1 — PENDEKAR TANDUK EMAS (Horned Warrior in Navy-Gold Plate Armor + Red Beard + Giant Broadsword!)."""
    root = make_empty("BOSS1_Root")
    armor = mat_principled("Mat_B1Armor", (0.07, 0.09, 0.18), rough=0.30, metal=0.82)
    gold = mat_principled("Mat_B1Gold", (0.95, 0.72, 0.16), rough=0.22, metal=0.95)
    ruby = mat_emission("Mat_B1Ruby", (1.0, 0.12, 0.12), strength=14.0)
    beard_m = mat_principled("Mat_B1Beard", (0.64, 0.18, 0.06), rough=0.72, bump_scale=32.0, bump_str=0.45)
    skin = mat_principled("Mat_B1Skin", (0.80, 0.56, 0.42), rough=0.58)
    horn_m = mat_principled("Mat_B1Horn", (0.86, 0.78, 0.62), rough=0.42)
    eye_y = mat_emission("Mat_B1Eye", (1.0, 0.76, 0.12), strength=5.0)
    steel = mat_principled("Mat_B1Steel", (0.76, 0.80, 0.86), rough=0.18, metal=0.95)

    pelvis = make_empty("B1_Pelvis", loc=(0, 0, 0.90), parent=root)
    for sx in [-0.24, 0.24]:
        add_bevel_cyl(f"B1_Leg_{sx}", 0.18, 0.86, loc=(sx, 0, -0.43), mat=armor, parent=pelvis, bevel=0.04)
    torso = make_empty("B1_Torso", loc=(0, 0, 0.05), parent=pelvis)
    add_bevel_box("B1_Chest", (0.96, 0.54, 0.92), loc=(0, 0, 0.46), mat=armor, parent=torso, bevel=0.09)
    add_bevel_box("B1_GoldBelt", (1.02, 0.58, 0.14), loc=(0, 0, 0.10), mat=gold, parent=torso, bevel=0.03)
    add_sphere("B1_BeltRuby", 0.09, scale=(1, 0.4, 1), loc=(0, -0.30, 0.10), mat=ruby, parent=torso)

    # Spiked Golden Pauldrons + Arms + Giant Broadsword!
    arms = {}
    for side, sx in [("L", -0.64), ("R", 0.64)]:
        sh = make_empty(f"B1_Sh_{side}", loc=(sx, 0, 0.78), parent=torso)
        add_sphere(f"B1_Pauldron_{side}", 0.24, scale=(1.1, 1.0, 0.85), loc=(0, 0, 0.05), mat=gold, parent=sh)
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.06, depth=0.28, location=(sx*0.32, 0, 0.18), rotation=(0, -0.7 if side=="L" else 0.7, 0))
        sp = bpy.context.active_object; sp.data.materials.append(gold); sp.parent = sh
        add_bevel_cyl(f"B1_Arm_{side}", 0.15, 0.68, loc=(0, 0, -0.34), mat=armor, parent=sh, bevel=0.04)
        sock = make_empty(f"B1_Sock_{side}", loc=(0, -0.08, -0.68), parent=sh)
        arms[side] = (sh, sock)

    # Ornate Broadsword parent-linked cleanly into Boss 1's Right Hand!
    sword = make_empty("B1_Sword", loc=(0, 0, 0), rot=(1.45, 0, 0), parent=arms["R"][1])
    add_bevel_cyl("B1_Hilt", 0.04, 0.36, loc=(0, 0, -0.10), mat=gold, parent=sword, bevel=0.01)
    add_bevel_box("B1_Guard", (0.42, 0.08, 0.08), loc=(0, 0, 0.08), mat=gold, parent=sword, bevel=0.02)
    blade = add_bevel_box("B1_Blade", (0.16, 0.04, 1.55), loc=(0, 0, 0.88), mat=steel, parent=sword, bevel=0.012)

    head = make_empty("B1_Head", loc=(0, 0, 0.98), parent=torso)
    add_bevel_cyl("B1_HeadM", 0.31, 0.56, loc=(0, 0, 0.28), mat=skin, parent=head, segs=32, bevel=0.09)
    # Viking Horned Helmet + Gold Crown + Glowing Red Jewel!
    add_sphere("B1_Helm", 0.35, scale=(1.02, 1.04, 0.72), loc=(0, 0, 0.44), mat=armor, parent=head)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.33, minor_radius=0.055, location=(0, 0, 0.42))
    hb = bpy.context.active_object; hb.data.materials.append(gold); hb.parent = head; bpy.ops.object.shade_smooth()
    add_sphere("B1_HelmRuby", 0.095, scale=(1, 0.45, 1), loc=(0, -0.35, 0.45), mat=ruby, parent=head)
    for hx in [-1.0, 1.0]:
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.09, depth=0.62, location=(hx*0.44, 0, 0.64), rotation=(0, hx*0.65, 0))
        hn = bpy.context.active_object; hn.data.materials.append(horn_m); hn.parent = head; bpy.ops.object.shade_smooth()

    # Thick Sculpted Red Beard, Mustache & Fierce Glowing Eyes!
    add_sphere("B1_Beard", 0.34, scale=(0.98, 0.55, 1.15), loc=(0, -0.22, -0.02), mat=beard_m, parent=head)
    for sx in [-0.12, 0.12]:
        add_sphere(f"B1_Mustache_{sx}", 0.13, scale=(1.2, 0.6, 0.65), loc=(sx, -0.33, 0.16), mat=beard_m, parent=head)
        add_sphere(f"B1_Eye_{sx}", 0.055, scale=(1, 0.45, 1.1), loc=(sx, -0.30, 0.31), mat=eye_y, parent=head)
        add_bevel_box(f"B1_Brow_{sx}", (0.14, 0.04, 0.045), loc=(sx, -0.32, 0.37), rot=(0, 0, -0.25 if sx<0 else 0.25), mat=beard_m, parent=head, bevel=0.01)

    return {"root": root, "torso": torso, "head": head, "arms": arms, "sword": sword, "blade": blade}


def build_boss3_raksasa():
    """BOSS 3 — RAKSASA AKHIR DUNIA (Colossal 30m Shadow Titan with Blazing Golden Rim Aura + Solar Crown + Twin Sun Eyes!)."""
    root = make_empty("BOSS3_Raksasa", loc=(0.0, 48.0, -14.0))
    aura_m = mat_titan_gold_aura("Mat_TitanGoldAura")
    sun_eye_m = mat_emission("Mat_TitanEyes", (1.0, 0.94, 0.72), strength=55.0)

    # Massive Herculean Upper Torso & Shoulders
    add_sphere("T_Torso", 7.5, scale=(1.35, 0.78, 1.15), loc=(0, 0, 12.0), mat=aura_m, parent=root)
    for sx in [-1.0, 1.0]:
        add_sphere(f"T_Shoulder_{sx}", 4.2, scale=(1.15, 0.9, 1.0), loc=(sx*10.5, 0, 17.5), mat=aura_m, parent=root)
        add_sphere(f"T_Bicep_{sx}", 3.2, scale=(1.2, 0.85, 1.0), loc=(sx*15.5, -1.0, 14.0), mat=aura_m, parent=root)
        # 3 Colossal Spikes erupting from each shoulder!
        for k, ang in enumerate([0.35, 0.72, 1.08]):
            bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=1.25, depth=7.5,
                                            location=(sx*(11.0 + k*2.1), 0, 22.0 - k*1.4), rotation=(0, sx*ang, 0))
            sp = bpy.context.active_object; sp.data.materials.append(aura_m); sp.parent = root; bpy.ops.object.shade_smooth()

    # Titan Head + 9-Pointed Solar Crown + Twin Blazing Sun Eyes!
    head = make_empty("T_Head", loc=(0, -1.5, 22.5), parent=root)
    add_bevel_box("T_HeadM", (5.4, 4.6, 6.2), loc=(0, 0, 1.8), mat=aura_m, parent=head, bevel=0.8)
    for k in range(-4, 5):
        ang = k * 0.24
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=1.05, depth=8.8 - abs(k)*0.4,
                                        location=(math.sin(ang)*5.4, 0, 5.5 + math.cos(ang)*3.5), rotation=(0, ang, 0))
        cr = bpy.context.active_object; cr.data.materials.append(aura_m); cr.parent = head; bpy.ops.object.shade_smooth()

    for sx in [-1.25, 1.25]:
        add_sphere(f"T_Eye_{sx}", 0.72, scale=(1.25, 0.45, 0.85), loc=(sx, -2.35, 2.2), mat=sun_eye_m, parent=head)
    mouth = add_bevel_box("T_Mouth", (2.6, 0.5, 1.2), loc=(0, -2.30, 0.2), mat=sun_eye_m, parent=head, bevel=0.2)
    return {"root": root, "head": head, "mouth": mouth}


# MARK: - GOD-TIER VFX AURA ARSENAL (Pillar, Magic Rune Circle, Galaxy Portal, Shockwaves, Spark Storm!)

def build_vfx_arsenal():
    vfx = make_empty("VFX_Arsenal")

    # 1. Sky-Piercing Golden Aura Pillar + Sky Vortex Cloud Ring!
    pillar_grp = make_empty("VFX_SkyPillar", parent=vfx)
    mat_core = mat_emission("Mat_BeamCore", (1.0, 0.96, 0.82), strength=38.0)
    mat_sheath, beam_noise = mat_aura_beam("Mat_BeamSheath", (1.0, 0.78, 0.28), strength=18.0)
    add_bevel_cyl("BeamCore", 0.34, 65.0, loc=(0, 0, 32.5), mat=mat_core, parent=pillar_grp, segs=24, bevel=0)
    add_bevel_cyl("BeamSheath", 1.15, 65.0, loc=(0, 0, 32.5), mat=mat_sheath, parent=pillar_grp, segs=24, bevel=0)
    # Swirling Sky Vortex Ring high overhead!
    mat_vortex = mat_emission("Mat_SkyVortex", (1.0, 0.88, 0.62), strength=8.5)
    bpy.ops.mesh.primitive_torus_add(major_radius=12.5, minor_radius=1.8, location=(0, 2, 26.0))
    vort = bpy.context.active_object; vort.scale = (1, 1, 0.32); vort.data.materials.append(mat_vortex); vort.parent = pillar_grp
    bpy.ops.object.shade_smooth()
    pillar_grp.hide_render = True; pillar_grp.hide_viewport = True

    # 2. Giant Glowing 8-Pointed Golden Magic Rune Circle (for Boss 1 Overhead Blast!)
    rune_grp = make_empty("VFX_MagicRune", loc=(0, 0, 0.16), parent=vfx)
    mat_rune = mat_emission("Mat_MagicRune", (1.0, 0.88, 0.45), strength=32.0)
    for r_rad, pipe in [(5.8, 0.12), (4.6, 0.08), (2.2, 0.07)]:
        bpy.ops.mesh.primitive_torus_add(major_radius=r_rad, minor_radius=pipe, location=(0, 0, 0))
        rg = bpy.context.active_object; rg.data.materials.append(mat_rune); rg.parent = rune_grp
    # 8-Pointed Star Spokes + 8 Orbiting Glowing Runic Orbs!
    for k in range(8):
        ang = k * math.tau / 8.0
        add_bevel_box(f"RuneSpoke_{k}", (0.28, 8.8, 0.06), loc=(0, 0, 0), rot=(0, 0, ang), mat=mat_rune, parent=rune_grp, bevel=0)
        add_sphere(f"RuneOrb_{k}", 0.42, scale=(1, 1, 0.2), loc=(math.cos(ang)*3.5, math.sin(ang)*3.5, 0), mat=mat_rune, parent=rune_grp)
    rune_grp.hide_render = True; rune_grp.hide_viewport = True

    # 3. Blazing Meteor Api Raksasa + Swirling Cosmic Starry Galaxy Portal!
    mat_magma, magma_noise = mat_meteor_magma("Mat_MeteorFire")
    meteor = add_sphere("VFX_Meteor", r=5.4, loc=(0, 22, 16), mat=mat_magma, parent=vfx, segs=36)
    for v in meteor.data.vertices:
        v.co *= (1.0 + 0.14 * math.sin(v.co.x*1.8) * math.cos(v.co.y*1.6))
    meteor.hide_render = True; meteor.hide_viewport = True

    mat_gal, gal_noise = mat_galaxy_portal("Mat_CosmicGalaxy")
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 20, 12.5), rotation=(math.pi*0.46, 0, 0))
    galaxy = bpy.context.active_object; galaxy.name = "VFX_GalaxyPortal"
    galaxy.data.materials.append(mat_gal); galaxy.parent = vfx
    galaxy.hide_render = True; galaxy.hide_viewport = True

    # 4. Double Expanding Shockwave Rings (Blinding Gold-White Impact Rings!)
    shock_rings = []
    mat_sh = mat_emission("Mat_ShockRing", (1.0, 0.94, 0.72), strength=34.0)
    for si in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.045, location=(0, 0, 1.4))
        sr = bpy.context.active_object; sr.name = f"VFX_ShockRing_{si}"
        sr.data.materials.append(mat_sh); sr.parent = vfx
        sr.hide_render = True; sr.hide_viewport = True
        shock_rings.append(sr)

    # 5. Dynamic Golden Spark & Levitating Straw Storm (160 sleek glowing needles!)
    spark_grp = make_empty("VFX_SparkStorm", parent=vfx)
    mat_spk = mat_emission("Mat_GoldSpark", (1.0, 0.86, 0.36), strength=14.0)
    sparks = []
    rng = random.Random(777)
    for k in range(160):
        ang = rng.uniform(0, math.tau)
        rad = rng.uniform(1.0, 6.2)
        hz = rng.uniform(0.3, 6.5)
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.013, depth=rng.uniform(0.24, 0.52),
                                            location=(math.cos(ang)*rad, math.sin(ang)*rad, hz),
                                            rotation=(rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), ang))
        sp = bpy.context.active_object; sp.name = f"Spark_{k}"; sp.data.materials.append(mat_spk); sp.parent = spark_grp
        sparks.append((sp, ang, rad, hz))
    spark_grp.hide_render = True; spark_grp.hide_viewport = True

    # 6. Hero Flicked Golden Straw (for Boss 3 Macro Close-Up!)
    mat_hstraw = mat_emission("Mat_HeroStraw", (1.0, 0.86, 0.42), strength=3.2)
    hero_straw = add_bevel_cyl("VFX_HeroStraw", 0.018, 0.58, loc=(0, -0.5, 1.6), mat=mat_hstraw, parent=vfx, segs=12, bevel=0.004)
    hero_straw.hide_render = True; hero_straw.hide_viewport = True

    return {
        "root": vfx, "pillar": pillar_grp, "beam_noise": beam_noise,
        "rune": rune_grp, "meteor": meteor, "magma_noise": magma_noise,
        "galaxy": galaxy, "gal_noise": gal_noise, "shock_rings": shock_rings,
        "spark_grp": spark_grp, "sparks": sparks, "hero_straw": hero_straw,
    }
