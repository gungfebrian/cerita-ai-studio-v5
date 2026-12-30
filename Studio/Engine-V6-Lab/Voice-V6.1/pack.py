from compare import process
from hend import *
from scipy.signal import resample_poly
import io,base64
out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
SR=48000
def quiet(s):return np.zeros(round(s*SR))
def read(i,t):
 p,k,a,b,*_=jobs[i]
 if t==-1:
  f=S/f'Part-{p}/Audio/clips/{k}.wav'
  a={0:3.27,2:5.625}.get(i,a);b={1:2.68,5:4.18}.get(i,b)
 else:
  f=spec(i,t)[-1];a=0;b=15
  assert words[f.name]['cov']>=.85
 x,sr=sf.read(str(f));assert sr==SR
 x=x[round(a*sr):round(b*sr)].copy()
 if t>=0:x=process(x,p,k)
 x[:360]*=np.linspace(0,1,360);x[-360:]*=np.linspace(1,0,360)
 r=np.sqrt(np.mean(x[:len(x)//960*960].reshape(-1,960)**2,axis=1))
 return x*min(.89/max(abs(x)),.115/np.sqrt(np.mean(r[r>max(r)*.06]**2)))
def save(n,x):
 f=out/n;sf.write(str(f),x,SR,subtype='PCM_16');r,sr=sf.read(str(f));assert sr==SR and np.isfinite(r).all() and max(abs(r))<.91;print(n,len(x)/SR)
def data(x):
 r=io.BytesIO();sf.write(r,resample_poly(x,1,2),24000,format='WAV',subtype='PCM_16')
 return 'data:audio/wav;base64,'+base64.b64encode(r.getvalue()).decode()
words=get(P/'words.json')
best=[6,0,0,2,int(sys.argv[2]),0,4]
order=[2,3,0,1,4,5,6]
names=['Bagas','Damar','Damar','Om Aris','Hendra','Asep','Damar']
cues=['Mengorek informasi sambil menawarkan bantuan. Kata “kas” masih perlu dicek.','Mencari alasan sambil terlihat lelah. Dengarkan pemisahan “ada” dan “Gas”.','Menawarkan halaman empat dengan sopan sambil menguji pamannya.','Menepis pertanyaan lalu mendesak minta pena. Napasnya cukup menonjol.','Menahan sakit hati saat membela diri. Perhatikan pelafalan “onderdil rem, Mar”.','Baru ingat mobil itu. Pilihan C lebih spontan, tetapi warna suaranya berubah.','Membiarkan sindiran terdengar di akhir. B juga memakai referensi Damar dari Part 02–03.']
parts=[];cards=''
for i in order:
 p,k,_,_,line,*_=jobs[i]
 a=read(i,-1);b=read(i,best[i]);clips=[('A • Lama',a),('B • Arahan baru',b)]
 if i in [0,1,5]:clips.append(('C • Uji suara lain',read(i,5 if i==0 else 3)))
 print(names[i],p,k,round(sum(map(len,parts))/SR,2),best[i])
 parts.extend([a,quiet(.53),b,quiet(1.05)])
 cards+=f'<section><small>PART {p} &nbsp; / &nbsp; {k}</small><h2>{names[i]}</h2><blockquote>“{line}”</blockquote>'
 for label,x in clips:
  cards+=f'<div><b>{label}</b><audio preload="none" controls src="{data(x)}"></audio></div>'
 cards+=f'<p>{cues[i]}</p></section>'
save('SB01-V61-AB.wav',np.concatenate(parts[:-1]+[quiet(.18)]))
save('SB01-V61-P03-Damar-Aris.wav',np.concatenate([read(2,-1),quiet(.12),read(3,-1),quiet(.92),read(2,best[2]),quiet(.04),read(3,best[3]),quiet(.15)]))
(out/'SB01-V61-Audisi.html').write_text((P/'template.html').read_text().replace('<!--cards-->',cards))
