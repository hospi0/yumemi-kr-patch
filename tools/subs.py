# -*- coding: utf-8 -*-
"""data/ko.txt + work/asr2.json → 자막(시각·줄) 목록 → 글꼴·묶음 바이트. python tools/subs.py 로 검사표 work/subs.tsv"""
import json, re, struct, sys; sys.path.insert(0, 'tools')
from PIL import Image, ImageDraw, ImageFont
import hook
FONT = ImageFont.truetype('C:/claude/utils/font/Galmuri-v2.40.3/Galmuri14.ttf', 15)
PUNCT = ',.!?:;)]}\'"~、。，．！？：；）］｝」』】〉》”’…‥・·～〜♪♥'; PAD = 4; MAXW = 300; FPS = 59.826
BASEY = (185, 202)                      # 두 줄의 글자 칸 위 좌표(칸 높이 18)
def squeeze(t): return re.sub('([' + re.escape(PUNCT) + '])[ 　](?![ 　])', r'\1', t)
def adv(t, i):
    c = t[i]; a = round(FONT.getlength(c))
    return a + (PAD if c in PUNCT and i + 1 < len(t) and t[i + 1] not in PUNCT else 0)
def width(t): t = squeeze(t); return sum(adv(t, i) for i in range(len(t)))
def bad(a, b):
    "여기서 줄을 끊으면 어색한 정도: 꾸미는 말 뒤 · 의존명사·보조용언 앞"
    p = 0
    if a[-1] not in PUNCT and (a.endswith(('의', '운', '한', '할', '된', '될', '던', '난', '날', '린', '릴', '은', '는', '인', '를', '을')) * (30 if a[-1] in '은는를을' else 60) or a in ('그', '이', '저', '내', '네', '제', '또', '안', '못', '더', '다', '이런', '그런', '아무', '두', '꼭', '왜', '잘', '한', '몇', '딱', '제대로', '스스로', '지금', '아주', '자기', '이제', '어디', '빨리')): p += 60 if a[-1] not in '은는를을' or a in ('더',) else 15
    if re.match(r'(것|거|수|줄|적|때|뿐|채|듯|만큼|대로|데|게|건|걸|바|리|만|된|됐|하는|하고|하지|있|없|않|주[지세었겠고길]?|줘|줄|줬|버[렸리]|봐|보[자겠고이렴면았]?|싶|따위|같[은아]|못|마[.!,]|말|한다|했|할|해)', b): p += 45
    return p
def wrap(t):
    "한 줄 또는 두 줄(고르게). 안 되면 None"
    if width(t) <= MAXW: return [t]
    w = t.split(' '); b = None
    for k in range(1, len(w)):
        x, y = ' '.join(w[:k]), ' '.join(w[k:]); m = max(width(x), width(y))
        if m > MAXW: continue
        s = bad(w[k - 1], w[k]) + abs(width(x) - width(y)) - (130 if x[-1] in '.?!…' else 60 if x[-1] in PUNCT else 0) + (0 if width(x) <= width(y) + 40 else 15)
        if b is None or s < b[0]: b = (s, [x, y])
    return b and b[1]
def halves(t):
    "두 줄을 넘는 한 문장을 쪽 둘로: 쉼표를 먼저, 가운데에 가까운 띄어쓰기"
    w = t.split(' '); n = width(t); b = min(range(1, len(w)), key=lambda k: abs(width(' '.join(w[:k])) - n / 2) - (n * .15 if w[k - 1][-1] in ',…' else 0) + bad(w[k - 1], w[k])); return ' '.join(w[:b]), ' '.join(w[b:])
def sents(t): return [x for x in re.split(r'(?<=[.!?…]) ', t) if x]
def pages(t, s, e, words):
    "쪽 하나(구간 하나)를 화면 쪽들로 나눔 → [(시작, 끝, [줄])]"
    S = sents(t); L = []; J = []; st = s
    for a, b, w in words:
        if re.search(r'[。?!？！]$', w): J.append((st, b)); st = None
        elif st is None: st = a
    if st is not None and words: J.append((st, e))
    if len(J) == len(S): T = J
    else:
        n = sum(map(len, S)); T = []; p = 0
        for x in S: T.append((s + (e - s) * p / n, s + (e - s) * (p + len(x)) / n)); p += len(x)
    Q = []
    for x, (a, b) in zip(S, T):
        if Q and wrap(Q[-1][2] + ' ' + x) and (b - Q[-1][0] < 6.5) and not (width(Q[-1][2]) > MAXW * .75 and width(x) > MAXW * .75 and b - Q[-1][0] > 4.5): Q[-1] = (Q[-1][0], b, Q[-1][2] + ' ' + x)
        else: Q.append((a, b, x))
    if len(Q) > 1 and width(Q[-1][2]) < 90 and Q[-1][1] - Q[-1][0] < 1.3 and wrap(Q[-2][2] + ' ' + Q[-1][2]): z = Q.pop(); Q[-1] = (Q[-1][0], z[1], Q[-1][2] + ' ' + z[2])     # 짧은 꼬리 혼자 남기지 않음
    def cut(a, b, x):
        if wrap(x): return [(a, b, wrap(x))]
        l, r = halves(x); m = a + (b - a) * len(l) / len(x); return cut(a, m, l) + cut(m, b, r)
    return [y for q in Q for y in cut(*q)]
