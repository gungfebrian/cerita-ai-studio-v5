# DESK RESEARCH · RENDER 3D FOTO-REALISTIS DI MAC APPLE SILICON M5 (OPEN-SOURCE & GRATIS)

**Tanggal Riset:** 30 Desember 2026  
**Mesin Terverifikasi:** `Apple M5` (`10-Core GPU`, `Metal 4`, `24 GB Unified RAM`) · `Blender 5.3.1`

---

## 1. Kesimpulan Utama: Apakah Butuh NVIDIA?
**TIDAK wajib!** Kualitas visual foto-realistis seperti video TikTok *Overgrown City / The Last of Us* (`@modelclash`) **100% bisa dibuat di Mac M5** karena engine yang dipakai **sama persis (`Blender 5.3.1`, open-source gratis)**. Perbedaannya **hanya di kecepatan render**, bukan kemampuan visual:

| Hardware | Blender Open Data (`Cycles` Score) | Kecepatan Relatif (`Cycles`) | Estimasi 15 dtk (`360 frame` Cycles 32–48 samp + OIDN) |
| :--- | :---: | :---: | :---: |
| **Apple M5 (10-Core GPU, MetalRT)** *(Mac lokal ini)* | **~1.980 poin** | `1×` (Baseline) | **~35–60 menit** (Rp 0) |
| **Apple M5 Max (40-Core GPU)** | ~8.150 poin | ~4,1× | ~10–15 menit |
| **NVIDIA RTX 4090 (OptiX, RunPod)** | **~11.500–13.900 poin** | **~6×** | **~6–10 menit** (~Rp 1.500–2.500) |
| **Apple M5 Ultra (80-Core GPU)** | ~15.300 poin | ~7,7× | ~5–8 menit |

---

## 2. Temuan Kritis dari Probe Langsung di Mac M5 Ini
1. **Cycles Metal GPU sudah aktif native:** `DEVICE: METAL | Apple M5 (GPU - 10 cores) | use=True`.
   - **Aturan Wajib Mac Silicon Cycles:** Aktifkan **HANYA GPU Metal (`Apple M5 GPU`)**, dan biarkan **CPU = `False`** (mengaktifkan hybrid CPU+GPU di Apple Silicon justru memperlambat render karena CPU menahan GPU!).
   - Wajib aktifkan **OpenImageDenoise (OIDN) GPU** + batasi `transparent_max_bounces` (mis. `6–8`) agar adegan penuh dedaunan tidak meledakkan waktu render.
2. **Temuan Baru Blender 5.3.1 EEVEE (`EEVEE_USE_RAYTRACING`):**
   - Pada default/V4 sebelumnya, `scene.eevee.use_raytracing` masih `False`.
   - Mengaktifkan **`scene.eevee.use_raytracing = True`** + **Irradiance Volume** di Blender 5.3.1 memberi pantulan & *Global Illumination* jauh mendekati Cycles dengan kecepatan **~2–4 detik/frame di Mac M5** (`360 frame` = **12–24 menit**!).

---

## 3. Pilihan Engine Gratis / Open-Source Terbaik di Mac M5
1. **Blender 5.3.1 — `Cycles` (Metal GPU + OIDN):** Kualitas fisika 100% sejati (refleksi air murni, *volumetric god rays*, *color bleeding* lumut). Paling ideal untuk klip **10–20 detik foto-realistis / showcase / adu model**.
2. **Blender 5.3.1 — `EEVEE` (`use_raytracing = True`):** 3–5× lebih cepat dari Cycles, ideal untuk **episode animasi 40–60 detik** (seperti Asep).
3. **Unreal Engine 5.5+ (Gratis dipakai, Metal RHI + Nanite + Lumen):** Bisa merender hutan kota miliaran poligon secara *real-time* di Mac M5 24 GB Unified Memory — **catatan:** membutuhkan ruang kosong SSD besar (30–60+ GB), jadi jangan dipasang sebelum ruang SSD Mac dilonggarkan (>150 GB free).

---

## 4. Pustaka Aset Foto-Realistis Gratis & Open-Source (CC0 / Free Tier) untuk Blender Mac
- **[Poly Haven](https://polyhaven.com)** (CC0) — HDRI langit, batu, beton, kayu, properti foto-realistis.
- **[ambientCG](https://ambientcg.com)** (CC0) — tekstur tanah hutan, lumut, aspal retak, besi berkarat, kulit kayu (hingga 8K).
- **[GScatter / Graswald Free Assets](https://store.gscatter.com/assets)** (Gratis) — scan 3D rumput, pakis, semak, lumut hiper-realistis + add-on scatter gratis untuk Blender Mac.
- **[BlenderKit Free Tier](https://www.blenderkit.com)** — ribuan model gedung, mobil, tanaman langsung di dalam Blender.
- **[Fab.com (Quixel Megascans Free Packs)](https://www.fab.com)** — aset *photogrammetry* kualitas AAA (*The Last of Us*) yang bisa diunduh ke Blender Mac.
