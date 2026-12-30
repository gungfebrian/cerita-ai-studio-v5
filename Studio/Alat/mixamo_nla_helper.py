#!/usr/bin/env python3
"""
CERITA-AI · MIXAMO & ACTION LIBRARY NLA HELPER (BLENDER 5.3.1 SLOTTED ACTIONS)
Menghilangkan cara hardcore menulis pose tulang manual per frame!
Mendukung:
  1. Memuat seluruh klip animasi Mixamo (`.fbx` tanpa skin, `In Place`) atau `.glb`
     dari `Studio/Assets-Animations/` dan `Aura-Video/Assets/CC0-Models/Rig_Medium_*.glb`.
  2. Pemetaan otomatis nama tulang Mixamo (`mixamorig:Hips`, `mixamorig:LeftArm`, dst.)
     ke tulang KayKit/Quaternius `Rig_Medium` (`hips`, `spine`, `chest`, `upperarm.l`, dst.).
  3. Penumpukan NLA Strip aman Blender 5.3.1:
     - Otomatis mengikat `action_slot` (`target_id_type == 'OBJECT'`)
     - Otomatis set `strip.use_animated_influence = False` + `strip.influence = 1.0`
       (mencegah bug Blender 5.x di mana strip jatuh ke influence 0.0!).
     - Mendukung `blend_in` / `blend_out` mulus & `repeat` loop alami.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

STUDIO_ROOT = Path(__file__).resolve().parents[2]
ANIM_DIR = STUDIO_ROOT / "Studio" / "Assets-Animations"
KAYKIT_ANIM_DIR = STUDIO_ROOT / "Aura-Video" / "Assets" / "CC0-Models"

# Pemetaan tulang standar Mixamo -> KayKit Rig_Medium (23 tulang)
MIXAMO_TO_RIG_MEDIUM: Dict[str, str] = {
    "mixamorig:Hips":          "hips",
    "mixamorig:Spine":         "spine",
    "mixamorig:Spine1":        "spine",
    "mixamorig:Spine2":        "chest",
    "mixamorig:Neck":          "head",
    "mixamorig:Head":          "head",
    "mixamorig:LeftShoulder":  "upperarm.l",
    "mixamorig:LeftArm":       "upperarm.l",
    "mixamorig:LeftForeArm":   "lowerarm.l",
    "mixamorig:LeftHand":      "hand.l",
    "mixamorig:RightShoulder": "upperarm.r",
    "mixamorig:RightArm":      "upperarm.r",
    "mixamorig:RightForeArm":  "lowerarm.r",
    "mixamorig:RightHand":     "hand.r",
    "mixamorig:LeftUpLeg":     "upperleg.l",
    "mixamorig:LeftLeg":       "lowerleg.l",
    "mixamorig:LeftFoot":      "foot.l",
    "mixamorig:RightUpLeg":    "upperleg.r",
    "mixamorig:RightLeg":      "lowerleg.r",
    "mixamorig:RightFoot":     "foot.r",
}


def _remap_action_bones_mixamo_to_rig_medium(action) -> int:
    """Mengubah data_path F-Curve dari `pose.bones["mixamorig:*"]` ke tulang `Rig_Medium`."""
    remapped = 0
    # Blender 5.x Layered/Slotted Actions vs legacy fcurves
    fcurves = []
    if hasattr(action, "layers") and action.layers:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    fcurves.extend(list(bag.fcurves))
    elif hasattr(action, "fcurves"):
        fcurves = list(action.fcurves)

    for fc in fcurves:
        dp = fc.data_path
        if not dp.startswith('pose.bones["'):
            continue
        for src, dst in MIXAMO_TO_RIG_MEDIUM.items():
            token = f'pose.bones["{src}"]'
            if dp.startswith(token):
                fc.data_path = dp.replace(token, f'pose.bones["{dst}"]', 1)
                remapped += 1
                break
    return remapped


def _bind_object_slot(action, strip) -> None:
    """Wajib di Blender 5.x: ikat action_slot bertipe OBJECT agar NLA dievaluasi."""
    if not hasattr(action, "slots") or not action.slots:
        return
    slot = next((s for s in action.slots if getattr(s, "target_id_type", "") == "OBJECT"), action.slots[0])
    if hasattr(strip, "action_slot"):
        try:
            strip.action_slot = slot
        except Exception:
            pass


def load_action_library(anim_dir: Path = ANIM_DIR, include_kaykit_packs: bool = True) -> Dict[str, object]:
    """Mengimpor semua klip `.fbx` (Mixamo) & `.glb` animasi menjadi Blender Actions siap pakai."""
    import bpy

    loaded: Dict[str, object] = {}
    sources = []
    if anim_dir.is_dir():
        sources.extend(sorted(anim_dir.glob("*.fbx")))
        sources.extend(sorted(anim_dir.glob("*.glb")))
    if include_kaykit_packs and KAYKIT_ANIM_DIR.is_dir():
        sources.extend(sorted(KAYKIT_ANIM_DIR.glob("Rig_Medium_*.glb")))

    for src in sources:
        before_objs = set(bpy.data.objects)
        before_acts = set(bpy.data.actions)
        if src.suffix.lower() == ".fbx":
            bpy.ops.import_scene.fbx(filepath=str(src), ignore_leaf_bones=True)
        else:
            bpy.ops.import_scene.gltf(filepath=str(src))

        new_acts = [a for a in bpy.data.actions if a not in before_acts]
        for act in new_acts:
            if src.suffix.lower() == ".fbx":
                act.name = f"Mixamo_{src.stem}"
                _remap_action_bones_mixamo_to_rig_medium(act)
            act.use_fake_user = True
            loaded[act.name] = act

        # Buang armature sementara hasil import agar scene tetap 100% bersih (nol objek sampah!)
        for obj in (set(bpy.data.objects) - before_objs):
            bpy.data.objects.remove(obj, do_unlink=True)

    return loaded


def push_nla_clip(
    armature,
    action_name: str,
    start_frame: int,
    track_name: str = "Body_Motion",
    scale: float = 1.0,
    repeat: float = 1.0,
    blend_in: float = 6.0,
    blend_out: float = 6.0,
    blend_type: str = "REPLACE",
    influence: float = 1.0,
):
    """Menempelkan klip Action ke NLA Track karakter dengan kontrak Blender 5.3.1 yang aman."""
    import bpy

    act = bpy.data.actions.get(action_name)
    if act is None:
        raise KeyError(f"Action '{action_name}' tidak ditemukan. Panggil `load_action_library()` dulu.")

    if armature.animation_data is None:
        armature.animation_data_create()
    ad = armature.animation_data
    ad.action = None  # Pastikan NLA yang memegang kendali, bukan active action yang menimpa

    track = next((t for t in ad.nla_tracks if t.name == track_name), None)
    if track is None:
        track = ad.nla_tracks.new()
        track.name = track_name

    st = track.strips.new(name=f"{action_name}_{start_frame}", start=int(start_frame), action=act)
    _bind_object_slot(act, st)
    st.scale = float(scale)
    st.repeat = float(repeat)
    st.blend_in = float(blend_in)
    st.blend_out = float(blend_out)
    st.blend_type = blend_type
    st.extrapolation = "HOLD_FORWARD"
    # KRITIS BLENDER 5.x: matikan use_animated_influence agar influence tidak jatuh ke 0.0!
    st.use_animated_influence = False
    st.influence = float(influence)
    return st


if __name__ == "__main__":
    print(f"ANIM_DIR={ANIM_DIR} | KAYKIT_ANIM_DIR={KAYKIT_ANIM_DIR} | Mixamo bone mappings={len(MIXAMO_TO_RIG_MEDIUM)}")
