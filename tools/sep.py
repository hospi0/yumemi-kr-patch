# -*- coding: utf-8 -*-
"""원음 44.1kHz → demucs 목소리만 → work/voc/*.npy(16kHz). demucs-venv 로 실행"""
import json, os, subprocess, numpy as np, torch
from demucs.pretrained import get_model
from demucs.apply import apply_model
import torch.nn.functional as F
FF = 'C:/claude/utils/ffmpeg-9.0.1-essentials_build/bin/ffmpeg.exe'; R = json.load(open('work/probe.json')); m = get_model('htdemucs').cuda().eval(); vi = m.sources.index('vocals')
for k, v in R.items():
    o = 'work/voc/' + k.replace('/', '_') + '.npy'
    if not v['rate'] or os.path.exists(o): continue
    b = subprocess.run([FF, '-v', 'error', '-f', 'film_cpk', '-i', 'work/orig/' + k, '-vn', '-ac', '2', '-ar', '44100', '-f', 'f32le', '-'], capture_output=True).stdout
    a = np.frombuffer(b, '<f4').reshape(-1, 2).T.copy()
    if a.shape[1] < 2000: print('짧음', k); continue
    t = torch.from_numpy(a); n = t.shape[1]; s = t.std() + 1e-6; pad = max(0, 44100 - n); t = F.pad(t / s, (0, pad))
    with torch.no_grad(): y = apply_model(m, t[None].cuda(), shifts=1, overlap=.25)[0, vi].mean(0)[:n] * s
    y = F.interpolate(y[None, None], size=int(n * 16000 / 44100), mode='linear', antialias=False)[0, 0] if False else y
    subprocess.run([FF, '-v', 'error', '-y', '-f', 'f32le', '-ar', '44100', '-ac', '1', '-i', '-', '-ar', '16000', '-f', 'f32le', o + '.raw'], input=y.cpu().numpy().astype('<f4').tobytes()); np.save(o, np.fromfile(o + '.raw', '<f4')); os.remove(o + '.raw')
print('끝')
