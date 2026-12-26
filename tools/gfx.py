# -*- coding: utf-8 -*-
"""그림 한글화 원화: 제목 로고(동영상·정지), 저장 안내 10장, 전생의 구슬 → work/gfx/*.npy, 미리보기/"""
import sys, os; sys.path.insert(0, 'tools')
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import ndcv as nd
MJ = 'C:/claude/utils/font/nanum-myeongjo/NanumMyeongjoExtraBold.ttf'; MJB = 'C:/claude/utils/font/nanum-myeongjo/NanumMyeongjoBold.ttf'
TITLE, SUB = '진설 · 유메미 저택', '문 저편에 누군가가 · · ·'; S = 4
def text(t, font, size, cx, cy, slant=.22, sx=1.0, bold=0, shape=(200, 320), gap=0, sp=1.0):
    "4배로 그린 기울임 글자(참·거짓). (cx, cy) = 가운데"
    f = ImageFont.truetype(font, size * S); w = int(sum(f.getlength(c) + gap * S for c in t)) + 80; h = size * S * 2; im = Image.new('L', (w, h)); d = ImageDraw.Draw(im); x = 40
    for c in t: d.text((x, h // 2), c, font=f, fill=255, anchor='lm', stroke_width=bold, stroke_fill=255); x += f.getlength(c) * (sp if c == ' ' else 1) + gap * S
    im = im.transform((int(w * sx) + h, h), Image.AFFINE, (1 / sx, slant / sx, -slant * h / 2 / sx - 0 * w, 0, 1, 0), Image.BICUBIC); b = im.getbbox(); im = im.crop(b)
    o = Image.new('L', (shape[1] * S, shape[0] * S)); o.paste(im, (round(cx * S - im.width / 2), round(cy * S - im.height / 2))); return np.array(o) > 127
def classes(m, scale, n): 
    "거리 띠별 넓이 비율: 0 = 글자, 1.. = 바깥 1px 띠"
    d = nd.distance_transform_edt(~m) / scale; L = [m] + [(d > k) & (d <= k + 1) & ~m for k in range(n)]
    return [l.reshape(l.shape[0] // scale, scale, l.shape[1] // scale, scale).mean((1, 3)) for l in L]
def nblur(v, w, s):
    n = nd.gaussian_filter(w.astype(float), s, truncate=6); return np.stack([nd.gaussian_filter(v[..., c] * w, s, truncate=6) for c in range(v.shape[2])], -1) / np.maximum(n, 1e-9)[..., None]
def relight(fr, bg, og, kr, zone, sig):
    "원래 글자 띠의 (화면−배경) 색을 이어받아 한글 글자에 입힘"
    D = fr - bg; out = np.where(zone[..., None], bg, fr).astype(float)
    for o, k in zip(og, kr):
        w = o * (o > .5)
        if w.sum() > 5: out += k[..., None] * nblur(D, w, sig)
    return out.clip(0, 255)
def title():
    a = np.memmap('work/logo/all.rgb', 'u1', 'r').reshape(-1, 200, 320, 3); F = a[300:600].astype(float); at = lambda i: F[i - 300]
    # 흰 달·밤하늘 깨끗한 판: 달 안 = 밝은 쪽, 밖 = 어두운 쪽(구름 뺌)
    P = F[:70]; yy, xx = np.mgrid[:200, :320]; moon = ((xx - 159.5) / 70.3) ** 2 + ((yy - 99.7) / 68) ** 2 < 1; lum = P.sum(3); o = np.argsort(lum, 0); hi = np.take_along_axis(P, np.broadcast_to(o[60:67, ..., None], (7, 200, 320, 3)), 0).mean(0); lo = np.take_along_axis(P, np.broadcast_to(o[4:12, ..., None], (8, 200, 320, 3)), 0).mean(0); W = np.where(moon[..., None], hi, lo)
    f = at(516); box = (yy > 60) & (yy < 118) & (xx > 20) & (xx < 294); f0 = at(398)
    face = box & (f[..., 0] - f[..., 1] > 90) & (f0.min(2) > 120) & (f0[..., 0] - f0[..., 1] < 110); 
    sbox = (yy > 121) & (yy < 144) & (xx > 58) & (xx < 258); s = at(516); sface = sbox & (s.min(2) > 225)
    # 달 자체 붉은 얼룩 빼기: 테두리(흰)로 둘러싸인 것만 → 516에서 바로 곁 3px 안에 아주 밝은 점
    bright = nd.binary_dilation(f.min(2) > 215, iterations=2); face &= bright
    return F, W, moon, face, sface, box, sbox, yy, xx
def bgfit(fr, W, moon, keep):
    "흰 달 판 → 이 장면의 배경: 달 안·밖 따로 2차식 맞춤 + 남은 차이는 부드럽게"
    B = np.zeros_like(fr); X = np.stack([np.ones(W.shape[:2]), W[..., 0], W[..., 1], W[..., 2], W[..., 0] ** 2 / 255, W[..., 2] ** 2 / 255], -1); inner = moon
    for r in (inner, ~inner):
        k = keep & r; c, *_ = np.linalg.lstsq(X[k], fr[k], rcond=None); B[r] = X[r] @ c
    R = fr - B; out = B.copy()
    for r in (inner, ~inner): out += nblur(R, (keep & r).astype(float), 5) * r[..., None]
    return out.clip(0, 255)
def fit(m, x0, x1, y0, y1):
    "4배 글자 그림을 정해진 자리(원래 글자 자리)에 꽉 맞춤"
    ys, xs = np.where(m); im = Image.fromarray(m[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype('u1') * 255).resize(((x1 - x0) * S, (y1 - y0) * S), 3); o = Image.new('L', (320 * S, 200 * S)); o.paste(im, (int(x0 * S), int(y0 * S))); return np.array(o) > 127
def make_title():
    F, W, moon, face, sface, box, sbox, yy, xx = title(); N = 6; ys, xs = np.where(face); print('글자 자리', xs.min(), xs.max(), ys.min(), ys.max(), [int(v) for v in (np.where(sface)[1].min(), np.where(sface)[1].max(), np.where(sface)[0].min(), np.where(sface)[0].max())])
    og = [c > .5 for c in classes(face, 1, N)]; so = [c > .5 for c in classes(sface, 1, 2)]; kf = fit(text(TITLE, MJ, 40, 160, 90, .2, .8, 2, gap=-2, sp=.62), 28, 289, 67, 113); ks = fit(text(SUB, MJ, 18, 160, 132, .2, .95, 1, gap=0), 62, 254, 124, 142); kr = classes(kf, S, N); sk = classes(ks, S, 2)
    near = nd.binary_dilation(face, iterations=6); hard = nd.binary_dilation(nd.binary_closing(near, iterations=3), iterations=1); hs = nd.binary_dilation(sface, iterations=3); keep = ~(hard | hs); out = {}
    core = face & ~nd.binary_dilation(~face); og2 = [core * 1. + face * .03, og[2] * 1. + og[1] * .1, og[2] * 1. + og[1] * .1]
    W1 = np.where(hard[..., None], bgfit(F[97], W, moon, ~hard), F[97]); q = np.median(F[215:219], 0); W2 = np.where((hard | hs)[..., None], bgfit(q, W1, moon, keep), q)
    def bgof(i): return bgfit(F[i - 300], W2 if i >= 418 else W1, moon, keep if i >= 424 else ~hard)
    def layers(i, bg):
        "이 장면의 글자 띠별 색(불투명 0·1·2) 과 빛무리(더하기 3~)"
        fr = F[i - 300]; C = [nblur(fr, o, 5) for o in og2]; G = []
        for o in og[3:]:
            g = np.zeros_like(fr)
            for r in (moon, ~moon): g += nblur(fr - bg, (o & r).astype(float), 8) * r[..., None]
            G.append(g)
        return C, G
    def comp(i, C, G, al):
        fr = F[i - 300]; bg = bgof(i); r = np.where(hard[..., None], bg, fr)
        if i >= 424: r = np.where(hs[..., None], bg, r)
        base = r.copy(); cov = sum(kr[:3])[..., None]; r = base * (1 - al * cov) + al * sum(k[..., None] * c for k, c in zip(kr[:3], C)) + al * sum(k[..., None] * g for k, g in zip(kr[3:], G))
        if i >= 424:
            w = ((fr - bg).sum(2) * (720 - bg.sum(2)) * so[0])[..., None]; q = ((720 - bg.sum(2)) ** 2 * so[0])[..., None]; a = np.clip(nd.gaussian_filter(w[..., 0], 9) / np.maximum(nd.gaussian_filter(q[..., 0], 9), 1e-6), 0, 1); a = np.clip((a - .06) / .84, 0, 1) if i >= 428 else a * 0
            sh = np.clip(nd.gaussian_filter(np.roll(sk[0], (1, 1), (0, 1)), .7), 0, 1); r *= 1 - (.75 * a * sh)[..., None]; k = (a * sk[0])[..., None]; r = r * (1 - k) + 246 * k
        return r.clip(0, 255), bg
    def alpha(i, C):
        bg = bgof(i); m = og[0] | og[1] | og[2]; L = sum(c * o[..., None] for c, o in zip(C, og[:3])); x = (L - bg)[m]; y = (F[i - 300] - bg)[m]; return float(np.clip((x * y).sum() / (x * x).sum(), 0, 1))
    r0 = layers(397, bgof(397)); r1 = layers(516, bgof(516)); A = {}
    for i in range(368, 397): A[i] = alpha(i, r0[0])
    for i in range(517, 600): A[i] = alpha(i, r1[0])
    q0, q1 = alpha(397, r0[0]), alpha(516, r1[0]); A = {i: min(1, v / (q0 if i < 400 else q1)) for i, v in A.items()}     # 끊김 없이 1 로 이어지게
    print('나타남', [round(A[i], 2) for i in range(368, 397)]); print('사라짐', [round(A[i], 2) for i in range(517, 585, 2)])
    for i in range(368, 600):
        if A.get(i, 1) < .03 or i > 575: out[i] = F[i - 300]; continue
        out[i], _ = comp(i, *(r0 if i < 397 else r1 if i > 516 else layers(i, bgof(i))), A.get(i, 1))
    Image.fromarray(np.hstack([W1, bgof(516)]).round().astype('u1')).resize((1920, 600), 0).save('work/view/plate.png'); return F, out, face
def make_still():
    s = np.array(Image.open('work/logo/still.png').convert('RGB')).astype(float); yy, xx = np.mgrid[:200, :320]
    f = (yy > 69) & (yy < 104) & (xx > 72) & (xx < 246) & (s.min(2) > 125) & ~((yy > 93) & (xx > 240)); sf = (yy > 106) & (yy < 123) & (xx > 94) & (xx < 224) & (s.min(2) > 150)
    og, so = classes(f, 1, 4), classes(sf, 1, 1); kf = fit(text(TITLE, MJ, 28, 160, 87, .2, .8, 0, gap=-1, sp=.62), 75, 241, 72, 101); ks = fit(text(SUB, MJB, 16, 160, 114.5, .2, .95, 1), 97, 221, 107, 122); kr, sk = classes(kf, S, 4), classes(ks, S, 1)
    tm = (yy > 92) & (xx > 241); z = nd.binary_dilation(f, iterations=5) & ~tm | (yy > 71) & (yy < 105) & (xx > 72) & (xx < 246) & ~tm; hs = nd.binary_dilation(sf, iterations=2) | (yy > 106) & (yy < 123) & (xx > 94) & (xx < 224)
    bg = s.copy(); keep = ~(z | hs); fill = nblur(s, keep.astype(float), 2.0); fill[(yy > 77)] *= .0; near = (yy < 72)[..., None]; bg = np.where((z | hs)[..., None], fill * near, s)
    r = relight(s, bg, og, kr, z, 6); r2 = relight(r, bg, so, [np.zeros_like(x) for x in sk], hs, 6); D = 238.
    r2 = r2 * (1 - sk[0][..., None]) + D * sk[0][..., None]; r2[tm & (yy < 104)] = s[tm & (yy < 104)]; return s, r2
BK = {0: [('사용할 백업 메모리를 선택해 주세요.', 18, 160, 67), ('본체 백업 메모리', 15, 83, 102.5), ('파워 메모리', 15, 83, 126.5)],
      2: [('기록을 저장할 수 있는', 19, 160, 67), ('백업 메모리가 없습니다.', 19, 160, 95)],
      3: [('본체 백업 메모리의 빈 용량이 부족합니다.', 17, 160, 68), ('게임을 기록하려면 48블록이 필요합니다.', 17, 160, 97)],
      4: [('파워 메모리의 빈 용량이 부족합니다.', 17, 160, 68), ('게임을 기록하려면 48블록이 필요합니다.', 17, 160, 97)],
      5: [('그대로 계속하기', 15, 83, 79.5), ('멀티플레이어 화면으로 돌아가기', 15, 83, 106.5)],
      7: [('본체 백업 메모리가', 20, 160, 75), ('준비되지 않았습니다.', 20, 160, 109)], 8: [('파워 메모리가', 20, 160, 75), ('준비되지 않았습니다.', 20, 160, 109)],
      9: [('저장 데이터 관리 화면에서', 19, 160, 67), ('모든 기록을 지워 주세요.', 19, 160, 96), ('（초기화해 주세요.）', 14, 160, 125)]}
BK[1] = BK[0]; BK[6] = BK[5]
def make_backup():
    O = [np.array(Image.open(f'work/bk{i}.png').convert('RGB')).astype(float) for i in range(10)]; A = np.stack(O); o = np.sort(A.sum(3), 0); ix = np.argsort(A.sum(3), 0); plate = np.take_along_axis(A, np.broadcast_to(ix[0:1, ..., None], (1, 200, 320, 3)), 0).mean(0); R = []
    for i in range(10):
        r = plate.copy(); k = np.zeros((200, 320))
        for t, sz, x, y in BK[i]:
            m = text(t, MJ, sz, 160, y, .2, .95, 1)
            if x == 83: xs = np.where(m.any(0))[0]; m = np.roll(m, 83 * S - xs[0], 1)
            k = np.maximum(k, classes(m, S, 1)[0])
        if i in (0, 1, 5, 6):
            red = (O[i][..., 0] - O[i][..., 1] > 90); red[:, 85:] = 0; ys, xs = np.where(red); s = slice(ys.min() - 6, ys.max() + 7), slice(max(xs.min() - 6, 0), min(xs.max() + 6, 82)); r[s] = O[i][s]
        sh = nd.gaussian_filter(k, .8)[..., None]; r *= 1 - .6 * sh; R.append((r * (1 - k[..., None]) + 244 * k[..., None]).clip(0, 255))
    return O, R
if __name__ == '__main__':
    os.makedirs('work/gfx', exist_ok=True); os.makedirs('미리보기', exist_ok=True); I = lambda v: Image.fromarray(np.asarray(v).round().astype('u1'))
    if 'title' in sys.argv or len(sys.argv) < 2:
        F, out, face = make_title(); np.save('work/gfx/title.npy', np.stack([out[i] for i in range(368, 600)]).round().astype('u1')); K = (376, 384, 398, 412, 418, 424, 430, 434, 450, 462, 480, 516, 540, 552)
        W = Image.new('RGB', (1940, 7 * 410 // 1))
        for n, i in enumerate(K): W.paste(I(np.hstack([F[i - 300], out[i]])).crop((0, 30, 640, 160)).resize((960, 195), 1), (n % 2 * 970, n // 2 * 205))
        W.crop((0, 0, 1940, 1435)).save('미리보기/제목_동영상_비교.png'); I(np.vstack([F[216], out[516]])[..., :]).resize((1280, 1600), 0).crop((0, 200, 1280, 1400)).save('미리보기/제목_동영상_4배.png')
    if 'still' in sys.argv or len(sys.argv) < 2: s, r = make_still(); np.save('work/gfx/still.npy', r.round().astype('u1')); I(np.vstack([s[50:130], r[50:130]])).resize((1280, 640), 0).save('미리보기/제목_정지_4배.png')
    if 'backup' in sys.argv or len(sys.argv) < 2:
        O, R = make_backup(); np.save('work/gfx/backup.npy', np.stack(R).round().astype('u1')); W = Image.new('RGB', (1300, 2050)); [W.paste(I(r).resize((640, 400), 1), (i % 2 * 650, i // 2 * 410)) for i, r in enumerate(R)]; W.save('미리보기/저장안내_10장.png')
