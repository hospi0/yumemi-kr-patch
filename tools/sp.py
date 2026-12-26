# -*- coding: utf-8 -*-
"""SP/*.DAT · SP.DAT · PAD.DAT 그림: [폭 높이 x y (u16)] [256색 화소] [색표 256×BGR555] 가 이어짐. 화소는 위아래가 뒤집혀 저장됨"""
import struct
from PIL import Image
def parse(d):
    p = 0; out = []
    while p + 8 <= len(d):
        w, h, x, y = struct.unpack_from('>4H', d, p); n = 8 + w * h + 512
        if not (0 < w <= 512 and 0 < h <= 512) or p + n > len(d): break
        out.append((p, w, h, x, y)); p += n
    return out, len(d) - p
def image(d, e):
    p, w, h, x, y = e; px = d[p + 8:p + 8 + w * h]; im = Image.frombytes('P', (w, h), px); pal = []
    for c in struct.unpack_from('>256H', d, p + 8 + w * h): pal += [(c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31]
    im.putpalette(pal); return im
