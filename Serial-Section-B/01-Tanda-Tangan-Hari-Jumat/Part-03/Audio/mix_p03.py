"""Part 3: take terpilih -> timeline nyata -> SFX/ambien/musik -> master. Titik potong dari cap waktu kata Whisper."""
import sys; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"Mesin-Audio"))
from audiolib import *; import audiolib as al
R1 = (.45, .10, 3200, 11, 3); X = Mix("03", rooms=dict(L05=R1, L06=R1, L07=R1))
X.place(dict(L01=.28, L02=.22, L03=.25, L04=.45, L05=1.75, L06=.18, L07=.25, L08=.50, L09=.28, L10=.22, L11=.35+.15+.12)); S, w = X.S, X.wt
b = dict(lupa=w("L01", "dia")-.08, bangun=S["L02"][0]-.42, jam=w("L02", "jam")-.08, muka=w("L02", "muka"), pas=w("L02", "pas")-.06, tumpah=w("L02", "tumpah"), cabut=w("L03", "nih")-.05, gue=w("L03", "gue")-.06, bilangin=w("L03", "bilangin")-.06, melayang=w("L03", "melayang"), layar=S["L04"][0]-.05, pelat=w("L04", "pelat")-.05, motor=w("L04", "motor"), banting=w("L04", "dibanting"), daripada=w("L05", "daripada")-.08, cetak=S["L05"][1]-.02, kosong=S["L06"][0]-.50, habis=S["L06"][0]-.06, sisanya=w("L06", "sisanya")-.06, mau=w("L06", "mau")-.10, pena=w("L07", "sini")-.05, kesempatan=S["L08"][0]-.06, tepat=w("L08", "tepat")-.08, kunci=w("L08", "mengunci"), ttd=S["L08"][1]-.10,
    tapi=w("L09", "tapi")-.10, lapor=S["L10"][0]-.06, rekening=w("L10", "rekening")-.06, beku=w("L10", "dibekukan"), tagihan=S["L11"][0]-.06, sah=w("L11", "sah")-.10, aris=w("L11", "aris")-.12, vak1=S["L11"][1]-.06, vak1e=S["L12"][0], sadar=S["L12"][0]+.02, bukannya=w("L12", "tapi")-.06, tamat=S["L12"][0]+.05)
X.shots([0, b["bangun"], S["L03"][0]-.12, S["L05"][0]-.12, b["cetak"], S["L07"][0]-.12, S["L09"][0]-.12, S["L10"][0]-.12, S["L12"][0]-.06]); t = X.t; p = X.put
X.ambient("subuh", 0, t["Sh04"], 1.2); X.ambient("hujan", t["Sh04"], t["Sh07"], 1.); X.ambient("pagi", t["Sh07"], X.END, .9)
p(lp(thud(), 120), .02, .45)
for i in range(5): p(verb(step(True), .4, .2, 2200, 8, 6), .35+i*.52, .30, -.35+.06*i)
p(whoosh(.35), b["lupa"]-.15, .3); [p(click(700, .1), b["bangun"]+.02+.17*i, .8, -.2) for i in (0, 1)]; p(cloth_pat(), b["bangun"]+.30, .5)
p(whoosh(.35), b["jam"]-.15, .45); p(al.engine(2.6), b["jam"]-.1, .75, .1); p(thud(), b["muka"]-.05, .6); p(clink(2300), b["tumpah"], .45, -.2); p(whoosh(.3), b["pas"]-.12, .3); p(lp(noise(int(.5*SR)), 2200)*np.exp(-T(.5)*7), b["tumpah"]+.06, .10, -.2)
p(click(1900, .05), b["cabut"]+.5, .7, -.1); p(cloth_pat(), b["bilangin"]+.1, .5, .1); p(whoosh(.5, 300, 2200), b["melayang"]-.12, .55, .2)
p(whoosh(.38), b["layar"]-.10, .65); p(beep(1500), b["layar"]+.40, .6); p(thud(.8), b["pelat"], .5); p(al.engine(1.3), b["motor"]-.2, .35, .3); p(verb(slam(), .8, .35, 2400, 7, 8), b["banting"], 1.05)
# kantor: jumat malam
p(thunder(), t["Sh04"]-.1, .35, -.2); p(paper(.5), b["daripada"]+.2, .5)
d = (b["kosong"]-b["cetak"])/3
for i in range(3): p(al.printer(d*.86), b["cetak"]+i*d+.02, .95, .15); p(paper(.28), b["cetak"]+(i+.62)*d, .8, .15)
for i in range(3): p(beep(1760), b["kosong"]+.05+i*.17, .75, .15)
p(lp(thud(.8), 110), b["kosong"]+.05, .5); p(paper(.4), b["mau"], .7, -.1); p(lp(thud(.8), 160), b["mau"]+.35, .45)
p(paper(.45), t["Sh06"]+.1, .9, .1); p(click(2400, .05), b["pena"]+.55, .5); p(whoosh(.35), b["tepat"]-.16, .4); p(pen(max(1.4, b["ttd"]-b["kunci"]+.35)), b["kunci"]-.45, .95, .05); p(thud(), b["ttd"], .9); p(thunder(3.), b["ttd"]+.05, .4, .2)
# sabtu pagi
p(whoosh(.5, 300, 3200), t["Sh07"]-.25, .4); p(clink(2700, .3), t["Sh07"]+1.0, .16, .1); p(whoosh(.38), b["tapi"]-.05, .7); [p(verb(step(False), .4, .2, 2200, 8, 7), b["tapi"]+.45+i*.42, .55, .3-.1*i) for i in range(4)]
p(paper(.6), b["lapor"]+.4, .9); p(lp(thud(), 140), b["rekening"], .5); p(thud(), b["beku"], .6); p(paper(.7), b["tagihan"]+.1, 1.); p(whoosh(.35), b["sah"]-.15, .4); p(thud(), b["aris"]+.10, .95)
for i in range(int((S["L11"][1]-b["sah"])/.8)):
    for j, g in ((0, .55), (.25, .35)): p(beat(), b["sah"]+.1+i*.8+j, g)
for i in range(2): p(al.buzz(), b["vak1e"]+.55+i*1.0, .55, -.15); p(al.ringtone(), b["vak1e"]+.5+i*1.15, .8, -.15)
p(thud(), b["bukannya"], .7)
X.music(((0, b["lupa"], .4, .85), (b["lupa"], b["bangun"], .25, .65), (b["bangun"], b["jam"], .15, .45), (b["jam"], b["pas"], .85, 1.), (b["pas"], b["layar"], .15, .5), (b["layar"], t["Sh04"], .85, .95), (t["Sh04"], b["cetak"], .4, .75), (b["cetak"], b["habis"], .15, .4), (b["habis"], t["Sh06"], .45, .7), (t["Sh06"], b["tepat"], .55, .8), (b["tepat"], t["Sh07"], .95, 1.), (t["Sh07"], b["tapi"], .12, .5), (b["tapi"], t["Sh08"], .6, .8), (t["Sh08"], b["sah"], .7, .85), (b["sah"], b["vak1"], .95, 1.), (b["bukannya"], X.END, .75, .95)))
X.vacuum("vak1", b["vak1"], b["vak1e"]); X.finish(b, dict(asep=.10, aris=.10, damar=-.10), dict(L02="asep", L03="asep", L05="aris", L06="damar", L07="aris"))
