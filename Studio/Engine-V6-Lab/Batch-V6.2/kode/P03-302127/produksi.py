"""Antrean render HD. produksi.py P01 [06 07 ...]: tiap shot dicicil <300 dtk lewat guard, aman diulang kapan saja.
Berhenti menunggu bila suhu/memori/swap/disk melewati batas, memberi giliran kepada pekerjaan pendek lain."""
import json, shutil, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
import v62
B = Path(__file__).resolve().parent; ST = B/"status.json"
def garis(ep):
    A = B/ep; tl = A/"timeline.json"
    if not tl.is_file(): tl = v62.ROOT/f"Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Part-{ep[1:]}/Audio/timeline_p{ep[1:]}.json"
    return json.loads(tl.read_text())
def shots(ep): return [(s["id"][2:], s["start_frame"], s["end_frame"]) for s in garis(ep)["shots"]]
def target(ep):
    """frame yang benar-benar dirender 3D; sisanya dibuat efek akhir"""
    t = garis(ep); r = {}
    for n, a, b in shots(ep): r[n] = (a, round(t["beats"]["jeda"]*24)+1 if (ep, n) == ("P01", "02") else b)
    return r
def ada(ep, n): return len(list((B/ep/"hd"/n).glob("frame_*.jpg")))
def tulis(**k):
    d = json.loads(ST.read_text()) if ST.is_file() else {}; d.update(k, waktu=time.time()); tmp = ST.with_suffix(".tmp"); tmp.write_text(json.dumps(d, indent=1)); tmp.replace(ST)
def beku(ep):
    """Salinan kode untuk satu episode, supaya semua frame satu shot berasal dari kode yang sama."""
    K = B/"kode"/f"{ep}-{time.strftime('%d%H%M')}"; (K/ep).mkdir(parents=True, exist_ok=True)
    for f in [*B.glob("*.py"), *(B/ep).glob("*.py")]: shutil.copy2(f, K/f.relative_to(B))
    return K
def main(ep, *pilih):
    K = beku(ep); naskah = K/v62.skrip(ep).relative_to(B)
    T = target(ep); mulai, n0 = time.time(), sum(ada(ep, n) for n in T)
    for n in pilih or T:
        gagal = 0
        while not (ada(ep, n) >= T[n][1]-T[n][0]+1 and (B/ep/"hd"/n/"tuntas").is_file()):
            while (v62.LAB/"Output/lab.minta").exists(): time.sleep(1)
            if why := v62.aman():
                tulis(tahan=why); print(time.strftime("%H:%M"), "tunggu:", why, flush=True); time.sleep(3 if why == "render lain berjalan" else 30); continue
            try: r = v62.berat(B/ep, [*v62.BL, naskah, "--", ep, n, "hd"], v62.HD_MIB, B/ep/f"cek/hd_{n}.log", {"V62_ANGGARAN": "110", "V62_BASE": str(B)}, tunggu=False, boleh=(7,))
            except BlockingIOError: time.sleep(2); continue
            except SystemExit as e:
                gagal += 1; print(time.strftime("%H:%M"), f"GAGAL {ep} Sh{n} ke-{gagal}", str(e)[-400:], flush=True); tulis(gagal=f"{ep} Sh{n}: {str(e)[-200:]}")
                if gagal >= 4: raise
                time.sleep(15); continue
            gagal = 0
            if r.returncode == 0: (B/ep/"hd"/n/"tuntas").write_text("ok")
            now = sum(ada(ep, k) for k in T); total = sum(b-a+1 for a, b in T.values()); pace = (time.time()-mulai)/max(1, now-n0)
            tulis(episode=ep, shot=n, jadi=now, total=total, dtk_per_frame=round(pace, 2), sisa_menit=round((total-now)*pace/60), tahan="", gagal="")
            print(time.strftime("%H:%M"), ep, "Sh"+n, f"{now}/{total}", f"{pace:.2f} dtk/frame", flush=True)
    print("[TUNTAS]", ep, flush=True)
if __name__ == "__main__": main(*sys.argv[1:])
