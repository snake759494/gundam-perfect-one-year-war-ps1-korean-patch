"""build.py [출력이름] : 한글판 빌드 → work/k.bin/.cue (또는 최종 이름)"""
import sys,os;sys.path[:0]=['tools','work/tr']
import text,vsub,voice,disc,importlib.util
from iso import Iso
def main(out='work/k.bin'):
    I=Iso();F=text.build({})
    try: import img;img.build(F)
    except ModuleNotFoundError as e: print('그림 없음',e)
    try: import kvoice;subs=kvoice.load()
    except ModuleNotFoundError as e: subs={};print('음성 없음',e)
    ft,bt,W=voice.plan(subs,I) if subs else ([(0,255)]*88,[0],[])
    M=[]
    try: import kmov;M=kmov.sectors()
    except ModuleNotFoundError as e: print('영상 없음',e)
    del I.d
    e=vsub.engine(ft,bt);F['SLPS_009.20']=vsub.install(F['SLPS_009.20'],e,text.kfont());print('엔진',len(e),'실행파일',len(F['SLPS_009.20']))
    disc.build(out,F,W,M)
    T2=[f for f in os.listdir('.') if 'Track 2).bin' in f and 'Japan' in f][0]
    if out.startswith('work'): open(out[:-3]+'cue','w',encoding='utf-8').write('FILE "%s" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\nFILE "../%s" BINARY\n  TRACK 02 AUDIO\n    INDEX 00 00:00:00\n    INDEX 01 00:02:00\n'%(os.path.basename(out),T2))
if __name__=='__main__': main(*sys.argv[1:])
