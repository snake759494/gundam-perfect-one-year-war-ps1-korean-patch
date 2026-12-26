"""kvoice.py : work/tr/v*.txt (번호 글/글/…) + 받아쓰기 시각 → {'0101.00':[(초,초,[줄])]}
 직접 실행하면 점검: 빠진 번호·넘치는 폭·너무 빠른 자막"""
import sys,glob,re;sys.path.insert(0,'tools')
from tl import D
import vsub
MW=250
def text():
    T={}
    for f in sorted(glob.glob('work/tr/v*.txt')):
        for l in open(f,encoding='utf-8'):
            l=l.rstrip('\n')
            if not l.strip() or l[0]=='#': continue
            k,s=l[:7],l[8:].strip()
            assert re.match(r'\d{4}\.\d\d$',k),(f,l)
            if k in T and T[k]!=s: print('중복',k)
            T[k]=s
    return T
def wrap(s):
    if vsub.width(s)<=MW: return [s]
    w=s.split(' ');best=None
    for i in range(1,len(w)):
        a,b=' '.join(w[:i]),' '.join(w[i:]);x,y=vsub.width(a),vsub.width(b)
        if max(x,y)<=MW and (best is None or abs(x-y)<best[0]): best=(abs(x-y),[a,b])
    return best and best[1]
def cues(s,rec):
    P=[p.strip() for p in s.split('/') if p.strip()];d=rec['d'];W=[w for w in rec['w'] if w[2].strip()]
    Q=[]                                  # 긴 조각이 연달아 있으면 그대로, 짧은 두 조각이 한 화면에 들어가면 묶는다
    for p in P:
        if Q and len(Q[-1])==1 and len(wrap(p) or [0,0])==1 and Q[-1][0][-1:] not in '.!?…': Q[-1].append(p)
        else: Q.append([p])
    # 원문 시각축: 글자 누적 비율 → 시각
    ax=[(0,0.)];n=0
    if W:
        t0=max(0,min(W[0][0],d*.5));ax=[(0,t0)]
        for a,b,w in W: n+=len(re.sub(r'[\s、。!?！？…ッー]','',w)) or .3;ax.append((n,min(b,d)))
    else: t0=0;n=1;ax=[(0,0),(1,d)]
    end=[x for (x,_),w in zip(ax[1:],W) if w[2].strip()[-1:] in '。!?！？、']
    def at(f,snap=1):
        x=f*n
        c=snap and [e for e in end if abs(e-x)<.16*n]
        if c: x=min(c,key=lambda e:abs(e-x))
        for (p,s),(q,t) in zip(ax,ax[1:]):
            if x<=q: return s+(t-s)*(x-p)/max(q-p,1e-6)
        return ax[-1][1]
    L=[sum(len(re.sub(r'[ .,!?]','',p)) for p in q)+1 for q in Q];S=sum(L);o=[];c=0;t=max(0,t0-.05)
    te=max(ax[-1][1]+.35,min(d,t+S*.09))
    for i,(q,l) in enumerate(zip(Q,L)):
        c+=l;e=te if i==len(Q)-1 else at(c/S)
        if i<len(Q)-1:
            m=l*.085
            if e-t<m: e=max(at(c/S,0),t+min(m,(te-t)*l/(S-c+l)))
            r=S-c                                    # 뒤 자막들이 쓸 시간을 남긴다
            if te-e<r*.085: e=min(e,max(t+(te-t)*l/(l+r),te-r*.085))
        e=max(e,t+(1.1 if i==len(Q)-1 else .5));ls=q if len(q)==2 else wrap(q[0])
        if ls is None: raise SystemExit('폭 초과 '+q[0])
        o.append((round(t,2),round(e,2),ls));t=e
    return o
def load():
    T=text();return {k:cues(s,D[k]) for k,s in T.items() if s and k in D}
if __name__=='__main__':
    T=text();R=load();miss=[k for k in sorted(D) if k not in T]
    print('번역',len(T),'받아쓰기',len(D),'빠진 것',len(miss));a=sys.argv[1:] 
    print([(k,''.join(w[2] for w in D[k]['w'])) for k in miss if D[k]['w']][:int(a[0]) if a else 20])
    for k,v in R.items():
        for x,y,ls in v:
            r=sum(map(len,ls))/(y-x)
            if r>17: print('빠름',k,'%.1f'%r,x,y,ls)
