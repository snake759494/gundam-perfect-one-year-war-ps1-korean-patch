"""hg.py : 한글 부호화 · 합성 셀 · 글꼴 자료 만들기
코드: 0x88~0x8d 음절(쪽당 188자), 0x8e~0x9e·0xe0~0xfc 합성 셀, 0x9f40~ 조사 토큰, 0x81~0x87 본체 기호"""
import re,struct,glob,collections
import numpy as np
from PIL import Image,ImageDraw,ImageFont
TOK='은이을과으여아'
SYM={'·':'・','ー':'ー','~':'～','—':'―','∅':''}
FN={14:('Galmuri14',15),11:('Galmuri11',12),9:('Galmuri9',10),7:('Galmuri7',8)}
_f={}
def ink(ch,k):
    if k not in _f: _f[k]=ImageFont.truetype('tools/%s.ttf'%FN[k][0],FN[k][1])
    im=Image.new('L',(16,20),0);ImageDraw.Draw(im).text((0,0),ch,font=_f[k],fill=255);a=np.array(im)>127
    return a[1:1+k+(k==14)*0,(1 if k==14 else 0):(15 if k==14 else k)] if k!=14 else a[1:15,1:15]
def rd(p): return dict((int(x.split('|',1)[0]),x.rstrip('\n').split('|',1)[1]) for x in open(p,encoding='utf8') if '|' in x)
MSG=[dict(sum((list(rd(f).items()) for f in sorted(glob.glob('work/tr/out/m%d*.txt'%k))),[])) for k in range(1,6)]
MSG=[[m[i] for i in range(len(m))] for m in MSG]
UI={};_src=[x.split('|',1) for x in open('work/jp/ui.txt',encoding='utf8').read().split('\n')]
for i,t in {**rd('work/tr/ui1.txt'),**rd('work/tr/ui2.txt')}.items(): UI[_src[i][1]]=t
NM={f:dict(x.split('=') for x in open('work/tr/%s.txt'%f,encoding='utf8').read().split()) for f in('fam','giv','place')}
EXTRA=''.join(x.strip() for x in open('work/tr/input.txt',encoding='utf8')) if glob.glob('work/tr/input.txt') else ''
EXTRA+=open('work/tr/bsname.txt',encoding='utf8').read()+open('work/tr/item2.txt',encoding='utf8').read()+open('work/tr/fix.txt',encoding='utf8').read()
import imm;EXTRA+=''.join(x for v in imm.TR.values() for x in v[1])
cnt=collections.Counter()
for m in MSG:
    for s in m: cnt.update(c for c in s if '가'<=c<='힣')
