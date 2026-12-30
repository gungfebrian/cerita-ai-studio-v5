#!/usr/bin/env python3
import argparse, hashlib, json, os, subprocess, time
from pathlib import Path

EP_ROOT = Path(__file__).resolve().parent
GUARD = EP_ROOT.parent.parent.parent / "work" / "guard" / "render_guard.py"
ENG = EP_ROOT / "EngineF04"
BIN = EP_ROOT / ".build" / "StrukTerakhirF04"
OUT = EP_ROOT / "Output"
KF = OUT / "Preview-Keyframes"
AUD = EP_ROOT / "Audio" / "F04_E01_master.wav"
ENV = os.environ.copy(); ENV["PATH"] = f"/opt/homebrew/bin:/usr/local/bin:{ENV.get('PATH','')}"
PY = "/opt/homebrew/bin/python3"

def build():
    BIN.parent.mkdir(parents=True, exist_ok=True)
    srcs = [ENG / f for f in ["F04Core.swift", "F04Characters.swift", "F04OfficeAndDirector.swift"]]
    r = subprocess.run(["swiftc", "-swift-version", "5", "-O", "-framework", "Metal", "-framework", "SceneKit", "-framework", "CoreGraphics", "-framework", "CoreText", "-framework", "AppKit", "-framework", "ImageIO", "-framework", "UniformTypeIdentifiers", *[str(s) for s in srcs], "-o", str(BIN)], env=ENV, capture_output=True, text=True)
    if r.returncode != 0: raise SystemExit(r.stderr)
    print("[BUILD OK] StrukTerakhirF04")

def main():
    build()
    KF.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run([PY, str(GUARD), "--timeout", "120", "--rss-mib", "2048", "--min-free-gib", "15", "--out-dir", str(KF), "--log", str(EP_ROOT/"guard_f04.jsonl"), "--", str(BIN), "--ep-root", str(EP_ROOT), "--mode", "keyframes", "--width", "360", "--out-dir", str(KF)], env=ENV, check=True)
    pngs = sorted(KF.glob("KF_*.png"))
    sheet = KF / "contact_sheet_f04_e01.png"
    subprocess.run(["/opt/homebrew/bin/ffmpeg", "-y", *[x for p in pngs for x in ("-i", str(p))], "-filter_complex", f"concat=n={len(pngs)}:v=1:a=0,tile=5x2", "-map_metadata", "-1", str(sheet)], env=ENV, capture_output=True, check=True)
    for p in pngs: p.unlink(missing_ok=True)
    out_mp4 = OUT / "F04-E01-Struk-Terakhir.mp4"
    pipe = f'"{BIN}" --ep-root "{EP_ROOT}" --mode stream --width 720 | /opt/homebrew/bin/ffmpeg -y -f rawvideo -pix_fmt bgra -s 720x1280 -r 30 -i - -i "{AUD}" -map 0:v:0 -map 1:a:0 -c:v h264_videotoolbox -profile:v high -q:v 72 -allow_sw 0 -pix_fmt yuv420p -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart -map_metadata -1 -shortest "{out_mp4}"'
    subprocess.run([PY, str(GUARD), "--timeout", "300", "--rss-mib", "2048", "--min-free-gib", "15", "--out-dir", str(OUT), "--log", str(EP_ROOT/"guard_f04.jsonl"), "--", "/bin/zsh", "-o", "pipefail", "-c", pipe], env=ENV, check=True)
    print(f"[DONE] {out_mp4} ({out_mp4.stat().st_size/1048576:.2f} MiB)")

if __name__ == "__main__":
    main()
