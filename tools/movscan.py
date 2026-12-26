# -*- coding: utf-8 -*-
"""동영상마다 1/2초 간격 장면 → 서로 비슷한 것은 빼고 표로 → work/scan/*.png"""
import json, subprocess, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
FF = 'C:/claude/utils/ffmpeg-9.0.1-essentials_build/bin/ffmpeg.exe'; R = json.load(open('work/probe.json')); K = sorted(k for k in R if k.startswith(('MOV', 'SOUND/M', 'BACKUP')))
W, H = 160, 100
def fr(k):
    b = subprocess.run([FF, '-v', 'error', '-f', 'film_cpk', '-i', 'work/orig/' + k, '-an', '-vf', f'fps=2,scale={W}:{H}', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], capture_output=True).stdout
    a = np.frombuffer(b, 'u1').reshape(-1, H, W, 3); o = []
    for i, x in enumerate(a):
        if not o or np.abs(x.astype(int) - o[-1][1]).mean() > 9: o.append((i, x.astype(int)))
    if len(a) and o[-1][0] != len(a) - 1 and len(o) < 2: o.append((len(a) - 1, a[-1].astype(int)))
    return k, len(a), o
with ThreadPoolExecutor(10) as e: X = list(e.map(fr, K))
T = [(k, i, x) for k, n, o in X for i, x in o]; print(len(K), len(T), max((len(o), k) for k, n, o in X)); C, Q = 12, 11
json.dump({k: n for k, n, o in X}, open('work/scan/len.json', 'w'))
for p in range(0, len(T), C * Q):
    im = Image.new('RGB', (C * W, Q * (H + 10))); g = ImageDraw.Draw(im)
    for j, (k, i, x) in enumerate(T[p:p + C * Q]): X0, Y0 = j % C * W, j // C * (H + 10); im.paste(Image.fromarray(x.astype('u1')), (X0, Y0 + 10)); g.text((X0, Y0 - 1), f'{k[:3]}{k.split("M000")[-1][:4]} {i/2:.0f}s', fill=(255, 255, 0))
    im.save(f'work/scan/{p//(C*Q):02d}.png')
