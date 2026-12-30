"""Local-frame cache, dry-run planner, validated resume and guarded Blender jobs."""

import argparse
from copy import deepcopy
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
GUARD = ROOT.parent / "work/guard/render_guard.py"
OUTPUT = HERE / "Output"


def digest(data):
    if isinstance(data, Path):
        data = data.read_bytes()
    else:
        data = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(data).hexdigest()


def atomic(path, data):
    tmp = path.with_suffix(path.suffix + ".new")
    tmp.write_text(data if isinstance(data, str) else json.dumps(data, indent=1))
    tmp.replace(path)


def read(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def dependencies():
    kit = ROOT / "Aura-Video/Assets/CC0-Models"
    files = [
        HERE / k for k in ("engine_core.py", "character_acting.py", "physics_contacts.py", "motion_validator.py")
    ]
    files.extend([HERE.parent / "Alat" / k for k in ("camera_rig_cinema.py", "mixamo_nla_helper.py")])
    files.append(ROOT / "Aura-Video/V3-Bible/rig_and_props_v3.py")
    files.extend(kit / k for k in ("Protagonist_A.glb", "Protagonist_B.glb"))
    files.extend(sorted(kit.glob("Rig_Medium_*.glb")))
    return digest([(f.name, digest(f)) for f in files])


def signature(shot, env, mode):
    # No master audio, episode offsets, inactive faces, subtitles or adjacent shots.
    actor = shot["actor"]
    return {
        k: digest(v)
        for k, v in dict(
            script=[shot["source"], actor, shot["role"], shot.get("script", "")],
            duration=shot["duration_frames"],
            lipsync=shot["lipsync"].get(actor, []),
            sleeve=shot.get("sleeve"),
            camera=shot["camera"],
            lighting=shot["lighting"],
            env=[env, mode],
        ).items()
    }


def jpg_ok(file):
    try:
        if file.stat().st_size <= 5120:
            return False
        with file.open("rb") as f:
            if f.read(2) != b"\xff\xd8":
                return False
            f.seek(-2, 2)
            return f.read() == b"\xff\xd9"
    except OSError:
        return False


def missing(folder, key, count):
    tag = folder / ".hash"
    if not tag.exists() or tag.read_text().strip() != key:
        return list(range(1, count + 1))
    return [i for i in range(1, count + 1) if not jpg_ok(folder / f"frame_{i:04d}.jpg")]


def plan(shots, root, mode, env):
    jobs = []
    rate = 24 if mode in ("hd", "pilot") else 12
    seen = set()
    for shot in shots:
        name = shot["id"]
        if not re.fullmatch(r"Sh[0-9]+", name) or name in seen:
            raise ValueError(name)
        seen.add(name)
        n = shot["duration_frames"]
        if not isinstance(n, int) or n < 2:
            raise ValueError(n)
        count = math.ceil(n * rate / 24)
        sig = signature(shot, env, mode)
        key = digest(sig)
        clip = root / (name + ".mp4")
        state = read(root / (name + ".json"))
        diffs = [k for k in sig if state.get("signature", {}).get(k) != sig[k]]
        hit = not diffs and clip.is_file() and state.get("mp4") == digest(clip)
        folder = root / f"_tmp_{name}_frames"
        todo = [] if hit else missing(folder, key, count)
        why = "cache hit" if hit else ("cold" if not state else ", ".join(diffs) or "MP4 missing/corrupt")
        jobs.append(
            dict(
                shot=shot,
                count=count,
                key=key,
                folder=str(folder),
                signature=sig,
                hit=hit,
                preview=mode != "hd",
                lightweight=mode in ("light", "pilot"),
                pilot=mode == "pilot",
                missing=todo,
                why=why,
            )
        )
    return jobs


def display(jobs):
    print("SHOT   STATUS    FRAMES     REASON")
    for j in jobs:
        print(
            f"{j['shot']['id']:6} {'REUSE' if j['hit'] else 'RENDER':9} {len(j['missing']):3}/{j['count']:<5}  {j['why']}"
        )
    count = sum(not j["hit"] for j in jobs)
    frames = sum(len(j["missing"]) for j in jobs)
    speed = 0.10 if jobs[0]["lightweight"] else (0.25 if jobs[0]["preview"] else 2.1)
    print(
        f"{count}/{len(jobs)} shot, {frames} frame. Estimasi {speed * frames / 60:.2f} menit gambar @ {speed:g} s/frame, di luar startup, QC dan mux."
    )


def safe(light):
    if shutil.disk_usage(HERE).free < 30 * 1024**3:
        raise SystemExit("Disk reserve <30 GiB")
    if sp.check_output(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"]).strip() != b"1":
        raise SystemExit("Memory pressure")
    swap = sp.check_output(["sysctl", "-n", "vm.swapusage"], text=True)
    value, unit = re.search(r"used =\s*([\d.]+)([MG])", swap).groups()
    if float(value) / (1024 if unit == "M" else 1) > (3.3 if light else 6):
        raise SystemExit("Swap tinggi")
    therm = sp.check_output(["pmset", "-g", "therm"], text=True)
    if re.search(r"(?:Thermal_Level|Performance_Level)\s*=\s*[1-9]|CPU_Speed_Limit\s*=\s*[1-9]?\d\b", therm):
        raise SystemExit("Thermal pressure")
    for row in sp.check_output(["ps", "-axo", "ucomm=,args="], text=True).splitlines():
        fields = row.split(None, 1)
        if len(fields) < 2:
            continue
        name, args = fields
        if name.lower() == "blender" or (
            (
                name.lower().startswith("python")
                and any(k in args for k in ("render_multishot.py", "render_guard.py"))
            )
            or (name.lower() in ("bash", "zsh", "sh") and " -c " not in args and "penuh.sh" in args)
        ):
            if not light:
                raise SystemExit("V5/Blender aktif. Gunakan --plan, --validate atau --preview --light.")
            if name.lower() == "blender" and not ("render_sh" in args and "Cerita-AI/" in args):
                raise SystemExit("Blender lain aktif")


def guarded(cmd, light, root, log):
    safe(light)
    args = [
        "caffeinate",
        "-i",
        sys.executable,
        "-B",
        str(GUARD),
        "--rss-mib",
        "1120" if light else "2048",
        "--timeout",
        "300",
        "--min-free-gib",
        "30",
        "--out-dir",
        str(root),
        "--log",
        str(root / "guard.jsonl"),
        "--",
        "nice",
        "-n",
        "18" if light else "8",
        *cmd,
    ]
    with log.open("a") as f:
        code = sp.call(
            args,
            stdout=f,
            stderr=sp.STDOUT,
            env={
                **os.environ,
                "PYTHONDONTWRITEBYTECODE": "1",
                "OMP_NUM_THREADS": "1",
                "OPENBLAS_NUM_THREADS": "1",
            },
        )
    if code:
        raise RuntimeError(f"{log}\n" + log.read_text()[-1650:])


def worker(j, root, check=False):
    name = j["shot"]["id"]
    d = root / "checks" / name if check else Path(j["folder"])
    d.mkdir(parents=True, exist_ok=True)
    job = {**j, "folder": str(d)}
    if check:
        job["missing"] = []
    else:
        tag = d / ".hash"
        if not tag.exists() or tag.read_text() != j["key"]:
            for frame in d.glob("frame_*.jpg"):
                frame.unlink()
            atomic(tag, j["key"])
    atomic(d / "job.json", job)
    light = j["lightweight"] or check
    guarded(
        [
            BLENDER,
            "-b",
            "--factory-startup",
            "-t",
            "1" if light else "3",
            "--python-exit-code",
            "3",
            "-P",
            str(HERE / "engine_core.py"),
            "--",
            str(d / "job.json"),
        ],
        light,
        root,
        root / (name + ".log"),
    )
    return read(d / "qc.json")


def probe(path, frames, rate, width, audio=False):
    info = json.loads(sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]))["streams"]
    v = next(t for t in info if t["codec_type"] == "video")
    if (int(v["nb_frames"]), v["r_frame_rate"], v["width"], v["height"]) != (
        frames,
        f"{rate}/1",
        width,
        width * 16 // 9,
    ):
        raise ValueError(v)
    if audio:
        a = next(t for t in info if t["codec_type"] == "audio")
        if abs(float(a["duration"]) - frames / rate) > 0.04:
            raise ValueError("A/V drift")


