# PUSTAKA GERAK MIXAMO (GRATIS) — `Studio/Assets-Animations/`

Folder ini dipakai otomatis oleh [`Studio/Alat/mixamo_nla_helper.py`](../Alat/mixamo_nla_helper.py) untuk membuat animasi karakter luwes seperti manusia tanpa perlu mengetik angka sudut tulang manual!

## Cara Unduh (Gratis di [mixamo.com](https://www.mixamo.com))
1. Login akun Adobe gratis di `mixamo.com` → pilih karakter default apa saja (*Y Bot* / *X Bot*).
2. Cari 15 gerak inti di bawah ini.
3. Centang **`In Place`** (jika ada, untuk gerak jalan/lari).
4. Klik **Download** dengan pengaturan:
   - Format: **`FBX Binary (.fbx)`**
   - Skin: **`Without Skin`** *(ukuran super kecil, hanya ~50–200 KB per file!)*
   - Frames per Second: **`24`** (atau `30`)
5. Simpan semua file `.fbx` langsung ke folder ini (`Studio/Assets-Animations/`) dengan nama rapi di bawah:

## 15 Gerak Inti Wajib (Komedi · Story/Drama · Horor)
1. `Idle_Casual.fbx` — *Breathing Idle / Happy Idle*
2. `Walk_Normal.fbx` — *Walking* (`In Place`)
3. `Run_Panic.fbx` — *Running / Goofy Running* (`In Place`)
4. `Talk_Gesture_A.fbx` — *Talking / Arguing* (dialog kasual / rant)
5. `Talk_Gesture_B.fbx` — *Dismissing Gesture / Shrugging* (basa-basi / cuek)
6. `Point_Accuse.fbx` — *Pointing / Angry Point* (menunjuk ancaman / debat)
7. `Shock_Recoil.fbx` — *Terrified / Reacting* (kaget / horor)
8. `Duck_Cover.fbx` — *Ducking / Crouching* (merunduk dari ledakan)
9. `Laugh_Hard.fbx` — *Laughing* (komedi / mengejek)
10. `Sit_Idle.fbx` — *Sitting Idle* (ngobrol di kafe / kos / bus)
11. `Sit_Talk.fbx` — *Sitting Talking* (drama romantis / curhat)
12. `Stand_Up.fbx` — *Stand Up* (bangkit dari duduk/tidur)
13. `Fall_Backward.fbx` — *Falling Back Death / Stumble Backwards* (terpental / komedi)
14. `Look_Around_Creepy.fbx` — *Looking Behind / Nervously Look Around* (horor / thriller)
15. `Victory_Smug.fbx` — *Victory Idle / Hip Hop Dancing* (selebrasi aura / jomok)

> **Catatan:** Meskipun folder ini masih kosong, `mixamo_nla_helper.py` sudah otomatis memuat seluruh paket animasi KayKit yang ada di `Aura-Video/Assets/CC0-Models/Rig_Medium_*.glb` (`Idle`, `Walk`, `Run`, `Wave`, `Interact`, dst.) sebagai cadangan instan!
