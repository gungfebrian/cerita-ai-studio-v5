from synth import *
sys.path.insert(0,str(S/'Mesin-Audio'));sys.argv=['score','02']
import score
W=score.wsp.load();results=get(P/'words.json') if (P/'words.json').exists() else {}
for i,j in enumerate(jobs):
 for t in range(len(j)-5):
  f=spec(i,t)[-1]
  if not f.exists() or f.name in results:continue
  w,sr=sf.read(str(f),dtype='float32'); heard,ws=score.wsp.transcribe(W,w)
  cov=score.cov(score.norm(j[4]),score.norm(heard))
  results[f.name]=dict(cov=cov,heard=heard,words=ws)
  print(i,t,round(cov,3),heard,flush=True)
  (P/'words.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