def render(j, root, rate, width):
    name = j["shot"]["id"]
    d = Path(j["folder"])
    # HD episode panjang digambar bertahap supaya batas waktu guard tetap 300 detik per proses.
    size = 90 if j.get("episode") and not j["preview"] else max(1, len(j["missing"]))
    for k in range(0, max(1, len(j["missing"])), size):
        qc = worker({**j, "missing": j["missing"][k : k + size]}, root)
    if missing(d, j["key"], j["count"]):
        raise ValueError("Incomplete JPEG sequence")
    tmp = root / (name + ".new.mp4")
    guarded(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-y",
            "-threads",
            "1",
            "-filter_threads",
            "1",
            "-framerate",
            str(rate),
            "-start_number",
            "1",
            "-i",
            str(d / "frame_%04d.jpg"),
            "-frames:v",
            str(j["count"]),
            "-c:v",
            "h264_videotoolbox",
            "-allow_sw",
            "0",
            "-pix_fmt",
            "yuv420p",
            "-b:v",
            "2200k" if j["preview"] else "12M",
            "-bf",
            "0",
            "-map_metadata",
            "-1",
            str(tmp),
        ],
        j["lightweight"],
        root,
        root / "encode.log",
    )
    probe(tmp, j["count"], rate, width)
    clip = root / (name + ".mp4")
    tmp.replace(clip)
    if j.get("episode"):
        keep = root / "checks" / name
        keep.mkdir(parents=True, exist_ok=True)
        for file in ("motion.json", "qc.json"):
            shutil.copy2(d / file, keep / file)
        atomic(keep / "key", j["key"])
    atomic(root / (name + ".json"), dict(signature=j["signature"], mp4=digest(clip), qc=qc))
    shutil.rmtree(d)


