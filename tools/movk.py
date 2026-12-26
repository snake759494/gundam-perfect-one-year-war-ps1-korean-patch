"""movk.py : 영상 자막 한글화.  prep=본보기(원문 글자) 만들기 / all=전체 부호화 → work/new/mov.pkl / 이름 시작 끝 간격 = 미리보기"""
import sys,os,pickle,struct;sys.path.insert(0,'tools')
import fmd as X
import numpy as np,cv2,mov,mdec as MD,mdecimg as MI
from movsub2 import bits,requant,PAY
from PIL import Image,ImageDraw,ImageFont
from multiprocessing import Pool
G14=('tools/Galmuri14.ttf',15);G11=('tools/Galmuri11.ttf',12)
# (시작, 끝, 본보기 백분위, 한글 줄, 줄 간격)
CAP=[(44,124,85,['세차게 퍼붓는 호우 속에서','한 사내의 명운이','끊어지려 하고 있었다.']),
(103,176,85,['이마가와 요시모토.','"도카이 제일의 무장"이라 불리며','수만 대군을 거느린 태수였다.']),
(166,250,80,['그 군세를 이끌고','그는 오랜 꿈이던','상락을 이룰 터였다.']),
(335,430,80,['그러나 그 꿈은 호우 속에서','갑자기 나타난 적병의','귀신 같은 공격에']),
(528,615,75,['철저하게','산산조각 나고 만다.']),
(726,780,75,['에잇, 물러서라, 이놈!','내가 누군 줄 아느냐!']),
(783,852,75,['크윽, 원통하도다!']),
(1050,1160,70,['오다 가즈사노스케 노부나가,','이때 나이 스물일곱.']),
(1158,1296,70,['오와리의 얼간이라 불리던 젊은이가','"도카이 제일의 무장"을 불과','수천 병력으로 쳤다는 기적은']),
(1284,1406,70,['며칠 지나지 않아 소문으로 퍼져','천하 사람들의 입에 오르내렸다.']),
(1402,1504,70,['"기적"','그것은 무서운 행운이었는가…']),
(1503,1636,55,['아니면 치밀한 전장 첩보가 낳은','절묘한 작전의 결과였는가.']),
(1630,1756,70,['그 자신은 이때도','그 후로도 아무 말이 없었다.','…단 하나 말할 수 있는 것은']),
(1750,1848,70,['이날을 기점으로 이 나라의 역사가','크게 방향을 틀었다는 것이다.'])]
VERT=[(0,62,90,(140,24,182,222),[('에이로쿠 삼년 오월 십구일',160,30,G14,15)]),
(852,964,75,(130,20,195,222),[('이마가와 지부노다유 요시모토',177,34,G11,12),('전사하다',145,134,G14,18)])]
# 지나가는 얼굴 이름: (시작,끝,이름,x,y)
NAMES=[(1950,2048,'시바타 가쓰이에',62,224),(2100,2200,'니와 나가히데',52,14),(2312,2392,'다키가와 가즈마스',62,224),(2512,2598,'마에다 도시이에',262,224)]
BIG=[(2740,2868,'기노시타 도키치로'),(2850,2912,'훗날의'),(2904,3040,'태합 도요토미 히데요시')]
lum=lambda a:a[...,0]*.299+a[...,1]*.587+a[...,2]*.114
_F={}
def fl(n):
    if n not in _F: _F[n]=mov.flist(n)
    return _F[n]
