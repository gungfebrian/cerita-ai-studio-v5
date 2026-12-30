"""Semua episode. audio.py P02: suara V5 + pengganti di pilihan.json -> campur.wav, bersih per lapisan, ucapan.json (mulut), cues.json (subtitle). Rumus mix sama dengan V5."""
import csv, difflib, json, re, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy import signal
from scipy.ndimage import maximum_filter1d, uniform_filter1d
sys.dont_write_bytecode = True
EP = sys.argv[1]; B = Path(__file__).resolve().parent; P = B/EP; LAB = B.parent; SB = LAB.parents[1]/"Serial-Section-B/01-Tanda-Tangan-Hari-Jumat"; SR, FPS = 48000, 24
A, TAG, MASTER = (P/"Audio", "pe03", "Asep_Ep3_master.wav") if EP == "E03" else (SB/f"Part-{EP[1:]}/Audio", EP.lower(), f"SB01_{EP}_master.wav")
sys.path[:0] = [str(LAB), str(SB/"Mesin-Audio")]
import audiolib as al
from character_acting import spectral_visemes
get = lambda f: json.loads(Path(f).read_text())
TL = get(A/f"timeline_{TAG}.json"); ROW = {l["id"]: l for l in TL["lines"]}
PAN = {"aris": -.10, "bagas": .14, "damar": 0., "narator": 0.}; GAIN = .766; RUANG = (.55, .16, 3200, 9, 3) if EP == "P01" else (.35, .10, 3600, 12, 3)  # kantor / ruang makan, sama dengan V5
stem = lambda n: sf.read(str(A/f"stems/{n}.wav"))[0]/.7
def bersih(t): return re.sub(r"[^a-z0-9 ]", "", t.lower().replace("-", " ")).split()
def potong_cue(teks, kata, t0):
    """Awal tiap cue = awal kata pertamanya di suara yang dipakai. Jumlah kata harus sama, kalau tidak subtitle bukan ucapan."""
    n = 0; out = []
    for s in teks:
        out.append(round(t0+kata[n]["s"], 3)); n += len(bersih(s.replace("/", " ").replace("[", "").replace("]", "")))
    if n != sum(len(bersih(k["word"])) for k in kata): raise ValueError(f"kata subtitle {n} != kata terdengar {[k['word'] for k in kata]}")
    return out
def cues_naskah():
    """L02|teks/baris dua -> waktu dari kata yang benar-benar terdengar. Ejaan boleh beda (jam 11 = jam sebelas), urutan kata tidak."""
    grup = {}; out = []
    for l in (P/"cues_naskah.txt").read_text().splitlines(): k, t = l.split("|"); grup.setdefault(k, []).append(t)
    if list(grup) != list(ROW): raise ValueError(f"baris subtitle {list(grup)} != suara {list(ROW)}")
    for n, (k, teks) in enumerate(grup.items()):
        row = ROW[k]; kata = KATA.get(k, row["words"]); tok, awal = [], []
        for t in teks: awal.append(len(tok)); tok += bersih(re.sub(r"[/\[\]]", lambda m: " " if m[0] == "/" else "", t))
        ucap = [(b, w["start"]) for w in kata for b in bersih(w["word"])]; waktu = {len(tok): kata[-1]["end"], 0: row["start"]}
        for a, b, m in difflib.SequenceMatcher(None, tok, [u for u, _ in ucap], autojunk=False).get_matching_blocks():
            for i in range(m): waktu[a+i] = ucap[b+i][1]
        t = np.interp(awal, sorted(waktu), [waktu[i] for i in sorted(waktu)]); t[0] = row["start"]; batas = ROW[list(ROW)[n+1]]["start"] if n+1 < len(ROW) else TL["total_duration"]; akhir = min(kata[-1]["end"]+.25, batas)
        if beda := [a for a in awal if a not in waktu]: print("[SUBTITLE] awal diperkirakan:", k, [tok[a] for a in beda])
        if (np.diff([*t, akhir]) < .45).any(): raise ValueError(f"{k}: subtitle terlalu singkat {np.round(np.diff([*t, akhir]), 2)}")
        out += [dict(start=round(float(a), 3), end=round(float(b), 3), teks=s) for s, a, b in zip(teks, t, [*t[1:], akhir])]
    return out, get(P/"cue_tata.json") if (P/"cue_tata.json").is_file() else []
