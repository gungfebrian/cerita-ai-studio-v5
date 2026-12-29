#!/usr/bin/env python3
"""
CERITA-AI · ORCHESTRATOR RENDER MULTI-SHOT ANTI-MEMORY-LEAK (WORKFLOW V5 — NVIDIA + MAC)
Mendukung penuh:
  - Windows / Linux + NVIDIA RTX (`h264_nvenc` hardware encoder + Blender 5.3 EEVEE/OptiX)
  - macOS Apple Silicon (`h264_videotoolbox` + Blender 5.3 Metal)

Keunggulan Arsitektur Multi-Shot V5:
  1. 0% Memory Leak Lintas Shot: Setiap shot (`Sh01..Sh08`) jalan dalam proses Blender TERPISAH
     yang langsung keluar begitu selesai -> OS membebaskan 100% RAM & VRAM GPU.
  2. Cache SHA-256 per Shot: Revisi 1 adegan hanya merender ulang shot itu (~1-2 menit di RTX!),
     shot lain dilewati instan (`0 detik`).
  3. Zero 3-GB PNG Dump: Render frame `JPEG q=96`, langsung di-encode jadi klip MP4 shot,
     lalu folder frame sementara LANGSUNG DIHAPUS (puncak SSD < 50 MB!).
  4. Concat Stream-Copy 0-Reencode: Menggabungkan semua klip shot tanpa encode ulang.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

STUDIO_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = STUDIO_ROOT / ".env"


def load_studio_env() -> Dict[str, str]:
    cfg: Dict[str, str] = {}
    if ENV_FILE.is_file():
        for raw in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            cfg[k.strip()] = v.strip().strip('"').strip("'")
    cfg.setdefault("EEVEE_FRAME_FORMAT", "JPEG")
    cfg.setdefault("EEVEE_JPEG_QUALITY", "96")
    cfg.setdefault("VIDEO_ENCODER", "h264_videotoolbox" if platform.system() == "Darwin" else "h264_nvenc")
    cfg.setdefault("VIDEO_QUALITY_MAC", "76")
    cfg.setdefault("VIDEO_NVENC_PRESET", "p5")
    cfg.setdefault("VIDEO_NVENC_CQ", "18")
    return cfg


def find_blender(cfg: Dict[str, str]) -> str:
    explicit = cfg.get("BLENDER_BIN", "").strip()
    if explicit and Path(explicit).is_file():
        return explicit
    found = shutil.which("blender")
    if found:
        return found
    sys_name = platform.system()
    if sys_name == "Darwin":
        mac_bin = "/Applications/Blender.app/Contents/MacOS/Blender"
        if Path(mac_bin).is_file():
            return mac_bin
    elif sys_name == "Windows":
        cands = sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender*\blender.exe"), reverse=True)
        if cands:
            return cands[0]
    raise RuntimeError("Blender tidak ditemukan! Pasang Blender 5.3+ atau isi BLENDER_BIN di .env")


def find_ffmpeg() -> str:
    for cand in ("ffmpeg", "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", r"C:\ffmpeg\bin\ffmpeg.exe"):
        hit = shutil.which(cand) or (cand if Path(cand).is_file() else None)
        if hit:
            return hit
    raise RuntimeError("ffmpeg tidak ditemukan di PATH!")


def ffmpeg_has_encoder(ffmpeg: str, enc: str) -> bool:
    try:
        out = subprocess.check_output([ffmpeg, "-hide_banner", "-encoders"], text=True, stderr=subprocess.DEVNULL)
        return enc in out
    except Exception:
        return False


def preflight_disk_check(target_dir: Path, hard_min_gb: float = 20.0) -> None:
    usage = shutil.disk_usage(target_dir)
    free_gb = usage.free / (1024 ** 3)
    pct_free = (usage.free / usage.total) * 100.0
    print(f"[PREFLIGHT] Disk free: {free_gb:.1f} GiB ({pct_free:.1f}%)", flush=True)
    if free_gb < hard_min_gb:
        raise RuntimeError(f"HARD STOP: Ruang kosong disk tinggal {free_gb:.1f} GiB (< {hard_min_gb} GiB).")


def compute_shot_hash(base_dir: Path, shot: Dict[str, Any], cfg: Dict[str, str]) -> str:
    h = hashlib.sha256()
    h.update(json.dumps(shot, sort_keys=True).encode("utf-8"))
    for k in ("RENDER_ENGINE", "CYCLES_DEVICE", "CYCLES_SAMPLES", "EEVEE_USE_RAYTRACING", "EEVEE_SAMPLES", "EEVEE_FRAME_FORMAT", "VIDEO_ENCODER"):
        h.update(f"{k}={cfg.get(k, '')}\n".encode("utf-8"))
    paths = [base_dir / shot["script"]]
    for rel in shot.get("hash_inputs", []):
        paths.append(base_dir / rel)
    for p in paths:
        if p.is_file():
            h.update(str(p.name).encode("utf-8"))
            h.update(p.read_bytes())
    return h.hexdigest()[:16]


def encode_shot_frames(
    ffmpeg: str,
    frames_dir: Path,
    out_mp4: Path,
    fps: int,
    ext: str,
    start_frame: int,
    cfg: Dict[str, str],
) -> None:
    pattern = str(frames_dir / f"frame_%04d.{ext}")
    if not (frames_dir / f"frame_{start_frame:04d}.{ext}").is_file():
        if (frames_dir / f"{start_frame:04d}.{ext}").is_file():
            pattern = str(frames_dir / f"%04d.{ext}")

    enc = cfg["VIDEO_ENCODER"].strip()
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-framerate", str(fps),
        "-start_number", str(start_frame),
        "-i", pattern,
    ]
    if enc == "h264_nvenc" and ffmpeg_has_encoder(ffmpeg, "h264_nvenc"):
        cmd += [
            "-c:v", "h264_nvenc",
            "-preset", cfg.get("VIDEO_NVENC_PRESET", "p5"),
            "-rc", "vbr", "-cq", str(cfg.get("VIDEO_NVENC_CQ", "18")), "-b:v", "0",
            "-profile:v", "high", "-pix_fmt", "yuv420p",
        ]
    elif enc == "h264_videotoolbox" and platform.system() == "Darwin":
        cmd += [
            "-c:v", "h264_videotoolbox",
            "-profile:v", "high",
            "-q:v", str(cfg.get("VIDEO_QUALITY_MAC", "76")),
            "-allow_sw", "0", "-pix_fmt", "yuv420p",
        ]
    else:
        cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p"]

    cmd += ["-movflags", "+faststart", "-map_metadata", "-1", str(out_mp4)]
    subprocess.check_call(cmd)


def concat_shots(ffmpeg: str, shot_mp4s: List[Path], out_mp4: Path) -> None:
    list_file = out_mp4.parent / "_concat_shots.txt"
    lines = [f"file '{p.resolve().as_posix()}'" for p in shot_mp4s]
    list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        cmd = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(list_file),
            "-c", "copy", "-movflags", "+faststart", "-map_metadata", "-1",
            str(out_mp4),
        ]
        subprocess.check_call(cmd)
    finally:
        list_file.unlink(missing_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Cerita-AI Multi-Shot Anti-Leak Blender Renderer (V5 · NVIDIA + Mac)")
    ap.add_argument("--manifest", required=True, help="Path ke shots_manifest.json episode")
    ap.add_argument("--out", required=True, help="Path output video visual gabungan")
    ap.add_argument("--only", nargs="*", default=None, help="Render ulang hanya shot tertentu (mis. --only Sh03)")
    ap.add_argument("--force", action="store_true", help="Abaikan cache SHA-256")
    ap.add_argument("--cooldown", type=float, default=1.5, help="Jeda pendinginan (detik) antar shot")
    ap.add_argument("--timeout", type=int, default=900, help="Batas timeout per shot (detik)")
    args = ap.parse_args()

    cfg = load_studio_env()
    ffmpeg = find_ffmpeg()
    blender_bin = find_blender(cfg)
    manifest_path = Path(args.manifest).resolve()
    base_dir = manifest_path.parent
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    out_mp4 = Path(args.out).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    preflight_disk_check(out_mp4.parent)

    cache_dir = out_mp4.parent / "_shots_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_index_path = cache_dir / "cache_index.json"
    cache_index: Dict[str, str] = (
        json.loads(cache_index_path.read_text(encoding="utf-8")) if cache_index_path.is_file() else {}
    )

    fps = int(manifest.get("fps", 24))
    ext = "jpg" if cfg["EEVEE_FRAME_FORMAT"].upper() == "JPEG" else "png"
    only_set = set(args.only) if args.only else None

    shot_mp4s: List[Path] = []
    t_total = time.time()

    for idx, shot in enumerate(manifest["shots"], 1):
        sid = shot["id"]
        shot_mp4 = cache_dir / f"{sid}.mp4"
        shot_hash = compute_shot_hash(base_dir, shot, cfg)
        shot_mp4s.append(shot_mp4)

        if only_set is not None and sid not in only_set:
            if not shot_mp4.is_file():
                raise FileNotFoundError(f"Shot {sid} dilewati oleh --only tetapi belum pernah dirender ({shot_mp4})")
            print(f"[{idx}/{len(manifest['shots'])}] {sid} -> KEEP (skipped by --only)", flush=True)
            continue

        if not args.force and shot_mp4.is_file() and cache_index.get(sid) == shot_hash:
            print(f"[{idx}/{len(manifest['shots'])}] {sid} -> CACHE HIT ({shot_hash}) — 0s render!", flush=True)
            continue

        tmp_frames = cache_dir / f"_tmp_{sid}_frames"
        shutil.rmtree(tmp_frames, ignore_errors=True)
        tmp_frames.mkdir(parents=True, exist_ok=True)

        script_path = (base_dir / shot["script"]).resolve()
        start_f = int(shot["start_frame"])
        end_f = int(shot["end_frame"])

        cmd = [
            blender_bin, "--background", "--factory-startup",
            "--python", str(script_path), "--",
            "--frames-dir", str(tmp_frames),
            "--start-frame", str(start_f),
            "--end-frame", str(end_f),
        ] + [str(x) for x in shot.get("extra_args", [])]

        print(f"[{idx}/{len(manifest['shots'])}] {sid} ({start_f}..{end_f}, {end_f - start_f + 1}f) -> RENDERING...", flush=True)
        t0 = time.time()
        try:
            subprocess.check_call(cmd, timeout=args.timeout)
            encode_shot_frames(ffmpeg, tmp_frames, shot_mp4, fps, ext, start_f, cfg)
            cache_index[sid] = shot_hash
            cache_index_path.write_text(json.dumps(cache_index, indent=2) + "\n", encoding="utf-8")
            dt = time.time() - t0
            n_frames = max(1, end_f - start_f + 1)
            print(f"  [DONE] {sid}: {dt:.1f}s ({dt / n_frames:.2f}s/f) -> {shot_mp4.name} ({shot_mp4.stat().st_size / 1e6:.2f} MB)", flush=True)
        finally:
            shutil.rmtree(tmp_frames, ignore_errors=True)

        if args.cooldown > 0 and idx < len(manifest["shots"]):
            time.sleep(args.cooldown)

    print(f"[CONCAT] Menggabungkan {len(shot_mp4s)} shot -> {out_mp4.name}", flush=True)
    concat_shots(ffmpeg, shot_mp4s, out_mp4)
    print(f"[ALL DONE] {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB) dalam {time.time() - t_total:.1f}s", flush=True)


if __name__ == "__main__":
    main()
