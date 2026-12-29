# CLAUDE.md · CERITA-AI STUDIO V5 ENTRYPOINT

Baca dokumen utama berikut sebelum mulai bekerja:
1. `.env` — Cek `RENDER_BACKEND` (`nvidia_pc` vs `local_mac`), `RENDER_ENGINE` (`BLENDER_EEVEE` atau `CYCLES`), `VIDEO_ENCODER` (`h264_nvenc` vs `h264_videotoolbox`), dan path aset lokal.
2. `AGENTS.md` — Peta lengkap studio & aturan lintas divisi.
3. `RULES-CERITA-SERIAL.md` — Aturan Penulisan Cerita Anti-Plot-Hole (wajib penuh untuk Section B serial berkelanjutan; versi ringan 3 poin untuk Section A komedi 1-episode).
4. `RULES-VISUAL-3D-SINEMA.md` — 12 Pilar Film, EEVEE Raytracing / OptiX (`Studio/Alat/photoreal_eevee_mac.py`), Kamera Organik (`Studio/Alat/camera_rig_cinema.py`), dan Aturan Referensi Tempo-Only (Anti Plek Ketiplek).
5. `RULES-SUARA-VOXCPM2.md` — Suara natural Indonesia, Whisper Auto-QC (`Studio/Alat/whisper_qc_and_words.py`), dan True Peak MP4 pasca-AAC ≤ -1,5 dBTP.
6. `RULES-HARDWARE-NVIDIA.md` / `RULES-HARDWARE-MAC.md` & `AUDIT-QC-CHECKLIST.md` — Wajib pakai Workflow V5 (`render_multishot.py` per-shot anti-leak + `build_master_rigs.py` + `mixamo_nla_helper.py` + `mux_subtitles_ffmpeg.py` 1-pass tanpa Swift) dan lolos Gerbang Cerita + 3 Gerbang Produksi QC.

Catatan: JANGAN PERNAH mencetak atau meng-commit isi rahasia `.env` atau `Studio/RunPod/runpod.env`.
