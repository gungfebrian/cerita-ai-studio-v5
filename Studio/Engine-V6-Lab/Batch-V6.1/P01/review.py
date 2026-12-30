from pathlib import Path
import json,sys,re,subprocess as sp,os,fcntl
import numpy as np,soundfile as sf
from PIL import Image, ImageDraw, ImageFont,ImageEnhance,ImageFilter
base=Path(__file__).resolve().parent; lab=base.parents[1];sys.path[:0]=[str(lab),str(lab/'Voice-V6.1')]
from audit import S,get,P
from render_orchestrator_v6 import caption_strips
source=S/'Part-01/Audio'
mode=sys.argv[1]
if mode=='text':
 lines=[]
 for line in (base/'cues.txt').read_text().replace('membawa bubur','membawa sarapan').splitlines():
  t,txt=line.split('|');lines.append((float(t),txt))
 cues=[]
 for (t,s),(end,_) in zip(lines,lines[1:]):
  if not s: continue
  accent=re.search(r'\[(.+?)\]',s)
  cues.append(dict(start=t,end=end,lines=s.replace('[','').replace(']','').split('/'),accent=accent[1] if accent else '',y=1260))
 folder=base/'subs';folder.mkdir(exist_ok=True)
 for i,c in enumerate(cues):
  try:caption_strips([c],folder,360,87.42)
  except Exception as e:print(i,c,e)
 caption_strips(cues,folder,360,87.42)
 def tm(t):
  n=round(t*1000);return '00:%02d:%02d,%03d'%(n//60000,n//1000%60,n%1000)
 (base/'P01.srt').write_text(''.join(str(i+1)+'\n'+tm(c['start'])+' --> '+tm(c['end'])+'\n'+'\n'.join(c['lines'])+'\n\n' for i,c in enumerate(cues)))
 print(len(cues));sys.exit()
if mode=='audio':
 import scipy.signal as sig
 from scipy.ndimage import uniform_filter1d
 from compare import process
 sr=48000
 def rd(path):
  a,r=sf.read(str(path),dtype='float32');assert r==sr;return a
 t=get(source/'timeline_p01.json')
 dlg=rd(source/'stems/dialog.wav')/.7
 for k,take in [('L15',next((P/'r2').glob('6-1-*.wav')))]:
  row=next(l for l in t['lines'] if l['id']==k);w=process(rd(take),'01',k);f=round(row['start']*sr)
  assert len(w)<(row['end']-row['start'])*sr
  dlg[f:round(row['end']*sr)]=0;dlg[f:f+len(w)]=w[:,None]
 mus,sfx,amb=[rd(source/f'stems/{k}.wav')/.7 for k in ('musik','sfx','ambien')]
 m=uniform_filter1d((uniform_filter1d(abs(dlg).sum(1),4320)>.012).astype('float32'),4320)[:,None]
 mid=sig.sosfilt(sig.butter(2,[700,4200],btype='bandpass',fs=sr,output='sos'),mus,axis=0)
 bg=(mus-.5*mid*m)*(1-.42*m)*.70+sfx*(1-.18*m)*.62+amb*.95
 bg[-16800:]*=np.linspace(1,0,16800)[:,None]
 mix=dlg*1.2+bg
 ref=rd(source/'SB01_P01_master.wav')
 gain=np.sqrt(np.mean(ref**2)/np.mean(mix**2))
 for k,a in [('dialog',dlg*1.2),('background',bg),('mix',mix)]:
  x=a*gain
  if k=='mix':
   peak=np.max(abs(x),axis=1);from scipy.ndimage import maximum_filter1d
   x*=np.minimum(1,.87/np.maximum(.01,maximum_filter1d(peak,1200)))[:,None]
  sf.write(str(base/(k+'.wav')),x,sr,subtype='FLOAT')
 print(len(mix),gain);sys.exit()
layout=get(base/'subs/caption_layout.json'); layers=[(l,Image.open(l['file']).convert('RGBA')) for l in layout]
shots=get(source/'timeline_p01.json')['shots']
def jpg(f):
 n=next(q['id'][2:] for q in shots if q['start_frame']<=f<=q['end_frame'])
 return base/'frames'/n/f'frame_{f:04d}.jpg'
def getimg(f):
 t=(f-1)/24
 num=f
 if 14.125<=t<17.50:
  num=339 if t<15.064 else 339-2*int(95*((t-15.064)/(17.50-15.064))**1.32)
 if t>82.63:num=1983
 im=Image.open(jpg(num)).convert('RGB');assert im.size==(360,640)
 if 14.125<=t<17.50:
  x=np.array(im);x[::3]=(x[::3]*.7).astype('uint8');x[:,:,0]=np.roll(x[:,:,0],3,1);im=Image.fromarray(x);d=ImageDraw.Draw(im);d.text((165,149),'48 JAM SEBELUMNYA',anchor='mm',font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',20),fill='#ffec9a',stroke_width=2,stroke_fill='#151924')
 if t>82.63:
  im=Image.blend(im.filter(ImageFilter.GaussianBlur(radius=min(8,(t-82.63)*11))),Image.new('RGB',im.size,'#0d1a25'),min(.80,(t-82.63)*1.2))
  if t>83.1:
   d=ImageDraw.Draw(im);d.text((165,276),'BERSAMBUNG',anchor='mm',font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',27),fill='#ffda55')
 return im
def burn(im,f):
 t=(f-1)/24
 for l,c in layers:
  if l['start']<=t<l['end']:
   im.paste(c,(0,l['y']),c);break
 return im
def encode(name,start,stop):
 n=(stop-start)//2
 cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s:v','360x640','-r','12','-i','-','-ss',str((start-1)/24),'-t',str(n/12),'-i',str(base/'mix.wav'),'-map','0:v','-map','1:a','-c:v','libx264','-threads','2','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','-c:a','aac','-b:a','160k',str(base/(name+'.mp4'))]
 with sp.Popen(cmd,stdin=sp.PIPE) as proc:
  for f in range(start,stop,2):proc.stdin.write(burn(getimg(f),f).tobytes())
  proc.stdin.close();assert proc.wait()==0
 print(n,name,flush=True)
if mode=='pilot':encode('SB01-P01-Pilot-V61',1257,1615)
if mode=='full':encode('SB01-P01-V61-360p',1,2099)
