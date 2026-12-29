#!/usr/bin/env python3
"""
CERITA-AI STUDIO V5 · 1-COMMAND CC0 PHOTOREALISTIC ASSET DOWNLOADER (WINDOWS / LINUX / MAC)
Mengunduh otomatis seluruh aset CC0 (Public Domain, 100% gratis & legal untuk komersial)
dari Poly Haven REST API ke `Studio/Assets-Photoreal/` (~240 MB total):
  - 7 HDRI 2K (siang, senja, fajar, kota, malam bulan)
  - 7 Paket Tekstur PBR 2K (aspal, beton aus, tanah hutan, lumpur daun, dinding plester, besi karat, kayu)
  - 5 Model 3D Alam/Foliage (.gltf 1K: rumput, pakis, batu berlumut, pohon kecil, tanaman pot)

Jalankan sekali setelah `git clone`:
  python scripts/download_assets.py
"""
from __future__ import annotations

import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

STUDIO_ROOT = Path(__file__).resolve().parents[1]
ROOT = STUDIO_ROOT / "Studio" / "Assets-Photoreal"

HDRIS = [
    "spruit_sunrise",
    "canary_wharf",
    "kiara_1_dawn",
    "kloppenheim_06_puresky",
    "the_sky_is_on_fire",
    "shanghai_bund",
    "rogland_moonlit_night",
]
TEXTURES = [
    "asphalt_02",
    "concrete_floor_worn_001",
    "forrest_ground_01",
    "brown_mud_leaves_01",
    "painted_plaster_wall",
    "rust_coarse_01",
    "wood_cabinet_worn_long",
]
MODELS = [
    "grass_medium_01",
    "fern_02",
    "rock_moss_set_01",
    "tree_small_02",
    "potted_plant_02",
]


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "Cerita-AI-Studio-V5/1.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def dl_file(url: str, dst: Path) -> str:
    if dst.is_file() and dst.stat().st_size > 1000:
        return str(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Cerita-AI-Studio-V5/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        dst.write_bytes(r.read())
    return str(dst)


def main() -> None:
    for sub in ("HDRI", "Textures", "Models", "QC"):
        (ROOT / sub).mkdir(parents=True, exist_ok=True)

    tasks = []
    manifest = {"license": "CC0-1.0 (Poly Haven)", "hdris": {}, "textures": {}, "models": {}}

    print("[1/3] Mengambil daftar URL HDRI, PBR, & Model CC0 dari Poly Haven API...", flush=True)
    for aid in HDRIS:
        f = fetch_json(f"https://api.polyhaven.com/files/{aid}")
        url = f["hdri"]["2k"]["hdr"]["url"]
        dst = ROOT / "HDRI" / f"{aid}_2k.hdr"
        tasks.append((url, dst))
        manifest["hdris"][aid] = dst.relative_to(ROOT).as_posix()

    for aid in TEXTURES:
        f = fetch_json(f"https://api.polyhaven.com/files/{aid}")
        tdir = ROOT / "Textures" / aid
        entry = {}
        for map_key, out_name in [("Diffuse", "diff.jpg"), ("Rough", "rough.jpg"), ("nor_gl", "nor.jpg"), ("AO", "ao.jpg")]:
            if map_key in f and "2k" in f[map_key]:
                fmt = "jpg" if "jpg" in f[map_key]["2k"] else next(iter(f[map_key]["2k"].keys()))
                url = f[map_key]["2k"][fmt]["url"]
                dst = tdir / (out_name if fmt == "jpg" else f"{map_key.lower()}.{fmt}")
                tasks.append((url, dst))
                entry[map_key.lower()] = dst.relative_to(ROOT).as_posix()
        manifest["textures"][aid] = entry

    for aid in MODELS:
        f = fetch_json(f"https://api.polyhaven.com/files/{aid}")
        gltf_block = f.get("gltf", {})
        res = "1k" if "1k" in gltf_block else ("2k" if "2k" in gltf_block else next(iter(gltf_block.keys())))
        g = gltf_block[res]["gltf"]
        mdir = ROOT / "Models" / aid
        main_dst = mdir / f"{aid}_{res}.gltf"
        tasks.append((g["url"], main_dst))
        for rel_inc, inc_meta in (g.get("include") or {}).items():
            tasks.append((inc_meta["url"], mdir / rel_inc))
        manifest["models"][aid] = main_dst.relative_to(ROOT).as_posix()

    print(f"[2/3] Mengunduh {len(tasks)} file CC0 secara paralel...", flush=True)
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(dl_file, u, d) for u, d in tasks]
        for i, fut in enumerate(futs, 1):
            fut.result()
            if i % 15 == 0 or i == len(futs):
                print(f"  Progress: {i}/{len(futs)} file", flush=True)

    (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    total_mb = sum(p.stat().st_size for p in ROOT.rglob("*") if p.is_file()) / (1024 * 1024)
    print(f"[3/3] SELESAI! Total ukuran: {total_mb:.1f} MB | Manifest: {ROOT / 'manifest.json'}", flush=True)


if __name__ == "__main__":
    main()
