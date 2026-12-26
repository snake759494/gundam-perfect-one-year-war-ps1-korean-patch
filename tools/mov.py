"""mov.py : STR 영상 프레임 목록·펼쳐보기.  mov.py 이름 시작 끝 간격 출력.png [열] [배율]"""
import sys,os,struct,pickle;sys.path.insert(0,'tools')
import mdec as MD,mdecimg as MI
from PIL import Image,ImageDraw
from multiprocessing import Pool
B='Taikou Risshiden II (Japan) (Rev 1) (Track 1).bin';SEC=2352;PAY=2016
M={'END':(7546,16839),'H':(24385,3015),'OOSAKA':(27400,759),'OPEN':(28159,34869),'PSLOGO':(63028,1481),'S':(64509,2895)}
FN={'END':'END','H':'H_JPEGMV','OOSAKA':'OOSAKA','OPEN':'OPEN','PSLOGO':'PSLOGO','S':'S_JPEGMV'}
def flist(n,path=B):
    """[(번호,폭,높이,[섹터 LBA],바이트수,비트열)]"""
    lba,ns=M[n];o=[]
    with open(path,'rb') as f: f.seek(lba*SEC);b=f.read(ns*SEC)
    cur=None
    for i in range(ns):
        s=b[i*SEC:(i+1)*SEC]
        if s[18]&4 or s[24:28]!=b'\x60\1\1\x80': continue
        c,nn,fr,dl,w,h=struct.unpack_from('<HHIIHH',s,28)
        if c==0: cur=[fr,w,h,[],dl,bytearray()];o.append(cur)
        cur[3].append(lba+i);cur[5]+=s[56:56+PAY]
    return [(a,w,h,l,dl,bytes(x)) for a,w,h,l,dl,x in o]
def dec(fr):
    _,w,h,_,_,bs=fr;mw,mh=(w+15)//16,(h+15)//16;hd,bl=MD.decode_frame(bs,mw*mh*6);return MI.decode_image(bl,w,h,hd['qscale'])
def job(a): i,fr,z=a;im=Image.fromarray(dec(fr));im=im.resize((int(im.width*z),int(im.height*z)),1);ImageDraw.Draw(im).text((2,2),str(i),fill=(255,255,0));return im
if __name__=='__main__':
    n,a,b,st,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5];N=int(sys.argv[6]) if len(sys.argv)>6 else 10;z=float(sys.argv[7]) if len(sys.argv)>7 else .5
    F=flist(n);I=range(a,min(b,len(F)),st)
    with Pool(5) as P: K=P.map(job,[(i,F[i],z) for i in I],chunksize=2)
    w,h=K[0].size;S=Image.new('RGB',(w*N,h*((len(K)+N-1)//N)))
    for j,k in enumerate(K): S.paste(k,(j%N*w,j//N*h))
    S.save(out);print(n,len(F),S.size)
