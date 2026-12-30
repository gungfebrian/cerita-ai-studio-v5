from synth import *
D=[
'Young Indonesian man in his twenties, casual Jakarta accent, conspiratorial hushed voice, fake concern, smiling coaxingly as he rushes to offer help',
'Young Indonesian man, tired breathy whisper, voice cracking slightly, hiding grief from a close friend',
'Young Indonesian man with a low soft voice, asking a hesitant polite question, suppressing a sly smile, rising intonation',
'Middle aged Indonesian businessman, deep gravelly voice, scoffing and laughing dismissively, then impatiently demanding a pen',
'Older Indonesian mechanic, low rough trembling voice, deeply offended at being accused of stealing, stressing nyuri, softens at the end',
'Indonesian young man from Jakarta, sleepy then suddenly excited, laughing out loud as he remembers a funny incident',
'Young Indonesian man whispering a secret with a sarcastic chuckle, slows down on the last words'
]
def spec(i,t):
 if t<2: return base(i,t)
 p,l,a,b,text,*dirs=jobs[i];r=rows[p,l];w=r['speaker'];anchor=anchors[w] if t!=3 else None;seed=r['seed']*1009+int(l[1:]); msg=f'({D[i]}){text}'
 if i==4:msg=msg.replace('nuduh saya nyuri onderdil rem, Mar.', 'nuduh saya, nyuri onderdil rem, Mar!')
 sig=hashlib.sha256(json.dumps([model,hashlib.sha256(anchor.read_bytes()).hexdigest() if anchor else None,seed,msg,2.0,20]).encode()).hexdigest()[:16]
 return anchor,seed,msg,P/f'{i}-{t}-{sig}.wav'
from synth import spec as base
if __name__=='__main__':
 import mlx.core as mx
 from mlx_audio.tts.utils import load_model
 m=load_model(model)
 for t in (2,3):
  for i in range(len(jobs)):
   if i==6:continue
   anchor,seed,msg,file=spec(i,t)
   if file.exists():continue
   start=time.time(); mx.random.seed(seed)
   ch=[np.array(r.audio,dtype=np.float32).reshape(-1) for r in m.generate(text=msg,ref_audio=str(anchor) if anchor else None,cfg_value=2.,inference_timesteps=20,max_tokens=400)]
   w=trim(np.concatenate(ch));sf.write(str(file),w,48000,subtype='PCM_24');print(file.name,round(len(w)/48000,2),round(time.time()-start,1),flush=True);mx.clear_cache();gc.collect()
