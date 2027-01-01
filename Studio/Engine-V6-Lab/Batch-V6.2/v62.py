"""Pintu tunggal V6.2. Contoh: python3 -B Batch-V6.2/v62.py P01 audio | gambar 06 | still 06 1279,1471 | rakit 06 | uji
Satu pekerjaan berat pada satu waktu (Output/lab.lock) dengan guard memori, swap, suhu, dan disk."""
import fcntl, os, re, shutil, subprocess as sp, sys, time
from pathlib import Path
B = Path(__file__).resolve().parent; LAB = B.parent; ROOT = LAB.parents[1]
VENV = ROOT/"01R-Empat-Menit/Audio/.venv-voxcpm/bin/python"
_CODEX_PY = Path.home()/".cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
PIL = _CODEX_PY if _CODEX_PY.is_file() else (VENV if VENV.is_file() else Path(sys.executable))
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
_LOCAL_GUARD = ROOT/"Studio/Alat/render_guard.py"
GUARD = _LOCAL_GUARD if _LOCAL_GUARD.is_file() else LAB.parents[2]/"work/guard/render_guard.py"
out = lambda *c: sp.check_output(c, text=True)
def aman():
    if re.search(r"^\s*(blender|ffmpeg)\s*$", out("ps", "-axo", "ucomm="), re.M | re.I): return "render lain berjalan"
    if out("sysctl", "-n", "kern.memorystatus_vm_pressure_level").strip() != "1": return "memori tertekan"
    x, u = re.search(r"used = ([\d.]+)([GM])", out("sysctl", "-n", "vm.swapusage")).groups()
    if float(x)/(1024 if u == "M" else 1) > 6: return "swap di atas 6 GB"
    if shutil.disk_usage(LAB).free < 30*2**30: return "disk di bawah 30 GiB"
    if re.search(r"(?:Thermal_Level|Performance_Level)\s*=\s*[1-9]|CPU_Speed_Limit\s*=\s*[1-9]?\d\b", out("pmset", "-g", "therm")): return "suhu tinggi"
HD_MIB = 2048  # RULES-HARDWARE-MAC.md: render 3D HD --rss-mib 2048 --timeout 300; preview ringan tetap 1120
BL = [BLENDER, "-b", "-t", "2", "--factory-startup", "--python-exit-code", "1", "--python"]
skrip = lambda ep: B/ep/"gambar.py" if (B/ep/"gambar.py").is_file() else B/"gambar.py"  # Episode 2 punya adegan V6 sendiri
def berat(P, cmd, rss, log=None, env=None, timeout=300, tunggu=True, boleh=()):
    with (LAB/"Output/lab.lock").open("a") as k:
        minta = LAB/"Output/lab.minta"  # render panjang memberi giliran kepada pekerjaan pendek
        if tunggu: minta.touch()
        try: fcntl.flock(k, fcntl.LOCK_EX | (0 if tunggu else fcntl.LOCK_NB))
        finally: tunggu and minta.unlink(missing_ok=True)
        if why := aman(): raise SystemExit("Berhenti: "+why)
        full = [sys.executable, "-B", str(GUARD), "--rss-mib", str(rss), "--timeout", str(timeout), "--min-free-gib", "30", "--out-dir", str(P), "--log", str(P/"cek/guard.jsonl"), "--", "nice", "-n", "15", *map(str, cmd)]
        t = time.time(); r = sp.run(full, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", **(env or {})})
        if log: log.write_text(r.stdout)
        print("\n".join(l for l in r.stdout.splitlines() if re.search(r"\[(WAJAH|SELESAI|TATA|STILL|HD|RIG|WARNA\?)|Error|error|Traceback|^\{\"L|dBTP|dtk|cakupan", l))[-3000:]); print(f"{time.time()-t:.1f} dtk, kode {r.returncode}")
        if r.returncode and r.returncode not in boleh: raise SystemExit(r.stdout[-1800:])
        return r
def main(part, aksi, *a):
    P = B/part; (P/"cek").mkdir(exist_ok=True)
    if aksi == "suara": berat(P, [VENV, "-B", P/"Audio/voices.py" if part == "E03" else P/"suara/buat.py", *a], 6144, P/"cek/suara.log")
    elif aksi == "py": berat(P, [VENV, "-B", P/a[0], *a[1:]], 4096, P/f"cek/{Path(a[0]).stem}.log")
    elif aksi == "audio": berat(P, [VENV, "-B", B/"audio.py", part], 2048)
    elif aksi == "stillhd": berat(P, [*BL, skrip(part), "--", part, a[0], "hd"], HD_MIB, P/f"cek/hd_{a[0]}.log", {"V62_STILL": a[1], "V62_LEBAR": a[2] if len(a) > 2 else "1080"})
    elif aksi in ("gambar", "still"): berat(P, [BLENDER, "-b", "-t", "2", "--factory-startup", "--python-exit-code", "1", "--python", P/"visual.py", "--", a[0]], 1120, P/f"cek/{a[0]}.log", {"V62_STILL": a[1] if aksi == "still" else ""})
    elif aksi == "rakithd": berat(P, [PIL, "-B", B/"rakit_hd.py", part, *a], 1120, P/"cek/rakit_hd.log")
    elif aksi == "rakit": berat(P, [PIL, "-B", P/"rakit.py", *a], 1120)
    elif aksi == "uji": raise SystemExit(sp.call([str(PIL), "-B", "-m", "unittest", "-v", "uji_v62"], cwd=B))
    else: raise SystemExit(__doc__)
if __name__ == "__main__": main(*sys.argv[1:])
