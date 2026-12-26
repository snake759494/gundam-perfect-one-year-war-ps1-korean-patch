"""kmov.py : 영상(G00~G26) 자막.  sheet 이름 [간격] = 펼쳐보기 / enc 이름 = 자막 입혀 부호화 → work/mv/이름.pkl / sectors() = 빌드용"""
import sys,os,pickle,struct,glob;sys.path[:0]=['tools','work/tr']
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import fmd as X
from iso import Iso
SEC=2352;PAY=2016
SRC=[f for f in os.listdir('.') if 'Track 1).bin' in f and 'Japan' in f][0]
LST=None
def lst():
    global LST
    if LST is None:
        p='work/movl.pkl'
        if os.path.exists(p): LST=pickle.load(open(p,'rb'))
        else:
            LST={n.split('/')[-1][:3]:(l,(z+2047)//2048) for n,l,z,at in Iso().ls() if '/G' in n and '.STR' in n};pickle.dump(LST,open(p,'wb'))
    return LST
def fl(n):
    lba,ns=lst()[n];o=[];cur=None
    with open(SRC,'rb') as f: f.seek(lba*SEC);b=f.read(ns*SEC)
    for i in range(ns):
        s=b[i*SEC:(i+1)*SEC]
        if s[18]&4 or s[24:28]!=b'\x60\1\1\x80': continue
        c,nn,fr,dl,w,h=struct.unpack_from('<HHIIHH',s,28)
        if c==0: cur=[fr,w,h,[],dl,bytearray(),i];o.append(cur)
        cur[3].append(lba+i);cur[5]+=s[56:56+PAY]
    return o
def img(fr):
    _,w,h,_,_,bs,_=fr;q,Z=X.decode(bytes(bs),((w+15)//16)*((h+15)//16)*6);return X.image(Z,q,w,h),q,Z
if __name__=='__main__' and sys.argv[1]=='sheet':
    n=sys.argv[2];F=fl(n);st=int(sys.argv[3]) if len(sys.argv)>3 else 30;K=[]
    for i in range(0,len(F),st):
        a=Image.fromarray(np.clip(img(F[i])[0],0,255).astype('u1'));a=a.resize((160,120),1);ImageDraw.Draw(a).text((2,2),str(i),fill=(255,255,0));K.append(a)
    N=8;S=Image.new('RGB',(160*N,120*((len(K)+N-1)//N)))
    for j,k in enumerate(K): S.paste(k,(j%N*160,j//N*120))
    S.save('work/im/v_%s.png'%n);print(n,len(F),F[0][1:3],'프레임당 섹터',(F[-1][6]-F[0][6])/max(1,len(F)-1),len(F[0][3]))
_F=ImageFont.truetype('tools/Galmuri14.ttf',15)
def text(lines,w,h):
    f=Image.new('L',(w,h),0);o=Image.new('L',(w,h),0);a=ImageDraw.Draw(f);b=ImageDraw.Draw(o);a.fontmode=b.fontmode='1';n=len(lines)
    for i,t in enumerate(lines):
        W=int(a.textlength(t,font=_F));assert W<=w-8,(t,W);p=((w-W)//2,h-7-17*(n-i));a.text(p,t,font=_F,fill=255);b.text(p,t,font=_F,fill=255,stroke_width=1,stroke_fill=255)
    return np.asarray(f)>0,np.asarray(o)>0
def cues():
    C={}
    for l in open('work/tr/mov.txt',encoding='utf-8'):
        l=l.rstrip('\n')
        if not l or l[0]=='#': continue
        n,a,b,t=l.split(' ',3);C.setdefault(n,[]).append((float(a),float(b),t.split('|')))
    return C
FPS=15
def draw(a,i,cs):
    t=(i+.5)/FPS
    for x,y,ls in cs:
        if x<=t<y:
            f,o=text(ls,a.shape[1],a.shape[0]);a=a.copy();a[o]=8;a[f]=244;return a
    return None
def enc(fr,i,cs):
    if not any(x<=(i+.5)/FPS<y for x,y,_ in cs): return None
    im,q,Z=img(fr);w,h=fr[1:3];mw,mh=(w+15)//16,(h+15)//16;c=draw(im,i,cs)
    g=lambda m:m.reshape(mh,16,mw,16,3).transpose(2,0,1,3,4).reshape(-1,16,16,3)
    A,O=g(c),g(im);k=np.where(np.abs(A.astype(int)-O).reshape(len(A),-1).max(1)>3)[0];F=X.mbs(A[k]);idx=(k[:,None]*6+np.arange(6)).ravel();B=len(fr[3])*PAY*8-200
    for td,tc in((0,64),(0,40),(1,28)):
        for q2 in range(q,min(q*3+6,62)):
            o=X.requant(Z,q,q2);o[idx]=X.quant(F,q2,td,tc).reshape(-1,64)
            if X.nbits(o,X.RT)<=B:
                r=X.encode(o,q2)
                if len(r)<=len(fr[3])*PAY: return fr[3],r,q,q2
    raise SystemExit('부호화 실패 %d'%i)
def encode(n):
    cs=cues().get(n,[]);R=[r for i,fr in enumerate(fl(n)) if (r:=enc(fr,i,cs))];os.makedirs('work/mv',exist_ok=True)
    pickle.dump([(r[0],r[1]) for r in R],open('work/mv/%s.pkl'%n,'wb'));print(n,len(R),'화질 저하 최대',max([r[3]-r[2] for r in R]+[0]),flush=True)
def sectors():
    import isow;A=[];S=[]
    with open(SRC,'rb') as f:
        for p in sorted(glob.glob('work/mv/G*.pkl')):
            for secs,nb in pickle.load(open(p,'rb')):
                for k,l in enumerate(secs):
                    f.seek(l*SEC);n=bytearray(f.read(SEC));c=nb[k*PAY:k*PAY+PAY];n[56:56+PAY]=c+bytes(PAY-len(c));struct.pack_into('<I',n,36,len(nb));n[44:52]=nb[:8]
                    A.append(np.frombuffer(bytes(n),np.uint8));S.append(l)
    if not A: return []
    A=np.stack(A);o=[]
    for i in range(0,len(A),4096): o+=[(l,x.tobytes()) for l,x in zip(S[i:i+4096],isow.fix(A[i:i+4096].copy()))]
    print('영상 섹터',len(o));return o
if __name__=='__main__' and sys.argv[1]=='enc':
    import ctypes;ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    for n in sys.argv[2:]: encode(n)
if __name__=='__main__' and sys.argv[1]=='view':     # view 이름 : 자막마다 한 장
    n=sys.argv[2];F=fl(n);cs=cues()[n];K=[]
    for x,y,ls in cs:
        i=min(len(F)-1,int((x+y)/2*FPS));K.append(Image.fromarray(draw(img(F[i])[0],i,cs)))
    N=4;S=Image.new('RGB',(292*N,180*((len(K)+N-1)//N)))
    for j,k in enumerate(K): S.paste(k,(j%N*292,j//N*180))
    S.save('work/im/v.png')
