from extra import *
from extra import spec as base2
direct=[
'Clean studio recording, young Indonesian man speaking colloquial Jakarta Indonesian, soft and intimate, quietly asking his friend, then rushing in to reassure him with a sly smile',
'Close mic, Indonesian young man, exhausted with a shaky breath, softly confiding his loss in a close friend, clear dry voice',
'Studio quality, Indonesian young man, a hint of mischief underneath an innocent polite question',
'Dry clean studio voice acting, deep-voiced middle-aged Indonesian uncle, a dismissive chuckle, impatiently snatching a pen with a smug laugh',
'Close mic, elderly Indonesian man with a gravelly voice speaking slowly and distinctly, indignant, a breath of disbelief after rem, then tenderly addressing Mar',
'Clean studio recording, expressive young Indonesian man with Jakarta accent, amused, suddenly remembering, chuckling as he speaks',
'Close microphone, Indonesian young adult man, an intimate whisper with a small sinister laugh, sarcastic, deliberately slows down before the last phrase']
def spec(i,t):
 if t<4:return base2(i,t)
 p,l,a,b,text,*dirs=jobs[i];r=rows[p,l];w=r['speaker'];anchor=anchors[w] if t in (4,6) else None;seed=(t*73+51)*1009+int(l[1:])
 if i==4:text=['Om kamu nuduh saya nyuri onderdil rem. Mar.','Om kamu nuduh saya nyuri onderdil rem, Mar!','Om kamu nuduh saya nyuri onderdil rem, Mar!'][t-4]
 if i==0:text='Lo masih pegang buku kas Bapak, nggak? Sini, biar gue amankan di tempat gue.'
 if i==6:text='Jangan pernah menghentikan orang serakah, yang sedang buru-buru tanda tangan.'
 desc=direct[i] if t!=6 else ['Whispering urgently, nervous and out of breath, then smiling warmly','soft whisper','','','Speaking Indonesian clearly and very slowly, voice trembling in anger, about to cry','','Very quiet intimate whisper, a mocking chuckle, with deliberate slow pauses'][i]
 msg=f'({desc}){text}'
 sig=hashlib.sha256(json.dumps([model,hashlib.sha256(anchor.read_bytes()).hexdigest() if anchor else None,seed,msg,2.0,20]).encode()).hexdigest()[:16]
 return anchor,seed,msg,P/f'{i}-{t}-{sig}.wav'
if __name__=='__main__':
 import mlx.core as mx
 from mlx_audio.tts.utils import load_model
 m=load_model(model)
 for t in (4,5,6):
  for i in range(len(jobs)):
   if (t!=5 and i not in (0,4,6)) or (t==5 and i in (1,2,5)):continue
   anchor,seed,msg,file=spec(i,t)
   if file.exists():continue
   start=time.time(); mx.random.seed(seed)
   ch=[np.array(r.audio,dtype=np.float32).reshape(-1) for r in m.generate(text=msg,ref_audio=str(anchor) if anchor else None,cfg_value=2.,inference_timesteps=20,max_tokens=400)]
   w=trim(np.concatenate(ch));sf.write(str(file),w,48000,subtype='PCM_24');print(file.name,round(len(w)/48000,2),round(time.time()-start,1),flush=True);mx.clear_cache();gc.collect()
