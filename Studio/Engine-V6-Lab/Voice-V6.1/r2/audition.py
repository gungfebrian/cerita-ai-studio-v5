from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from synth import *
# Same words, remove punctuation that suggests a false turn. Never edit source scripts.
cases=[
('damar','Om mau baca halaman keempatnya dulu.',('Suara pria muda, tawaran sopan sambil lalu dalam satu tarikan napas, akhir rendah','Understated casual Indonesian speech, one connected phrase, subtle emphasis on keempatnya, flat ending','Suara pemuda menawarkan dengan santai dan sedikit senyum, kalimat mengalir cepat')),
('aris','Ah, formalitas notaris biasa. Sini penanya, Om tanda tangan sekarang biar besok beres.',('Pria paruh baya asal menjawab sambil meraih pena, buru-buru dan sedikit meremehkan','A dismissive scoff then a quick casual instruction, Indonesian man talking over his nephew')),
('bagas','Lo masih pegang buku kas Bapak nggak? Sini biar gue amankan di tempat gue.',('Pria muda ngobrol akrab cepat dengan sahabat, sok membantu sambil menyelidik pelan','A friendly young man speaking casually in colloquial Indonesian, light curiosity then an eager offer')),
('damar','Nggak ada Gas. Buku hitam Bapak hilang.',('Pemuda menjawab spontan, lelah, menyembunyikan sesuatu dari temannya, suara mengecil di akhir','Indonesian man casually brushing off his friend, a quick reply then a softer explanation')),
('hendra','Om kamu nuduh saya nyuri onderdil rem, Mar. Padahal malam ayahmu kena serangan jantung, saya balik ke garasi jam sebelas buat ambil kunci inggris.',('Mekanik tua tersinggung saat bilang nuduh, menjelaskan pelan ke anak sahabatnya dengan jujur','An old man defending himself to a young friend, quiet indignation on nuduh, then conversational')),
('asep','Oh mobil hitam gede malam sebulan lalu itu? Inget lah Bang!',('Pemuda baru ingat sambil senyum, langsung menyahut temannya di warung dengan akrab','Young Indonesian man remembers suddenly, grins and answers quickly, casual banter')),
('damar','Jangan pernah menghentikan orang serakah yang sedang buru-buru tanda tangan.',('Pemuda menyindir pelan, tersenyum samar saat bilang buru-buru, satu kalimat mengalir','A quiet wry aside to himself, lightly sarcastic, matter of fact delivery, understated finish')),
('narator','Yang dulu.',('Suara pria ringan singkat dan jelas',)),
('narator','Yang baru.',('Suara pria ringan singkat dan jelas',))]
def spec(i,t):
 w,text,d=cases[i];anchor=anchors[w];seed=11204+101*t+i;msg='('+d[t]+')'+text
 sig=hashlib.sha256(json.dumps([model,hashlib.sha256(anchor.read_bytes()).hexdigest(),seed,msg,2.0,20]).encode()).hexdigest()[:16]
 return anchor,seed,msg,D/f'{i}-{t}-{sig}.wav'
if __name__=='__main__':
 import mlx.core as mx
 from mlx_audio.tts.utils import load_model
 m=load_model(model)
 for i in [0,7,8,1,2,3,5,6,4]:
  for t in range(len(cases[i][2])):
   anchor,seed,msg,file=spec(i,t)
   if file.exists():continue
   start=time.time();mx.random.seed(seed)
   ch=[np.array(r.audio,dtype=np.float32).reshape(-1) for r in m.generate(text=msg,ref_audio=str(anchor),cfg_value=2.,inference_timesteps=20,max_tokens=400)]
   w=trim(np.concatenate(ch));sf.write(str(file),w,48000,subtype='PCM_24');print(file.name,round(len(w)/48000,2),round(time.time()-start,1),flush=True);mx.clear_cache();gc.collect()
