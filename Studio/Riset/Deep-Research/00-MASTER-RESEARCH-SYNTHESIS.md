# Master Desk Research Synthesis & Production-Ready Redesign Blueprint (`01R · Empat Menit`)

**Date:** 29 December 2026 · **Scope:** End-to-end shift from Prototype → Production-Ready Vertical 3D Cinema  
**Language Strategy:** Token-efficient English for studio rules, research, and AI director specs; natural spoken Indonesian for dialogue, captions, and user communication.

---

## 1. Research Dossier Index (`Studio/Riset/Deep-Research/`)

| # | Dossier | Core Production Problem Solved |
|---|---|---|
| **01** | [Vertical Cinematography & Camera Grammar](01-Vertical-Cinematography-and-Camera-Grammar.md) | Replaces static/flat camera cuts with vertical 9:16 film grammar: Z-axis depth staging, Low/High/Dutch psychology, Egizii (2018) L→R vs R→L lateral movement, Hitchcock Dolly Zoom math $f(t)=f_0(d(t)/d_0)$, J/L-cut audio bridges, and a 16-row executable Director Cheat-Sheet. |
| **02** | [Lighting, Color Scripting & Living 3D Worlds](02-Lighting-Color-Atmosphere-and-Living-Worlds.md) | Replaces flat plastic lighting with Blain Brown linear Key:Fill ratios (`2.5:1` comedy → `4:1` romance → `7:1` heartbreak), colored shadows (never `#000000`), eye catchlight soul cues, Pulau Lamat Pixar Color Script, atmospheric motion (salt dust, cloud gobos, wind sway), and Disney 12 Principles + peer-reviewed blink/saccade/FACS micro-acting. |
| **03** | [Vertical Film Psychology & Double-Hook Narrative Arc](03-Vertical-Film-Psychology-and-Narrative-Arc.md) | Grounds viral hook-in in peer-reviewed science: Loewenstein (1994) Information-Gap, Ghibellini & Meier (2025) Ovsiankina ~67% resumption urge, Schultz (1997) / Zillmann Excitation Transfer, Sweller Cognitive Load, and Jayanti (2026, BRIN) Indonesian microdrama data (`Status + Relational` = 55.6%). Formalizes the **6-Beat 40–42s Double-Hook Curve** (with explicit **`Peredaan` / exhale** before the second rising cliffhanger spike!). |
| **04** | [Viral Channels & Authentic Original 3D Character Design](04-Viral-AI-3D-Channels-and-Authentic-Character-Design.md) | Audits 10 real consistent channels (`@kacaurus`, `@zackdfilms`, `@NutshellAnimations`, `@DannoDraws`, `@RicksClips3000`, Tekotok, Dalang Pelo, Tahilalats, Vernalta). Proves *why cloning square heads fails IP & romance* (Kindchenschema + Pop Mart FY24–25 RMB 37.12B IP proof) and selects **Option C × A: "Coastal Designer-Vinyl 3D"** (92.9/100) — organic ovoid/pear head with soft cheeks, cute button nose, matte-satin vinyl skin, matte cloth contrast, recessed glossy eye domes, and zero-clipping mitten+thumb hands. |
| **05** | [Indonesian Expressive Voice & Open-Source TTS](05-Indonesian-Voice-OpenSource-and-Expressive-Acting.md) | Solves robotic Indonesian female TTS with verified 2026 open-source & hybrid stacks: **`openbmb/VoxCPM2`** (Apache-2.0, **native Indonesian 48 kHz**, MLX ~2.3–3.2 GB RAM), **`ldeeptech/orpheus-3b-indonesian-lora`** (`<laugh>`, `<sigh>`, `<gasp>`), **`Plachtaa/seed-vc` / `RVC-MLX`** (1-person acting take → voice conversion!), and **`gemini-3.8-flash-tts`** (~$0.01/ep cloud benchmark). |
| **06** | [Target Audience Personas & Executable Script System](06-Target-Audience-Personas-and-Copywriting-System.md) | Defines 4 data-grounded Indonesian personas (**P1 Nadia** primary beachhead, **P2 Raka** detective amplifier, **P3 Dinda** mute-first floor, **P4 Fajar & Sinta** dark-social couple shares), audits V2's fatal comedy-vs-tragedy collision, and defines **`director-md/1.0`** — an unambiguous AI-executable Markdown script format specifying every `[PAUSE]`, `[CAMERA]`, `[LIGHTING]`, `[ACTING]`, `[PROSODY]`, and `[OPEN LOOP]`. |

---

