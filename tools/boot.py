"""usage: boot.py cue [port] : 헤드리스 에뮬 시작"""
import sys,os,subprocess,time,socket;sys.path.insert(0,'tools')
def start(cue,port=47931):
    try: socket.create_connection(('127.0.0.1',port),1).close();raise SystemExit('이미 쓰는 포트 %d'%port)
    except OSError: pass
    env=dict(os.environ,GAME=os.path.abspath(cue),PORT=str(port))
    log=open('work/host%d.log'%port,'w')
    subprocess.Popen([sys.executable,'tools/host.py'],env=env,stdout=log,stderr=log,stdin=subprocess.DEVNULL,creationflags=0x08000000)
    for i in range(90):
        try: socket.create_connection(('127.0.0.1',port)).close();return
        except Exception: time.sleep(1)
    raise SystemExit('fail')
def stop(port=47931):
    from emu import Emu
    try: Emu(port)(cmd='quit')
    except Exception: pass
    for i in range(30):   # 포트가 완전히 닫힐 때까지
        try: socket.create_connection(('127.0.0.1',port),1).close();time.sleep(.5)
        except Exception: return
    raise SystemExit('종료 실패 %d'%port)
if __name__=='__main__':
    p=int(sys.argv[2]) if len(sys.argv)>2 else 47931
    stop(p) if sys.argv[1]=='stop' else start(sys.argv[1],p)