def loudness(path):
    qc = sp.run(
        ["ffmpeg", "-nostdin", "-i", path, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    level = float(re.findall(r"I:\s*([-\d.]+) LUFS", qc.stderr)[-1])
    return level, float(re.findall(r"Peak:\s*([-\d.]+) dBFS", qc.stderr)[-1])


def mux(jobs, root, audio, rate, width, target=None):
    playlist = root / "clips.txt"
    atomic(playlist, "".join("file '" + j["shot"]["id"] + ".mp4'\n" for j in jobs))
    if target is None:
        folder = OUTPUT / "QC" if rate == 12 else OUTPUT
        folder.mkdir(exist_ok=True)
        target = folder / ("Damar_" + root.name + "_animatic_preview.mp4" if rate == 12 else "Damar_15s.mp4")
        if root.name == "pilot":
            target = OUTPUT / "QC" / "Damar_V6_clean.mp4"
    tmp = target.with_suffix(".new.mp4")
    count = sum(j["count"] for j in jobs)
    guarded(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-nostdin",
            "-y",
            "-f",
            "concat",
            "-safe",
            "1",
            "-i",
            str(playlist),
            "-i",
            str(audio),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "copy",
            "-c:a",
            "aac_at",
            "-b:a",
            "320k",
            "-ar",
            "48000",
            "-af",
            "alimiter=limit=0.8:level=false:latency=1,apad",
            "-t",
            str(count / rate),
            "-movflags",
            "+faststart",
            "-map_metadata",
            "-1",
            str(tmp),
        ],
        root.name in ("light", "pilot"),
        root,
        root / "encode.log",
    )
    probe(tmp, count, rate, width, True)
    peak = loudness(tmp)[1]
    if peak > -1.5:
        raise ValueError(f"True peak {peak}")
    tmp.replace(target)
    print(target, count, "frames", peak, "dBTP")


def caption_strips(cues, folder, width, duration):
    """Indonesian-only strips. Measure pixels before mux, with margins for mobile controls."""
    from PIL import Image, ImageDraw, ImageFont

    k = width / 1080
    fonts = [
        Path.home() / "Library/Fonts/PlusJakartaSans-Bold.ttf",
        Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ]
    fontpath = next(path for path in fonts if path.exists())
    font = ImageFont.truetype(str(fontpath), round(44 * k))
    layout = []
    end = 0
    for i, cue in enumerate(cues):
        a, b = cue["start"], cue["end"]
        lines = cue["lines"]
        if not (end <= a < b <= duration and 1 <= len(lines) <= 2 and all(lines)):
            raise ValueError(f"Cue {i} time/rows")
        end = b
        accent = cue.get("accent", "")
        image = Image.new("RGBA", (width, round(162 * k)))
        pen = ImageDraw.Draw(image)
        for j, line in enumerate(lines):
            length = font.getlength(line)
            x = round(496 * k - length / 2)
            y = round((80 + 55 * (j - (len(lines) - 1) / 2)) * k)
            if length > 780 * k:
                raise ValueError(f"Cue {i} too wide, split at speech boundary")
            pre, hit, post = line.partition(accent) if accent else (line, "", "")
            for token, color in ((pre, "#fffdf8"), (hit, "#ffda55"), (post, "#fffdf8")):
                pen.text(
                    (x, y + round(3 * k)),
                    token,
                    font=font,
                    anchor="lm",
                    stroke_width=round(5 * k),
                    stroke_fill=(0, 0, 0, 150),
                    fill=(0, 0, 0, 150),
                )
                pen.text(
                    (x, y),
                    token,
                    font=font,
                    anchor="lm",
                    stroke_width=round(3 * k),
                    stroke_fill="#111721",
                    fill=color,
                )
                x += font.getlength(token)
        top = round(cue.get("y", 1216) * k)
        l, t, r, bt = image.getbbox()
        if l < 80 * k or r > 900 * k or top + t < 300 * k or top + bt > 1460 * k:
            raise ValueError(f"Cue {i}: outside safe area")
        file = folder / f"subtitle_{i:02}.png"
        image.save(file)
        layout.append(
            dict(file=str(file), start=a, end=b, y=top, bounds=[l, top + t, r, top + bt], font=fontpath.name)
        )
    atomic(folder / "caption_layout.json", layout)


def subtitle_pass(source, target, cues, root, frames, rate, width):
    py = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
    runtime = os.environ.get("V6_PIL_PYTHON", str(py) if py.exists() else sys.executable)
    sp.run(
        [
            runtime,
            "-B",
            "-c",
            "from render_orchestrator_v6 import *; import sys; caption_strips(read(Path(sys.argv[1])),Path(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]))",
            str(cues),
            str(root),
            str(width),
            str(frames / rate),
        ],
        cwd=HERE,
        check=True,
    )
    layers = read(root / "caption_layout.json")
    if not layers:
        raise ValueError("No caption strips")
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-loglevel",
        "error",
        "-y",
        "-filter_complex_threads",
        "1",
        "-threads",
        "1",
        "-i",
        str(source),
    ]
    src = "0:v"
    filters = []
    for i, layer in enumerate(layers, 1):
        cmd += ["-i", layer["file"]]
        filters.append(
            f"[{src}][{i}:v]overlay=0:{layer['y']}:enable='gte(t,{layer['start']})*lt(t,{layer['end']})'[v{i}]"
        )
        src = f"v{i}"
    tmp = target.with_suffix(".new.mp4")
    cmd += [
        "-filter_complex",
        ";".join(filters),
        "-map",
        f"[{src}]",
        "-map",
        "0:a",
        "-c:a",
        "copy",
        "-c:v",
        "h264_videotoolbox",
        "-allow_sw",
        "0",
        "-pix_fmt",
        "yuv420p",
        "-b:v",
        "8M",
        "-bf",
        "0",
        "-movflags",
        "+faststart",
        "-map_metadata",
        "-1",
        str(tmp),
    ]
    guarded(cmd, True, root, root / "encode.log")
    probe(tmp, frames, rate, width, True)
    tmp.replace(target)
    print(target)


