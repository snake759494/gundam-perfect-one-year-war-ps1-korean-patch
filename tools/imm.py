# 코드에 박힌 글자(sb/sh/sw 상수 저장)를 모아 문자열로 보여 준다
import struct,sys
def scan(m,B,lo=0,hi=1<<30):
    d=open('work/f/'+m,'rb').read();W=struct.unpack('<%dI'%(len(d)//4),d[:len(d)//4*4]);out=[]
    K={0:0};M={};T={}
    def flush():
        nonlocal M,T
        by={}
        for (b,o),v in M.items(): by.setdefault(b,{})[o]=v
        for b,D in by.items():
            ks=sorted(D);run=[]
            for k in ks+[1<<30]:
                if run and k-run[-1]>1+GAP:
                    s=bytes(D.get(x,0x3f) for x in range(run[0],run[-1]+1))
                    if any(0x81<=c<=0x9f or 0xe0<=c<=0xee for c in s) and len(s)>=2: out.append((min(T[b,x] for x in run),b,run[0],s,[T.get((b,x)) for x in range(run[0],run[-1]+1)]))
                    run=[]
                run.append(k)
        M={};T={}
    for i,w in enumerate(W):
        a=B+4*i
        if not lo<=i*4<hi: continue
        op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;im=w&0xffff;si=im-((im>>15)<<16)
        if op in(9,13): K[rt]=(K[rs]+si if op==9 else K[rs]|im)&0xffffffff if rs in K else None
        elif op==15: K[rt]=im<<16
        elif op in(0x28,0x29,0x2b):
            n={0x28:1,0x29:2,0x2b:4}[op];v=K.get(rt)
            if v is not None:
                for q in range(n): M[rs,si+q]=(v>>(8*q))&255;T[rs,si+q]=a
        elif op==0 and (w&63) in(0x21,0x25) and rt==0:
            K[(w>>11)&31]=K.get(rs)
        elif op==0 and (w&63)==8: flush();K={0:0}
        elif op==0: K[(w>>11)&31]=None if (w>>11)&31 else 0
        elif 0x20<=op<=0x25: K[rt]=None
        elif op in(3,): 
            for r in range(1,16): K[r]=None
        for r in list(K):
            if K[r] is None: del K[r]
        K[0]=0
    flush();return out
GAP=2
MS=(('SLPS_002.34',0x8000f800),('BIN/HEX.BIN',0x8015327c),('BIN/CASTLE.BIN',0x8015327c),('BIN/TOWN.BIN',0x8015327c),('BIN/ETC.BIN',0x8015327c))
# 한 바이트씩 적는 문구의 번역: (모듈, sp 오프셋, 첫 저장 주소): (칸 간격, 문구들)
TR={('HEX',0x60,0x80156198):(6,['횡 진','학 익','어 린','방 원','봉 시','안 행','장 사','비 조','운 룡']),
('HEX',0x18,0x801575a0):(9,['통상공격','십면매복','딱따구리','쓰리노부세','삼단총진',' 차　현 ']),
('HEX',0x70,0x80157eec):(7,['고　무','복　병','허　병','허　보','화　계','개　문','도　발','낙　석','발묶기','수　선','이가닌자','풍　마']),
('HEX',0x28,0x80159e5c):(7,['부　대','전　황']),
('HEX',0x30,0x8015a92c):(9,['공격목표','　대기　','　퇴각　']),
('HEX',0x38,0x80165388):(7,['총대장','일번대','이번대','삼번대','사번대']),
('HEX',0x20,0x801681dc):(7,['　대　']),
('HEX',0x28,0x801681dc):(9,['총병사수']),
('HEX',0x38,0x80168218):(9,['사기평균']),
('HEX',0x48,0x80168298):(9,[' 훈련도 ']),
('HEX',0x58,0x801682d8):(9,['남은군량']),
('CASTLE',0x10,0x80167568):(5,['지방'])}
def apply(D):
    """D: 오버레이 bytearray. 저장 명령을 지우고 복사 루틴 호출을 넣는다 → [(호출 뒤 주소, 자료, sp 오프셋)]"""
    import hg
    out=[]
    for mod in('HEX','CASTLE'):
        d=D[mod];B=0x8015327c;R=scan('BIN/%s.BIN'%mod,B);todo={k:v for k,v in TR.items() if k[0]==mod};G=lambda a:struct.unpack_from('<I',d,a-B)[0]
        for a,b,o,s,t in R:
            for (m,off,at),(st,L) in list(todo.items()):
                if b!=29 or a!=at or not o<=off<o+len(s): continue
                n=st*len(L);k=off-o;z=b''
                for x in L: q=hg.fit(x,st-1);z+=q+bytes(st-len(q))
                assert n>=len(s)-k-1 or s[k+n-1]==0;T=[x for x in t[k:k+n] if x];assert len(T)>=n-1,(m,hex(at),len(T),n);assert all(G(x)>>26==0x28 for x in T),(m,hex(at))
                br=lambda w:w>>26 in(1,2,3,4,5,6,7) or (w>>26==0 and w&63 in(8,9))
                T=sorted(set(T));ok=[x for x in T if not br(G(x-4)) and not br(G(x+4))]
                f=a;                                  # 함수 머리까지 거슬러 ra 저장 위치 확인
                while G(f)&0xffff8000!=0x27bd8000: f-=4
                ra=[x for x in range(f,max(T)+0x40,4) if G(x)&0xffff0000==0xafbf0000];c=max(x for x in ok);assert ra and ra[0]<c,(hex(a),[hex(x) for x in ra],hex(c))
                assert not any(br(G(x)) for x in range(min(T),c,4)),(m,hex(at),'갈림길');assert all(br(G(max(T)-4)) or not br(G(x)) for x in range(c,max(T)-4,4))
                for x in T: struct.pack_into('<I',d,x-B,0)
                out.append((mod,c,z,off));del todo[m,off,at]
        assert not todo,todo
    return out
if __name__=='__main__':
    for m,B in MS:
        for a,b,o,s,t in sorted(scan(m,B)):
            print(m[:8],hex(a),'r%d+%x'%(b,o),s.hex(),s.decode('cp932','replace').replace('\n','/'))
