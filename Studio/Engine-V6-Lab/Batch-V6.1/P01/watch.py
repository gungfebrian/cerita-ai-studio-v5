from pathlib import Path
from PIL import Image,ImageDraw,ImageStat
import sys
p=Path(__file__).resolve().parent
n=sys.argv[1]
if n=='pilot':fs=[1261,1305,1359,1409,1449,1479,1523,1591]
elif n=='full':fs=[19,101,161,273,467,611,773,1011,1071,1161,1271,1453,1557,1661,1799,1911]
else:
 allf=sorted((p/'frames'/n).glob('frame_*.jpg'))
 fs=[int(allf[min(len(allf)-1,int(v*len(allf)))].stem[-4:]) for v in [.05,.23,.43,.54,.67,.77,.88,.98]]
sys.argv=['review','utils']
from review import getimg,burn
s=202;h=round(s*640/360);im=Image.new('RGB',(s*4,(h+16)*((len(fs)+3)//4)),'#23313a')
for i,f in enumerate(fs):
 try:a=burn(getimg(f),f)
 except Exception as e:print(f,e);continue
 x=i%4*s;y=i//4*(h+16);im.paste(a.resize((s,h)),(x,y));ImageDraw.Draw(im).text((x+5,y+h),str(f),fill='white')
im.save(p/(n+'-view.jpg'),quality=90)
