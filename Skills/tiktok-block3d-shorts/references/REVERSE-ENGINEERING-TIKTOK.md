# Forensic Reverse-Engineering: Viral Indonesian Block-3D TikTok Shorts

Measured directly from downloaded reference MP4s (`ffprobe`, `ffmpeg` scene-cut detection, `ebur128` loudness analysis, and frame-by-frame visual inspection).

---

## 1. Reference #1 — `@yan_animation3` (`#kacaurus`, 2.2M Views · 170K Likes · 160K Shares)

| Metric | Measured Value | Production Takeaway |
|---|---:|---|
| Resolution & FPS | `720×1280` · 9:16 · **30 fps** | Render native 30 fps for snappy comic motion |
| Total Duration | `51.62 s` (18 distinct shots) | Keep tight episodes around **30–45 s** |
| **Average Shot Length** | **`2.87 s`** (cuts at `2.67, 5.60, 8.70, 10.10, 12.70, 15.90, 18.97, 22.20, 25.90, 28.80, 31.80, 34.60, 37.40, 40.00, 42.80, 45.40, 48.37 s`) | **Cut or snap-reframe every 2.5–3.2 seconds!** Zero static 10-second holds |
| Opening Hook | `0.0–2.6 s` ("Jangan tidur dengan memakai sempak di kepala!") | Paradox/rule hook in sentence 1, frame 1 — zero intro |
| Loudness / Dynamics | `-20.5 LUFS`, `LRA 2.3 LU` (tight, punchy) | Master at `-15.0 LUFS / -1.0 dBTP` for clear phone playback |
| Ending Card | `48.4–51.6 s` circular avatar badge + bold gold **`TAMAT`** | End with a crisp 1.5–2.0 s emblem card + Part 2 cliffhanger |

### Visual & Shader Anatomy (Measured from `yan_6.5.png`, `yan_16.0.png`, `yan_35.5.png`)
1. **Geometry:** Chamfered rounded boxes (`chamfer ≈ 18–24%` of side length). Head is larger than torso (`headW ≈ 1.25 × torsoW`), short blocky arms end in rounded-cube mitten hands (zero thin fingers → **0% clipping**).
2. **Shader & Lighting:** Glossy vinyl/plastic toon finish (`clearCoat` specular band catching bright warm white rim highlight along every rounded bevel), warm key light + soft purple-blue/warm-brown shadow contrast, shallow DOF blur on background room/props.
3. **Outlines:** Crisp dark espresso-black ink outline (`#1B1418`, ~3–4 px visual weight) around every silhouette edge and limb junction — achieved cheaply and deterministically in Metal/SceneKit via **inverted-hull back-face extrusion** (`cullMode = .front`).
4. **2D Expressive Face Plane:** Painted cleanly with transparent background right onto the front of the 3D head block:
   - Soft oval pink cheek blushes (`#F299A0`, opacity ~0.8) on every expression.
   - Expressive high-contrast eyes: glossy brown ovals with white twin highlights, curved closed `u u` / `^ ^`, furrowed narrow angry eyes, and **giant white shock circles with pinpoint pupils (`O O`)**.
   - Crisp 2D mouth curves & open-oval speech shapes.
5. **2D Comic Emotion FX Sprites:** Floating yellow `? ? ?`, red `!` box, blue sweat drop `💧`, green stink waves, floating `...`, glowing pink hearts `♥`, golden 4-point sparkles `✦`, and **radial white manga speed lines** framing the screen edges on shock beats.
6. **Subtitles:** Centered lower-middle (`y ≈ 70–78%`), bold rounded white sans with thick black outline stroke (`~6–8 px`), 2–4 words per chunk, zero dark rectangular box obscuring the character!

---

## 2. Reference #2 — `@lixx_lab` (595K Views · 36.8K Likes)

| Metric | Measured Value | Production Takeaway |
|---|---:|---|
| Resolution & FPS | `720×1280` · 9:16 · **30 fps** | Matches TikTok standard |
| Loudness / Peak | `-17.8 LUFS`, `LRA 3.3 LU`, `-0.8 dBFS` | Energetic, compressed vocal presence |
| Vocal Pacing | Fast conversational Indonesian (`~3.8 words/s`, casual `"gua/lu"`, `"sini gua ajarin"`, zero dead air) | Write real spoken Indonesian + brisk `+14–18%` tempo |
| Kinetic Captions | Active keyword highlight pill (red/coral `#E83B3B` or gold `#FFD447`) synchronized tightly with speech | Highlight emotional/hook keywords in gold or coral |
| Audio Polish | Crisp UI chimes, pop SFX, whooshes, confetti pop, upbeat light background loop ducked under voice | Layer tactile cartoon pops/whooshes/chimes on every beat & FX pop |

---

## 3. Open-Source Stack Comparison & Integration Plan

| Layer | Evaluated Open-Source Options | Selected for Our Mac M5 24 GB Pipeline |
|---|---|---|
| **3D Engine & Toon Shader** | Three.js/Remotion (`claude-animated-shorts`), Blender headless, Native **Swift + Metal + SceneKit** | **Native Swift + Metal + SceneKit** (compiles once in 9s, renders 30 fps at **100+ fps** and **~200–350 MiB RAM**, zero Chrome/Remotion temp bloat, supports inverted-hull outlines + glossy clearcoat PBR + DOF natively!) |
| **Indonesian Voiceover** | `grandhigh/Chatterbox-TTS-Indonesian` (Apache-2.0 — auditioned, vocoder metallic), `Qwen3-TTS-12Hz` (no native Indonesian in base config; 1-speaker community fork), `edge-tts` (`id-ID-GadisNeural` / `id-ID-ArdiNeural`) | **Fast Conversational Neural TTS** (`edge-tts` at `+14%..+18%` with conversational slang, per-line pitch/rate acting, micro-pause tightening, warm vocal EQ + phone bandpass EQ, SHA-256 cached; *architecture stays swappable for human Indonesian actors or commercial APIs before monetization*) |
| **SFX, Ambience & Music** | Freesound CC0 (`Riset-Audio-TikTok.md`) + **Compiled C++17 Physical-Modeling DSP** (`gen_sfx.cpp` / `gen_music.cpp`) + `ffmpeg` mastering | **C++17 DSP + FFmpeg** (<30 MiB RAM, 1s render, 100% original copyright-free cartoon pops/whooshes/boings/chimes + story foley + indie acoustic guitar/felt piano + sidechain ducking + `-15.0 LUFS` mastering) |
| **Video QA & RAM Guard** | `work/guard/render_guard.py` + `short_qa.py` (`claude-animated-shorts`) + direct multimodal AV inspection | **`render_guard.py`** (`<= 2048 MiB`, zero orphans) + keyframe contact sheets + direct frame+audio inspection |
