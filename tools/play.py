"""play.py 포트 불러올상태|- 저장이름|- 순서... : 이어서 실행, 바뀐 화면만 work/s/p<포트>.png 로 모음.
   버튼:대기  -:대기  W주소=헥스  L상태  S상태  *N(버튼들):대기.  TL=초 SC=배율 N=열 TH=변화 문턱 ALL=1 모두"""
import sys,os,time,re;sys.path.insert(0,'tools')
from emu import Emu
from PIL import Image,ImageDraw
import numpy as np
pt,st,out=sys.argv[1:4];e=Emu(int(pt));p=lambda s:os.path.abspath('work/s/%s.st'%s)
TL=float(os.environ.get('TL',50));TH=float(os.environ.get('TH',.012));N=int(os.environ.get('N',4));K=[];V=[];T=time.time();i=-1
if st!='-': e(cmd='load',path=p(st))
Q=[]
for s in ' '.join(sys.argv[4:]).split():
    m=re.match(r'\*(\d+)\(([^)]*)\)(?::(\d+))?$',s)
    if m: Q+=[b+':'+(m[3] or '60') for _ in range(int(m[1])) for b in m[2].split(',')]
    else: Q.append(s)
for i,s in enumerate(Q):
    if time.time()-T>TL: print('중단',i,len(Q));break
    if s[0]=='W': a,h=s[1:].split('=');e(cmd='write',addr=a,hex=h);continue
    if s[0]=='L': e(cmd='load',path=p(s[1:]));continue
    if s[0]=='C':   # 커서 이동 Cx,y (화면 좌표)
        x,y=map(int,s[1:].split(','));h=(x-160&65535).to_bytes(2,'little').hex()+(y-120&65535).to_bytes(2,'little').hex()
        if os.environ.get('CUR2'):
            e(cmd='write',addr=os.environ['CUR2'],hex=(x-160&0xffffffff).to_bytes(4,'little').hex()+(y-120&0xffffffff).to_bytes(4,'little').hex());e.run(6);continue
        for a in os.environ.get('CUR','800cd2fc').split(','): e(cmd='write',addr=a,hex=h)
        e.run(3);continue
    if s[0]=='P':   # 세이브 화면 커서 Px,y (640x240 좌표)
        x,y=map(int,s[1:].split(','));e(cmd='write',addr='8009d2bc',hex=x.to_bytes(4,'little').hex()+y.to_bytes(4,'little').hex());e.run(4);continue
    if s[0]=='S': e(cmd='save',path=p(s[1:]));continue
    if s[0]=='B':   # B버튼+버튼:대기 = 함께 누른 채 (B:0 = 뗌)
        b,w=s[1:].split(':');e(cmd='buttons',hold=[x for x in b.split('+') if x]);e.run(int(w)) if int(w) else None;s='-:1'
    b,w=(s.split(':')+['50'])[:2];e.run(int(w)) if b=='-' else e.tap(b,4,int(w))
    g='work/s/_p%s.png'%pt;e.shot(g);im=Image.open(g).convert('RGB').copy()
    if im.width>400: im=im.resize((im.width//2,im.height//2) if im.height>300 else (im.width//2,im.height),1)
    v=np.asarray(im.resize((160,120))).astype(int)
    if not os.environ.get('ALL') and any((abs(v-u).sum(2)>70).mean()<TH for u in V[-60:]): continue
    V.append(v);ImageDraw.Draw(im).text((2,0),'%d %s'%(i,s),fill=(255,255,0));K.append(im)
if out!='-': e(cmd='save',path=p(out))
if K:
    W=max(k.width for k in K);H=max(k.height for k in K)
    S=Image.new('RGB',(W*N,(len(K)+N-1)//N*H))
    for j,k in enumerate(K): S.paste(k,(j%N*W,j//N*H))
    z=float(os.environ.get('SC',1));S.resize((int(S.width*z),int(S.height*z)),0).save('work/s/p%s.png'%pt)
print(pt,i+1,len(K),'%.0fs'%(time.time()-T))
