"""img.py : 그림 글자 한글화. build(F) 가 F={경로:bytes} 를 고친다. 창 그림은 work/tr/win.py 표대로."""
import sys;sys.path[:0]=['tools','work/tr']
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from timfind import find
from ocr import idx
rd=lambda p:open('work/f/'+p,'rb').read()
_f={}
def ft(n,s): return _f.setdefault((n,s),ImageFont.truetype('tools/'+n,s))
def store(d,r,a):
    o=r[0]+r[7]-r[4]*r[5]*2
    b=(a[:,::2]|a[:,1::2]<<4) if r[1]==0 else a
    b=b.astype('u1').tobytes();assert len(b)==r[4]*r[5]*2;d[o:o+len(b)]=b
def mask(s,pitch,sp=4,font='Galmuri11-Condensed.ttf',size=12,h=12,dy=-1,cw=8):
    X=[];x=0
    for c in s:
        X.append(x);x+=sp if c==' ' else 6 if c.isdigit() else pitch
    w=max(1,x-(pitch-cw));im=Image.new('L',(w+cw,h),0);D=ImageDraw.Draw(im)
    for c,q in zip(s,X): D.text((q,dy),c,font=ft(font,size),fill=255)
    return np.array(im)[:,:w]>127
def erase(a,y,x,w,h,ink):
    """ink 색을 같은 줄 8칸 간격 바탕(없으면 위아래)으로 되돌린다"""
    H,W=a.shape;s=a.copy();y1=min(H,y+h)
    z=s[y:y1,x:x+w];z=z[~np.isin(z,ink)];u,n=np.unique(z,return_counts=True)
    if len(z) and n.max()>=.8*len(z):
        z=a[y:y1,x:x+w];z[np.isin(z,ink)]=u[n.argmax()];return
    for yy in range(y,y1):
        for xx in range(x,min(W,x+w)):
            if s[yy,xx] not in ink: continue
            L=[]
            for k in range(1,24):
                for q in(xx-8*k,xx+8*k):
                    if 0<=q<W and s[yy,q] not in ink: L.append(int(s[yy,q]))
                if len(L)>=5: break
            a[yy,xx]=max(set(L[:5]),key=lambda c:(L[:5].count(c),-L.index(c))) if L else 0
