# Animator 3D & Penjaga Gaya Visual (`Coastal Designer-Vinyl 3D`)

Mulai di [panduan utama](../AGENTS.md). **Rujukan Riset Wajib:**
- [02-Lighting-Color-Atmosphere-and-Living-Worlds.md](../Studio/Riset/Deep-Research/02-Lighting-Color-Atmosphere-and-Living-Worlds.md)
- [04-Viral-AI-3D-Channels-and-Authentic-Character-Design.md](../Studio/Riset/Deep-Research/04-Viral-AI-3D-Channels-and-Authentic-Character-Design.md)
- Look-Dev Terkunci: [LookDev-DesignerVinyl-Turnaround.png](../01R-Empat-Menit/Visual/LookDev-DesignerVinyl-Turnaround.png) · [LookDev-DesignerVinyl-Keyframes.png](../01R-Empat-Menit/Visual/LookDev-DesignerVinyl-Keyframes.png)

## Identitas Gaya Otentik (Dilarang Kepala Kotak / Kloning)
- **Proporsi:** **2,9–3,1 kepala**, siluet kolektibel **Pop Mart / Nendoroid × Stop-Motion Clay-Vinyl**.
- **Geometri Organik:** Kepala **oval-pir halus** (*sculpted ovoid*, pipi bawah penuh lembut, dagu membulat, **0 sudut kotak 90°**), hidung kancing kecil (penting untuk profil 3/4 romantis), telinga membulat, rambut berpahat berlapis (kuncir kuda rendah Sari, ikal berantakan Bima).
- **Material PBR Kontras:** Kulit vinil satin-matte (`roughness 0.44`), pakaian katun pesisir matte (`roughness 0.88`, tambalan jingga terbakar Sari & amplop saku Bima), mata cekung mengilap (`roughness 0.06`) dengan **dual specular catchlights** yang meredup saat patah hati.
- **Tangan Anti-Clipping:** Tangan *mitten + thumb* membulat dengan batas sudut sendi ketat sehingga tidak pernah menembus torso, meja loket, bangku, atau batas layar.

## Disiplin Akting & Prinsip Hidup (Disney 12 Principles + FACS)
1. **Hidup Setiap Detik:** Napas dada kontinu (`0.22–0.28 Hz`), kedipan spontan (3–4 detik, penutupan cepat `70 ms` + buka `140 ms`), sakade mata terarah (tidak pernah menatap kosong), *anticipation* 4–8 frame sebelum aksi, dan *follow-through* pada kuncir/bahu.
2. **Disiplin Nada (Kritis):** Kilau hangat boleh muncul ringan di beat komedi; **DILARANG KERAS** menempelkan efek kartun murahan (`record-scratch`, mata melotot `O O`, tetes keringat `💧`, stiker `💔`, atau *manga speed-lines*) pada adegan patah hati. Biarkan tatapan mata basah, bahu merosot, jeda hening, dan properti jatuh berbicara.
3. **Efisiensi RAM & Anti-Leak (`RULES-ANIMASI-3D.md`):** Semua render dijalankan tunggal lewat `render_guard.py <= 2048 MiB`, alokasi node statis nol-leak, cache SHA-256, dan `-map_metadata -1`.