# ---------------------------------------------------------------- mode episode
# Data: Episodes/<ID>.json. Waktu: timeline part. Mesin yang sama dipakai semua part.


def wav_frames(path, fps):
    import wave

    with wave.open(str(path), "rb") as w:
        return w.getnframes() * fps / w.getframerate()


def samples(start, n, rate):
    """Frame lokal yang digambar. Pada 12 fps grid mengikuti waktu episode, sehingga shot ganjil tidak menggeser."""
    if rate == 24:
        return list(range(1, n + 1))
    return [k for k in range(1, n + 1) if (start + k) % 2 == 0]


def when(key, start, end, first, beats, lines):
    """Waktu data menjadi frame lokal: angka = sesudah cut, "start", "end", beat, atau L04.start, dengan +n/-n."""
    if isinstance(key, (int, float)):
        return start + key
    name, sign, n = re.fullmatch(r"([\w.]+?)(?:([+-])(\d+))?", key).groups()
    n = int(n or 0) * (-1 if sign == "-" else 1)
    if name in ("start", "end"):
        return (start if name == "start" else end) + n
    if name in beats:
        return beats[name] - first + 1 + n
    line, edge = name.split(".")
    return round(lines[line][edge] * 24) + 1 - first + 1 + n


def speech_tracks(part, lines, cast):
    """Bukaan mulut dari clip dialog per baris, tidak pernah dari mix."""
    from character_acting import spectral_visemes

    out = {}
    for line in lines:
        if line["speaker"] not in cast:
            continue
        first = math.floor(line["start"] * 24)
        words = [{**w, "start": w["start"] - first / 24} for w in line["words"]]
        rows = spectral_visemes(part / f"Audio/clips/{line['id']}.wav", words, 24, line["start"] - first / 24)
        for i, (v, shape) in enumerate(rows):
            if line["start"] <= (first + i + 0.5) / 24 < line["end"]:
                out[cast[line["speaker"]], first + 1 + i] = (v, shape)
    return out


def role_at(frame, who, lines, cast):
    t = (frame - 0.5) / 24
    for line in lines:
        if line["start"] <= t < line["end"]:
            if line["speaker"] not in cast:
                return "narration"
            return "dialogue" if cast[line["speaker"]] == who else "silent"
    return "silent"


JOIN = {"di", "ke", "yang", "dan", "dari", "kalau", "sambil", "sisa", "bawa", "mulai", "siapa", "ini", "nggak"}


def split_caption(text):
    """sub_id menjadi potongan 2 sampai 6 kata pada jeda alami. Kurung siku menandai aksen."""
    words, accent, inside = [], [], False
    breaks = set()
    for token in text.replace('"', "").split():
        if token == "/":
            breaks.add(len(words))
            continue
        inside = inside or token.startswith("[")
        words.append(token.replace("[", "").replace("]", ""))
        accent.append(inside)
        if "]" in token:
            inside = False
        if token[-1] in ",.?:\u2014" or token.rstrip("]")[-1:] in ",.?:":
            breaks.add(len(words))
    best = {0: (0, [])}
    for j in range(1, len(words) + 1):
        options = []
        for i in range(max(0, j - 6), j):
            if i not in best or (j - i == 1 and len(words) > 1):
                continue
            cost = best[i][0] + (j - i - 4) ** 2 * 0.6
            if j < len(words):
                cost += 0 if j in breaks else 5
                cost += 9 * (accent[j - 1] and accent[j]) + 5 * (words[j - 1].lower().strip(",.") in JOIN)
            cost += 4 * sum(i < b < j for b in breaks) + 14 * sum(words[b - 1][-1] in ".?:" for b in range(i + 1, j))
            options.append((cost, best[i][1] + [(i, j)]))
        if options:
            best[j] = min(options)
    return [(words[i:j], " ".join(w for w, a in zip(words[i:j], accent[i:j]) if a), i) for i, j in best[len(words)][1]]


