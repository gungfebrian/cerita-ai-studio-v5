"""Uji kontrak V6.2 atas kode dan hasil nyata. python3 -B Batch-V6.2/v62.py P01 uji"""
import json, re, sys, unittest
from pathlib import Path
sys.dont_write_bytecode = True
B = Path(__file__).resolve().parent; P = B/"P01"; get = lambda f: json.loads((P/f).read_text())
class Suara(unittest.TestCase):
    def test_pilihan_terukur_dan_bernada_pria(s):
        u = get("suara/ukur.json")
        for k, take in get("pilihan.json").items():
            if k.startswith("_"): continue
            with s.subTest(k): s.assertGreaterEqual(u[take]["cakupan"], .85); s.assertTrue(80 <= u[take]["f0"] <= 185)
    def test_ucapan_mengikuti_pilihan(s):
        for k, take in get("pilihan.json").items():
            if not k.startswith("_"): s.assertEqual(get("cek/audio.json")[k]["take"], take, "jalankan v62.py P01 audio lagi")
class Subtitle(unittest.TestCase):
    def test_urut_dan_tidak_bertumpuk(s):
        c = get("cues.json")
        for a, b in zip(c, c[1:]): s.assertLess(a["start"], a["end"]); s.assertLessEqual(a["end"], b["start"]+1e-6)
    def test_kata_harus_cocok_dengan_ucapan(s):
        src = (B/"audio.py").read_text(); ns = {"re": re}; i = src.index("def bersih"); exec(src[i:src.index("def cues_naskah")], ns)
        kata = [dict(word=w, s=i*.5, e=i*.5+.4) for i, w in enumerate("CCTV depan sudah beres sejak bulan".split())]
        s.assertEqual(ns["potong_cue"](["[CCTV depan] sudah beres", "sejak bulan"], kata, 10), [10, 12])
        with s.assertRaises(ValueError): ns["potong_cue"](["CCTV depan"], kata, 10)
class Gerak(unittest.TestCase):
    def test_gelas_bagas_tegak_di_tangan_dan_jauh_dari_meja(s):
        g = get("cek/gerak_06.json"); s.assertEqual(g["frame"], 359); s.assertLessEqual(g["jarak_maks_mm"], 12); s.assertLessEqual(g["miring_maks_deg"], 12); s.assertGreater(g["mebel_terdekat_mm"], 0)
class Hasil(unittest.TestCase):
    def test_semua_shot_yang_dirakit_lolos(s):
        f = sorted((P/"cek").glob("hasil_*.json")); s.assertTrue(f)
        for q in f:
            with s.subTest(q.stem): s.assertEqual(json.loads(q.read_text())["gagal"], [])
if __name__ == "__main__": unittest.main()