def load():
    D = json.load(open('work/asr2.json', encoding='utf-8')); O = {}; err = []
    for l in open('data/ko.txt', encoding='utf-8'):
        l = l.rstrip('\n')
        if not l or l[0] == '#': continue
        k, v = l.split(' = ', 1); full = f'MOV_M0000{k[1:]}.CPK' if k[0] == 'M' else 'SOUND_' + k; r = D[full]; G = r['voc']; i = 0; P = []
        for p in v.split(' | '):
            m = re.match(r'@([\d.]+)-([\d.]+) (.*)', p); n = 1
            if m: P += pages(m[3], float(m[1]), float(m[2]), []); i = len(G); continue
            m = re.match(r'=(\d) (.*)', p)
            if m: n = int(m[1]); p = m[2]
            if i + n > len(G): err.append((k, '쪽이 구간보다 많음', len(G))); break
            if p != '-': P += pages(p, G[i]['s'], G[i + n - 1]['e'], [w for g in G[i:i + n] for w in g['w']])
            i += n
        if i != len(G): err.append((k, '구간 수 다름', i, len(G)))
        Z = []; t0 = -1
        for j, (a, b, L) in enumerate(P):
            nx = P[j + 1][0] if j + 1 < len(P) else r['len'] - .05; a = max(a, t0); need = .5 + .075 * sum(map(len, L)); b = max(b + .3, a + need); b = min(b, nx) if nx > a + .4 else b
            if nx - b < .25 and j + 1 < len(P): b = nx
            Z.append((round(a * FPS), round(b * FPS), [squeeze(x) for x in L])); t0 = b
        O[full] = Z
    return O, err
def cells(c):
    "글자 → [16×18 칸 바이트, (오른쪽 끝 테두리 조각 또는 None)]. 1 = 검은 테두리, 2 = 흰 글자. 잉크는 x 1~15, y 1~16"
    im = Image.new('1', (20, 22)); g = ImageDraw.Draw(im); g.fontmode = '1'; g.text((1, 0), c, font=FONT, fill=1); px = im.load(); ink = {(x, y) for x in range(20) for y in range(22) if px[x, y]}
    assert not ink or min(x for x, y in ink) >= 1 and max(x for x, y in ink) <= 15 and min(y for x, y in ink) >= 1 and max(y for x, y in ink) <= 16, (c, sorted(ink)[-1])
    v = lambda x, y: 2 if (x, y) in ink else 1 if any((x + dx, y + dy) in ink for dx in (-1, 0, 1) for dy in (-1, 0, 1)) else 0
    def enc(f):
        o = b''
        for y in range(18):
            w = 0
            for x in range(16): w = w << 2 | f(x, y)
            o += struct.pack('>I', w)
        return o
    return enc(v), (enc(lambda x, y: v(16, y) if x == 1 else 0) if any(x == 15 for x, y in ink) else None)
def key(full): n = full.split('_', 1)[1].encode(); return n[:8].ljust(8, b'\0')
def pack(S):
    CH = [None, ' '] + sorted({c for Z in S.values() for q in Z for l in q[2] for c in l} - {' '}); ix = {c: i for i, c in enumerate(CH)}
    G = b'\0' * 144; uniq = {}; T = b''; edge = {}; EI = {}
    for c in CH[2:]:
        m, e = cells(c); G += m
        if e: EI[c] = e
    for e in EI.values():
        if e not in edge: edge[e] = len(G) // 72; G += e
    n = len(S); code, _ = hook.build(0x060C3000, 0x060C4000); tab = hook.BASE + 32 + len(code) + 3 & ~3; gl = tab + n * 12 + 4; tx = gl + len(G); tb = b''
    for full in sorted(S):
        s = b''
        for a, b, L in S[full]:
            s += struct.pack('>HH', a, b); Y = BASEY[2 - len(L):]
            for l, y in zip(L, Y):
                x = (320 - width(l)) // 2 - 1; s += struct.pack('>HHH', 0x4000 | (y * 1024 + (x & ~7) * 2) // 16, 0, (x & 7) * 2)
                
                for i, c in enumerate(l):
                    d = adv(l, i) * 2
                    if c in EI: s += struct.pack('>HHHH', ix[c], 30, edge[EI[c]], d - 30); assert d >= 30     # 오른쪽 끝 테두리는 조각 글자로
                    else: s += struct.pack('>HH', ix[c], d)
            s += b'\xff\xfe'
        s += b'\xff\xff'; at = uniq.setdefault(s, tx + len(T))
        if at == tx + len(T): T += s
        tb += key(full) + struct.pack('>I', at)
    code, lab = hook.build(tab, gl); b = bytearray(32) + code; b = b.ljust(tab - hook.BASE, b'\0') + tb + bytes(4) + G + T
    assert hook.BASE + len(b) <= hook.LIMIT, len(b); assert len({key(k) for k in S}) == n; return bytes(b), lab, len(CH)
if __name__ == '__main__':
    S, err = load(); print('파일', len(S), '쪽', sum(map(len, S.values())), '오류', err)
    with open('work/subs.tsv', 'w', encoding='utf-8') as f:
        for k in S:
            for a, b, L in S[k]: f.write(f"{k}\t{a/FPS:.2f}\t{b/FPS:.2f}\t{' / '.join(L)}\n")
    b, lab, nc = pack(S); print('묶음', len(b), '한도', hook.LIMIT - hook.BASE, '글자', nc)
    short = [(k, round((b - a) / FPS, 2), L) for k in S for a, b, L in S[k] if (b - a) / FPS < .35 + .045 * sum(map(len, L))]; print('너무 짧은 쪽', len(short)); [print('  ', x) for x in short[:40]]
    print('폭 최대', max(width(l) for Z in S.values() for q in Z for l in q[2]))
