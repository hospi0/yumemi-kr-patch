# -*- coding: utf-8 -*-
"""진설 유메미 야카타 (새턴 JP Rev A) 트랙 1(MODE1/2352) ISO9660 읽기 — python tools/iso.py list | extract (원본은 읽기만)"""
import os, sys, struct
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = 'Shinsetsu Yumemi Yakata - Tobira no Oku ni Dareka ga... (Japan) (Rev A) (5M)'
SRC = f'D:/hospi/My Documents/한글패치/SS/ss/{N}/{N} (Track 1).bin'
def sec(f, lba, n=1):
    f.seek(lba * 2352); b = f.read(n * 2352)
    return b''.join(b[i * 2352 + 16:i * 2352 + 2064] for i in range(n))
def files(f):
    out = []
    def walk(lba, size, path):
        d = sec(f, lba, (size + 2047) // 2048); p = 0
        while p < len(d):
            L = d[p]
            if not L: p = (p // 2048 + 1) * 2048; continue
            e, s = struct.unpack_from('>I', d, p + 6)[0], struct.unpack_from('>I', d, p + 14)[0]; nm = d[p + 33:p + 33 + d[p + 32]]
            if nm not in (b'\0', b'\1'):
                nm = nm.decode('latin1').split(';')[0]
                if d[p + 25] & 2: walk(e, s, path + nm + '/')
                else: out.append((path + nm, e, s))
            p += L
    r = sec(f, 16)[156:190]; walk(struct.unpack_from('>I', r, 6)[0], struct.unpack_from('>I', r, 14)[0], '')
    return sorted(out, key=lambda x: x[1])
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    with open(SRC, 'rb') as f:
        L = files(f)
        if sys.argv[1] == 'list':
            print(sec(f, 0)[:256]); [print('%7d %10d %s' % (e, s, n)) for n, e, s in L]
        else:
            for n, e, s in L:
                p = f'{ROOT}/work/orig/{n}'; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(sec(f, e, (s + 2047) // 2048)[:s])
            print('꺼냄', len(L))
