# -*- coding: utf-8 -*-
"""훅 전체를 스테이트 메모리 위에서 흉내: boot 복사 → open → 매 프레임 vbl → 화면(NBG1)을 자막 그림과 화소 비교. python tools/simhook.py <A.BIN> [파일 이름…]"""
import sys, struct; sys.path.insert(0, 'tools')
import hook, subs, sh2sim
from PIL import Image, ImageDraw
A = open(sys.argv[1], 'rb').read(); S, _ = subs.load(); pk, lab, _ = subs.pack(S); want = sys.argv[2:] or sorted(S)[::29]
M = sh2sim.Mem(); H = M.add(0x06000000, 0x100000, open('work/mem/s3/WorkRAMH.bin', 'rb').read()); L = M.add(0x00200000, 0x100000, open('work/mem/s3/WorkRAML.bin', 'rb').read()); V = M.add(0x25E00000, 0x80000); RG = M.add(0x25F80000, 0x200)
M.regions = [(b & 0x0FFFFFFF, x) for b, x in M.regions]
H[0x10000:0x10000 + len(A)] = A; H[0xC1000:0xFB000] = bytes(0x3A000)
u = lambda a: struct.unpack_from('>I', H, a - 0x6000000)[0]
def p32(a, v): struct.pack_into('>I', H, a - 0x6000000, v)
_, n = sh2sim.run(M, u(0x0601000C), stop=0x06010014, limit=10**7); assert H[0xC2000:0xC2000 + len(pk)] == pk, '복사 다름'; print('복사', len(pk), '명령', n)
H[0x20000:0x20000 + len(pk)] = bytes(len(pk)); sh2sim.run(M, u(0x0601000C), stop=0x06010014, limit=10**7); assert H[0xC2000:0xC2000 + len(pk)] == pk, '다시 들어오면 지워짐'
ptr = {n_: u(a) for a, (o, n_) in hook.HOOK.items()}; assert ptr == {k: lab[k] for k in ptr}, ptr
W = 0x060FE000; HD = 0x060BFBAC; calls = {o: (lambda r, m: None) for o, _ in hook.HOOK.values()}
def exp(L):
    "기대 그림: 테두리 먼저, 글자 나중"
    im = Image.new('L', (512, 256)); ink = set()
    for l, y in zip(L, subs.BASEY[2 - len(L):]):
        x = (320 - subs.width(l)) // 2
        for i, c in enumerate(l):
            t = Image.new('1', (20, 22)); g = ImageDraw.Draw(t); g.fontmode = '1'; g.text((0, 0), c, font=subs.FONT, fill=1); q = t.load(); ink |= {(x + a, y + b) for a in range(20) for b in range(22) if q[a, b]}; x += subs.adv(l, i)
    o = {(x + a, y + b): 0x8000 for x, y in ink for a in (-1, 0, 1) for b in (-1, 0, 1)}; o.update({k: 0xFFFF for k in ink}); return o
def screen(): return {(i // 2 % 512, i // 1024): v for i in range(0, 0x40000, 2) if (v := V[0x40000 + i] << 8 | V[0x40001 + i])}
inf = 0x060FC000; bad = 0; mx = 0; vis = lambda: RG[0xF8:0xFA].hex() + ('' if (RG[0xEC:0xEE].hex(), RG[0x110:0x112].hex()) == (('0040', '0041') if RG[0xF8] == 7 else ('0042', '0043')) else ' 반투명 ' + RG[0xEC:0xEE].hex() + RG[0x110:0x112].hex())
H[0xBF420:0xBF422] = b'\0\x42'; H[0xBF442:0xBF444] = b'\0\x43'; RG[0xEC:0xEE] = b'\0\x42'; RG[0x110:0x112] = b'\0\x43'      # 겹쳐 넘긴 뒤 상태
def frame():
    global mx; r, n = sh2sim.run(M, ptr['vbl'], calls=calls); mx = max(mx, n); return n
def opn(full):
    base = 0x00200000 + 0x100; L[0x100:0x140] = bytes(64); nm = subs.key(full); off = 24 if full[:3] == 'MOV' else 48; L[0x100:0x106] = b'GS0101' if off == 24 else b'NULL\0\0'; L[0x100 + off:0x108 + off] = nm; r0 = [0x1000 + i for i in range(15)]; r0[4] = base + off
    r, _ = sh2sim.run(M, ptr['open'], regs=r0, calls=calls); assert r[4] == base + off and r[8:15] == r0[8:15], [hex(x) for x in r]
p32(0x060AA694, HD); p32(HD, inf)
for full in want:
    p32(inf + 56, 5); opn(full)
    for _ in range(3): frame()                                  # 아직 시작 전(옛 상태 5)
    p32(inf + 56, 4); assert not screen()
    T = S[full]; end = T[-1][1] + 12; chk = {}
    for a, b, Ls in T:
        for t in ((a + b) // 2, b - 1): chk[t] = Ls
    for t in range(1, end):
        frame()
        if t in chk:
            s = screen()
            if s != exp(chk[t]) or vis() != '0705': bad += 1; print('다름', full, t, chk[t], len(s), len(exp(chk[t])), vis())
    if screen() or vis() != '0605': bad += 1; print('안 지워짐', full, vis())
    p32(HD, 0); [frame() for _ in range(3)]; assert u(hook.BASE) == 0; p32(HD, inf)
# 도중에 끊김 → 지워짐 / 도중에 겹쳐 넘기기 → 곧바로 지워짐 / 다음 파일 열림
k = sorted(S)[5]; T = S[k]
for how in ('stop', 'cross', 'open'):
    p32(inf + 56, 5); opn(k); p32(inf + 56, 4); [frame() for _ in range(T[0][0] + 20)]; assert screen(), how
    if how == 'stop': p32(HD, 0); [frame() for _ in range(6)]; p32(HD, inf)
    if how == 'cross': sh2sim.run(M, ptr['cross'], calls=calls)
    if how == 'open': opn(sorted(S)[9])
    ok = not screen() and vis() == '0605' and RG[0xE0:0xE2].hex() == '1731' and RG[0xF0:0xF2].hex() == '0706'; print(how, ok); bad += not ok
# 자막 없는 이름·SOUND 폴더·BACKUP(상위 RAM) 이름은 그대로 통과
for nm, base in ((b'M0000014.CPK', 'SOUN'), (b'R01_03\0\0', 'NULL')):
    L[0x100:0x140] = bytes(64); L[0x100:0x104] = base.encode(); L[0x118:0x118 + len(nm)] = nm; sh2sim.run(M, ptr['open'], regs=[0, 0, 0, 0, 0x00200118], calls=calls); bad += u(hook.BASE) != 0
H[0xFD000:0xFD00C] = b'M0000014.CPK'; sh2sim.run(M, ptr['open'], regs=[0, 0, 0, 0, 0x060FD000], calls=calls); bad += u(hook.BASE) != 0
print('검사한 파일', len(want), '어긋남', bad, '한 프레임 최대 명령', mx)
