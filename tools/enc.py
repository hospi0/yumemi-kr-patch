# -*- coding: utf-8 -*-
"""work/gfx/*.npy → work/kr/ 의 CPK·DAT (원본과 크기 같음, 끝은 0 채움)"""
import sys, struct, subprocess, os; sys.path.insert(0, 'tools')
import numpy as np, filmcpk, sp
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
FF = 'C:/claude/utils/ffmpeg-9.0.1-essentials_build/bin/ffmpeg.exe'
def ff(fr, q, tag):
    p = f'work/enc/{tag}_{q}.avi'; subprocess.run([FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '320x200', '-r', '15', '-i', '-', '-c:v', 'cinepak', '-g', str(len(fr)), '-min_strips', '2', '-max_strips', '2', '-q:v', str(q), p], input=fr.tobytes(), check=True); d = open(p, 'rb').read(); os.remove(p)
    k = [filmcpk.to_saturn(x, i == 0) for i, x in enumerate(filmcpk.avi_packets(d))]; assert len(k) == len(fr); return k
def best(fr, tag, tot, key, inter):
    lo, hi = 1, 1000; r = None                          # q 작을수록 좋음 · 크기 단조라 보고 이분 탐색
    while lo < hi:
        m = (lo + hi) // 2; k = ff(fr, m, tag)
        if sum(map(len, k)) <= tot and len(k[0]) <= key and all(len(x) <= inter for x in k[1:]): hi = m; r = (m, k)
        else: lo = m + 1
    assert r, tag; return r
def one(src, dst, im):
    d = open(src, 'rb').read(); f = filmcpk.read2(d); q, k = best(im[None], os.path.basename(dst)[:-4] + os.path.basename(os.path.dirname(dst)), len(f['chunks'][0]), 10**9, 0); o = filmcpk.write(f, k, [f['stab'][0][2]]); assert len(o) <= len(d); open(dst, 'wb').write(o.ljust(len(d), b'\0')); return q
def read2(d):
    hl = struct.unpack_from('>I', d, 4)[0]; so = d.index(b'STAB'); b, c = struct.unpack_from('>II', d, so + 8); st = [list(struct.unpack_from('>IIII', d, so + 16 + 16 * i)) for i in range(c)]; return {'hl': hl, 'head': d[:hl], 'base': b, 'stab': st, 'chunks': [d[hl + e[0]:hl + e[0] + e[1]] for e in st]}
filmcpk.read2 = read2
def movie():
    d = open('work/orig/MOV/M0000000.CPK', 'rb').read(); f = read2(d); T = np.load('work/gfx/title.npy'); a = np.memmap('work/logo/all.rgb', 'u1', 'r').reshape(-1, 200, 320, 3); V = [i for i, e in enumerate(f['stab']) if e[2] != 0xffffffff]; keys = [i for i, v in enumerate(V) if not f['stab'][v][2] >> 31]; C = list(f['chunks']); jobs = []
    for s, e in zip(keys, keys[1:]):
        if s >= 368 and e <= 600 and (T[s - 368:e - 368] != a[s:e]).any(): jobs.append((s, e))
    def go(j):
        s, e = j; L = [len(C[V[i]]) for i in range(s, e)]; return j, best(T[s - 368:e - 368], f'g{s}', sum(L), 19832, 10700)
    with ThreadPoolExecutor(8) as ex: R = list(ex.map(go, jobs))
    for (s, e), (q, k) in R:
        for i, x in zip(range(s, e), k): C[V[i]] = x
    print('다시 만든 묶음', len(jobs), jobs[0], jobs[-1], 'q', [q for _, (q, k) in R]); o = filmcpk.write(f, C, [e[2] for e in f['stab']]); print('줄어든 크기', len(d) - len(o)); assert len(o) <= len(d); open('work/kr/MOV/M0000000.CPK', 'wb').write(o.ljust(len(d), b'\0'))
def orb():
    import gfx
    d = bytearray(open('work/orig/SP/S0000065.DAT', 'rb').read()); e = sp.parse(d)[0][0]; im = sp.image(d, e); w, h = im.size; px = np.array(im).reshape(h, w)[::-1].copy(); pal = np.array(im.getpalette()).reshape(-1, 3); rgb = pal[px]; print('위 글자 색', pal[px[:38]].reshape(-1, 3).max(0), '바탕 번호', px[0, 0], pal[px[0, 0]])
    ys = np.where((rgb.sum(2) > 200)[:, 160])[0]; t = gfx.text('전생의 구슬', 'C:/claude/utils/font/nanum-gothic/NanumGothicExtraBold.ttf', 36, 160, 18.5, 0, 1, 0, gap=2); k = gfx.classes(t, 4, 1)[0]; white = np.array([247, 255, 247]); new = px.copy(); A = k[:38]; tgt = A[..., None] * pal[px[:38]].reshape(-1, 3).max(0); idx = ((tgt[:, :, None] - pal[None, None]) ** 2).sum(3).argmin(2); line = np.where((rgb[:, 20:300].min(2) > 150).all(1))[0].min() - 1; print('밑줄 y', line); idx[A == 0] = px[0, 0]; new[:line - 1] = idx[:line - 1]; d[e[0] + 8:e[0] + 8 + w * h] = new[::-1].tobytes(); open('work/kr/SP/S0000065.DAT', 'wb').write(d); Image.fromarray(np.hstack([rgb, pal[new]]).astype('u1')).resize((1280, 342), 0).save('미리보기/전생의구슬.png')
if __name__ == '__main__':
    for x in ('enc', 'kr/MOV', 'kr/BACKUP', 'kr/SP'): os.makedirs('work/' + x, exist_ok=True)
    a = sys.argv[1]
    if a == 'movie': movie()
    if a == 'orb': orb()
    if a == 'still': print('정지 q', one('work/orig/MOV/M0000387.CPK', 'work/kr/MOV/M0000387.CPK', np.load('work/gfx/still.npy')))
    if a == 'backup':
        B = np.load('work/gfx/backup.npy')
        with ThreadPoolExecutor(4) as ex: print('안내 q', list(ex.map(lambda i: one(f'work/orig/BACKUP/M000000{i}.CPK', f'work/kr/BACKUP/M000000{i}.CPK', B[i]), range(10))))
