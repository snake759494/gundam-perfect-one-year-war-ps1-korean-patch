"""내레이션 원문/번역 읽기: load() -> {오프셋:(원문바이트길이,[줄],꼬리)}"""
def tr(p='work/tr/narr.txt'):
    T={};cur=None
    for l in open(p,encoding='utf-8').read().split('\n'):
        if l.startswith('@'): cur=int(l[1:],16);T[cur]=[]
        elif cur is not None: T[cur].append(l)
    for k in T:
        while T[k] and T[k][-1]=='': T[k].pop()
    return T
def src(d,a):
    p=a
    while d[p]!=0x21: p+=2 if d[p]>=0x81 else 1
    return d[a:p].decode('cp932')
def w(s): return sum(8 if c==' ' else 16 for c in s)
def blen(s): return sum(1 if c==' ' else 2 for c in s)
if __name__=='__main__':
    d=open('work/f/PRG/PARALLEL.BIN','rb').read();T=tr()
    for a in sorted(T):
        o=src(d,a);jl=o.split('\n');n=len(o.encode('cp932'))
        kl=T[a];tail=len(jl[-2])+1 if '%' in jl[-2] else 0
        head=0
        k=sum(blen(x)+1 for x in kl)+tail
        bad=[x for x in kl if w(x)>256]
        jn=len(jl)-2
        if bad or k>n or jn!=len(kl): print(hex(a),'줄',jn,len(kl),'바이트',n,k,[(w(x),x) for x in bad])
