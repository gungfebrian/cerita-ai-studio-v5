#!/usr/bin/env python3
"""
Audio-First Voiceover, Kinetic Caption Timeline & 30fps Lip-Sync Producer
for 01R · Empat Menit E01-TikTok-V2 ("Rekor 4 Menit").

Strictly obeys RULES-ANIMASI-3D.md:
- SHA-256 cached per-line TTS synthesis (zero redundant generation).
- Fast conversational Indonesian TikTok prosody (no robotic slow pauses!).
- Exact Audio-First timeline exported to timeline_v2.json for 30fps 3D engine & SFX/music.
- Clean 48kHz stereo PCM output + exact 30fps lipsync CSV.
"""
import hashlib
import json
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
V2_ROOT = ROOT.parent
CLIPS_DIR = ROOT / "clips"
DIALOGUE_WAV = ROOT / "E01_v2_dialogue.wav"
LIPSYNC_CSV = ROOT / "E01_v2_lipsync_30fps.csv"
TIMELINE_JSON = ROOT / "timeline_v2.json"

HOMEBREW = "/opt/homebrew/bin"
ENV = os.environ.copy()
ENV["PATH"] = f"{HOMEBREW}:/usr/local/bin:{ENV.get('PATH', '')}"

FPS = 30
SR = 48000

VOICES = {
    "sari": "id-ID-GadisNeural",
    "bima": "id-ID-ArdiNeural",
}

