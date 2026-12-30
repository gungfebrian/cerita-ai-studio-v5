# CLAUDE.md · CERITA-AI STUDIO ENTRYPOINT

Baca dokumen utama berikut sebelum mulai bekerja:
1. **`WORKFLOW-MASTER-V5.md`** & `.env` — Peta arsitektur induk seluruh workflow, 10 Master Rig, alat V5, arsip riset, dan sumber konfigurasi studio: default **`RENDER_BACKEND=local_mac`**, **`RENDER_ENGINE=BLENDER_EEVEE`** dengan **`EEVEE_USE_RAYTRACING=1`**, **`EEVEE_USE_FAST_GI=1`**, path aset fotorealistis CC0 (`Studio/Assets-Photoreal/`), dan `RUNPOD_ENABLED=0`.
2. `AGENTS.md` — Peta studio, aturan lintas divisi, dan daftar proyek aktif.
3. `RULES-CERITA-SERIAL.md` — **Aturan Penulisan Cerita Anti-Plot-Hole + Section 8 (Audit 5 Persona TikTok & *Cascading Dopamine Loop* tiap 15–20 dtk)** — wajib lulus 5/5 Persona sebelum masuk render.
4. `RULES-VISUAL-3D-SINEMA.md` — Standar sinematografi 9:16, 12 Pilar Film + **EEVEE Raytracing Fotorealistis** (`Studio/Alat/photoreal_eevee_mac.py`), **Kamera Organik Anti-Kaku** (`Studio/Alat/camera_rig_cinema.py`), **Section 9: Zero Double-Lip Bug & 10-Character Master Rig Vault (`Studio/Master-Rigs/character_registry.json`)**, dan Aturan Referensi Video Tempo-Only.
5. `RULES-SUARA-VOXCPM2.md` — Standar suara super manusia Indonesia, **Section 5: Kebijakan Pitch Fleksibel Gender/Peran (`male: 80–185 Hz`, `female: 155–315 Hz`, `any: 40–500 Hz`) & Subtitel OCR-Safe TikTok (`tts_text` vs `sub_id`)**, Whisper Auto-QC (`Studio/Alat/whisper_qc_and_words.py`), dan True Peak MP4 final pasca-AAC ≤ -1,5 dBTP.
6. `RULES-HARDWARE-MAC.md` & `Studio/RunPod/RUNPOD-SOP.md` — **WAJIB pakai Workflow V5 Anti-Leak:** render per-shot terisolasi lewat `Studio/Alat/render_multishot.py` (cache SHA-256, nol skrip monolitik 1.500 frame), tautkan rig dari `Studio/Master-Rigs/*.blend` + `Studio/Alat/mixamo_nla_helper.py`, dan gabungkan subtitel + audio dalam 1 pass lewat `Studio/Alat/mux_subtitles_ffmpeg.py` (**DILARANG memakai Swift frame-by-frame subtitle renderer lagi!**). Hanya offload ke RunPod jika `RUNPOD_ENABLED=1`.

Catatan: JANGAN PERNAH membaca/mencetak isi rahasia `Studio/RunPod/runpod.env` ke chat atau mengunggahnya ke Drive/Git.
