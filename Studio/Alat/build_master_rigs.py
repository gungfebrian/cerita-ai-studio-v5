#!/usr/bin/env python3
"""
CERITA-AI · MASTER CHARACTER RIG LIBRARY BUILDER & LINKER (WORKFLOW V5)
Menerapkan pola studio indie global (Zack D. Films / Glitch / Blender Studio):
  - Karakter utama TIDAK PERNAH dibangun ulang di tiap episode.
  - Setiap karakter dikunci sekali sebagai file Master `.blend` di `Studio/Master-Rigs/`
    (`Master_Asep.blend`, `Master_Dedi.blend`, `Master_AlienCmd.blend`) lengkap dengan:
      * Collection bersih (`CHAR_Asep`, `CHAR_Dedi`, `CHAR_AlienCmd`)
      * Material SSS + Ambient Occlusion (`cinema_12pillars_v4.inject_sss_and_ao_on_character`)
      * Mulut 3D Lip-Sync (`attach_lipsync_mouth`)
      * Kelopak Mata 3D Animasi (`attach_eyelids` untuk Asep)
      * Sculpted Cartoon Gyatt (`sculpt_cartoon_gyatt` untuk Asep, backpack auto-hidden)
      * Pustaka Action dasar terpaket (Slotted Actions 5.3.1)
  - Setiap shot episode cukup memanggil `link_master_character(...)` (`Library Linking` +
    `override_hierarchy_create`) sehingga konsistensi wajah/baju/skala 100% matematis lintas episode!

Cara membangun ulang seluruh Master Rig (cepat, ~3-5 detik, 0% render GPU):
  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
      --python Studio/Alat/build_master_rigs.py
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

STUDIO_ROOT = Path(__file__).resolve().parents[2]
CC0_DIR = STUDIO_ROOT / "Assets-CC0-Models"
BIBLE_DIR = STUDIO_ROOT / "Studio" / "V4-Reference-Modules"
MASTER_DIR = STUDIO_ROOT / "Studio" / "Master-Rigs"


def link_master_character(
    blend_name: str,
    collection_name: str,
    location: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    make_override: bool = True,
):
    """Dipanggil dari skrip shot episode: menautkan karakter Master tanpa menduplikasi data."""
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


def _build_one_master(
    out_blend: Path,
    collection_name: str,
    glb_file: Path,
    profile: str,
    with_gyatt: bool = False,
    with_eyelids: bool = False,
) -> None:
    import bpy

    if str(BIBLE_DIR) not in sys.path:
        sys.path.insert(0, str(BIBLE_DIR))
    import rig_and_props_v3 as rp
    import cinema_12pillars_v4 as c12

    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(col)

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_file))
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)

    armature = next((o for o in objs if o.type == "ARMATURE"), None)
    if armature is None:
        raise RuntimeError(f"Tidak menemukan Armature pada {glb_file}")
    armature.name = f"Arm_{profile.capitalize()}"

    if with_gyatt:
        rp.sculpt_cartoon_gyatt(objs)

    # Inject SSS + AO on character skin & clothing materials
    c12.inject_sss_and_ao_on_character(objs)

    # Attach 3D lip-sync mouth & move its parts into character collection
    before_m = set(bpy.data.objects)
    rp.attach_lipsync_mouth(armature, head_bone_name="head", profile=profile)
    for o in (set(bpy.data.objects) - before_m):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)

    if with_eyelids:
        before_e = set(bpy.data.objects)
        rp.attach_eyelids(armature, head_bone_name="head")
        for o in (set(bpy.data.objects) - before_e):
            for c in list(o.users_collection):
                c.objects.unlink(o)
            col.objects.link(o)

    # Embed reusable Jomok / Dedi Slotted Actions with fake_user so shots can grab them instantly
    acts = rp.create_all_jomok_actions()
    for a in acts.values():
        a.use_fake_user = True

    # Pack textures & mark collection as Asset for Blender Asset Browser
    try:
        bpy.ops.file.pack_all()
    except Exception:
        pass
    col.asset_mark()

    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend), compress=True)
    print(f"[MASTER RIG BUILT] {out_blend.name} | col={collection_name} | objs={len(col.all_objects)} | actions={len(acts)}", flush=True)


def build_all() -> None:
    MASTER_DIR.mkdir(parents=True, exist_ok=True)
    specs = [
        ("Master_Asep.blend",     "CHAR_Asep",     CC0_DIR / "Protagonist_B.glb", "asep",  True,  True),
        ("Master_Dedi.blend",     "CHAR_Dedi",     CC0_DIR / "Protagonist_A.glb", "dedi",  False, False),
        ("Master_AlienCmd.blend", "CHAR_AlienCmd", CC0_DIR / "SpaceRanger.glb",   "alien", False, False),
    ]
    for fname, cname, glb, prof, gyatt, lids in specs:
        if not glb.is_file():
            print(f"[SKIP] Missing source model: {glb}", flush=True)
            continue
        _build_one_master(MASTER_DIR / fname, cname, glb, prof, with_gyatt=gyatt, with_eyelids=lids)


if __name__ == "__main__":
    build_all()