al=set(cnt)
for s in list(UI.values())+[v for d in NM.values() for v in d.values()]+[EXTRA,'은는이가을를과와으여아야']: al|=set(c for c in s if '가'<=c<='힣')
HAN=sorted(al);HI={c:i for i,c in enumerate(HAN)};assert len(HAN)<=6*188
hcode=lambda i:(0x88+i//188)<<8|(0x40+i%188)
def jong(c): j=(ord(c)-0xac00)%28;return 0 if j==0 else 2 if j==8 else 1
def units(s):
    """본문 → 단위(정수: 2바이트 코드 또는 ASCII)"""
    o=[];i=0
    while i<len(s):
        c=s[i]
        if c=='{' and s[i+2:i+3]=='}': o.append(0x9f40+TOK.index(s[i+1]));i+=3;continue
        m=re.match(r'\[([가-힣 ]+)\](\d)',s[i:]) if c=='[' else None
        if m: o+=compose(m[1],int(m[2]));i+=m.end();continue
        i+=1;c=SYM.get(c,c)
        if c in HI: o.append(hcode(HI[c]))
        elif c=='\n' or c=='\x1b' or ' '<=c<='~': o.append(ord(c))
        else:
            b=c.encode('cp932');assert len(b)==2 and b[0]<0x88,(c,s);o.append(b[0]<<8|b[1])
    return o
def flat(u): return b''.join(bytes([x]) if x<256 else struct.pack('>H',x) for x in u)
# ---- 합성 셀
SUB={11:{},9:{},7:{}};COMP={};CL=[];ncell=0
ADV={11:(12,5,11.5),9:(10,4,9.0),7:(8,3,6.6)}
def compose(t,cells,gap=0,short=False):
    """t 를 cells 칸(16픽셀씩) 안에 합성. 마지막 칸의 전진 폭은 실제 폭(+gap)"""
    global ncell
    K=(t,cells,gap,short)
    if K in COMP: return COMP[K]
    W=cells*16
    if short and len(t)*7-1<=44: W=44
    for k,(a,sp,mn) in ADV.items():
        if short and k==11: mn=11
        n=sum(c!=' ' for c in t);s=t.count(' ');T=n*a+s*sp-1
        if n*mn+s*sp-1<=W: break
    else: raise ValueError('너무 긺 %s %d칸'%(t,cells))
    f=1 if T<=W else (W+1)/(T+1) if not short else min(1,(W-k)/((n-1)*a)+1e-9)
    x=0;L=[]
    for c in t:
        if c==' ': x+=sp;continue
        assert c in HI,(t,c)
        g=SUB[k].setdefault(c,len(SUB[k]));px=int(x*f)
        if px>=128: raise ValueError('합성 폭 넘침 %s %d칸'%(t,cells))
        assert px+k<=W and g<512,(t,cells,px)
        L.append(g|px<<9);x+=a
    tot=int(x*f+.5)+gap
    if not short: tot=min(tot,W)   # 칸보다 넓으면 목록 끝 글자가 다음 줄로 밀린다
    if short and len(t)<=5: tot=min(tot,48)
    if short: cells=max(1,-(-(px+k)//16))
    elif tot<cells*16-16: cells=max(1,-(-(px+k)//16))
    last=tot-16*(cells-1);assert 0<last<64,(t,last)
    base=ncell;CL.append((base,k,jong(t[-1]),last,L));ncell+=cells
    def cc(i): p,q=divmod(i,188);return ((0x8e+p) if p<17 else (0xe0+p-17))<<8|(0x40+q)
    assert ncell<=46*188
    COMP[K]=[cc(base+i) for i in range(cells)];return COMP[K]
def name(t,gap=0): return flat(compose(t,3,gap,True)) if all(c in HI for c in t) else flat(units(t))[:6]
def fit(t,cap):
    """cap 바이트 안에 들어가는 부호열"""
    b=flat(units(t))
    if len(b)<=cap: return b
    if all(c in HI or c==' ' for c in t): return flat(compose(t,cap//2))
    m=re.match(r'^(.*?)([^가-힣 ][^가-힣]*)$',t)
    raise ValueError('넘침 %r %d>%d'%(t,len(b),cap))
# ---- 대사 1바이트 부호
def msgtab():
    c=collections.Counter()
    for m in MSG:
        for s in m: c.update(x for x in units(s.replace('/','\n')) if x>255)
    U=[x for x,_ in c.most_common()];assert len(U)<122+6*256
    return U
def encmsg(s,UX):
    o=bytearray()
    for x in units(s.replace('/','\n')):
        if x<256: o.append(x);continue
        i=UX[x]
        if i<122: o.append(0x80+i)
        else: o+=bytes([0xfa+(i-122)//256,(i-122)%256])
    return bytes(o)
def bits(a):
    return [sum(1<<(15-x) for x in range(a.shape[1]) if r[x]) for r in a]
def fonts():
    F={14:b''.join(struct.pack('<14H',*[v>>1 for v in bits(ink(c,14))]) for c in HAN)}
    for k in(11,9,7): F[k]=b''.join((struct.pack('<%dH'%k,*bits(ink(c,k))) if k>8 else bytes(v>>8 for v in bits(ink(c,k)))+b'\0') for c in SUB[k])
    return F
