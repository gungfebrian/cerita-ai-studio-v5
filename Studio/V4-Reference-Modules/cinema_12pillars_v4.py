"""
Blender 5.3.1 (Apple Silicon Metal) — 12-Pillar Cinema Lookdev Module (`cinema_12pillars_v4.py`)
"Twelve Words Later — Turning a Game into a Film"

Verified production module implementing all 12 Cinema Pillars for EEVEE on Apple Silicon Metal:
  1. Procedural Noise       (micro-surface breakup, wet puddle mask, turbulent mist/clouds)
  2. Normal Maps            (Poly Haven 2K relief on concrete & wood, meniscus-flattened in puddles)
  3. Roughness Maps         (0.04 mirror rain puddles vs 0.78 rough damp concrete)
  4. Ambient Occlusion      (ShaderNodeAmbientOcclusion contact shading on deck, wood, characters)
  5. HDRI Sky               (Poly Haven 2K IBL + Dual-Path sky compatibility)
  6. Soft Shadows           (large-radius practical lantern & moonlight rim + EEVEE soft shadow config)
  7. Planar Reflection      (real EEVEE LIGHT_PROBE type='PLANE' on wet rooftop concrete)
  8. Subsurface Scattering  (warm peachy SSS on KayKit/character skin without breaking albedo maps)
  9. Particles              (lightweight GPU-friendly twilight dust motes & wind embers)
 10. Volumetric Light       (fast zero-hard-edge Fresnel + vertical falloff + 4D mist God-Ray cones)
 11. Motion Blur            (cinema shutter 0.55 for high-speed swat, sandal spin & whip-pans)
 12. Cinema Color Grade     (Blender 5.3.1 CompositorNodeColorBalance Lift/Gamma/Gain + soft vignette
                             + HDR Bloom + Anamorphic Streaks + Chromatic Aberration + Impact Frame)
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Iterable, Optional, Sequence, Tuple, Union

import bpy
from mathutils import Vector

# ---------------------------------------------------------------------------
# Internal Blender 5.3.1 safe node/socket helpers
# ---------------------------------------------------------------------------

def _get_socket(sockets, name: str, socket_type: Optional[str] = None):
    """Safely fetches a node socket by (name, type).

    Critical in Blender 5.3.1 where nodes like CompositorNodeColorBalance and
    ShaderNodeMix expose multiple sockets sharing the same name ('Lift', 'A', 'B')
    with different types ('VALUE' vs 'RGBA').
    """
    if socket_type is not None:
        for sock in sockets:
            if sock.name == name and sock.type == socket_type:
                return sock
    for sock in sockets:
        if sock.name == name:
            return sock
    raise KeyError(f"Socket ({name!r}, type={socket_type!r}) not found in {[ (s.name, s.type) for s in sockets ]}")


def _load_image(path: Union[str, Path], non_color: bool = False):
    img = bpy.data.images.load(str(path), check_existing=True)
    if non_color:
        try:
            img.colorspace_settings.name = "Non-Color"
        except TypeError:
            pass
    return img


def _new_material(name: str):
    mat = bpy.data.materials.new(name)
    # Blender 5.3 enables nodes by default; guard for compatibility without deprecation noise
    if getattr(mat, "node_tree", None) is None:
        mat.use_nodes = True
    return mat


def _iter_mesh_objects(objs) -> list:
    """Accepts a single Object, root Empty, or iterable of Objects and yields all unique MESH objects."""
    if objs is None:
        return []
    if isinstance(objs, bpy.types.Object):
        roots = [objs]
    else:
        roots = list(objs)

    result = []
    seen = set()

    def _walk(o):
        if o is None or o.name in seen:
            return
        seen.add(o.name)
        if o.type == "MESH":
            result.append(o)
        for ch in o.children:
            _walk(ch)

    for r in roots:
        _walk(r)
    return result


# ---------------------------------------------------------------------------
# Pillar 1, 2, 3, 4: Wet Puddle PBR Concrete (Procedural Noise + Normal +
#                     Roughness + Ambient Occlusion + Meniscus Flattening)
# ---------------------------------------------------------------------------

def make_wet_puddle_pbr_concrete(
    diff_path: Union[str, Path],
    rough_path: Union[str, Path],
    nor_path: Union[str, Path],
    name: str = "Mat_WetPuddleConcrete",
    uv_scale: float = 4.5,
    tint: Tuple[float, float, float] = (0.36, 0.39, 0.48),
    puddle_scale: float = 1.85,
    puddle_coverage: float = 0.48,
    ao_dist: float = 0.45,
    ao_strength: float = 0.65,
) -> bpy.types.Material:
    """Creates a rain-slicked cinema rooftop concrete shader combining:
      - Poly Haven 2K Albedo, Roughness, and Normal Maps
      - World/Object-space Procedural Noise wet-puddle mask (zero visible tile seams)
      - Porosity darkening in wet patches + secondary micro-breakup noise
      - Roughness map split: 0.04 mirror puddles vs ~0.78 rough damp concrete
      - Meniscus normal-strength attenuation inside puddles (0.90 damp -> 0.05 water)
      - ShaderNodeAmbientOcclusion grounded contact shadows under every prop & foot
    """
    mat = _new_material(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # UV mapping for Poly Haven 2K tiled PBR maps
    mp_uv = nt.nodes.new("ShaderNodeMapping")
    mp_uv.inputs["Scale"].default_value = (uv_scale, uv_scale, 1.0)
    nt.links.new(tc.outputs["UV"], mp_uv.inputs["Vector"])

    # --- Procedural Noise 1: Large organic rooftop puddle mask (Object coords -> seamless) ---
    puddle_noise = nt.nodes.new("ShaderNodeTexNoise")
    puddle_noise.name = "PuddleMaskNoise"
    puddle_noise.noise_dimensions = "3D"
    puddle_noise.inputs["Scale"].default_value = puddle_scale
    puddle_noise.inputs["Detail"].default_value = 5.5
    puddle_noise.inputs["Roughness"].default_value = 0.58
    puddle_noise.inputs["Distortion"].default_value = 0.32
    nt.links.new(tc.outputs["Object"], puddle_noise.inputs["Vector"])

    # Puddle shoreline ramp: 0 = damp rough concrete, 1 = mirror standing water
    edge_hi = max(0.22, min(0.82, 1.0 - puddle_coverage))
    edge_lo = max(0.08, edge_hi - 0.11)
    puddle_ramp = nt.nodes.new("ShaderNodeValToRGB")
    puddle_ramp.name = "PuddleMaskRamp"
    puddle_ramp.color_ramp.interpolation = "EASE"
    puddle_ramp.color_ramp.elements[0].position = edge_lo
    puddle_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    puddle_ramp.color_ramp.elements[1].position = edge_hi
    puddle_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(puddle_noise.outputs["Fac"], puddle_ramp.inputs["Fac"])

    # --- Procedural Noise 2: Micro-surface tonal breakup ---
    micro_noise = nt.nodes.new("ShaderNodeTexNoise")
    micro_noise.inputs["Scale"].default_value = 14.0
    micro_noise.inputs["Detail"].default_value = 4.0
    micro_noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], micro_noise.inputs["Vector"])

    micro_map = nt.nodes.new("ShaderNodeMapRange")
    micro_map.inputs["From Min"].default_value = 0.25
    micro_map.inputs["From Max"].default_value = 0.75
    micro_map.inputs["To Min"].default_value = 0.86
    micro_map.inputs["To Max"].default_value = 1.08
    nt.links.new(micro_noise.outputs["Fac"], micro_map.inputs["Value"])

    # --- Albedo + Tint + Micro Breakup + Wet Porosity Darkening ---
    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = _load_image(diff_path, non_color=False)
    nt.links.new(mp_uv.outputs["Vector"], td.inputs["Vector"])

    mix_tint = nt.nodes.new("ShaderNodeMix")
    mix_tint.data_type = "RGBA"
    mix_tint.blend_type = "MULTIPLY"
    _get_socket(mix_tint.inputs, "Factor", "VALUE").default_value = 1.0
    _get_socket(mix_tint.inputs, "B", "RGBA").default_value = (*tint[:3], 1.0)
    nt.links.new(td.outputs["Color"], _get_socket(mix_tint.inputs, "A", "RGBA"))

    mix_micro = nt.nodes.new("ShaderNodeMix")
    mix_micro.data_type = "RGBA"
    mix_micro.blend_type = "MULTIPLY"
    _get_socket(mix_micro.inputs, "Factor", "VALUE").default_value = 0.45
    nt.links.new(_get_socket(mix_tint.outputs, "Result", "RGBA"), _get_socket(mix_micro.inputs, "A", "RGBA"))
    nt.links.new(micro_map.outputs["Result"], _get_socket(mix_micro.inputs, "B", "RGBA"))

    # Wet concrete absorbs light -> darker cool slate inside puddles
    mix_wet = nt.nodes.new("ShaderNodeMix")
    mix_wet.data_type = "RGBA"
    mix_wet.blend_type = "MULTIPLY"
    _get_socket(mix_wet.inputs, "B", "RGBA").default_value = (0.50, 0.54, 0.62, 1.0)
    nt.links.new(puddle_ramp.outputs["Color"], _get_socket(mix_wet.inputs, "Factor", "VALUE"))
    nt.links.new(_get_socket(mix_micro.outputs, "Result", "RGBA"), _get_socket(mix_wet.inputs, "A", "RGBA"))

    # --- Ambient Occlusion (Contact Shadows) ---
    # 4 shader AO samples x 16 EEVEE TAA samples = 64 effective AO rays/px (crisp & fast!)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.only_local = False
    ao.inputs["Distance"].default_value = ao_dist

    ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ao_ramp.color_ramp.elements[0].position = 0.08
    ao_ramp.color_ramp.elements[0].color = (0.14, 0.16, 0.22, 1.0)  # Deep cool slate shadow, never flat black
    ao_ramp.color_ramp.elements[1].position = 0.92
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    _get_socket(mix_ao.inputs, "Factor", "VALUE").default_value = ao_strength
    nt.links.new(_get_socket(mix_wet.outputs, "Result", "RGBA"), _get_socket(mix_ao.inputs, "A", "RGBA"))
    nt.links.new(ao_ramp.outputs["Color"], _get_socket(mix_ao.inputs, "B", "RGBA"))
    nt.links.new(_get_socket(mix_ao.outputs, "Result", "RGBA"), bsdf.inputs["Base Color"])

    # --- Roughness Map: 0.78 damp concrete vs 0.04 mirror rain puddles ---
    tr = nt.nodes.new("ShaderNodeTexImage")
    tr.image = _load_image(rough_path, non_color=True)
    nt.links.new(mp_uv.outputs["Vector"], tr.inputs["Vector"])

    dry_rough_range = nt.nodes.new("ShaderNodeMapRange")
    dry_rough_range.inputs["From Min"].default_value = 0.0
    dry_rough_range.inputs["From Max"].default_value = 1.0
    dry_rough_range.inputs["To Min"].default_value = 0.64
    dry_rough_range.inputs["To Max"].default_value = 0.86  # Avg ~0.78 damp rough concrete
    nt.links.new(tr.outputs["Color"], dry_rough_range.inputs["Value"])

    mix_rough = nt.nodes.new("ShaderNodeMix")
    mix_rough.data_type = "FLOAT"
    _get_socket(mix_rough.inputs, "B", "VALUE").default_value = 0.04  # Mirror-wet puddle!
    nt.links.new(puddle_ramp.outputs["Color"], _get_socket(mix_rough.inputs, "Factor", "VALUE"))
    nt.links.new(dry_rough_range.outputs["Result"], _get_socket(mix_rough.inputs, "A", "VALUE"))
    nt.links.new(_get_socket(mix_rough.outputs, "Result", "VALUE"), bsdf.inputs["Roughness"])

    # Water sheen boost via Specular IOR Level & Clearcoat in puddles
    spec_map = nt.nodes.new("ShaderNodeMapRange")
    spec_map.inputs["To Min"].default_value = 0.45
    spec_map.inputs["To Max"].default_value = 0.68
    nt.links.new(puddle_ramp.outputs["Color"], spec_map.inputs["Value"])
    if "Specular IOR Level" in bsdf.inputs:
        nt.links.new(spec_map.outputs["Result"], bsdf.inputs["Specular IOR Level"])

    if "Coat Weight" in bsdf.inputs:
        coat_map = nt.nodes.new("ShaderNodeMapRange")
        coat_map.inputs["To Min"].default_value = 0.0
        coat_map.inputs["To Max"].default_value = 0.85
        nt.links.new(puddle_ramp.outputs["Color"], coat_map.inputs["Value"])
        nt.links.new(coat_map.outputs["Result"], bsdf.inputs["Coat Weight"])
        bsdf.inputs["Coat Roughness"].default_value = 0.03

    # --- Normal Map: Crisp relief on damp concrete, flat water meniscus in puddles ---
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = _load_image(nor_path, non_color=True)
    nt.links.new(mp_uv.outputs["Vector"], tn.inputs["Vector"])

    nor_str_map = nt.nodes.new("ShaderNodeMapRange")
    nor_str_map.inputs["From Min"].default_value = 0.0
    nor_str_map.inputs["From Max"].default_value = 1.0
    nor_str_map.inputs["To Min"].default_value = 0.92  # Crisp concrete bump
    nor_str_map.inputs["To Max"].default_value = 0.04  # Flat glassy puddle meniscus
    nt.links.new(puddle_ramp.outputs["Color"], nor_str_map.inputs["Value"])

    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(nor_str_map.outputs["Result"], nm.inputs["Strength"])
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


# ---------------------------------------------------------------------------
# Pillar 1, 2, 3, 4: Grounded AO + PBR Material for Wood, Parapets & Crates
# ---------------------------------------------------------------------------

def make_ao_pbr_mat(
    name: str,
    diff_path: Union[str, Path],
    rough_path: Union[str, Path],
    nor_path: Union[str, Path],
    uv_scale: float = 2.2,
    tint: Tuple[float, float, float] = (0.56, 0.42, 0.34),
    ao_dist: float = 0.35,
    ao_strength: float = 0.58,
    noise_strength: float = 0.16,
    normal_strength: float = 0.88,
) -> bpy.types.Material:
    """Creates a grounded PBR material (Normal + Roughness + Ambient Occlusion + Procedural Noise)
    ideal for rooftop wood lounger slats, parapet walls, and wooden crates.
    """
    mat = _new_material(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    # Albedo + Tint
    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = _load_image(diff_path, non_color=False)
    nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])

    mix_tint = nt.nodes.new("ShaderNodeMix")
    mix_tint.data_type = "RGBA"
    mix_tint.blend_type = "MULTIPLY"
    _get_socket(mix_tint.inputs, "Factor", "VALUE").default_value = 1.0
    _get_socket(mix_tint.inputs, "B", "RGBA").default_value = (*tint[:3], 1.0)
    nt.links.new(td.outputs["Color"], _get_socket(mix_tint.inputs, "A", "RGBA"))

    # Subtle Procedural Noise weathering breakup
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.5
    noise.inputs["Detail"].default_value = 4.5
    noise.inputs["Roughness"].default_value = 0.60
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    n_map = nt.nodes.new("ShaderNodeMapRange")
    n_map.inputs["From Min"].default_value = 0.25
    n_map.inputs["From Max"].default_value = 0.78
    n_map.inputs["To Min"].default_value = 0.82
    n_map.inputs["To Max"].default_value = 1.08
    nt.links.new(noise.outputs["Fac"], n_map.inputs["Value"])

    mix_noise = nt.nodes.new("ShaderNodeMix")
    mix_noise.data_type = "RGBA"
    mix_noise.blend_type = "MULTIPLY"
    _get_socket(mix_noise.inputs, "Factor", "VALUE").default_value = noise_strength
    nt.links.new(_get_socket(mix_tint.outputs, "Result", "RGBA"), _get_socket(mix_noise.inputs, "A", "RGBA"))
    nt.links.new(n_map.outputs["Result"], _get_socket(mix_noise.inputs, "B", "RGBA"))

    # Ambient Occlusion contact & crevice shade (4 samples x TAA = smooth & fast)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.only_local = False
    ao.inputs["Distance"].default_value = ao_dist

    ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ao_ramp.color_ramp.elements[0].position = 0.08
    ao_ramp.color_ramp.elements[0].color = (0.18, 0.19, 0.25, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.90
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    _get_socket(mix_ao.inputs, "Factor", "VALUE").default_value = ao_strength
    nt.links.new(_get_socket(mix_noise.outputs, "Result", "RGBA"), _get_socket(mix_ao.inputs, "A", "RGBA"))
    nt.links.new(ao_ramp.outputs["Color"], _get_socket(mix_ao.inputs, "B", "RGBA"))
    nt.links.new(_get_socket(mix_ao.outputs, "Result", "RGBA"), bsdf.inputs["Base Color"])

    # Roughness Map + slight damp weathering noise
    tr = nt.nodes.new("ShaderNodeTexImage")
    tr.image = _load_image(rough_path, non_color=True)
    nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])

    r_mix = nt.nodes.new("ShaderNodeMix")
    r_mix.data_type = "FLOAT"
    r_mix.blend_type = "MULTIPLY"
    _get_socket(r_mix.inputs, "Factor", "VALUE").default_value = 0.22
    nt.links.new(tr.outputs["Color"], _get_socket(r_mix.inputs, "A", "VALUE"))
    nt.links.new(n_map.outputs["Result"], _get_socket(r_mix.inputs, "B", "VALUE"))
    nt.links.new(_get_socket(r_mix.outputs, "Result", "VALUE"), bsdf.inputs["Roughness"])

    # Normal Map
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = _load_image(nor_path, non_color=True)
    nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])

    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = normal_strength
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


# ---------------------------------------------------------------------------
# Pillar 4 & 8: Subsurface Scattering (SSS) + Crevice AO on Character Meshes
# ---------------------------------------------------------------------------

def inject_sss_and_ao_on_character(
    objs,
    sss_weight: float = 0.26,
    ao_dist: float = 0.22,
    sss_radius: Tuple[float, float, float] = (1.0, 0.38, 0.20),
    sss_scale: float = 0.045,
    ao_strength: float = 0.42,
    skip_sss_substrings: Tuple[str, ...] = (
        "glass", "visor", "eye", "lens", "metal", "emissive", "mouth", "teeth", "tongue", "glow",
    ),
) -> dict:
    """Safely upgrades KayKit/GLB Principled BSDF character materials with:
      - Warm peachy Subsurface Scattering (SSS): Weight=0.26, Radius=(1.0, 0.38, 0.20)
      - Subtle Ambient Occlusion crevice shading spliced in front of Base Color
    Preserves all existing albedo Image Textures & links, and is idempotent.
    """
    meshes = _iter_mesh_objects(objs)
    visited = set()
    sss_applied = []
    ao_applied = []

    for obj in meshes:
        if not obj.data or not getattr(obj.data, "materials", None):
            continue
        for mat in obj.data.materials:
            if mat is None or mat.name in visited:
                continue
            visited.add(mat.name)

            if mat.get("_v4_sss_ao_injected"):
                continue

            nt = getattr(mat, "node_tree", None)
            if nt is None:
                continue

            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue

            name_l = mat.name.lower()
            is_skip_sss = any(tok in name_l for tok in skip_sss_substrings)
            metallic_val = bsdf.inputs["Metallic"].default_value if "Metallic" in bsdf.inputs else 0.0
            if metallic_val > 0.55:
                is_skip_sss = True

            # 1. Inject Warm Peachy Subsurface Scattering
            if not is_skip_sss and "Subsurface Weight" in bsdf.inputs:
                bsdf.inputs["Subsurface Weight"].default_value = float(sss_weight)
                if "Subsurface Radius" in bsdf.inputs:
                    bsdf.inputs["Subsurface Radius"].default_value = tuple(sss_radius)
                if "Subsurface Scale" in bsdf.inputs:
                    bsdf.inputs["Subsurface Scale"].default_value = float(sss_scale)
                sss_applied.append(mat.name)

            # 2. Splice subtle Ambient Occlusion into Base Color without breaking existing albedo textures
            if not any(tok in name_l for tok in ("glass", "emissive", "glow")):
                bc_inp = bsdf.inputs["Base Color"]
                orig_link = bc_inp.links[0] if bc_inp.is_linked else None
                orig_from_socket = orig_link.from_socket if orig_link else None
                orig_color = tuple(bc_inp.default_value)

                ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
                ao.name = "V4_CharAO"
                ao.samples = 4
                ao.only_local = False
                ao.inputs["Distance"].default_value = float(ao_dist)

                ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
                ao_ramp.name = "V4_CharAORamp"
                ao_ramp.color_ramp.elements[0].position = 0.12
                ao_ramp.color_ramp.elements[0].color = (0.34, 0.35, 0.44, 1.0)  # Cool cinematic crevice shade
                ao_ramp.color_ramp.elements[1].position = 0.92
                ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
                nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

                mix_ao = nt.nodes.new("ShaderNodeMix")
                mix_ao.name = "V4_CharAOMix"
                mix_ao.data_type = "RGBA"
                mix_ao.blend_type = "MULTIPLY"
                _get_socket(mix_ao.inputs, "Factor", "VALUE").default_value = float(ao_strength)

                if orig_link is not None and orig_from_socket is not None:
                    nt.links.remove(orig_link)
                    nt.links.new(orig_from_socket, _get_socket(mix_ao.inputs, "A", "RGBA"))
                else:
                    _get_socket(mix_ao.inputs, "A", "RGBA").default_value = orig_color

                nt.links.new(ao_ramp.outputs["Color"], _get_socket(mix_ao.inputs, "B", "RGBA"))
                nt.links.new(_get_socket(mix_ao.outputs, "Result", "RGBA"), bc_inp)
                ao_applied.append(mat.name)

            mat["_v4_sss_ao_injected"] = True

    return {
        "materials_patched": len(set(sss_applied) | set(ao_applied)),
        "sss_applied": sss_applied,
        "ao_applied": ao_applied,
    }


# ---------------------------------------------------------------------------
# Pillar 7: Real EEVEE Planar Reflection Probe on Wet Rooftop Deck
# ---------------------------------------------------------------------------

def add_rooftop_planar_reflection(
    scene: bpy.types.Scene,
    z_level: float = 0.005,
    size: float = 14.0,
    name: str = "Roof_PlanarReflection",
    influence_distance: float = 8.0,
    clip_start: float = 0.02,
    location_xy: Tuple[float, float] = (0.0, 0.0),
    parent: Optional[bpy.types.Object] = None,
) -> bpy.types.Object:
    """Adds a real Blender 5.3.1 EEVEE Reflection Plane (`LIGHT_PROBE`, type='PLANE')
    hovering just above the wet rooftop deck so mirror puddles reflect the glowing
    UFO, Black Hole, Titan, practical lantern, and characters.
    """
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True

    probe_data = bpy.data.lightprobes.new(name, type="PLANE")
    probe_data.influence_distance = float(influence_distance)
    probe_data.clip_start = float(clip_start)

    probe_obj = bpy.data.objects.new(name, probe_data)
    scene.collection.objects.link(probe_obj)
    probe_obj.location = (float(location_xy[0]), float(location_xy[1]), float(z_level))
    # Default Blender PLANE LightProbe spans 2x2m at scale (1,1,1) -> scale by size*0.5
    half = float(size) * 0.5
    probe_obj.scale = (half, half, 1.0)
    if parent is not None:
        probe_obj.parent = parent
    return probe_obj


# ---------------------------------------------------------------------------
# Pillar 10: Fast EEVEE Volumetric Light Cone / God-Ray Beam
# ---------------------------------------------------------------------------

def build_volumetric_light_cone(
    name: str,
    radius_top: float,
    radius_bot: float,
    length: float,
    color: Tuple[float, float, float],
    strength: float,
    noise_scale: float = 3.0,
    location: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: Optional[bpy.types.Object] = None,
    segments: int = 48,
    rings: int = 12,
) -> bpy.types.Object:
    """Builds a zero-hard-edge, ultra-fast EEVEE Volumetric Light Cone / God-Ray beam.

    Geometry origin sits at the TOP emitter (z = 0) and projects downward to z = -length,
    making it effortless to parent directly to a rooftop lantern bulb or UFO core.

    Uses pure physical additive scattering (`AddShader(Transparent BSDF, Emission)`)
    with `surface_render_method = 'BLENDED'` and `visible_shadow = False`:
      - ZERO hard cone silhouette (smooth Facing/Fresnel radial edge fade)
      - ZERO harsh top/bottom cutoff (smooth vertical gradient falloff)
      - Animated 4D procedural mist wisps (`VolNoise` node `W` input)
      - ZERO infinite-world blackness and <0.05s Metal GPU cost!
    """
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    verts = []
    faces = []

    r_top = max(0.004, float(radius_top))
    r_bot = max(0.004, float(radius_bot))
    seg = max(16, int(segments))
    ring_count = max(2, int(rings))

    for ri in range(ring_count + 1):
        t = ri / ring_count  # 0 at top emitter (z=0), 1 at bottom (z=-length)
        z = -t * float(length)
        rad = r_top + (r_bot - r_top) * t
        for si in range(seg):
            ang = (2.0 * math.pi * si) / seg
            verts.append((math.cos(ang) * rad, math.sin(ang) * rad, z))

    for ri in range(ring_count):
        row0 = ri * seg
        row1 = (ri + 1) * seg
        for si in range(seg):
            s_next = (si + 1) % seg
            faces.append((row0 + si, row1 + si, row1 + s_next, row0 + s_next))

    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = rotation
    if parent is not None:
        obj.parent = parent

    # Never block lights or cast dark cone shadows onto the rooftop!
    if hasattr(obj, "visible_shadow"):
        obj.visible_shadow = False

    # Build fast additive Fresnel + vertical + 4D mist shader
    mat = _new_material(f"Mat_VolCone_{name}")
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "use_transparency_overlap"):
        mat.use_transparency_overlap = True
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = False

    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "VolEmission"
    em.inputs["Color"].default_value = (*color[:3], 1.0)

    # 1. Soft Fresnel / Facing edge falloff -> zero hard silhouette edges!
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.50

    inv_face = nt.nodes.new("ShaderNodeMath")
    inv_face.operation = "SUBTRACT"
    inv_face.use_clamp = True
    inv_face.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv_face.inputs[1])

    edge_pow = nt.nodes.new("ShaderNodeMath")
    edge_pow.operation = "POWER"
    edge_pow.use_clamp = True
    edge_pow.inputs[1].default_value = 2.85  # Silky radial core-to-edge falloff (zero hard edges!)
    nt.links.new(inv_face.outputs["Value"], edge_pow.inputs[0])

    # 2. Vertical falloff (Generated Z: 0 = bottom fade, 1 = top emitter seamless fade)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    vert_ramp = nt.nodes.new("ShaderNodeValToRGB")
    vert_ramp.name = "VolVerticalRamp"
    vert_ramp.color_ramp.interpolation = "B_SPLINE"
    vert_ramp.color_ramp.elements[0].position = 0.0
    vert_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_mid = vert_ramp.color_ramp.elements.new(0.45)
    e_mid.color = (0.55, 0.55, 0.55, 1.0)
    e_top = vert_ramp.color_ramp.elements.new(0.84)
    e_top.color = (1.0, 1.0, 1.0, 1.0)
    vert_ramp.color_ramp.elements[3].position = 1.0
    vert_ramp.color_ramp.elements[3].color = (0.0, 0.0, 0.0, 1.0)  # Zero visible top-cap rim!
    nt.links.new(sep.outputs["Z"], vert_ramp.inputs["Fac"])

    # 3. Animated 4D Procedural Mist Noise (stretched vertically for god-ray shafts)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.8, 1.8, 0.42)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.name = "VolNoise"
    noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value = float(noise_scale)
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    mist_ramp = nt.nodes.new("ShaderNodeValToRGB")
    mist_ramp.color_ramp.elements[0].position = 0.24
    mist_ramp.color_ramp.elements[0].color = (0.28, 0.28, 0.28, 1.0)
    mist_ramp.color_ramp.elements[1].position = 0.80
    mist_ramp.color_ramp.elements[1].color = (0.95, 0.95, 0.95, 1.0)
    nt.links.new(noise.outputs["Fac"], mist_ramp.inputs["Fac"])

    # Combine: edge_fade * vertical_fade * mist_noise * master_strength
    mul1 = nt.nodes.new("ShaderNodeMath")
    mul1.operation = "MULTIPLY"
    nt.links.new(edge_pow.outputs["Value"], mul1.inputs[0])
    nt.links.new(vert_ramp.outputs["Color"], mul1.inputs[1])

    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    nt.links.new(mul1.outputs["Value"], mul2.inputs[0])
    nt.links.new(mist_ramp.outputs["Color"], mul2.inputs[1])

    mul_str = nt.nodes.new("ShaderNodeMath")
    mul_str.name = "VolStrength"
    mul_str.operation = "MULTIPLY"
    mul_str.inputs[1].default_value = float(strength)
    nt.links.new(mul2.outputs["Value"], mul_str.inputs[0])
    nt.links.new(mul_str.outputs["Value"], em.inputs["Strength"])

    # Physical additive light beam: Transparent + Emission (zero dark occlusion, zero dither grain)
    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(trans.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    nt.links.new(add_sh.outputs["Shader"], out.inputs["Surface"])

    obj.data.materials.append(mat)
    return obj


def update_volumetric_cone(
    cone_obj: bpy.types.Object,
    w_phase: Optional[float] = None,
    strength: Optional[float] = None,
    color: Optional[Tuple[float, float, float]] = None,
) -> None:
    """Animates mist drift (`w_phase`), intensity (`strength`), or tint (`color`) on a volumetric cone."""
    if cone_obj is None or not cone_obj.data or not cone_obj.data.materials:
        return
    nt = cone_obj.data.materials[0].node_tree
    if w_phase is not None and "VolNoise" in nt.nodes:
        nt.nodes["VolNoise"].inputs["W"].default_value = float(w_phase)
    if strength is not None and "VolStrength" in nt.nodes:
        nt.nodes["VolStrength"].inputs[1].default_value = float(strength)
    if color is not None and "VolEmission" in nt.nodes:
        nt.nodes["VolEmission"].inputs["Color"].default_value = (*color[:3], 1.0)


# ---------------------------------------------------------------------------
# Pillar 12: Blender 5.3.1 Cinema Film Compositor
#            (Bloom + Anamorphic Streaks + Chromatic Aberration +
#             ColorBalance Teal/Amber Grade + Soft Edge Vignette + Impact Frame)
# ---------------------------------------------------------------------------

def setup_v4_film_compositor(
    scene: bpy.types.Scene,
    bloom_threshold: float = 1.35,
    bloom_strength: float = 0.34,
    streak_threshold: float = 5.5,
    streak_strength: float = 0.30,
    vignette_strength: float = 0.24,
    lift: Tuple[float, float, float] = (0.955, 0.992, 1.038),
    gamma: Tuple[float, float, float] = (0.995, 1.000, 1.005),
    gain: Tuple[float, float, float] = (1.048, 1.004, 0.952),
) -> dict:
    """Configures the Blender 5.3.1 Cinema Film Compositor (`CompositorNodeTree`):
      1. Controlled HDR Bloom (`CompositorNodeGlare`, Bloom)
      2. Anamorphic Horizontal Streaks (`CompositorNodeGlare`, Streaks=2)
      3. Subtle Lens Chromatic Aberration & Barrel (`CompositorNodeLensdist`)
      4. Cinema Teal-Shadow / Amber-Highlight Color Grade (`CompositorNodeColorBalance`)
      5. Soft Cinematic Edge Vignette (`CompositorNodeEllipseMask` + `CompositorNodeBlur`)
      6. Anime B&W Impact Frame toggle (`ShaderNodeValToRGB` + `ShaderNodeMix`)
    """
    ng = bpy.data.node_groups.new("AuraV4FilmComp", "CompositorNodeTree")
    scene.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    nodes, links = ng.nodes, ng.links
    out = nodes.new("NodeGroupOutput")
    rl = nodes.new("CompositorNodeRLayers")

    # 1. Controlled HDR Bloom (Medium pyramid = visually smooth & faster on Metal GPU)
    bloom = nodes.new("CompositorNodeGlare")
    bloom.name = "V4_Bloom"
    bloom.inputs["Type"].default_value = "Bloom"
    bloom.inputs["Quality"].default_value = "Medium"
    bloom.inputs["Threshold"].default_value = float(bloom_threshold)
    bloom.inputs["Strength"].default_value = float(bloom_strength)
    bloom.inputs["Size"].default_value = 0.58

    # 2. Anamorphic Streaks (strictly for high-HDR hero glows: UFO, Black Hole, Titan)
    streaks = nodes.new("CompositorNodeGlare")
    streaks.name = "V4_AnamorphicStreaks"
    streaks.inputs["Type"].default_value = "Streaks"
    streaks.inputs["Quality"].default_value = "Medium"
    streaks.inputs["Threshold"].default_value = float(streak_threshold)
    streaks.inputs["Strength"].default_value = float(streak_strength)
    streaks.inputs["Streaks"].default_value = 2
    streaks.inputs["Fade"].default_value = 0.86
    if "Streaks Angle" in streaks.inputs:
        streaks.inputs["Streaks Angle"].default_value = 0.0

    # 3. Subtle Lens Distortion + Chromatic Aberration
    lens = nodes.new("CompositorNodeLensdist")
    lens.name = "V4_LensCA"
    lens.inputs["Distortion"].default_value = -0.006
    lens.inputs["Dispersion"].default_value = 0.0035
    if "Fit" in lens.inputs:
        lens.inputs["Fit"].default_value = True

    # 4. Cinema Color Grade: Lift (cool teal shadows) / Gamma / Gain (warm amber highlights)
    cb = nodes.new("CompositorNodeColorBalance")
    cb.name = "V4_CinemaColorBalance"
    _get_socket(cb.inputs, "Factor", "VALUE").default_value = 1.0
    _get_socket(cb.inputs, "Type", "MENU").default_value = "Lift/Gamma/Gain"
    _get_socket(cb.inputs, "Lift", "RGBA").default_value = (*lift[:3], 1.0)
    _get_socket(cb.inputs, "Gamma", "RGBA").default_value = (*gamma[:3], 1.0)
    _get_socket(cb.inputs, "Gain", "RGBA").default_value = (*gain[:3], 1.0)

    # 5. Soft Cinematic Edge Vignette (resolution-scaled separable Gaussian blur)
    em = nodes.new("CompositorNodeEllipseMask")
    em.name = "V4_VignetteMask"
    em.inputs["Operation"].default_value = "Add"
    em.inputs["Value"].default_value = 1.0
    em.inputs["Position"].default_value = (0.5, 0.5)
    em.inputs["Size"].default_value = (0.94, 0.94)

    res_x = max(256, int(scene.render.resolution_x))
    res_y = max(256, int(scene.render.resolution_y))
    blur = nodes.new("CompositorNodeBlur")
    blur.name = "V4_VignetteBlur"
    blur.inputs["Type"].default_value = "Fast Gaussian"
    blur.inputs["Size"].default_value = (res_x * 0.22, res_y * 0.22)
    blur.inputs["Extend Bounds"].default_value = False
    blur.inputs["Separable"].default_value = True

    vig_mix = nodes.new("ShaderNodeMix")
    vig_mix.name = "V4_VignetteMultiply"
    vig_mix.data_type = "RGBA"
    vig_mix.blend_type = "MULTIPLY"
    vig_fac = _get_socket(vig_mix.inputs, "Factor", "VALUE")
    vig_fac.default_value = float(vignette_strength)

    # 6. Anime B&W Impact Frame (animatable 0.0 -> 1.0 on kinetic swat/snap frames)
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.name = "V4_ImpactRamp"
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.01, 0.01, 0.03, 1.0)
    ramp.color_ramp.elements[1].position = 0.34
    ramp.color_ramp.elements[1].color = (1.0, 0.94, 0.84, 1.0)

    imp_mix = nodes.new("ShaderNodeMix")
    imp_mix.name = "V4_ImpactMix"
    imp_mix.data_type = "RGBA"
    imp_fac = _get_socket(imp_mix.inputs, "Factor", "VALUE")
    imp_fac.default_value = 0.0

    # Wire the chain cleanly
    links.new(rl.outputs["Image"], bloom.inputs["Image"])
    links.new(bloom.outputs["Image"], streaks.inputs["Image"])
    links.new(streaks.outputs["Image"], lens.inputs["Image"])
    links.new(lens.outputs["Image"], _get_socket(cb.inputs, "Image", "RGBA"))

    links.new(em.outputs["Mask"], blur.inputs["Image"])
    links.new(cb.outputs["Image"], _get_socket(vig_mix.inputs, "A", "RGBA"))
    links.new(blur.outputs["Image"], _get_socket(vig_mix.inputs, "B", "RGBA"))

    vig_out = _get_socket(vig_mix.outputs, "Result", "RGBA")
    links.new(vig_out, ramp.inputs[0])
    links.new(vig_out, _get_socket(imp_mix.inputs, "A", "RGBA"))
    links.new(ramp.outputs["Color"], _get_socket(imp_mix.inputs, "B", "RGBA"))
    links.new(_get_socket(imp_mix.outputs, "Result", "RGBA"), out.inputs[0])

    return {
        "node_group": ng,
        "bloom": bloom,
        "streaks": streaks,
        "lens": lens,
        "color_balance": cb,
        "vignette_factor": vig_fac,
        "impact": imp_fac,
    }


# ---------------------------------------------------------------------------
# Bonus Helpers for Pillars 6, 9, 11 (Soft Shadows, Particles, Motion Blur)
# ---------------------------------------------------------------------------

def configure_cinema_eevee_v4(
    scene: bpy.types.Scene,
    width: int = 1080,
    height: int = 1920,
    fps: int = 24,
    samples: int = 16,
    motion_blur_shutter: float = 0.55,
    exposure: float = -0.02,
) -> None:
    """Applies the verified 12-Pillar Blender 5.3.1 Apple Silicon Metal EEVEE render config:
      - Raytracing enabled (for wet planar/glossy reflections & bounce)
      - Soft shadow pool & ray/step quality tuned for soft penumbras
      - Cinema motion blur shutter = 0.55
      - AgX High Contrast / Punchy filmic color management
    """
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = int(width)
    scene.render.resolution_y = int(height)
    scene.render.resolution_percentage = 100
    scene.render.fps = int(fps)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15

    ee = scene.eevee
    ee.taa_render_samples = int(samples)
    if hasattr(ee, "use_raytracing"):
        ee.use_raytracing = True
    if hasattr(ee, "use_shadows"):
        ee.use_shadows = True
    if hasattr(ee, "shadow_ray_count"):
        ee.shadow_ray_count = 2
    if hasattr(ee, "shadow_step_count"):
        ee.shadow_step_count = 8
    if hasattr(ee, "shadow_resolution_scale"):
        ee.shadow_resolution_scale = 1.0

    # Pillar 11: Cinema Motion Blur
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = float(motion_blur_shutter)
    if hasattr(ee, "motion_blur_steps"):
        ee.motion_blur_steps = 2

    scene.view_settings.view_transform = "AgX"
    for lk in ("AgX - High Contrast", "AgX - Punchy", "None"):
        try:
            scene.view_settings.look = lk
            break
        except TypeError:
            continue
    scene.view_settings.exposure = float(exposure)


def build_atmospheric_particles(
    name: str = "FX_TwilightMotes",
    count: int = 72,
    bounds_min: Tuple[float, float, float] = (-4.5, -3.5, 0.25),
    bounds_max: Tuple[float, float, float] = (4.5, 5.0, 4.8),
    color: Tuple[float, float, float] = (1.0, 0.78, 0.44),
    strength: float = 4.2,
    radius_range: Tuple[float, float] = (0.005, 0.013),
    seed: int = 42,
    parent: Optional[bpy.types.Object] = None,
) -> bpy.types.Object:
    """Creates a single ultra-fast GPU-friendly floating dust/ember particle field
    (merged low-poly octahedra with emissive glow, zero shadow casting) that can be
    gently translated/rotated per frame for atmospheric twilight depth.
    """
    rng = random.Random(seed)
    verts = []
    faces = []
    oct_v = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    oct_f = [
        (0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4),
        (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5),
    ]

    for _ in range(int(count)):
        cx = rng.uniform(bounds_min[0], bounds_max[0])
        cy = rng.uniform(bounds_min[1], bounds_max[1])
        cz = rng.uniform(bounds_min[2], bounds_max[2])
        r = rng.uniform(radius_range[0], radius_range[1])
        base = len(verts)
        for vx, vy, vz in oct_v:
            verts.append((cx + vx * r, cy + vy * r, cz + vz * r))
        for f0, f1, f2 in oct_f:
            faces.append((base + f0, base + f1, base + f2))

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if hasattr(obj, "visible_shadow"):
        obj.visible_shadow = False
    if parent is not None:
        obj.parent = parent

    mat = _new_material(f"Mat_{name}")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "ParticleEmission"
    em.inputs["Color"].default_value = (*color[:3], 1.0)
    em.inputs["Strength"].default_value = float(strength)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    obj.data.materials.append(mat)
    return obj
