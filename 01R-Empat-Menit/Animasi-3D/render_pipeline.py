#!/usr/bin/env python3
"""
Guarded, zero-leak, SHA-256 cached 3D animation build & render pipeline
for 01R-Empat-Menit (Empat Menit — Versi Romantis).

Strict compliance with RULES-ANIMASI-3D.md:
- Build once (cached by SHA-256 of Engine/*.swift).
- Serialize heavy render jobs (strictly 1 GPU/encode job at a time).
- Wrap every render in Astra's work/guard/render_guard.py (RSS <= 2048 MiB, disk >= 15 GiB).
- Stream raw BGRA via UNIX pipe straight to ffmpeg (ZERO intermediate PNG dumps!).
- Skip already-verified episodes using SHA-256 manifest cache (ZERO redundant compute!).
- Clean metadata (-map_metadata -1) and auto-clean temporary files (ZERO data leak!).
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ANIM_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ANIM_ROOT.parent
CERITA_ROOT = PROJECT_ROOT.parent
NEW_CHAT_ROOT = CERITA_ROOT.parent
GUARD_SCRIPT = NEW_CHAT_ROOT / "work" / "guard" / "render_guard.py"
ENGINE_DIR = ANIM_ROOT / "Engine"
BUILD_DIR = ANIM_ROOT / ".build"
BINARY = BUILD_DIR / "EmpatMenit3D"
OUTPUT_DIR = ANIM_ROOT / "Output"
KEYFRAME_DIR = OUTPUT_DIR / "Preview-Keyframes"
MANIFEST_PATH = ANIM_ROOT / "manifest.json"
GUARD_LOG = ANIM_ROOT / "guard-history.jsonl"
AUDIT_PATH = OUTPUT_DIR / "render-audit.json"

EPISODES = {
    1: ("E01-Rekor-3D.mp4", 54),
    2: ("E02-Pulpen-3D.mp4", 56),
    3: ("E03-Yang-Mulai-Duluan-3D.mp4", 66),
}

SWIFT_FILES = [
    "TypesAndConfig.swift",
    "TexturesAndUI.swift",
    "CharacterRig.swift",
    "PropsAndSets.swift",
    "Episode01.swift",
    "Episode02.swift",
    "Episode03.swift",
    "Main.swift",
]

ENV = os.environ.copy()
ENV["PATH"] = f"/opt/homebrew/bin:/usr/local/bin:{ENV.get('PATH', '')}"


def sha256_files(paths: list[Path]) -> str:
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(p.name.encode("utf-8"))
        if p.is_file():
            with p.open("rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    h.update(chunk)
    return h.hexdigest()


def load_manifest() -> dict:
    if MANIFEST_PATH.is_file():
        try:
            return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_manifest(m: dict) -> None:
    MANIFEST_PATH.write_text(json.dumps(m, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def ensure_built(manifest: dict, force: bool = False) -> str:
    sources = [ENGINE_DIR / f for f in SWIFT_FILES]
    missing = [str(p) for p in sources if not p.is_file()]
    if missing:
        raise SystemExit(f"Missing Swift engine files: {missing}")
    engine_hash = sha256_files(sources)
    if not force and BINARY.is_file() and manifest.get("engine_hash") == engine_hash:
        print(f"[CACHE HIT] Engine binary up-to-date ({engine_hash[:12]}), skipping compile.")
        return engine_hash

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[BUILD] Compiling {len(sources)} Swift Metal modules -> {BINARY.name} ...")
    cmd = [
        "swiftc",
        "-swift-version", "5",
        "-O",
        "-framework", "Metal",
        "-framework", "SceneKit",
        "-framework", "CoreGraphics",
        "-framework", "CoreText",
        "-framework", "AppKit",
        "-framework", "ImageIO",
        "-framework", "UniformTypeIdentifiers",
        *[str(p) for p in sources],
        "-o", str(BINARY),
    ]
    t0 = time.monotonic()
    r = subprocess.run(cmd, env=ENV, capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr, file=sys.stderr)
        raise SystemExit(f"Swift compile failed (exit {r.returncode})")
    print(f"[BUILD OK] Compiled in {time.monotonic() - t0:.2f}s ({BINARY.stat().st_size / 1024:.1f} KiB)")
    manifest["engine_hash"] = engine_hash
    save_manifest(manifest)
    return engine_hash


def episode_input_hash(ep: int, engine_hash: str, width: int, fps: int, subtitles: bool, with_audio: bool) -> str:
    h = hashlib.sha256()
    h.update(f"{engine_hash}|ep={ep}|w={width}|fps={fps}|sub={subtitles}|aud={with_audio}".encode("utf-8"))
    deps = [
        PROJECT_ROOT / f"E{ep:02d}" / "ID.srt",
        PROJECT_ROOT / "Visual" / "Foto-Sari-Amplop.png",
        PROJECT_ROOT / "Visual" / "Foto-Piket-Lama.png",
        PROJECT_ROOT / "Audio" / "Voice" / f"E{ep:02d}_lipsync.csv",
        CERITA_ROOT / "Studio" / "Alat" / "Wajah" / "canonical_face_model.obj",
    ]
    if with_audio:
        deps.append(PROJECT_ROOT / "Audio" / "Mix" / f"E{ep:02d}_master.wav")
    h.update(sha256_files(deps).encode("utf-8"))
    return h.hexdigest()


def run_keyframes(episodes: list[int], width: int) -> None:
    KEYFRAME_DIR.mkdir(parents=True, exist_ok=True)
    for ep in episodes:
        print(f"[KEYFRAMES] Rendering Episode {ep:02d} keyframes at {width}x{width*16//9} ...")
        cmd = [
            "python3", str(GUARD_SCRIPT),
            "--out-dir", str(KEYFRAME_DIR),
            "--log", str(GUARD_LOG),
            "--rss-mib", "2048",
            "--min-free-gib", "15",
            "--timeout", "120",
            "--interval", "0.25",
            "--",
            str(BINARY),
            "--project-root", str(PROJECT_ROOT),
            "--episode", str(ep),
            "--width", str(width),
            "--mode", "keyframes",
            "--out-dir", str(KEYFRAME_DIR),
        ]
        r = subprocess.run(cmd, env=ENV)
        if r.returncode != 0:
            raise SystemExit(f"Keyframes failed for E{ep:02d} (exit {r.returncode})")

        # Build 3x2 contact sheet using ffmpeg tile filter (fast, zero python deps)
        pngs = sorted(KEYFRAME_DIR.glob(f"E{ep:02d}_*.png"))
        if len(pngs) == 6:
            sheet = KEYFRAME_DIR / f"Contact-E{ep:02d}.jpg"
            inputs = []
            for p in pngs:
                inputs += ["-i", str(p)]
            fc = (
                "[0:v][1:v][2:v]hstack=inputs=3[top];"
                "[3:v][4:v][5:v]hstack=inputs=3[bot];"
                "[top][bot]vstack=inputs=2,scale=1080:-2[out]"
            )
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inputs,
                 "-filter_complex", fc, "-map", "[out]", "-q:v", "3", str(sheet)],
                env=ENV, check=True, timeout=30
            )
            print(f"[CONTACT SHEET] Saved {sheet}")


def verify_mp4(path: Path, expected_w: int, expected_h: int, expected_frames: int, expect_audio: bool = False) -> dict:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-count_frames",
            "-show_entries", "stream=codec_type,codec_name,width,height,nb_read_frames,r_frame_rate,sample_rate,channels:format=duration,size",
            "-of", "json", str(path),
        ],
        env=ENV, text=True, timeout=45,
    )
    data = json.loads(out)
    streams = data.get("streams", [])
    v_streams = [s for s in streams if s.get("codec_type") == "video"]
    a_streams = [s for s in streams if s.get("codec_type") == "audio"]
    if len(v_streams) != 1:
        raise SystemExit(f"Unexpected video streams in {path}: {streams}")
    if expect_audio and len(a_streams) != 1:
        raise SystemExit(f"Expected 1 audio stream in {path}, got {len(a_streams)}")
    if not expect_audio and len(a_streams) != 0:
        raise SystemExit(f"Expected silent MP4 for {path}, got {len(a_streams)} audio streams")
    st = v_streams[0]
    w, h, n = int(st["width"]), int(st["height"]), int(st["nb_read_frames"])
    if (w, h, n) != (expected_w, expected_h, expected_frames):
        raise SystemExit(
            f"Verification mismatch for {path}: got {w}x{h} {n} frames, expected {expected_w}x{expected_h} {expected_frames}"
        )
    res = {
        "file": path.name,
        "width": w,
        "height": h,
        "frames": n,
        "codec": st.get("codec_name"),
        "duration_s": round(float(data["format"]["duration"]), 3),
        "size_mib": round(int(data["format"]["size"]) / 1048576.0, 3),
        "has_audio": bool(a_streams),
    }
    if a_streams:
        ast = a_streams[0]
        res["audio_codec"] = ast.get("codec_name")
        res["audio_sample_rate"] = int(ast.get("sample_rate", 0))
        res["audio_channels"] = int(ast.get("channels", 0))
    return res


def render_episode(ep: int, engine_hash: str, width: int, fps: int, subtitles: bool, with_audio: bool, manifest: dict, force: bool) -> dict:
    filename, dur_s = EPISODES[ep]
    out_mp4 = OUTPUT_DIR / filename
    expected_h = width * 16 // 9
    expected_frames = dur_s * fps
    audio_wav = PROJECT_ROOT / "Audio" / "Mix" / f"E{ep:02d}_master.wav"
    use_audio = with_audio and audio_wav.is_file()
    in_hash = episode_input_hash(ep, engine_hash, width, fps, subtitles, use_audio)
    cache_key = f"ep{ep}"

    if not force and out_mp4.is_file() and manifest.get(cache_key, {}).get("hash") == in_hash:
        print(f"[CACHE HIT] {filename} unchanged ({in_hash[:12]}), verifying existing MP4...")
        vinfo = verify_mp4(out_mp4, width, expected_h, expected_frames, expect_audio=use_audio)
        rec = dict(manifest[cache_key])
        rec["verified"] = vinfo
        rec["cached"] = True
        return rec

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    aud_label = f" + audio ({audio_wav.name})" if use_audio else " (silent)"
    print(f"[RENDER] Episode {ep:02d} -> {filename} ({width}x{expected_h} @ {fps}fps, {expected_frames} frames{aud_label}) under render_guard.py ...")

    # Single-pass Metal GPU -> ffmpeg pipe (+ single-pass AAC mux when master WAV exists!)
    with tempfile.TemporaryDirectory(prefix=f".ep{ep:02d}-", dir=ANIM_ROOT) as tmpdir:
        tmp_mp4 = Path(tmpdir) / filename
        telemetry_log = Path(tmpdir) / "telemetry.log"
        sub_flag = "" if subtitles else "--no-subtitles"
        audio_input = f"-i \"{audio_wav}\" " if use_audio else ""
        audio_map = "-map 0:v:0 -map 1:a:0 -c:a aac -b:a 192k -ar 48000 -ac 2 -shortest " if use_audio else "-an "

        pipe_script = (
            f"set -euo pipefail; "
            f"\"{BINARY}\" --project-root \"{PROJECT_ROOT}\" --episode {ep} --width {width} --fps {fps} --mode stream {sub_flag} 2>\"{telemetry_log}\" "
            f"| ffmpeg -hide_banner -loglevel error -y "
            f"-f rawvideo -pixel_format bgra -s {width}x{expected_h} -framerate {fps} -threads 1 -i pipe:0 "
            f"{audio_input}"
            f"{audio_map}"
            f"-map_metadata -1 "
            f"-vf \"scale=out_color_matrix=bt709:out_range=tv,format=yuv420p\" "
            f"-color_primaries bt709 -color_trc bt709 -colorspace bt709 "
            f"-c:v libx264 -threads 2 -preset fast -x264-params rc-lookahead=8 -crf 17 -movflags +faststart "
            f"\"{tmp_mp4}\""
        )

        guard_cmd = [
            "python3", str(GUARD_SCRIPT),
            "--out-dir", str(OUTPUT_DIR),
            "--log", str(GUARD_LOG),
            "--rss-mib", "2048",
            "--min-free-gib", "15",
            "--timeout", "300",
            "--interval", "0.5",
            "--grace", "2",
            "--",
            "/bin/zsh", "-c", pipe_script,
        ]
        r = subprocess.run(guard_cmd, env=ENV, capture_output=True, text=True)
        guard_summary = {}
        for line in reversed(r.stderr.strip().splitlines()):
            if line.startswith("{"):
                try:
                    guard_summary = json.loads(line)
                    break
                except Exception:
                    pass
        tel_text = telemetry_log.read_text(encoding="utf-8", errors="replace") if telemetry_log.is_file() else ""
        if r.returncode != 0:
            print(tel_text, file=sys.stderr)
            print(r.stderr, file=sys.stderr)
            raise SystemExit(f"Guarded render failed for E{ep:02d} (exit {r.returncode})")

        # Parse leak audit line from Metal renderer telemetry
        leak_metrics = {}
        m = re.search(
            r"STREAM_DONE ep=\d+ frames=(\d+) elapsed=([\d.]+)s fps=([\d.]+) warmup_rss_mib=([\d.\-]+) end_rss_mib=([\d.\-]+) drift_mib=([+\-\d.]+) peak_mib=([\d.]+)",
            tel_text,
        )
        if m:
            leak_metrics = {
                "frames": int(m.group(1)),
                "render_elapsed_s": float(m.group(2)),
                "render_fps": float(m.group(3)),
                "warmup_rss_mib": float(m.group(4)),
                "end_rss_mib": float(m.group(5)),
                "rss_drift_mib": float(m.group(6)),
                "renderer_peak_mib": float(m.group(7)),
            }

        vinfo = verify_mp4(tmp_mp4, width, expected_h, expected_frames, expect_audio=use_audio)
        # Atomic replace into final output path
        os.replace(tmp_mp4, out_mp4)
        print(
            f"[OK] {filename}: {vinfo['frames']} frames, {vinfo['size_mib']} MiB, audio={vinfo['has_audio']}, "
            f"group_peak_rss={guard_summary.get('group_peak_mib')} MiB, "
            f"renderer_drift={leak_metrics.get('rss_drift_mib')} MiB, "
            f"elapsed={guard_summary.get('elapsed_s')}s"
        )
        rec = {
            "hash": in_hash,
            "verified": vinfo,
            "guard": guard_summary,
            "leak_audit": leak_metrics,
            "cached": False,
        }
        manifest[cache_key] = rec
        save_manifest(manifest)
        return rec


def concat_trilogy(width: int, fps: int, expect_audio: bool = False) -> dict:
    trilogy = OUTPUT_DIR / "01R-Empat-Menit-Trilogi-3D.mp4"
    expected_h = width * 16 // 9
    expected_frames = sum(dur * fps for _, dur in EPISODES.values())
    with tempfile.TemporaryDirectory(prefix=".concat-", dir=ANIM_ROOT) as tmpdir:
        lst = Path(tmpdir) / "list.txt"
        lines = [f"file '{(OUTPUT_DIR / fn).resolve()}'" for fn, _ in EPISODES.values()]
        lst.write_text("\n".join(lines) + "\n", encoding="utf-8")
        tmp_out = Path(tmpdir) / trilogy.name
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "concat", "-safe", "0", "-i", str(lst),
                "-c", "copy", "-map_metadata", "-1", "-movflags", "+faststart",
                str(tmp_out),
            ],
            env=ENV, check=True, timeout=60,
        )
        vinfo = verify_mp4(tmp_out, width, expected_h, expected_frames, expect_audio=expect_audio)
        os.replace(tmp_out, trilogy)
        print(f"[TRILOGY OK] {trilogy.name}: {vinfo['duration_s']}s ({vinfo['frames']} frames, audio={vinfo['has_audio']}), {vinfo['size_mib']} MiB (zero re-encode!)")
        return vinfo


def main() -> None:
    p = argparse.ArgumentParser(description="Empat Menit 3D Guarded Render Pipeline")
    p.add_argument("--mode", choices=["build", "keyframes", "final"], default="final")
    p.add_argument("--episodes", default="1,2,3")
    p.add_argument("--width", type=int, default=720)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--no-subtitles", action="store_true")
    p.add_argument("--silent", action="store_true")
    p.add_argument("--force", action="store_true")
    args = p.parse_args()

    eps = [int(x.strip()) for x in args.episodes.split(",") if x.strip()]
    manifest = load_manifest()
    engine_hash = ensure_built(manifest, force=args.force)

    if args.mode == "build":
        return
    if args.mode == "keyframes":
        run_keyframes(eps, width=args.width)
        return

    with_audio = not args.silent
    audit = {
        "engine_hash": engine_hash,
        "width": args.width,
        "height": args.width * 16 // 9,
        "fps": args.fps,
        "subtitles": not args.no_subtitles,
        "audio_enabled": with_audio,
        "episodes": {},
    }
    any_audio = False
    for ep in eps:
        rec = render_episode(
            ep, engine_hash, args.width, args.fps, not args.no_subtitles, with_audio, manifest, args.force
        )
        audit["episodes"][f"E{ep:02d}"] = rec
        if rec.get("verified", {}).get("has_audio"):
            any_audio = True

    if set(eps) == {1, 2, 3}:
        all_audio = all(audit["episodes"][f"E{e:02d}"]["verified"]["has_audio"] for e in (1, 2, 3))
        audit["trilogy"] = concat_trilogy(args.width, args.fps, expect_audio=all_audio)

    AUDIT_PATH.write_text(json.dumps(audit, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"[AUDIT WRITTEN] {AUDIT_PATH}")


if __name__ == "__main__":
    main()
