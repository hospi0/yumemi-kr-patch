# -*- coding: utf-8 -*-
"""FILM 소리(MOV·SOUND) → 16kHz 모노 wav → 위스퍼 large-v3 받아쓰기(VAD 끔). whisper-venv 로 실행. 결과 work/asr.tsv"""
import os, sys, json, subprocess, wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np
FF = 'C:/claude/utils/ffmpeg-9.0.1-essentials_build/bin/ffmpeg.exe'; R = json.load(open('work/probe.json')); K = [k for k, v in R.items() if v['rate']]
def ex(k):
    o = 'work/audio/' + k.replace('/', '_') + '.wav'; r = subprocess.run([FF, '-v', 'error', '-y', '-f', 'film_cpk', '-i', 'work/orig/' + k, '-vn', '-ac', '1', '-ar', '16000', o], capture_output=True, text=True); return k, o, r.returncode, r.stderr[:100]
with ThreadPoolExecutor(8) as e: X = list(e.map(ex, K))
print('소리', len(X), '실패', [x for x in X if x[2]][:5], flush=True); tot = 0; J = []
for k, o, c, _ in X:
    if c: continue
    w = wave.open(o); a = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype('f4') / 32768; tot += len(a) / 16000; J.append((k, a))
print('초', round(tot), '무음에 가까운 것', sum(np.abs(a).max() < .02 for _, a in J if len(a)), flush=True)
from faster_whisper import WhisperModel, BatchedInferencePipeline
m = WhisperModel('large-v3', device='cuda', compute_type='float16')
with open('work/asr.tsv', 'w', encoding='utf-8') as f:
    for k, a in J:
        if len(a) < 1600: continue
        for s in m.transcribe(a, language='ja', beam_size=5, condition_on_previous_text=False)[0]: f.write(f'{k}\t{len(a)/16000:.1f}\t{s.start:.2f}\t{s.end:.2f}\t{s.no_speech_prob:.2f}\t{s.avg_logprob:.2f}\t{s.text.strip()}\n')
        f.flush()
