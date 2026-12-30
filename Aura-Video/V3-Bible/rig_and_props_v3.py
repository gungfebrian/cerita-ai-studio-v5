"""
Division 3: 3D Character Rigging, Cartoon Gyatt Sculpting, Lip-Sync & Prop Technical Director
Module: rig_and_props_v3.py (Blender 5.3.1 Apple Silicon Metal)

Reusable, mathematically & visually verified V3/V4 rigging/prop toolkit for "ASEP: JAM TIDUR SUCI":
  1. sculpt_cartoon_gyatt(objs, boost_back=0.42, boost_side=0.22, lift=0.05)
     - Clean, tear-free, smooth double-cheek Gaussian cartoon gyatt sculpting on Protagonist_B_Body
       plus blended rear-thigh continuity on LegLeft/LegRight, with Backpack auto-hidden.
  2. create_all_jomok_actions() & apply_jomok_pose_overlay(armature, mode, phase, ...)
     - 9 reusable Blender 5.3.1 Slotted Actions baked cleanly for KayKit Rig_Medium:
       * Jomok_SideLounge      (zero-clip lounger/pillow pose at ASEP_LOUNGE_LOC / ASEP_LOUNGE_ROT)
       * Jomok_BackhandSwat    (zero-clip swat pose, head never dips below Z=0.52)
       * Jomok_LookBackGlare
       * Jomok_SandalThrow
       * Jomok_HipSnapClimax
       * Dedi_PoleCling
       * Dedi_DuckCover        (crouching low shielding head/glasses)
       * Dedi_KneelRelief      (kneeling/panting in relief)
       * Dedi_AweGasp          (hands raised to cheeks staring skyward in awe)
     - Evaluated via NLA strip_time (with action_slot bound) so scene.frame_set() NEVER overwrites poses!
  3. attach_lipsync_mouth(armature, head_bone_name="head", profile="asep") & set_mouth_open(...)
     - Real stylized 3D cartoon mouth (curved lip rim + dark inner cavity + upper teeth + cute tongue)
       parented directly to the `head` bone with exact measured front-face offset per character
       (Asep / Dedi / Alien Commander), driven cleanly via `mouth_ctrl.scale.z` (0.12 closed -> 1.15 open)
       and optional CSV loader `load_lipsync_csv(csv_path)`.
  4. attach_eyelids(armature, head_bone_name="head") & set_eyelids(eyelids_dict, left_open, right_open)
     - Real sculpted 3D skin-toned curved eyelid shells (Subsurface Weight 0.25) + cute curved dark
       sleeping eyelash arcs parented directly to Asep's `head` bone, supporting independent left/right
       openness from 0.0 (peacefully asleep closed) -> 0.5 (half-lidded glare) -> 1.0 (fully open).
  5. build_sandal_jepit_3d(name="Prop_SandalJepit", scale=1.0)
     - Recognizable sculpted 3D Indonesian Sandal Jepit Swallow (curved anatomical white EVA sole,
       bright Swallow-blue textured footbed with heel badge, and sculpted 3D blue rubber V-strap).
  6. build_white_flag_3d(name="Prop_WhiteFlag", scale=1.0)
     - Sculpted wooden stick + wavy cloth white surrender flag with natural sinusoidal folds & sheen.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector


# =============================================================================
# 0. UTILITY HELPERS
# =============================================================================

def _clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 0.0 if x < e0 else 1.0
    t = _clamp01((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def _mat_principled(
    name: str,
    color: Tuple[float, float, float],
    roughness: float = 0.45,
    metallic: float = 0.0,
    specular: float = 0.5,
    coat: float = 0.0,
):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (*color[:3], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    return mat


# =============================================================================
# 1. TEAR-FREE SMOOTH GAUSSIAN CARTOON GYATT SCULPTING
# =============================================================================

def _gyatt_displacement(
    x: float,
    y: float,
    z: float,
    boost_back: float,
    boost_side: float,
    lift: float,
    leg_factor: float = 1.0,
) -> Tuple[float, float, float]:
    """
    Pure C-infinity spherical double-cheek displacement field in KayKit Rig_Medium rest-pose space:
      +X = CharLeft, -X = CharRight, +Y = Back (glutes), -Y = Front (belly/face), +Z = Up.

    Generates TWO plump, juicy, SPHERICAL cartoon peach cheeks (not a flat pancake shelf!) by
    inflating backward (+Y), outward (+/-X), AND vertically (+/-Z around cheek equator Z=0.475)
    smoothly together. Because displacement depends ONLY on rest coordinate (x, y, z), coincident
    vertices on glTF split seams move identically -> mathematically 0% mesh tearing.
    """
    # Vertical envelope: spans shorts (0.379..0.578) smoothly up to lower jacket hem (0.76)
    if leg_factor < 0.99:
        z_fade_lo = _smoothstep(0.32, 0.44, z)
    else:
        z_fade_lo = _smoothstep(0.28, 0.38, z)
    z_fade_hi = 1.0 - _smoothstep(0.58, 0.78, z)
    zu = (z - 0.480) / 0.145
    gz = math.exp(-(abs(zu) ** 2.2)) * z_fade_lo * z_fade_hi
    if gz < 1e-5:
        return (0.0, 0.0, 0.0)

    # Rearward mask: keep front tummy/crotch (Y < -0.02) completely clean & normal.
    gy_back = _smoothstep(-0.02, 0.16, y)
    # Side flare concentrated on rear-sides so cheeks round into plump spheres (NOT flat side wings!)
    gy_side = 0.12 + 0.88 * _smoothstep(-0.08, 0.16, y)

    # Double-cheek plump spherical lobes at X = +/-0.175 with a crisp cartoon cleft along X = 0
    lobe_l = math.exp(-(((x - 0.175) / 0.165) ** 2))
    lobe_r = math.exp(-(((x + 0.175) / 0.165) ** 2))
    base_dome = math.exp(-((x / 0.34) ** 2))
    shorts_mask = 1.0 - _smoothstep(0.55, 0.63, z)
    cleft = 1.0 - (0.36 * shorts_mask + 0.05) * math.exp(-((x / 0.052) ** 2))
    cheek = (0.42 * base_dome + 0.78 * (lobe_l + lobe_r)) * cleft

    # 1. Backward projection (+Y): huge round cartoon bubble-butt!
    dy = boost_back * leg_factor * gz * gy_back * cheek

    # 2. Balanced spherical side rounding (+/-X): plump width WITHOUT flat horizontal wings!
    ax = abs(x)
    gx_side = _smoothstep(0.06, 0.24, ax) * math.exp(-(((ax - 0.24) / 0.18) ** 2))
    dx = math.copysign(boost_side * 0.72 * leg_factor * gz * gy_side * gx_side, x) if ax > 1e-5 else 0.0

    # 3. Spherical vertical volume inflation (+/-Z) so each cheek is tall & round like a peach!
    #    Upper half of cheek domes UPWARD (+Z), lower half rounds generously DOWNWARD (-Z),
    #    plus net perky `lift` so the silhouette reads as a massive round bubble gyatt from EVERY angle!
    z_balloon = math.tanh((z - 0.475) / 0.058)  # smoothly -1 at bottom of shorts -> +1 at top
    sphere_z = 0.28 * boost_back * z_balloon
    dz = (sphere_z + lift) * leg_factor * gz * gy_back * cheek

    return (dx, dy, dz)


def _subdivide_pelvis_region(obj: bpy.types.Object, z_max: float = 0.74, cuts: int = 2) -> None:
    """
    Locally subdivide faces in the lower pelvis/shorts zone (Z < z_max) using linear grid-fill
    subdivision (smooth=0.0 so split UV seam edges subdivide identically -> zero cracks!),
    triangulate any boundary n-gons, and set smooth shading on the rear glute faces.
    Preserves ALL UVs and Armature vertex-group weights automatically via BMesh!
    """
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    target_edges = set()
    for f in bm.faces:
        cz = sum(v.co.z for v in f.verts) / len(f.verts)
        if cz < z_max:
            for e in f.edges:
                target_edges.add(e)

    if target_edges:
        bmesh.ops.subdivide_edges(
            bm,
            edges=list(target_edges),
            cuts=cuts,
            use_grid_fill=True,
            smooth=0.0,
        )
        # Clean up any boundary >4-gons created where subdivided faces meet upper torso quads
        ngons = [f for f in bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(bm, faces=ngons)

    # Smooth-shade the glute/shorts region so light rolls like Pixar plastic/clay across the cheeks!
    for f in bm.faces:
        cz = sum(v.co.z for v in f.verts) / len(f.verts)
        cy = sum(v.co.y for v in f.verts) / len(f.verts)
        if cz < 0.60 and cy > -0.02:
            f.smooth = True

    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.update()


def sculpt_cartoon_gyatt(
    objs: Iterable[bpy.types.Object],
    boost_back: float = 0.42,
    boost_side: float = 0.22,
    lift: float = 0.05,
    subdivide: bool = True,
    hide_backpack: bool = True,
) -> Dict[str, dict]:
    """
    Apply smooth, tear-free double-cheek cartoon gyatt sculpting in rest pose to Asep's
    `Body` + upper `LegLeft`/`LegRight` meshes, and hide `Backpack` so the giant gyatt is 100% visible.

    Args:
        objs: Iterable of imported character objects (e.g. `new_objs` from `import_glb_under_root`,
              or `armature.children_recursive`).
        boost_back: Backward +Y glute projection in meters (default 0.42m -> super thicc cartoon!).
        boost_side: Lateral +/-X hip & cheek flare in meters (default 0.22m).
        lift: Perky vertical glute rounding amplitude in meters (default 0.05m).
        subdivide: Subdivide pelvis/shorts region locally (cuts=2) for silky-smooth round cheeks.
        hide_backpack: Hide any Backpack mesh so the sculpted gyatt is unobstructed.

    Returns:
        Summary dict of sculpted meshes and post-sculpt bounds for verification.
    """
    report: Dict[str, dict] = {}
    obj_list = list(objs)

    for obj in obj_list:
        if obj.type != "MESH":
            continue

        if hide_backpack and "Backpack" in obj.name:
            obj.hide_render = True
            obj.hide_viewport = True
            report[obj.name] = {"hidden": True}
            continue

        is_body = "Body" in obj.name
        is_leg = ("LegLeft" in obj.name) or ("LegRight" in obj.name)
        if not (is_body or is_leg):
            continue

        # Prevent accidental double-sculpting if called twice on the same mesh
        if obj.data.get("_gyatt_sculpted_v3"):
            report[obj.name] = {"skipped_already_sculpted": True}
            continue

        if subdivide:
            _subdivide_pelvis_region(obj, z_max=0.74 if is_body else 0.54, cuts=2 if is_body else 1)

        me = obj.data
        leg_factor = 1.0 if is_body else 0.34
        max_dy = 0.0
        max_dx = 0.0

        # Compute all displacements from rest coordinates before writing
        for v in me.vertices:
            x, y, z = v.co.x, v.co.y, v.co.z
            dx, dy, dz = _gyatt_displacement(
                x, y, z,
                boost_back=boost_back,
                boost_side=boost_side,
                lift=lift,
                leg_factor=leg_factor,
            )
            if dx != 0.0 or dy != 0.0 or dz != 0.0:
                v.co.x = x + dx
                v.co.y = y + dy
                v.co.z = z + dz
                if dy > max_dy:
                    max_dy = dy
                if abs(dx) > max_dx:
                    max_dx = abs(dx)

        # Ensure smooth shading on upper rear thighs too
        if is_leg:
            for p in me.polygons:
                if p.center.z > 0.32 and p.center.y > 0.0:
                    p.use_smooth = True

        me["_gyatt_sculpted_v3"] = True
        me.update()

        ys = [v.co.y for v in me.vertices]
        xs = [v.co.x for v in me.vertices]
        zs = [v.co.z for v in me.vertices]
        report[obj.name] = {
            "verts": len(me.vertices),
            "max_dy": round(max_dy, 4),
            "max_dx": round(max_dx, 4),
            "bounds_x": (round(min(xs), 4), round(max(xs), 4)),
            "bounds_y": (round(min(ys), 4), round(max(ys), 4)),
            "bounds_z": (round(min(zs), 4), round(max(zs), 4)),
        }

    return report


# =============================================================================
# 2. SASSY "JOMOK" POSE & CHOREOGRAPHY SYSTEM (BLENDER 5.3.1 SLOTTED ACTIONS)
# =============================================================================

JOMOK_ACTION_NAMES = (
    "Jomok_SideLounge",
    "Jomok_BackhandSwat",
    "Jomok_LookBackGlare",
    "Jomok_SandalThrow",
    "Jomok_HipSnapClimax",
    "Dedi_PoleCling",
    "Dedi_DuckCover",
    "Dedi_KneelRelief",
    "Dedi_AweGasp",
)

# Verified zero-clipping root transform for Asep (scale=0.90) lounging on AsepLounger
# (loc=(0.10,0.25,0.34), scale=(2.55,1.15,0.22), top Z=0.45) + AsepPillow
# (loc=(0.88,0.25,0.49), scale=(0.58,0.74,0.16), top Z=0.57):
ASEP_LOUNGE_LOC: Tuple[float, float, float] = (0.12, 0.25, 0.45)
ASEP_LOUNGE_ROT: Tuple[float, float, float] = (0.0, 0.0, -math.pi * 0.5)

# All KayKit Rig_Medium deformable bones that our custom actions control cleanly
_RIG_MEDIUM_POSE_BONES = (
    "hips", "spine", "chest", "head",
    "upperarm.l", "lowerarm.l", "wrist.l", "hand.l",
    "upperarm.r", "lowerarm.r", "wrist.r", "hand.r",
    "upperleg.l", "lowerleg.l", "foot.l",
    "upperleg.r", "lowerleg.r", "foot.r",
)


def _deg_quat(rx: float, ry: float, rz: float) -> Quaternion:
    return Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion()


def _bake_slotted_action(
    action_name: str,
    keyframes: List[Tuple[float, Dict[str, dict]]],
    slot_name: str = "Rig_Medium",
) -> bpy.types.Action:
    """
    Create (or replace) a clean Blender 5.3.1 Slotted Action with Bezier keyframes for all
    bones in `_RIG_MEDIUM_POSE_BONES`, guaranteeing smooth quaternion continuity (no sign flips!)
    and full compatibility with NLA `strip_time` evaluation.

    keyframes: list of (frame_num, {bone_name: {"rot": (rx, ry, rz), "loc": (lx, ly, lz)}})
    """
    old = bpy.data.actions.get(action_name)
    if old is not None:
        bpy.data.actions.remove(old)

    act = bpy.data.actions.new(action_name)
    act.use_fake_user = True
    slot = act.slots.new(id_type="OBJECT", name=slot_name)
    layer = act.layers.new("JomokLayer")
    strip = layer.strips.new(type="KEYFRAME")
    cb = strip.channelbag(slot, ensure=True)

    # Determine which bones have location keys
    bones_with_loc = set()
    for _, pose_map in keyframes:
        for bname, spec in pose_map.items():
            if "loc" in spec:
                bones_with_loc.add(bname)

    for bname in _RIG_MEDIUM_POSE_BONES:
        q_curves = [
            cb.fcurves.new(data_path=f'pose.bones["{bname}"].rotation_quaternion', index=i)
            for i in range(4)
        ]
        prev_q: Optional[Quaternion] = None
        for fr, pose_map in keyframes:
            rot_deg = pose_map.get(bname, {}).get("rot", (0.0, 0.0, 0.0))
            q = _deg_quat(*rot_deg)
            # Enforce shortest-arc quaternion hemisphere continuity!
            if prev_q is not None and prev_q.dot(q) < 0.0:
                q = -q
            prev_q = q
            for i, fc in enumerate(q_curves):
                kp = fc.keyframe_points.insert(float(fr), float(q[i]), options={"FAST"})
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"
        for fc in q_curves:
            fc.update()

        if bname in bones_with_loc:
            l_curves = [
                cb.fcurves.new(data_path=f'pose.bones["{bname}"].location', index=i)
                for i in range(3)
            ]
            for fr, pose_map in keyframes:
                loc = pose_map.get(bname, {}).get("loc", (0.0, 0.0, 0.0))
                for i, fc in enumerate(l_curves):
                    kp = fc.keyframe_points.insert(float(fr), float(loc[i]), options={"FAST"})
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"
            for fc in l_curves:
                fc.update()

    return act


def _merge_pose(base: Dict[str, dict], overrides: Dict[str, dict]) -> Dict[str, dict]:
    out = {k: dict(v) for k, v in base.items()}
    for b, spec in overrides.items():
        if b in out:
            out[b].update(spec)
        else:
            out[b] = dict(spec)
    return out


def create_all_jomok_actions() -> Dict[str, bpy.types.Action]:
    """
    Bake all 9 reusable Blender 5.3.1 Slotted Choreography Actions onto `bpy.data.actions`:
      1. `Jomok_SideLounge`    (0..48 loop — mathematically zero-clip on AsepLounger + AsepPillow)
      2. `Jomok_BackhandSwat`  (0..36 action — zero-clip swat, head never dips below Z=0.52)
      3. `Jomok_LookBackGlare` (0..48 loop)
      4. `Jomok_SandalThrow`   (0..36 action)
      5. `Jomok_HipSnapClimax` (0..48 action)
      6. `Dedi_PoleCling`      (0..24 loop)
      7. `Dedi_DuckCover`      (0..24 loop — low crouch shielding head/glasses)
      8. `Dedi_KneelRelief`    (0..36 loop — kneeling/panting in relief)
      9. `Dedi_AweGasp`        (0..36 loop — hands raised to cheeks staring skyward in awe)

    Returns dict {action_name: Action}.
    """
    created: Dict[str, bpy.types.Action] = {}

    # -------------------------------------------------------------------------
    # 1. Jomok_SideLounge (48f loop — ZERO-CLIPPING on AsepLounger + AsepPillow!)
    #    Designed for `asep_r.scale = 0.90`, `ASEP_LOUNGE_LOC = (0.12, 0.25, 0.45)`,
    #    `ASEP_LOUNGE_ROT = (0.0, 0.0, -pi/2)` on:
    #      * AsepLounger top Z = 0.45
    #      * AsepPillow  top Z = 0.57 (centered at X=0.88, Y=0.25)
    #    NOTE on Rig_Medium `hips` bone local translation axes:
    #      loc.x = Armature +X (World -Y across lounger width)
    #      loc.y = Armature +Z (World +Z vertical height above lounger!)
    #      loc.z = Armature -Y (World -X along lounger length: + pushes toward feet, - toward pillow)
    #    Guarantees across ALL phases [0.0, 0.25, 0.5, 0.75]:
    #      * Body & ArmLeft min_Z in [0.452, 0.485] (flush ON TOP of wood Z=0.45!)
    #      * Head min_Z in [0.545, 0.580] (cozily ON TOP of AsepPillow Z=0.57!)
    #      * LegLeft min_Z in [0.460, 0.520] (resting naturally on wood!)
    #      * Giant double-cheek cartoon gyatt perched high & proud!
    # -------------------------------------------------------------------------
    side_base = {
        "hips":       {"loc": (-0.10, 0.072, 0.34), "rot": (-88.0, -8.3, -85.0)},
        "spine":      {"rot": (4.0, 11.0, 8.0)},
        "chest":      {"rot": (6.0, 8.0, 10.0)},
        "head":       {"rot": (-10.0, -10.0, 22.0)},
        # Left arm (bottom arm): resting cleanly ON lounger/pillow (min_Z ~ 0.468), cradling cheek!
        "upperarm.l": {"rot": (32.0, 0.0, -54.0)},
        "lowerarm.l": {"rot": (46.0, 0.0, -56.0)},
        "hand.l":     {"rot": (12.0, -6.0, -8.0)},
        # Right arm (top arm): draped casually along waist with sassy limp wrist atop giant gyatt!
        "upperarm.r": {"rot": (-42.0, 14.0, -16.0)},
        "lowerarm.r": {"rot": (-30.0, 12.0, 40.0)},
        "hand.r":     {"rot": (46.0, 22.0, 18.0)},
        # Legs: left leg resting cleanly ON lounger, top right leg sassily bent & kicked up!
        "upperleg.l": {"rot": (-12.0, -8.0, -26.0)},
        "lowerleg.l": {"rot": (26.0, 0.0, 0.0)},
        "foot.l":     {"rot": (-12.0, 0.0, 0.0)},
        "upperleg.r": {"rot": (-46.0, 16.0, -14.0)},
        "lowerleg.r": {"rot": (92.0, 0.0, 0.0)},
        "foot.r":     {"rot": (-32.0, 0.0, 12.0)},
    }
    created["Jomok_SideLounge"] = _bake_slotted_action("Jomok_SideLounge", [
        (0,  side_base),
        (12, _merge_pose(side_base, {
            "hips":       {"loc": (-0.10, 0.080, 0.34), "rot": (-88.0, -8.8, -83.5)},
            "chest":      {"rot": (7.5, 9.0, 10.5)},
            "head":       {"rot": (-10.8, -9.0, 23.5)},
            "upperleg.r": {"rot": (-52.0, 18.0, -18.0)},
            "lowerleg.r": {"rot": (102.0, 0.0, 0.0)},
            "hand.r":     {"rot": (54.0, 26.0, 22.0)},
        })),
        (24, _merge_pose(side_base, {
            "hips":       {"loc": (-0.10, 0.068, 0.34), "rot": (-88.0, -7.8, -86.0)},
            "head":       {"rot": (-9.2, -10.8, 21.0)},
            "upperleg.r": {"rot": (-42.0, 14.0, -12.0)},
            "lowerleg.r": {"rot": (84.0, 0.0, 0.0)},
        })),
        (36, _merge_pose(side_base, {
            "hips":       {"loc": (-0.10, 0.077, 0.34), "rot": (-88.0, -8.5, -84.0)},
            "chest":      {"rot": (7.0, 8.8, 10.2)},
            "upperleg.r": {"rot": (-50.0, 17.0, -16.0)},
            "lowerleg.r": {"rot": (98.0, 0.0, 0.0)},
        })),
        (48, side_base),
    ])

    # -------------------------------------------------------------------------
    # 2. Jomok_BackhandSwat (36f action — ZERO-CLIPPING, head NEVER dips below Z=0.52!)
    #    Stays lounging cleanly ON lounger & pillow, lazily flicks right arm in a wildly sassy
    #    backhand slap straight up/back toward the UFO laser with gyatt jiggle!
    # -------------------------------------------------------------------------
    created["Jomok_BackhandSwat"] = _bake_slotted_action("Jomok_BackhandSwat", [
        (0, side_base),
        (10, _merge_pose(side_base, {
            "hips":       {"loc": (-0.10, 0.080, 0.34), "rot": (-88.0, -7.2, -83.0)},
            "spine":      {"rot": (6.0, 14.0, 10.0)},
            "chest":      {"rot": (8.0, 12.0, 12.0)},
            "head":       {"rot": (-10.0, -8.0, 20.0)},
            "upperarm.r": {"rot": (-18.0, 24.0, 56.0)},
            "lowerarm.r": {"rot": (12.0, 18.0, 88.0)},
            "hand.r":     {"rot": (-42.0, -25.0, 28.0)},
        })),
        (17, _merge_pose(side_base, {
            "hips":       {"loc": (-0.10, 0.095, 0.34), "rot": (-88.0, -7.8, -85.5)},
            "spine":      {"rot": (2.0, 8.0, 10.0)},
            "chest":      {"rot": (6.0, 2.0, 12.0)},
            "head":       {"rot": (-12.0, -14.0, 24.0)},
            "upperarm.l": {"rot": (34.0, 0.0, -54.0)},
            "upperarm.r": {"rot": (64.0, -24.0, -38.0)},
            "lowerarm.r": {"rot": (10.0, -14.0, 12.0)},
            "hand.r":     {"rot": (62.0, 35.0, -30.0)},
            "upperleg.r": {"rot": (-56.0, 18.0, -20.0)},
            "lowerleg.r": {"rot": (106.0, 0.0, 0.0)},
        })),
        (24, _merge_pose(side_base, {
            "hips":       {"loc": (-0.10, 0.076, 0.34), "rot": (-88.0, -7.5, -84.5)},
            "chest":      {"rot": (6.0, 5.0, 10.0)},
            "upperarm.r": {"rot": (32.0, -12.0, -26.0)},
            "lowerarm.r": {"rot": (-8.0, 6.0, 22.0)},
            "hand.r":     {"rot": (55.0, 28.0, -12.0)},
        })),
        (36, side_base),
    ])

    # -------------------------------------------------------------------------
    # 3. Jomok_LookBackGlare (48f loop — ICONIC STANDING GYATT HERO POSE!)
    #    Hips popped dramatically sideways & tilted backward (anterior pelvic tilt)
    #    putting the MASSIVE round bubble gyatt front-and-center in 3/4 rear view!
    #    Left hand planted firmly on his popped left hip (triangle elbow popped out!),
    #    right arm lifted sassily with diva limp-wrist, head turned a full -118 deg
    #    back over his right shoulder glaring DEAD INTO THE CAMERA!
    # -------------------------------------------------------------------------
    glare_base = {
        "hips":       {"loc": (0.09, -0.025, -0.02), "rot": (24.0, 8.0, 18.0)},
        "spine":      {"rot": (-16.0, -22.0, -10.0)},
        "chest":      {"rot": (-12.0, -32.0, -8.0)},
        "head":       {"rot": (6.0, -72.0, -10.0)},
        # Left hand firmly on popped hip with sassy triangle elbow sticking cleanly OUT to the left!
        "upperarm.l": {"rot": (-26.0, 8.0, 4.0)},
        "lowerarm.l": {"rot": (-104.0, 14.0, -14.0)},
        "wrist.l":    {"rot": (20.0, 0.0, -10.0)},
        "hand.l":     {"rot": (32.0, 10.0, -10.0)},
        # Right arm sassy raised-bent diva gesture out to side!
        "upperarm.r": {"rot": (-24.0, -12.0, 12.0)},
        "lowerarm.r": {"rot": (32.0, -14.0, 64.0)},
        "wrist.r":    {"rot": (-24.0, 16.0, 12.0)},
        "hand.r":     {"rot": (-54.0, 22.0, 20.0)},
        # Contrapposto diva stance: right leg planted solid, left knee sassily bent!
        "upperleg.r": {"rot": (-6.0, -8.0, 8.0)},
        "lowerleg.r": {"rot": (8.0, 0.0, 0.0)},
        "foot.r":     {"rot": (-3.0, 0.0, -5.0)},
        "upperleg.l": {"rot": (-28.0, 14.0, 14.0)},
        "lowerleg.l": {"rot": (38.0, 0.0, 0.0)},
        "foot.l":     {"rot": (-12.0, 0.0, 6.0)},
    }
    created["Jomok_LookBackGlare"] = _bake_slotted_action("Jomok_LookBackGlare", [
        (0,  glare_base),
        (12, _merge_pose(glare_base, {
            "hips":       {"loc": (0.115, -0.032, -0.03), "rot": (28.0, 11.0, 22.0)},
            "spine":      {"rot": (-18.0, -24.0, -12.0)},
            "chest":      {"rot": (-14.0, -35.0, -10.0)},
            "head":       {"rot": (8.0, -76.0, -12.0)},
            "hand.r":     {"rot": (-62.0, 26.0, 24.0)},
        })),
        (24, _merge_pose(glare_base, {
            "hips":       {"loc": (0.075, -0.020, -0.015), "rot": (22.0, 6.0, 15.0)},
            "head":       {"rot": (5.0, -69.0, -8.0)},
        })),
        (36, _merge_pose(glare_base, {
            "hips":       {"loc": (0.110, -0.030, -0.028), "rot": (27.0, 10.0, 21.0)},
            "chest":      {"rot": (-13.0, -34.0, -9.0)},
            "head":       {"rot": (7.0, -75.0, -11.0)},
        })),
        (48, glare_base),
    ])

    # -------------------------------------------------------------------------
    # 4. Jomok_SandalThrow (36f action)
    #    Dramatic sassy hip-cocked windup -> explosive whip flick throwing the
    #    3D Sandal Jepit straight up-forward into the Black Hole!
    # -------------------------------------------------------------------------
    throw_windup = {
        "hips":       {"loc": (0.09, -0.04, -0.02), "rot": (24.0, -24.0, 18.0)},
        "spine":      {"rot": (-12.0, -18.0, -10.0)},
        "chest":      {"rot": (-14.0, -26.0, -8.0)},
        "head":       {"rot": (-12.0, 38.0, -6.0)},
        # Left hand stays sassily planted on hip!
        "upperarm.l": {"rot": (-26.0, 8.0, 4.0)},
        "lowerarm.l": {"rot": (-104.0, 14.0, -14.0)},
        "hand.l":     {"rot": (32.0, 10.0, -10.0)},
        # Right arm cocked WAY back & high holding the Sandal Jepit!
        "upperarm.r": {"rot": (48.0, -24.0, -52.0)},
        "lowerarm.r": {"rot": (28.0, -12.0, 62.0)},
        "hand.r":     {"rot": (-25.0, 18.0, -18.0)},
        "upperleg.r": {"rot": (16.0, -12.0, 8.0)},
        "lowerleg.r": {"rot": (24.0, 0.0, 0.0)},
        "upperleg.l": {"rot": (-28.0, 10.0, 10.0)},
        "lowerleg.l": {"rot": (34.0, 0.0, 0.0)},
    }
    throw_release = {
        "hips":       {"loc": (0.06, -0.02, 0.04), "rot": (28.0, 26.0, 16.0)},
        "spine":      {"rot": (-10.0, 16.0, -8.0)},
        "chest":      {"rot": (-6.0, 24.0, -8.0)},
        "head":       {"rot": (-16.0, -24.0, 6.0)},
        "upperarm.l": {"rot": (-28.0, 8.0, 6.0)},
        "lowerarm.l": {"rot": (-104.0, 14.0, -14.0)},
        "hand.l":     {"rot": (32.0, 10.0, -10.0)},
        # Right arm whipped straight up-forward toward Black Hole with sassy wrist flick!
        "upperarm.r": {"rot": (52.0, 18.0, 68.0)},
        "lowerarm.r": {"rot": (4.0, 6.0, 12.0)},
        "hand.r":     {"rot": (-58.0, 26.0, 22.0)},
        "upperleg.r": {"rot": (-24.0, -8.0, 6.0)},
        "lowerleg.r": {"rot": (18.0, 0.0, 0.0)},
        "upperleg.l": {"rot": (14.0, 12.0, 14.0)},
        "lowerleg.l": {"rot": (36.0, 0.0, 0.0)},
    }
    throw_follow = _merge_pose(throw_release, {
        "hips":       {"loc": (0.11, -0.03, -0.02), "rot": (30.0, 22.0, 22.0)},
        "chest":      {"rot": (-14.0, 16.0, -10.0)},
        "head":       {"rot": (-8.0, -14.0, 10.0)},
        "upperarm.r": {"rot": (34.0, 12.0, 76.0)},
        "lowerarm.r": {"rot": (-12.0, 10.0, 32.0)},
        "hand.r":     {"rot": (-66.0, 30.0, 28.0)},
    })
    created["Jomok_SandalThrow"] = _bake_slotted_action("Jomok_SandalThrow", [
        (0,  glare_base),
        (11, throw_windup),
        (18, throw_release),
        (26, throw_follow),
        (36, throw_follow),
    ])

    # -------------------------------------------------------------------------
    # 5. Jomok_HipSnapClimax (48f action)
    #    Iconic exaggerated hip-pop + hand on hip + dramatic raised hand snap
    #    that blasts the Cosmic Titan into deep space!
    # -------------------------------------------------------------------------
    snap_charge = {
        "hips":       {"loc": (0.13, -0.035, -0.03), "rot": (28.0, 16.0, 24.0)},
        "spine":      {"rot": (-18.0, -10.0, -12.0)},
        "chest":      {"rot": (-14.0, -16.0, -10.0)},
        "head":       {"rot": (-14.0, -18.0, -8.0)},
        "upperarm.l": {"rot": (-26.0, 10.0, 6.0)},
        "lowerarm.l": {"rot": (-104.0, 16.0, -16.0)},
        "hand.l":     {"rot": (32.0, 12.0, -12.0)},
        # Right hand held dramatically high poised to SNAP!
        "upperarm.r": {"rot": (62.0, 14.0, 42.0)},
        "lowerarm.r": {"rot": (18.0, -14.0, 38.0)},
        "wrist.r":    {"rot": (12.0, 10.0, -8.0)},
        "hand.r":     {"rot": (22.0, -14.0, 12.0)},
        "upperleg.r": {"rot": (-6.0, -10.0, 10.0)},
        "lowerleg.r": {"rot": (8.0, 0.0, 0.0)},
        "upperleg.l": {"rot": (-34.0, 16.0, 20.0)},
        "lowerleg.l": {"rot": (46.0, 0.0, 0.0)},
    }
    snap_impact = _merge_pose(snap_charge, {
        "hips":       {"loc": (0.16, -0.045, -0.05), "rot": (34.0, 24.0, 28.0)},
        "spine":      {"rot": (-22.0, -16.0, -14.0)},
        "chest":      {"rot": (-18.0, -24.0, -12.0)},
        "head":       {"rot": (-10.0, -28.0, -14.0)},
        # Explosive wrist/arm snap recoil!
        "upperarm.r": {"rot": (76.0, -18.0, 22.0)},
        "lowerarm.r": {"rot": (6.0, -20.0, 14.0)},
        "wrist.r":    {"rot": (-34.0, 24.0, 18.0)},
        "hand.r":     {"rot": (-58.0, 32.0, 26.0)},
    })
    snap_after = _merge_pose(snap_charge, {
        "hips":       {"loc": (0.14, -0.035, -0.04), "rot": (30.0, 20.0, 25.0)},
        "head":       {"rot": (-6.0, -24.0, -10.0)},
        "upperarm.r": {"rot": (66.0, -10.0, 28.0)},
        "lowerarm.r": {"rot": (12.0, -12.0, 24.0)},
        "hand.r":     {"rot": (-46.0, 24.0, 18.0)},
    })
    created["Jomok_HipSnapClimax"] = _bake_slotted_action("Jomok_HipSnapClimax", [
        (0,  glare_base),
        (14, snap_charge),
        (20, snap_impact),
        (30, snap_after),
        (48, snap_after),
    ])

    # -------------------------------------------------------------------------
    # 6. Dedi_PoleCling (24f frantic wind-flap loop!)
    #    Dedi grips the streetlight pole tightly with BOTH hands in front (-Y)
    #    while his entire torso & legs flap horizontally upward toward the Black Hole!
    #    (Remember hips loc.y = +Z up, loc.z = -Y forward -> negative loc.z pulls hips back!)
    # -------------------------------------------------------------------------
    cling_a = {
        "hips":       {"loc": (0.0, 0.48, -0.22), "rot": (-78.0, 4.0, -6.0)},
        "spine":      {"rot": (18.0, -4.0, 4.0)},
        "chest":      {"rot": (22.0, -2.0, 4.0)},
        "head":       {"rot": (36.0, 14.0, -8.0)},
        "upperarm.l": {"rot": (18.0, 12.0, -78.0)},
        "lowerarm.l": {"rot": (12.0, 0.0, -52.0)},
        "hand.l":     {"rot": (0.0, 0.0, -24.0)},
        "upperarm.r": {"rot": (18.0, -12.0, 78.0)},
        "lowerarm.r": {"rot": (12.0, 0.0, 52.0)},
        "hand.r":     {"rot": (0.0, 0.0, 24.0)},
        "upperleg.l": {"rot": (-22.0, 0.0, -12.0)},
        "lowerleg.l": {"rot": (32.0, 0.0, 0.0)},
        "foot.l":     {"rot": (24.0, 0.0, 0.0)},
        "upperleg.r": {"rot": (24.0, 0.0, 14.0)},
        "lowerleg.r": {"rot": (54.0, 0.0, 0.0)},
        "foot.r":     {"rot": (18.0, 0.0, 0.0)},
    }
    cling_b = _merge_pose(cling_a, {
        "hips":       {"loc": (0.0, 0.56, -0.26), "rot": (-86.0, -6.0, 8.0)},
        "spine":      {"rot": (24.0, 6.0, -6.0)},
        "chest":      {"rot": (26.0, 4.0, -4.0)},
        "head":       {"rot": (42.0, -16.0, 10.0)},
        "upperleg.l": {"rot": (26.0, 0.0, -16.0)},
        "lowerleg.l": {"rot": (58.0, 0.0, 0.0)},
        "upperleg.r": {"rot": (-24.0, 0.0, 12.0)},
        "lowerleg.r": {"rot": (26.0, 0.0, 0.0)},
    })
    cling_c = _merge_pose(cling_a, {
        "hips":       {"loc": (0.0, 0.44, -0.20), "rot": (-72.0, 6.0, -10.0)},
        "spine":      {"rot": (14.0, -6.0, 8.0)},
        "head":       {"rot": (32.0, 18.0, -12.0)},
        "upperleg.l": {"rot": (-14.0, 0.0, -8.0)},
        "lowerleg.l": {"rot": (48.0, 0.0, 0.0)},
        "upperleg.r": {"rot": (18.0, 0.0, 10.0)},
        "lowerleg.r": {"rot": (22.0, 0.0, 0.0)},
    })
    created["Dedi_PoleCling"] = _bake_slotted_action("Dedi_PoleCling", [
        (0,  cling_a),
        (8,  cling_b),
        (16, cling_c),
        (24, cling_a),
    ])

    # -------------------------------------------------------------------------
    # 7. Dedi_DuckCover (24f tense tremble loop — purposeful reaction to laser/explosion!)
    #    Dedi crouches low on grounded feet with BOTH arms raised shielding her head & glasses!
    # -------------------------------------------------------------------------
    duck_base = {
        "hips":       {"loc": (0.0, -0.098, 0.03), "rot": (18.0, 0.0, 0.0)},
        "spine":      {"rot": (16.0, 0.0, 0.0)},
        "chest":      {"rot": (16.0, 0.0, 0.0)},
        "head":       {"rot": (10.0, 0.0, 0.0)},
        # Both arms raised high & forward shielding head & glasses!
        "upperarm.l": {"rot": (56.0, 0.0, -56.0)},
        "lowerarm.l": {"rot": (92.0, 0.0, -48.0)},
        "hand.l":     {"rot": (10.0, 0.0, -14.0)},
        "upperarm.r": {"rot": (56.0, 0.0, 56.0)},
        "lowerarm.r": {"rot": (92.0, 0.0, 48.0)},
        "hand.r":     {"rot": (10.0, 0.0, 14.0)},
        # Low athletic crouch grounded cleanly at Z >= 0.005
        "upperleg.l": {"rot": (-64.0, 8.0, -8.0)},
        "lowerleg.l": {"rot": (90.0, 0.0, 0.0)},
        "foot.l":     {"rot": (-44.0, 0.0, 0.0)},
        "upperleg.r": {"rot": (-60.0, -8.0, 8.0)},
        "lowerleg.r": {"rot": (86.0, 0.0, 0.0)},
        "foot.r":     {"rot": (-44.0, 0.0, 0.0)},
    }
    created["Dedi_DuckCover"] = _bake_slotted_action("Dedi_DuckCover", [
        (0,  duck_base),
        (6,  _merge_pose(duck_base, {
            "hips":       {"loc": (0.0, -0.104, 0.03), "rot": (20.0, 3.0, -2.0)},
            "chest":      {"rot": (19.0, -3.0, 2.0)},
            "head":       {"rot": (14.0, -4.0, 2.0)},
            "upperarm.l": {"rot": (60.0, 0.0, -60.0)},
            "upperarm.r": {"rot": (60.0, 0.0, 60.0)},
        })),
        (12, _merge_pose(duck_base, {
            "hips":       {"loc": (0.0, -0.092, 0.03), "rot": (17.0, -3.0, 2.0)},
            "chest":      {"rot": (15.0, 3.0, -2.0)},
            "head":       {"rot": (8.0, 4.0, -2.0)},
        })),
        (18, _merge_pose(duck_base, {
            "hips":       {"loc": (0.0, -0.102, 0.03), "rot": (19.5, 2.0, -1.5)},
            "chest":      {"rot": (18.0, -2.0, 1.5)},
        })),
        (24, duck_base),
    ])

    # -------------------------------------------------------------------------
    # 8. Dedi_KneelRelief (36f panting-in-relief loop after the Black Hole closes!)
    #    Dedi catches his breath kneeling low on one knee, left hand bracing his knee,
    #    right hand clutching his chest while heaving a huge sigh of relief!
    # -------------------------------------------------------------------------
    kneel_base = {
        "hips":       {"loc": (0.0, -0.132, 0.0), "rot": (14.0, -6.0, 0.0)},
        "spine":      {"rot": (14.0, 4.0, 0.0)},
        "chest":      {"rot": (12.0, 4.0, 0.0)},
        "head":       {"rot": (-14.0, 6.0, 0.0)},
        "upperarm.l": {"rot": (-42.0, 0.0, -42.0)},
        "lowerarm.l": {"rot": (18.0, 0.0, -28.0)},
        "hand.l":     {"rot": (10.0, 0.0, 0.0)},
        "upperarm.r": {"rot": (-18.0, 0.0, 52.0)},
        "lowerarm.r": {"rot": (52.0, 0.0, 68.0)},
        "hand.r":     {"rot": (10.0, 0.0, 16.0)},
        "upperleg.l": {"rot": (-82.0, 6.0, -6.0)},
        "lowerleg.l": {"rot": (88.0, 0.0, 0.0)},
        "foot.l":     {"rot": (-20.0, 0.0, 0.0)},
        "upperleg.r": {"rot": (-8.0, -6.0, 6.0)},
        "lowerleg.r": {"rot": (98.0, 0.0, 0.0)},
        "foot.r":     {"rot": (36.0, 0.0, 0.0)},
    }
    created["Dedi_KneelRelief"] = _bake_slotted_action("Dedi_KneelRelief", [
        (0,  kneel_base),
        (9,  _merge_pose(kneel_base, {
            "hips":  {"loc": (0.0, -0.122, 0.0), "rot": (10.0, -5.0, 0.0)},
            "spine": {"rot": (10.0, 3.0, 0.0)},
            "chest": {"rot": (6.0, 3.0, 0.0)},
            "head":  {"rot": (-22.0, 8.0, 0.0)},
        })),
        (18, _merge_pose(kneel_base, {
            "hips":  {"loc": (0.0, -0.134, 0.0), "rot": (16.0, -7.0, 0.0)},
            "spine": {"rot": (16.0, 5.0, 0.0)},
            "chest": {"rot": (15.0, 5.0, 0.0)},
            "head":  {"rot": (-8.0, 4.0, 0.0)},
        })),
        (27, _merge_pose(kneel_base, {
            "hips":  {"loc": (0.0, -0.125, 0.0), "rot": (11.5, -5.5, 0.0)},
            "chest": {"rot": (8.0, 3.5, 0.0)},
            "head":  {"rot": (-19.0, 7.0, 0.0)},
        })),
        (36, kneel_base),
    ])

    # -------------------------------------------------------------------------
    # 9. Dedi_AweGasp (36f skyward jaw-drop loop during Cosmic Titan & Prismatic Snap!)
    #    Dedi stands grounded leaning slightly back staring skyward with BOTH hands
    #    raised right beside his cheeks in total wide-eyed awe!
    # -------------------------------------------------------------------------
    awe_base = {
        "hips":       {"loc": (0.0, 0.004, 0.0), "rot": (-6.0, 0.0, 0.0)},
        "spine":      {"rot": (-8.0, 0.0, 0.0)},
        "chest":      {"rot": (-10.0, 0.0, 0.0)},
        "head":       {"rot": (-22.0, 0.0, 0.0)},
        # Both hands clearly raised in front right beside his cheeks ("Home Alone" awe gasp!)
        "upperarm.l": {"rot": (18.0, 0.0, -56.0)},
        "lowerarm.l": {"rot": (84.0, 0.0, -22.0)},
        "hand.l":     {"rot": (10.0, 12.0, -10.0)},
        "upperarm.r": {"rot": (18.0, 0.0, 56.0)},
        "lowerarm.r": {"rot": (84.0, 0.0, 22.0)},
        "hand.r":     {"rot": (10.0, -12.0, 10.0)},
        "upperleg.l": {"rot": (-10.0, 8.0, -6.0)},
        "lowerleg.l": {"rot": (16.0, 0.0, 0.0)},
        "foot.l":     {"rot": (-2.0, 0.0, 0.0)},
        "upperleg.r": {"rot": (-8.0, -8.0, 6.0)},
        "lowerleg.r": {"rot": (14.0, 0.0, 0.0)},
        "foot.r":     {"rot": (-2.0, 0.0, 0.0)},
    }
    created["Dedi_AweGasp"] = _bake_slotted_action("Dedi_AweGasp", [
        (0,  awe_base),
        (9,  _merge_pose(awe_base, {
            "chest":      {"rot": (-13.0, 2.0, 0.0)},
            "head":       {"rot": (-26.0, 3.0, -2.0)},
            "upperarm.l": {"rot": (22.0, 0.0, -60.0)},
            "upperarm.r": {"rot": (22.0, 0.0, 60.0)},
        })),
        (18, _merge_pose(awe_base, {
            "chest":      {"rot": (-9.0, -2.0, 0.0)},
            "head":       {"rot": (-20.0, -3.0, 2.0)},
            "upperarm.l": {"rot": (15.0, 0.0, -52.0)},
            "upperarm.r": {"rot": (15.0, 0.0, 52.0)},
        })),
        (27, _merge_pose(awe_base, {
            "chest":      {"rot": (-12.0, 1.5, 0.0)},
            "head":       {"rot": (-25.0, 2.0, -1.5)},
        })),
        (36, awe_base),
    ])

    return created


def _ensure_action_slot_on_strip(act: bpy.types.Action, st) -> None:
    if hasattr(act, "slots") and hasattr(st, "action_slot"):
        for sl in act.slots:
            if sl.target_id_type == "OBJECT":
                st.action_slot = sl
                break


def apply_jomok_pose_overlay(
    armature: bpy.types.Object,
    mode: str,
    phase: float = 0.0,
    blend: float = 1.0,
    combine: bool = False,
    loop: bool = True,
) -> None:
    """
    Apply any reusable Sassy Jomok pose/action cleanly on `armature` in Blender 5.3.1
    using a dedicated top NLA track (`JomokOverlay`) with `action_slot` bound so that
    calling `scene.frame_set(fr)` NEVER overwrites or resets the pose!

    Args:
        armature: Character Armature object (`Rig_Medium`).
        mode: Action name or short alias:
              "Jomok_SideLounge" ("side_lounge"),
              "Jomok_BackhandSwat" ("backhand_swat"),
              "Jomok_LookBackGlare" ("look_back_glare"),
              "Jomok_SandalThrow" ("sandal_throw"),
              "Jomok_HipSnapClimax" ("hip_snap_climax"),
              "Dedi_PoleCling" ("pole_cling"),
              or "OFF"/"NONE" to disable overlay and return control to base NLA track 0.
        phase: Normalized progress [0..1] (or >1 if `loop=True`) OR frame index if > 1.5?
               Always normalized cycle/progress `0.0 .. 1.0` (wraps cleanly when `loop=True`,
               clamps at end when `loop=False`).
        blend: NLA strip influence (0.0 .. 1.0).
        combine: False = 'REPLACE' (full custom choreography pose); True = 'COMBINE' (blend atop base NLA).
        loop: Whether `phase` wraps modulo 1.0 (True for loops like SideLounge/LookBackGlare/PoleCling)
              or clamps to [0, 1] (False for one-shots like BackhandSwat/SandalThrow/HipSnapClimax).
    """
    if armature is None or armature.type != "ARMATURE":
        return

    alias_map = {
        "side_lounge": "Jomok_SideLounge",
        "backhand_swat": "Jomok_BackhandSwat",
        "look_back_glare": "Jomok_LookBackGlare",
        "sandal_throw": "Jomok_SandalThrow",
        "hip_snap_climax": "Jomok_HipSnapClimax",
        "pole_cling": "Dedi_PoleCling",
        "duck_cover": "Dedi_DuckCover",
        "dedi_duck_cover": "Dedi_DuckCover",
        "kneel_relief": "Dedi_KneelRelief",
        "dedi_kneel_relief": "Dedi_KneelRelief",
        "awe_gasp": "Dedi_AweGasp",
        "dedi_awe_gasp": "Dedi_AweGasp",
    }
    act_name = alias_map.get(mode.lower(), mode) if mode else "OFF"

    ad = armature.animation_data or armature.animation_data_create()
    ad.action = None

    # Find or create dedicated top overlay NLA track
    overlay_tr = None
    for tr in ad.nla_tracks:
        if tr.name == "JomokOverlay":
            overlay_tr = tr
            break

    if act_name.upper() in ("OFF", "NONE", ""):
        if overlay_tr is not None:
            overlay_tr.mute = True
        # If no other active NLA track drives this armature, reset pose bones cleanly to rest
        has_other_nla = any((not tr.mute and len(tr.strips) > 0) for tr in ad.nla_tracks)
        if not has_other_nla:
            for pb in armature.pose.bones:
                pb.location = (0.0, 0.0, 0.0)
                pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
                pb.rotation_euler = (0.0, 0.0, 0.0)
        return

    if act_name not in bpy.data.actions:
        create_all_jomok_actions()
    act = bpy.data.actions.get(act_name)
    if act is None:
        raise ValueError(f"Unknown jomok pose/action mode: {mode!r}")

    if overlay_tr is None:
        overlay_tr = ad.nla_tracks.new()
        overlay_tr.name = "JomokOverlay"
    overlay_tr.mute = False

    st = overlay_tr.strips[0] if len(overlay_tr.strips) > 0 else None
    if st is None or st.action != act:
        for old in list(overlay_tr.strips):
            overlay_tr.strips.remove(old)
        st = overlay_tr.strips.new(act_name, -100, act)
        st.frame_end = 10000
        _ensure_action_slot_on_strip(act, st)
        st.use_animated_time = True
        st.extrapolation = "HOLD"

    st.blend_type = "COMBINE" if combine else "REPLACE"
    b_val = _clamp01(float(blend))
    if b_val >= 0.999:
        # CRITICAL Blender 5.3.1 NLA rule: use_animated_influence=False gives guaranteed 1.0 influence!
        # (Setting use_animated_influence=True without an influence F-curve evaluates to 0.0!)
        st.use_animated_influence = False
    else:
        st.use_animated_influence = True
        inf_fc = None
        for fc in st.fcurves:
            if fc.data_path == "influence":
                inf_fc = fc
                break
        if inf_fc is None:
            st.influence = b_val
            st.keyframe_insert(data_path="influence", frame=0.0)
            for fc in st.fcurves:
                if fc.data_path == "influence":
                    inf_fc = fc
                    break
        if inf_fc is not None:
            for kp in inf_fc.keyframe_points:
                kp.co.y = b_val
                kp.interpolation = "CONSTANT"
            inf_fc.update()

    fr0, fr1 = act.frame_range
    span = max(1.0, float(fr1 - fr0))
    p = (float(phase) % 1.0) if loop else _clamp01(float(phase))
    st.strip_time = fr0 + p * span


# =============================================================================
# 3. REAL 3D ANIMATED MOUTH LIP-SYNC (BONE-PARENTED TO `head`)
# =============================================================================

# Exact measured front-face mouth rest coordinates in Armature space (from KayKit GLB inspection):
#   head bone tail_local = (0.0, 0.0, 1.4923)
#   head bone axes: X_b = (+1, 0, 0), Y_b = (0, 0, +1) [UP], Z_b = (0, -1, 0) [FORWARD]
#   Asep (Protagonist_B): nose Z=1.53 Y=-0.533, mouth line Z=1.415 Y=-0.456
#   Dedi (Protagonist_A): nose Z=1.52 Y=-0.517, mouth line Z=1.415 Y=-0.440
#   Alien (SpaceRanger):  nose Z=1.51 Y=-0.549, mouth line Z=1.400 Y=-0.440
MOUTH_FACE_PROFILES: Dict[str, Dict[str, object]] = {
    "asep": {
        "arm_pos": (-0.015, -0.464, 1.412),
        "width": 0.215,
        "height": 0.114,
        "depth": 0.016,
        "face_curve_r": 0.41,
        "lip_color": (0.82, 0.56, 0.46),
        "cavity_color": (0.035, 0.005, 0.010),
        "tongue_color": (0.90, 0.30, 0.38),
    },
    "dedi": {
        "arm_pos": (0.000, -0.449, 1.414),
        "width": 0.188,
        "height": 0.104,
        "depth": 0.016,
        "face_curve_r": 0.41,
        "lip_color": (0.82, 0.56, 0.46),
        "cavity_color": (0.035, 0.005, 0.010),
        "tongue_color": (0.90, 0.30, 0.38),
    },
    "alien": {
        "arm_pos": (0.000, -0.449, 1.402),
        "width": 0.178,
        "height": 0.100,
        "depth": 0.016,
        "face_curve_r": 0.41,
        "lip_color": (0.45, 0.72, 0.52),
        "cavity_color": (0.018, 0.050, 0.025),
        "tongue_color": (0.28, 0.88, 0.46),
    },
}


def _curve_mesh_to_face(obj: bpy.types.Object, radius: float = 0.42) -> None:
    """Bend a mouth mesh gently backward along +Y as |X| increases so it hugs the cylindrical face."""
    me = obj.data
    for v in me.vertices:
        bend_y = (v.co.x * v.co.x) / (2.0 * radius)
        v.co.y += bend_y
    me.update()


def _mouth_contour_xz(theta: float, hw: float, hh: float) -> Tuple[float, float]:
    """Expressive Pixar D-shaped cartoon mouth outline: subtly smiling flat-ish upper lip + round jaw."""
    ct = math.cos(theta)
    st = math.sin(theta)
    x = ct * hw
    if st >= 0.0:
        # Upper lip: slightly flatter with cute upward smile corners
        z = (st ** 0.78) * hh * 0.72 + 0.16 * hh * (ct * ct)
    else:
        # Lower lip: full rounded expressive open-jaw curve
        z = -((-st) ** 0.88) * hh * 1.05 + 0.16 * hh * (ct * ct)
    return (x, z)


def _build_mouth_lip_rim(name: str, hw: float, hh: float, tube_r: float, face_curve_r: float) -> bpy.types.Object:
    """Build a clean outer lip border ring strictly OUTSIDE the D-shaped mouth opening (zero center crossover!)."""
    n_major = 36
    n_minor = 10
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()

    ring_verts = []
    # Trace outer D-contour in XZ plane (front is -Y)
    pts = []
    for i in range(n_major):
        ang = i * math.tau / n_major
        x, z = _mouth_contour_xz(ang, hw * 1.04, hh * 1.06)
        pts.append(Vector((x, 0.0, z)))

    for i in range(n_major):
        p = pts[i]
        p_prev = pts[(i - 1) % n_major]
        p_next = pts[(i + 1) % n_major]
        tan = (p_next - p_prev).normalized()
        # Outward normal in XZ plane (pointing away from center)
        out_n = Vector((tan.z, 0.0, -tan.x)).normalized()
        if out_n.dot(p) < 0.0:
            out_n = -out_n
        fwd_n = Vector((0.0, -1.0, 0.0))
        ring = []
        for k in range(n_minor):
            ka = k * math.tau / n_minor
            off = out_n * (math.cos(ka) * tube_r) + fwd_n * (math.sin(ka) * tube_r * 0.78)
            ring.append(bm.verts.new(p + off))
        ring_verts.append(ring)

    for i in range(n_major):
        r0 = ring_verts[i]
        r1 = ring_verts[(i + 1) % n_major]
        for k in range(n_minor):
            kn = (k + 1) % n_minor
            bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()

    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    _curve_mesh_to_face(obj, radius=face_curve_r)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def _build_mouth_cavity_disc(name: str, hw: float, hh: float, y_depth: float, face_curve_r: float) -> bpy.types.Object:
    """Build a smooth recessed dark D-shaped mouth cavity interior strictly inside the lip rim."""
    n_seg = 36
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()

    outer = []
    inner = []
    for i in range(n_seg):
        ang = i * math.tau / n_seg
        x, z = _mouth_contour_xz(ang, hw * 1.01, hh * 1.02)
        outer.append(bm.verts.new((x, 0.002, z)))
        x2, z2 = _mouth_contour_xz(ang, hw * 0.65, hh * 0.65)
        inner.append(bm.verts.new((x2, y_depth * 0.75, z2)))

    center = bm.verts.new((0.0, y_depth, 0.0))
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((outer[i], outer[j], inner[j], inner[i]))
        bm.faces.new((inner[i], inner[j], center))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()

    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    _curve_mesh_to_face(obj, radius=face_curve_r)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def attach_lipsync_mouth(
    armature: bpy.types.Object,
    head_bone_name: str = "head",
    profile: str = "asep",
    name_prefix: Optional[str] = None,
) -> Dict[str, bpy.types.Object]:
    """
    Build and attach a clean stylized 3D cartoon mouth (curved D-shaped outer lip rim, deep dark
    recessed inner cavity, upper cartoon teeth strip, cute inner pink tongue) parented directly
    to `head_bone_name`.

    Local axis convention of returned `ctrl` object:
      - `ctrl.scale.z` = VERTICAL MOUTH OPENING (`0.12` closed -> `1.15` wide open!)
      - `ctrl.scale.x` = horizontal vowel width modulation
      - Anchor sits flush on the exact measured front-face mouth line below the nose.

    Returns dict: {"anchor": anchor_empty, "ctrl": mouth_ctrl, "rim": ..., "cavity": ..., "tongue": ..., "teeth": ...}
    """
    if armature is None or armature.type != "ARMATURE":
        raise ValueError("attach_lipsync_mouth requires a valid Armature object.")

    bone = armature.data.bones.get(head_bone_name)
    if bone is None:
        for b in armature.data.bones:
            if b.name.lower() == head_bone_name.lower():
                bone = b
                head_bone_name = b.name
                break
    if bone is None:
        raise ValueError(f"Bone {head_bone_name!r} not found in armature {armature.name!r}")

    prof_key = profile.lower()
    if prof_key not in MOUTH_FACE_PROFILES:
        prof_key = "asep"
    cfg = MOUTH_FACE_PROFILES[prof_key]
    pfx = name_prefix or f"Mouth_{prof_key.capitalize()}"

    # Exact bone-tail local position for Armature-space `arm_pos`
    arm_pos = Vector(cfg["arm_pos"])
    tail_mat = bone.matrix_local.copy()
    tail_mat.translation = bone.tail_local.copy()
    local_pos = tail_mat.inverted() @ arm_pos

    # Local rotation so MouthAnchor's +Z = Armature +Z (UP), +X = Armature +X (CharLeft), -Y = Front!
    bone_rot_inv = bone.matrix_local.to_3x3().inverted()
    anchor_rot = bone_rot_inv.to_euler("XYZ")

    anchor = bpy.data.objects.new(f"{pfx}_Anchor", None)
    bpy.context.scene.collection.objects.link(anchor)
    anchor.parent = armature
    anchor.parent_type = "BONE"
    anchor.parent_bone = head_bone_name
    anchor.location = local_pos
    anchor.rotation_euler = anchor_rot

    ctrl = bpy.data.objects.new(f"{pfx}_Ctrl", None)
    bpy.context.scene.collection.objects.link(ctrl)
    ctrl.parent = anchor
    ctrl.location = (0.0, 0.0, 0.0)
    ctrl.scale = (1.0, 1.0, 0.12)

    hw = float(cfg["width"]) * 0.5
    hh = float(cfg["height"]) * 0.5
    d = float(cfg["depth"])
    cr = float(cfg["face_curve_r"])

    mat_lip = _mat_principled(f"Mat_{pfx}_Lip", cfg["lip_color"], roughness=0.58, specular=0.25)
    mat_cav = _mat_principled(f"Mat_{pfx}_Cavity", cfg["cavity_color"], roughness=0.95, specular=0.02)
    mat_tng = _mat_principled(f"Mat_{pfx}_Tongue", cfg["tongue_color"], roughness=0.36, specular=0.45, coat=0.18)
    mat_tth = _mat_principled(f"Mat_{pfx}_Teeth", (0.97, 0.96, 0.93), roughness=0.28, specular=0.5)

    # 1. Sleek outer lip rim wrapping strictly OUTSIDE the D-shaped opening (ZERO center bar!)
    rim = _build_mouth_lip_rim(f"{pfx}_LipRim", hw=hw, hh=hh, tube_r=0.0095, face_curve_r=cr)
    rim.data.materials.append(mat_lip)
    rim.parent = ctrl

    # 2. Recessed dark D-shaped mouth cavity (shallow backing so face skin NEVER clips through!)
    cav = _build_mouth_cavity_disc(f"{pfx}_Cavity", hw=hw, hh=hh, y_depth=0.0055, face_curve_r=cr)
    cav.data.materials.append(mat_cav)
    cav.parent = ctrl

    # 3. Cute rounded coral-pink tongue nestled cleanly INSIDE the lower inner cavity
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1.0, location=(0.0, 0.0, 0.0))
    tng = bpy.context.active_object
    tng.name = f"{pfx}_Tongue"
    tng.scale = (hw * 0.56, 0.0032, hh * 0.36)
    bpy.ops.object.transform_apply(scale=True)
    for v in tng.data.vertices:
        v.co.z -= hh * 0.50
        v.co.y += 0.0020
    _curve_mesh_to_face(tng, radius=cr)
    for p in tng.data.polygons:
        p.use_smooth = True
    tng.data.materials.append(mat_tng)
    tng.parent = ctrl

    # 4. Clean smooth ivory upper cartoon teeth bar tucked neatly INSIDE the upper lip edge
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1.0, location=(0.0, 0.0, 0.0))
    tth = bpy.context.active_object
    tth.name = f"{pfx}_Teeth"
    tth.scale = (hw * 0.72, 0.0028, hh * 0.22)
    bpy.ops.object.transform_apply(scale=True)
    for v in tth.data.vertices:
        v.co.z += hh * 0.48
        v.co.y += 0.0016
    _curve_mesh_to_face(tth, radius=cr)
    for p in tth.data.polygons:
        p.use_smooth = True
    tth.data.materials.append(mat_tth)
    tth.parent = ctrl

    return {
        "anchor": anchor,
        "ctrl": ctrl,
        "rim": rim,
        "cavity": cav,
        "tongue": tng,
        "teeth": tth,
        "local_pos": tuple(round(c, 5) for c in local_pos),
        "arm_pos": cfg["arm_pos"],
    }


def set_mouth_open(mouth_ctrl: bpy.types.Object, loudness: float) -> float:
    """
    Drive 3D mouth vertical opening (`scale.z`) smoothly from normalized RMS loudness [0..1]:
      loudness=0.0 -> scale.z = 0.12 (sleek closed smile line)
      loudness=1.0 -> scale.z = 1.15 (expressive wide-open talking cartoon mouth)
    Also applies subtle squash-and-stretch width modulation on `scale.x`.
    """
    v = _clamp01(float(loudness))
    # Smooth ease for lively consonant/vowel articulation
    sz = 0.12 + (1.15 - 0.12) * (v ** 0.85)
    sx = 1.05 - 0.12 * v
    mouth_ctrl.scale = (sx, 1.0, sz)
    return sz


def load_lipsync_csv(csv_path: str | Path) -> Dict[int, Dict[str, float]]:
    """
    Flexible loader for `lipsync_v3.csv`.
    Supports both:
      - Wide format: `frame,asep,dedi,alien` (or `asep_rms`, `dedi_rms`, `alien_rms`)
      - Long/speaker format: `frame,speaker,rms` (or `mouth_open` / `open` / `level`)
    Returns `{frame_int: {"asep": float, "dedi": float, "alien": float}}` with values in [0, 1].
    """
    p = Path(csv_path)
    if not p.is_file():
        return {}
    out: Dict[int, Dict[str, float]] = {}
    with p.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if not row:
                continue
            fr_raw = row.get("frame") or row.get("Frame") or row.get("f")
            if fr_raw is None:
                continue
            fr = int(float(fr_raw))
            entry = out.setdefault(fr, {"asep": 0.0, "dedi": 0.0, "alien": 0.0})
            if "speaker" in row or "Speaker" in row:
                spk = (row.get("speaker") or row.get("Speaker") or "").strip().lower()
                val_raw = (
                    row.get("mouth_open")
                    or row.get("rms")
                    or row.get("open")
                    or row.get("level")
                    or "0.0"
                )
                val = _clamp01(float(val_raw))
                for k in ("asep", "dedi", "alien"):
                    if k in spk:
                        entry[k] = max(entry[k], val)
            else:
                for k in ("asep", "dedi", "alien"):
                    for col in (k, f"{k}_rms", f"{k}_open", f"{k}_mouth"):
                        if col in row and row[col] not in (None, ""):
                            entry[k] = max(entry[k], _clamp01(float(row[col])))
    return out


# =============================================================================
# 4. REAL SCULPTED 3D INDONESIAN SANDAL JEPIT SWALLOW
# =============================================================================

def _make_swallow_blue_footbed_mat(name: str = "Mat_SwallowFootbed") -> bpy.types.Material:
    """Rich authentic Indonesian Swallow royal-blue footbed with fine embossed diamond EVA grip!"""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.012, 0.20, 0.86, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.56
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.36

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    mp.inputs["Scale"].default_value = (64.0, 64.0, 1.0)
    chk = nt.nodes.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 2.0
    chk.inputs["Color1"].default_value = (0.010, 0.18, 0.82, 1.0)
    chk.inputs["Color2"].default_value = (0.025, 0.30, 0.94, 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.003

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], chk.inputs["Vector"])
    nt.links.new(chk.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(chk.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _sole_contour_points(num_pts: int = 48) -> List[Tuple[float, float]]:
    """
    Authentic right-foot Indonesian Sandal Jepit Swallow silhouette (length ~0.42m along Y, width ~0.18m along X):
      - Wide rounded comfortable toe box (+Y) with gentle big-toe asymmetry on -X (medial side)
      - Subtle ergonomic arch/waist indent around Y = -0.02
      - Broad rounded heel (-Y) using superellipse rounding (never pointy!)
    """
    pts: List[Tuple[float, float]] = []
    half_len = 0.21
    for i in range(num_pts):
        ang = i * math.tau / num_pts
        # Superellipse rounding (power 0.82) gives an authentic wide rounded toe AND wide rounded heel!
        ca_raw = math.cos(ang)
        sa_raw = math.sin(ang)
        ca = math.copysign(abs(ca_raw) ** 0.84, ca_raw)
        sa = math.copysign(abs(sa_raw) ** 0.88, sa_raw)
        y = sa * half_len

        t_toe = 0.5 * (sa + 1.0)  # 0 at heel, 1 at toe
        half_w = 0.072 + 0.026 * (t_toe ** 0.72)
        arch = 0.011 * math.exp(-(((sa + 0.14) / 0.32) ** 2))
        if ca < 0.0:
            x = ca * (half_w - arch + 0.008 * max(0.0, sa))
        else:
            x = ca * (half_w + 0.004 * math.exp(-(((sa - 0.22) / 0.45) ** 2)))
        if sa > 0.45:
            y += -0.010 * ca * ((sa - 0.45) / 0.55)
        pts.append((x, y))
    return pts


def _sole_rocker_z(y: float) -> float:
    """Subtle realistic EVA flip-flop upward curve at the front toe & slight heel kick."""
    toe_lift = 0.016 * (max(0.0, (y - 0.07) / 0.14) ** 2.1)
    heel_lift = 0.005 * (max(0.0, (-y - 0.10) / 0.11) ** 2.0)
    return toe_lift + heel_lift


def _build_sole_layer(
    name: str,
    contour: Sequence[Tuple[float, float]],
    z0: float,
    z1: float,
    xy_scale: float = 1.0,
    bevel_w: float = 0.003,
) -> bpy.types.Object:
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()

    bot_verts = []
    top_verts = []
    for x, y in contour:
        sx, sy = x * xy_scale, y * xy_scale
        rz = _sole_rocker_z(sy)
        bot_verts.append(bm.verts.new((sx, sy, z0 + rz)))
        top_verts.append(bm.verts.new((sx, sy, z1 + rz)))

    n = len(contour)
    # Side quads
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot_verts[i], bot_verts[j], top_verts[j], top_verts[i]))

    # Top and bottom caps (fan around center vertex for clean rocker curvature!)
    c_bot = bm.verts.new((0.0, 0.0, z0 + _sole_rocker_z(0.0)))
    c_top = bm.verts.new((0.0, 0.0, z1 + _sole_rocker_z(0.0)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((c_bot, bot_verts[j], bot_verts[i]))
        bm.faces.new((c_top, top_verts[i], top_verts[j]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()

    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)

    if bevel_w > 0.0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_w
        bev.segments = 2
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(35.0)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier="Bevel")

    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def _build_swept_tube(
    name: str,
    points: Sequence[Vector],
    rx: float = 0.0115,
    rz: float = 0.0052,
    seg_ring: int = 12,
) -> bpy.types.Object:
    """Build a smooth sculpted flat-oval rubber sandal strap tube swept along a 3D spline."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    n_pts = len(points)
    up_hint = Vector((0.0, 0.0, 1.0))

    for idx, p in enumerate(points):
        if idx == 0:
            tan = (points[1] - points[0]).normalized()
        elif idx == n_pts - 1:
            tan = (points[-1] - points[-2]).normalized()
        else:
            tan = (points[idx + 1] - points[idx - 1]).normalized()

        # Construct stable ribbon frame (normal approximately upward, binormal sideways)
        side = tan.cross(up_hint)
        if side.length < 1e-4:
            side = Vector((1.0, 0.0, 0.0))
        else:
            side.normalize()
        up = side.cross(tan).normalized()

        # Taper width subtly wider at V-apex and slightly thicker at anchor sockets
        u = idx / max(1, n_pts - 1)
        w_scale = 1.0 + 0.22 * math.sin(u * math.pi)
        ring = []
        for k in range(seg_ring):
            ang = k * math.tau / seg_ring
            offset = side * (math.cos(ang) * rx * w_scale) + up * (math.sin(ang) * rz)
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(seg_ring):
            kn = (k + 1) % seg_ring
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))

    # End caps
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()

    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def _cubic_bezier(p0: Vector, p1: Vector, p2: Vector, p3: Vector, steps: int = 20) -> List[Vector]:
    pts = []
    for i in range(steps + 1):
        t = i / float(steps)
        mt = 1.0 - t
        p = (mt ** 3) * p0 + 3.0 * (mt ** 2) * t * p1 + 3.0 * mt * (t ** 2) * p2 + (t ** 3) * p3
        pts.append(p)
    return pts