def caption_cues(lines, y=None):
    import difflib

    plain = lambda w: re.sub(r"\W", "", w.lower())
    cues = []
    for n, line in enumerate(lines):
        parts = split_caption(line["sub_id"])
        tokens = [plain(w) for p in parts for w in p[0]]
        spoken = [plain(w["word"]) for w in line["words"]]
        times = {}
        for a, b, size in difflib.SequenceMatcher(None, tokens, spoken, autojunk=False).get_matching_blocks():
            for k in range(size):
                times[a + k] = line["words"][b + k]["start"]
        limit = lines[n + 1]["start"] if n + 1 < len(lines) else line["end"] + 0.4
        stop = min(line["end"] + 0.25, limit)
        known = sorted({**times, len(tokens): line["end"]}.items())
        if 0 not in times:
            known.insert(0, (0, line["start"]))
        at = []
        for _, _, i in parts:
            (a, ta), (b, tb) = max(k for k in known if k[0] <= i), min(k for k in known if k[0] > i)
            at.append(ta + (tb - ta) * (i - a) / (b - a))
        for i in range(len(at) - 2, -1, -1):
            following = at[i + 1]
            at[i] = max(line["start"], min(at[i], following - 0.55))
        at[-1] = min(at[-1], stop - 0.7)
        for k, ((words, accent, _), a, b) in enumerate(zip(parts, at, [*at[1:], stop]), 1):
            text = " ".join(words)
            rows = [text]
            if len(text) > 24:
                cut = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:]))))
                rows = [" ".join(words[:cut]), " ".join(words[cut:])]
            accent = accent.strip(",.?:")
            if accent and not any(accent in r for r in rows):
                accent = max((x for r in rows for x in [r] if x in accent or accent in x), key=len, default="")
            cue = dict(line=line["id"], start=round(a, 3), end=round(b, 3), lines=rows, accent=accent)
            place = (y or {}).get(f"{line['id']}#{k}", (y or {}).get(line["id"]))
            if place is not None:
                cue["y"] = place
            cues.append(cue)
    return cues


def load_episode(name):
    if not re.fullmatch(r"SB\d\d_P\d\d", name):
        raise SystemExit(f"ID episode tidak valid: {name}")
    file = HERE / "Episodes" / (name + ".json")
    raw = json.loads(file.read_text())
    part = ROOT / raw["part"]
    tag = raw["tag"]
    timeline = json.loads((part / f"Audio/timeline_{tag}.json").read_text())
    manifest = json.loads((part / "Blender/shots_manifest.json").read_text())
    cues = json.loads((part / f"Audio/lines_{tag}.json").read_text())
    audio = part / raw["audio"]
    ranges = [(s["id"], s["start_frame"], s["end_frame"]) for s in timeline["shots"]]
    total = timeline["total_frames"]
    if ranges != [(s["id"], s["start_frame"], s["end_frame"]) for s in manifest["shots"]]:
        raise ValueError("Manifest dan timeline bertentangan")
    if [a for _, a, _ in ranges] != [1, *(b + 1 for _, _, b in ranges[:-1])] or ranges[-1][2] != total:
        raise ValueError("Shot tidak bersambung")
    if abs(wav_frames(audio, 24) - total) > 0.01:
        raise ValueError("Durasi WAV tidak sama dengan timeline")
    if [(c["id"], c["speaker"], c["sub_id"]) for c in cues] != [
        (c["id"], c["speaker"], c["sub_id"]) for c in timeline["lines"]
    ]:
        raise ValueError("Naskah dan timeline bertentangan")
    beats = {k: round(v * 24) + 1 for k, v in timeline["beats"].items()}
    lines = {c["id"]: c for c in timeline["lines"]}
    cast = raw["cast"]
    speech = speech_tracks(part, timeline["lines"], cast)
    assets = HERE / raw["assets"]
    hashes = {}

    def lib(rel):
        path = assets / "Library" / rel
        if rel not in hashes:
            hashes[rel] = digest(path) if path.is_file() else "BELUM ADA"
        return hashes[rel]

    shots = []
    for ident, first, last in ranges:
        n = last - first + 1
        data = raw["shots"][ident]
        start = [when(c["at"], 1, n, first, beats, lines) for c in data["cuts"]]
        cuts, libs = [], {}
        for c, a, b in zip(data["cuts"], start, [*start[1:], n + 1]):
            end = b - 1
            if not 1 <= a <= end <= n:
                raise ValueError(f"{ident}: cut {c['at']}")
            t = lambda k: when(k, a, end, first, beats, lines)
            track = lambda keys: [[t(k[0]), *k[1:]] for k in keys]
            actors = {}
            for who, name_or in c["actors"].items():
                act = deepcopy({**(raw["poses"][name_or["base"]] if "base" in name_or else {}), **name_or})
                for field in ("gaze", "mood", "lean", "blink"):
                    act[field] = track(act.get(field, []))
                act["hands"] = {sd: track(act["hands"][sd]) for sd in "lr"}
                if "walk" in act:
                    act["walk"] = {**act["walk"], "from": t(act["walk"]["from"]), "to": t(act["walk"]["to"])}
                for sd in "lr":
                    for key in act["hands"][sd]:
                        if "type" in key[1]:
                            key[1] = {**key[1], "type": [t(x) for x in key[1]["type"]]}
                actors[who] = act
                libs[f"Master_{who}.blend"] = lib(f"Master_{who}.blend")
            props = {}
            for item, spec in c.get("props", {}).items():
                spec = deepcopy({**raw["props"].get(item, {}), **spec})
                for field in ("path", "screen"):
                    if field in spec:
                        spec[field] = track(spec[field])
                props[item] = spec
                libs[raw["prop_file"]] = lib(raw["prop_file"])
            camera = {**c["camera"], "from": t(c["camera"].get("from", "start")), "to": t(c["camera"].get("to", "end"))}
            for k in ("impact_frames",):
                if k in camera:
                    camera[k] = [[t(x), y] for x, y in camera[k]]
            lights = {k: {f: track(v) for f, v in x.items()} for k, x in c.get("lights", {}).items()}
            for f in [f"Stage_{c['stage']}.blend", *c.get("extras", {}).values()]:
                libs[f] = lib(f)
            cuts.append(
                {**{k: c[k] for k in ("stage", "extras") if k in c}, "from": a, "to": end, "camera": camera,
                 "actors": actors, "props": props, "lights": lights}
            )  # fmt: skip
        visible = sorted({w for c in cuts for w in c["actors"]})
        tracks = {}
        for who in visible:
            tracks[who] = []
            for f in range(first, last + 1):
                role = role_at(f, who, timeline["lines"], cast)
                v, shape = speech.get((who, f), (0, "closed")) if role == "dialogue" else (0, "closed")
                tracks[who].append([v, shape, role])
        shots.append(dict(id=ident, start=first, duration_frames=n, cuts=cuts, speech=tracks, libs=libs, prop_file=raw["prop_file"], assets=raw["assets"], solids=raw.get("solids", {})))
    return dict(id=name, part=part, tag=tag, raw=raw, audio=audio, total=total, shots=shots,
                captions=caption_cues(timeline["lines"], raw.get("caption_y")))  # fmt: skip