## 2. Core Strategic Decisions to Confirm Before Phase 2 (Rebuilding `.md` Files & Production Pipeline)

### Decision 1 — Target Audience Focus
- **Primary Beachhead (`P1 · Nadia`, F 20–26, late-night scroll):** Hooked by relational sacrifice/micro-betrayal + authentic bittersweet romance (zero *sinetron* cheese, zero cartoon slapstick on heartbreak beats!).
- **Secondary Viral Amplifier (`P2 · Raka`, M 21–28):** Hooked by crisp speculative world rules & visual clues (`04:01`, `16:40` envelope stamp, 12 receipts) — drives comment-section detective theories & rewatches.
- **Hard Quality Floor (`P3 · Dinda`, Mute-First):** Video must pass the **0% Volume Test** (story legible with sound OFF via visual acting, props, and clean subtitles).

### Decision 2 — Authentic Original Character Style (Eliminating Square Clone Heads!)
- **Recommended Winner (92.9/100): "Coastal Designer-Vinyl 3D" (Pop Mart / Nendoroid-Scale × Tactile Stop-Motion Clay)**
  - **2.9–3.1 heads tall**, **organic softly tapered ovoid/pear head** (ZERO 90° box corners!), soft lower cheek fullness, **sculpted small button nose** (so 3/4 & side romantic profiles look genuinely charming!), recessed glossy eye domes with light-linked twin catchlights (dimmed/lowered on heartbreak!), sculpted layered hair silhouettes, satin-matte vinyl skin (`roughness 0.44`) vs matte coastal cotton shirts (`roughness 0.88`), and **rounded mitten-plus-thumb hands** (0% clipping!).
  - **Tone Discipline:** Keep light cartoon sparkles/warmth ONLY in Act 1 comedy; **STRICTLY BAN** slapstick SFX (`record-scratch`, `O O` bug eyes, `💧`, manga speed-lines) on heartbreak beats — replace with **real cinema grammar** (Hitchcock Dolly Zoom / slow push-in, Rembrandt cool shadow shift, dimmed eye catchlight, `0.45s` dead-silence beat, quiet trembling breath!).

### Decision 3 — Solving the Indonesian Female Voice ("Suara Cewek")
Pick 1 of 3 concrete audition tracks before production:
1. **Track A (100% Free Local Open-Source on Mac M5 24 GB — Recommended First Test):** Audition **`openbmb/VoxCPM2`** (Apache-2.0, native Indonesian 48 kHz via `mlx-audio`, ~2.3–3.2 GB RAM) + **`ldeeptech/orpheus-3b-indonesian-lora`** (`<laugh>`, `<sigh>`, `<gasp>`).
2. **Track B (Highest Acting Realism, 100% Local Free):** **Human rough voice acting → `Plachtaa/seed-vc` / `RVC-MLX`** voice conversion (100% natural Indonesian pauses, breath, laughter, and voice cracks!).
3. **Track C (Ultra-Low-Cost Pro Cloud Benchmark, ~$0.01/ep):** **`gemini-3.8-flash-tts`** (native Indonesian with `<laugh>`/`<sigh>`/`<whisper>` inline emotion tags) or **ElevenLabs Eleven v3** (paid commercial tier only when monetizing).

### Decision 4 — Restructuring `.md` Files & Agents (Next Phase Order)
1. **Upgrade `Peran/*.md` & `Skills/`** using all 6 research dossiers (`Kamera.md` ← Dossier 01, `Animator3D.md` ← Dossiers 02 & 04, `Penulis.md` + `Hook.md` ← Dossiers 03 & 06, `Suara.md` ← Dossier 05).
2. **Rewrite `01R-Empat-Menit/E01` in `director-md/1.0` format** (~40–42s **Double-Hook Curve**: `0–3s` crystal-clear Hook → Question → Warmth/Comedy → Escalation → Climax → **`Peredaan` exhale** → **Rising Re-Hook Cliffhanger**!) with explicit `[PAUSE]`, `[CAMERA]`, `[LIGHTING]`, `[ACTING]`, and `[AUDIO]` blocks.
3. **Run Blind Voice Audition (3 beats: Comedy / Warmth / Heartbreak)** for Sari & Bima before locking audio.
4. **Build Production-Ready "Coastal Designer-Vinyl 3D" Engine** (organic sculpted ovoid head, real Dolly Zoom & camera grammar, Blain Brown lighting & Pulau Lamat Color Script, Disney 12 Principles anticipation/follow-through/eye-saccades, zero-leak `render_guard.py`) → Keyframe 5-Angle Silhouette & Mood QC → Render E01 Production Cut!