def build_sandal_jepit_3d(
    name: str = "Prop_SandalJepit",
    scale: float = 1.0,
) -> bpy.types.Object:
    """
    Build a genuine, unmistakable sculpted 3D Indonesian **Sandal Jepit Swallow**:
      - Curved anatomical white EVA foam sole (with crisp blue mid-trim!)
      - Bright Swallow cerulean-blue diamond-textured footbed top + white oval heel emblem
      - Sculpted 3D blue rubber V-strap arching over the top from the toe post to side sockets!

    Origin is centered at the sole middle (`length ≈ 0.42m * scale`), ready to attach to
    Asep's hand or spin dramatically into the Black Hole!
    """
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)

    mat_white_eva = _mat_principled(f"{name}_WhiteEVA", (0.96, 0.97, 0.99), roughness=0.58, specular=0.35)
    mat_blue_footbed = _make_swallow_blue_footbed_mat(f"{name}_BlueFootbed")
    mat_blue_strap = _mat_principled(f"{name}_BlueStrap", (0.006, 0.15, 0.78), roughness=0.32, specular=0.55, coat=0.25)
    mat_badge_white = _mat_principled(f"{name}_BadgeWhite", (0.98, 0.98, 1.0), roughness=0.38, specular=0.45)

    contour = _sole_contour_points(num_pts=52)

    # 1. White EVA foam main sole (thick classic Swallow white base!)
    sole_white = _build_sole_layer(f"{name}_SoleWhite", contour, z0=0.000, z1=0.025, xy_scale=1.0, bevel_w=0.0035)
    sole_white.data.materials.append(mat_white_eva)
    sole_white.parent = root

    # 2. Iconic bright Swallow-blue top footbed layer (slightly inset by 1.5% for crisp white rim reveal!)
    sole_blue = _build_sole_layer(f"{name}_FootbedBlue", contour, z0=0.023, z1=0.032, xy_scale=0.985, bevel_w=0.0020)
    sole_blue.data.materials.append(mat_blue_footbed)
    sole_blue.parent = root

    # 3. Classic white oval Swallow heel emblem stamp conformed cleanly ABOVE the rocker curve (ZERO clipping!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.0, depth=0.0026, location=(0.0, 0.0, 0.0))
    badge = bpy.context.active_object
    badge.name = f"{name}_HeelBadge"
    badge.scale = (0.036, 0.021, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    for v in badge.data.vertices:
        v.co.y += -0.106
        v.co.z += 0.0348 + _sole_rocker_z(v.co.y)
    badge.data.materials.append(mat_badge_white)
    badge.parent = root

    # Inner royal-blue oval accent inside the Swallow heel badge!
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.0, depth=0.0014, location=(0.0, 0.0, 0.0))
    badge_in = bpy.context.active_object
    badge_in.name = f"{name}_HeelBadgeInner"
    badge_in.scale = (0.023, 0.0115, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    for v in badge_in.data.vertices:
        v.co.y += -0.106
        v.co.z += 0.0358 + _sole_rocker_z(v.co.y)
    badge_in.data.materials.append(mat_blue_strap)
    badge_in.parent = root

    # 4. Sculpted 3D Blue Rubber V-Strap (Toe Post + Left Arch + Right Arch + Raised V-Bridge!)
    toe_anchor = Vector((-0.018, 0.112, 0.026 + _sole_rocker_z(0.112)))
    v_apex = Vector((-0.012, 0.092, 0.088))

    # Vertical toe post (between big toe and second toe)
    post_pts = _cubic_bezier(
        toe_anchor,
        toe_anchor + Vector((0.0, -0.004, 0.025)),
        v_apex + Vector((0.0, 0.006, -0.022)),
        v_apex,
        steps=10,
    )
    toe_post = _build_swept_tube(f"{name}_ToePost", post_pts, rx=0.0085, rz=0.0085, seg_ring=12)
    toe_post.data.materials.append(mat_blue_strap)
    toe_post.parent = root

    # Raised sculpted rubber V-knot cap at apex
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=v_apex)
    knot = bpy.context.active_object
    knot.name = f"{name}_StrapApex"
    knot.scale = (0.016, 0.016, 0.009)
    bpy.ops.object.transform_apply(scale=True)
    for p in knot.data.polygons:
        p.use_smooth = True
    knot.data.materials.append(mat_blue_strap)
    knot.parent = root

    # Medial (left / -X) arching rubber strap
    med_end = Vector((-0.072, -0.036, 0.024 + _sole_rocker_z(-0.036)))
    med_pts = _cubic_bezier(
        v_apex,
        Vector((-0.056, 0.074, 0.106)),
        Vector((-0.078, 0.018, 0.082)),
        med_end,
        steps=20,
    )
    strap_l = _build_swept_tube(f"{name}_StrapMedial", med_pts, rx=0.0125, rz=0.0052, seg_ring=12)
    strap_l.data.materials.append(mat_blue_strap)
    strap_l.parent = root

    # Lateral (right / +X) arching rubber strap
    lat_end = Vector((0.074, -0.044, 0.024 + _sole_rocker_z(-0.044)))
    lat_pts = _cubic_bezier(
        v_apex,
        Vector((0.046, 0.070, 0.106)),
        Vector((0.080, 0.012, 0.080)),
        lat_end,
        steps=20,
    )
    strap_r = _build_swept_tube(f"{name}_StrapLateral", lat_pts, rx=0.0125, rz=0.0052, seg_ring=12)
    strap_r.data.materials.append(mat_blue_strap)
    strap_r.parent = root

    # Cute white rubber strap-socket studs where the V-strap plugs into the sole
    for si, sp in enumerate((toe_anchor, med_end, lat_end)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.010, depth=0.008, location=(sp.x, sp.y, sp.z + 0.006))
        plug = bpy.context.active_object
        plug.name = f"{name}_Plug_{si}"
        plug.data.materials.append(mat_blue_strap)
        plug.parent = root

    root.scale = (scale, scale, scale)
    return root


