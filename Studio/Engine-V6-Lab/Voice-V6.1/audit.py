import json,hashlib,glob,ast,sys
from pathlib import Path
import soundfile as sf
P=Path(__file__).resolve().parent
ROOT=P.parents[2]
S=ROOT/"Serial-Section-B/01-Tanda-Tangan-Hari-Jumat"
V={}
for item in ast.parse((S/'Mesin-Audio/voices.py').read_text()).body:
 if isinstance(item,ast.Assign) and getattr(item.targets[0],'id',None)=='V':
  for k,v in zip(item.value.keys,item.value.values):
   if k.value!='asep': V[k.value]={a.arg:ast.literal_eval(a.value) for a in v.keywords}
model='mlx-community/VoxCPM2-4bit'
anchors={w:S/'Part-01/Audio/anchors'/f"{w}_{hashlib.sha256(json.dumps(v).encode()).hexdigest()[:8]}.wav" for w,v in V.items()}
anchors['asep']=ROOT/'Aura-Video/Assets/Audio-V4/anchors/studio_asep.wav'
def get(p):return json.loads(p.read_text())
if __name__=='__main__':
 print([(k,v.name,v.is_file())for k,v in anchors.items()])
 allrows=[]
 for i in ['01','02','03']:
  a=S/f'Part-{i}/Audio'
  t=get(a/f'timeline_p{i}.json')
  lines=get(a/f'lines_p{i}.json');picks=get(a/'picks.json')
  cache=get(a/'takes/cache.json')
  print(i,len(lines),t.get('total_duration'),round(sum(l['end']-l['start']for l in t['lines']if l['speaker']=='narator'),2))
  for l in lines:
   k=l['id'];w=l['speaker'];seed=picks[k];key=f'{k}_s{seed}'
   sig=lambda n:hashlib.sha256(json.dumps([model,n,l['instruct'],l['tts_text'],int(seed),2.,20]).encode()).hexdigest()[:16]
   cand=[anchors[w]] if w=='asep' else list(anchors[w].parent.glob(w+'_*.wav'))
   match=next((c.name for c in cand if sig(c.name)==cache.get(key)),None)
   src=a/f'clips/{k}.wav'
   same=src.exists() and (a/f'takes/{key}.wav').is_file() and src.read_bytes()==(a/f'takes/{key}.wav').read_bytes()
   row=next(b for b in t['lines'] if b['id']==k)
   allrows.append(dict(part=i,**l,anchor=match,default=match==anchors[w].name,seed=seed,clip_matches_take=same,start=row['start'],end=row['end']))
   if w!='narator' or k=='L01':print(k,w,match,same,round(sf.info(str(src)).duration,2),l['instruct'])
 print('matches',sum(bool(l['anchor']) for l in allrows),'defaults',sum(l['default']for l in allrows),'clips',sum(l['clip_matches_take'] for l in allrows))
 (P/'audit.json').write_text(json.dumps(allrows,ensure_ascii=False,indent=1))
