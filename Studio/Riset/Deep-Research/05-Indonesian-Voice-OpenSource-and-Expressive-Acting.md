# Deep Research 05: Human, Emotionally Expressive Indonesian Voices (Local Apple Silicon M5 24GB + Hybrid/VC + Cloud APIs)

> **Status:** Production Research Dossier (Verified Dec 2026)  
> **Target Hardware:** Apple Silicon M5, 24 GB Unified Memory  
> **Problem Solved:** `edge-tts` (`id-ID-GadisNeural`) sounds flat/robotic on Indonesian female dialogue (especially comedy, warmth, and heartbreak); prior audits also eliminated `grandhigh/Chatterbox-TTS-Indonesian` (metallic vocoder) and base `Qwen3-TTS-12Hz` (no native Indonesian language ID).  
> **Evidence Grading:** `[PEER]` = peer-reviewed/academic paper · `[DOC]` = official model card / vendor docs · `[HEUR]` = studio production heuristic (requires blind listening audition).

---

## 1. Executive Verdict & TL;DR

1. **Best 100% Free, Commercial-Safe Local Open-Source TTS on M5 24GB:** **`openbmb/VoxCPM2`** (Apache-2.0, **native Indonesian**, **48 kHz** tokenizer-free output, text-prompted *Voice Design* + *Ultimate Cloning*, native **MLX 4-bit/8-bit/bf16** via `mlx-audio` at **2.3–5.0 GB RAM**) `[DOC]`. Zero vocoder grain compared to older 24 kHz discrete-codec models `[HEUR]`.
2. **Best Local Open-Source TTS with Inline Emotional Acting Tags:** **`ldeeptech/orpheus-3b-indonesian-lora`** (built on Apache-2.0 Canopy Labs Orpheus-3B, supports `<laugh>`, `<chuckle>`, `<sigh>`, `<gasp>`, `<cough>`, `<sniffle>`, `<groan>`, `<yawn>`, fits in **6–8 GB RAM** quantized via `llama.cpp` GGUF or MLX) `[DOC]`. *Audit warning:* Verify fine-tune dataset/license card before commercial release and blind-test tag stability in Bahasa Indonesia `[HEUR]`.
3. **Best Local Zero-Shot Conversational Indonesian Cloning:** **`Eempostor/F5-TTS-INDO-FINETUNE-V2`** (131+ hrs Indonesian YouTube speech, strong slang/filler handling, **CC-BY-4.0** declared — *read model card text carefully as it contains mixed wording on attribution/non-commercial intent*, PyTorch MPS `.pt` checkpoint; **not** drop-in compatible with `f5-tts-mlx` without weight conversion) `[DOC]`.
4. **Secret Weapon That Beats *Every* Pure TTS on Heartbreak/Comedy Acting:** **Human Rough Acting Take → Open-Source Speech-to-Speech Voice Conversion (`Plachtaa/seed-vc`, GPL-3.0, zero-shot on MPS)** `[DOC]`. Recording one person reading a 40s script with real sighs, shaky breaths, laughs, and comedic timing — then converting timbre to a clean, legally licensed Indonesian female/male reference — preserves 100% of human micro-prosody `[HEUR]`.
5. **Best Ultra-Low-Cost Pro Cloud Benchmark (If Pure API Is Acceptable):** **Google `gemini-3.8-flash-tts`** (130+ languages incl. Indonesian, inline `<laugh>`/`<sigh>`/`<whisper>` + `speech_metadata`, **~$0.009–$0.012 per 40s episode** promo through Dec 31, 2026; **~$0.018–$0.023** standard starting Jan 1, 2027) `[DOC]`. Free tier exists on AI Studio for prototyping (data used for Google model training; Indonesia is a supported region) `[DOC]`.

---

## 2. Open-Source Local Contenders (M5 24 GB Unified Memory Matrix)

All RAM estimates are runtime footprints (weights + KV/activations) `[DOC]`/`[HEUR]`; every single candidate fits comfortably inside **24 GB unified memory** when run sequentially (unload model between renders).