# =============================================================================
# 5. REAL SCULPTED 3D ANIMATED EYELIDS ON ASEP (BONE-PARENTED TO `head`)
# =============================================================================

# Exact probed Protagonist_B_Head black-eye ellipsoid centers & radii in Armature rest space:
#   Island 20 (CharLeft  +X): X=[+0.1384, +0.2384], Y=[-0.4450, -0.3596], Z=[1.5432, 1.6696]
#   Island 21 (CharRight -X): X=[-0.2384, -0.1384], Y=[-0.4450, -0.3596], Z=[1.5432, 1.6696]
#   Rotation pivot placed at Y=-0.3880 (just behind eye center) so a circular-in-YZ hood
#   (r_yz=0.0705) smoothly encloses the entire pill-shaped black eye at EVERY rotation angle!
ASEP_EYE_SPECS: Dict[str, Dict[str, object]] = {
    "L": {
        "center": (0.1884, -0.3880, 1.6064),
        "eye_radii": (0.0500, 0.0427, 0.0632),
        "lid_rx": 0.0620,
        "lid_ryz": 0.0735,
        "side_sign": 1.0,   # +X is outer corner of left eye
    },
    "R": {
        "center": (-0.1884, -0.3880, 1.6064),
        "eye_radii": (0.0500, 0.0427, 0.0632),
        "lid_rx": 0.0620,
        "lid_ryz": 0.0735,
        "side_sign": -1.0,  # -X is outer corner of right eye
    },
}


