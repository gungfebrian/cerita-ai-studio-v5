#!/usr/bin/env python3
"""
CERITA-AI · MASTER CHARACTER RIG LIBRARY BUILDER & LINKER (WORKFLOW V5.1)
Membangun & menautkan seluruh pustaka karakter permanen (Pria, Wanita, & Asep Jamet Cool)
di `Studio/Master-Rigs/` lengkap dengan standar ZERO DOUBLE-LIP BUG:
  1. `Master_Asep.blend`           (`CHAR_Asep`)
  2. `Master_Asep_JametCool.blend` (`CHAR_AsepJamet` — Comma Hair + Kacamata Cengdem + Kalung Perak)
  3. `Master_Dedi.blend`           (`CHAR_Dedi`)
  4. `Master_Damar.blend`          (`CHAR_Damar` — Kacamata tipis, kemeja arang, zero backpack)
  5. `Master_Aris.blend`           (`CHAR_Aris` — Batik marun, kumis, jam emas)
  6. `Master_Bagas.blend`          (`CHAR_Bagas` — Jambul quiff, polo biru operasional)
  7. `Master_Hendra.blend`         (`CHAR_Hendra` — Wearpack mekanik biru pudar, pelipis uban)
  8. `Master_Ibu.blend`            (`CHAR_Ibu` — Karakter Wanita Ibu/Paruh Baya Indonesia)
  9. `Master_Sari.blend`           (`CHAR_Sari` — Karakter Wanita Muda Indonesia)
 10. `Master_AlienCmd.blend`       (`CHAR_AlienCmd`)

Standar Zero Double-Lip di Semua Master Rig:
  - Mesh anak mulut (`LipRim`, `Cavity`, `Tongue`, `Teeth`) otomatis diset `hide_render = True`
    saat diam (`mouth_open <= 0.025`) sehingga wajah bersih memakai pahatan bibir asli KayKit!
  - Warna `LipRim` disesuaikan ke warna kulit gelap/natural karakter (`roughness = 0.82`),
    bukan pink/putih pucat plastik.

Cara membangun seluruh Master Rig (hanya ~8-12 detik saat tidak ada render aktif):
  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
      --python Studio/Alat/build_master_rigs.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

STUDIO_ROOT = Path(__file__).resolve().parents[2]
CC0_DIR = STUDIO_ROOT / "Aura-Video" / "Assets" / "CC0-Models"
BIBLE_DIR = STUDIO_ROOT / "Aura-Video" / "V3-Bible"
MASTER_DIR = STUDIO_ROOT / "Studio" / "Master-Rigs"


def set_master_mouth(armature, openness: float) -> None:
    """Helper universal bebas 2-bibir: otomatis hide_render=True saat karakter diam (<= 0.025)."""
    if str(BIBLE_DIR) not in sys.path:
        sys.path.insert(0, str(BIBLE_DIR))
    import rig_and_props_v3 as rp

    ctrl = next((o for o in armature.children_recursive if o.name.endswith("_Ctrl") and "Mouth" in o.name), None)
    if ctrl is None:
        ctrl = next((o for o in armature.children_recursive if "_Mulut_Ctrl" in o.name), None)
    if ctrl is None:
        return
    hidden = openness <= 0.025
    for child in ctrl.children:
        child.hide_render = hidden
        child.hide_viewport = hidden
    if not hidden:
        rp.set_mouth_open(ctrl, min(openness, 0.72) * 0.82)


def link_master_character(
    blend_name: str,
    collection_name: str,
    location: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    make_override: bool = True,
):
    """Dipanggil dari skrip shot episode: menautkan karakter Master tanpa membangun ulang dari kode."""
    import bpy

    blend_path = MASTER_DIR / blend_name
    if not blend_path.is_file():
        raise FileNotFoundError(
            f"Master Rig belum dibuat: {blend_path}. Jalankan `blender -b --python Studio/Alat/build_master_rigs.py`."
        )

    with bpy.data.libraries.load(str(blend_path), link=True) as (data_from, data_to):
        if collection_name not in data_from.collections:
            raise KeyError(f"Collection '{collection_name}' tidak ditemukan di {blend_name}: {data_from.collections}")
        data_to.collections = [collection_name]

    linked_col = data_to.collections[0]
    bpy.context.scene.collection.children.link(linked_col)

    if make_override:
        view_layer = bpy.context.view_layer
        override_col = linked_col.override_hierarchy_create(bpy.context.scene, view_layer, do_fully_editable=True)
        bpy.context.scene.collection.children.unlink(linked_col)
        target_col = override_col
    else:
        target_col = linked_col

    armature = next((o for o in target_col.all_objects if o.type == "ARMATURE"), None)
    if armature is not None:
        armature.location = location
    return target_col, armature


def _make_mat(name: str, color: Tuple[float, float, float], rough: float = 0.75, metal: float = 0.0, coat: float = 0.0):
    import bpy

    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Coat Weight"].default_value = coat
    return m


def _parent_to_bone(armature, bone_name: str, obj, arm_pos: Tuple[float, float, float], arm_rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0)):
    from mathutils import Euler, Matrix

    bone = armature.data.bones[bone_name]
    tail_mat = bone.matrix_local.copy()
    tail_mat.translation = bone.tail_local.copy()
    obj.parent = armature
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    rot = tuple(math.radians(a) for a in arm_rot_deg)
    local_m = tail_mat.inverted() @ (Matrix.Translation(arm_pos) @ Euler(rot).to_matrix().to_4x4())
    obj.location = local_m.translation
    obj.rotation_euler = local_m.to_euler()
    return obj


def _apply_costume_tint(objs, shirt_col: Tuple[float, float, float], pants_col: Tuple[float, float, float], prefix: str):
    mat_body = _make_mat(f"Mat_{prefix}_Shirt", shirt_col, rough=0.82)
    mat_legs = _make_mat(f"Mat_{prefix}_Pants", pants_col, rough=0.86)
    for o in objs:
        if o.type != "MESH" or o.hide_render:
            continue
        part = o.name.split(".")[0].split("_")[-1]
        if part in ("Body", "ArmLeft", "ArmRight"):
            o.data.materials.clear()
            o.data.materials.append(mat_body)
        elif part in ("LegLeft", "LegRight"):
            o.data.materials.clear()
            o.data.materials.append(mat_legs)


def _attach_jamet_cool_kit(armature, col) -> None:
    """Comma hair belah tengah + kacamata hitam cengdem turun di hidung + kalung rantai perak tipis."""
    import bpy

    def _link_only(o):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        return o

    hair_mat = _make_mat("Mat_Jamet_CommaHair", (0.015, 0.013, 0.016), rough=0.34, coat=0.35)
    for side in (-1, 1):
        for idx in range(4):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.085)
            lock = _link_only(bpy.context.active_object)
            lock.name = f"AsepJamet_Comma_{'L' if side > 0 else 'R'}{idx}"
            lock.scale = (0.68, 0.95, 1.32 - 0.08 * idx)
            bpy.ops.object.transform_apply(scale=True)
            for p in lock.data.polygons:
                p.use_smooth = True
            lock.data.materials.append(hair_mat)
            x = side * (0.065 + idx * 0.055)
            z = 2.04 - idx * 0.048
            y = -0.34 - 0.02 * idx
            _parent_to_bone(armature, "head", lock, (x, y, z), (22.0, side * (26.0 + idx * 6.0), -side * 14.0))

    # Kacamata hitam cengdem tipis (low-slung di hidung: Z = 1.565m)
    shades_mat = _make_mat("Mat_Jamet_Cengdem", (0.01, 0.01, 0.014), rough=0.08, metal=0.25, coat=1.0)
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    shades = _link_only(bpy.context.active_object)
    shades.name = "AsepJamet_CengdemShades"
    shades.scale = (0.35, 0.045, 0.072)
    bpy.ops.object.transform_apply(scale=True)
    shades.data.materials.append(shades_mat)
    _parent_to_bone(armature, "head", shades, (0.0, -0.468, 1.565), (4.0, 0.0, 0.0))

    # Kalung rantai perak tipis
    chain_mat = _make_mat("Mat_Jamet_SilverChain", (0.86, 0.88, 0.92), rough=0.14, metal=0.96)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.215, minor_radius=0.012, major_segments=36, minor_segments=12)
    chain = _link_only(bpy.context.active_object)
    chain.name = "AsepJamet_SilverChain"
    for p in chain.data.polygons:
        p.use_smooth = True
    chain.data.materials.append(chain_mat)
    _parent_to_bone(armature, "chest", chain, (0.0, -0.02, 1.20), (14.0, 0.0, 0.0))


def _attach_female_hair_bun(armature, col, bun_color: Tuple[float, float, float], prefix: str, hijab_modest: bool = False) -> None:
    """Sanggul rapi / siluet rambut wanita Indonesia agar karakter Ibu & Sari langsung terbaca jelas."""
    import bpy

    h_mat = _make_mat(f"Mat_{prefix}_Hair", bun_color, rough=0.45)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=22, ring_count=14, radius=0.16 if not hijab_modest else 0.22)
    bun = bpy.context.active_object
    for c in list(bun.users_collection):
        c.objects.unlink(bun)
    col.objects.link(bun)
    bun.name = f"{prefix}_HairBun"
    for p in bun.data.polygons:
        p.use_smooth = True
    bun.data.materials.append(h_mat)
    _parent_to_bone(armature, "head", bun, (0.0, 0.34, 1.66 if hijab_modest else 1.74))


def _build_one_master(spec: Dict) -> None:
    import bpy

    if str(BIBLE_DIR) not in sys.path:
        sys.path.insert(0, str(BIBLE_DIR))
    import cinema_12pillars_v4 as c12
    import rig_and_props_v3 as rp

    out_blend: Path = MASTER_DIR / spec["blend"]
    collection_name: str = spec["collection"]
    glb_file: Path = CC0_DIR / spec["glb"]
    if not glb_file.is_file():
        print(f"[SKIP] Missing source GLB: {glb_file}", flush=True)
        return

    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(col)

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_file))
    objs = [o for o in bpy.data.objects if o not in before]
    drop_parts = set(spec.get("drop_parts", ("Backpack", "Cap")))

    for o in list(objs):
        if o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o)
            objs.remove(o)
            continue
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        if o.type == "MESH":
            part = o.name.split(".")[0].split("_")[-1]
            if part in drop_parts:
                o.hide_render = True
                o.hide_viewport = True

    armature = next((o for o in objs if o.type == "ARMATURE"), None)
    if armature is None:
        raise RuntimeError(f"Tidak menemukan Armature pada {glb_file}")
    armature.name = f"Arm_{spec['id'].capitalize()}"

    if spec.get("with_gyatt"):
        rp.sculpt_cartoon_gyatt(objs)

    if "costume" in spec:
        shirt_c, pants_c = spec["costume"]
        _apply_costume_tint(objs, shirt_c, pants_c, spec["id"])

    c12.inject_sss_and_ao_on_character(objs)

    # Attach 3D lip-sync mouth WITH ZERO DOUBLE-LIP DEFAULT (hidden at rest + natural matte lip color!)
    before_m = set(bpy.data.objects)
    m_info = rp.attach_lipsync_mouth(armature, head_bone_name="head", profile=spec.get("mouth_profile", "asep"), name_prefix=f"{spec['id'].capitalize()}_Mulut")
    lip_col = spec.get("lip_color", (0.44, 0.28, 0.24))
    rim_obj = m_info.get("rim")
    if rim_obj and rim_obj.data.materials:
        bsdf = rim_obj.data.materials[0].node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*lip_col, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.82
            bsdf.inputs["Specular IOR Level"].default_value = 0.18
    for o in (set(bpy.data.objects) - before_m):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        if o != m_info.get("anchor") and o != m_info.get("ctrl"):
            o.hide_render = True  # Default hidden when silent -> zero double-lip bug!

    if spec.get("with_eyelids", True):
        before_e = set(bpy.data.objects)
        rp.attach_eyelids(armature, head_bone_name="head", name_prefix=spec["id"].capitalize())
        for o in (set(bpy.data.objects) - before_e):
            for c in list(o.users_collection):
                c.objects.unlink(o)
            col.objects.link(o)

    if spec.get("jamet_cool"):
        _attach_jamet_cool_kit(armature, col)

    if spec.get("female_style") == "ibu":
        _attach_female_hair_bun(armature, col, (0.08, 0.07, 0.07), "Ibu", hijab_modest=True)
    elif spec.get("female_style") == "sari":
        _attach_female_hair_bun(armature, col, (0.04, 0.025, 0.02), "Sari", hijab_modest=False)

    acts = rp.create_all_jomok_actions()
    for a in acts.values():
        a.use_fake_user = True

    try:
        bpy.ops.file.pack_all()
    except Exception:
        pass
    col.asset_mark()

    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend), compress=True)
    print(f"[MASTER RIG BUILT] {out_blend.name} | col={collection_name} | objs={len(col.all_objects)}", flush=True)


def build_all() -> None:
    MASTER_DIR.mkdir(parents=True, exist_ok=True)
    specs = [
        {"id": "asep",       "blend": "Master_Asep.blend",           "collection": "CHAR_Asep",      "glb": "Protagonist_B.glb", "drop_parts": ("Backpack", "Cap"),           "with_gyatt": True,  "with_eyelids": True},
        {"id": "asep_jamet", "blend": "Master_Asep_JametCool.blend", "collection": "CHAR_AsepJamet", "glb": "Protagonist_B.glb", "drop_parts": ("Backpack", "Cap"),           "with_gyatt": True,  "with_eyelids": True, "jamet_cool": True, "costume": ((0.06, 0.06, 0.08), (0.14, 0.15, 0.18))},
        {"id": "dedi",       "blend": "Master_Dedi.blend",           "collection": "CHAR_Dedi",      "glb": "Protagonist_A.glb", "drop_parts": ("Backpack",),                 "with_gyatt": False, "with_eyelids": True, "mouth_profile": "dedi"},
        {"id": "damar",      "blend": "Master_Damar.blend",          "collection": "CHAR_Damar",     "glb": "Protagonist_A.glb", "drop_parts": ("Backpack",),                 "with_gyatt": False, "with_eyelids": True, "costume": ((0.26, 0.28, 0.31), (0.09, 0.10, 0.12))},
        {"id": "aris",       "blend": "Master_Aris.blend",           "collection": "CHAR_Aris",      "glb": "Protagonist_B.glb", "drop_parts": ("Backpack", "Cap"),           "with_gyatt": False, "with_eyelids": True, "costume": ((0.18, 0.08, 0.07), (0.04, 0.035, 0.04))},
        {"id": "bagas",      "blend": "Master_Bagas.blend",          "collection": "CHAR_Bagas",     "glb": "Protagonist_A.glb", "drop_parts": ("Backpack", "Glasses"),       "with_gyatt": False, "with_eyelids": True, "costume": ((0.08, 0.18, 0.36), (0.20, 0.18, 0.14))},
        {"id": "hendra",     "blend": "Master_Hendra.blend",         "collection": "CHAR_Hendra",    "glb": "Protagonist_A.glb", "drop_parts": ("Backpack", "Glasses"),       "with_gyatt": False, "with_eyelids": True, "costume": ((0.16, 0.26, 0.34), (0.11, 0.16, 0.22))},
        {"id": "ibu",        "blend": "Master_Ibu.blend",            "collection": "CHAR_Ibu",       "glb": "Protagonist_A.glb", "drop_parts": ("Backpack", "Glasses"),       "with_gyatt": False, "with_eyelids": True, "female_style": "ibu",  "lip_color": (0.56, 0.32, 0.30), "costume": ((0.38, 0.26, 0.34), (0.16, 0.14, 0.18))},
        {"id": "sari",       "blend": "Master_Sari.blend",           "collection": "CHAR_Sari",      "glb": "Protagonist_A.glb", "drop_parts": ("Backpack", "Glasses"),       "with_gyatt": False, "with_eyelids": True, "female_style": "sari", "lip_color": (0.62, 0.30, 0.32), "costume": ((0.52, 0.22, 0.28), (0.14, 0.16, 0.24))},
        {"id": "alien_cmd",  "blend": "Master_AlienCmd.blend",       "collection": "CHAR_AlienCmd",  "glb": "SpaceRanger.glb",   "drop_parts": ("Backpack",),                 "with_gyatt": False, "with_eyelids": False, "mouth_profile": "alien"},
    ]
    for sp in specs:
        _build_one_master(sp)


if __name__ == "__main__":
    build_all()
