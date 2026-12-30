from pathlib import Path
import os,sys,zipfile,json,re,subprocess as sp
import numpy as np,soundfile as sf
root=Path(__file__).resolve().parent
os.chdir(root)
pilot=sys.argv[1]=='pilot'
start,end=(1257,1615) if pilot else (1,2099)
project='Pilot' if pilot else 'Part01';k=root/('Edit-'+project);k.mkdir(exist_ok=True)
a,b=(start-1)*2000,(end-1)*2000
if not pilot:
 sys.path.insert(0,str(root));sys.argv=['review','utils']
 from review import getimg
def getframe(f):
 if pilot:
  from PIL import Image
  return Image.open(root/'frames/06'/f'frame_{f:04d}.jpg').convert('RGB')
 return getimg(f)
cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s:v','360x640','-r','12','-i','-','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(k/'01-Visual.mp4')]
with sp.Popen(cmd,stdin=sp.PIPE) as p:
 for f in range(start,end,2):p.stdin.write(getframe(f).tobytes())
 p.stdin.close();assert p.wait()==0
signal,sr=sf.read('dialog.wav',start=a,stop=b);bg,sr=sf.read('background.wav',start=a,stop=b)
assert len(bg)==len(signal)==b-a and sr==48000
part=root.parents[3]/'Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Part-01/Audio'
ln=json.load(open(part/'timeline_p01.json'))['lines']
for who in ['bagas','aris','damar']:
 track=np.zeros_like(signal)
 for l in ln:
  if l['speaker']==who:
   x,y=max(0,int(l['start']*sr)-a),min(b-a,int((l['end']+.045)*sr)-a)
   if y<=x:continue
   track[x:y]=signal[x:y];signal[x:y]=0
 if np.max(abs(track))>.001:sf.write(str(k/(who.capitalize()+'.wav')),track,sr,subtype='PCM_24')
sf.write(str(k/'Narator.wav'),signal,sr,subtype='PCM_24')
sf.write(str(k/'Latar.wav'),bg,sr,subtype='PCM_24')
def tm(t):
 n=round(t*1000);return '00:%02d:%02d,%03d'%(n//60000,n//1000%60,n%1000)
def sec(t):return int(t[3:5])*60+float(t[6:].replace(',','.'))
srt=[]
for para in Path('P01.srt').read_text().strip().split('\n\n'):
 n,t,*s=para.splitlines();x,y=map(sec,t.split(' --> '));x=max(a/sr,x);y=min(b/sr,y)
 if y-x>.3:srt.append(f'{len(srt)+1}\n{tm(x-a/sr)} --> {tm(y-a/sr)}\n'+'\n'.join(s))
(k/'ID.srt').write_text('\n\n'.join(srt)+'\n')
(k/'Baca.txt').write_text('Buat proyek vertikal. Tarik visual dan setiap WAV ke trek masing-masing, semuanya mulai di 00:00. Impor ID.srt sekali. Latar berisi musik dan efek. Jika mengubah akting, selaraskan ucapan dengan mulut. Ekspor video dari editor. Blender hanya diperlukan jika gerakan perlu berubah.\n')
with zipfile.ZipFile(root/f'{project}-V61-Edit.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for f in sorted(k.iterdir()):z.write(f,f.name)
