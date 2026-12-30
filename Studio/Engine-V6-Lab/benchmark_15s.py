"""SB01 · Damar di pintu, benchmark lokal 15 detik.

Dari Studio/Engine-V6-Lab, jalankan dengan python3 sistem yang mendukung waitid.

  python3 -B -m unittest -v motion_validator benchmark_15s
  python3 -B benchmark_15s.py --plan --preview --light
  python3 -B benchmark_15s.py --validate
  python3 -B benchmark_15s.py --preview --light   # Workbench 360×640, 12 fps
  python3 -B benchmark_15s.py --preview           # Eevee 4 sampel, hanya saat idle
  python3 -B benchmark_15s.py --pilot             # Workbench 720×1280, 24 fps + Audio/captions_id.json
  python3 -B benchmark_15s.py --hd                # Eevee 1080×1920, hanya saat idle

Tanpa opsi hanya menyusun rencana. Baca Output/<mode>/validation.json dan
checks/ShXX/motion.json untuk hasil bake 24 Hz. Hasil animatic ada di Output/QC.
Pakai perintah yang sama untuk melanjutkan cache. Jangan ubah aset selama proses.
Setiap shot memiliki koordinat lokal 1..N. Angka source adalah in-point gerak
tetap dalam pustaka aksi. Perubahan durasi tidak menggeser in-point shot lain.
Mix dan WAV dialog di Audio merupakan fixture tetap. Untuk edit suara, samakan
mix dan cue dialog baru sebelum menilai sinkronisasi. Gunakan durasi genap
di 24 Hz agar sampling 12 Hz selalu tepat sampai batas shot.

Dependensi baca-saja: GLB KayKit & modul rig dari Aura-Video, helper NLA dan kamera
di Studio/Alat, watchdog ../work/guard/render_guard.py relatif terhadap Cerita-AI.
Master_Damar.blend dan Master_Bagas.blend belum tersedia saat lab dibuat.
Rig V6 menggunakan Grip empat jari dan satu mulut flat, tanpa modifikasi aset di disk.
Ambang rotasi 45° per frame sumber adalah pilihan uji lokal. Stance memakai
dua titik referensi kaku per telapak saat terkunci, bukan deteksi tabrakan mesh.
"""

import sys

sys.dont_write_bytecode = True
import json, unittest
from pathlib import Path
from character_acting import spectral_visemes

HERE = Path(__file__).resolve().parent
# Source offsets into an immutable action, NOT positions on the edited episode timeline.
# id, action in, local duration, camera from -> to, aim from -> to, focal length
SHOTS = [
    ("Sh01", 0, 38, (0.47, -2.63, 1.65), (0.38, -2.63, 1.65), (-0.69, -1.465, 1.05), None, 35, 35),
    ("Sh02", 38, 40, (-0.40, -0.08, 1.66), (-0.46, -0.19, 1.66), (-0.69, -2.06, 1.56), None, 28, 29.4),
    ("Sh03", 78, 32, (1.63, -1.42, 1.24), (1.63, -1.61, 1.41), (-0.68, -2.09, 1.10), (-0.68, -2.09, 1.17), 27, 26),
    ("Sh04", 110, 36, (1.91, -0.54, 1.19), (2.33, -0.54, 1.19), "follow", None, 32, 28),
    ("Sh05", 146, 34, (2.51, 0.10, 1.2), None, "side", None, 27, 28),
    ("Sh06", 180, 40, (1.52, -0.46, 1.225), (1.48, -0.46, 1.225), (0.90, -0.175, 1.014), None, 26, 29),
    ("Sh07", 220, 26, (1.03, 1.29, 1.54), (0.87, 1.20, 1.54), (0.58, -0.58, 1.574), None, 26, 26.5),
    ("Sh08", 246, 42, (0.34, 1.79, 1.64), (0.31, 1.73, 1.64), (0.01, 0, 1.52), None, 28, 28),
    ("Sh09", 288, 36, (1.39, -0.55, 1.3), (1.50, -0.55, 1.3), (0.90, -0.18, 1.01), None, 27, 25),
    ("Sh10", 324, 36, (1.38, 1.26, 1.69), (1.07, 1.15, 1.58), (0.60, -0.63, 1.555), None, 28, 28.5),
]


