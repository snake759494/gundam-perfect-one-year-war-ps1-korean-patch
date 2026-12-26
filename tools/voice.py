"""voice.py : 음성 자막 블록을 각 STR 의 빈 섹터에 배치. plan(subs)→(ftab,btab,[(lba,블록)])"""
import sys;sys.path.insert(0,'tools')
import numpy as np,struct
import vsub
from iso import Iso
NAMES=None
def names():
    global NAMES
    if NAMES is None:
        d=open('work/f/SLPS_009.20','rb').read();B=0x8000f800;NAMES=[]
        for i in range(88):
            p=struct.unpack_from('<I',d,0x80047fc4+4*i-B)[0]-B;NAMES.append(d[p:d.index(0,p)].decode().split('\\')[-1][:-6])
    return NAMES
def plan(subs,I):
    """subs {'0101.00':[(초,초,[줄])]}"""
    a=np.frombuffer(I.d,'u1').reshape(-1,2352);L={n.split('/')[-1][:-4]:(l,(z+2047)//2048) for n,l,z,at in I.ls() if '.STR' in n and n[0]=='V'}
    ft=[];bt=[];W=[];mx=0
    for nm in names():
        c={int(k[-2:]):v for k,v in subs.items() if k[:-3]==nm and v}
        if not c or nm not in L: ft.append((0,255));continue
        c={k:[(int(x*60),int(y*60),t) for x,y,t in v] for k,v in c.items()}
        for sh in (5,4,3,2,1,0):
            G={}
            for k,v in c.items(): G.setdefault(k>>sh,{})[k]=v
            B={g:vsub.block(v) for g,v in G.items()}
            if all(len(b)<=6144 for b in B.values()): break
        else: raise SystemExit('블록 초과 '+nm)
        l,n=L[nm];z=((a[l:l+n,18]&4)==0)&(a[l:l+n,18]!=0x80)
        run=[];i=0
        while i+3<=n:
            if z[i:i+3].all(): run.append(i);i+=3
            else: i+=1
        N=(31>>sh)+1;assert len(run)>=N,(nm,len(run),N)
        ft.append((len(bt),sh))
        # 되도록 파일 앞쪽 대사 근처: 묶음 순서대로 고르게
        pick=run if N==len(run) else [run[len(run)*g//N] for g in range(N)]
        for g in range(N):
            bt.append(pick[g])
            if g in B: W.append((l+pick[g],B[g]));mx=max(mx,len(B[g]))
    print('자막 블록',len(W),'목록',len(bt),'최대',mx)
    return ft,bt,W
