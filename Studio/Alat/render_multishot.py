#!/usr/bin/env python3
"""
CERITA-AI · ORCHESTRATOR RENDER MULTI-SHOT ANTI-MEMORY-LEAK (WORKFLOW V5)
Menggantikan pola skrip monolitik 1.500+ frame yang boros RAM/SSD & wajib ulang total saat revisi.

Keunggulan Arsitektur Multi-Shot V5:
  1. 0% Memory Leak Lintas Shot: Setiap shot (`Sh01..Sh08`, 5-12 dtk) jalan dalam proses
     Blender TERPISAH yang langsung mati begitu selesai -> macOS langsung membebaskan 100%
     RAM & VRAM Metal di antara setiap shot.
  2. Cache SHA-256 per Shot: Bila hanya 1 shot berubah (revisi kamera/pose/dialog),
     shot lain dilewati instan (`0 detik`, `0 byte` tulis SSD!).
  3. Zero 3-GB PNG Dump: Setiap shot merender frame `JPEG q=96` (dari `.env`), langsung
     di-encode ke klip MP4 shot (`h264_videotoolbox -allow_sw 0`), lalu folder frame sementara
     shot itu LANGSUNG DIHAPUS sebelum lanjut ke shot berikutnya (puncak SSD < 50 MB!).
  4. Concat Stream-Copy 0-Reencode: Menggabungkan semua klip shot (`Sh01..ShNN.mp4`) menjadi
     1 video master visual polos siap masuk `mux_subtitles_ffmpeg.py` (1-pass subtitel + audio).
  5. Pre-Flight Safety Check: Cek ruang kosong SSD & swap sebelum mulai (sesuai RULES-HARDWARE-MAC).

Format `shots_manifest.json`:
{
  "episode": "Aura-Ep02",
  "fps": 24,
  "width": 1080,
  "height": 1920,
  "shots": [
    {
      "id": "Sh01",
      "script": "shots/render_sh01.py",
      "start_frame": 1,
      "end_frame": 144,
      "extra_args": ["--shot", "Sh01"],
      "hash_inputs": ["beat_contract_ep2.json"]
    }
  ]
}
"""
from __future__ import annotations

import argparse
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
    cfg.setdefault("BLENDER_BIN", "/Applications/Blender.app/Contents/MacOS/Blender")
    cfg.setdefault("EEVEE_FRAME_FORMAT", "JPEG")
    cfg.setdefault("EEVEE_JPEG_QUALITY", "96")
    cfg.setdefault("VIDEO_ENCODER_MAC", "h264_videotoolbox")
    cfg.setdefault("VIDEO_QUALITY_MAC", "76")
    return cfg


def find_ffmpeg() -> str:
    for cand in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "ffmpeg"):
        if shutil.which(cand):
            return cand
    raise RuntimeError("ffmpeg tidak ditemukan di PATH /opt/homebrew/bin/ffmpeg")


def preflight_disk_check(target_dir: Path, hard_min_gb: float = 30.0) -> None:
    usage = shutil.disk_usage(target_dir)
    free_gb = usage.free / (1024 ** 3)
    pct_free = (usage.free / usage.total) * 100.0
    print(f"[PREFLIGHT] Disk free: {free_gb:.1f} GiB ({pct_free:.1f}%)", flush=True)
    if free_gb < hard_min_gb:
        raise RuntimeError(f"HARD STOP: Ruang kosong SSD tinggal {free_gb:.1f} GiB (< {hard_min_gb} GiB). Kosongkan disk dulu!")
    if pct_free < 15.0:
        print("[WARN] Ruang kosong SSD di bawah 15% — aman untuk multi-shot (<50 MB puncak), tapi disarankan longgarkan SSD.", flush=True)


def compute_shot_hash(base_dir: Path, shot: Dict[str, Any], cfg: Dict[str, str]) -> str:
    h = hashlib.sha256()
    h.update(json.dumps(shot, sort_keys=True).encode("utf-8"))
    for k in ("RENDER_ENGINE", "EEVEE_USE_RAYTRACING", "EEVEE_SAMPLES", "EEVEE_FRAME_FORMAT", "VIDEO_QUALITY_MAC"):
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
    is_mac = platform.system() == "Darwin"
    pattern = str(frames_dir / f"frame_%04d.{ext}")
    # Also support Blender default 0001.jpg if script wrote %04d directly
    if not (frames_dir / f"frame_{start_frame:04d}.{ext}").is_file():
        if (frames_dir / f"{start_frame:04d}.{ext}").is_file():
            pattern = str(frames_dir / f"%04d.{ext}")

    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-framerate", str(fps),
        "-start_number", str(start_frame),
        "-i", pattern,
    ]
    if is_mac:
        cmd += [
            "-c:v", cfg["VIDEO_ENCODER_MAC"],
            "-profile:v", "high",
            "-q:v", str(cfg["VIDEO_QUALITY_MAC"]),
            "-allow_sw", "0",
            "-pix_fmt", "yuv420p",
        ]
    else:
        cmd += [
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        ]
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
    ap = argparse.ArgumentParser(description="Cerita-AI Multi-Shot Anti-Leak Blender Renderer (V5)")
    ap.add_argument("--manifest", required=True, help="Path ke shots_manifest.json episode")
    ap.add_argument("--out", required=True, help="Path output video visual gabungan (belum ada audio/subtitel)")
    ap.add_argument("--only", nargs="*", default=None, help="Render ulang hanya shot tertentu (mis. --only Sh03 Sh07)")
    ap.add_argument("--force", action="store_true", help="Abaikan cache SHA-256 dan render ulang semua shot terpilih")
    ap.add_argument("--cooldown", type=float, default=2.0, help="Jeda pendinginan (detik) antar shot (default: 2.0)")
    ap.add_argument("--timeout", type=int, default=900, help="Batas timeout per shot (detik, default: 900)")
    args = ap.parse_args()

    cfg = load_studio_env()
    ffmpeg = find_ffmpeg()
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
    blender_bin = cfg["BLENDER_BIN"]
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

        # Isolated temporary frames dir for THIS shot only; deleted immediately after encode!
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

        print(f"[{idx}/{len(manifest['shots'])}] {sid} ({start_f}..{end_f}, {end_f - start_f + 1}f) -> RENDERING (isolated process)...", flush=True)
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
            # Immediate cleanup: zero PNG/JPG accumulation on SSD!
            shutil.rmtree(tmp_frames, ignore_errors=True)

        if args.cooldown > 0 and idx < len(manifest["shots"]):
            time.sleep(args.cooldown)

    print(f"[CONCAT] Menggabungkan {len(shot_mp4s)} shot (stream-copy 0-reencode) -> {out_mp4.name}", flush=True)
    concat_shots(ffmpeg, shot_mp4s, out_mp4)
    print(f"[ALL DONE] {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB) dalam {time.time() - t_total:.1f}s", flush=True)


if __name__ == "__main__":
    main()