def _make_asep_eyelid_skin_mat(name: str = "Mat_Asep_EyelidSkin") -> bpy.types.Material:
    """Warm peach Pixar skin material matching Protagonist_B_Head with soft Subsurface Weight=0.25."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    # Warm peach linear RGB matched to Protagonist_B face texture under AgX with SSS=0.25
    bsdf.inputs["Base Color"].default_value = (0.935, 0.505, 0.308, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.50
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.48
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.25
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.008
    if "Subsurface Radius" in bsdf.inputs:
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.42, 0.24)
    return mat


def _eyelid_hood_pt(
    phi: float,
    theta: float,
    rx: float,
    ryz: float,
    scale_r: float = 1.0,
) -> Tuple[float, float, float]:
    """
    True Pixar rotational-hood eyelid surface (axis along X, circular in Y-Z plane!):
      - `theta` in [0, pi]: angle around local X from front equator (-Y, Z=0) UP over top (+Z) to back (+Y).
      - `phi` in [-pi/2, +pi/2]: azimuth across eye width (-X to +X).
    Because `theta = 0` is a FULL-WIDTH equatorial curve (Z = 0 across the entire eye width!),
    rotating the hood around local X gives a razor-straight Pixar half-lidded horizontal edge
    with ZERO polar cutout artifacts and ZERO black-eye bleed at ANY openness angle!
    """
    cp = max(0.0, math.cos(phi))
    sp = math.sin(phi)
    ct = math.cos(theta)
    st = math.sin(theta)
    # Fullness along width so the cylindrical/rounded hood cleanly clears the pill-eye's side corners
    r_radial = ryz * scale_r * (cp ** 0.42)
    return (
        rx * scale_r * sp,
        -r_radial * ct,
        r_radial * st,
    )


def _build_eyelid_shell_mesh(
    name: str,
    rx: float,
    ryz: float,
    theta_min_deg: float = 0.0,
    theta_max_deg: float = 172.0,
    phi_max_deg: float = 86.0,
    thickness: float = 0.0055,
    n_u: int = 26,
    n_v: int = 24,
) -> bpy.types.Object:
    """
    Build a smooth, solid-walled rotational Pixar upper-eyelid hood centered on (0, 0, 0),
    spanning from the full-width front horizontal rim (`theta=0`) over the top (`+90`) to back (`+172`).
    """
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()

    t0 = math.radians(theta_min_deg)
    t1 = math.radians(theta_max_deg)
    p0 = -math.radians(phi_max_deg)
    p1 = math.radians(phi_max_deg)

    outer_grid = []
    inner_grid = []
    in_scale = max(0.75, 1.0 - thickness / max(rx, ryz))

    for iv in range(n_v + 1):
        v = iv / float(n_v)
        theta = t0 + v * (t1 - t0)
        row_out = []
        row_in = []
        for iu in range(n_u + 1):
            u = iu / float(n_u)
            phi = p0 + u * (p1 - p0)
            row_out.append(bm.verts.new(_eyelid_hood_pt(phi, theta, rx, ryz, 1.0)))
            row_in.append(bm.verts.new(_eyelid_hood_pt(phi, theta, rx, ryz, in_scale)))
        outer_grid.append(row_out)
        inner_grid.append(row_in)

    # Outer & inner surfaces
    for iv in range(n_v):
        for iu in range(n_u):
            bm.faces.new((
                outer_grid[iv][iu],
                outer_grid[iv][iu + 1],
                outer_grid[iv + 1][iu + 1],
                outer_grid[iv + 1][iu],
            ))
            bm.faces.new((
                inner_grid[iv][iu],
                inner_grid[iv + 1][iu],
                inner_grid[iv + 1][iu + 1],
                inner_grid[iv][iu + 1],
            ))

    # Stitch all 4 perimeter edges so the eyelid rim has clean plump Pixar thickness
    for iu in range(n_u):
        # Bottom eyelid edge (iv=0)
        bm.faces.new((outer_grid[0][iu], inner_grid[0][iu], inner_grid[0][iu + 1], outer_grid[0][iu + 1]))
        # Top edge (iv=n_v)
        bm.faces.new((outer_grid[n_v][iu], outer_grid[n_v][iu + 1], inner_grid[n_v][iu + 1], inner_grid[n_v][iu]))
    for iv in range(n_v):
        # Left edge (iu=0)
        bm.faces.new((outer_grid[iv][0], outer_grid[iv + 1][0], inner_grid[iv + 1][0], inner_grid[iv][0]))
        # Right edge (iu=n_u)
        bm.faces.new((outer_grid[iv][n_u], inner_grid[iv][n_u], inner_grid[iv + 1][n_u], outer_grid[iv + 1][n_u]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()

    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def _build_curved_lash_tube(
    name: str,
    points: Sequence[Vector],
    r_mid: float = 0.0056,
    r_tip: float = 0.0026,
    seg_ring: int = 10,
) -> bpy.types.Object:
    """Build a smooth tapered 3D curved cartoon eyelash tube along a 3D arc."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n_pts = len(points)
    rings = []
    fwd_hint = Vector((0.0, -1.0, 0.0))

    for idx, p in enumerate(points):
        if idx == 0:
            tan = (points[1] - points[0]).normalized()
        elif idx == n_pts - 1:
            tan = (points[-1] - points[-2]).normalized()
        else:
            tan = (points[idx + 1] - points[idx - 1]).normalized()

        up = tan.cross(fwd_hint)
        if up.length < 1e-4:
            up = Vector((0.0, 0.0, 1.0))
        else:
            up.normalize()
        fwd = up.cross(tan).normalized()

        u = idx / max(1, n_pts - 1)
        taper = math.sin(u * math.pi) ** 0.55
        rad = r_tip + (r_mid - r_tip) * taper
        ring = []
        for k in range(seg_ring):
            ang = k * math.tau / seg_ring
            off = up * (math.cos(ang) * rad) + fwd * (math.sin(ang) * rad * 0.72)
            ring.append(bm.verts.new(p + off))
        rings.append(ring)

    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(seg_ring):
            kn = (k + 1) % seg_ring
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()

    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def attach_eyelids(
    armature: bpy.types.Object,
    head_bone_name: str = "head",
    name_prefix: str = "Asep",
) -> Dict[str, object]:
    """
    Build and attach two sculpted 3D animated peach-skin eyelids (`Eyelid_L`, `Eyelid_R`,
    Principled BSDF with Subsurface Weight=0.25) + cute curved dark sleeping eyelash arcs
    (`SleepLash_L`, `SleepLash_R`, curving gently downward in a peaceful sleeping smile!) +
    crisp half-lidded upper lash rims (`EyelidRim_L`, `EyelidRim_R`), parented directly to
    Asep's `head` bone at the exact probed Protagonist_B black-eye centers.

    Drive smoothly via `set_eyelids(eyelids_dict, left_open, right_open)` with values in [0..1]:
      - 0.0 = 100% peacefully asleep closed (covering entire black eye with cute curved lash arc)
      - 0.5 = cool half-lidded sassy glare
      - 1.0 = fully open (cleanly exposing the entire glossy black eye!)

    Returns dict with keys:
      "L": {"pivot", "lid", "rim", "sleep_lash", "arm_center"},
      "R": {"pivot", "lid", "rim", "sleep_lash", "arm_center"},
      "Eyelid_L": lid_l, "Eyelid_R": lid_r, "head_bone": head_bone_name.
    """
    if armature is None or armature.type != "ARMATURE":
        raise ValueError("attach_eyelids requires a valid Armature object.")

    bone = armature.data.bones.get(head_bone_name)
    if bone is None:
        for b in armature.data.bones:
            if b.name.lower() == head_bone_name.lower():
                bone = b
                head_bone_name = b.name
                break
    if bone is None:
        raise ValueError(f"Bone {head_bone_name!r} not found in armature {armature.name!r}")

    tail_mat = bone.matrix_local.copy()
    tail_mat.translation = bone.tail_local.copy()
    tail_inv = tail_mat.inverted()
    anchor_rot = bone.matrix_local.to_3x3().inverted().to_euler("XYZ")

    mat_skin = _make_asep_eyelid_skin_mat(f"Mat_{name_prefix}_EyelidSkin")
    mat_lash = _mat_principled(f"Mat_{name_prefix}_Eyelash", (0.015, 0.012, 0.018), roughness=0.38, specular=0.35)

    result: Dict[str, object] = {"head_bone": head_bone_name, "armature": armature}

    for side in ("L", "R"):
        spec = ASEP_EYE_SPECS[side]
        arm_c = Vector(spec["center"])
        rx = float(spec["lid_rx"])
        ryz = float(spec["lid_ryz"])
        side_sign = float(spec["side_sign"])

        # Pivot empty sits at exact rotational pivot in head-bone local coordinates
        pivot = bpy.data.objects.new(f"Eyelid_{side}_Pivot", None)
        bpy.context.scene.collection.objects.link(pivot)
        pivot.parent = armature
        pivot.parent_type = "BONE"
        pivot.parent_bone = head_bone_name
        pivot.location = tail_inv @ arm_c
        pivot.rotation_euler = anchor_rot

        # 1. Smooth thick-walled peach skin rotational-hood eyelid shell (rotates cleanly around local X)
        lid_name = f"Eyelid_{side}"
        lid = _build_eyelid_shell_mesh(
            lid_name,
            rx=rx,
            ryz=ryz,
            theta_min_deg=0.0,
            theta_max_deg=172.0,
            phi_max_deg=86.0,
            thickness=0.0055,
        )
        lid.data.materials.append(mat_skin)
        lid.parent = pivot

        # 2. Crisp FULL-WIDTH dark upper-eyelid lash rim along the equatorial edge (`theta = 0 deg`)!
        rim_pts: List[Vector] = []
        n_rim = 24
        for i in range(n_rim + 1):
            u = (i / float(n_rim)) * 2.0 - 1.0  # -1..+1
            phi = u * math.radians(74.0)
            px, py, pz = _eyelid_hood_pt(phi, math.radians(1.0), rx + 0.0018, ryz + 0.0022, 1.0)
            rim_pts.append(Vector((px, py, pz)))
        rim = _build_curved_lash_tube(f"EyelidRim_{side}", rim_pts, r_mid=0.0046, r_tip=0.0022, seg_ring=10)
        rim.data.materials.append(mat_lash)
        rim.parent = lid

        # 3. Cute dark curved closed-eye sleeping eyelash arc curving gently downward in a peaceful smile!
        sleep_pts: List[Vector] = []
        n_sl = 24
        for i in range(n_sl + 1):
            u = (i / float(n_sl)) * 2.0 - 1.0  # -1 (inner/left) .. +1 (outer/right)
            phi = u * math.radians(64.0)
            # Gentle downward sleeping-smile arc (`⌣`) across front of closed lid + cute outer flick!
            outer_u = max(0.0, u * side_sign)
            theta = math.radians(-18.0 + 16.0 * (u * u) + 5.5 * (outer_u ** 3))
            px, py, pz = _eyelid_hood_pt(phi, theta, rx + 0.0022, ryz + 0.0030, 1.0)
            sleep_pts.append(Vector((px, py, pz)))
        sleep_lash = _build_curved_lash_tube(f"SleepLash_{side}", sleep_pts, r_mid=0.0064, r_tip=0.0032, seg_ring=10)
        sleep_lash.data.materials.append(mat_lash)
        sleep_lash.parent = pivot

        result[side] = {
            "pivot": pivot,
            "lid": lid,
            "rim": rim,
            "sleep_lash": sleep_lash,
            "arm_center": tuple(round(c, 5) for c in arm_c),
        }
        result[lid_name] = lid

    # Initialize peacefully asleep (0.0, 0.0) by default? No, initialize open (1.0, 1.0) or closed?
    # Let's initialize peacefully asleep closed (0.0, 0.0) ready for immediate inspection,
    # and callers can immediately call `set_eyelids(eyelids, left_open, right_open)`!
    set_eyelids(result, 0.0, 0.0)
    return result


