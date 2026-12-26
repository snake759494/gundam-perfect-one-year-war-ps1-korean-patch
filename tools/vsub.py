"""vsub.py : 음성 자막 엔진 (커널 빈 메모리 0x8000C000~0x8000DEFF 상주, 자막 블록 버퍼 0x8000E800~0x8000FFFF)

- 실행 파일 뒤(0x80064000)에 설치 코드+엔진을 붙이고 시작 주소를 설치 코드로 바꾼다 → 엔진을 커널 빈 곳으로 복사하고 원래 시작점으로.
- 음성 재생(파일,채널) 호출을 가로채 그 STR 안의 빈 섹터에 넣어 둔 자막 블록(3섹터)을 재생 직전에 읽는다.
- GsDrawOt 뒤에 글자 스프라이트를 덧그린다. 글자 그림은 VRAM (64,486)-(127,510).
블록: u16 채널별 큐 위치[32], u16 글꼴 위치 / 큐: u16 시작,끝(1/60초),글 … 0xFFFF 끝 / 글: u8 줄수,{u8 바이트수,u8 폭,번호…}
      번호 <0xF0 한 바이트, 아니면 (0xF0+상위),하위. 0=공백(폭4). 글꼴: u8 폭 + 12비트×12줄(18바이트)
"""
import re,struct,keystone
from PIL import ImageFont,Image,ImageDraw
BASE=0x8000C000;TEX=0x8000D280;BUF=0x8000E800;NS=3
ks=keystone.Ks(keystone.KS_ARCH_MIPS,keystone.KS_MODE_MIPS32+keystone.KS_MODE_LITTLE_ENDIAN)
def asm(s,a):
    s=re.sub(r'#.*','',s);s=re.sub(r'(?m)^(\d+):',r'L\1:',s);s=re.sub(r'\b(\d+)[fb]\b(?=\s*(?:\n|$))',r'L\1',s)
    s=re.sub(r'(?m)^\s*\n','',s)
    try:c=bytes(ks.asm('.set noreorder\n.set noat\n'+s,a)[0])
    except Exception:
        for l in s.split('\n'):
            if re.search(r'L\d|bal |^ b |:',l): continue
            try: assert ks.asm(l,a)[0]
            except Exception as e: print('오류줄',l,e)
        raise
    assert b'\x09\xf8\x20\x03' not in c,'PIC 호출'
    W=struct.unpack('<%dI'%(len(c)//4),c)      # 적재 지연 검사
    for i in range(len(W)-1):
        if W[i]>>26 in(32,33,35,36,37):
            r=W[i]>>16&31;n=W[i+1];op=n>>26
            rd={n>>21&31}|({n>>16&31} if op in(0,4,5,40,41,43) else set())
            if op==0 and n&63 in(0,2,3): rd={n>>16&31}
            if op in(2,3,15): rd=set()
            if r and r in rd: raise SystemExit('적재 지연 위반 %x: %08x %08x'%(a+i*4,W[i],n))
    return c
HI=lambda a:(a+0x8000)>>16&0xffff
LO=lambda a:((a&0xffff)^0x8000)-0x8000
C={'VCNT':0x8004c3b8,'LEFT':0x80063c30,'BIDX':0x8007e61c,'BX':0x8007763c,'BY':0x800776d4,'ENV':0x800795c8}
CODE=r'''
# 들어오는 곳 표 (고정 위치)
 b h_play
 nop
 b h_loc
 nop
 b h_start
 nop
 b h_draw
 nop
v_want: .word 0xffffffff      # 32 읽을 블록 번호
v_have: .word 0xffffffff      # 36 메모리에 있는 블록
v_ch:   .word 0       # 40 채널
v_on:   .word 0       # 44 재생 중
v_t0:   .word 0       # 48 시작 시각
v_cue:  .word 0       # 52 그려 둔 글 위치
v_nl:   .word 0       # 56 줄 수
v_w:    .word 0       # 60 폭1 | 폭2<<16
rect:   .word 0x01e60040
        .word 0x00190040

# a0=2 a1=파일 a2=채널 a3=일시정지
h_play:
 addiu $sp,$sp,-32
 sw $ra,28($sp)
 sw $a3,24($sp)
 lui $t9,0x8000
 ori $t9,$t9,0xc000
 sw $zero,44($t9)
 sw $a2,40($t9)
 addiu $t0,$zero,-1
 sw $t0,32($t9)
 sltiu $t1,$a1,NFILE
 beqz $t1,1f
 sll $t1,$a1,1
 addu $t1,$t1,$t9
 lbu $t2,FTAB($t1)       # 첫 블록
 lbu $t3,FTAB+1($t1)     # 채널 묶음 자리수
 addiu $t4,$zero,0xff
 beq $t3,$t4,1f
 srlv $t4,$a2,$t3
 addu $t4,$t4,$t2
 sw $t4,32($t9)
1:
 lui $t0,0x8001
 ori $t0,$t0,0xb300
 jalr $t0
 nop
 lui $t9,0x8000
 ori $t9,$t9,0xc000
 lui $t0,%HV
 lw $t0,%LV($t0)
 lw $t1,24($sp)
 sw $t0,48($t9)
 bnez $t1,2f
 addiu $t0,$zero,1
 sw $t0,44($t9)
2:
 lw $ra,28($sp)
 nop
 jr $ra
 addiu $sp,$sp,32

# 재생 시작(준비해 둔 것): a0,a1,a2 그대로 CdControl
h_start:
 lui $t9,0x8000
 ori $t9,$t9,0xc000
 lui $t0,%HV
 lw $t0,%LV($t0)
 addiu $t1,$zero,1
 sw $t0,48($t9)
 sw $t1,44($t9)
 lui $t0,0x8001
 ori $t0,$t0,0xbb0c
 jr $t0
 nop

# a0=저장할 곳 a1=파일 CdlLOC : 원래 일(복사) + 자막 블록 읽기
h_loc:
 addiu $sp,$sp,-56
 sw $ra,52($sp)
 sw $s0,48($sp)
 sw $s1,44($sp)
 sw $a0,40($sp)
 sw $a1,36($sp)
 lui $s0,0x8000
 ori $s0,$s0,0xc000
 lw $t0,32($s0)
 lw $t1,36($s0)
 bltz $t0,9f
 nop
 beq $t0,$t1,9f
 addiu $t2,$zero,-1
 sw $t2,36($s0)
 sll $t0,$t0,1
 addu $t0,$t0,$s0
 lhu $s1,BTAB($t0)
 # 분:초:프레임(BCD) → 더하기 → 다시 BCD
 lbu $a0,0($a1)
 bal bcd2i
 nop
 addiu $t0,$zero,60
 mult $v0,$t0
 mflo $t3
 lw $a1,36($sp)
 nop
 lbu $a0,1($a1)
 bal bcd2i
 nop
 addu $t3,$t3,$v0
 addiu $t0,$zero,75
 mult $t3,$t0
 mflo $t3
 lw $a1,36($sp)
 nop
 lbu $a0,2($a1)
 bal bcd2i
 nop
 addu $t3,$t3,$v0
 addu $t3,$t3,$s1
 addiu $t0,$zero,75
 divu $zero,$t3,$t0
 mfhi $a0
 mflo $t3
 bal i2bcd
 nop
 sb $v0,18($sp)
 addiu $t0,$zero,60
 divu $zero,$t3,$t0
 mfhi $a0
 mflo $t3
 bal i2bcd
 nop
 sb $v0,17($sp)
 move $a0,$t3
 bal i2bcd
 nop
 sb $v0,16($sp)
 sb $zero,19($sp)
 addiu $s1,$zero,4          # 최대 4번 시도
3:
 addiu $a0,$zero,2
 addiu $a1,$sp,16
 move $a2,$zero
 lui $t0,0x8001
 ori $t0,$t0,0xbb0c
 jalr $t0
 nop
 addiu $a0,$zero,NSECT
 lui $a1,0x8001
 addiu $a1,$a1,-0x1800
 addiu $a2,$zero,0x80
 lui $t0,0x8001
 ori $t0,$t0,0xe55c
 jalr $t0
 nop
4:
 addiu $a0,$zero,1
 move $a1,$zero
 lui $t0,0x8001
 ori $t0,$t0,0xe664
 jalr $t0
 nop
 bgtz $v0,4b
 nop
 beqz $v0,5f
 nop
 addiu $s1,$s1,-1
 bnez $s1,3b
 nop
 b 9f
 nop
5:
 lw $t0,32($s0)
 nop
 sw $t0,36($s0)
 sw $zero,52($s0)
9:
 lw $a0,40($sp)
 lw $a1,36($sp)
 lw $ra,52($sp)
 lw $s0,48($sp)
 lw $s1,44($sp)
 lui $t0,0x8001
 ori $t0,$t0,0xb500
 jr $t0
 addiu $sp,$sp,56
bcd2i:
 srl $t0,$a0,4
 andi $v0,$a0,15
 sll $t1,$t0,3
 addu $v0,$v0,$t1
 sll $t1,$t0,1
 jr $ra
 addu $v0,$v0,$t1
i2bcd:
 addiu $t0,$zero,10
 divu $zero,$a0,$t0
 mflo $t1
 mfhi $v0
 sll $t1,$t1,4
 jr $ra
 or $v0,$v0,$t1

# a0 = OT
h_draw:
 addiu $sp,$sp,-32
 sw $ra,28($sp)
 sw $s0,24($sp)
 sw $s1,20($sp)
 lui $s0,0x8000
 ori $s0,$s0,0xc000
 lui $t0,0x8002
 ori $t0,$t0,0x3ec4
 jalr $t0
 nop
 lw $t0,44($s0)
 nop
 beqz $t0,99f
 lui $t0,%HL
 lh $t0,%LL($t0)
 lw $t1,32($s0)
 blez $t0,99f
 nop
 lw $t2,36($s0)
 bltz $t1,99f
 nop
 bne $t1,$t2,99f
 lui $t0,%HV
 lw $t0,%LV($t0)
 lw $t1,48($s0)
 lw $t2,40($s0)
 subu $t0,$t0,$t1          # 지난 시간
 sll $t2,$t2,1
 addu $t2,$t2,$s0
 lhu $t3,0x2800($t2)       # BUF-BASE
 addiu $t5,$zero,-1
 beqz $t3,99f
 andi $t5,$t5,0xffff
 addiu $t4,$s0,0x2800
 addu $t3,$t3,$t4
11:
 lhu $t1,0($t3)
 lhu $t2,2($t3)
 beq $t1,$t5,99f
 slt $t6,$t0,$t1
 bnez $t6,99f
 slt $t6,$t0,$t2
 bnez $t6,12f
 nop
 b 11b
 addiu $t3,$t3,6
12:
 lhu $s1,4($t3)
 lw $t1,52($s0)
 nop
 beq $t1,$s1,13f
 nop
 bal render
 nop
 sw $s1,52($s0)
13:
 bal build
 nop
 move $a0,$v0
 lui $t0,0x8002
 ori $t0,$t0,0x3ec4
 jalr $t0
 nop
99:
 lw $ra,28($sp)
 lw $s0,24($sp)
 lw $s1,20($sp)
 jr $ra
 addiu $sp,$sp,32

# s1 = 글 위치 → 텍스처에 그리고 올림
render:
 addiu $sp,$sp,-32
 sw $ra,28($sp)
 lui $t0,0x8000
 ori $t0,$t0,0xd280
 addiu $t1,$zero,768
20:
 sw $zero,0($t0)
 addiu $t1,$t1,-1
 bnez $t1,20b
 addiu $t0,$t0,4
 lui $t1,0x7fff
 sw $t1,0($t0)             # CLUT 0=투명 1=흰색
 addiu $t9,$s0,0x2800
 lhu $t8,64($t9)
 addu $a3,$t9,$s1          # 글
 addu $t8,$t8,$t9          # 글꼴
 lbu $t0,0($a3)
 addiu $a3,$a3,1
 sw $t0,56($s0)
 sw $zero,60($s0)
 lui $a0,0x8000
 ori $a0,$a0,0xd280        # 줄 시작
 move $a1,$zero            # 줄 번호
21:
 lw $t0,56($s0)
 lbu $a2,0($a3)
 beq $a1,$t0,29f
 sll $t1,$a1,1
 addu $t1,$t1,$s0
 lbu $t2,1($a3)
 addiu $a3,$a3,2
 sh $t2,60($t1)
 move $t7,$zero            # x
 addu $a2,$a2,$a3          # 줄 끝
22:
 beq $a3,$a2,28f
 nop
 lbu $t0,0($a3)
 addiu $a3,$a3,1
 beqz $t0,27f
 sltiu $t1,$t0,0xf0
 bnez $t1,23f
 andi $t0,$t0,15
 sll $t0,$t0,8
 lbu $t1,0($a3)
 addiu $a3,$a3,1
 b 24f
 or $t0,$t0,$t1
23:
 lbu $t0,-1($a3)
 nop
24:
 sll $t1,$t0,4
 addu $t1,$t1,$t0
 addu $t1,$t1,$t0
 addu $t1,$t1,$t0
 addu $t1,$t1,$t8          # 글자
 lbu $t9,0($t1)            # 폭
 addiu $t1,$t1,1
 move $t2,$a0              # 행 주소
 addiu $t3,$zero,6         # 두 행씩
25:
 lbu $t4,0($t1)
 lbu $t5,1($t1)
 lbu $t6,2($t1)
 sll $t4,$t4,4
 srl $v0,$t5,4
 or $t4,$t4,$v0            # 윗행 12비트
 andi $t5,$t5,15
 sll $t5,$t5,8
 or $t5,$t5,$t6            # 아랫행
 sll $t4,$t4,20
 sll $t5,$t5,20
 move $v0,$t7
26:
 srl $v1,$v0,1
 addu $v1,$v1,$t2
 andi $t0,$v0,1
 sll $t0,$t0,2
 srl $t6,$t4,31
 sllv $t6,$t6,$t0
 lbu $at,0($v1)
 sll $t4,$t4,1
 or $at,$at,$t6
 sb $at,0($v1)
 srl $t6,$t5,31
 sllv $t6,$t6,$t0
 lbu $at,128($v1)
 sll $t5,$t5,1
 or $at,$at,$t6
 sb $at,128($v1)
 or $t6,$t4,$t5
 bnez $t6,26b
 addiu $v0,$v0,1
 addiu $t1,$t1,3
 addiu $t3,$t3,-1
 bnez $t3,25b
 addiu $t2,$t2,256
 b 22b
 addu $t7,$t7,$t9
27:
 b 22b
 addiu $t7,$t7,4
28:
 addiu $a0,$a0,1536
 b 21b
 addiu $a1,$a1,1
29:
 addiu $a0,$s0,64
 lui $a1,0x8000
 ori $a1,$a1,0xd280
 lui $t0,0x8002
 ori $t0,$t0,0x3b88
 jalr $t0
 nop
 lw $ra,28($sp)
 nop
 jr $ra
 addiu $sp,$sp,32

# 그리기 목록 만들기 → v0
build:
 lui $t0,%HB
 lh $t0,%LB($t0)
 nop
 andi $t0,$t0,1
 sll $t1,$t0,8
 addu $t9,$t1,$s0
 addiu $t9,$t9,PRIM        # 이 버퍼 목록
 sll $t0,$t0,1
 lui $t1,%HX
 addu $t1,$t1,$t0
 lhu $t7,%LX($t1)          # 화면 x
 lui $t1,%HY
 addu $t1,$t1,$t0
 lhu $t8,%LY($t1)          # 화면 y
 lui $a0,0x00ff
 ori $a0,$a0,0xffff
 move $v0,$t9
 # 머리: E1 E3 E4 E5
 addiu $t2,$t9,20
 and $t2,$t2,$a0
 lui $t3,0x0400
 or $t2,$t2,$t3
 sw $t2,0($t9)
 lui $t2,0xe100
 ori $t2,$t2,0x0411
 sw $t2,4($t9)
 sll $t3,$t8,10
 andi $t4,$t7,0x3ff
 or $t3,$t3,$t4
 lui $t4,0xe300
 or $t4,$t4,$t3
 sw $t4,8($t9)
 lui $t4,3
 ori $t4,$t4,0xbd3f        # +(319, 239)
 addu $t3,$t3,$t4
 lui $t4,0xe400
 or $t4,$t4,$t3
 sw $t4,12($t9)
 sll $t3,$t8,11
 andi $t4,$t7,0x7ff
 or $t3,$t3,$t4
 lui $t4,0xe500
 or $t4,$t4,$t3
 sw $t4,16($t9)
 addiu $t9,$t9,20
 move $a1,$zero            # 줄
30:
 sll $t0,$a1,1
 addu $t0,$t0,$s0
 lhu $a2,60($t0)           # 폭
 lw $t1,56($s0)
 nop
 slt $t2,$a1,$t1
 bnez $t2,31f
 nop
 move $a2,$zero
31:
 addiu $t3,$zero,320
 subu $t3,$t3,$a2
 srl $t3,$t3,1             # x
 addiu $t4,$zero,2
 beq $t1,$t4,32f
 addiu $t4,$zero,218
 b 33f
 nop
32:
 bnez $a1,33f
 nop
 addiu $t4,$zero,204
33:
 lui $t5,(12)
 or $a2,$a2,$t5            # wh
 sll $t5,$a1,3
 sll $t6,$a1,2
 addu $t5,$t5,$t6
 addiu $t5,$t5,230
 sll $t5,$t5,8
 lui $t6,0x7f84            # CLUT (64,510)
 or $t5,$t5,$t6            # uv+clut
 addiu $a3,$s0,OFFS
 addiu $t6,$zero,5
34:
 lb $t0,0($a3)
 lb $t1,1($a3)
 addu $t0,$t0,$t3
 addu $t1,$t1,$t4
 andi $t0,$t0,0xffff
 sll $t1,$t1,16
 or $t0,$t0,$t1
 sw $t0,8($t9)
 sw $t5,12($t9)
 sw $a2,16($t9)
 lui $t2,0x6400
 addiu $t1,$zero,1
 bne $t6,$t1,35f
 nop
 lui $t2,0x6480
 ori $t2,$t2,0x8080
35:
 sw $t2,4($t9)
 addiu $t1,$t9,20
 and $t1,$t1,$a0
 lui $t2,0x0400
 or $t1,$t1,$t2
 sw $t1,0($t9)
 addiu $t9,$t9,20
 addiu $t6,$t6,-1
 bnez $t6,34b
 addiu $a3,$a3,2
 addiu $a1,$a1,1
 sltiu $t0,$a1,2
 bnez $t0,30b
 nop
 # 꼬리: 원래 그리기 환경 되돌림
 lui $t0,%HE
 addiu $t0,$t0,%LE
 lhu $t1,0($t0)
 lhu $t2,2($t0)
 lhu $t3,4($t0)
 lhu $t4,6($t0)
 lhu $t5,8($t0)
 lhu $t6,10($t0)
 addu $t3,$t3,$t1
 addiu $t3,$t3,-1
 addu $t4,$t4,$t2
 addiu $t4,$t4,-1
 sll $t2,$t2,10
 or $t1,$t1,$t2
 lui $t2,0xe300
 or $t1,$t1,$t2
 sw $t1,4($t9)
 sll $t4,$t4,10
 or $t3,$t3,$t4
 lui $t2,0xe400
 or $t3,$t3,$t2
 sw $t3,8($t9)
 andi $t5,$t5,0x7ff
 andi $t6,$t6,0x7ff
 sll $t6,$t6,11
 or $t5,$t5,$t6
 lui $t2,0xe500
 or $t5,$t5,$t2
 sw $t5,12($t9)
 lui $t2,0x0300
 or $t2,$t2,$a0
 jr $ra
 sw $t2,0($t9)
'''
def engine(ftab,btab):
    """ftab: [(첫 블록, 자리수)] 파일별(자막 없음=(0,255)), btab: 블록별 파일 안 섹터 위치"""
    s=CODE
    for k,n in (('V','VCNT'),('L','LEFT'),('B','BIDX'),('X','BX'),('Y','BY'),('E','ENV')):
        s=s.replace('%H'+k,str(HI(C[n]))).replace('%L'+k,str(LO(C[n])))
    s=s.replace('NFILE',str(len(ftab))).replace('NSECT',str(NS))
    p=s
    for n in ('PRIM','FTAB','BTAB','OFFS'): p=p.replace(n,'0x1000')
    n0=len(asm(p,BASE));off=(n0+3)&~3
    OFFS=off;off+=12;FT=off;off+=2*len(ftab);off+=off&1;BT=off;off+=2*len(btab);off=(off+15)&~15;PR=off;off+=512
    for n,v in (('PRIM',PR),('FTAB',FT),('BTAB',BT),('OFFS',OFFS)): s=s.replace(n,str(v))
    c=asm(s,BASE);assert len(c)==n0,(len(c),n0)
    assert BASE+off<=TEX,hex(BASE+off)
    o=bytearray(c.ljust(OFFS,b'\0'));o+=struct.pack('10b',-1,0,1,0,0,-1,0,1,0,0)+b'\0\0'
    for a,b in ftab:o+=bytes([a,b])
    o=o.ljust(BT,b'\0')
    for x in btab:o+=struct.pack('<H',x)
    o=o.ljust(PR,b'\0')+struct.pack('<I',0xffffff)*128
    return bytes(o)
KF=0x8006a758;KMAX=750
def install(exe,eng,font=b''):
    """exe(헤더 포함) + 엔진 + 한글 Krom 글꼴 → 실행 파일"""
    b=bytearray(exe);T=0x80064000;assert struct.unpack_from('<I',b,0x1c)[0]==0x54000 and len(b)==0x54800
    eng=eng+bytes(-len(eng)%16);KA=BASE+len(eng);nk=len(font)//30;assert nk<=KMAX
    kr=asm("""srl $t1,$a0,8
andi $t1,$t1,255
addiu $t1,$t1,-0x89
sltiu $t2,$t1,4
beqz $t2,1f
andi $t0,$a0,255
addiu $t0,$t0,-0x40
sll $t2,$t1,7
sll $t3,$t1,6
addu $t2,$t2,$t3
sll $t3,$t1,2
subu $t2,$t2,$t3
addu $t2,$t2,$t0
sltiu $t3,$t2,%d
beqz $t3,1f
sll $t3,$t2,5
sll $t2,$t2,1
subu $t3,$t3,$t2
lui $v0,%d
addiu $v0,$v0,%d
jr $ra
addu $v0,$v0,$t3
1: addiu $t2,$zero,0xb0
jr $t2
addiu $t1,$zero,0x51"""%(max(nk,1),HI(KF),LO(KF)),KA)
    kr+=bytes(-len(kr)%16);BO=KA+len(kr);fw=(len(font)+3)//4;SRC=T+0x80
    def boot(src): return asm("""lui $t0,%d
addiu $t0,$t0,%d
lui $t1,%d
addiu $t1,$t1,%d
addiu $t2,$zero,%d
1: lw $t3,0($t0)
addiu $t0,$t0,4
sw $t3,0($t1)
addiu $t2,$t2,-1
bnez $t2,1b
addiu $t1,$t1,4
lui $t2,0x8007
ori $t2,$t2,0xe7c4
2: sw $zero,0($t1)
addiu $t1,$t1,4
sltu $t3,$t1,$t2
bnez $t3,2b
nop
lui $t1,0x8006
ori $t1,$t1,0x3bc4
lui $t2,0x8006
ori $t2,$t2,0xa758
3: sw $zero,0($t1)
addiu $t1,$t1,4
bne $t1,$t2,3b
nop
addiu $t1,$zero,0x44
addiu $t0,$zero,0xa0
jalr $t0
nop
lui $t0,0x8001
ori $t0,$t0,0x1e14
jr $t0
nop"""%(HI(src),LO(src),HI(KF),LO(KF),max(fw,1)),BO)
    n0=len(boot(SRC));full=eng+kr+boot(SRC);full+=bytes(-len(full)%16)
    full=eng+kr+boot(SRC+len(full));full+=bytes(-len(full)%16)
    assert BASE+len(full)<=TEX,hex(BASE+len(full))
    n=len(full)//4
    st=asm('''lui $t0,%d
addiu $t0,$t0,%d
lui $t1,0x8000
ori $t1,$t1,0xc000
addiu $t2,$zero,%d
1: lw $t3,0($t0)
addiu $t0,$t0,4
sw $t3,0($t1)
addiu $t2,$t2,-1
bnez $t2,1b
addiu $t1,$t1,4
addiu $t1,$zero,0x44
addiu $t0,$zero,0xa0
jalr $t0
nop
lui $t0,%d
addiu $t0,$t0,%d
jr $t0
nop'''%(HI(SRC),LO(SRC),n,HI(BO),LO(BO)),T)
    assert len(st)<=0x80
    b+=st.ljust(0x80,b'\0')+full+font;assert len(b)-0x800+0x80010000<=KF,hex(len(b));b+=bytes(-len(b)%2048)
    struct.pack_into('<I',b,0x10,T);struct.pack_into('<I',b,0x1c,len(b)-0x800)
    def jal(a,old,new):
        o=a-0x8000f800;assert struct.unpack_from('<I',b,o)[0]==0x0c000000|(old&0xfffffff)>>2,hex(a)
        struct.pack_into('<I',b,o,0x0c000000|(new&0xfffffff)>>2)
    jal(0x8001b200,0x8001b300,BASE);jal(0x8001b294,0x8001b300,BASE)
    jal(0x8001b368,0x8001b500,BASE+8);jal(0x8001b4b8,0x8001bb0c,BASE+16);jal(0x80029040,0x80023ec4,BASE+24)
    if font: struct.pack_into('<II',b,0x8001b660-0x8000f800,0x08000000|(KA&0xfffffff)>>2,0)
    return bytes(b)
F=ImageFont.truetype('tools/Galmuri11.ttf',12)
_g={}
def gw(ch): return 4 if ch==' ' else glyph(ch)[0]
def glyph(ch):
    if ch in _g: return _g[ch]
    im=Image.new('L',(16,16),0);ImageDraw.Draw(im).text((0,-1),ch,font=F,fill=255)
    v=0
    for y in range(12):
        for x in range(12): v=v<<1|(im.getpixel((x,y))>=128)
    bb=im.getbbox();assert bb is None or bb[3]<=12,(ch,bb)
    _g[ch]=(min(12,round(F.getlength(ch))),v.to_bytes(18,'big'));return _g[ch]
def width(s): return sum(gw(c) for c in s)
def block(ch):
    """ch: {채널:[(t0,t1,[줄..])]} (1/60초) → 블록 bytes (크기 제한은 호출자가 확인)"""
    from collections import Counter
    cnt=Counter(c for v in ch.values() for q in v for l in q[2] for c in l if c!=' ')
    ids={c:i+1 for i,(c,_) in enumerate(cnt.most_common())}
    o=bytearray(66);txt={}
    for k in sorted(ch):
        cu=[]
        for a,b,ls in ch[k]:
            t=tuple(ls)
            if t not in txt:
                txt[t]=len(o);o.append(len(t))
                for l in t:
                    e=b''.join(bytes([0]) if c==' ' else bytes([ids[c]]) if ids[c]<0xf0 else bytes([0xf0+(ids[c]>>8),ids[c]&255]) for c in l)
                    w=width(l);assert w<=252,(k,l,w);o+=bytes([len(e),w])+e
            cu.append((a,b,txt[t]))
        o+=bytes(len(o)&1);struct.pack_into('<H',o,2*k,len(o))
        for q in cu:o+=struct.pack('<3H',*q)
        o+=b'\xff\xff'
    struct.pack_into('<H',o,64,len(o)-19)   # 1번부터
    for c in ids: w,g=glyph(c);o+=bytes([w])+g
    return bytes(o)
if __name__=='__main__':
    e=engine([(0,5)]*88,[0]*150);print(len(e),hex(BASE+len(e)))