def dec(n,i):
    _,w,h,_,_,bs=fl(n)[i];q,Z=X.decode(bs,((w+15)//16)*((h+15)//16)*6);return X.image(Z,q,w,h)
def _d(a): return dec(*a)
def text(items,W=320,H=240):
    """items: (글자,가운데x,가운데y,(글꼴,크기)) → 채움·테두리"""
    f=Image.new('L',(W,H),0);o=Image.new('L',(W,H),0);a=ImageDraw.Draw(f);b=ImageDraw.Draw(o)
    for t,x,y,(fn,z) in items:
        F=ImageFont.truetype(fn,z);g='Galmuri' in fn
        if g: a.fontmode=b.fontmode='1'
        w=a.textlength(t,font=F);p=(int(x-w/2+.5),int(y-z/2)) if g else (x-w/2,y);k={} if g else dict(anchor='lm')
        a.text(p,t,font=F,fill=255,**k);b.text(p,t,font=F,fill=255,stroke_width=1 if g else 2,stroke_fill=255,**k)
    return np.asarray(f)/255.,np.asarray(o)/255.
def vtext(items):
    L=[]
    for t,x,y,ft,st in items:
        yy=y
        for c in t:
            if c==' ': yy+=st//2-1;continue
            L.append((c,x,yy,ft));yy+=st
    return text(L)
RNG=[(66,106),(126,164),(180,222),(365,412),(556,590),(740,768),(805,836),(1075,1140),(1190,1262),(1310,1390),(1425,1486),(1545,1604),(1655,1712),(1775,1828),(40,52),(880,922)]   # 글자가 또렷한 구간
def prep():
    T={};J=[]
    for k,c in enumerate(CAP+VERT): J+=[('OPEN',i) for i in range(*RNG[k],2)]
    J+=[('OPEN',2740),('OPEN',2830),('OPEN',2880),('OPEN',2975)];J=sorted(set(J))
    with Pool(int(os.environ.get('NP',3))) as P: D=dict(zip(J,P.map(_d,J,chunksize=8)))
    for k,c in enumerate(CAP+VERT):
        A=np.stack([D['OPEN',i].min(-1) for i in range(*RNG[k],2)]);t=np.percentile(A,50,axis=0)
        z=np.zeros_like(t)
        if k<len(CAP): z[160:238]=t[160:238]
        else: x0,y0,x1,y1=c[3];z[y0:y1,x0:x1]=t[y0:y1,x0:x1]
        m=(z>120).astype(np.uint8);n,lb,st,_=cv2.connectedComponentsWithStats(m,connectivity=8)
        for j in range(1,n):
            if st[j,2]>(18 if k==11 else 70) or st[j,3]>(20 if k<len(CAP) else 30) or st[j,4]<2: m[lb==j]=0     # 글자가 아닌 큰 덩어리
        T[k]=(z*(m>0),m>0)
    for n,i in(('bg',2740),('b0',2830),('b1',2880),('b2',2975)): T[n]=D['OPEN',i]
    pickle.dump(T,open('work/s/movT.pkl','wb'))
    S=Image.new('L',(320*5,240*4))
    for k in range(len(CAP+VERT)): S.paste(Image.fromarray((T[k][1]*255).astype(np.uint8)),(k%5*320,k//5*240))
    S.save('work/s/mt.png');print([int(T[k][1].sum()) for k in range(len(CAP+VERT))])
_T=None
def TT():
    global _T
    if _T is None: _T=pickle.load(open('work/s/movT.pkl','rb'))
    return _T
def over(img,fo,a,c=(248,248,248)):
    f,o=fo;a=np.asarray(a);a=a if a.ndim else float(a)
    o=(o*a)[...,None];f=(f*a)[...,None];img=img*(1-o)+5*o;return img*(1-f)+np.array(c)*f
dil=lambda m,r:cv2.dilate(m.astype(np.uint8),np.ones((2*r+1,2*r+1),np.uint8))>0
def f_open(img,i):
    T=TT();C=CAP+VERT;act=[k for k,c in enumerate(C) if c[0]<=i<c[1]]
    if act:
        M=np.zeros((240,320),bool)
        for k in act: M|=dil(T[k][1],2)
        src=cv2.inpaint(img.astype(np.uint8),M.astype(np.uint8)*255,3,cv2.INPAINT_TELEA).astype(float);L=lum(img);Lb=lum(src);out=src
        for k in act:
            z,m=T[k];co=z>205
            for j in act:
                if j!=k: co&=~dil(T[j][1],2)
            if k<len(CAP):
                if co.sum()<20: continue
                a=np.clip((L-Lb)[co].mean()/max(30,(245-Lb)[co].mean()),0,1.05);a=0 if a<.04 else min(1,a)
                ln=C[k][3];y,x=np.where(m);cx=(x.min()+x.max())/2;cy=(y.min()+y.max())/2;n=len(ln)
                cy=min(cy,236-9*n);out=over(out,text([(t,cx if 40<cx<280 else 160,cy+(q-(n-1)/2)*18,G14) for q,t in enumerate(ln)]),a)
            else:
                A=np.zeros(240);x0=C[k][3][0];x1=C[k][3][2]
                R=[]
                for y in range(0,240,10):
                    s=np.zeros_like(co);s[y:y+20]=co[y:y+20]
                    if s.sum()>8: R.append((y+10,np.clip((L-Lb)[s].mean()/max(30,(245-Lb)[s].mean()),0,1)))
                A=np.interp(np.arange(240),[r[0] for r in R],[r[1] for r in R]) if R else A
                A[A<.04]=0;out=over(out,vtext(C[k][4]),A[:,None])
        return out
    for a,b,t,x,y in NAMES:
        if a<=i<b: return over(img,text([(t,x,y,G11)]),min(1,(i-a+1)/8,(b-i)/8))
    if 2740<=i<3040: return big(img,i)
    if i>=3272: return over(img,text([('태합입지전Ⅱ',160,176,G14)]),min(1,(i-3271)/14),(236,206,120))
    return None
EB='tools/SeoulHangangEB.ttf'
def big(img,i):
    T=TT();bg=T['bg'].astype(float);L=lum(img);Lb=lum(bg);d=L-Lb;out=img
    fin={0:lum(T['b0'].astype(float))-Lb,1:lum(T['b1'].astype(float))-Lb,2:lum(T['b2'].astype(float))-Lb}
    def alpha(k,ex=None):
        c=(fin[k]>120)&(Lb<110)
        if ex is not None: c&=~dil(fin[ex]>50,3)
        return float(np.clip(d[c].mean()/fin[k][c].mean(),0,1)) if c.sum() else 0
    # 원문이 있는 자리만 깨끗한 바탕으로
    if i<2990: m=dil(np.abs(img-bg).max(-1)>14,3)
    else: m=dil(fin[2]>25,3)
    k=np.ones((240,320,1))*m[...,None];out=img*(1-k)+bg*k
    def bb(th=90):
        s=d>th;s[:, :0]=0;y=np.where(s.sum(1)>3)[0];return (y.min(),y.max()) if len(y) else None
    F0=22
    def put(t,s,cy,a): return over(out,text([(t,160,cy,(EB,max(12,int(F0*s+.5))))]),a)
    if i<2856:
        if i>=2790: return put('기노시타 도키치로',1,208,alpha(0,1 if i>=2850 else None)) if i<2852 else (put('기노시타 도키치로',1,208,alpha(0,1)) if alpha(1)<.3 else put('훗날의',1,208,alpha(1,None)))
        b=bb(60 if i<2752 else 90)
        if not b: return out
        s=np.clip((b[1]-b[0]+1)/25,1,3);a=np.clip(np.percentile(d[b[0]:b[1]+1],93)/190,0,1) if i<2756 else 1
        return put('기노시타 도키치로',s,(b[0]+b[1])/2+1,a)
    if i<2904: return put('훗날의',1,208,alpha(1))
    if i<2954:
        if i<2914: s=2.9;cy=np.interp(i,[2904,2906,2909,2912,2915],[-14,-8,8,30,75]);a=np.interp(i,[2904,2912],[.3,1]);q=alpha(1)
        else:
            b=bb();s=np.clip((b[1]-b[0]+1)/25,1,3);cy=(b[0]+b[1])/2+1;a=1;q=0
        if q>.05: out=put('훗날의',1,208,q)
        return over(out,text([('태합 도요토미 히데요시',160,cy,(EB,max(12,int(F0*s+.5))))]),a)
    return put('태합 도요토미 히데요시',1,208,alpha(2))
def f_end(img,i):
    if i<1622: return None
    p=np.percentile(lum(img)[60:190,90:250],99);return over(img,text([('끝',160,204,G14)]),np.clip((p-8)/90,0,1)*min(1,(i-1621)/20),(236,206,120))
JOB={'OPEN':(f_open,0,3483),'END':(f_end,1622,1682)}
def comp(n,i): img=dec(n,i).astype(float);return img,JOB[n][0](img,i)
def enc(a):
    name,fi=a;_,w,h,secs,nb,bs=fl(name)[fi];mw,mh=(w+15)//16,(h+15)//16
    q,Z=X.decode(bs,mw*mh*6);org=X.image(Z,q,w,h);c=JOB[name][0](org.astype(float),fi)
    if c is None: return None
    c=np.clip(c,0,255).astype(np.uint8)
    g=lambda m:m.reshape(mh,16,mw,16,3).transpose(2,0,1,3,4).reshape(-1,16,16,3)
    A,O=g(c),g(org);k=np.where(np.abs(A.astype(int)-O).reshape(len(A),-1).max(1)>3)[0]
    if not len(k): return None
    A=A.copy();A[((A>=3)&(A<=6)).all(-1)]=6          # 15비트 변환에서 배경(4)이 0으로 떨어지지 않게
    F=X.mbs(A[k]);idx=(k[:,None]*6+np.arange(6)).ravel();B=len(secs)*PAY*8-200
    for td,tc in((0,64),(0,36),(1,24)):
        for q2 in range(q,min(q*3+6,62)):
            o=X.requant(Z,q,q2);o[idx]=X.quant(F,q2,td,tc).reshape(-1,64)
            if X.nbits(o,X.RT)<=B:
                r=X.encode(o,q2);assert len(r)<=len(secs)*PAY;return name,fi,secs,r,q,q2
    return name,fi,secs,None,q,0
def _p(a): im=comp(*a);r=im[1] if im[1] is not None else im[0];im=Image.fromarray(np.clip(r,0,255).astype(np.uint8));ImageDraw.Draw(im).text((2,2),str(a[1]),fill=(255,255,0));return im
def apply(f,path='work/new/mov.pkl'):
    import isow
    A=[];S=[]
    for secs,nb in pickle.load(open(path,'rb')):
        for k,l in enumerate(secs):
            f.seek(l*2352);n=bytearray(f.read(2352));c=nb[k*PAY:k*PAY+PAY];n[56:56+PAY]=c+bytes(PAY-len(c));struct.pack_into('<I',n,36,len(nb));n[44:52]=nb[:8]
            A.append(np.frombuffer(bytes(n),np.uint8));S.append(l)
    A=np.stack(A)
    for i in range(0,len(A),2048):
        for l,x in zip(S[i:i+2048],isow.fix(A[i:i+2048].copy())): f.seek(l*2352);f.write(x.tobytes())
if __name__=='__main__':
    v=sys.argv[1]
    if v=='prep': prep()
    elif v=='all':
        import time;t=time.time();cv2.setNumThreads(1);R=[]
        import ctypes;ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
        n,a,b,out=sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
        for i in range(a,b):
            r=enc((n,i))
            if r: R.append(r)
        print(n,a,b,len(R),'실패',[r[:2] for r in R if r[3] is None],'화질 최대 저하',max([r[5]-r[4] for r in R if r[3]]+[0]),'%.0fs'%(time.time()-t))
        pickle.dump([(r[2],r[3]) for r in R if r[3]],open(out,'wb'))
    elif v=='join':
        import glob;L=[]
        for p in sorted(glob.glob('work/new/mv_*.pkl')): L+=pickle.load(open(p,'rb'))
        pickle.dump(L,open('work/new/mov.pkl','wb'));print(len(L))
    else:
        n,a,b,s=v,int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]);N=8;z=.7
        with Pool(3) as P: K=P.map(_p,[(n,i) for i in range(a,b,s)])
        w,h=int(320*z),int(240*z);S=Image.new('RGB',(w*N,h*((len(K)+N-1)//N)))
        for j,k in enumerate(K): S.paste(k.resize((w,h),1),(j%N*w,j//N*h))
        S.save('work/s/mv.png');print(S.size)
