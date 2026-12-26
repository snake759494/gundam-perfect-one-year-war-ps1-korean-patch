"""staff.py : 스태프롤 40쪽을 이어 붙여 글줄을 찾고 한글로 다시 그린다"""
import sys,pickle;sys.path[:0]=['tools','work/tr']
import numpy as np,lz
from timfind import find
from ocr import idx
from PIL import Image,ImageDraw,ImageFont
rd=lambda p:open('work/f/'+p,'rb').read()
BG=15
def pages():
    P=[]
    for f in('STAFF','STAFF2'):
        d=rd('BIN/%s.BIN'%f)
        for k in range(len(d)//16000):
            if d[16000*k]==0x40: P.append((f,k,lz.dec(d,16000*k)))
    return P
def runs(A):
    m=np.isin(A,(0,15));m=~m if 0 else (A!=BG);r=m.any(1);R=[];y=0;H=len(A)
    while y<H:
        if not r[y]: y+=1;continue
        y1=y
        while y1<H and r[y1:y1+2].any(): y1+=1
        c=m[y:y1].any(0);xs=np.nonzero(c)[0];g=np.nonzero(np.diff(xs)>44)[0]
        st=[xs[0]]+[xs[i+1] for i in g];en=[xs[i] for i in g]+[xs[-1]]
        for a,b in zip(st,en):
            s=np.nonzero(m[y:y1,a:b+1].any(1))[0];R.append((y+int(s[0]),y+int(s[-1])+1,int(a),int(b)+1))
        y=y1
    return R
FN='tools/NanumSquareNeo-cBd.ttf'
_f={}
def word(t,h,cw,maxw=None,gray=15):
    """기운 고딕 글 → 농도 0~1 배열. h=글자 높이, cw=한글 한 칸 폭"""
    S=4;f=_f.setdefault(h,ImageFont.truetype(FN,int(h*S*1.12)))
    W=int(f.getlength(t))+40;im=Image.new('L',(W,h*S*2),0);ImageDraw.Draw(im).text((10,h*S//3),t,font=f,fill=255)
    b=im.getbbox();ref=Image.new('L',(200*S,h*S*2),0);ImageDraw.Draw(ref).text((10,h*S//3),'한글',font=f,fill=255);rb=ref.getbbox()
    im=im.crop((b[0],min(b[1],rb[1]),b[2],max(b[3],rb[3])));u=f.getlength('가')
    w=int(im.width/u*cw)
    sl=int(h*.45)
    if maxw and w+sl>maxw: w=maxw-sl
    im=im.resize((max(1,w)*2,h*2),Image.LANCZOS)
    im=im.transform((im.width+sl*2,h*2),Image.AFFINE,(1,sl/h,-sl*2,0,1,0) if 0 else (1,sl/h,-sl*2,0,1,0),Image.BICUBIC)
    return np.asarray(im.resize((w+sl,h),Image.LANCZOS)).astype(float)/255
def build(F):
    P=pages();A=np.concatenate([idx(b,find(b)[0]) for _,_,b in P]).copy();R=runs(A)
    T=open('work/tr/staff.txt',encoding='utf-8').read().rstrip('\n').split('\n');assert len(T)==len(R)==296,(len(T),len(R))
    N=np.full(A.shape,15,'u1')
    def put(y,x,m):
        h,w=m.shape;v=np.clip(np.round((1-m)*15),0,15).astype('u1');z=N[y:y+h,x:x+w];z[:]=np.minimum(z,v[:z.shape[0],:z.shape[1]])
    for i,((y0,y1,x0,x1),t) in enumerate(zip(R,T)):
        if t=='-': continue
        if t=='=': N[y0:y1,x0:x1]=A[y0:y1,x0:x1];continue
        big=i>=288;h=24 if big else 19;cw=36 if big or i in(63,98) else 30
        y=y1-h if y1-h>=0 else 0
        same=[r for r in R if abs(r[0]-y0)<8 and r!=(y0,y1,x0,x1)]
        nx=min([r[2] for r in same if r[2]>x0]+[636])
        if '@' in t:
            a,b=t.split('@');q=int(b[:3]);put(y,x0,word(a,h,cw,q-x0-8));put(y,q,word(b[3:],h,cw,632-q));continue
        if i<62 and i%2==1: m=word(t,h,cw);put(y,x1-m.shape[1],m);continue
        m=word(t,h,cw,nx-x0-8)
        ctr=not same and x0<300 and i not in(133,169,185,194,206,219,225,234,279,*range(288,296)) or i==0
        if ctr: m=word(t,h,cw,620);put(y,max(4,(x0+x1-m.shape[1])//2),m)
        else: put(y,x0,m)
    fs={f:bytearray(rd('BIN/%s.BIN'%f)) for f in('STAFF','STAFF2')};mx=0
    for j,(f,k,b) in enumerate(P):
        a=N[j*256:j*256+256];r=find(b)[0];o=r[0]+r[7]-r[4]*r[5]*2
        nb=b[:o]+(a[:,::2]|a[:,1::2]<<4).astype('u1').tobytes()+b[o+160*2*256:]
        c=lz.enc(nb);assert len(c)<=16000 and lz.dec(c)==nb,len(c);mx=max(mx,len(c));fs[f][16000*k:16000*k+16000]=c.ljust(16000,b'\0')
        if (f,k)==('STAFF2',12): F['BIN/STF30.TIM']=nb
    for f in fs: F['BIN/%s.BIN'%f]=bytes(fs[f])
    print('스태프롤',len(P),'쪽 최대',mx);return N
if __name__=='__main__':
    F={};N=build(F);old=rd('BIN/STF30.TIM');print(len(old),len(F['BIN/STF30.TIM']))
    I=Image.fromarray((255-N*17).astype('u1'))
    for q in range(4):
        S=Image.new('L',(1300,1290),90)
        for j in range(10): S.paste(I.crop((0,(q*10+j)*256,640,(q*10+j)*256+256)),((j%2)*650,j//2*258))
        S.save('work/im/T%d.png'%q)
