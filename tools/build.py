# -*- coding: utf-8 -*-
"""트랙 1 만들기: 원본 + work/kr/ (A.BIN·CPK·DAT) → build/<이름> (Track 1).bin, 되읽기 검사까지"""
import os, sys, shutil, hashlib; sys.path.insert(0, 'tools')
from multiprocessing import Pool
import iso, cdmode1, build_abin
OUT = f'build/{iso.N} (Track 1).bin'
def fixone(b): s = bytearray(b); cdmode1.fix(s); return bytes(s)
def main():
    os.makedirs('build', exist_ok=True); os.makedirs('work/kr', exist_ok=True); open('work/kr/A.BIN', 'wb').write(build_abin.make()); assert hashlib.md5(open(iso.SRC, 'rb').read()).hexdigest() == '9f495af6dc872fa0e6b5299a58d9b80a'; shutil.copyfile(iso.SRC, OUT); J = []; names = []
    with open(iso.SRC, 'rb') as f:
        for n, e, s in iso.files(f):
            p = 'work/kr/' + n
            if not os.path.exists(p): continue
            d = open(p, 'rb').read(); assert len(d) == s, (n, len(d), s); names.append(n); f.seek(e * 2352); raw = f.read((s + 2047) // 2048 * 2352)
            for i in range(len(raw) // 2352):
                q = bytearray(raw[i * 2352:i * 2352 + 2352]); c = d[i * 2048:i * 2048 + 2048]
                if q[16:16 + len(c)] != c: q[16:16 + len(c)] = c; J.append((e + i, bytes(q)))
    with Pool(8) as P: R = P.map(fixone, [b for _, b in J], 64)
    with open(OUT, 'r+b') as g:
        for (l, _), b in zip(J, R): g.seek(l * 2352); g.write(b)
    # 되읽기: 바뀐 섹터가 고친 파일 범위뿐인지, 안 고친 파일은 그대로인지
    A, B = open(iso.SRC, 'rb').read(), open(OUT, 'rb').read(); assert len(A) == len(B); L = {l for l, _ in J}; df = {i for i in range(0, len(A) // 2352) if A[i * 2352:i * 2352 + 2352] != B[i * 2352:i * 2352 + 2352]}; assert df == L, (len(df), len(L))
    with open(OUT, 'rb') as g:
        for n, e, s in iso.files(g):
            if n in names: assert iso.sec(g, e, (s + 2047) // 2048)[:s] == open('work/kr/' + n, 'rb').read(), n
    print('고친 파일', names, '\n섹터', len(L), 'md5', hashlib.md5(B).hexdigest())
if __name__ == '__main__': main()