# Snappy, crystal-clear conversational Indonesian TikTok beats
# Each entry: id, beat_tag, speaker, mode, rate, pitch, gain_db, pre_gap, post_gap, display_text, highlight_words
LINES = [
    {
        "id": "L01", "beat": "hook_rule", "speaker": "sari", "mode": "live",
        "rate": "+22%", "pitch": "+5Hz", "gain_db": 0.5,
        "pre_gap": 0.08, "post_gap": 0.08,
        "text": "Bayangin! Di pulau ini, beli air tuh bayarnya pake ingatan.",
        "highlights": ["INGATAN", "AIR", "BAYANGIN"],
    },
    {
        "id": "L02", "beat": "hook_twist", "speaker": "sari", "mode": "live",
        "rate": "+18%", "pitch": "+4Hz", "gain_db": 0.5,
        "pre_gap": 0.05, "post_gap": 0.14,
        "text": "Jadi tiap minggu, pacarku rela ngelupain aku!",
        "highlights": ["NGELUPAIN", "PACARKU"],
    },
    {
        "id": "L03", "beat": "tease_sari", "speaker": "sari", "mode": "live",
        "rate": "+18%", "pitch": "+5Hz", "gain_db": 0.5,
        "pre_gap": 0.08, "post_gap": 0.06,
        "text": "Ayo tebak, habis lupa, berapa lama kamu naksir aku lagi?",
        "highlights": ["NAKSIR", "TEBAK"],
    },
    {
        "id": "L04", "beat": "tease_bima", "speaker": "bima", "mode": "live",
        "rate": "+16%", "pitch": "+3Hz", "gain_db": 0.5,
        "pre_gap": 0.04, "post_gap": 0.18,
        "text": "Empat menit lah! Rekor tuh!",
        "highlights": ["EMPAT", "MENIT", "REKOR"],
    },
    {
        "id": "L05", "beat": "stakes_bus", "speaker": "bima", "mode": "live",
        "rate": "+6%", "pitch": "-1Hz", "gain_db": 0.0,
        "pre_gap": 0.14, "post_gap": 0.10,
        "text": "Tapi Ri, kalau hari ini aku nggak nyamperin, naik bus duluan ya.",
        "highlights": ["BUS", "DULUAN"],
    },
    {
        "id": "L06", "beat": "banter_sari", "speaker": "sari", "mode": "live",
        "rate": "+14%", "pitch": "+2Hz", "gain_db": 0.0,
        "pre_gap": 0.06, "post_gap": 0.08,
        "text": "Lah, terus kamu makan sama siapa?",
        "highlights": ["MAKAN", "SIAPA"],
    },
    {
        "id": "L07", "beat": "banter_bima", "speaker": "bima", "mode": "live",
        "rate": "+6%", "pitch": "-1Hz", "gain_db": 0.0,
        "pre_gap": 0.06, "post_gap": 0.16,
        "text": "Biasanya juga sama kamu.",
        "highlights": ["SAMA", "KAMU"],
    },
    # Dedicated visual action gap for copper plate 2-click + flash + water gush (2.35s)
    {
        "id": "L08", "beat": "montage_vo", "speaker": "sari", "mode": "vo",
        "rate": "+18%", "pitch": "+3Hz", "gain_db": 0.5,
        "pre_gap": 2.35, "post_gap": 0.55,  # 0.55s = timer slam 04:01 + record scratch + dead silence!
        "text": "Tiap minggu aku hitung. Belum empat menit, dia udah sok-sokan minjem pulpen!",
        "highlights": ["EMPAT", "MENIT", "PULPEN"],
    },
    {
        "id": "L09", "beat": "twist_mbak", "speaker": "bima", "mode": "live",
        "rate": "+2%", "pitch": "+0Hz", "gain_db": 0.0,
        "pre_gap": 0.20, "post_gap": 0.10,
        "text": "Permisi... Mbak Sari, ya?",
        "highlights": ["MBAK", "SARI"],
    },
    {
        "id": "L10", "beat": "hope_pen", "speaker": "sari", "mode": "live",
        "rate": "+16%", "pitch": "+4Hz", "gain_db": 0.5,
        "pre_gap": 0.06, "post_gap": 0.14,
        "text": "Pulpen? Nih, udah kusiapin!",
        "highlights": ["PULPEN", "KUSIAPIN"],
    },
    {
        "id": "L11", "beat": "cold_phone", "speaker": "bima", "mode": "live",
        "rate": "+4%", "pitch": "-1Hz", "gain_db": 0.0,
        "pre_gap": 0.08, "post_gap": 0.28,
        "text": "Maaf Mbak, saya disuruh muterin ini.",
        "highlights": ["MUTERIN", "INI"],
    },
    {
        "id": "L12", "beat": "memo_1", "speaker": "bima", "mode": "phone",
        "rate": "+4%", "pitch": "-1Hz", "gain_db": -0.5,
        "pre_gap": 0.10, "post_gap": 0.20,
        "text": "Ri, ini aku yang tadi pagi.",
        "highlights": ["RI", "PAGI"],
    },
    {
        "id": "L13", "beat": "memo_breakup", "speaker": "bima", "mode": "phone",
        "rate": "-4%", "pitch": "-2Hz", "gain_db": 0.0,
        "pre_gap": 0.08, "post_gap": 0.55,  # shocked silence + broken heart!
        "text": "Kita putus, ya.",
        "highlights": ["PUTUS"],
    },
    {
        "id": "L14", "beat": "punchline_bima", "speaker": "bima", "mode": "live",
        "rate": "+2%", "pitch": "+1Hz", "gain_db": 0.5,
        "pre_gap": 0.12, "post_gap": 1.15,  # pen drops & clatters cleanly!
        "text": "Maaf... emang kita pacaran?",
        "highlights": ["PACARAN"],
    },
]

OUTRO_DURATION = 2.0


def spoken_text(text: str) -> str:
    # Ensure Indonesian neural TTS pronounces nickname "Ri" naturally (not "R.I.")
    return re.sub(r"\bRi\b", "Rii", text)


def run_cmd(cmd: list[str], desc: str) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, env=ENV, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"Failed ({desc}): {' '.join(cmd)}\n{r.stderr}")
    return r


def ensure_tts(line: dict) -> tuple[Path, bool]:
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    voice = VOICES[line["speaker"]]
    spoken = spoken_text(line["text"])
    sig = f"v2|{voice}|{line['rate']}|{line['pitch']}|{spoken}"
    h = hashlib.sha256(sig.encode("utf-8")).hexdigest()[:16]
    out = CLIPS_DIR / f"{line['id']}_{line['speaker']}_{line['mode']}_{h}.mp3"
    if out.is_file() and out.stat().st_size > 512:
        return out, True

    tmp = out.with_suffix(".part.mp3")
    cmd = [
        f"{HOMEBREW}/uvx", "edge-tts", "--no-progress",
        f"--voice={voice}",
        f"--rate={line['rate']}",
        f"--pitch={line['pitch']}",
        f"--text={spoken}",
        f"--write-media={tmp}",
    ]
    run_cmd(cmd, f"edge-tts {line['id']}")
    tmp.replace(out)
    return out, False


