"""Asep Ep3 "Mimpi Demam": take terpilih -> timeline nyata -> SFX sintetis + lagu -> master, lipsync, manifest.
Lagu: Studio/Assets-Music/true_aura_super_slowed_in_this_town_48k.wav; drop aslinya di 57,16 dtk dikunci tepat ke awal Sh06."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; A0 = Path(__file__).resolve().parent; ROOT = A0.parents[4]; sys.path.insert(0, str(ROOT/"Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Mesin-Audio"))
import audiolib as al; from audiolib import *
class MixE(Mix):
    def __init__(s):
        s.part = "e03"; s.PART = A0.parent; s.A = A0; al.A = A0; s.LN = json.loads((A0/"lines_pe03.json").read_text()); SC = json.loads((A0/"takes/scores.json").read_text()); PK = json.loads((A0/"picks.json").read_text()); s.C = json.loads((A0.parent/"E03_MimpiDemam_shots_and_beats_contract.json").read_text()); H = json.loads((A0/"headers.json").read_text()); s.V = {}; s.COV = []
        for q in s.C["shots"]: q["micro_header"] = H[q["id"]]
        for l in s.LN:
            t = next(r for r in SC[l["id"]] if r["take"].endswith(f"_s{PK[l['id']]}")); assert t["cov"] >= .85, (l["id"], t["cov"]); s.COV.append(t["cov"]); w, _ = sf.read(str(A0/"takes"/f"{t['take']}.wav")); y, ws = tighten(w, t["words"]); z = dsp(y, l["speaker"])
            if l["speaker"] == "tanah": z = np.tanh(2.6*flt(z, [350, 3400], "bandpass", 4))*.42; z += bp(noise(z.size), 500, 3200)*.006*(np.abs(z) > -1); z *= .165/np.sqrt((z[np.abs(z) > .01]**2).mean()); z *= min(1, .92/abs(z).max())     # sambungan telepon tanah
            sf.write(str(A0/"clips"/f"{l['id']}.wav"), z[:len(y)], SR, subtype="PCM_24"); s.V[l["id"]] = dict(y=z, d=len(y)/SR, ws=ws, l=l, cov=t["cov"])
    def finish(s, *a):
        super().finish(*a); (A0/"SB01_Pe03_master.wav").replace(A0/"Asep_Ep3_master.wav"); P = s.PART/"Blender/shots_manifest.json"; m = json.loads(P.read_text()); C = "../../../Serial-Section-B/01-Tanda-Tangan-Hari-Jumat"
        for q in m["shots"]: q["hash_inputs"] = [f"{C}/Part-01/Blender/sb01_core.py", "set_e03.py", "../Audio/lipsync_pe03.csv", "../Audio/timeline_pe03.json"]
        P.write_text(json.dumps(m, indent=1)); print("rata-rata Whisper take:", round(sum(s.COV)/len(s.COV), 3))
def bel(d=.9):   # dering telepon kuno dari dalam tanah
    t = T(d); x = sum(np.sin(2*np.pi*f*t+k)*g for k, (f, g) in enumerate(((1180, .5), (1490, .5), (2960, .22), (4180, .10)))); return x*(.25+.75*(np.sin(2*np.pi*21*t) > 0))*np.minimum(t/.006, 1)*np.clip((d-t)/.12, 0, 1)*.22
def retak(): t = T(.7); x = lp(noise(t.size), 900)*np.exp(-t*7)*.9; [x.__setitem__(slice(i, i+c.size), x[i:i+c.size]+c*g) for o, g in ((.05,.8),(.13,.6),(.21,.7),(.34,.4)) for i, c in ((int(o*SR), click(1300, .06)),)]; return x
def gemeretak(d): t = T(d); return bp(noise(t.size), 1500, 5200)*(signal.sawtooth(2*np.pi*13*t) > .55)*.16+np.sin(2*np.pi*2300*t)*(signal.sawtooth(2*np.pi*13*t+1) > .8)*.03
def guling(d): t = T(d); return lp(noise(t.size), 260)*(.5+.5*np.sin(2*np.pi*3.1*t))*.7*np.minimum(t/.2, 1)*np.clip((d-t)/.4, 0, 1)+np.sin(2*np.pi*(112+18*np.sin(2*np.pi*3.1*t))*t)*.10*np.clip((d-t)/.4, 0, 1)
def kipas(d): t = T(d); return bp(noise(t.size), 160, 900)*(.7+.3*np.sin(2*np.pi*4.5*t))*.10*np.minimum(t/.3, 1)*np.clip((d-t)/.3, 0, 1)
def denting(): return sum(np.pad(clink(f, .9), (round(o*SR), round(1.2*SR)-round(o*SR)))[:int(2.1*SR)]*.5 for f, o in ((1568, 0), (1976, .16), (2349, .32), (3136, .50)))
def naik(d): t = T(d); return (bp(noise(t.size), 700, 7000)*.18+sweep(180+900*(t/d)**2)*.10)*(t/d)**2.2
def subdrop(): t = T(2.6); return sweep(34+92*np.exp(-t*7))*np.exp(-t*1.5)*1.3+lp(noise(t.size), 700)*np.exp(-t*7)*.8
def tepuk(): t = T(.16); return bp(noise(t.size), 700, 4200)*np.exp(-t*42)*.8
def puf(): t = T(.6); return bp(noise(t.size), 300, 2600)*np.exp(-t*8)*np.minimum(t/.02, 1)*.45
X = MixE(); pj = {l["id"]: l["pause"]+.10 for l in X.LN}; pj.update(L07=1.35, L09=.55); X.place(pj, start=.55, tail=1.45); S, w = X.S, X.wt
b = dict(dering=.0, telp=S["L02"][0]-.10, hujan=S["L03"][0]-.10, sepeda=w("L03", "sepeda")-.08, kerok=w("L03", "dikerok")-.05, standar=S["L04"][0]-.06, pinjol=w("L05", "padahal")-.06, galon=S["L06"][0]+.30, kalau=w("L06", "kalau")-.06, vak=S["L06"][1]-.05, vake=S["L07"][0], santai=S["L07"][0]+.05, dorong=w("L07", "namanya")-.10, ring=w("L07", "rengginang"), drop=S["L07"][1]+.16, tepuk=S["L08"][0]+.35, padi=w("L08", "padi"), jalan2=w("L08", "karena")-.08, tendang=w("L08", "paham")-.12, takjub=S["L09"][0]-.05, hormat=w("L09", "tapi")-.08, plester=w("L10", "habis")-.10, dering2=S["L10"][1]+.42)
X.shots([0, S["L03"][0]-.16, S["L05"][0]-.14, S["L06"][0]-.14, S["L07"][0]-.10, b["drop"], S["L09"][0]-.20, S["L10"][0]-.18]); t = X.t; p = X.put; END = X.END
X.ambient("hujanluar", 0, t["Sh03"], .35); X.ambient("siang", t["Sh03"], t["Sh04"], 1.4); X.ambient("hujanluar", t["Sh04"], t["Sh06"], .35); X.ambient("siang", t["Sh06"], END, .8)
p(lp(bel(.50), 2600), .0, .9, .1); p(retak(), .10, .8, .1); p(bel(.8), .62, .35, .1); p(click(1700, .06), w("L01", "bangsat", end=True)+.05, .7, -.1); p(cloth_pat(), w("L01", "jam")-.05, .4); p(click(2100, .05), b["telp"], .9, .1)
for i in range(3): p(verb(step(True), .4, .2, 2200, 8, 6), t["Sh02"]+.08+i*.21, .6, -.4+.2*i)
p(whoosh(.40), b["sepeda"]-.18, .7); p(hp(noise(int((t["Sh03"]-b["sepeda"])*SR)), 1800)*.050*np.minimum(T(t["Sh03"]-b["sepeda"])/.2, 1)[:int((t["Sh03"]-b["sepeda"])*SR)], b["sepeda"], 1., .2); p(gemeretak(t["Sh03"]-b["sepeda"]-.05), b["sepeda"]+.05, .9, .2); p(clink(1900, .4), b["kerok"], .3, .2); p(thud(), b["standar"], .7)
p(kipas(t["Sh04"]-t["Sh03"]), t["Sh03"], 1., -.1); p(denting(), t["Sh03"]+.05, .5, -.1); p(denting(), b["pinjol"]+1.6, .3, .2); p(whoosh(.8, 300, 1800), b["pinjol"]+2.3, .35, .3)
p(thud(.8), t["Sh04"]+.02, .6); p(guling(2.4), b["galon"], 1., .1); p(clank(420), b["galon"]+1.0, .4, .1); p(whoosh(.35), b["kalau"]-.15, .5)
p(whoosh(.30), t["Sh05"]+.05, .5); p(whoosh(.5, 400, 3000), b["dorong"]+.05, .35); p(clink(3300, .8), b["dorong"]+.62, .35); p(thud(.7), b["dorong"]+.62, .5); p(naik(max(.6, b["drop"]-b["ring"]-.12)), b["ring"], .8)
p(subdrop(), b["drop"], 1.5); p(thunder(2.6), b["drop"], .4); [p(verb(step(True), .4, .2, 2200, 8, 7), b["drop"]+.30+i*.86, .55, .3-.1*i) for i in range(8)]; p(clank(980), b["tepuk"]+.02, .30, .2); p(puf(), b["tepuk"]+.45, .8, .25); p(tepuk(), b["tendang"]+.05, .7, -.1); p(bel(.25), b["tendang"]+.06, .5, -.1); p(whoosh(.45), b["tendang"]-.12, .7); p(denting(), b["tendang"]+.25, .45)
i = 0
while t["Sh07"]+.5+i*.52 < t["Sh08"]-.15: p(tepuk(), t["Sh07"]+.5+i*.52, .30, .05); i += 1
p(whoosh(.5, 300, 2400), b["hormat"], .4); p(puf(), b["hormat"]+.6, .4); p(cloth_pat(), t["Sh08"]+.1, .5); p(clink(2600, .4), b["plester"]+.1, .3); p(whoosh(.6, 300, 2200), b["plester"]-.1, .3)
p(lp(bel(.75), 2600), b["dering2"], .7, .1); p(lp(bel(END-b["dering2"]-.86), 2600), b["dering2"]+.86, .9, .1)
# ---- lagu: posisi lagu = waktu video + geser; drop 57,16 = awal Sh06
M, _ = sf.read(str(ROOT/"Studio/Assets-Music/true_aura_super_slowed_in_this_town_48k.wav")); g0 = int((57.16-t["Sh06"])*SR); assert g0 > 0; mus = M[g0:g0+X.N].copy(); low = signal.sosfiltfilt(signal.butter(3, 420, "lowpass", fs=SR, output="sos"), mus, axis=0); tt = np.arange(X.N)/SR
def env(K): return np.interp(tt, [k for k, _ in K], [v for _, v in K])[:, None]
tertutup = env([(0, .75), (t["Sh03"]-.1, .75), (t["Sh03"], .45), (t["Sh04"], .75), (b["vak"], .85), (b["vake"], .35), (b["drop"]-.14, .55), (b["drop"]-.12, 0), (b["drop"], 0), (t["Sh08"], 0), (t["Sh08"]+1., .75), (END, .75)])
buka = env([(0, 0), (b["drop"]-.004, 0), (b["drop"], 1.), (t["Sh07"]-.05, 1.), (t["Sh07"]+.15, .62), (t["Sh08"], .55), (t["Sh08"]+1., .0), (END, 0)])
X.mus += (low*tertutup*.80+mus*buka*1.05)*.62
for k, g_ in ((b["drop"], 1.),): pass
X.vacuum("vak", b["vak"], b["vake"]); X.finish(b, dict(asep=-.05, dedi=.10, tanah=.18), dict(L01="asep", L03="dedi", L06="dedi", L07="asep", L08="asep", L09="dedi"))
