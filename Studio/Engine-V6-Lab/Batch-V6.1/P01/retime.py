from pathlib import Path
import json,sys
p=Path(__file__).resolve().parent
lab=p.parents[1];sys.path[:0]=[str(lab),str(lab/'Voice-V6.1')]
from compare import *
from character_acting import spectral_visemes
sr=48000
src=S/'Part-01/Audio';getj=lambda x:json.loads((src/x).read_text());tl=getj('timeline_p01.json')
scores=getj('takes/scores.json')
dlg,_=sf.read(str(p/'dialog.wav'));bg,_=sf.read(str(p/'background.wav'));rawref=sf.read(str(src/'stems/dialog.wav'))[0]/.7;scale=np.median(dlg[:240000][abs(rawref[:240000])>.03]/rawref[:240000][abs(rawref[:240000])>.03])
speech={}
for k,t,pan in [('L08',44,-.1),('L09',55,-.1),('L12',103,.14)]:
 row=next(r for r in tl['lines'] if r['id']==k);n=f'{k}_s{t}';sc=next(r for r in scores[k] if r['take']==n);assert sc['cov']>=.85
 w=sf.read(str(src/f'takes/{n}.wav'))[0];x=process(w,'01',k)
 f=int(row['start']*sr);stop=int((row['end']+(.12 if k=='L12' else .015))*sr)
 assert f+len(x)<=stop+20,(k,len(x),stop-f)
 dlg[f:stop]=0
 dlg[f:f+len(x)]=x[:,None]*np.sqrt([1-pan,1+pan])*scale
 wav=p/f'{k}.wav';sf.write(str(wav),x,sr,subtype='PCM_24')
 first=int(row['start']*24)
 for j,(v,sh) in enumerate(spectral_visemes(wav,[dict(start=it['s']+row['start']-first/24,word=it['word'])for it in sc['words']],lead=row['start']-first/24)):
  speech[str(first+j+1)]=[row['speaker'],v,sh]
(p/'speech.json').write_text(json.dumps(speech))
from scipy.ndimage import maximum_filter1d
mix=dlg+bg;mix*=np.minimum(1,.87/np.maximum(.01,maximum_filter1d(np.max(abs(mix),axis=1),1200)))[:,None]
for n,x in [('dialog',dlg),('mix',mix)]:sf.write(str(p/(n+'.wav')),x,sr,subtype='FLOAT')
