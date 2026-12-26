"""disc.py : 수정 파일 dict + 음성 자막 블록 → 한글판 이미지"""
import sys,os,struct,glob,shutil;sys.path.insert(0,'tools')
import numpy as np
import isow
from isow import SEC
from cdecc import fix_sector_mode2form1
SRC=glob.glob('*(Japan) (Track 1).bin')[0]
bcd=lambda x:(x//10)*16+x%10
def recs(d):
    """이름 → (디렉터리 섹터, 위치, lba, 크기)"""
    out={}
    def walk(l,z,pre):
        for k in range((z+2047)//2048):
            s=d[(l+k)*SEC+24:(l+k)*SEC+2072];o=0
            while o<2048 and s[o]:
                r=s[o:o+s[o]];nm=r[33:33+r[32]];a,b=struct.unpack('<I',r[2:6])[0],struct.unpack('<I',r[10:14])[0]
                if nm not in(b'\0',b'\1'):
                    nm=nm.decode('latin1').split(';')[0]
                    if r[25]&2: walk(a,b,pre+nm+'/')
                    else: out[pre+nm]=(l+k,o,a,b)
                o+=s[o]
    r=d[16*SEC+24+156:16*SEC+24+190];walk(struct.unpack('<I',r[2:6])[0],struct.unpack('<I',r[10:14])[0],'')
    return out
def blank(lba,n):
    s=np.zeros((n,SEC),np.uint8);s[:,1:11]=255
    for i in range(n):
        a=lba+i+150;s[i,12:16]=[bcd(a//4500),bcd(a//75%60),bcd(a%75),2]
    s[:,18]=s[:,22]=8
    return s
def rawwrite(f,lba,data,sub=(1,0,8,0)):
    """빈(오디오 아님) 섹터를 데이터 섹터로 바꿔 쓰기"""
    n=(len(data)+2047)//2048;f.seek(lba*SEC);s=np.frombuffer(f.read(n*SEC),'u1').reshape(n,SEC).copy()
    s[:,16:24]=np.array(list(sub)*2,'u1');s[:,24:2072]=np.frombuffer(data.ljust(n*2048,b'\0'),'u1').reshape(n,2048)
    f.seek(lba*SEC);f.write(isow.fix(s).tobytes())
def build(dst,files,blocks=(),movies=()):
    """files {경로:bytes}, blocks [(lba,bytes)], movies [(lba,원시 섹터 bytes)]"""
    shutil.copyfile(SRC,dst)
    src=open(SRC,'rb');end=os.path.getsize(SRC)//SEC;d=np.memmap(SRC,'u1','r')
    class D:
        def __getitem__(s,k): return d[k].tobytes()
    R=recs(D())
    with open(dst,'r+b') as f:
        f.truncate(end*SEC)
        app=[];cur=end
        for n,b in files.items():
            ds,o,l,z=R[n]
            if (len(b)+2047)//2048<=(z+2047)//2048:
                isow.write(f,l,b)
                if len(b)!=z: isow.setrec(f,ds,o,l,len(b))
            else:
                m=(len(b)+2047)//2048;s=blank(cur,m);s[:,24:2072]=np.frombuffer(b.ljust(m*2048,b'\0'),'u1').reshape(m,2048);s[-1,18]=s[-1,22]=0x89
                f.seek(cur*SEC);f.write(isow.fix(s).tobytes());isow.setrec(f,ds,o,cur,len(b));print('뒤로 옮김',n,cur,m);cur+=m
        if cur>end:
            f.seek(cur*SEC);f.write(isow.fix(blank(cur,150)).tobytes());add=cur+150-end
            for n,(ds,o,l,z) in R.items():
                if l>=end: isow.setrec(f,ds,o,l+add,z);print('음악 트랙 위치',n,l,'→',l+add)
            f.seek(16*SEC+24);p=bytearray(f.read(2048));v=struct.unpack_from('<I',p,80)[0]+add;struct.pack_into('<I',p,80,v);struct.pack_into('>I',p,84,v);isow.write(f,16,bytes(p))
        for l,b in blocks: rawwrite(f,l,b)
        for l,b in movies: f.seek(l*SEC);f.write(b)
