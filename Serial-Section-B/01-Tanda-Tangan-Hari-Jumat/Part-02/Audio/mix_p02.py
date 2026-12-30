"""Part 2: take terpilih -> timeline nyata -> SFX/ambien/musik -> master. Titik potong diambil dari cap waktu kata Whisper."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"Mesin-Audio"))
from audiolib import *; import audiolib as al
R1 = (.35, .10, 3600, 12, 3); R2 = (.6, .17, 3000, 9, 3); X = Mix("02", rooms=dict(L02=R1, L04=R1, L08=R1, L10=R2, L11=R2)); S = X.S = {}
X.place(dict(L01=.30, L02=.25, L03=.28, L04=.25, L05=.45, L06=.22, L07=.30, L08=.48, L09=.28, L10=.35+.15+.12, L11=.40)); S, w = X.S, X.wt
b = dict(makam=0, cocok=w("L01", "kami")-.04, kolong=w("L01", "justru")-.06, bukukas=w("L02", "lo")-.08, sini=w("L02", "sini")-.05, profil=S["L03"][0]-.08, peluru=w("L03", "peluru"), semalam=w("L04", "semalam")-.06, ketik=S["L05"][0]-.08, jempol=w("L05", "mengetik"), k1=w("L05", "aman"), k2=w("L05", "bukti"), k3=w("L05", "kosong"), kirim=w("L05", "kosong", end=True)+.02,
    draf=w("L06", "membawa")-.05, jebakan=w("L07", "jebakan"), buka=w("L07", "begitu")-.08, rumah=w("L07", "rumah")-.42, mobil=w("L07", "mobil"), biru=w("L08", "map")-.05, tapi=w("L08", "tapi")-.05, merah=w("L08", "map", 1)-.10, pecat=S["L10"][0]-.10, padahal=w("L10", "padahal")-.06, vak1=S["L10"][1]-.06, vak1e=S["L11"][0], zum=w("L11", "tapi")-.10, saksi=w("L11", "dan")-.08, sorot=w("L11", "sorot")-.10, pos=w("L12", "pos")-.22, orang=w("L12", "orang")-.05, tamat=S["L12"][0]+.05)
X.shots([0]+[S[i][0]-.12 for i in ("L02", "L04", "L06", "L08", "L09", "L11", "L12")], headers=dict(Sh01=(b["cocok"], "UMPAN PERTAMA"))); t = X.t; p = X.put
# ambien per tempat
X.ambient("hujanluar", 0, b["cocok"]); X.ambient("pagi", b["cocok"], t["Sh04"], 1.0); X.ambient("siang", t["Sh04"], t["Sh06"], .9); X.ambient("bengkel", t["Sh06"], b["pos"], 1.); X.ambient("hujan", t["Sh06"], b["pos"], .35); X.ambient("subuh", b["pos"], X.END, 1.3)
# makam -> match cut
p(thunder(), 0, .42, -.2); p(thud(), .02, .5); p(cloth_pat(), .55, .55, -.15); p(cloth_pat(), b["cocok"]-.05, 1.0, -.15); p(whoosh(.36), b["cocok"]-.24, .5); p(clink(2500), b["cocok"]+.55, .24, -.1); p(cloth_pat(), b["cocok"]+.95, .55, -.15); p(whoosh(.7, 160, 1200), b["kolong"]-.05, .5); p(notif(), b["kolong"]+.95, .55, .15); p(lp(thud(.6), 90), b["kolong"]+1.0, .6)
# meja makan
for i in range(5): p(clink(3300+120*(i % 2), .25), S["L03"][0]+.3+i*.55, .07, .1)
p(cloth_pat(), b["bukukas"]+.02, .35); p(whoosh(.3), b["profil"]-.15, .3); p(thud(.7), b["peluru"], .45)
for i in range(6): p(clink(3100+90*(i % 3), .25), t["Sh03"]+.35+i*.62, .06, -.1)
p(whoosh(.35), b["ketik"]-.16, .4)
for a, z, n in ((b["jempol"], b["k1"], 7), (b["k1"], b["k2"], 5), (b["k2"], b["k3"], 5), (b["k3"], b["kirim"], 5)):
    for i in range(n): p(keytap(), a+(z-a)*(i+.3*rng.random())/n, .26, .12)
p(whoosh(.28, 700, 5000), b["kirim"], .55, .1); p(notif(), b["kirim"]+.10, .35, .1); p(lp(thud(.6), 90), b["kirim"]+.05, .7)
# notaris
p(paper(.6), t["Sh04"]+.5, .6); p(paper(.5), b["draf"], .6, .1); p(lp(thud(.9), 160), b["jebakan"], .55); p(whoosh(.3), b["buka"]-.12, .35); p(paper(.8), b["buka"], 1., .1); p(whoosh(.35), b["rumah"]-.14, .35); p(lp(thud(.9), 120), b["rumah"]+.15, .7); p(click(1500, .06), b["mobil"], .5, .2); p(paper(.4), b["biru"], .7, -.15); p(paper(.4), b["merah"], .7, .15); p(cloth_pat(), b["merah"]+.42, .9, .15); p(thud(), S["L08"][1]-.15, .7)
# bengkel
for i, (d, f) in enumerate(((.35, 620), (1.25, 700), (2.2, 560), (3.3, 660))): p(clank(f), t["Sh06"]+d, .20, .1*(-1)**i)
p(clank(430), S["L10"][0]+.15, .22); p(thud(.8), b["padahal"], .4); p(whoosh(.35), b["zum"]-.16, .45); p(thud(), b["zum"]+.06, .55)
for i in range(int((S["L11"][1]-b["zum"])/.88)):
    for j, g in ((0, .5), (.26, .32)): p(beat(), b["zum"]+.4+i*.88+j, g)
p(al.engine(2.2), b["sorot"]-.75, .60, .45); p(whoosh(.8, 200, 1800), b["sorot"]-.35, .4, .2); p(whoosh(.35), b["pos"]-.16, .4); p(lp(thud(), 110), b["orang"], .75)
for i in range(3): p(verb(step(True), .4, .2, 2200, 8, 6), b["pos"]+.25+i*.55, .32, -.3+.15*i)
X.music(((0, b["cocok"], .35, .95), (b["cocok"], b["kolong"], .18, .6), (b["kolong"]+.1, t["Sh02"], .75, .95), (t["Sh02"], b["profil"], .25, .65), (b["profil"], t["Sh03"], .65, .9), (t["Sh03"], b["ketik"], .22, .6), (b["ketik"], t["Sh04"], .85, 1.), (t["Sh04"], b["jebakan"], .35, .75), (b["jebakan"], t["Sh05"], .75, .9), (t["Sh05"], b["tapi"], .4, .7), (b["tapi"], t["Sh06"], .85, .9), (t["Sh06"], b["pecat"], .3, .7), (b["pecat"], b["vak1"], .5, .7), (b["zum"], t["Sh08"], .8, .8), (t["Sh08"], X.END, .75, .95)))
X.vacuum("vak1", b["vak1"], b["vak1e"]); X.finish(b, dict(bagas=.12, damar=-.06, hendra=.08), dict(L02="bagas", L04="damar", L08="damar", L10="hendra", L11="hendra"))
