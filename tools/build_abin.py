# -*- coding: utf-8 -*-
"""A.BIN 에 자막 묶음·훅 넣기 → work/kr/A.BIN (크기 그대로)"""
import sys, struct, os; sys.path.insert(0, 'tools')
import hook, subs
def make():
    A = bytearray(open('work/orig/A.BIN', 'rb').read()); S, err = subs.load(); assert not err, err; pk, lab, _ = subs.pack(S); o = lambda a: a - 0x06010000
    b = hook.boot(len(pk)); assert not any(A[o(hook.BOOT):o(hook.SRC) + len(pk) + 4]) and o(hook.SRC) + len(pk) < o(0x060AC82C) and hook.BOOT > 0x0601E9A8, '0 구간 아님'
    A[o(hook.BOOT):o(hook.BOOT) + len(b)] = b; A[o(hook.SRC):o(hook.SRC) + len(pk)] = pk
    for a, (old, n) in {**hook.HOOK, 0x0601000C: (0x06010014, None)}.items():
        assert struct.unpack_from('>I', A, o(a))[0] == old, hex(a); struct.pack_into('>I', A, o(a), lab[n] if n else hook.BOOT)
    return bytes(A)
if __name__ == '__main__': os.makedirs('work/kr', exist_ok=True); open('work/kr/A.BIN', 'wb').write(make()); print('A.BIN 씀')
