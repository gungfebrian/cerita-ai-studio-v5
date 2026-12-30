from audit import *
import numpy as np,gc,time
jobs=[
('02','L02',3.21,9,'Lo masih pegang buku kas Bapak nggak? Sini, biar gue amankan di tempat gue.', 'Pria muda bertanya pelan ke sahabatnya, pura-pura khawatir, lalu buru-buru menawarkan bantuan','Pria muda berbisik akrab, menyelidik hati-hati lalu merayu dengan senyum kecil'),
('02','L04',0,2.58,'Nggak ada, Gas. Buku hitam Bapak hilang.', 'Pria muda menjawab lirih sehabis menangis, menahan napas sebelum mengaku buku bapaknya hilang','Pria muda kelelahan, nyaris berbisik kepada sahabat, berat sekali mengucapkan kata terakhir'),
('03','L06',5.46,9,'Om mau baca halaman keempatnya dulu?', 'Pria muda bertanya sopan, menahan senyum jahil sambil menguji pamannya, intonasi naik sedikit','Pria muda ragu, bertanya sangat hati-hati sambil menunggu jawaban pamannya'),
('03','L07',0,9,'Ah, formalitas notaris biasa! Sini penanya. Om tanda tangan sekarang, biar besok beres.', 'Pria paruh baya tertawa meremehkan lalu memotong dengan tidak sabar, mendesak minta pena','Pria dewasa mengibaskan tangan sambil terkekeh sombong lalu buru-buru menyuruh keponakannya'),
('02','L10',0,2.01,'Om kamu nuduh saya nyuri onderdil rem, Mar.', 'Pria tua bicara berat dan serak, suaranya bergetar menahan sakit hati saat dituduh mencuri','Pria tua tersinggung, menekan kata nyuri dengan geram lalu melembut saat memanggil Damar'),
('03','L02',0,4.29,'Oh, mobil hitam gede malam sebulan lalu itu? Inget lah, Bang!', 'Pria muda awalnya mengantuk, tiba-tiba ingat kejadian konyol lalu menjawab antusias sambil tertawa kecil','Pria muda ngobrol santai di warung, baru ingat lalu nyengir geli dengan nada kesal'),
('01','L15',0,12,'Jangan pernah menghentikan orang serakah yang sedang buru-buru tanda tangan.', 'Pria muda membisikkan rahasia dengan tenang, senyum kecil terdengar saat menyebut tanda tangan','Pria muda menahan tawa getir, memberi nasihat pelan lalu menyindir tajam di akhir')
]
def trim(w):
 win=1200;r=np.sqrt(np.convolve(w**2,np.ones(win)/win,'same')+1e-12);act=np.where(r>r.max()*10**(-48/20))[0]
 pad=int(.115*48000);o=w[max(0,act[0]-pad):act[-1]+pad].copy();f=384;o[:f]*=np.linspace(0,1,f);o[-f:]*=np.linspace(1,0,f);return o
rows={(l['part'],l['id']):l for l in get(P/'audit.json')}
def spec(i,t):
 p,l,a,b,text,*dirs=jobs[i];r=rows[p,l];w=r['speaker'];anchor=anchors[w];seed=(r['seed']+t*7)*1009+int(l[1:]);msg=f'({dirs[t]}){text}'
 sig=hashlib.sha256(json.dumps([model,hashlib.sha256(anchor.read_bytes()).hexdigest(),seed,msg,2.0,20]).encode()).hexdigest()[:16]
 return anchor,seed,msg,P/f'{i}-{t}-{sig}.wav'
if __name__=='__main__':
 import mlx.core as mx
 from mlx_audio.tts.utils import load_model
 m=load_model(model)
 for t in range(len(jobs[0])-5):
  for i in range(len(jobs)):
   if len(jobs[i])<=5+t:continue
   anchor,seed,msg,file=spec(i,t)
   if file.exists():continue
   start=time.time(); mx.random.seed(seed)
   ch=[np.array(r.audio,dtype=np.float32).reshape(-1) for r in m.generate(text=msg,ref_audio=str(anchor),cfg_value=2.,inference_timesteps=20,max_tokens=400)]
   w=trim(np.concatenate(ch));sf.write(str(file),w,48000,subtype='PCM_24');print(file.name,round(len(w)/48000,2),round(time.time()-start,1),flush=True);mx.clear_cache();gc.collect()