def process_clip(mp3_path: Path, line: dict, out_wav: Path) -> float:
    # 1. Clean reverse-safe trim + tighten overly long internal punctuation silences (>0.15s)
    # 2. Apply mode-specific vocal warmth / VO / phone voice-memo EQ
    mode = line["mode"]
    gain_db = line["gain_db"]
    # Trim edges and tighten internal pauses only for energetic non-dramatic lines
    tighten = (line["beat"] not in ("twist_mbak", "memo_breakup", "punchline_bima"))
    trim_chain = (
        "silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.02,"
        "areverse,silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.03,areverse"
    )
    if tighten:
        trim_chain += ",silenceremove=stop_periods=-1:stop_duration=0.14:stop_threshold=-38dB"

    if mode == "phone":
        eq_chain = (
            "highpass=f=360,lowpass=f=3400,"
            "equalizer=f=1600:t=q:w=1.2:g=2.8,"
            "acompressor=threshold=-20dB:ratio=3.2:attack=5:release=60,"
            f"volume={gain_db - 1.2}dB"
        )
    elif mode == "vo":
        eq_chain = (
            "highpass=f=85,equalizer=f=220:t=q:w=1.2:g=2.4,"
            "equalizer=f=3000:t=q:w=1.3:g=2.2,"
            f"volume={gain_db}dB"
        )
    else:
        eq_chain = (
            "highpass=f=85,equalizer=f=240:t=q:w=1.2:g=1.4,"
            "equalizer=f=2800:t=q:w=1.3:g=2.2,"
            f"volume={gain_db}dB"
        )

    af = f"{trim_chain},{eq_chain},aresample={SR}"
    run_cmd(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-i", str(mp3_path), "-af", af, "-ac", "1", "-ar", str(SR),
         "-c:a", "pcm_s16le", str(out_wav)],
        f"process {line['id']}",
    )
    with wave.open(str(out_wav), "rb") as wf:
        return wf.getnframes() / float(SR)


def build_caption_chunks(text: str, start: float, end: float, highlights: list[str]) -> list[dict]:
    # Split into punchy 2-4 word TikTok caption chunks proportional to character length
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        # Aim for 2-3 words (or 4 short words)
        take = 3
        if i + 3 < len(words) and sum(len(w) for w in words[i:i+4]) <= 18:
            take = 4
        elif sum(len(w) for w in words[i:i+3]) > 20:
            take = 2
        if len(words) - (i + take) == 1:
            take += 1
        chunk_words = words[i:i+take]
        chunks.append(" ".join(chunk_words))
        i += take

    dur = max(0.25, end - start)
    weights = [max(4, len(c)) for c in chunks]
    total_w = float(sum(weights))
    out = []
    cursor = start
    hi_set = {h.upper() for h in highlights}
    for idx, (c, w) in enumerate(zip(chunks, weights)):
        c_dur = dur * (w / total_w)
        c_end = end if idx == len(chunks) - 1 else (cursor + c_dur)
        # Find first matching highlight word in chunk
        hi_word = ""
        for tok in c.split():
            clean = re.sub(r"[^A-Za-z0-9]", "", tok).upper()
            if clean in hi_set:
                hi_word = clean
                break
        out.append({
            "start": round(cursor, 3),
            "end": round(c_end, 3),
            "text": c,
            "highlight": hi_word,
        })
        cursor = c_end
    return out


