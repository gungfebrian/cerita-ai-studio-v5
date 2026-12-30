from third import *
from third import spec as base3
jobs[4]=('02','L10',0,12,rows['02','L10']['tts_text'])
def spec(i,t):
 if t<7:return base3(i,t)
 anchor=anchors['hendra'];seed=(t*31+51)*1009+10
 desc=['A rough low weary male voice, deeply hurt by a false accusation, slowing down uneasily as he recalls the night','Pria tua menahan tangis, perih dituduh mencuri, suaranya gemetar lalu menarik napas pelan','Hurt and indignant elderly man speaking slowly and clearly, raw emotion and quiet anger, hushed confession'][t-7]
 msg=f'({desc}){jobs[4][4]}'
 sig=hashlib.sha256(json.dumps([model,hashlib.sha256(anchor.read_bytes()).hexdigest(),seed,msg,2.0,20]).encode()).hexdigest()[:16]
 return anchor,seed,msg,P/f'{i}-{t}-{sig}.wav'
if __name__=='__main__':
 import mlx.core as mx
 from mlx_audio.tts.utils import load_model
 m=load_model(model)
 for t in (7,8,9):
  for i in range(len(jobs)):
   if i!=4:continue
   anchor,seed,msg,file=spec(i,t)
   if file.exists():continue
   start=time.time(); mx.random.seed(seed)
   ch=[np.array(r.audio,dtype=np.float32).reshape(-1) for r in m.generate(text=msg,ref_audio=str(anchor) if anchor else None,cfg_value=2.,inference_timesteps=20,max_tokens=400)]
   w=trim(np.concatenate(ch));sf.write(str(file),w,48000,subtype='PCM_24');print(file.name,round(len(w)/48000,2),round(time.time()-start,1),flush=True);mx.clear_cache();gc.collect()
