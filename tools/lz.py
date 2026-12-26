"""lz.py : 스태프롤 LZ (u32 크기, 플래그 LSB부터 1=그대로, u16 = 거리<<5 | 길이-3)"""
import struct
def dec(d,o=0):
    n=struct.unpack_from('<I',d,o)[0];o+=4;r=bytearray();f=1
    while len(r)<n:
        if f==1: f=d[o]|0x100;o+=1
        if f&1: r.append(d[o]);o+=1
        else:
            v=d[o]|d[o+1]<<8;o+=2;k=v>>5
            for _ in range((v&31)+3): r.append(r[len(r)-k] if k<=len(r) else 0)
        f>>=1
    return bytes(r[:n])
def enc(b):
    n=len(b);out=bytearray(struct.pack('<I',n));H={};i=0;it=[]
    def add(p):
        if p+3<=n: H.setdefault(b[p:p+3],[]).append(p)
    while i<n:
        L=0;D=0
        for p in reversed(H.get(b[i:i+3],())[-60:] if b[i:i+3] in H else ()):
            if i-p>2047: break
            m=3
            while m<34 and i+m<n and b[p+m]==b[i+m]: m+=1
            if m>L: L=m;D=i-p
            if m==34: break
        if L>=3: it.append(struct.pack('<H',D<<5|L-3));s=L
        else: it.append(b[i:i+1]);s=1
        for p in range(i,i+s): add(p)
        i+=s
    for k in range(0,len(it),8):
        g=it[k:k+8];out.append(sum(1<<j for j,x in enumerate(g) if len(x)==1));out+=b''.join(g)
    return bytes(out)