def shots():
    audio = HERE / "Audio"
    speech = spectral_visemes(audio / "Bagas.wav", json.loads((audio / "words.json").read_text()))
    result = []
    for key, source, n, *camera in SHOTS:
        talking = key == "Sh08"
        lips = {"Bagas": speech[source - 200 : source - 200 + n]} if talking else {}
        result.append(
            dict(
                id=key,
                source=source,
                duration_frames=n,
                actor="Bagas" if talking else "Damar",
                sleeve="short" if talking else "long",
                role="dialogue" if talking else ("inner" if key == "Sh10" else "narration"),
                camera=camera,
                lighting=dict(sun=2.1, fill=95),
                lipsync=lips,
            )
        )
    return result


# Contract tests live next to this fixture. No Blender, assets or network needed beyond the local WAV.


class BenchmarkTests(unittest.TestCase):
    def test_edit_isolation(self):
        from render_orchestrator_v6 import signature
        from copy import deepcopy

        original = shots()

        def diff(new):
            return [
                a["id"]
                for a, b in zip(original, new)
                if signature(a, "fixture", "light") != signature(b, "fixture", "light")
            ]

        edit = deepcopy(original)
        edit[1]["duration_frames"] += 19
        for s in edit[2:]:
            s["start_frame"] = 999
        self.assertEqual(diff(edit), ["Sh02"])
        edit = deepcopy(original)
        for s in edit:
            s.update(subtitle="revisi", bgm_db=-14)
            s["lipsync"]["Offscreen"] = [[0.5, "wide"]]
        self.assertEqual(diff(edit), [])
        edit[7]["lipsync"]["Bagas"][0] = [0.35, "wide"]
        self.assertEqual(diff(edit), ["Sh08"])
        for field in ["camera", "lighting", "script", "sleeve"]:
            e = deepcopy(original)
            e[4][field] = "test"
            self.assertEqual(diff(e), ["Sh05"])

    def test_resume(self):
        from render_orchestrator_v6 import missing
        from tempfile import TemporaryDirectory

        with TemporaryDirectory(dir=HERE) as d:
            p = Path(d)
            (p / ".hash").write_text("v6")
            for i in (1, 3, 5):
                (p / f"frame_{i:04d}.jpg").write_bytes(b"\xff\xd8" + bytes(6000) + b"\xff\xd9")
            (p / "frame_0002.jpg").write_bytes(b"\xff\xd8\xff\xd9")
            (p / "frame_0004.jpg").write_bytes(b"\xff\xd8" + bytes(6000))
            self.assertEqual(missing(p, "v6", 6), [2, 4, 6])
            self.assertEqual(missing(p, "other", 6), list(range(1, 7)))

    def test_spring_and_cascade(self):
        from physics_contacts import Motion, look_and_reach

        self.assertEqual(
            [next(i for i in range(32) if look_and_reach(160 + i)[k] > 0) for k in range(4)], [0, 3, 6, 8]
        )
        m = Motion()
        self.assertLess(min(m.angle[296:]), 0)
        self.assertAlmostEqual(m.angle[-1], 0, places=5)
        self.assertLess(max(m.angle), 20)

    def test_fixture(self):
        data = shots()
        self.assertEqual(sum(s["duration_frames"] for s in data), 360)
        self.assertEqual(sum((s["duration_frames"] + 1) // 2 for s in data), 180)
        self.assertEqual(set(t for _, t in data[7]["lipsync"]["Bagas"]), {"wide", "closed", "narrow"})
        self.assertTrue(all(not s["lipsync"] for s in data if s["actor"] == "Damar"))


if __name__ == "__main__":
    from render_orchestrator_v6 import main

    main(shots(), HERE / "Audio/mix.wav")
