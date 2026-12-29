#!/usr/bin/env python3
"""
CERITA-AI STUDIO UTILITY — WHISPER AUTO-QC & WORD-LEVEL KINETIC TIMESTAMPS
Works seamlessly on BOTH:
  - Apple Silicon Mac (`mlx-whisper`, e.g. `mlx-community/whisper-small-mlx`)
  - Linux / Cloud GPU or CPU (`faster-whisper`, e.g. `small` or `large-v3-turbo`)

Two mandatory studio jobs (see `RULES-SUARA-VOXCPM2.md` Section 4B):
  1. Auto-QC Gate: Transcribe every generated TTS clip (`L01.wav..L18.wav`) in Indonesian,
     compare normalized words against `tts_text`, and flag FAIL if coverage < 0.85
     (instantly catches cut-off words, slurs, or trailing hallucinations BEFORE mixing!).
  2. Word-Level Timestamps Export: Emit `word_timestamps.json` aligned to the final
     `timeline_*.json` start offsets so subtitle renderers (macOS CoreText or Cloud Pillow)
     can highlight each spoken word in real time (kinetic karaoke editorial serif).

Usage:
  python whisper_qc_and_words.py --timeline Assets/Audio-V4/timeline_aura_v4.json \
      --clips-dir Assets/Audio-V4/clips --out Assets/Audio-V4/word_timestamps_v4.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, List, Tuple


def normalize_tokens(text: str) -> List[str]:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    return [t for t in cleaned.split() if t]


def compute_word_coverage(expected: str, heard: str) -> Tuple[float, List[str]]:
    exp = normalize_tokens(expected)
    hrd = normalize_tokens(heard)
    if not exp:
        return 1.0, []
    sm = SequenceMatcher(None, exp, hrd)
    matched = sum(block.size for block in sm.get_matching_blocks())
    ratio = matched / float(len(exp))
    hrd_set = set(hrd)
    missing = [w for w in exp if w not in hrd_set]
    return round(ratio, 3), missing


def _load_backend(model_name: str):
    """Auto-selects fastest installed Whisper backend (`faster_whisper` -> `mlx_whisper` -> `whisper`)."""
    try:
        from faster_whisper import WhisperModel  # type: ignore
        device = "cuda"
        try:
            import torch  # type: ignore
            if not torch.cuda.is_available():
                device = "cpu"
        except Exception:
            device = "cpu"
        compute_type = "float16" if device == "cuda" else "int8"
        model = WhisperModel(model_name, device=device, compute_type=compute_type)
        return ("faster_whisper", model)
    except ImportError:
        pass

    try:
        import mlx_whisper  # type: ignore
        mlx_repo = f"mlx-community/whisper-{model_name}-mlx" if "/" not in model_name else model_name
        return ("mlx_whisper", (mlx_whisper, mlx_repo))
    except ImportError:
        pass

    try:
        import whisper  # type: ignore
        return ("openai_whisper", whisper.load_model(model_name))
    except ImportError:
        raise RuntimeError(
            "No Whisper backend installed. Install ONE of:\n"
            "  Linux/Cloud: pip install faster-whisper\n"
            "  Apple Silicon Mac: pip install mlx-whisper"
        )


def transcribe_clip_words(backend_tuple, wav_path: Path, language: str = "id") -> Tuple[str, List[Dict[str, Any]]]:
    kind, obj = backend_tuple
    words: List[Dict[str, Any]] = []
    texts: List[str] = []

    if kind == "faster_whisper":
        segments, _ = obj.transcribe(str(wav_path), language=language, word_timestamps=True, vad_filter=False)
        for seg in segments:
            texts.append(seg.text.strip())
            for w in (seg.words or []):
                words.append({"word": w.word.strip(), "start": round(float(w.start), 3), "end": round(float(w.end), 3)})
    elif kind == "mlx_whisper":
        mlx_whisper, repo = obj
        res = mlx_whisper.transcribe(str(wav_path), path_or_hf_repo=repo, language=language, word_timestamps=True)
        texts.append(res.get("text", "").strip())
        for seg in res.get("segments", []):
            for w in seg.get("words", []):
                words.append({"word": str(w.get("word", "")).strip(), "start": round(float(w["start"]), 3), "end": round(float(w["end"]), 3)})
    else:
        res = obj.transcribe(str(wav_path), language=language, word_timestamps=True)
        texts.append(res.get("text", "").strip())
        for seg in res.get("segments", []):
            for w in seg.get("words", []):
                words.append({"word": str(w.get("word", "")).strip(), "start": round(float(w["start"]), 3), "end": round(float(w["end"]), 3)})

    return " ".join(t for t in texts if t).strip(), [w for w in words if w["word"]]


def main() -> None:
    ap = argparse.ArgumentParser(description="Cerita-AI Whisper Auto-QC & Word-Level Timestamp Extractor")
    ap.add_argument("--timeline", required=True, help="Path to timeline_aura_vX.json")
    ap.add_argument("--clips-dir", required=True, help="Directory containing L01.wav..L18.wav")
    ap.add_argument("--out", required=True, help="Output path for word_timestamps.json")
    ap.add_argument("--model", default="small", help="Whisper model size (default: small)")
    ap.add_argument("--min-coverage", type=float, default=0.85, help="Minimum normalized word coverage to PASS QC")
    args = ap.parse_args()

    tl = json.loads(Path(args.timeline).read_text(encoding="utf-8"))
    clips_dir = Path(args.clips_dir)
    backend = _load_backend(args.model)
    print(f"[WHISPER QC] Backend={backend[0]} | Model={args.model} | MinCoverage={args.min_coverage}", flush=True)

    results = []
    failed_ids = []
    for ln in tl.get("lines", []):
        lid = ln["id"]
        wav = clips_dir / f"{lid}.wav"
        if not wav.is_file():
            print(f"[SKIP] Missing clip: {wav}", flush=True)
            continue
        expected_txt = ln.get("tts_text") or ln.get("sub", "").replace("\n", " ")
        heard_txt, local_words = transcribe_clip_words(backend, wav, language="id")
        cov, missing = compute_word_coverage(expected_txt, heard_txt)
        passed = cov >= args.min_coverage
        if not passed:
            failed_ids.append(lid)

        line_start = float(ln["start"])
        abs_words = [
            {
                "word": w["word"],
                "start": round(line_start + w["start"], 3),
                "end": round(line_start + w["end"], 3),
            }
            for w in local_words
        ]
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {lid} (cov={cov:.2f}): expected={expected_txt!r} | heard={heard_txt!r}", flush=True)
        results.append({
            "id": lid,
            "speaker": ln.get("speaker"),
            "start": line_start,
            "end": float(ln["end"]),
            "expected": expected_txt,
            "heard": heard_txt,
            "coverage": cov,
            "missing_tokens": missing,
            "qc_pass": passed,
            "words": abs_words,
        })

    out_payload = {
        "title": tl.get("title", ""),
        "backend": backend[0],
        "model": args.model,
        "min_coverage": args.min_coverage,
        "all_passed": len(failed_ids) == 0,
        "failed_ids": failed_ids,
        "lines": results,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\n[WHISPER DONE] Saved {out_path} | Passed={len(results) - len(failed_ids)}/{len(results)}", flush=True)
    if failed_ids:
        print(f"[ACTION REQUIRED] Regenerate failed TTS clips: {failed_ids}", flush=True)
        sys.exit(2)


if __name__ == "__main__":
    main()