KATA = {}
def paskan(x, kata, ruang):
    """Ambilan yang sedikit terlalu panjang: rapatkan jeda diam dulu, lalu percepat paling banyak 8 persen tanpa mengubah nada."""
    al.MAXGAP = .16; x, kata = al.tighten(x, kata); d = len(x)/SR
    if d > ruang:
        if d/ruang > 1.08: raise ValueError(f"{d:.2f} dtk tidak muat di {ruang:.2f} dtk")
        k = d/ruang; y = subprocess.run(["ffmpeg", "-v", "error", "-f", "f64le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"rubberband=tempo={k}:formant=preserved" if "rubberband" in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout else f"atempo={k}", "-f", "f64le", "-"], input=x.astype("<f8").tobytes(), stdout=subprocess.PIPE, check=True).stdout
        x = np.frombuffer(y, "<f8").copy(); kata = [dict(w, s=w["s"]/k, e=w["e"]/k) for w in kata]; print(f"[SUARA] dipercepat {100*(k-1):.1f} persen")
    return x, kata
def baca_cues():
    if (P/"cues_naskah.txt").is_file(): return None, None
    raw = [l.split("|") for l in (P/"cues.txt").read_text().splitlines()]; tata = get(P/"cue_tata.json")
    return [dict(start=float(t), end=float(raw[i+1][0]), teks=s) for i, (t, s) in enumerate(raw) if s], tata
def main():
    pilih = {k: v for k, v in get(P/"pilihan.json").items() if not k.startswith("_")} if (P/"pilihan.json").is_file() else {}; ukur = get(P/"suara/ukur.json") if pilih else {}; dlg = stem("dialog"); ucap = {}
    for r in csv.DictReader(open(A/f"lipsync_{TAG}.csv")):
        for who in set(r)-{"frame"}:
            if float(r[who]) > 0: ucap[r["frame"]] = [who, float(r[who]), ""]
    cues, tata = baca_cues(); laporan = {}
    for k, take in pilih.items():
        row = ROW[k]; who = row["speaker"]; q = ukur[take]
        if q["cakupan"] < .85 or not 80 <= q["f0"] <= 185: raise ValueError(f"{take} tidak lolos gerbang suara: {q['cakupan']}, {q['f0']} Hz")
        x = sf.read(str(P/f"suara/take/{take}.wav"))[0]; ruang = row["end"]-row["start"]; kata = q["kata"]
        if EP != "P01": x, kata = paskan(x, kata, ruang+.12)
        if len(x)/SR > ruang+.13: raise ValueError(f"{take} {len(x)/SR:.2f} dtk melebihi slot {ruang:.2f} dtk")
        y = al.dsp(x, who, None if who == "narator" else RUANG)[:len(x)]; f = 384; y[-f:] *= np.linspace(1, 0, f)
        a, z = round(row["start"]*SR), round((row["end"]+.12)*SR); dlg[a:z] = 0
        g = GAIN if EP == "P01" and who != "narator" else np.sqrt((stem("dialog")[a:z]**2).sum()/2/(y**2).sum()) if EP != "P01" else np.abs(stem("dialog")[a:z]).max()/np.abs(y).max()
        dlg[a:a+len(y)] = y[:, None]*np.sqrt([1-PAN[who], 1+PAN[who]])*g
        f0 = int(row["start"]*FPS); [ucap.pop(str(f), None) for f in range(f0-1, int(row["end"]*FPS)+5) if ucap.get(str(f), [""])[0] == who]
        if who != "narator":
            w = P/f"suara/pakai_{k}.wav"; sf.write(str(w), y, SR, subtype="PCM_24"); lead = row["start"]-f0/FPS
            for j, (v, sh) in enumerate(spectral_visemes(w, [dict(start=c["s"]+lead, word=c["word"]) for c in kata], lead=lead)):
                if v: ucap[str(f0+j+1)] = [who, v, sh]
        KATA[k] = [dict(word=c["word"], start=row["start"]+c["s"], end=row["start"]+c["e"]) for c in kata]
        laporan[k] = dict(take=take, dtk=round(len(x)/SR, 2), slot=round(ruang, 2), f0=q["f0"], cakupan=q["cakupan"])
        if cues is None: continue
        idx = [i for i, c in enumerate(cues) if row["start"]-.2 <= c["start"] < row["end"]-.2]
        for i, t in zip(idx, potong_cue([cues[i]["teks"] for i in idx], q["kata"], row["start"])): cues[i]["start"] = max(t, cues[i]["start"] if i == idx[0] else 0)
        for i, j in zip(idx, idx[1:]): cues[i]["end"] = cues[j]["start"]
        cues[idx[-1]]["end"] = min(cues[idx[-1]]["end"], round(row["start"]+q["kata"][-1]["e"]+.25, 3))
    if cues is None: cues, tata = cues_naskah()
    mus, sfx, amb = map(stem, ("musik", "sfx", "ambien"))
    m = uniform_filter1d((uniform_filter1d(np.abs(dlg).sum(1), 4320) > .012).astype("float64"), 4320)[:, None]; mid = signal.sosfilt(signal.butter(2, [700, 4200], "bandpass", fs=SR, output="sos"), mus, axis=0)
    latar = (mus-.5*mid*m)*(1-.42*m)*.70+sfx*(1-.18*m)*.62+amb*.95; f = int(.35*SR); latar[-f:] *= np.linspace(1, 0, f)[:, None]
    ref = sf.read(str(A/MASTER))[0]; mix = dlg*1.2+latar; g = np.sqrt((ref**2).mean()/(mix**2).mean())
    for n, x in (("dialog", dlg*1.2*g), ("latar", latar*g), ("campur", mix*g)): sf.write(str(P/f"keluar/{n}.wav"), x, SR, subtype="FLOAT")
    (P/"ucapan.json").write_text(json.dumps(ucap)); shots = TL["shots"]; out = []
    for c in cues:
        accent = re.search(r"\[(.+?)\]", c["teks"]); y = 1260 if EP != "P01" else 1216
        for q in tata:
            if q["dari"] <= c["start"]+.01 < q["sampai"]: y = q["y"]
        out.append(dict(start=c["start"], end=c["end"], lines=c["teks"].replace("[", "").replace("]", "").split("/"), accent=accent[1] if accent else "", y=y))
    (P/"cues.json").write_text(json.dumps(out, ensure_ascii=False, indent=1)); (P/"cek/audio.json").write_text(json.dumps(laporan, indent=1)); print(json.dumps(laporan))
if __name__ == "__main__":
    (P/"keluar").mkdir(exist_ok=True); (P/"cek").mkdir(exist_ok=True); main()
