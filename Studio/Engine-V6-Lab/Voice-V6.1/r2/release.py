from flat import *
from compare import process
from hend import spec as prev
from scipy.signal import resample_poly
import io,base64
out=Path(sys.argv[1]);SR=48000; words=get(D/'words.json')
def pause(s):return np.zeros(round(s*SR))
pick=[int(sys.argv[2]),2,3,0,1,2,1]
old=[0,2,6,0,9,0,4]
seq=[2,3,0,1,4,5,6]
def take(i,v):
 p,k,a,b,*_=jobs[seq[i]]
 a={0:5.625,2:3.27}.get(i,a);b={3:2.68,4:12,5:4.18}.get(i,b)
 if v==0:f=S/f'Part-{p}/Audio/clips/{k}.wav'
 else:
  f=prev(seq[i],old[i])[-1] if v==1 else spec(i,pick[i])[-1]
  if v==2:assert words[f.name]['cov']>=.85
  a=0;b=15
 x,sr=sf.read(str(f));assert sr==SR;x=x[round(a*sr):round(b*sr)].copy()
 if v:x=process(x,p,k)
 return norm(x)
def norm(x):
 x=x.copy();x[:384]*=np.linspace(0,1,384);x[-384:]*=np.linspace(1,0,384)
 r=np.sqrt(np.mean(x[:len(x)//960*960].reshape(-1,960)**2,axis=1))
 return x*min(.88/max(abs(x)),.117/np.sqrt(np.mean(r[r>max(r)*.06]**2)))
def save(n,x):
 f=out/n;sf.write(str(f),x,SR,subtype='PCM_16');r,sr=sf.read(str(f));assert sr==SR and np.isfinite(r).all() and max(abs(r))<.91;print(n,len(x)/SR)
def data(x):
 r=io.BytesIO();sf.write(r,resample_poly(x,1,2),24000,format='WAV',subtype='PCM_16')
 return 'data:audio/wav;base64,'+base64.b64encode(r.getvalue()).decode()
labels=[norm(sf.read(str(spec(i,0)[-1]))[0])*.62 for i in (7,8)]
def pair(a,b):
 return np.concatenate([pause(.1),labels[0],pause(.24),a,pause(.48),labels[1],pause(.24),b,pause(.25)])
names=['Damar','Om Aris','Bagas','Damar','Hendra','Asep','Damar']
notes=['Damar menguji pamannya sambil lalu. Dengarkan sambungan “Om mau baca” dan ujung “dulu”.','Aris ingin segera tanda tangan. Perhatikan seberapa cepat ia beralih ke “sini penanya”.','Bagas ingin mengambil buku kas tanpa terlihat memaksa. Perhatikan kejelasan “Bapak nggak”.','Damar menjawab pendek lalu memberi alasan. Dengarkan sapaan “Gas”.','Hendra tersinggung saat dituduh mencuri. “Onderdil rem, Mar” masih perlu diperiksa.','Asep baru ingat. Dengarkan perubahan dari mengingat ke menjawab.','Damar menyindir pelan. Bandingkan jeda setelah “serakah”. Versi asli memakai referensi suara yang berbeda.']
cache=[[take(i,v) for v in range(3)] for i in range(7)]
def talk(v):return np.concatenate([cache[0][v],pause(.05),cache[1][v]])
save('Damar-Aris-Dulu-Baru.wav',pair(talk(0),talk(2)))
save('Damar-Uji-Pertama-vs-Revisi.wav',pair(cache[0][1],cache[0][2]))
cards='';allclips=[]
for i,(a,b,c) in enumerate(cache):
 p,k=jobs[seq[i]][:2];print(names[i],p,k,round(sum(map(len,allclips))/SR,2))
 allclips.extend([pair(a,c),pause(.7)])
 line=jobs[seq[i]][4] if i!=4 else cases[4][1]
 cards+=f'<section><small>PART {p}　/　{k}</small><h2>{names[i]}</h2><blockquote>“{line}”</blockquote>'
 for label,x in [('Asli',a),('Uji pertama',b),('Revisi 2',c)]:
  cards+=f'<div><b>{label}</b><audio preload="none" controls src="{data(x)}"></audio></div>'
 cards+=f'<p>{notes[i]}</p></section>'
save('SB01-5-Karakter-Dulu-Baru.wav',np.concatenate(allclips[:-1]))
template=(P/'template.html').read_text()
html=template.split('<header>')[0].replace('Audisi SB01 · V6.1','Dialog SB01 · Revisi 2')+'''<header><small>SB01　/　V6.1　/　AUDISI 02</small><h1>Dengar bedanya</h1>
<p>Lima karakter, tujuh cuplikan. Putar satu versi lalu ketuk versi berikutnya. Pemutar sebelumnya akan berhenti.</p>
<p><b>Asli</b> diambil dari dialog Part 01–03. <b>Uji pertama</b> adalah pilihan B dari audisi sebelumnya. <b>Revisi 2</b> menguji penekanan kata dan jeda baru. Naskah tetap sama. Audio disetarakan untuk perbandingan tanpa musik.</p></header><main>'''+cards+'''</main><footer>Dialog direkam ulang secara sintetis dengan VoxCPM2 lokal. Belum diterapkan ke episode.</footer>\n<script>'''+template.split('<script>')[-1]
(out/'SB01-Dialog-3-Versi.html').write_text(html)
