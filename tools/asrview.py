# -*- coding: utf-8 -*-
"""받아쓰기 세 벌을 파일별로 나란히 → work/asr2_view.txt"""
import json
D=json.load(open('work/asr2.json',encoding='utf-8')); B=('ご視聴','チャンネル登録','おやすみなさい','最後までご視聴')
o=open('work/asr2_view.txt','w',encoding='utf-8'); n=0; skip=[]
for k in sorted(D):
    r=D[k]; j={x:''.join(s['t'] for s in r[x]) for x in('voc','org','hint')}
    if all((not v) or any(b in v for b in B) for v in j.values()): skip.append(k); continue
    f=lambda x:' '.join(f"[{s['s']:.1f}-{s['e']:.1f}]{s['t']}" for s in r[x]); g=lambda x:' '.join(s['t'] for s in r[x]); bad=lambda x:' !%.1f'%min([s['p'] for s in r[x]] or [0]) if min([s['p'] for s in r[x]] or [0])<-.6 else ''
    n+=1; o.write(f"#{k.replace('SOUND_','')} {r['len']:.1f} V{bad('voc')}{f('voc')}\n"+(f" O{bad('org')} {g('org')}\n" if j['org']!=j['voc'] else '')+(f" H {g('hint')}\n" if j['hint'] not in(j['voc'],j['org']) else ''))
print(n,'건너뜀',len(skip),skip[:80]); o.close()
