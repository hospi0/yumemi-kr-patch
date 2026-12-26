# -*- coding: utf-8 -*-
"""자막 훅 기계어. 빈 상위 RAM(BASE~)에 [변수][코드][자료]로 놓이고, A.BIN 의 0 구간(시작 때 게임이 지움)에 실려 있다가 첫 명령에서 복사된다.
 open   : 0x06015A5C 문자 상수(파일 이름→번호) 대신 — r4=파일 이름. 이름표에서 자막 목록을 찾아 둔다.
 vbl    : 0x06014A94 문자 상수(SCL VBlank 처리) 대신 — 원래 처리 뒤 자막 한 토막씩 처리.
 cross  : 0x0601554C 문자 상수(NBG0→NBG1 겹쳐 넘기기) 대신 — 남은 자막을 지우고 원래 함수로.
 boot   : 0x0601000C 시작 주소 대신 — 자료 복사.
상태 st: 0 쉼 · 1 지우는 중 · 2 그리는 중(안 보임) · 3 보임"""
import struct, sys; sys.path.insert(0, 'tools')
from sh2asm import Asm, R
BASE = 0x060C2000; LIMIT = 0x060FA000; SRC = 0x06020000; BOOT = 0x0601F000
VRAM = 0x25E40000; LINE = 1024; TOP = 184; ROWS = 37          # 자막이 닿는 줄 184~220
GH = 18; GPF = 8; CPF = 10                                     # 글자 칸 높이, 한 화면에 그리는 글자 수, 지우는 줄 수
V = dict(cue=0, t=4, st=8, run=12, gp=16, dst=20, row=24)      # 변수(각 4바이트)
class A(Asm):
    def ldl(s, d, m, n): s.w(0x5000 | R[n] << 8 | R[m] << 4 | d // 4)
    def stl(s, m, d, n): s.w(0x1000 | R[n] << 8 | R[m] << 4 | d // 4)
    def ldw(s, m, n): s.w(0x6001 | R[n] << 8 | R[m] << 4)
    def ldwp(s, m, n): s.w(0x6005 | R[n] << 8 | R[m] << 4)
    def stlr(s, m, n): s.w(0x2002 | R[n] << 8 | R[m] << 4)
    def cmpeqi(s, i): s.w(0x8800 | i & 255)
    def cmpge(s, m, n): s.w(0x3003 | R[n] << 8 | R[m] << 4)
    def rotl(s, n): s.w(0x4004 | R[n] << 8)
    def shll8(s, n): s.w(0x4018 | R[n] << 8)
    def push(s, *q): [s.movl_predec(x, 'r15') for x in q]
    def pop(s, *q): [s.movl_postinc('r15', x) for x in q]
    def bsr(s, lab): s.items.append(('bra', lab)); s.items[-1] = ('bsr', lab)
    def far(s, addr, n='r3'): k = 'k%X' % addr; s.defl(k, addr); s.movl_pc(k, n)
    def assemble(s):                                            # bsr 를 bra 로 조립한 뒤 앞 니블만 바꿈
        it = s.items; idx = []; pos = 0; new = []
        for x in it:
            if x[0] == 'bsr': idx.append(pos); x = ('bra', x[1])
            new.append(x); pos += x[0] != 'label'
        s.items = new; b, n = super().assemble(); b = bytearray(b)
        for i in idx: b[i * 2] = b[i * 2] & 15 | 0xB0
        s.items = it; return bytes(b), n

def helpers(a):
    "작은 함수들: hide(기본 화면 순위로), blank(NBG1 감춤), show(자막을 맨 위로), clrall(띠 전체 지움)"
    a.label('hide'); a.far(0x25F80000, 'r1'); a.defw('w1731', 0x1731); a.defw('w0706', 0x0706); a.defw('w0605', 0x0605); a.movw_pc('w1731', 'r0'); a.movw_pc('w0706', 'r2'); a.movw_pc('w0605', 'r3')
    a.bra('regs'); a.movi(-1, 'r5')
    a.label('blank'); a.far(0x25F80000, 'r1'); a.movw_pc('w1731', 'r0'); a.movw_pc('w0706', 'r2'); a.movi(5, 'r3'); a.bra('regs'); a.movi(-1, 'r5')   # NBG1 안 보이게(그리는 중·지우는 중)
    a.label('show'); a.far(0x25F80000, 'r1'); a.defw('w1631', 0x1631); a.defw('w0705', 0x0705); a.movw_pc('w1631', 'r0'); a.movw_pc('w0605', 'r2'); a.movw_pc('w0705', 'r3'); a.movi(-3, 'r5')
    a.label('regs'); a.defw('wE0', 0xE0); a.movw_pc('wE0', 'r7'); a.add('r7', 'r1'); a.movw_store('r0', 'r1'); a.addi(16, 'r1'); a.movw_store('r2', 'r1'); a.addi(8, 'r1'); a.movw_store('r3', 'r1')
    # 반투명(CCCTL)·색 더하기(CLOFEN): 게임이 정한 값(보관 자리) & r5. 자막이 보일 때만 NBG1 비트(2)를 끔 — 겹쳐 넘긴 뒤 NBG1 이 비율 31(투명)로 남아 자막이 안 보였음(12-26 A02_143)
    a.far(0x060BF420, 'r6'); a.ldw('r6', 'r0'); a.andr('r5', 'r0'); a.addi(-12, 'r1'); a.movw_store('r0', 'r1'); a.addi(34, 'r6'); a.ldw('r6', 'r0'); a.andr('r5', 'r0'); a.addi(36, 'r1'); a.rts(); a.movw_store('r0', 'r1')
    a.label('clrall'); a.far(VRAM + TOP * LINE, 'r1'); a.movi(ROWS, 'r2')
    # clr: r1 = 첫 줄 주소, r2 = 줄 수. 320 화소를 0 으로
    a.label('clr'); a.movi(0, 'r0'); a.defw('w384', LINE)
    a.label('c1'); a.mov('r1', 'r3'); a.movi(40, 'r7')
    a.label('c2')
    for k in range(4): a.stl('r0', k * 4, 'r3')
    a.dt('r7'); a.w(0x8F00 | 0xF9 & 0xFF); a.addi(16, 'r3')       # bf/s c2
    a.movw_pc('w384', 'r3'); a.add('r3', 'r1'); a.dt('r2'); a.bf('c1'); a.rts(); a.nop()

def build(tab, glyph):
    "tab·glyph = 자료 안 주소. 코드 바이트와 라벨 주소를 돌려줌"
    a = A(BASE + 32); a.defl('var', BASE); a.defl('tab', tab)
    # ---- open
    a.label('open'); a.push('r0', 'r1', 'r2', 'r3', 'r4', 'r5', 'r6', 'r7', 'r8'); a.stspr_predec('r15')
    a.movl_pc('var', 'r8'); a.movi(0, 'r0'); a.stlr('r0', 'r8'); a.ldl(V['st'], 'r8', 'r1'); a.stl('r0', V['st'], 'r8')
    a.tst('r1', 'r1'); a.bt('o1'); a.bsr('hide'); a.nop(); a.bsr('clrall'); a.nop()
    a.label('o1'); a.defl('hi', 0x01000000); a.ldl(20, 'r15', 'r4');   # 쌓아 둔 r4(파일 이름)
    a.movl_pc('hi', 'r3'); a.cmphs('r3', 'r4'); a.bt('o9')
    a.mov('r4', 'r3'); a.addi(-24, 'r3'); a.movl_load('r3', 'r3'); a.defl('SOUN', 0x534F554E); a.movl_pc('SOUN', 'r2'); a.cmpeq('r2', 'r3'); a.bt('o9')
    a.movl_load('r4', 'r5'); a.ldl(4, 'r4', 'r6'); a.movl_pc('tab', 'r7')
    a.label('o2'); a.ldl(0, 'r7', 'r0'); a.tst('r0', 'r0'); a.bt('o9'); a.cmpeq('r0', 'r5'); a.bf('o3'); a.ldl(4, 'r7', 'r1'); a.cmpeq('r1', 'r6'); a.bf('o3')
    a.movi(0, 'r0'); a.stl('r0', V['t'], 'r8'); a.stl('r0', V['run'], 'r8'); a.ldl(8, 'r7', 'r0'); a.stlr('r0', 'r8'); a.bra('o9'); a.nop()
    a.label('o3'); a.bra('o2'); a.addi(12, 'r7')
    a.label('o9'); a.ldspr_postinc('r15'); a.pop('r8', 'r7', 'r6', 'r5', 'r4', 'r3', 'r2', 'r1', 'r0'); a.far(0x060AD484, 'r0'); a.jmp('r0'); a.nop()
    # ---- cross
    a.label('cross'); a.stspr_predec('r15'); a.movl_pc('var', 'r4'); a.movi(0, 'r0'); a.stlr('r0', 'r4'); a.ldl(V['st'], 'r4', 'r1'); a.stl('r0', V['st'], 'r4'); a.tst('r1', 'r1'); a.bt('x1'); a.bsr('hide'); a.nop(); a.bsr('clrall'); a.nop()
    a.label('x1'); a.ldspr_postinc('r15'); a.far(0x06014350, 'r3'); a.jmp('r3'); a.nop()
    helpers(a)
    # ---- vbl
    a.label('vbl'); a.stspr_predec('r15'); a.far(0x060B2050, 'r3'); a.jsr('r3'); a.nop(); a.push('r8', 'r9', 'r10', 'r11'); a.movl_pc('var', 'r8')
    a.ldl(V['cue'], 'r8', 'r9'); a.tst('r9', 'r9'); a.bt('v_st')
    # 재생 상태 읽기: [[0x060AA694]]+52+4 가 4 면 재생 중
    a.movi(0, 'r0'); a.far(0x060AA694, 'r1'); a.movl_load('r1', 'r1'); a.tst('r1', 'r1'); a.bt('v_s'); a.movl_load('r1', 'r1'); a.tst('r1', 'r1'); a.bt('v_s'); a.addi(56, 'r1'); a.movl_load('r1', 'r0')     # 정보가 비면 0 = 재생 아님
    a.label('v_s'); a.ldl(V['run'], 'r8', 'r2')
    a.cmpeqi(4); a.bt('v_play'); a.tst('r2', 'r2'); a.bt('v_st')                          # 아직 시작 전
    a.movi(0, 'r0'); a.stl('r0', V['cue'], 'r8'); a.ldl(V['st'], 'r8', 'r0'); a.tst('r0', 'r0'); a.bt('v_st'); a.bra('v_clr'); a.nop()   # 끝남
    a.label('v_play'); a.movi(1, 'r2'); a.stl('r2', V['run'], 'r8'); a.ldl(V['t'], 'r8', 'r3'); a.addi(1, 'r3'); a.stl('r3', V['t'], 'r8')
    a.ldl(V['st'], 'r8', 'r0'); a.tst('r0', 'r0'); a.bf('v_on')
    # 쉼: 시작 시각이 되면 그리기 시작
    a.mov('r9', 'r1'); a.ldwp('r1', 'r2'); a.extuw('r2', 'r2'); a.defl('ffff', 0xFFFF); a.movl_pc('ffff', 'r0'); a.cmpeq('r0', 'r2'); a.bt('v_st'); a.cmpge('r2', 'r3'); a.bf('v_st')
    a.addi(2, 'r1'); a.stl('r1', V['gp'], 'r8'); a.movi(0, 'r0'); a.stl('r0', V['dst'], 'r8'); a.movi(2, 'r0'); a.stl('r0', V['st'], 'r8'); a.bra('v_st'); a.nop()
    a.label('v_on'); a.cmpeqi(1); a.bt('v_st'); a.mov('r9', 'r1'); a.addi(2, 'r1'); a.ldw('r1', 'r2'); a.extuw('r2', 'r2'); a.cmpge('r2', 'r3'); a.bf('v_st')
    # 끝 시각: 다음 자막으로(끝 표시 0xFFFE 다음), 지우기 시작
    a.addi(2, 'r1'); a.defl('fffe', 0xFFFE); a.movl_pc('fffe', 'r0')
    a.label('v_n'); a.ldwp('r1', 'r2'); a.extuw('r2', 'r2'); a.cmpeq('r0', 'r2'); a.bf('v_n'); a.stl('r1', V['cue'], 'r8')
    a.label('v_clr'); a.movi(1, 'r0'); a.stl('r0', V['st'], 'r8'); a.movi(0, 'r0'); a.stl('r0', V['row'], 'r8')
    a.label('v_st'); a.ldl(V['st'], 'r8', 'r0'); a.tst('r0', 'r0'); a.bf('v_s1'); a.bra('v_end'); a.nop(); a.label('v_s1'); a.cmpeqi(1); a.bt('s_clr'); a.cmpeqi(2); a.bt('s_draw')
    a.bsr('show'); a.nop(); a.bra('v_end'); a.nop()
    a.label('s_clr'); a.bsr('blank'); a.nop(); a.ldl(V['row'], 'r8', 'r3'); a.mov('r3', 'r1'); a.shll8('r1'); a.shll2('r1'); a.far(VRAM + TOP * LINE, 'r2'); a.add('r2', 'r1'); a.movi(ROWS, 'r2'); a.sub('r3', 'r2'); a.movi(CPF, 'r0'); a.addi(CPF, 'r3'); a.stl('r3', V['row'], 'r8')
    a.cmpge('r2', 'r0'); a.bt('s_c1'); a.mov('r0', 'r2'); a.bra('s_c2'); a.nop()
    a.label('s_c1'); a.movi(0, 'r0'); a.stl('r0', V['st'], 'r8')                            # 마지막 토막
    a.label('s_c2'); a.bsr('clr'); a.nop(); a.ldl(V['st'], 'r8', 'r0'); a.tst('r0', 'r0'); a.bf('v_end'); a.bsr('hide'); a.nop(); a.bra('v_end'); a.nop()
    # 그리기: GPF 글자씩. gp = 글자 줄기, dst = 지금 칸 주소
    a.label('s_draw'); a.bsr('blank'); a.nop(); a.push('r12', 'r13', 'r14'); a.movi(GPF, 'r14'); a.ldl(V['gp'], 'r8', 'r9'); a.ldl(V['dst'], 'r8', 'r10')
    a.label('d1'); a.ldwp('r9', 'r1'); a.extuw('r1', 'r1'); a.movl_pc('fffe', 'r0'); a.cmpeq('r0', 'r1'); a.bt('d_done')
    a.defw('w3f', 0x3FFF); a.movw_pc('w3f', 'r0'); a.cmphi('r0', 'r1'); a.bf('d_g')
    a.andr('r0', 'r1'); a.shll2('r1'); a.shll2('r1'); a.far(VRAM, 'r10'); a.add('r1', 'r10'); a.bra('d1'); a.nop()    # 0x4000|값 = 새 위치(16바이트 단위)
    a.label('d_g'); a.mov('r1', 'r2'); a.shll2('r2'); a.shll('r2'); a.add('r1', 'r2'); a.shll2('r2'); a.shll('r2')     # ×9 ×8 = ×72 (18줄×4)
    a.far(glyph, 'r11'); a.add('r2', 'r11'); a.mov('r10', 'r12'); a.movi(GH, 'r13')
    a.label('g1'); a.movl_postinc('r11', 'r2'); a.mov('r12', 'r3')
    a.label('g2'); a.tst('r2', 'r2'); a.bt('g5'); a.rotl('r2'); a.rotl('r2'); a.mov('r2', 'r0'); a.andi(3); a.sub('r0', 'r2'); a.tst('r0', 'r0'); a.bt('g3')   # 뽑은 화소는 빼서 남은 게 0 이면 줄 끝
    a.cmpeqi(1); a.bt('gb'); a.movi(-1, 'r1'); a.bra('g4'); a.nop()
    a.label('gb'); a.ldw('r3', 'r1'); a.movi(-1, 'r0'); a.cmpeq('r0', 'r1'); a.bt('g3'); a.defl('black', 0x8000); a.movl_pc('black', 'r1')
    a.label('g4'); a.movw_store('r1', 'r3')
    a.label('g3'); a.bra('g2'); a.addi(2, 'r3')
    a.label('g5'); a.movw_pc('w384', 'r0'); a.add('r0', 'r12'); a.dt('r13'); a.bf('g1')
    a.ldwp('r9', 'r1'); a.add('r1', 'r10'); a.dt('r14'); a.bf('d1'); a.stl('r9', V['gp'], 'r8'); a.stl('r10', V['dst'], 'r8'); a.bra('d_out'); a.nop()
    a.label('d_done'); a.movi(3, 'r0'); a.stl('r0', V['st'], 'r8')
    a.label('d_out'); a.pop('r14', 'r13', 'r12')
    a.label('v_end'); a.pop('r11', 'r10', 'r9', 'r8'); a.ldspr_postinc('r15'); a.rts(); a.nop()
    code, n = a.assemble(); return code, a.labels
def boot(size):
    a = A(BOOT); a.far(SRC, 'r1'); a.far(BASE, 'r2'); a.defl('n', (size + 3) // 4); a.movl_pc('n', 'r3')
    a.far(SRC + 32, 'r0'); a.movl_load('r0', 'r0'); a.tst('r0', 'r0'); a.bt('go')     # 이미 지워진 뒤 다시 들어오면 복사하지 않음
    a.label('b'); a.movl_postinc('r1', 'r0'); a.stlr('r0', 'r2'); a.dt('r3'); a.w(0x8FFB); a.addi(4, 'r2')
    a.label('go'); a.far(0x06010014, 'r0'); a.jmp('r0'); a.nop(); return a.assemble()[0]
HOOK = {0x06015A5C: (0x060AD484, 'open'), 0x06014A94: (0x060B2050, 'vbl'), 0x0601554C: (0x06014350, 'cross')}
