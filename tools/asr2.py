# -*- coding: utf-8 -*-
"""분리 음성(work/voc)과 원음(work/audio) 두 벌 받아쓰기, 낱말 시각 포함 → work/asr2.json. whisper-venv 로 실행"""
import json, glob, os, wave, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel('large-v3', device='cuda', compute_type='float16'); D = {}
P = '夢見館。リリス、マイク、ジュン、長老、サキ、クリスタル、転生の珠、聖域、蝶、月の魔力。'
for p in sorted(glob.glob('work/voc/*.npy')):
    k = os.path.basename(p)[:-4]; r = {}
    w = wave.open('work/audio/' + k + '.wav'); a = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype('f4') / 32768
    for n, x, pr in (('voc', np.load(p), None), ('org', a, None), ('hint', a, P)):
        r[n] = [dict(s=round(s.start, 2), e=round(s.end, 2), t=s.text.strip(), p=round(s.avg_logprob, 2), n=round(s.no_speech_prob, 2), w=[(round(q.start, 2), round(q.end, 2), q.word) for q in s.words or []]) for s in m.transcribe(x, language='ja', beam_size=5, condition_on_previous_text=False, word_timestamps=True, initial_prompt=pr)[0]]
    r['len'] = len(a) / 16000; D[k] = r
json.dump(D, open('work/asr2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0); print('끝', len(D))
