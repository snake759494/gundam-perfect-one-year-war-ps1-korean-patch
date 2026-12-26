"""thru.py 시작상태 초 [결과=1승리/2패배] [이름] : 승패 판정을 치트로 고정하고 끝까지 자동 진행.
 새 화면만 모아 work/s/th_이름_N.png (24장씩), 스테이지 경계마다 상태 저장"""
import sys,os,time,struct;sys.path[:0]=['tools']
from emu import Emu
from PIL import Image,ImageDraw
import numpy as np
st,sec=sys.argv[1],int(sys.argv[2]);res=int(sys.argv[3]) if len(sys.argv)>3 else 1;nm=sys.argv[4] if len(sys.argv)>4 else st
WAIT=int(os.environ.get('WAIT','50'))
e=Emu();c0=0;pb=np.zeros((51,280),bool);HOLD=int(os.environ.get('HOLD','30'))
if st!='-': e(cmd='load',path=os.path.abspath('work/s/%s.st'%st))
gp=0x80063bb0;rd=lambda o:struct.unpack('<H',e.read(gp+o,2))[0]
old=bytes.fromhex('d8ffbd270680033c');T=time.time();K=[];last=[];n=0;page=0;ps=None;g='work/s/_t%s.png'%nm;log=[]
code=struct.pack('<5I',0x3c018006,0x34020000|res,0xa4223d18,0x03e00008,0)
def flush():
    global K,page
    if not K: return
    S=Image.new('RGB',(320*6,240*((len(K)+5)//6)))
    for i,k in enumerate(K): S.paste(k,(i%6*320,i//6*240))
    S.save('work/s/th_%s_%d.png'%(nm,page));page+=1;K=[]
while time.time()-T<sec:
    m,s=rd(0x88),rd(0x234)
    c0=c0+1 if m==0 and e.read(0x80088cd8,8)==old else 0
    if c0 and c0%HOLD==0 and rd(0x168)==0: e(cmd='write',addr='80063d18',hex=struct.pack('<H',res).hex())
    if s!=ps: e(cmd='save',path=os.path.abspath('work/s/th%d.st'%s));log.append((s,round(time.time()-T)));ps=s
    e.run(WAIT);e.shot(g);im=Image.open(g).convert('RGB').resize((320,240));v=np.asarray(im.resize((80,60))).astype(int)
    b=np.asarray(im.convert('L')).astype(int)[185:236,20:300]>200
    sub=b.mean()>.012 and (b!=pb).mean()>.02;pb=b if sub else pb      # 자막 줄이 바뀜
    if v.max()>30 and (sub and m!=0 or all(np.abs(v-w).mean()>7 for w in last[-8:])):
        d=im.copy();ImageDraw.Draw(d).text((2,0),'S%d M%d %d'%(s+1,m,n),fill=(255,255,0));K.append(d);last.append(v)
        if len(K)==24: flush()
    e.tap(('a','start','a','a')[n%4],8,2);n+=1
flush();e(cmd='save',path=os.path.abspath('work/s/th_end.st'));print(nm,'누름',n,'쪽',page,'스테이지',log)