def episode_signature(shot, env, mode):
    """Semua yang mengubah gambar. Subtitle, mix, dan nomor frame episode tidak termasuk."""
    pick = lambda key: [[c["from"], c["to"], c.get(key)] for c in shot["cuts"]]
    phase = shot["start"] % 2 if mode in ("light", "preview") else 0
    return {
        k: digest(v)
        for k, v in dict(
            timing=[shot["duration_frames"], phase],
            acting=pick("actors"),
            props=[pick("props"), shot.get("solids")],
            stage=[pick("stage"), pick("extras")],
            camera=pick("camera"),
            lights=pick("lights"),
            speech=shot["speech"],
            assets=shot["libs"],
            env=[env, mode],
        ).items()
    }


def episode_plan(shots, root, mode, env):
    rate = 24 if mode in ("hd", "pilot") else 12
    jobs = []
    for shot in shots:
        name = shot["id"]
        frames = samples(shot["start"], shot["duration_frames"], rate)
        sig = episode_signature(shot, env, mode)
        key = digest(sig)
        state = read(root / (name + ".json"))
        clip = root / (name + ".mp4")
        diffs = [k for k in sig if state.get("signature", {}).get(k) != sig[k]]
        hit = not diffs and clip.is_file() and state.get("mp4") == digest(clip)
        folder = root / f"_tmp_{name}_frames"
        absent = [k for k, v in shot["libs"].items() if v == "BELUM ADA"]
        why = "cache hit" if hit else ("cold" if not state else ", ".join(diffs) or "MP4 missing/corrupt")
        jobs.append(
            dict(shot=shot, samples=frames, count=len(frames), key=key, folder=str(folder), signature=sig, hit=hit,
                 preview=mode != "hd", lightweight=mode in ("light", "pilot"), pilot=mode == "pilot", episode=True,
                 missing=[] if hit else missing(folder, key, len(frames)), absent=absent,
                 why=why + (f" | aset belum ada: {', '.join(absent)}" if absent else ""))
        )  # fmt: skip
    return jobs


