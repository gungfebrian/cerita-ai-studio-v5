---
name: tiktok-block3d-shorts
description: Produce viral, fast-paced 9:16 stylized beveled-block 3D animated shorts (ATM of @yan_animation3 / #kacaurus & @lixx_lab) with glossy vinyl toon shading, inverted-hull black ink outlines, 2D anime/chibi facial expressions, comic emotion FX, kinetic TikTok subtitles, expressive Indonesian voiceover, and zero-leak Apple Silicon Metal rendering.
---

# TikTok Block-3D Animated Shorts Production Skill

*(Written in English for token efficiency during planning and coding; all scripts, dialogue, subtitles, and user communication remain in natural spoken Indonesian unless requested otherwise.)*

## 1. Core Philosophy (Measured Numbers, Not Opinions)

Derived from forensic reverse-engineering of viral Indonesian 3D shorts (`@yan_animation3` 2.2M views / `#kacaurus`, `@lixx_lab` 595K views) combined with `claude-animated-shorts` and `rea-video`:

1. **Story & Hook First (0.0–2.5s Rule):** Open with a crisp 1-sentence paradox or world-rule hook at frame 1–4. Zero intros, zero logos, zero vague riddles. The viewer must understand the premise and stakes within 3 seconds.
2. **Fast TikTok Pacing:** Target **28–45 seconds** per episode, **2.5–3.2 s average shot length**, **3.4–4.2 spoken words/s**, and **< 0.25 s** dead gap between conversational lines (except intentional 0.5–1.0 s *dramatic silence* right before a twist).
3. **ATM (*Amati-Tiru-Modifikasi*) Visual Identity — "Soft-Block Vinyl Toon 3D":**
   - **Proportions:** Big chamfered rounded-block head (`1.0w × 0.86h × 0.78d`), compact rounded-block torso (`0.78w × 0.84h`), chunky short beveled arms with rounded mitten hands (eliminates finger clipping permanently!), stubby rounded legs + blocky shoes.
   - **Signature Modification:** Adapt palette, hair silhouette blocks, and wardrobe details to the story's world (e.g. Pulau Lamat coastal terracotta, faded indigo + hand-stitched orange patch, weathered turquoise timber, chalk-white salt).
   - **Glossy Vinyl + Ink Outlines:** High `clearCoat` (`0.80–0.88`, `clearCoatRoughness 0.14`) for bright specular bevel bands + **inverted-hull back-face black ink outlines (`#1B1418`, `cullMode = .front`)** on every 3D mesh + shallow DOF background blur.
   - **2D Expressive Face Plane:** Crisp transparent 2D anime/chibi face textures on the front of the 3D head block (oval pink cheek blush, twin catchlights, `^ ^` smug eyes, giant `O O` shock eyes, watery sad eyes, 3-frame blinks, audio-driven 4-stage mouth shapes).
4. **Alive Motion & Comic FX:**
   - Spring-physics **squash & stretch** (`overshoot 0 → 1.18 → 1.0`) on reactions, bounces, and entrances.
   - Continuous subtle camera motion on every shot (push-in zoom, snap cut, 6-frame impact shake kick on shocks).
   - 2D screen-space comic sprites with elastic pop-in: `!`, `? ? ?`, `💧`, `♥`, `✦`, `💔`, radial white manga speed-lines, live HUD timer/badges, and bold black-stroked white kinetic subtitles (2–4 words per chunk, highlighted gold/coral keywords).
5. **Expressive Audio & TikTok Mix:**
   - Natural conversational Indonesian (slang/cadence people actually speak: *"Bayangin"*, *"tuh"*, *"lah"*, *"nih"*, *"sok-sokan"*) delivered briskly (`+12%` to `+18%` tempo) with per-line emotional pitch/rate shaping.
   - Layer tactile **cartoon + cinema SFX** (pops, chimes, whooshes, record-scratch/vinyl-stop, story foley, sub-boom) over dynamic ducked music (`-18` to `-22 dB` under speech) and **complete dead silence** on emotional twist beats.
   - Master at **48 kHz stereo, `-15.0 LUFS` integrated, `-1.0 dBTP` true peak**, mono-compatible for phone speakers.

## 2. Strict RAM Lifespan, Anti-Leak & Zero-Waste Rules (Apple Silicon 24 GB)

1. **Static Pre-Allocation:** Allocate exactly 1 GPU color texture, 1 depth texture, and 1 CPU pixel buffer outside the frame loop; wrap every frame in `autoreleasepool`.
2. **Serialized Heavy Compute:** Run **strictly 1** local render/encode process at a time, wrapped in `render_guard.py` (`--rss-mib 2048 --min-free-gib 15 --timeout 300`).
3. **Zero Intermediate Frame Dumps:** Pipe raw BGRA directly into `ffmpeg` (`stdout -> stdin`) with `-map_metadata -1` (zero local path/device metadata leaks).
4. **SHA-256 Caching Everywhere:** Cache compiled binaries, individual TTS line clips, and episode renders by input hash so edits only recompute changed pieces.
5. **Keyframe QA Before Full Render:** Always render a 3×2 or 4×3 contact sheet first, visually verify zero clipping/glitches, and only then run the full 30 fps render.

## 3. End-to-End 7-Step Workflow

1. **Reverse-Engineer Reference (`Helium`):** Download reference short, measure cut timestamps (`ffmpeg select=gt(scene,0.28)`), loudness (`ebur128`), shot lengths, outline/color metrics, and FX timing. See `references/REVERSE-ENGINEERING-TIKTOK.md`.
2. **Script & Hook (`Neon`):** Write 28–40 s Indonesian spoken script with 10–12 snappy beats (~2.8 s avg), explicit 0–2.5 s hook, and cliffhanger outro.
3. **Voiceover & 30 fps Lip-Sync (`Neon`):** Synthesize expressive Indonesian clips (SHA-256 cached), trim silences cleanly, apply phone/VO EQ where needed, assemble 48 kHz dialogue WAV, and export 30 fps `lipsync.csv`.
4. **SFX + Ambience + Dynamic Music (`Neon`):** Generate procedural cartoon/cinema SFX + dynamic romantic/comic underscore with dead-silence twist drops, and master to `-15.0 LUFS / -1.0 dBTP`.
5. **Stylized Block-3D Engine (`Neon`):** Build/update modular Swift+Metal+SceneKit engine with inverted-hull outlines, 2D expression bank, spring squash-and-stretch, comic FX overlay, kinetic subtitles, and 30 fps audio lip-sync.
6. **Visual Contact-Sheet QA (`Neon`):** Render representative keyframes across all beats, inspect for zero clipping, clear framing, readable props/captions, and fix any visual defect before full render.
7. **Guarded Final Render & AV Audit (`Neon`):** Render 30 fps MP4 + single-pass AAC mux under `render_guard.py`, inspect final video+audio directly, verify flat RSS & zero metadata leaks.

## 4. Model Routing & Agent Team (`agents/TEAM-SETUP.md`)

- **Use `Gemini Helium` (fast/efficient)** for web research, reference video measurement, licensing audits, and fact-checking.
- **Use `Gemini Neon` (high creative/coding quality)** for scriptwriting, 3D Swift/Metal engine coding, animation choreography, expressive voiceover, SFX/music DSP, and visual AV QA.
- **Exclusive File Ownership:** Never let two parallel subagents edit the same file. Split by module (`Textures/Faces`, `BlockRig`, `World/Props`, `EpisodeDirector`, `Voice`, `SFX/Music`).
