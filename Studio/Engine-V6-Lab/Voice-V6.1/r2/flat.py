from more import *
from more import spec as other
cases[0]=('damar','Om mau baca halaman keempatnya dulu?',cases[0][-1]+('Pria muda bicara cepat dan sopan, seolah cuma formalitas, nada tetap rata','A casual quick offer in a single breath. Indonesian young man, deadpan matter of fact.','Pria muda bertanya singkat sambil lalu, sedikit menekankan keempatnya, ujung suara datar','Young Indonesian man calmly speaking quickly to his uncle, one breath, even low tone'))
def spec(i,t):
 if i!=0 or t<3:return other(i,t)
 w,text,d=cases[i];anchor=anchors[w];seed=54181+t*114
 if t in (4,6):text=text[:-1]+'.'
 msg='('+d[t]+')'+text
 sig=hashlib.sha256(json.dumps([model,hashlib.sha256(anchor.read_bytes()).hexdigest(),seed,msg,2.0,20]).encode()).hexdigest()[:16]
 return anchor,seed,msg,D/f'{i}-{t}-{sig}.wav'
if __name__=='__main__':
 import mlx.core as mx
 from mlx_audio.tts.utils import load_model
 m=load_model(model)
 for i in [0]:
  for t in range(3,len(cases[i][2])):
   anchor,seed,msg,file=spec(i,t)
   if file.exists():continue
   start=time.time();mx.random.seed(seed)
   ch=[np.array(r.audio,dtype=np.float32).reshape(-1) for r in m.generate(text=msg,ref_audio=str(anchor),cfg_value=2.,inference_timesteps=20,max_tokens=400)]
   w=trim(np.concatenate(ch));sf.write(str(file),w,48000,subtype='PCM_24');print(file.name,round(len(w)/48000,2),round(time.time()-start,1),flush=True);mx.clear_cache();gc.collect()
