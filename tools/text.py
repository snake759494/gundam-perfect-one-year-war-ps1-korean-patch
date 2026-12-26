"""text.py : 메뉴·이름·내레이션 글자 삽입
 build(F) : F={경로:bytes} 를 고쳐서 돌려줌. KR(코드표)·kfont(글꼴)도 만든다."""
import sys,struct,glob,os
sys.path[:0]=['tools','work/tr']
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from gl import E,ch as gch,S8
from timfind import find
import names,narr
from vsub import asm
B=0x8007e7c4;X0=0x8000f800
rd=lambda p:open('work/f/'+p,'rb').read()
_f={}
def ft(n,s): return _f.setdefault((n,s),ImageFont.truetype('tools/'+n,s))
def gly(c,n,s,w,h,dx,dy):
    im=Image.new('L',(w,h),0);ImageDraw.Draw(im).text((dx,dy),c,font=ft(n,s),fill=255);return np.array(im)>127
g12=lambda c:gly(c,'Galmuri11-Condensed.ttf',12,8,12,0,-1)
g8=lambda c:gly(c,'Galmuri7.ttf',8,8,8,0,-1 if 0 else 0)
g16=lambda c:gly(c,'Galmuri14.ttf',15,16,15,0,-1)
# ---------- Krom 한글
KR={}
def code(c):
    if c not in KR:
        i=len(KR)
        while (i%188)+0x40==0x97 : KR['\0%d'%i]=i;i+=1     # 0x97 은 게임이 끝 표시로 본다
        KR[c]=i
    i=KR[c];return bytes([0x89+i//188,0x40+i%188])
def kr(s,sp=b' '): return b''.join(sp if c==' ' else code(c) for c in s)
def kfont():
    o=bytearray(30*(max(KR.values())+1))
    for c,i in KR.items():
        if c[0]=='\0': continue
        a=np.packbits(g16(c),axis=1);o[i*30:i*30+30]=a.tobytes()
    return bytes(o)
# ---------- 글자표
han=lambda L:[c for c in dict.fromkeys(''.join(L)) if '가'<=c<='힣']
KEEP=set('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789Ⅱ・！？−－%')
def layout():
    """id 배정 → ID8{글자:id}, ID12, T{id:(tpage,w,h,u,v,cx,cy)}, 그림 G[(시트,u,v)]=(글자,크기)"""
    w8=names.UNIT8+list(names.WEAPON.values())
    b8=han(w8);p8=[c for c in han(names.PERSON) if c not in b8]
    s12=names.STAGE+names.CONDA+names.CONDB+names.CONDC+names.ROLE+names.UNIT
    k12=han(s12)+[c for c in '「」.,' if any(c in x for x in s12)]
    use=set(''.join(w8+names.PERSON))
    kana=list(range(68,148));let=[i for i in [*range(192,198)]+[148+ord(c)-65 for c in 'QVWKUIORTDEPN'] if i>191 or S8[i] not in use]   # X·Y·Z 는 좌표 창이 쓴다
    more=list(range(212,256))
    pool=kana+more+let
    ID8={};T={};G={}
    for i in list(range(148,174)):
        if S8[i] in use: ID8[S8[i]]=i
    for k in range(10): ID8['0123456789'[k]]=56+k
    # 시트 B(768) 칸: 12줄 단위 0~143, 8줄 단위 144~183
    keepcell={(e[3],e[4]) for i,e in enumerate(E) if e[0]==12 and gch(i) in KEEP}
    c12=[(u*8,v*12) for v in range(12) for u in range(32) if (u*8,v*12) not in keepcell]
    c8=[(u*8,144+v*8) for v in range(5) for u in range(32)]
    # 남겨야 할 칸이 8줄 구역에 있으면 위로 옮긴다
    mv=[(u,v) for u,v in keepcell if v>=144];MV={}
    def b(i,w,h,sheet,u,v,cl): T[i]=(sheet,w,h,u,v,192,cl)
    for i,e in enumerate(E):
        if e[0]==12 and gch(i) in KEEP and i>=212 and e[4]>=144:
            k=(e[3],e[4])
            if k not in MV: MV[k]=c12.pop()
            b(i,8,12,12,*MV[k],485)
    sp=pool.pop(0);ID8[' ']=sp;c=(E[sp][3],E[sp][4]);T[sp]=E[sp];G[(11,)+c]=(' ',8)
    for c in b8+p8:
        if c in b8: i=pool.pop(0)
        else: i=None
        if i is not None and i<148: T[i]=E[i];G[(11,E[i][3],E[i][4])]=(c,8);ID8[c]=i
        else:
            u,v=c8.pop(0);G[(12,u,v)]=(c,8);ID8[c]=(i,u,v)
    free=[i for i in range(256,680) if not(gch(i) in KEEP) ]
    for c,x in list(ID8.items()):
        if isinstance(x,tuple):
            i=x[0] if x[0] is not None else free.pop(0)
            ID8[c]=i;b(i,8,8,12,x[1],x[2],493)
    ID12={}
    for i in range(200,680):
        if gch(i) in KEEP: ID12.setdefault(gch(i),i)
    ID12['!']=ID12['！'];ID12[' ']=free.pop(0);u,v=c12.pop(0);b(ID12[' '],8,12,12,u,v,485);G[(12,u,v)]=(' ',12)
    for c in k12:
        i=free.pop(0);u,v=c12.pop(0);ID12[c]=i;b(i,8,12,12,u,v,485);G[(12,u,v)]=(c,12)
    T[35]=(11,20)+tuple(E[35][2:]);T[37]=(11,20)+tuple(E[37][2:]);T[40]=(11,24)+tuple(E[40][2:])   # 열기·닫기 칸 폭
    return ID8,ID12,T,G,MV
ID8,ID12,T,G,MV=layout()
e12=lambda s,n:struct.pack('<%dH'%n,*([ID12[c] for c in s]+[0]*(n-len(s))))
p8=lambda s,n:struct.pack('<%dH'%n,*([ID8[c] for c in s]+[0]*(n-len(s))))
def b8(s,n):
    x=bytes(ID8[c] for c in s);assert len(x)<n,s;return x.ljust(n,b'\0')
# ---------- 시트 그림
def sheets(F):
    a=rd('DATA/FONT.BIN');R=find(a)
    pix=lambda d,r:(r[0]+r[7]-r[4]*r[5]*2,r[4]*2,r[5])
    def arr(d,r):
        o,w,h=pix(d,r);b=np.frombuffer(d[o:o+w*h],'u1').reshape(h,w);return np.stack([b&15,b>>4],-1).reshape(h,w*2)
    k1=arr(a,R[1])[232:256];k2=arr(a,R[2]);n=0
    def new1(x):
        x=x.copy();ink=x[232:256].max()
        for (s,u,v),(c,z) in G.items():
            if s==11: x[v:v+8,u:u+8]=np.where(g8(c),ink,0)
        return x
    def new2(x):
        y=np.zeros_like(x);ink=x[:144].max()
        for i,e in enumerate(E):
            if e[0]==12 and gch(i) in KEEP and e[4]<144: y[e[4]:e[4]+12,e[3]:e[3]+8]=x[e[4]:e[4]+12,e[3]:e[3]+8]
        for (u,v),(p,q) in MV.items(): y[q:q+12,p:p+8]=x[v:v+12,u:u+8]
        for (s,u,v),(c,z) in G.items():
            if s==12: y[v:v+z,u:u+8]=np.where(g8(c) if z==8 else g12(c),ink,0)
        return y
    P=[l.split(' ') for l in open('work/tims.txt',encoding='utf-8') if l.split(' ')[2]=='0']
    done=[]
    for p in dict.fromkeys(x[0] for x in P):
        d=None
        for r in find(F.get(p) or rd(p)):
            if r[1]!=0 or r[4]!=64: continue
            d=d or bytearray(F.get(p) or rd(p))
            if r[5]==256 and (arr(d,r)[232:256]==k1).all(): z=new1(arr(d,r))
            elif r[5]==184 and (arr(d,r)==k2).mean()>.97: z=new2(arr(d,r))
            else: continue
            o,w,h=pix(d,r);d[o:o+w*h]=(z[:,::2]|z[:,1::2]<<4).astype('u1').tobytes();done.append((p,r[5]))
            F[p]=bytes(d)
    return done
# ---------- 문자열
def put(d,o,b): d[o:o+len(b)]=b
def patch(d,a,s,base=B,n=None):
    c=asm(s,a);assert n is None or len(c)<=n,(hex(a),len(c),n)
    if n: c=c.ljust(n,b'\0')
    put(d,a-base,c)
def sub2d(d):
    add90(d,(0x8008bc8c,0x90,0),(0x8008c2f0,0xae,0x42))   # 0x90 더하기(8x8→8x12 가나) 를 숫자에만
    for i,s in enumerate(names.STAGE): put(d,0x4d59c+30*i,e12(s,15))
    put(d,0x4dec0,e12(names.CONDA[0],12))
    A=[0x4ded8,0x4def6,0x4df14,0x4df32,0x4df50,0x4df70]
    for i,s in enumerate(names.CONDB): put(d,A[i],e12(s,(A[i+1]-A[i])//2))
    for i,s in enumerate(names.CONDC): put(d,0x4df70+36*i,e12(s,18))
    for i,s in enumerate(names.PERSON): put(d,0x5808c+16*i,p8(s,8))
    for i,s in enumerate(names.UNIT): put(d,0x588ec+22*i,e12(s,11))
    for i,s in enumerate(names.ROLE): put(d,0x5b384+16*i,e12(s,8))
    weap(d,-0x228f8)
    fs=b'\x81\x40'
    for a,n,s in((0x1094,26,'팀을 선택하십시오'),(0x10b0,36,'능력을 볼 팀을 선택하십시오'),(0x10d4,28,'유닛을 선택하십시오'),(0x10f0,38,'성능을 볼 유닛을 선택하십시오'),(0x1118,24,'더 선택할 수 없음'),(0x26d8,24,'모함을 배속하십시오')):
        b=kr(s,fs)+b'.';assert len(b)<=n,s;put(d,a,b.ljust(n,b'\0'))
    o=0x8008aca8-B;assert struct.unpack_from('<I',d,o)[0]==0x0c000000|(0x21574>>2)
    struct.pack_into('<I',d,o,0x0c000000|(0x1b660>>2))
def weap(d,D):
    r=lambda a:''.join(S8.get(x,'?') for x in d[a:d.index(0,a)])
    for a in list(range(0x72ea6,0x743d1,42))+list(range(0x7440e,0x7440e+18*145,18)):
        s=r(a+D)
        if s: put(d,a+D,b8(names.WEAPON[s],10))
    for i,s in enumerate(names.UNIT8):
        a=0x74e64+162*i+D;j=d.index(0,a);n=max(j-a+1,len(s)+1)
        assert all(x==0 for x in d[j:a+n]),(i,s);put(d,a,b8(s,n))
def add90(d,*L):
    for a,o,n in L:
        assert struct.unpack_from('<H',d,a-B)[0]==o;struct.pack_into('<H',d,a-B,n)
def prg2d(d):
    add90(d,(0x800a2f8c,0x90,0))
    patch(d,0x800a2f9c,'nop\nsra $a3,$s0,0x10',n=8);patch(d,0x800a2fa8,'addiu $a3,$a3,2',n=4)   # 이름을 2픽셀 내림
    D=0x228f8
    for i,s in enumerate(names.PERSON): put(d,0x5808c+D+16*i,p8(s,8))
    for i,s in enumerate(names.UNIT): put(d,0x7b238+22*i,e12(s,11))
    weap(d,0)
    S=open('work/tr/sys.txt',encoding='utf-8').read().rstrip('\n').split('\n');assert len(S)==88
    norm=str.maketrans('０１２３４５６７８９？','0123456789?')
    for i,s in enumerate(S):
        b=kr(s.translate(norm))+b'\0';assert len(b)<=31,s;put(d,0x6dc8c+31*i,b.ljust(31,b'\0'))
    for m in range(1,56):
        w,n,f=struct.unpack_from('<3H',d,0x6e734+6*m)
        w=max(sum(8 if c==' ' else 16 for c in s) for s in S[f:f+n]);assert w<=224,(w,S[f:f+n])
        struct.pack_into('<H',d,0x6e734+6*m,(w+15)//16)
    patch(d,0x80087a68,'''move $s2,$a3
1: lbu $v0,0($s0)
addiu $v1,$zero,32
beqz $v0,3f
nop
beq $v0,$v1,2f
addiu $v1,$zero,2
move $a0,$s0
addiu $a1,$sp,16
move $a2,$s2
jal 0x80087b24
move $a3,$s3
move $a1,$v0
lui $at,0x8012
sw $a1,0x5d38($at)
jal 0x80023b88
addiu $a0,$sp,0x90
jal 0x800238c4
move $a0,$zero
addiu $s0,$s0,1
addiu $v1,$zero,4
2: lhu $v0,0x90($sp)
addiu $s0,$s0,1
addu $v0,$v0,$v1
b 1b
sh $v0,0x90($sp)
3: nop''',n=0x80087b04-0x80087a68)
def parallel(d):
    q=bytes(d)
    for a,L in narr.tr().items():
        o=narr.src(q,a);n=len(o.encode('cp932'));t=o.split('\n')[-2]
        b=b'\n'+b'\n'.join(kr(x.translate(str.maketrans('０１２３４５６７８９','0123456789'))) for x in L+[] )+b'\n'+t.encode()+b'\n!'
        assert len(b)<=n+1,hex(a)
        if a==0x1ad8: assert q[a-7:a]==b'//char\t';a-=7;n+=7      # 원본에 남은 소스 찌꺼기 지움
        put(d,a,b.ljust(n+1,b'\0'))
    for a,s,n in((0x7d0c,b'-----'+kr('지')+b'---'+kr('구')+b'-----!',19),(0x7d2a,b'-----'+kr('우')+b'---'+kr('주')+b'-----!',19),(0x7d48,kr('선택하십시오')+b'-'*9+b'!',25)): put(d,a,s.ljust(n,b'\0'))
    for i,s in enumerate(('동아시아방면','동남아시아방면','인도방면','오스트레일리아방면','아바오아쿠','그라나다')): put(d,0x7ff0+20*i,(kr(s)+b'!').ljust(20,b'\0'))
    patch(d,0x80081170,'lui $v1,0x8009\nlhu $v0,-0x79dc($v1)\naddiu $v1,$v1,-0x79dc\naddiu $v0,$v0,-2\nj 0x8008125c\naddiu $s2,$s2,1',n=24)
    struct.pack_into('<H',d,0x80080e18-B,2)
def slps(d):
    for i,e in T.items(): struct.pack_into('<HHHBBHH',d,0x367d8+12*i,*e)
def prg3d(d):
    patch(d,0x8009ea90,'''nop
sll $v0,$v1,1
addu $v0,$v0,$v1
sll $v0,$v0,2
lui $at,0x8004
ori $at,$at,0x5fd8
addu $v1,$at,$v0
lbu $a0,0($v1)
lbu $v0,6($v1)
lbu $v1,7($v1)
andi $a0,$a0,15
sll $a0,$a0,6
srl $v0,$v0,2
addu $v0,$v0,$a0
j 0x8009eb20
addiu $v0,$v0,-0x2c0''',n=0x8009eb20-0x8009ea90)
    struct.pack_into('<H',d,0x8009eb2c-B,2)
def wide(s):
    """세이브 화면용: 2바이트 글자를 뒤집어 담는다"""
    o=b''
    for c in s:
        c={' ':'　','!':'！','.':'．',',':'，','?':'？'}.get(c,c)
        b=code(c) if '가'<=c<='힣' else c.encode('cp932');assert len(b)==2,c;o+=b[::-1]
    return o
def unw(d,a):
    e=a
    while d[e:e+2] not in(b'\xff\xff',b'\0\0'): e+=2
    return b''.join(bytes(d[k:k+2][::-1]) for k in range(a,e,2)).decode('cp932')
def inputs(d):
    """이름 입력 문자표: 한글1(86칸)·한글2(86칸)·기타(초성×모음 46묶음, 한 줄 10자)"""
    from collections import Counter
    P1=''.join(chr(0xac00+588*c+28*v) for c in(0,2,3,5,6,7,9,11,12,14,15,16,17,18) for v in(0,4,8,13,20))+'까꺼꼬꾸끼야여요유으와워외위의ー'
    P2='건담연방온김박최정강조윤장임한오서신권황안송류홍전은영준민현진성경희재승원태훈석상철동욱용세브데저제대군인함격투작탄병일월화금토첫번째중간시끝승패별달해공각왕용검빛꿈ー'
    P2=''.join(dict.fromkeys(P2));P2=(P2+''.join(c for c in '남북새봄산강물불꽃길벗님씨맘몸' if c not in P2)).replace('ー','')[:85]+'ー'
    assert len(P1)==len(P2)==86,(len(P1),len(P2))
    put(d,0x15e40,wide(P1+P2))
    cnt=Counter(c for f in glob.glob('work/tr/v*.txt') for c in open(f,encoding='utf-8').read() if '가'<=c<='힣')
    for c,_ in cnt.most_common():
        if len(KR)>=735: break
        code(c)
    H=sorted(c for c in KR if '가'<=c<='힣');G=[[] for _ in range(46)]
    I=[0,0,1,2,2,3,4,5,5,6,6,7,8,8,9,9,9,9,9];M=[0,0,0,0,1,1,1,1,2,2,2,2,2,3,3,3,3,3,4,4,4]
    for c in H:
        k=ord(c)-0xac00;i=I[k//588];G[45 if i==9 else i*5+M[k%588//28]].append(c)
    o=b'';ln=0;ix=[]
    for g in G:
        ix.append(ln);R=[g[i:i+10] for i in range(0,max(1,len(g)),10)];ln+=len(R)
        for j,r in enumerate(R): o+=wide(''.join(r).ljust(10))+(b'\0\0' if j==len(R)-1 else b'\x0a\0')
    assert ln<=320 and d[0x160d0+8:0x160d0+12]!=b'',ln
    T0,L0=d.find(struct.pack('<4H',0,5,11,14),0x16000),d.find('亜唖'.encode('cp932')[1::-1])
    assert T0>0 and L0>0 and struct.unpack_from('<H',d,T0+92)[0]==320
    struct.pack_into('<47H',d,T0,*ix,ln);put(d,L0,o)
    struct.pack_into('<H',d,0x1798,int.from_bytes(code('차'),'big'))
    for k in range(ln,320): put(d,L0+22*k,wide(' '*10)+b'\0\0')
    return ln
def save(F,d):
    import save as sv
    n=len(rd('SAVE/SAVEFONT.BIN'));t=b'';b=b'';o=2*len(sv.F)
    j=rd('SAVE/SAVEFONT.BIN')
    for i,x in enumerate(sv.F):       # 화면 글자판의 칸이 원문 길이로 정해져 있음
        a=struct.unpack_from('<H',j,2*i)[0];z=a
        while j[z:z+2]!=b'\0\0': z+=2
        assert len(x)<=(z-a)//2,('세이브 문구 넘침',x)
    for x in sv.F: t+=struct.pack('<H',o+len(b));b+=wide(x)+b'\0\0'
    assert len(t+b)<=n;F['SAVE/SAVEFONT.BIN']=(t+b).ljust(n,b'\0')
    for k in range(78):
        a=0x17ea8+0x22*k
        try: s=unw(d,a).strip('　')
        except UnicodeDecodeError: continue
        if '：' in s:
            v=s[:s.index('：')+1]+names.STAGE[k]
            if len(v)>16: v=v.replace(' ','')
            assert len(v)<=16,v;put(d,a,wide(v).ljust(0x22,b'\xff'))
    inputs(d)
    a=0x17c20;hit=0;q=bytes(d)
    for j,v in sv.N.items():
        w=b''.join(j.encode('cp932')[i:i+2][::-1] for i in range(0,2*len(j),2));p=q.find(w,0x17c00,0x17ea8);assert p>0,j
        while p>0:
            z=p
            while q[z-2:z]==b'\x40\x81': z-=2
            L=(p-z)//2;m=max(0,L+(len(j)-len(v))//2);assert m+len(v)<=L+len(j),(v,L)
            put(d,z,wide('　'*m+v).ljust(p-z+len(w),b'\xff'));hit+=1;p=q.find(w,p+2,0x17ea8)
    return hit
def build(F):
    g=lambda p:bytearray(F.get(p) or rd(p))
    for p,f in(('PRG/SUB2D.BIN',sub2d),('PRG/PRG2D.BIN',prg2d),('PRG/PARALLEL.BIN',parallel),('PRG/PRG3D.BIN',prg3d),('SLPS_009.20',slps)):
        d=g(p);n=len(d);f(d);assert len(d)==n,p;F[p]=bytes(d)
    d=g('PRG/OPERATE.BIN')
    for i in range(30): put(d,0x2314+30*i,e12(names.STAGE[i],15))
    F['PRG/OPERATE.BIN']=bytes(d)
    d=g('PRG/SAVE.BIN');put(d,0x58,(kr('데이터가 없습니다',b'\x81\x40')+b'\x81\x40'*16)[:32]);print('부대명',save(F,d));F['PRG/SAVE.BIN']=bytes(d)
    print('시트',sheets(F));return F
if __name__=='__main__':
    F=build({});print('Krom',len(KR),max(KR.values())+1,'8x8',len(ID8),'8x12',len(ID12),'표',len(T))
    a=F['DATA/FONT.BIN'];R=find(a)
    from sheet import dec
    im=[Image.fromarray(dec(a,R[k],0)) for k in(1,2)]
    S=Image.new('RGB',(512,256));S.paste(im[0],(0,0));S.paste(im[1],(256,0));S.resize((1536,768),0).save('work/im/text.png')