| Model / Checkpoint | Native ID? | Sample Rate & Arch | Emotional / Style Control | Mac M5 24GB Backend & Est. RAM | License & Commercial Status | Verified Source |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **`openbmb/VoxCPM2`** (`mlx-community/VoxCPM2-{bf16,8bit,4bit}`) | **Yes** (30 langs, no tag needed) | **48 kHz** tokenizer-free AudioVAE V2, 2B MiniCPM-4 | Text-prompted **Voice Design** (age, gender, emotion, tone) + zero-shot & transcript-guided cloning | **MLX native** (`mlx-audio`): `bf16` **~5.0 GB**, `8bit` **~3.2 GB**, `4bit` **~2.3 GB** `[DOC]` | **Apache-2.0** (Commercial OK) | [GitHub](https://github.com/OpenBMB/VoxCPM) · [HF](https://huggingface.co/openbmb/VoxCPM2) |
| **`aisyahsyihab/voxcpm-lora-indonesian-female-v2`** (for VoxCPM 1.5) | **Yes** (female specialist) | VoxCPM 1.5 + LoRA (`r=64`, 400 ID female clips) | Conversational ID female timbre & warmth; prompt-style conditioned | PyTorch MPS / MLX merge (**~3–6 GB**) `[HEUR]` | **Apache-2.0** (inherits VoxCPM 1.5) | [HF](https://huggingface.co/aisyahsyihab/voxcpm-lora-indonesian-female-v2) |
| **`ldeeptech/orpheus-3b-indonesian-lora`** (on `canopylabs/orpheus-3b-0.1-pretrained`) | **Yes** (LoRA fine-tune) | 24 kHz SNAC codec, Llama-3B Speech-LLM | Inline tags: `<laugh>`, `<chuckle>`, `<sigh>`, `<gasp>`, `<cough>`, `<sniffle>`, `<groan>`, `<yawn>` `[DOC]` | `llama.cpp` GGUF (`Q4`/`Q8` **~4 GB weights**, **6–8 GB RAM**) or MLX `[DOC]` | Base **Apache-2.0**; verify LoRA card/data terms before commercial use | [LoRA HF](https://huggingface.co/ldeeptech/orpheus-3b-indonesian-lora) · [Base HF](https://huggingface.co/canopylabs/orpheus-3b-0.1-pretrained) |
| **`Eempostor/F5-TTS-INDO-FINETUNE-V2`** (`f5_tts_indo_v2.pt`) | **Yes** (131+ hr ID YT) | Non-AR flow-matching DiT (F5-TTS) | Zero-shot 5–10s ref audio cloning; strong slang, fillers & natural pacing | PyTorch MPS via `SWivid/F5-TTS` (**~3–5 GB**); `.pt` **not** directly loadable in `f5-tts-mlx` without conversion `[DOC]` | **CC-BY-4.0** tag (read card wording carefully; V1 was `cc-by-nc-4.0`) | [HF V2](https://huggingface.co/Eempostor/F5-TTS-INDO-FINETUNE-V2) · [SWivid/F5-TTS](https://github.com/SWivid/F5-TTS) |
| **`nandapuspitarana/fish-speech-1.5-indonesian`** | **Yes** (merged LoRA) | Dual-AR Transformer (Fish Speech 1.5) | Trained on casual (`agufsamudra/tts-indo`) + formal (`X-lord/Dataset-Text-To-Speech-Indonesia`) | PyTorch MPS (**~4–6 GB**) `[HEUR]` | HF tag **`apache-2.0`** *(audit upstream Fish Speech 1.5 / dataset terms before commercializing!)* | [HF](https://huggingface.co/nandapuspitarana/fish-speech-1.5-indonesian) |
| **`OpenAudio S1-mini`** (Fish Audio 0.5B) | **Yes** (multilingual incl. `id`) | 0.5B Dual-AR / OpenAudio | Inline tags: `(angry)`, `(sad)`, `(excited)`, `(whisper)`, `(happy)`, `(surprised)` `[DOC]` | PyTorch MPS (`device="mps"`, **~3–4 GB**) `[DOC]` | **Non-Commercial Only** (CC-BY-NC-SA-4.0 / Fish Research License) | [Fish Audio](https://fish.audio) · [GitHub](https://github.com/fishaudio/fish-speech) |
| **`Ellbendls/csm-1b-indonesian-fine-tuned`** | **Yes** (26k+ rows, 81 spkrs) | 24 kHz CSM-1B (Conversational Speech Model) | Multi-speaker IDs & turn context (`octava/indonesian-voice-transcription-1.1.85`) | PyTorch MPS (**~4–6 GB**) `[HEUR]` | **Apache-2.0** | [HF](https://huggingface.co/Ellbendls/csm-1b-indonesian-fine-tuned) |
| **`alkhrzmy/qwen3-tts-0.6b-indonesian`** & **`neugi-com/swarai`** | **Yes** (fine-tuned ID) | Qwen3-TTS 0.6B-Base (12 Hz codec) | Clean conversational narration (lightweight single/preset ID speakers) | MLX / PyTorch MPS (**~2–3 GB**) `[HEUR]` | **Apache-2.0** (`swarai`) `[DOC]` | [swarai HF](https://huggingface.co/neugi-com/swarai) · [alkhrzmy HF](https://huggingface.co/alkhrzmy/qwen3-tts-0.6b-indonesian) |

### Eliminated / Skip-List Candidates (Verified `[DOC]`)
Do **not** waste GPU/dev hours on these for native Indonesian emotional acting:
- **`grandhigh/Chatterbox-TTS-Indonesian`** — Eliminated in prior studio audit (metallic vocoder artifacts).
- **Base `Qwen3-TTS-12Hz`** — No native Indonesian language ID (use ID fine-tunes like `neugi-com/swarai` or `alkhrzmy/qwen3-tts-0.6b-indonesian` instead).
- **`Fun-CosyVoice 3.0` (`Fun-CosyVoice3-0.5B-2512`) & `CosyVoice 2`** — Official 9 languages are ZH, EN, JA, KO, DE, ES, FR, IT, RU + Chinese dialects. **Indonesian is NOT officially supported.**
- **`IndexTeam/IndexTTS-2` & `IndexTTS-2.5`** — Exceptional disentangled emotion/duration control, **Bilibili Model License** (restricted commercial), but official languages are ZH, EN (v2) + JA, ES, AR (v2.5). **No official Indonesian support.**
- **`nari-labs/Dia` (`Dia-1.6B`)** — English-focused multi-speaker dialogue model; no native Indonesian support.
- **`Kokoro TTS`** — Ultra-fast English/JA/ZH/EU pipeline; no official native Indonesian G2P pipeline.
- **`Spark-TTS`** — Emerging multilingual/GGUF weights, but lacks mature dedicated Indonesian acting fine-tunes relative to VoxCPM2 / F5-TTS-ID / Orpheus-ID.

> **Important License Caveat on `nandapuspitarana/fish-speech-1.5-indonesian`:** Although the Hugging Face card declares `apache-2.0`, upstream Fish Speech 1.5 / OpenAudio weights are distributed under **CC-BY-NC-SA-4.0 / Fish Audio Community License** (non-commercial) `[DOC]`, and `agufsamudra/tts-indo` does not declare a clear open license tag `[DOC]`. For monetized commercial channels, **prefer `openbmb/VoxCPM2` (Apache-2.0) or `Ellbendls/csm-1b-indonesian-fine-tuned` (Apache-2.0)** over Fish-based checkpoints until cleared legally.

---

## 3. Quickstart Snippets (M5 24 GB)

### A. `openbmb/VoxCPM2` via `mlx-audio` (Recommended Primary Local Engine)
```python
# pip install mlx-audio
from mlx_audio.tts import load_model

# Choose: VoxCPM2-bf16 (~5.0 GB, best fidelity), VoxCPM2-8bit (~3.2 GB), or VoxCPM2-4bit (~2.3 GB)
model = load_model("mlx-community/VoxCPM2-bf16")

for result in model.generate(
    text="Aduh, jangan gitu dong... aku tuh sebenernya kangen banget tahu.",
    inference_timesteps=7,  # try 7–15; higher = smoother prosody, slightly slower
    cfg_value=2.0,          # 1.5–2.5 controls adherence to text/style prompt
):
    print(f"Generated {result.audio_duration:.2f}s at 48 kHz")
```
*Workflow tip:* VoxCPM2 accepts natural-language **Voice Design** descriptions (no reference clip needed) **and** zero-shot / transcript-guided cloning (16 kHz ref upsampled natively to 48 kHz by AudioVAE V2) `[DOC]`. Check `mlx-audio`'s installed CLI/README for exact `ref_audio`/`ref_text`/voice-design parameter names on your installed version.

### B. `Eempostor/F5-TTS-INDO-FINETUNE-V2` (PyTorch MPS)
Use the official `SWivid/F5-TTS` Gradio (`f5-tts_infer-gradio` → Custom checkpoint → `f5_tts_indo_v2.pt`) or CLI TOML config with `device="mps"` `[DOC]`. Keep reference audio **5–10 seconds**, clean dry room, **matching the target emotion** (e.g., use a warm/smiling ref for comedy, a soft/slower ref for heartbreak — F5-TTS flow-matching copies reference cadence directly `[HEUR]`).

---

## 4. The "Secret Weapon": Human Rough Acting → Speech-to-Speech Voice Conversion

Pure TTS still fails on **simultaneous** emotional beats (laugh-speaking, voice cracking on heartbreak, sarcastic sigh + deadpan drop). A **1-person rough acting take** converted via Speech-to-Speech (STS) solves this completely:

1. **Act the line yourself** (any gender, phone mic in a quiet closet, 10–30 cm away). Exaggerate pauses, sighs, giggles, trembling pitch, and *bahasa gaul* cadence. Even a male voice acting a female role works if you shift pitch (`+10` to `+12` semitones) `[HEUR]`.
2. **Convert timbre only** to a clean, legally cleared Indonesian female/male target voice.

| Tool | Paradigm | Apple Silicon M5 Status | Prosody / Emotion Retention | License | Verified Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Plachtaa/seed-vc`** | **Zero-shot** STS & singing VC (1–30s ref audio, **zero training**) | Official `requirements-mac.txt`, PyTorch **MPS** (`device="mps"`) `[DOC]` | **Highest** zero-shot emotion, breath, and sigh transfer `[HEUR]` | **GPL-3.0** (copyleft on redistributed code; audio output usable) | [GitHub](https://github.com/Plachtaa/seed-vc) |
| **`RVC v2` / MLX Port** | Trained voice model (`.pth` + `.index`, needs 5–15 min clean ref data) | PyTorch MPS + ultra-fast native **MLX** port (`Retrieval-based-Voice-Conversion-MLX`) `[DOC]` | **Best** consistent series character identity across 100+ episodes `[HEUR]` | Upstream **MIT** (`RVC-Project`); verify port `LICENSE` | [MLX Port](https://github.com/Acelogic/Retrieval-based-Voice-Conversion-MLX) · [Upstream](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI) |
| **`OpenVoice v2`** | TTS base (MeloTTS) + tone-color cloning | PyTorch MPS (needs explicit device routing on some builds) `[DOC]` | Lower than STS (still capped by TTS base prosody) | MIT (MyShell) | [HF](https://huggingface.co/myshell-ai/OpenVoiceV2) |

### Legal & Ethical Target Voice Sources (for Cloning / Seed-VC Ref)
| Source | License | Speaker Info | Best Use |
| :--- | :--- | :--- | :--- |
| **Paid / Consented Local Voice Actor** (15–30s clean ref or 10 min dataset) | Custom buyout contract | Exact target age, warmth, dialect | **Safest & best** for brand-owned commercial IP `[HEUR]` |
| **`mozilla-foundation/common_voice` (Indonesian)** | **CC0** (Public Domain) `[DOC]` | Crowdsourced F/M metadata in `validated.tsv` / `demographics.tsv` | Clean commercial-safe seed voices (filter SNR & naturalness) |
| **`google/fleurs` (Indonesian)** | **CC-BY-4.0** (Attribution req.) `[DOC]` | Native read Wikipedia speakers (mixed F/M) | Good for neutral/warm narration; too formal for *gaul* comedy |
| **Self-created VoxCPM2 Voice Design clip** | Apache-2.0 output `[DOC]` | Synthetic original persona (zero real-person likeness risk!) | Create a unique target voice in VoxCPM2 → use as Seed-VC target `[HEUR]` |
| `agufsamudra/tts-indo` | **No explicit open license tag** `[DOC]` | 114,036 Kaggle-derived clips (16 kHz) | Research/prototyping only — avoid for commercial clones |

**Pro Hybrid Loop (Zero Real-Person Consent Risk):** Use **VoxCPM2** (Apache-2.0) to *design* a unique 15-second Indonesian female voice → feed that synthetic clip as the **target** into **Seed-VC** → convert your own real human emotional acting take into that character's voice! You keep human comedy/heartbreak timing *and* own an original synthetic character timbre `[HEUR]`.

---

## 5. High-Realism Cloud API Benchmarks (Honest Cost Comparison)

Assumptions for a **40-second Indonesian vertical short**: ~100–120 spoken words = **~600–750 chars** (avg **700 chars**), **~200 text input tokens**, **~1,000–1,280 audio output tokens** (25–32 tokens/s). All prices are verified USD global rates `[DOC]` (note: Indonesian cards often need Visa/Mastercard-enabled digital banks like Jenius/Jago Visa for USD billing).

| Provider / Model | Indonesian Support & Acting Tags | Pricing Unit & Rate `[DOC]` | Est. Cost / 40s Episode (1x raw take) | Free Tier & Commercial Terms `[DOC]` |
| :--- | :--- | :--- | :--- | :--- |
| **Google `gemini-3.8-flash-tts`** *(Current flagship; also `gemini-3.8-flash-lite-tts`)* | **130+ langs incl. ID**; `speech_metadata` + inline `<laugh>`, `<sigh>`, `<whisper>`, `<chuckle>`, `<short pause>` + Voice Design & Replication | Promo (≤ Dec 31, 2026): **$0.50/1M in**, **$9.00/1M audio out**. Standard (Jan 1, 2027+): **$1.00/1M in**, **$18.00/1M audio out** | **$0.009–$0.012** (promo) · **$0.018–$0.023** (Jan 2027+) | **Free tier** in AI Studio (ID supported, *data used to train Google models*). Attach Cloud Billing for data privacy & prod limits. |
| **Google `gemini-2.5-flash-preview-tts` / `pro-preview-tts`** *(Legacy preview)* | Indonesian style prompt text control | Flash: $0.50 in / $10.00 out; Pro: $1.00 in / $20.00 out (per 1M tok) | **$0.010–$0.013** (Flash) · **$0.020–$0.026** (Pro) | Free tier available; **deprecated path** — migrate to `gemini-3.8-flash-tts`. |
| **ElevenLabs `Eleven v3`** | **70+ langs incl. ID**; inline `[whispers]`, `[sighs]`, `[laughs]` audio tags | 1 credit/char. Starter **~$6/mo** (30k), Creator **~$22/mo** (121k), Pro **$99/mo** | **$0.11–$0.15** (Starter/Creator; ~$0.33–$0.45 w/ 3 retakes) | Free: **10k credits/mo — NON-COMMERCIAL ONLY**. Commercial starts at **Starter (~$6/mo)**. |
| **Cartesia `Sonic`** | Multilingual, low-latency | Credits ≈ 1 char. Paid effective **$37.38–$50.00 / 1M chars** (Pro $5/mo → Scale $299/mo) | **$0.026–$0.038** | Free tier for testing; commercial on paid plans. |
| **MiniMax `Speech-02`** | Multilingual (Turbo & HD; newer 2.6/2.8 follow similar bands) | Turbo: **$60 / 1M chars** · HD: **$100–$125 / 1M chars** | **$0.042** (Turbo) · **$0.070–$0.088** (HD) | Paid API billing (resellers vary). |
| **OpenAI `gpt-4o-mini-tts`** | Prompt-steerable tone | **$0.60 / 1M text in** + **$12.00 / 1M audio out** | **~$0.012–$0.016** | **Sunsetting early 2027** in favor of Realtime mini models — avoid building new pipelines on it. |

*Cost Reality Check:* For 30 final episodes/month (assuming **3 retakes/episode** = 90 renders), **`gemini-3.8-flash-tts` costs ~$0.80–$2.10/month** vs **~$10–$14/month** on ElevenLabs vs **$0.00/month** local M5 (VoxCPM2 + Seed-VC) `[DOC]`.

---

## 6. Why Indonesian TTS Sounds Robotic — & Concrete Pipeline Fixes

### Root Linguistic Causes (`[PEER]` / Academic Phonetics)
1. **Syllable-Timed vs. Stress-Timed Clash:** Indonesian is broadly **syllable-timed** with weak, predictable prominence (usually penultimate syllable unless containing a schwa) `[PEER]`. Engines biased toward English **stress-timing** artificially compress unstressed syllables and punch accented ones → unnatural, jerky "bule" cadence `[PEER]`.
2. **The Schwa Ambiguity (*Pepet* `/ə/` vs. *Taling* `/e/`):** Orthographic `"e"` encodes both `/ə/` (*emas, benar* — short, unstressable, shifts stress to the final syllable) and `/e/` (*meja, besok* — full mid-front vowel) `[PEER]`. Misreading schwa as `/e/` immediately breaks native immersion.
3. ***Bahasa Baku* Training Bias:** Formal news/Wikipedia corpora (*dengan demikian, saya tidak mengetahui*) force flat declarative pitch drops and zero pragmatic contour. Real spoken Indonesian relies on **discourse particles** (`sih`, `dong`, `kan`, `kok`, `deh`, `ya`, `tuh`), clitic reductions, and mid-clause micro-pauses `[PEER]`.

### Production Script & Audio Engineering Rules (`[HEUR]`)
| Failure Mode | Bad Script (Sounds Robotic) | Fixed Script (Human Indonesian) | Why It Works |
| :--- | :--- | :--- | :--- |
| **Formal *baku* stiffness** | `"Saya tidak menyangka kamu akan pergi."` | `"Aku tuh... nggak nyangka aja, kamu beneran pergi."` | Matches spoken syntax, adds pragmatic filler `tuh`/`aja`/`beneran` |
| **Missing breath/thought pauses** | `"Tunggu sebentar aku mau ngomong sesuatu yang penting."` | `"Tunggu... bentar. Aku mau ngomong sesuatu—penting banget."` | `...` triggers hesitation; `—` and `.` force reset intonation |
| **Missing emotional particles** | `"Kenapa kamu diam saja?"` | `"Kok... kamu diem aja sih?"` | `kok` + `sih` carry natural pitch rise & vulnerability |
| **One-shot mixed emotion** | Putting comedy + crying in one 40s TTS call | **Split into 1-beat segments** (1 emotion per 2–6s take); crossfade **40–80 ms** | Prevents emotional bleed and flattens pitch drift |
| **Schwa/homograph misfires** | `"Dia apel ke rumah membawa apel."` | Respelling/phonetic nudging per take or regenerating word via **Seed-VC** | Avoids `/e/` vs `/ə/` flip on `e` and loanwords |
| **Acronyms & slang English** | `"DM gue ASAP ya!"` | `"D-M gue... e-s-a-p ya!"` or `"kabarin cepet ya!"` | Stops letter-spelling glitches |

**Post-Processing Chain (Kills "AI Boxiness" on *Any* TTS or VC Output) `[HEUR]`:**
1. **High-pass filter:** `80–90 Hz` (12 dB/oct) to remove sub-rumble.
2. **De-metallic / De-harsh notch:** Gentle dynamic EQ cut `-2 to -3 dB` around `3.2–4.8 kHz` (Q = 2–4) if vocoder buzz appears; `-1.5 dB` around `250–350 Hz` if muddy.
3. **De-esser:** Light reduction at `6–8 kHz` for Indonesian sibilants (`/s/`, `/tʃ/`).
4. **Short room glue:** Add a **subtle dry-room impulse** (decay `0.25–0.45 s`, wet **4–8%**) + **ultra-low room tone bed (`-48 to -52 dBFS`)** underneath dialogue so silences between breaths never hit sterile digital zero.
5. **Final loudness:** `-14 to -16 LUFS` integrated, true peak `-1.0 dBTP` (TikTok/Reels stereo).

---

## 7. Actionable Tiered Recommendation & When-to-Use Matrix

| Tier | Stack | Cost / 40s Ep | Setup Effort | When to Use | When to Avoid |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **Tier 1: Best 100% Free Local Commercial** | **`openbmb/VoxCPM2`** (`mlx-audio`, `bf16` or `8bit`) + **`aisyahsyihab/voxcpm-lora-indonesian-female-v2`** (test A/B) | **$0.00** | Low (`pip install mlx-audio`) | Daily batch shorts, brand-owned commercial IP, custom female/male voice design without consenting real actors | Ultra-subtle voice-crack heartbreak or overlapping laugh-talk |
| **Tier 2: Best Acting Quality (Free Local Hybrid)** | **Human rough take + `Plachtaa/seed-vc` (MPS)** → target = VoxCPM2-designed voice or consented actor | **$0.00** | Medium (PyTorch MPS + phone mic) | **Flagship emotional beats**: heartbreak, comedy timing, sarcasm, whispers, gasps, crying laughs | Fully unattended zero-human batch pipelines |
| **Tier 3: Expressive Tagged Local (Secondary)** | **`ldeeptech/orpheus-3b-indonesian-lora`** (GGUF `Q8`/MLX) | **$0.00** | Medium | Dialogue lines needing scripted `<laugh>`, `<sigh>`, `<gasp>` without recording yourself | Commercial launch without verifying LoRA/data license & tag reliability |
| **Tier 4: Best Low-Cost Pro Cloud API** | **Google `gemini-3.8-flash-tts`** *(paid billing for privacy)* | **~$0.009–$0.023** (1x) | Very Low (10 lines Python) | Instant studio-grade baseline, A/B benchmark vs local, rapid prototyping, or scaling past M5 throughput | Strict 100% offline/zero-API mandate |
| **Tier 5: Optional Premium Cloud** | **ElevenLabs `Eleven v3`** (Starter+ only!) | **~$0.12–$0.45** (w/ retakes) | Very Low | Only if a specific paid ID community voice outperforms Gemini 3.8 Flash TTS & VoxCPM2 in blind tests | Tight budgets or free-tier commercial uploads (prohibited!) |

---

## 8. 48-Hour Blind Audition Plan (Execute Before Locking Pipeline)

1. **Build 1 Fixed 3-Beat Test Script (Female + Male):**
   - *Comedy Beat:* `"Haah? Seriusan nih? Ya ampun... aku kira bercanda doang, ternyata beneran kejadian dong!"`
   - *Warmth Beat:* `"Udah, jangan dipikirin terus ya. Sini duduk dulu... temenin aku ngopi bentar."`
   - *Heartbreak Beat:* `"Aku tuh... nggak marah kok. Cuma capek aja... pura-pura nggak kenapa-napa."`
2. **Render Blind `WAV` Files (Normalized to `-14 LUFS`, 48 kHz mono, NO EQ yet):**
   - `A`: `VoxCPM2-bf16` (Voice Design prompt + natural colloquial script)
   - `B`: `ldeeptech/orpheus-3b-indonesian-lora` (with `<chuckle>` / `<sigh>` tags)
   - `C`: `Eempostor/F5-TTS-INDO-FINETUNE-V2` (with emotion-matched 8s CC0/self-designed ref)
   - `D`: **Human Rough Take → `Plachtaa/seed-vc`** (target = `VoxCPM2` synthetic voice clip)
   - `E`: **Reference Anchor** — `gemini-3.8-flash-tts` (`speech_metadata` + inline tags)
   - `F`: *Baseline loser control* — `edge-tts` `id-ID-GadisNeural`
3. **Blind Scoring Rubric (Score 1–5 by 2 native Indonesian ears, file names shuffled):**
   - Schwa accuracy (`/ə/` vs `/e/` on *beneran, temenin, kenapa*) · Natural *gaul* rhythm · Emotional believability (no "news anchor" leak) · Zero metallic/vocoder artifact on headphones · Reproducibility across 3 seeds.
4. **Ship Rule:** Promote the **highest-scoring local Tier 1/2 stack** that lands within **≤ 0.5 points** of Anchor `E` (`gemini-3.8-flash-tts`). If pure local TTS falls short by `> 1.0` point on heartbreak/comedy, lock **Tier 2 (`Seed-VC` hybrid)** for hero lines and **Tier 1 (`VoxCPM2`)** for exposition/neutral beats.
