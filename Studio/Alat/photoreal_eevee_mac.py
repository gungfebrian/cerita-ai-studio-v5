#!/usr/bin/env python3
"""
CERITA-AI · MODUL PHOTOREALISTIC BLENDER 5.3.1 EEVEE RAYTRACING (MAC APPLE SILICON)
Membaca otomatis `Cerita-AI/.env` dan pustaka aset CC0 `Studio/Assets-Photoreal/manifest.json`.
Menjadikan Blender 5.3.1 `BLENDER_EEVEE` dengan Screen-Space Raytracing + Fast GI
sebagai standar render foto-realistis cepat di Mac M5 tanpa butuh NVIDIA GPU.

Pemakaian di dalam skrip Blender (`bpy`):
    import sys
    sys.path.insert(0, "/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Studio/Alat")
    import photoreal_eevee_mac as pem

    pem.configure_photoreal_eevee_mac(scene)
    pem.load_hdri_world(scene, "spruit_sunrise", strength=1.15)
    mat_road = pem.build_photoreal_pbr("Mat_WetAsphalt", "asphalt_02", uv_scale=4.0, wet_puddles=True)
    fern_objs = pem.import_photoreal_model("fern_02", location=(1.2, 0.5, 0.0), scale=1.0)
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

STUDIO_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = STUDIO_ROOT / ".env"


def load_studio_env(env_path: Path = ENV_FILE) -> Dict[str, str]:
    cfg: Dict[str, str] = {}
    if env_path.is_file():
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            cfg[k.strip()] = v.strip().strip('"').strip("'")
    for k, v in os.environ.items():
        if k in cfg or k.startswith(("RENDER_", "EEVEE_", "PHOTOREAL_", "AUDIO_", "RUNPOD_")):
            cfg[k] = v
    cfg.setdefault("PHOTOREAL_ASSETS_DIR", str(STUDIO_ROOT / "Studio" / "Assets-Photoreal"))
    cfg.setdefault("PHOTOREAL_MANIFEST", str(Path(cfg["PHOTOREAL_ASSETS_DIR"]) / "manifest.json"))
    cfg.setdefault("EEVEE_USE_RAYTRACING", "1")
    cfg.setdefault("EEVEE_RAYTRACING_METHOD", "SCREEN")
    cfg.setdefault("EEVEE_RAYTRACING_RES_SCALE", "2")
    cfg.setdefault("EEVEE_USE_FAST_GI", "1")
    cfg.setdefault("EEVEE_FAST_GI_METHOD", "GLOBAL_ILLUMINATION")
    cfg.setdefault("EEVEE_SAMPLES", "12")
    cfg.setdefault("EEVEE_SHADOW_RAY_COUNT", "1")
    cfg.setdefault("EEVEE_MOTION_BLUR", "1")
    cfg.setdefault("EEVEE_MOTION_BLUR_SHUTTER", "0.55")
    cfg.setdefault("EEVEE_FRAME_FORMAT", "JPEG")
    cfg.setdefault("EEVEE_JPEG_QUALITY", "96")
    return cfg


def load_manifest(cfg: Optional[Dict[str, str]] = None) -> Tuple[Path, Dict]:
    cfg = cfg or load_studio_env()
    assets_dir = Path(cfg["PHOTOREAL_ASSETS_DIR"])
    manifest_path = Path(cfg["PHOTOREAL_MANIFEST"])
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    return assets_dir, data


def configure_photoreal_eevee_mac(scene, cfg: Optional[Dict[str, str]] = None):
    """Mengaktifkan Blender 5.3.1 EEVEE Raytracing + Fast GI + output hemat SSD Mac."""
    cfg = cfg or load_studio_env()
    scene.render.engine = "BLENDER_EEVEE"

    ee = scene.eevee
    ee.taa_render_samples = int(cfg["EEVEE_SAMPLES"])
    ee.use_shadows = True
    if hasattr(ee, "shadow_ray_count"):
        ee.shadow_ray_count = int(cfg["EEVEE_SHADOW_RAY_COUNT"])

    # Blender 5.3.1 Native EEVEE Raytracing & Fast GI
    use_rt = cfg["EEVEE_USE_RAYTRACING"] == "1"
    if hasattr(ee, "use_raytracing"):
        ee.use_raytracing = use_rt
    if use_rt:
        if hasattr(ee, "ray_tracing_method"):
            ee.ray_tracing_method = cfg["EEVEE_RAYTRACING_METHOD"]
        ro = getattr(ee, "ray_tracing_options", None)
        if ro is not None:
            ro.resolution_scale = str(cfg["EEVEE_RAYTRACING_RES_SCALE"])
            ro.use_denoise = True
            ro.denoise_spatial = True
            ro.denoise_bilateral = True
            ro.screen_trace_quality = 0.5
            ro.trace_max_roughness = 0.55

    if hasattr(ee, "use_fast_gi"):
        ee.use_fast_gi = cfg["EEVEE_USE_FAST_GI"] == "1"
        if ee.use_fast_gi:
            ee.fast_gi_method = cfg["EEVEE_FAST_GI_METHOD"]
            ee.fast_gi_resolution = str(cfg["EEVEE_RAYTRACING_RES_SCALE"])

    # Motion Blur sinema
    scene.render.use_motion_blur = cfg["EEVEE_MOTION_BLUR"] == "1"
    if scene.render.use_motion_blur:
        scene.render.motion_blur_shutter = float(cfg["EEVEE_MOTION_BLUR_SHUTTER"])
        if hasattr(scene.render, "motion_blur_steps"):
            scene.render.motion_blur_steps = 1

    # Output frame cepat & hemat tulis SSD (JPEG 96 default, atau PNG comp=15)
    fmt = cfg["EEVEE_FRAME_FORMAT"].upper()
    if fmt == "JPEG":
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = int(cfg["EEVEE_JPEG_QUALITY"])
    else:
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.compression = 15

    # AgX Filmic Look (warna natural ala kamera sinema)
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0
    return scene


def load_hdri_world(scene, hdri_id: str, strength: float = 1.0, z_rot_deg: float = 0.0, cfg: Optional[Dict[str, str]] = None):
    """Memasang 2K CC0 HDRI dari `Studio/Assets-Photoreal/HDRI/` ke World Shader."""
    import bpy, math

    assets_dir, manifest = load_manifest(cfg)
    if hdri_id not in manifest["hdris"]:
        raise KeyError(f"Unknown HDRI '{hdri_id}'. Available: {list(manifest['hdris'].keys())}")
    hdri_path = assets_dir / manifest["hdris"][hdri_id]

    world = scene.world or bpy.data.worlds.new("PhotorealWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(z_rot_deg))
    env_tex = nt.nodes.new("ShaderNodeTexEnvironment")
    env_tex.image = bpy.data.images.load(str(hdri_path), check_existing=True)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")

    nt.links.new(tex_coord.outputs["Generated"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], env_tex.inputs["Vector"])
    nt.links.new(env_tex.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def build_photoreal_pbr(
    mat_name: str,
    texture_id: str,
    uv_scale: float = 2.0,
    normal_strength: float = 1.0,
    ao_strength: float = 0.65,
    wet_puddles: bool = False,
    puddle_threshold: float = 0.54,
    cfg: Optional[Dict[str, str]] = None,
):
    """Membangun material PBR 2K (Diffuse*AO + Roughness + Normal + opsional genangan air cermin)."""
    import bpy

    assets_dir, manifest = load_manifest(cfg)
    if texture_id not in manifest["textures"]:
        raise KeyError(f"Unknown texture '{texture_id}'. Available: {list(manifest['textures'].keys())}")
    tinfo = manifest["textures"][texture_id]

    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    def _load_tex(rel_path: str, colorspace: str):
        node = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(str(assets_dir / rel_path), check_existing=True)
        img.colorspace_settings.name = colorspace
        node.image = img
        nt.links.new(mp.outputs["Vector"], node.inputs["Vector"])
        return node

    def _rgba_inputs(mix_node):
        return [inp for inp in mix_node.inputs if inp.type == "RGBA"]

    # Diffuse + AO multiply (using Blender 5.3 ShaderNodeMix RGBA!)
    diff = _load_tex(tinfo["diffuse"], "sRGB")
    color_out = diff.outputs["Color"]
    if "ao" in tinfo:
        ao_tex = _load_tex(tinfo["ao"], "Non-Color")
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = ao_strength
        rgba_in = _rgba_inputs(mix_ao)
        nt.links.new(color_out, rgba_in[0])
        nt.links.new(ao_tex.outputs["Color"], rgba_in[1])
        color_out = [o for o in mix_ao.outputs if o.type == "RGBA"][0]

    # Roughness
    rough_tex = _load_tex(tinfo["rough"], "Non-Color")
    rough_out = rough_tex.outputs["Color"]

    # Normal Map
    nor_tex = _load_tex(tinfo["nor_gl"], "Non-Color")
    nor_map = nt.nodes.new("ShaderNodeNormalMap")
    nor_map.inputs["Strength"].default_value = normal_strength
    nt.links.new(nor_tex.outputs["Color"], nor_map.inputs["Color"])
    nt.links.new(nor_map.outputs["Normal"], bsdf.inputs["Normal"])

    if wet_puddles:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 1.6
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.55
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = max(0.05, puddle_threshold - 0.08)
        ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        ramp.color_ramp.elements[1].position = min(0.95, puddle_threshold + 0.08)
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

        # Darken wet surface slightly
        dark_mix = nt.nodes.new("ShaderNodeMix")
        dark_mix.data_type = "RGBA"
        dark_mix.blend_type = "MULTIPLY"
        dark_mix.inputs["Factor"].default_value = 0.45
        d_rgba = _rgba_inputs(dark_mix)
        nt.links.new(color_out, d_rgba[0])
        d_rgba[1].default_value = (0.45, 0.48, 0.52, 1.0)
        wet_color_mix = nt.nodes.new("ShaderNodeMix")
        wet_color_mix.data_type = "RGBA"
        nt.links.new(ramp.outputs["Color"], wet_color_mix.inputs["Factor"])
        wc_rgba = _rgba_inputs(wet_color_mix)
        nt.links.new(color_out, wc_rgba[0])
        nt.links.new([o for o in dark_mix.outputs if o.type == "RGBA"][0], wc_rgba[1])
        color_out = [o for o in wet_color_mix.outputs if o.type == "RGBA"][0]

        # Mirror-like puddle roughness (0.04) vs textured dry roughness
        r_mix = nt.nodes.new("ShaderNodeMix")
        r_mix.data_type = "FLOAT"
        nt.links.new(ramp.outputs["Color"], r_mix.inputs["Factor"])
        f_in = [i for i in r_mix.inputs if i.type == "VALUE" and i.name != "Factor"]
        nt.links.new(rough_out, f_in[0])
        f_in[1].default_value = 0.04
        rough_out = [o for o in r_mix.outputs if o.type == "VALUE"][0]

        # Flatten normal inside puddles + add wet clearcoat
        n_str = nt.nodes.new("ShaderNodeMix")
        n_str.data_type = "FLOAT"
        nt.links.new(ramp.outputs["Color"], n_str.inputs["Factor"])
        nf_in = [i for i in n_str.inputs if i.type == "VALUE" and i.name != "Factor"]
        nf_in[0].default_value = normal_strength
        nf_in[1].default_value = 0.04
        nt.links.new([o for o in n_str.outputs if o.type == "VALUE"][0], nor_map.inputs["Strength"])

        if "Coat Weight" in bsdf.inputs:
            nt.links.new(ramp.outputs["Color"], bsdf.inputs["Coat Weight"])
            bsdf.inputs["Coat Roughness"].default_value = 0.02

    nt.links.new(color_out, bsdf.inputs["Base Color"])
    nt.links.new(rough_out, bsdf.inputs["Roughness"])
    return mat


def import_photoreal_model(
    model_id: str,
    location: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z_deg: float = 0.0,
    scale: float = 1.0,
    collection=None,
    cfg: Optional[Dict[str, str]] = None,
) -> List:
    """Mengimpor model 3D fotorealistis CC0 (.gltf) dari `Studio/Assets-Photoreal/Models/`."""
    import bpy, math

    assets_dir, manifest = load_manifest(cfg)
    if model_id not in manifest["models"]:
        raise KeyError(f"Unknown model '{model_id}'. Available: {list(manifest['models'].keys())}")
    gltf_path = assets_dir / manifest["models"][model_id]

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(gltf_path))
    imported = [obj for obj in bpy.data.objects if obj not in before]

    root = bpy.data.objects.new(f"CC0_{model_id}_Root", None)
    target_col = collection or bpy.context.scene.collection
    target_col.objects.link(root)
    for obj in imported:
        if obj.parent is None:
            obj.parent = root
        if collection is not None:
            for c in list(obj.users_collection):
                c.objects.unlink(obj)
            collection.objects.link(obj)

    root.location = location
    root.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))
    root.scale = (scale, scale, scale)
    return [root] + imported


if __name__ == "__main__":
    cfg = load_studio_env()
    assets_dir, manifest = load_manifest(cfg)
    print(json.dumps({
        "studio_env": str(ENV_FILE),
        "render_engine": cfg["RENDER_ENGINE"],
        "eevee_raytracing": cfg["EEVEE_USE_RAYTRACING"],
        "assets_dir": str(assets_dir),
        "hdris": list(manifest["hdris"].keys()),
        "textures": list(manifest["textures"].keys()),
        "models": list(manifest["models"].keys()),
    }, indent=2))
