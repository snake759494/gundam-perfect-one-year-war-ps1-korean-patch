"""thr2.py 포트 시작상태 이름 초 시작스테이지 끝스테이지 [결과] : 음성 자막을 끝까지 보며 진행 (버튼은 자막이 멎었을 때만).
 시작 상태의 스테이지 번호를 (시작-1)로 바꾸고 승리시켜 원하는 스테이지부터 시작. 자막 줄은 work/s/q_이름_N.png, 화면은 work/s/h_이름_N.png"""
import sys,os,time,struct;sys.path[:0]=['tools']
from emu import Emu
from PIL import Image,ImageDraw
import numpy as np
port,st,nm,sec,s0,s1=int(sys.argv[1]),sys.argv[2],sys.argv[3],int(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6]);res=int(sys.argv[7]) if len(sys.argv)>7 else 1
e=Emu(port);e(cmd='load',path=os.path.abspath('work/s/%s.st'%st));gp=0x80063bb0
rd=lambda o:struct.unpack('<H',e.read(gp+o,2))[0]
wr=lambda o,v:e(cmd='write',addr='%x'%(gp+o),hex=struct.pack('<H',v).hex())
def sheet(L,w,h,c,p):
    if not L: return
    S=Image.new('RGB',(w*c,h*((len(L)+c-1)//c)))
    for i,k in enumerate(L): S.paste(k,(i%c*w,i//c*h))
    S.save(p)
if s0>0: wr(0x234,s0-1);wr(0x168,1)
bs=None;bn=0;PAR=rd(0x17c)==1;ALT=os.environ.get('ALT','')
NP=int(os.environ.get('NP','0'))
g='work/s/_q%s.png'%nm;T=time.time();Q=[];H=[];nq=nh=0;pb=np.zeros((51,280),bool);quiet=0;ps=None;last=[];log=[];n=k=0
while time.time()-T<sec:
    m,s=rd(0x88),rd(0x234)
    if s!=ps: log.append((s,round(time.time()-T)));ps=s;print(log[-1],flush=True);idle=0
    if s>s1 or (m==13 and n>50): break
    if PAR:                       # 아군 선턴 화에서 걸리면 브리핑으로 돌아가 바로 승리
        st0=os.path.abspath('work/s/_b%s.st'%nm)
        if m==2 and bs!=s: e(cmd='save',path=st0);bs=s
        bn=bn+1 if m==0 else 0
        if bn>25 and bs==s: e(cmd='load',path=st0);wr(0x168,1);bn=0
    e.run(30);e.shot(g);im=Image.open(g).convert('RGB').resize((320,240));n+=1
    b=np.asarray(im.convert('L')).astype(int)[185:236,20:300]>200;vis=b.mean()>.012
    new=vis and (b!=pb).mean()>.012;pb=b
    quiet=0 if new else quiet+1
    v=np.asarray(im.resize((80,60))).astype(int)
    if new:
        d=im.crop((0,186,320,238));ImageDraw.Draw(d).text((0,0),'S%d M%d %d'%(s+1,m,n),fill=(255,255,0));Q.append(d)
        if len(Q)==108: sheet(Q,320,52,6,'work/s/q_%s_%d.png'%(nm,nq));nq+=1;Q=[]
    if v.max()>30 and all(np.abs(v-w).mean()>9 for w in last[-12:]):
        d=im.copy();ImageDraw.Draw(d).text((0,0),'S%d M%d %d'%(s+1,m,n),fill=(255,255,0));H.append(d);last.append(v)
        if len(H)==24: sheet(H,320,240,6,'work/s/h_%s_%d.png'%(nm,nh));nh+=1;H=[]
    if m==0 and (quiet>=24 or PAR) and rd(0x168)==0: wr(0x168,res);quiet=6
    if m==14 and quiet>=4:      # 배속 화면은 EXIT 를 눌러 나감
        for a in('800cd2fc',): e(cmd='write',addr=a,hex='94ffe7ff')
        e.run(4);e.tap('a',8,2);quiet=0
    elif quiet>=(NP if m==11 and NP else 22 if vis else 7):
        if m==11 and ALT: e.tap(ALT,6,20)
        e.tap(('a','start','a','a')[k%4],8,2);k+=1
sheet(Q,320,52,6,'work/s/q_%s_%d.png'%(nm,nq));sheet(H,320,240,6,'work/s/h_%s_%d.png'%(nm,nh))
print(nm,'끝 자막쪽',nq+1,'화면쪽',nh+1,log)