def set_eyelids(
    eyelids_dict: Dict[str, object],
    left_open: float,
    right_open: float,
) -> Tuple[float, float]:
    """
    Smoothly animate Asep's 3D left (`+X`) and right (`-X`) eyelids independently:
      - `0.0`: 100% peacefully asleep closed (covers entire black eye + cute curved sleeping smile lash!)
      - `0.5`: cool half-lidded sassy glare (upper lid cuts horizontally across upper ~45% of black eye!)
      - `0.65`: cool climax half-lidded glare (covers upper ~28% of black eye!)
      - `1.0`: fully open (eyelid cleanly retracted & hidden so 100% of glossy black eye is clear!)

    Returns clamped `(left_open, right_open)`.
    """
    lo = _clamp01(float(left_open))
    ro = _clamp01(float(right_open))

    for side, v in (("L", lo), ("R", ro)):
        entry = eyelids_dict.get(side)
        if not isinstance(entry, dict):
            continue
        lid: bpy.types.Object = entry["lid"]
        rim: bpy.types.Object = entry["rim"]
        sleep_lash: bpy.types.Object = entry["sleep_lash"]

        # 1. Closed-eye sleeping smile lash: full at v=0.0, smoothly shrinks & hides by v=0.18
        if v <= 0.18:
            sl_s = 1.0 - _smoothstep(0.03, 0.18, v)
            sleep_lash.hide_viewport = False
            sleep_lash.hide_render = False
            sleep_lash.scale = (1.0, 1.0, max(0.02, sl_s))
        else:
            sleep_lash.hide_viewport = True
            sleep_lash.hide_render = True
            sleep_lash.scale = (0.01, 0.01, 0.01)

        # 2. Rotating equatorial-hood upper eyelid shell:
        #    Positive local X rotation rotates front equator (-Y) DOWNWARD (-Z) to close the eye;
        #    Negative local X rotation rotates front equator (-Y) UPWARD (+Z) to open the eye!
        #      v = 0.00 -> +84 deg (front rim at -84 deg, hood spans [-84, +88] -> 100% closed!)
        #      v = 0.50 ->  -6 deg (full-width horizontal rim + lash line across upper eye -> cool half-lid!)
        #      v = 0.65 -> -24 deg (climax cool glare covering upper ~28% of eye!)
        #      v = 1.00 -> -86 deg (retracted cleanly under eyebrow + hidden -> 100% clear black eye!)
        if v >= 0.98:
            lid.rotation_euler = (math.radians(-86.0), 0.0, 0.0)
            lid.scale = (0.90, 0.80, 0.90)
            lid.hide_viewport = True
            lid.hide_render = True
            rim.hide_viewport = True
            rim.hide_render = True
        else:
            if v <= 0.5:
                ang_deg = 84.0 - 90.0 * (v / 0.5)
            else:
                u = (v - 0.5) / 0.5
                ang_deg = -6.0 - 80.0 * (u ** 1.05)
            lid.rotation_euler = (math.radians(ang_deg), 0.0, 0.0)
            tuck = 1.0 - 0.14 * _smoothstep(0.80, 0.98, v)
            lid.scale = (1.0, tuck, tuck)
            lid.hide_viewport = False
            lid.hide_render = False
            # Show crisp full-width dark upper-lid lash rim during half-lidded / opening states (v >= 0.12)
            show_rim = v >= 0.12
            rim.hide_viewport = not show_rim
            rim.hide_render = not show_rim

    return (lo, ro)


