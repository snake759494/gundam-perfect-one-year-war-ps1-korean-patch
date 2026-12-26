"""fmd.py : MDEC ver2 빠른 해독·부호화(numba). 블록 = int32[n,64](지그재그 순, [0]=DC)"""
import sys,struct;sys.path.insert(0,'tools')
import numpy as np,numba as nb,mdec as M,mdecimg as MI
LUT=np.full(1<<17,-1,np.int64);RT=np.full((64,512),-1,np.int64)   # 부호: len<<20|run<<10|level
for c,r,l in M.AC_VLC:
    v=int(c,2)<<(17-len(c));LUT[v:v+(1<<(17-len(c)))]=len(c)<<20|r<<10|l;RT[r,l]=len(c)<<20|int(c,2)
v=2<<15;LUT[v:v+(1<<15)]=2<<20|63<<10|1023       # EOB
v=1<<11;LUT[v:v+(1<<11)]=6<<20|63<<10|1022       # ESC
@nb.njit(cache=True)
def _dec(w,n,LUT):
    Z=np.zeros((n,64),np.int32);p=0;T=len(w)*16
    def dummy(): pass
    for b in range(n):
        if p+12>T: return Z,b
        a=0
        for k in range(10): a=a<<1|((w[(p+k)>>4]>>(15-((p+k)&15)))&1)
        p+=10;Z[b,0]=a-1024 if a>=512 else a;i=0
        while True:
            a=0
            for k in range(17):
                q=p+k;a=a<<1|(((w[q>>4]>>(15-(q&15)))&1) if q<T else 0)
            e=LUT[a]
            if e<0: return Z,-b-1
            p+=e>>20;r=(e>>10)&1023;l=e&1023
            if r==63 and l==1023: break
            if r==63 and l==1022:
                a=0
                for k in range(16): a=a<<1|((w[(p+k)>>4]>>(15-((p+k)&15)))&1)
                p+=16;r=a>>10;l=a&1023
                if l>=512: l-=1024
            else:
                if (w[p>>4]>>(15-(p&15)))&1: l=-l
                p+=1
            i+=r+1
            if i>63: return Z,-b-1
            Z[b,i]=l
    return Z,n
def decode(bs,n):
    q=struct.unpack_from('<H',bs,4)[0];w=np.frombuffer(bs[8:len(bs)//2*2],'<u2').astype(np.int64);Z,k=_dec(w,n,LUT);assert k==n,(k,n);return q,Z
@nb.njit(cache=True)
def nbits(Z,RT):
    t=74
    for b in range(len(Z)):
        t+=12;z=0
        for i in range(1,64):
            l=Z[b,i]
            if l==0: z+=1;continue
            e=RT[z,abs(l)] if abs(l)<512 else -1
            t+=22 if e<0 else (e>>20)+1
            z=0
    return t
@nb.njit(cache=True)
def _enc(Z,RT,o):
    p=0;codes=0
    def put(o,p,v,n):
        for k in range(n-1,-1,-1):
            if (v>>k)&1: o[p>>4]|=1<<(15-(p&15))
            p+=1
        return p
    for b in range(len(Z)):
        p=put(o,p,Z[b,0]&1023,10);z=0;codes+=2
        for i in range(1,64):
            l=Z[b,i]
            if l==0: z+=1;continue
            e=RT[z,abs(l)] if abs(l)<512 else -1
            if e<0: p=put(o,p,1,6);p=put(o,p,z,6);p=put(o,p,l&1023,10)
            else: p=put(o,p,e&0xfffff,e>>20);p=put(o,p,1 if l<0 else 0,1)
            z=0;codes+=1
        p=put(o,p,2,2)
    p=put(o,p,0x1ff,10);return p,codes
def encode(Z,q):
    o=np.zeros(nbits(Z,RT)//16+4,np.int64);p,c=_enc(Z,RT,o);b=o[:(p+15)//16].astype('<u2').tobytes()
    b+=bytes(-(8+len(b))%4);return struct.pack('<HHHH',((c+1)//2+31)//32*32,0x3800,q,2)+b
QZ=MI.QT[MI.ZZ]
def image(Z,q,w,h):
    n=len(Z);z=Z*QZ*q/8.;z[:,0]=Z[:,0]*MI.QT[0];F=np.zeros((n,8,8));F[:,MI.ZR,MI.ZC]=z;px=MI.idct_batch(F)
    mw,mh=MI.mb_grid(w,h);P=px.reshape(mw,mh,6,8,8)
    pl=lambda k:P[:,:,k].transpose(1,2,0,3).reshape(mh*8,mw*8)
    Y=np.zeros((mh*16,mw*16))
    for k in range(4):
        G=P[:,:,2+k]
        for r in range(1): Y.reshape(mh,16,mw,16)[:,(k//2)*8:(k//2)*8+8,:,(k%2)*8:(k%2)*8+8]=G.transpose(1,2,0,3)
    Cr,Cb=(np.repeat(np.repeat(pl(k),2,0),2,1) for k in(0,1))
    return np.clip(np.dstack([Y+1.402*Cr,Y-.3437*Cb-.7143*Cr,Y+1.772*Cb])+128,0,255)[:h,:w].astype(np.uint8)
def mbs(rgb):
    """(n,16,16,3) → DCT 계수 (n,6,64) 지그재그"""
    r,g,b=(rgb[...,k].astype(float) for k in range(3));Y=.299*r+.587*g+.114*b-128;Cb=-.1687*r-.3313*g+.5*b;Cr=.5*r-.4187*g-.0813*b
    d=lambda c:(c[:,0::2,0::2]+c[:,0::2,1::2]+c[:,1::2,0::2]+c[:,1::2,1::2])/4
    S=np.stack([d(Cr),d(Cb),Y[:,:8,:8],Y[:,:8,8:],Y[:,8:,:8],Y[:,8:,8:]],1);return MI.dct_batch(S)[...,MI.ZR,MI.ZC]
def quant(F,q,dead=0,cut=64):
    Z=np.clip(np.rint(F*8/(QZ*q)),-512,511);Z[np.abs(Z)<=dead]=0
    Z[...,cut:]=0;Z[...,0]=np.clip(np.rint(F[...,0]/MI.QT[0]),-512,511);return Z.astype(np.int32)
def requant(Z,q,q2):
    if q==q2: return Z.copy()
    R=(np.abs(Z)*q/q2+.45).astype(np.int32)*np.sign(Z);R[:,0]=Z[:,0];return R.astype(np.int32)
if __name__=='__main__':
    import mov,time
    for n,i in (('OPEN',100),('OPEN',1200),('OPEN',2950),('END',1660)):
        fr=mov.flist(n)[i];_,w,h,s,nn,bs=fr;N=((w+15)//16)*((h+15)//16)*6;q,Z=decode(bs,N);t=time.time();q,Z=decode(bs,N);im=image(Z,q,w,h);b=encode(Z,q);t=time.time()-t
        o=mov.dec(fr);hd,bl=M.decode_frame(bs,N);b0=M.encode_blocks([dict(dc=x['dc'],ac=[(r,l,0) for r,l,_ in x['ac']]) for x in bl],q,2)
        print(n,i,'그림 같음',np.abs(im.astype(int)-o).max(),'부호 같음',b==b0,'원본과',bs[:len(b)]==b,'%.3fs'%t)
