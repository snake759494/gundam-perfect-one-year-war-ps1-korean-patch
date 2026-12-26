"""tl.py : 받아쓴 음성 보기  tl.py 0101 [0102..]"""
import sys;sys.path.insert(0,'tools')
import json,glob
D={}
for f in glob.glob('work/asr/turbo_*.jsonl'):
    for l in open(f,encoding='utf-8'):D.update(json.loads(l)['r'])
if __name__=='__main__':
    for p in sys.argv[1:]:
        for k in sorted(D):
            if k.startswith(p): print(k,'%.1f'%D[k]['d'],''.join(w for a,b,w in D[k]['w']))
