from synth import *
sys.path.insert(0,str(S/'Mesin-Audio'))
import audiolib as al
SR=48000
def room(p,k):
 if p=='01' and k!='L15':return (.55,.16,3200,9,3)
 if p=='02':return (.6,.17,3000,9,3) if k in ('L10','L11') else (.35,.10,3600,12,3)
 if p=='03' and k!='L02' and k!='L03':return (.45,.10,3200,11,3)
def process(y,p,k):
 if (p,k)==('01','L15'):
  x=al.hp(y-y.mean(),65); x=x/np.sqrt((x[np.abs(x)>.01]**2).mean())*.165; x=al.comp(x);x=x+.18*al.lp(x,200)+.10*al.bp(x,2500,6000);x*=.165/np.sqrt((x[np.abs(x)>.01]**2).mean());return x*min(1,.92/abs(x).max())
 return al.dsp(y,rows[p,k]['speaker'],room(p,k))[:len(y)]
if __name__=='__main__':
 for (p,k),r in rows.items():
  if r['speaker']=='narator':continue
  d=S/f'Part-{p}/Audio'
  raw,sr=sf.read(str(d/f"takes/{k}_s{r['seed']}.wav"));c,sr=sf.read(str(d/f"clips/{k}.wav"));y,_=al.tighten(raw,[]);z=process(y,p,k)
  print(p,k,len(c),len(y),round((len(raw)-len(y))/sr,3),round(np.corrcoef(c,z)[0,1],7))
  if (p,k) in [('02','L02'),('02','L04'),('02','L10'),('03','L06'),('03','L02')]:
   a,b={('02','L02'):(3.13,3.32),('02','L04'):(2.4,2.72),('02','L10'):(1.8,2.1),('03','L06'):(5.44,5.64),('03','L02'):(4,4.36)}[p,k]
   print('quiet',min((round(np.mean(c[i:i+800]**2),8),round(i/sr,3)) for i in range(int(sr*a),int(sr*b),96)))
