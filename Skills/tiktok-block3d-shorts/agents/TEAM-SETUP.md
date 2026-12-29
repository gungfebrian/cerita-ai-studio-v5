# Multi-Agent Studio Setup (`tiktok-block3d-shorts`)

Strict separation of **Research (`Helium`)** vs **Creative & Engineering (`Neon`)**, with **exclusive file ownership** (no two agents edit the same file simultaneously) and **serialized heavy local compute** (1 render job at a time under `render_guard.py`).

## Agent Roster & Model Routing

| Role | Model Tier | Exclusive Ownership | Output Contract |
|---|---|---|---|
| **1. Reference & Open-Source Scout** | `Gemini Helium (High)` | `Audio/Riset-*.md`, `references/*.md` | Measured cut rhythm, loudness, palette hex, open-source licenses & benchmarks (never downloads giant models blindly) |
| **2. TikTok Story & Hook Writer** | `Gemini Neon (High)` | `E0X/Naskah-TikTok.md`, `E0X/ID-TikTok.srt` | 28–40 s punchy spoken Indonesian script, 0–2.5 s paradox/rule hook, 10–12 beats (~2.8 s avg), cliffhanger outro |
| **3. Expressive Voice-Over & Lip-Sync Producer** | `Gemini Neon (High)` | `Audio/Voice/*` | SHA-256 cached fast conversational Indonesian clips, phone/VO EQ, 48 kHz dialogue WAV, exact 30 fps `lipsync.csv` |
| **4. TikTok SFX, Foley & Music Composer** | `Gemini Neon (High)` | `Audio/SFX/*`, `Audio/Music/*`, `Audio/Mix/*` | Cartoon pops/whooshes/chimes + story foley + dynamic ducked underscore + dead-silence twists, `-15.0 LUFS / -1.0 dBTP` |
| **5. Block-3D Rig & Face Expression Engineer** | `Gemini Neon (High)` | `EngineV2/FaceAndFX.swift`, `EngineV2/BlockCharacterRig.swift` | Inverted-hull black outlines, glossy vinyl PBR, 0-clipping mitten hands, 10+ 2D anime/chibi expressions, comic FX & kinetic captions |
| **6. Block-3D World & Episode Director** | `Gemini Neon (High)` | `EngineV2/BlockWorld.swift`, `EngineV2/Episode01TikTok.swift` | Stylized Pulau Lamat kiosk/salt/bench/props, 2.8 s cut cadence, squash-and-stretch spring physics, camera punch-ins & shake kicks |
| **7. Coordinator & Visual/Audio QA Lead** | Coordinator (`Neon`) | `Main.swift`, `render_pipeline.py`, `AGENTS.md` | Compiles once, runs keyframe contact sheet QC, executes serialized guarded 30 fps render + mux, audits final AV & RAM logs |

## Rules Enforced Across All Agents
1. **Zero Data Leak:** 100% local rendering, `-map_metadata -1`, auto-cleaned temporary directories, original source files untouched.
2. **Zero Wasted Compute:** SHA-256 caching for Swift binary, TTS clips, and episode outputs; keyframe QC before full 30 fps render.
3. **RAM Lifespan Guard (Mac 24 GB):** All heavy builds/renders run sequentially through `render_guard.py --rss-mib 2048 --min-free-gib 15`.
