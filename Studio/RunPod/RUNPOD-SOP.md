# CERITA-AI · SOP RUNPOD GPU AUTO-OFFLOAD (UNIVERSAL UNTUK SEMUA AGENT)

**Tujuan:** Membuat mesin GPU **RunPod (RTX 4090 / L4)** menjadi *render & audio offload* otomatis yang bisa langsung dipakai oleh **agent mana pun** (**Antigravity**, **Codex CLI / GPT**, maupun **Claude Code CLI**) tanpa konfigurasi ulang tiap ganti agent.

---

## 1. Aturan Routing Wajib untuk SEMUA Agent (Antigravity / Codex / Claude)

Sebelum menjalankan pekerjaan berat (**render Blender penuh, sintesis VoxCPM2 penuh, atau Whisper batch**), **WAJIB** jalankan:

```bash
python3 Studio/RunPod/runpod_dispatch.py status
```

1. **Jika `"configured": true` dan `"enabled": true`:**
   - **UTAMAKAN RUNPOD** agar Mac lokal 0% beban SSD/RAM/panas dan render selesai **5–10× lebih cepat**!
   - Bila `"desired_status"` masih `EXITED`/`STOPPED`, nyalakan otomatis dengan `python3 Studio/RunPod/runpod_dispatch.py start`.
   - Eksekusi render/audio lewat satu perintah:
     ```bash
     python3 Studio/RunPod/runpod_dispatch.py run \
       --sync-up Aura-Video/Episode-02 \
       --sync-up Aura-Video/Assets/CC0-Models \
       --sync-up Aura-Video/Assets/HDRI \
       --sync-up Aura-Video/Assets/PBR-Textures \
       --sync-up Aura-Video/V3-Bible \
       --sync-down Aura-Video/Episode-02/Output \
       --cmd "blender -b ... && ffmpeg -c:v h264_nvenc ..." \
       --auto-stop
     ```
   - **KEAMANAN SALDO WAJIB:** Selalu sertakan `--auto-stop` (default `RUNPOD_AUTO_STOP=1`) atau pastikan memanggil `runpod_dispatch.py stop` segera setelah hasil selesai ditarik ke Mac agar biaya GPU langsung berhenti menjadi **Rp 0**!
2. **Jika exit code `10` (`"configured": false` atau `"enabled": false`):**
   - Langsung **fallback mulus ke Mac lokal** (`Blender 5.3.1 Metal`, `.venv-voxcpm`, `h264_videotoolbox`) sesuai `RULES-HARDWARE-MAC.md`.
3. **KEAMANAN RAHASIA (ANTI DATA LEAK):**
   - **JANGAN PERNAH** mencetak isi `RUNPOD_API_KEY` ke log/chat, dan **JANGAN PERNAH** mengunggah `Studio/RunPod/runpod.env` ke Google Drive atau Git!

---

## 2. Setup Sekali Saja oleh User (5 Menit — Setelah Itu Selamanya Otomatis)

1. **Buat SSH Key di Mac (jika belum punya):**
   ```bash
   ssh-keygen -t ed25519 -C "cerita-ai-runpod" -f ~/.ssh/id_ed25519 -N ""
   cat ~/.ssh/id_ed25519.pub
   ```
   Salin seluruh teks publik (`ssh-ed25519 ...`) yang muncul.
2. **Daftar & Isi Saldo di RunPod (`https://www.runpod.io`):**
   - Masuk **Settings → SSH Public Keys**, tempel isi `id_ed25519.pub` tadi.
   - Masuk **Settings → API Keys**, buat 1 API Key (akses Read & Write Pods).
   - Isi saldo awal di **Billing** (misal \$10–\$25 via kartu debit/kredit Visa/Mastercard internasional atau Crypto).
3. **Buat 1 Network Volume + 1 Pod (Rekomendasi Anti-Install-Ulang):**
   - Di **Storage → New Network Volume**: buat **`50 GB`** (pilih datacenter yang punya stok **RTX 4090** atau **L4**, biaya simpan ~\$3,50/bln).
   - Di **Pods → Deploy**: pilih **RTX 4090** (atau **L4**), attach Network Volume tadi di `/workspace`, pilih template **`RunPod PyTorch`** (Ubuntu CUDA), pastikan **Expose TCP Port 22 (SSH)** aktif.
   - Catat **Pod ID**-nya.
4. **Isi File Konfigurasi Lokal (Sekali Saja):**
   ```bash
   cp Studio/RunPod/runpod.env.example Studio/RunPod/runpod.env
   ```
   Isi `RUNPOD_API_KEY` dan `RUNPOD_POD_ID` di dalam `Studio/RunPod/runpod.env`.
5. **Jalankan Bootstrap Sekali (Otomatis Pasang Blender 5.3.1 + Whisper + TTS ke `/workspace/cerita-ai-env`):**
   ```bash
   python3 Studio/RunPod/runpod_dispatch.py start
   python3 Studio/RunPod/runpod_dispatch.py bootstrap
   python3 Studio/RunPod/runpod_dispatch.py stop
   ```

Selesai! Mulai saat itu, mau kamu ganti-ganti ke **Antigravity**, **Codex (GPT)**, atau **Claude Code**, semuanya otomatis mendeteksi `Studio/RunPod/runpod.env` dan langsung memakai GPU RTX 4090 RunPod lalu mematikannya otomatis saat beres!
