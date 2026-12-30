from audition import *
from audition import spec as base
for i,text,dirs in [
 (2,'Lo masih pegang buku kas Bapak nggak? Sini biar gue amankan di tempat gue.',('A young man talking to his friend, slow clear question, then reassuring and friendly, conversational rhythm','Suara pria muda yang mengobrol ringan dengan teman, menekankan buku kas Bapak secara jelas')),
 (5,'Oh mobil hitam gede malam sebulan lalu itu? Inget lah Bang.',('Pemuda menjawab spontan sambil senyum, menekankan kata inget dan mengakhiri dengan santai','A sleepy young Indonesian man suddenly recalling something, a knowing smile and an emphatic confident answer')),
 (6,'Jangan pernah menghentikan orang serakah yang sedang buru-buru tanda tangan.',('Pemuda bicara mengalir tenang dengan sedikit sindiran di kata serakah, akhir rendah',)),
 (1,'Ah formalitas notaris biasa. Sini penanya, Om tanda tangan sekarang biar besok beres.',('Pria paruh baya mengejek pelan lalu meraih pena, mantap ingin segera menyelesaikan urusan',))]:
 w,_,d=cases[i];cases[i]=(w,text,d+dirs)
def spec(i,t):
 if t<2 or i==0:return base(i,t)
 w,text,d=cases[i];anchor=anchors[w];seed=20774+101*t+i;msg='('+d[t]+')'+text
 sig=hashlib.sha256(json.dumps([model,hashlib.sha256(anchor.read_bytes()).hexdigest(),seed,msg,2.0,20]).encode()).hexdigest()[:16]
 return anchor,seed,msg,D/f'{i}-{t}-{sig}.wav'
if __name__=='__main__':
 import mlx.core as mx
 from mlx_audio.tts.utils import load_model
 m=load_model(model)
 for i in [2,5,6,1]:
  for t in range(2,len(cases[i][2])):
   anchor,seed,msg,file=spec(i,t)
   if file.exists():continue
   start=time.time();mx.random.seed(seed)
   ch=[np.array(r.audio,dtype=np.float32).reshape(-1) for r in m.generate(text=msg,ref_audio=str(anchor),cfg_value=2.,inference_timesteps=20,max_tokens=400)]
   w=trim(np.concatenate(ch));sf.write(str(file),w,48000,subtype='PCM_24');print(file.name,round(len(w)/48000,2),round(time.time()-start,1),flush=True);mx.clear_cache();gc.collect()