# =============================================================================
# 6. COMEDY ENDING PROP — SCULPTED 3D WHITE SURRENDER FLAG
# =============================================================================

def _make_white_flag_cloth_mat(name: str = "Mat_WhiteFlag_Cloth") -> bpy.types.Material:
    """Crisp warm cotton white surrender flag material with subtle SSS, cloth sheen & micro-weave."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.96, 0.955, 0.935, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.22
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.02
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.45
    if "Sheen Roughness" in bsdf.inputs:
        bsdf.inputs["Sheen Roughness"].default_value = 0.55

    # Fine woven cotton micro-bump
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (45.0, 45.0, 1.0)
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "BANDS"
    wv.inputs["Scale"].default_value = 8.0
    wv.inputs["Distortion"].default_value = 1.4
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.002

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    nt.links.new(wv.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_flag_wood_mat(name: str = "Mat_WhiteFlag_Wood") -> bpy.types.Material:
    """Warm natural wooden stick material with subtle procedural grain."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.44, 0.25, 0.11, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.54

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (8.0, 8.0, 1.8)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 6.5
    ns.inputs["Detail"].default_value = 5.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.34, 0.18, 0.075, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.56, 0.34, 0.16, 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.003

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ns.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_white_flag_3d(
    name: str = "Prop_WhiteFlag",
    scale: float = 1.0,
) -> bpy.types.Object:
    """
    Build a crisp comedy-ending sculpted 3D **White Surrender Flag**:
      - Smooth wooden stick dowel (`length = 1.15m`, origin at bottom hand-grip `Z=0.0`)
      - Rounded wooden finial cap + twin flag-tie grommet rings
      - Sculpted wavy white cotton cloth (`0.72m × 0.48m`) with graceful sinusoidal flutter folds,
        solidified cloth thickness, soft backlit SSS (`0.22`), and woven fabric sheen (`0.45`).

    Ready to parent to Alien Commander's hand (`hand.r` / `handslot.r`) or wave frantically over the parapet!
    """
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)

    mat_wood = _make_flag_wood_mat(f"{name}_WoodMat")
    mat_cloth = _make_white_flag_cloth_mat(f"{name}_ClothMat")
    mat_brass = _mat_principled(f"{name}_BrassMat", (0.82, 0.64, 0.24), roughness=0.30, metallic=0.82)

    # 1. Sculpted wooden dowel stick (grip base at Z=0.0, top at Z=1.15)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.017, depth=1.15, location=(0.0, 0.0, 0.575))
    stick = bpy.context.active_object
    stick.name = f"{name}_Stick"
    for p in stick.data.polygons:
        p.use_smooth = True
    stick.data.materials.append(mat_wood)
    stick.parent = root

    # 2. Cute rounded finial knob atop the wooden stick
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.028, location=(0.0, 0.0, 1.162))
    finial = bpy.context.active_object
    finial.name = f"{name}_Finial"
    for p in finial.data.polygons:
        p.use_smooth = True
    finial.data.materials.append(mat_brass)
    finial.parent = root

    # 3. Twin flag-tie cord/brass rings securing the cloth to the stick
    for ri, rz in enumerate((1.075, 0.645)):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.022,
            minor_radius=0.006,
            major_segments=18,
            minor_segments=8,
            location=(0.006, 0.0, rz),
        )
        ring = bpy.context.active_object
        ring.name = f"{name}_Ring_{ri}"
        for p in ring.data.polygons:
            p.use_smooth = True
        ring.data.materials.append(mat_brass)
        ring.parent = root

    # 4. Sculpted wavy cotton cloth white surrender flag (`width = 0.72m` along +X, `height = 0.48m` along Z)
    nx, nz = 28, 18
    flag_w = 0.72
    flag_h = 0.48
    z_bot = 0.625

    me = bpy.data.meshes.new(f"{name}_ClothMesh")
    bm = bmesh.new()
    grid = []
    for iz in range(nz + 1):
        v = iz / float(nz)  # 0 (bottom) .. 1 (top)
        row = []
        for ix in range(nx + 1):
            u = ix / float(nx)  # 0 (attached to stick) .. 1 (fluttering free edge)
            # Attach cleanly along right edge of stick (`x = 0.015`)
            x = 0.015 + u * flag_w
            # Graceful sinusoidal wind-wave billow + diagonal cloth ripple!
            amp = 0.062 * (u ** 0.85)
            wave1 = math.sin(u * 2.45 * math.pi - v * 0.85)
            wave2 = 0.30 * math.sin(u * 4.8 * math.pi + v * 1.9)
            y = amp * (wave1 + wave2)
            # Subtle gravity droop & lively fluttering trailing corner
            droop = -0.055 * (u ** 1.65) + 0.016 * (u ** 1.2) * math.cos(u * 2.45 * math.pi - v * 0.85)
            # Gentle cloth waist pinch near the pole ties
            v_centered = v - 0.5
            taper_h = 1.0 - 0.05 * (u ** 1.4)
            z = z_bot + flag_h * (0.5 + v_centered * taper_h) + droop
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)

    for iz in range(nz):
        for ix in range(nx):
            bm.faces.new((
                grid[iz][ix],
                grid[iz][ix + 1],
                grid[iz + 1][ix + 1],
                grid[iz + 1][ix],
            ))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()

    cloth = bpy.data.objects.new(f"{name}_Cloth", me)
    bpy.context.scene.collection.objects.link(cloth)
    sol = cloth.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.0055
    sol.offset = 0.0
    bpy.context.view_layer.objects.active = cloth
    bpy.ops.object.modifier_apply(modifier="Solidify")
    for p in cloth.data.polygons:
        p.use_smooth = True
    cloth.data.materials.append(mat_cloth)
    cloth.parent = root

    root.scale = (scale, scale, scale)
    return root
