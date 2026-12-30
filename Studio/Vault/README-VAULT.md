# Cerita-AI Studio Vault — 3-Layer Zero-RAM Data Protection

Sistem proteksi otomatis agar **tidak ada kode, naskah, audio, atau video lama yang pernah hilang/ketimpa** walaupun dikerjakan bersama oleh 3 AI (Antigravity, GPT/Codex, Claude CLI).

## Arsitektur 3-Lapis (0 MB Background RAM · 0 Byte Extra SSD)

1. **Lapis 1 — Git & GitHub (`Cerita-AI/.git` → `origin/main`):**
   - Melacak semua skrip `.py`, `.sh`, aturan `.md`, naskah, kontrak `.json`, `.srt`, dan buku besar `media_ledger.json`.
   - Memiliki *Safety Gate* otomatis: menolak file rahasia (`.env`, `*.key`) dan file biner `> 10 MiB`.
2. **Lapis 2 — APFS Copy-on-Write Immutable Archive (`Studio/Vault/Immutable-Archive/`):**
   - Mengkloning semua video `.mp4`, master/anchor `.wav`, dan Master Rig `.blend` menggunakan `cp -c` (APFS CoW Clone = **0 byte pemakaian SSD tambahan**).
   - Setiap versi disimpan dengan hash konten (`<nama>__<sha256[:10]>.mp4`) dan dikunci **Read-Only (`0444`)**. Jika AI menimpa atau menghapus file di folder `Output/`, file asli di `Immutable-Archive/` tetap 100% utuh!
3. **Lapis 3 — Cloud Offsite Backup (`Google Drive / Cerita-AI-Vault`):**
   - Mengunggah setiap hash unik di `media_ledger.json` ke folder Google Drive `Cerita-AI-Vault/` via CLI `gdrive` dan menyimpan `drive_file_id`-nya.

## Perintah Cepat (1 Klik / Seusai Render)

```bash
# 1. Kunci semua video/audio baru + commit & push kode terbaru ke GitHub:
python3 Studio/Alat/studio_vault.py snapshot --push

# 2. Cek kesehatan & verifikasi keutuhan SHA-256 seluruh arsip:
python3 Studio/Alat/studio_vault.py verify

# 3. Upload semua media yang belum ter-sync ke Google Drive:
python3 Studio/Alat/studio_vault.py sync-drive
```