def main(shots, audio):
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true", help="360x640 @ 12fps")
    parser.add_argument("--light", action="store_true", help="Workbench, hanya bersama --preview")
    parser.add_argument("--plan", action="store_true", help="read-only")
    parser.add_argument("--validate", action="store_true", help="bake dan ukur, tanpa render")
    parser.add_argument("--hd", action="store_true", help="1080x1920 @ 24fps, hanya saat idle")
    parser.add_argument("--pilot", action="store_true", help="Workbench 720 x 1280 24 fps, subtitle Indonesia")
    args = parser.parse_args()
    if args.light and not args.preview or args.hd and args.preview:
        parser.error("kombinasi mode tidak valid")
    mode = "light" if args.light else ("preview" if args.preview else "hd")
    if args.pilot:
        mode = "pilot"
    root = OUTPUT / mode
    jobs = plan(shots, root, mode, dependencies())
    display(jobs)
    if args.plan or not (args.validate or args.preview or args.hd or args.pilot):
        return
    safe(args.light or args.validate or args.pilot)
    root.mkdir(parents=True, exist_ok=True)
    with (OUTPUT / "lab.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        jobs = plan(shots, root, mode, dependencies())
        report = {}
        for j in jobs:
            key = j["shot"]["id"]
            report[key] = (
                worker(j, root, True) if args.validate or not j["hit"] else read(root / (key + ".json"))["qc"]
            )
            print(key, report[key], flush=True)
        # A vacuous pass with no foot, grip or speech samples is not a benchmark.
        for field in ("contact", "stance", "closed", "wide", "narrow"):
            if not any(sample[field] for sample in report.values()):
                raise ValueError(f"Missing coverage: {field}")
        from motion_validator import jump, JUMP, MotionError

        prior = None
        for j in jobs:
            shot = j["shot"]
            data = read(root / "checks" / shot["id"] / "motion.json")
            if not data:
                data = None
            if prior and data and prior[0] == shot["actor"]:
                delta = max(jump(q, data[0]["bones"][name]) for name, q in prior[1].items())
                if delta > JUMP:
                    raise MotionError(f"{shot['id']} cut jump {delta:.2f}")
            prior = (shot["actor"], data[-1]["bones"]) if data else None
        atomic(root / "validation.json", report)
        if args.validate:
            return
        rate, width = (24, 1080) if mode == "hd" else (12, 360)
        if mode == "pilot":
            rate, width = 24, 720
        for j in jobs:
            if not j["hit"]:
                render(j, root, rate, width)
        mux(jobs, root, audio, rate, width)
        if mode == "pilot":
            subtitle_pass(
                OUTPUT / "QC/Damar_V6_clean.mp4",
                OUTPUT / "QC/Damar_V6_Unified_15s.mp4",
                HERE / "Audio/captions_id.json",
                root,
                sum(j["count"] for j in jobs),
                rate,
                width,
            )


def episode_root(name, mode):
    series, part = name.split("_")
    return OUTPUT / series / part / mode


def idle():
    """Mode episode tidak berbagi mesin dengan Blender, antrean V5, VoxCPM, atau encode lain."""
    for line in sp.check_output(["ps", "-axo", "pid=,ucomm=,args="], text=True).splitlines():
        pid, name, args = (line.split(None, 2) + [""])[:3]
        if name.lower() in ("blender", "ffmpeg") or (
            name.lower().startswith(("python", "zsh", "bash", "sh"))
            and " -c " not in args
            and any(k in args for k in ("penuh.sh", "render_multishot.py", "voxcpm"))
        ):
            raise SystemExit(f"Slot berat terpakai oleh {name} ({pid}). --plan tetap bisa dipakai.")


def caption_conflicts(layout, shots, screens, width):
    """Tumpang tindih teks dengan wajah atau bukti per cue, dari posisi layar hasil bake."""
    height = width * 16 / 9
    found = []
    for i, cue in enumerate(layout):
        l, t, r, b = cue["bounds"]
        text = (l / width, t / height, r / width, b / height)
        hits = {}
        for shot in shots:
            for k, boxes in enumerate(screens.get(shot["id"], [])):
                now = (shot["start"] + k - 0.5) / 24
                if not cue["start"] <= now < cue["end"]:
                    continue
                for name, (x0, y0, x1, y1, _) in boxes.items():
                    w = min(text[2], x1) - max(text[0], x0)
                    h = min(text[3], y1) - max(text[1], y0)
                    if w > 0 and h > 0:
                        share = w * h / max(1e-6, (x1 - x0) * (y1 - y0))
                        if share > 0.03:
                            n, top = hits.get((shot["id"], name), (0, 0))
                            hits[shot["id"], name] = (n + 1, max(top, share))
        for (ident, name), (n, top) in hits.items():
            found.append(dict(cue=i, shot=ident, object=name, frames=n, share=round(top, 3), text=" ".join(cue.get("lines", []))))
    return found


def episode_main(argv, echo=print):
    p = argparse.ArgumentParser(description="Produksi per episode dengan mesin V6 yang sama")
    p.add_argument("--episode", required=True, help="nama berkas di Episodes/, contoh SB01_P02")
    p.add_argument("--plan", action="store_true", help="hanya membaca")
    p.add_argument("--validate", action="store_true", help="bake dan ukur, tanpa gambar")
    p.add_argument("--preview", action="store_true", help="360x640, 12 fps")
    p.add_argument("--light", action="store_true", help="Workbench, bersama --preview")
    p.add_argument("--pilot", action="store_true", help="Workbench 720x1280, 24 fps")
    p.add_argument("--hd", action="store_true", help="Eevee 1080x1920, 24 fps")
    p.add_argument("--setelah-acc", action="store_true", help="penanda bahwa Gung sudah menyetujui preview")
    p.add_argument("--shots", help="batasi, contoh Sh02,Sh05")
    p.add_argument("--still", help="frame kritis lokal, contoh Sh01:12,80 Sh03:5", nargs="+")
    p.add_argument("--width", type=int, default=360, help="lebar gambar --still")
    a = p.parse_args(argv)
    if a.light and not a.preview or a.preview + a.pilot + a.hd > 1:
        p.error("kombinasi mode tidak valid")
    if a.hd and not a.setelah_acc and not a.plan:
        raise SystemExit("Final menunggu ACC Gung atas preview. Setelah itu tambahkan --setelah-acc.")
    mode = "hd" if a.hd else "pilot" if a.pilot else "preview" if a.preview and not a.light else "light"

    def gather():
        ep = load_episode(a.episode)
        wanted = a.shots.split(",") if a.shots else [s["id"] for s in ep["shots"]]
        if set(wanted) - {s["id"] for s in ep["shots"]}:
            raise SystemExit("Shot tidak dikenal")
        return ep, [s for s in ep["shots"] if s["id"] in wanted]

    ep, shots = gather()
    root = episode_root(a.episode, mode)

    def fresh():  # membaca shots terbaru dari cakupan luar
        jobs = episode_plan(shots, root, mode, dependencies())
        for j in jobs:
            j["solids"] = j["shot"]["solids"]
        return jobs

    jobs = fresh()
    echo(f"{ep['id']} | {ep['total']} frame, {ep['total'] / 24:.3f} detik | mode {mode}")
    for j in jobs:
        echo(f"{j['shot']['id']:6}{'REUSE' if j['hit'] else 'RENDER':8}{len(j['missing']):4}/{j['count']:<5}{j['why']}")
    if a.plan or not (a.validate or a.preview or a.pilot or a.hd or a.still):
        return
    absent = sorted({x for j in jobs for x in j["absent"]})
    if absent:
        raise SystemExit("Aset belum ada: " + ", ".join(absent))
    light = mode != "hd"
    idle()
    safe(light)
    root.mkdir(parents=True, exist_ok=True)
    with (OUTPUT / "lab.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("lab.lock dipegang proses lain") from None
        idle()
        ep, shots = gather()  # aset bisa berganti selama menunggu lock
        jobs = fresh()
        if a.still:
            for item in a.still:
                ident, _, frames = item.partition(":")
                j = next(j for j in jobs if j["shot"]["id"] == ident)
                folder = episode_root(a.episode, "stills") / ident
                want = [int(x) for x in frames.split(",")]
                worker({**j, "folder": str(folder), "samples": want, "missing": list(range(1, len(want) + 1)), "key": "still", "probe": True, "width": a.width}, root)
                for i, f in enumerate(want, 1):
                    (folder / f"frame_{i:04d}.jpg").replace(folder / f"{ident}_{f:04d}.jpg")
                echo(ident, "->", folder)
            return
        if a.validate:
            report, failed = {}, []
            for j in jobs:
                ident = j["shot"]["id"]
                keep = root / "checks" / ident
                if (keep / "key").is_file() and (keep / "key").read_text() == j["key"] and (keep / "qc.json").is_file():
                    report[ident] = read(keep / "qc.json")
                    echo(ident, "QC tersimpan masih berlaku")
                    continue
                try:
                    (keep / "qc.json").unlink(missing_ok=True)
                    report[ident] = worker(j, root, True)
                    atomic(keep / "key", j["key"])
                    echo(ident, "OK")
                except RuntimeError as error:
                    reason = [x for x in str(error).splitlines() if re.match(r"[\w.]*(Error|Exception): ", x) and "script failed" not in x or "kill" in x.lower() and '"sigkill": true' in x]
                    failed.append(ident)
                    echo(ident, "GAGAL", reason[-1] if reason else str(error)[-300:])
            atomic(root / "validation.json", report)
            if failed:
                raise SystemExit("Belum lolos: " + ", ".join(failed))
            return
        rate, width = {"hd": (24, 1080), "pilot": (24, 720)}.get(mode, (12, 360))
        for j in jobs:
            if not j["hit"]:
                render(j, root, rate, width)
                echo(j["shot"]["id"], "selesai", flush=True)
        if a.shots:
            echo("Sebagian shot saja, MP4 gabungan tidak dibuat")
            return
        jobs = fresh()
        frames = sum(j["count"] for j in jobs)
        clean, final = root / f"{a.episode}_{mode}_bersih.mp4", root / f"{a.episode}_{mode}_subtitle.mp4"
        mux(jobs, root, ep["audio"], rate, width, clean)
        atomic(root / "captions.json", ep["captions"])
        subtitle_pass(clean, final, root / "captions.json", root, frames, rate, width)
        layout = [{**x, "lines": c["lines"]} for x, c in zip(read(root / "caption_layout.json"), ep["captions"])]
        screens = {s["id"]: read(root / "checks" / s["id"] / "motion.json").get("screen", []) for s in shots}
        conflicts = caption_conflicts(layout, shots, screens, width)
        level, peak = loudness(final)
        report = dict(
            episode=a.episode, mode=mode, frames=frames, rate=rate, duration=frames / rate, lufs=level, true_peak=peak,
            caption_conflicts=conflicts, shots={j["shot"]["id"]: read(root / (j["shot"]["id"] + ".json"))["qc"] for j in jobs},
        )  # fmt: skip
        atomic(root / "report.json", report)
        if peak > -1.5:
            raise SystemExit(f"True peak {peak}")
        echo(f"{final} | {frames / rate:.3f} detik | {level} LUFS | {peak} dBTP | tabrakan subtitle {len(conflicts)}")


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    if any(x.startswith("--episode") for x in sys.argv[1:]):
        episode_main(sys.argv[1:])
        sys.exit()
    from benchmark_15s import shots

    main(shots(), HERE / "Audio/mix.wav")