def read_mono_samples(wav_path: Path) -> list[float]:
    with wave.open(str(wav_path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    n = len(raw) // 2
    ints = struct.unpack(f"<{n}h", raw)
    return [x / 32768.0 for x in ints]


def main() -> None:
    with tempfile.TemporaryDirectory(prefix=".vo2-", dir=ROOT) as tmpdir:
        tmp = Path(tmpdir)
        processed = []
        cache_hits = 0
        for line in LINES:
            mp3, hit = ensure_tts(line)
            if hit:
                cache_hits += 1
            wav = tmp / f"{line['id']}.wav"
            dur = process_clip(mp3, line, wav)
            processed.append((line, wav, dur))
            print(f"  [{'CACHE' if hit else 'GEN  '}] {line['id']} ({line['speaker']}/{line['mode']}): {dur:.2f}s | {line['text']}")

        # Build exact sequential audio-first timeline!
        cursor = 0.0
        timeline_lines = []
        captions = []
        wipe_start = 0.0
        wipe_end = 0.0
        twist_slam_t = 0.0
        pen_drop_t = 0.0

        for line, wav, dur in processed:
            if line["id"] == "L08":
                wipe_start = cursor
                wipe_end = cursor + line["pre_gap"]
            cursor += line["pre_gap"]
            start = cursor
            end = start + dur
            cursor = end + line["post_gap"]

            if line["id"] == "L08":
                twist_slam_t = end + 0.12
            if line["id"] == "L14":
                pen_drop_t = end + 0.18

            timeline_lines.append({
                "id": line["id"],
                "beat": line["beat"],
                "speaker": line["speaker"],
                "mode": line["mode"],
                "start": round(start, 3),
                "end": round(end, 3),
                "text": line["text"],
                "wav": wav,
            })
            captions.extend(build_caption_chunks(line["text"], start, end, line["highlights"]))

        outro_start = cursor
        total_dur = round(outro_start + OUTRO_DURATION, 2)
        # Snap total_dur to exact 30fps integer frames
        total_frames = int(round(total_dur * FPS))
        total_dur = total_frames / float(FPS)
        total_samples = int(round(total_dur * SR))

        # Mix stereo dialogue buffer + isolated channel energy buffers for 30fps lip-sync
        mix = [0.0] * total_samples
        sari_live_buf = [0.0] * total_samples
        bima_live_buf = [0.0] * total_samples
        phone_buf = [0.0] * total_samples

        # Subtle room hiss bed behind phone voice memo (L12..L13)
        memo_start = next(x["start"] for x in timeline_lines if x["id"] == "L12") - 0.18
        memo_end = next(x["end"] for x in timeline_lines if x["id"] == "L13") + 0.10
        rng_state = 20261229
        pink_b0 = pink_b1 = pink_b2 = 0.0
        s0 = max(0, int(memo_start * SR))
        s1 = min(total_samples, int(memo_end * SR))
        for i in range(s0, s1):
            rng_state = (1664525 * rng_state + 1013904223) & 0xFFFFFFFF
            w = ((rng_state / 4294967296.0) * 2.0 - 1.0)
            pink_b0 = 0.997 * pink_b0 + w * 0.03
            pink_b1 = 0.985 * pink_b1 + w * 0.05
            pink_b2 = 0.950 * pink_b2 + w * 0.07
            env = 1.0
            if i - s0 < int(0.08 * SR):
                env = (i - s0) / (0.08 * SR)
            elif s1 - i < int(0.08 * SR):
                env = (s1 - i) / (0.08 * SR)
            mix[i] += (pink_b0 + pink_b1 + pink_b2) * 0.045 * env

        for item in timeline_lines:
            samples = read_mono_samples(item["wav"])
            offset = int(round(item["start"] * SR))
            for k, val in enumerate(samples):
                idx = offset + k
                if 0 <= idx < total_samples:
                    mix[idx] += val
                    if item["mode"] == "live" and item["speaker"] == "sari":
                        sari_live_buf[idx] = max(sari_live_buf[idx], abs(val))
                    elif item["mode"] == "live" and item["speaker"] == "bima":
                        bima_live_buf[idx] = max(bima_live_buf[idx], abs(val))
                    elif item["mode"] == "phone":
                        phone_buf[idx] = max(phone_buf[idx], abs(val))

        # Write raw mono WAV -> polish stereo 48kHz PCM via ffmpeg
        raw_mono = tmp / "dialogue_raw.wav"
        with wave.open(str(raw_mono), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            clamped = [max(-32767, min(32767, int(x * 32767.0))) for x in mix]
            wf.writeframes(struct.pack(f"<{len(clamped)}h", *clamped))

        run_cmd(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-i", str(raw_mono),
             "-af", "acompressor=threshold=-18dB:ratio=2.5:attack=6:release=70,alimiter=limit=-1.5dB:level=false,pan=stereo|c0=c0|c1=c0",
             "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", "-map_metadata", "-1",
             str(DIALOGUE_WAV)],
            "polish dialogue wav",
        )

        # Compute smoothed 30fps lip-sync CSV
        def frame_envelopes(buf: list[float]) -> list[float]:
            spf = SR / float(FPS)
            raw_e = []
            for f in range(total_frames):
                a = int(round(f * spf))
                b = min(total_samples, int(round((f + 1) * spf)))
                if b <= a:
                    raw_e.append(0.0)
                    continue
                rms = math.sqrt(sum(buf[j] * buf[j] for j in range(a, b)) / float(b - a))
                raw_e.append(rms)
            mx = max(raw_e) if raw_e else 0.0
            if mx < 1e-4:
                return [0.0] * total_frames
            # Gentle normalization + 1-pole smooth for organic mouth opening
            norm = [min(1.0, (v / (mx * 0.72)) ** 0.78) for v in raw_e]
            sm = []
            prev = 0.0
            for v in norm:
                v = 0.0 if v < 0.04 else v
                cur = prev * 0.32 + v * 0.68
                sm.append(cur)
                prev = cur
            return sm

        e_sari = frame_envelopes(sari_live_buf)
        e_bima = frame_envelopes(bima_live_buf)
        e_phone = frame_envelopes(phone_buf)

        csv_lines = ["frame,sari_live,bima_live,phone_audio"]
        for f in range(total_frames):
            csv_lines.append(f"{f},{e_sari[f]:.3f},{e_bima[f]:.3f},{e_phone[f]:.3f}")
        LIPSYNC_CSV.write_text("\n".join(csv_lines) + "\n", encoding="utf-8")

        # Export timeline JSON (strips Path objects)
        by_id = {x["id"]: x for x in timeline_lines}
        timeline_doc = {
            "fps": FPS,
            "total_frames": total_frames,
            "duration_s": round(total_dur, 4),
            "markers": {
                "hook_start": 0.0,
                "hook_twist": by_id["L02"]["start"],
                "tease_start": by_id["L03"]["start"],
                "tease_bima": by_id["L04"]["start"],
                "stakes_start": by_id["L05"]["start"],
                "banter_start": by_id["L06"]["start"],
                "banter_bima": by_id["L07"]["start"],
                "wipe_start": round(wipe_start, 3),
                "click1": round(wipe_start + 0.52, 3),
                "click2": round(wipe_start + 0.70, 3),
                "water_start": round(wipe_start + 0.85, 3),
                "wipe_end": round(wipe_end, 3),
                "montage_start": by_id["L08"]["start"],
                "montage_end": by_id["L08"]["end"],
                "twist_slam": round(twist_slam_t, 3),
                "mbak_start": by_id["L09"]["start"],
                "hope_start": by_id["L10"]["start"],
                "cold_phone_start": by_id["L11"]["start"],
                "memo_start": by_id["L12"]["start"],
                "breakup_start": by_id["L13"]["start"],
                "breakup_end": by_id["L13"]["end"],
                "punchline_start": by_id["L14"]["start"],
                "punchline_end": by_id["L14"]["end"],
                "pen_drop": round(pen_drop_t, 3),
                "outro_start": round(outro_start, 3),
            },
            "lines": [
                {k: v for k, v in item.items() if k != "wav"}
                for item in timeline_lines
            ],
            "captions": captions,
        }
        TIMELINE_JSON.write_text(json.dumps(timeline_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\n[DONE] E01-TikTok-V2 Audio-First Timeline: {total_dur:.2f}s ({total_frames} frames @ {FPS}fps), cache_hits={cache_hits}/{len(LINES)}")
        print(f"  Dialogue WAV : {DIALOGUE_WAV}")
        print(f"  LipSync CSV  : {LIPSYNC_CSV}")
        print(f"  Timeline JSON: {TIMELINE_JSON}")


if __name__ == "__main__":
    main()