def draw(a,y,x,w,t,al='l'):
    reg=a[y:y+12,x:x+w]
    # 잉크색: 1 (창 제목 막대는 다른 색)
    cnt={int(c):int((reg==c).sum()) for c in np.unique(reg)}
    ink=INK
    if ink==7 and SH: 
        bg=max(cnt,key=cnt.get);reg[:]=bg
    else: erase(a,y,x,w,12,(ink,))
    if not t: return
    n=len(t.replace(' ',''));p=9 if n*9-1+4*t.count(' ')<=w and n<=4 and y<200 else 8
    m=mask(t,p);mw=m.shape[1];
    if mw>w+1: print('넘침',t,mw,w);assert al=='l'
    q=x+((w-mw)//2 if al=='c' else 0);m=m[:a.shape[0]-y,:a.shape[1]-q]
    if ink==7 and SH:
        s=np.zeros((m.shape[0]+1,m.shape[1]+1),bool);s[1:,1:]=m;z=a[y:y+s.shape[0],q:q+s.shape[1]];z[s[:z.shape[0],:z.shape[1]]]=3
    a[y:y+m.shape[0],q:q+m.shape[1]][m]=ink
INK=1;SH=False
def windows(F):
    global INK,SH
    import win
    files=['DATA/COMBAT.BIN','DATA/CHANGE.BIN','DATA/UN_DATA.BIN','DATA/UN_DATA0.BIN','DATA/COMPLETE.BIN','DATA/SWIN_E.TIM']
    new={}
    for (f,k),L in win.W.items():
        d=rd('DATA/'+f);r=find(d)[k];a=idx(d,r).copy();o=a.tobytes()
        if (f,k)==('COMPLETE.BIN',1): z=a[1:207,128:];z[z==1]=0
        for e in L:
            INK={236:6,240:6 if e[1]==136 else 1}.get(e[0],1);SH=False
            if f=='COMPLETE.BIN' and k==4: INK=7;SH=e[0]==226
            draw(a,*e)
        assert o not in new or (new[o]==a).all(),(f,k);new[o]=a
    n=0
    for f in files:
        d=bytearray(F.get(f) or rd(f))
        for r in find(bytes(d)):
            if r[1]>1: continue
            o=idx(bytes(d),r).tobytes()
            if o in new: store(d,r,new[o]);n+=1
        F[f]=bytes(d)
    print('창 그림',len(new),'장 →',n,'곳')
import staff,names
def titles(F):
    """스테이지 제목 (256x64 = 320x32 를 접은 것)"""
    T=open('work/tr/stg.txt',encoding='utf-8').read().rstrip('\n').split('\n');assert len(T)==68
    S=names.STAGE[:30]
    for f,L in(('BIN/SUBTIT.BIN',S),('PARALLEL/STGT.BIN',S+T)):
        d=bytearray(rd(f));R=find(bytes(d))[1:];assert len(R)==len(L)
        for r,t in zip(R,L):
            m=staff.word(t,26,28,300);h,w=m.shape;x=max(0,150-w//2);A=np.zeros((32,512),'u1')
            A[3:3+h,x:x+w]=np.clip(np.round(m*14),0,14);a=np.concatenate([A[:,:256],A[:,256:]]);store(d,r,a)
        F[f]=bytes(d)
def slant(F):
    d=bytearray(rd('BIN/KATUSI.TIM'));r=find(bytes(d))[0];a=idx(bytes(d),r).copy()
    def put(t,y,h,x0,x1,cw=26):
        nonlocal a
        z=a[y:y+h+3,x0:x1];z[:]=15;m=staff.word(t,h,cw,x1-x0);w=m.shape[1];v=np.array([15,1,1,2,3,4,5,6,8,9,10,11,12,13,14,0],'u1')[np.clip(np.round(m*15),0,15).astype(int)]
        q=x0+(x1-x0-w)//2;a[y+1:y+1+h,q:q+w]=v
    put('반다이 로고 표시 중',4,14,100,380);put('표시 중',50,13,316,402,24)
    for t,x0,x1 in(('상',2,38),('좌',94,130),('하',186,219),('우',274,308)): put(t,22,15,x0,x1)
    store(d,r,a);F['BIN/KATUSI.TIM']=bytes(d)
    d=bytearray(F.get('BIN/STAFF.BIN') or rd('BIN/STAFF.BIN'));r=find(bytes(d))[0];a=idx(bytes(d),r).copy()
    for t,y in(('이벤트 달성률',2),('무비 달성률',22)):
        a[y:y+17,0:300]=15;m=staff.word(t,12,28,290);v=np.array([15,1,1,2,3,4,5,6,8,9,10,11,12,13,14,0],'u1')[np.clip(np.round(m*15),0,15).astype(int)];a[y+1:y+13,4:4+m.shape[1]]=v
    store(d,r,a);F['BIN/STAFF.BIN']=bytes(d)
def gold(F):
    for f,t in(('DATA/ZNTIM.BIN','지온공국군 승리'),('DATA/USTIM.BIN','연방군 승리')):
        d=bytearray(rd(f));r=find(bytes(d))[1];a=idx(bytes(d),r);H,W=a.shape;m0=a>0
        inn=m0.copy();e=np.pad(m0,1);inn&=e[:-2,1:-1]&e[2:,1:-1]&e[1:-1,:-2]&e[1:-1,2:]
        S=8;ff=ft('NanumSquareNeo-dEb.ttf',26*S);im=Image.new('L',(400*S,40*S),0);D=ImageDraw.Draw(im);D.text((40,20),t,font=ff,fill=255,stroke_width=int(.5*S),stroke_fill=255)
        im=im.crop(im.getbbox());ys,xs=np.nonzero(m0);h=ys.max()+1-ys.min();w0=xs.max()+1-xs.min();w=min(w0,round(im.width/im.height*h*1.12))   # 원본 글자 범위에 맞춤
        m=np.zeros_like(m0);x=xs.min()+(w0-w)//2;m[ys.min():ys.min()+h,x:x+w]=np.asarray(im.resize((w,h),Image.LANCZOS))>128
        e=np.pad(m,1);n=m&e[:-2,1:-1]&e[2:,1:-1]&e[1:-1,:-2]&e[1:-1,2:]
        o=np.zeros_like(a);Yi,Xi=np.nonzero(inn);Yb,Xb=np.nonzero(m0&~inn)
        for y,x in zip(*np.nonzero(m)):
            Y,X=(Yi,Xi) if n[y,x] else (Yb,Xb);k=((Y-y)**2*4+(X-x)**2).argmin();o[y,x]=a[Y[k],X[k]]
        store(d,r,o);F[f]=bytes(d)
# 타이틀·옵션 글자판 (y,x0,x1,글,정렬)
BOARD={('BIN/TITDATA.BIN',2):[(0,40,190,'소츠 에이전시','l'),(32,8,92,'선라이즈','l'),(32,96,184,'이어하기','c'),(32,184,250,'사운드','l'),(64,0,80,'옵션','c'),(64,80,156,'스퀘어','l'),(64,156,200,'라인','l'),(64,200,256,'시작','c'),(96,0,71,'볼륨','l'),(96,71,169,'시스템 데모','l'),(128,0,57,'전투','l'),(128,161,240,'새 게임','c'),(144,0,119,'패러렐 모드','c'),(144,119,256,'컴플리트 모드','c'),(160,0,140,'오리지널 모드','c')],
('OPTION/OPTION.BIN',1):[(0,40,190,'소츠 에이전시','l'),(16,216,254,'뉴','l'),(32,8,92,'선라이즈','l'),(32,96,184,'이어하기','l'),(32,184,250,'오디오','l'),(48,151,250,'시스템 데모','l'),(64,0,80,'옵션','l'),(64,80,156,'스퀘어','l'),(64,156,200,'라인','l'),(64,200,256,'시작','l'),(96,0,71,'볼륨','l'),(96,71,180,'커서 속도','l'),(96,200,246,'모드','l'),(112,160,256,'오리지널','l'),(128,0,57,'전투','l'),(128,161,253,'컴플리트','l'),(144,0,77,'패러렐','l'),(144,77,191,'배속 변경','l'),(160,0,115,'세계 지도','l')],
('DATA/TITLETIM.BIN',3):[(0,40,190,'소츠 에이전시','l'),(32,8,92,'선라이즈','l')]}
def wide(t,cw,h=14):
    """640폭 화면용 납작한 굵은 글자 (가로 cw, 세로 h)"""
    f=ft('NanumSquareNeo-dEb.ttf',96);out=[]
    for c in t:
        if c==' ': out.append(np.zeros((h,7),bool));continue
        im=Image.new('L',(120,140),0);ImageDraw.Draw(im).text((10,10),c,font=f,fill=255)
        im=im.crop((10,12,10+int(f.getlength(c)),12+100));out.append(np.asarray(im.resize((cw,h),Image.BOX))>118)
    return np.concatenate(out,1)
def board(F):
    new={}
    for (f,k),L in BOARD.items():
        d=rd(f);r=find(d)[k];a=idx(d,r).copy();o=a.tobytes()
        for y,x0,x1,t,al in L:
            z=a[y:y+16,x0:x1];z[:]=0;m=wide(t,min(20,(x1-x0-2-7*t.count(' '))//len(t.replace(' ',''))));w=m.shape[1]
            assert w<=x1-x0,(t,w,x1-x0);q=x0+((x1-x0-w)//2 if al=='c' else 0);a[y+1:y+15,q:q+w][m]=1
        new[o]=a
    n=[]
    for f in('BIN/TITDATA.BIN','OPTION/OPTION.BIN','DATA/TITLETIM.BIN','OPTION/MARU_C.TIM'):
        d=bytearray(F.get(f) or rd(f))
        for r in find(bytes(d)):
            if r[1]==0:
                o=idx(bytes(d),r).tobytes()
                if o in new: store(d,r,new[o]);n.append(f)
        F[f]=bytes(d)
    print('글자판',n)
ICON='순번 공격 회전 하차 이동 사출 회수 교환 고저 유닛 계속 좌표 지형 색적 반전 사선 설정 무기 추가 시스템 무장 포기 탑재 탑승 교체 분리 발진 배치 전환 되돌리기 자동 변경 실행 정보 성능 열기 함재 접속 앞 뒤 닫기 스크롤 중지 종료 진입 플레이어 사이코뮤 지도 조작 결정 비트 최단 입력 저장·로드 반격 방향'.split()
LAB=[(203,51,229,62,'고장'),(203,67,229,78,'배리어'),(24,110,48,121,'B이'),(24,124,48,135,'B비'),(24,138,48,149,'보행'),(24,152,48,163,'궤도'),(24,166,48,177,'차륜'),(24,180,48,191,'H이'),(24,194,48,205,'잠행'),(24,207,48,219,'고Lv'),(51,196,79,208,'거리'),(168,128,216,140,'위 유닛'),(168,142,216,153,'아래 유닛')]
def small(t,w):
    """폭에 맞는 갈무리11(12점) 글자. 안 들어가면 좁은 갈무리"""
    for n in('Galmuri11.ttf','Galmuri11-Condensed.ttf'):
        f=ft(n,12);im=Image.new('L',(200,14),0);x=0
        for c in t:
            if c==' ': x+=4;continue
            ImageDraw.Draw(im).text((x,-1),c,font=f,fill=255);x+=int(f.getlength(c))
        m=np.asarray(im)>127
        if m.any(0).nonzero()[0].max()+1<=w: break
    else: raise AssertionError((t,w))
    return m[:12,:m.any(0).nonzero()[0].max()+1]
def icons(F):
    from gl import E
    a=rd('DATA/FONT.BIN');R=find(a);A0=idx(a,R[0]);A1=idx(a,R[1])
    def labels(x):
        y=x.copy();n=0
        for x0,y0,x1,y1,t in LAB:
            z=A0[y0:y1,x0:x1];g=x[y0:y1,x0:x1];v,c=np.unique(z,return_counts=True);o=np.argsort(-c);bg,ink=v[o[0]],v[o[1]]
            if t=='차륜': bg,ink=ink,bg
            if (z==g).mean()<.85: continue
            q=y[y0:y1,x0:x1];q[:]=bg;m=small(t,x1-x0);r=np.nonzero(m.any(1))[0];m=m[r[0]:r[-1]+1][:y1-y0];h,w=m.shape
            q[(y1-y0-h+1)//2:(y1-y0-h+1)//2+h,(x1-x0-w)//2:(x1-x0-w)//2+w][m]=ink;n+=1
        return y,n
    cells=[]
    ink=A1[160:232].max();e=E[211];dash=A1[e[4]:e[4]+12,e[3]:e[3]+8].copy()
    for i,t in enumerate(ICON): cells.append((E[i][3],E[i][4],20 if i in(35,37) else 24 if i==40 else E[i][1],t))
    n=0
    P=[l.split(' ') for l in open('work/tims.txt',encoding='utf-8') if l.split(' ')[2]=='0']
    for p in dict.fromkeys(x[0] for x in P):
        d=None
        for r in find(F.get(p) or rd(p)):
            if r[1]!=0 or r[4]!=64 or r[5]!=256: continue
            d=d or bytearray(F.get(p) or rd(p));x=idx(bytes(d),r)
            y,k=labels(x)
            if k>=5: print('  표시',k,end='')
            elif (x[160:232]==A1[160:232]).mean()>.98:
                y=x.copy();y[196:208,164:168]=0;y[196:208,212:216]=0
                for u,v,w,t in cells: y[v:v+12,u:u+w]=0
                for u,v,w,t in cells:
                    m=small(t,w);q=u+(w-m.shape[1])//2 if len(t)<4 else u;y[v:v+12,q:q+m.shape[1]][m]=ink
            else: continue
            store(d,r,y);F[p]=bytes(d);n+=1;print('  아이콘',p)
    print('아이콘 시트',n)
def logo(F):
    """타이틀 로고 바로 아래에 작은 한글 제목 (로고는 그대로)"""
    f='BIN/TITDATA.BIN';d=bytearray(F.get(f) or rd(f));r=find(bytes(d))[3];o=r[0]+r[7]-r[4]*r[5]*2
    a=np.frombuffer(bytes(d[o:o+640*240]),'u1').reshape(240,640).copy();assert len(np.unique(a[152:170]))<=2
    c=np.frombuffer(bytes(d),'<u2',256,r[0]+20).astype(int);P=np.stack([c>>k&31 for k in(0,5,10)],1).astype(float);P[c==0]=99
    g=ft('NanumSquareNeo-dEb.ttf',104);t='기동전사 건담 퍼펙트 원이어워';W=int(g.getlength(t));im=Image.new('L',(W+16,130),0);ImageDraw.Draw(im).text((8,8),t,font=g,fill=255);b=im.getbbox()
    m=np.asarray(im.crop(b).resize((280,13),Image.LANCZOS))/255.;q=180;z=a[134:147,q:q+280]
    bg=P[z];tgt=bg*(1-m[...,None])+np.array([3,3,8.])*m[...,None];k=((tgt[:,:,None]-P)**2).sum(-1).argmin(-1);z[m>.08]=k[m>.08]
    d[o:o+640*240]=a.tobytes();F[f]=bytes(d)
def build(F):
    windows(F);staff.build(F);titles(F);slant(F);gold(F);board(F);icons(F);logo(F)
if __name__=='__main__':
    F={};build(F)
    import os
    os.makedirs('work/f/K',exist_ok=True)
    for f in F: open('work/f/K/'+f.replace('/','_'),'wb').write(F[f])
