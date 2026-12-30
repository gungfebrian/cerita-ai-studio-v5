from audition import *
from scipy.signal import resample_poly,find_peaks
def pitch(w):
 x=resample_poly(w,1,6);dat=[]
 for j in range(0,len(x)-320,80):
  a=x[j:j+320];a=a-a.mean()
  if np.sqrt(np.mean(a*a))<.011:continue
  c=np.correlate(a,a,'full')[319:];c=c/c[0]
  pk=find_peaks(c)[0];pk=pk[(pk>=28)&(pk<108)]
  if not len(pk):continue
  k=pk[np.argmax(c[pk])]
  if c[k]>.48:dat.append((round(j/8000+.02,3),round(8000/k)))
 return dat
if __name__=='__main__':
 for f,start in [(S/'Part-03/Audio/clips/L06.wav',5.625),(list(P.glob('2-0-*.wav'))[0],0)]+[(spec(0,t)[-1],0) for t in range(3)]:
  x,sr=sf.read(str(f));x=x[round(start*sr):];pts=pitch(x)
  print(f.name,len(x)/sr,'first last',pts[0],pts[-1], 'pitch at last .25',pts[-25::3],'gaps',[(a,b)for (a,v),(b,u) in zip(pts,pts[1:])if b-a>.12])
