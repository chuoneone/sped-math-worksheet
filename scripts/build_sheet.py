# -*- coding: utf-8 -*-
"""數題數題：讀一份 JSON，產出學生版與教師版 Word。用法：python build_sheet.py 題目.json --out 資料夾 [--force]
每一題、每一行先驗算，5 題結構要相同；有一處不對就停，不出檔。格式見 SKILL.md。"""
import argparse, json, os, re, sys
from fractions import Fraction as F
from math import gcd, ceil as math_ceil
from xml.sax.saxutils import escape
from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL, WD_LINE_SPACING as LS
from docx.oxml import parse_xml
from docx.oxml.ns import qn, nsdecls
sys.stdout.reconfigure(encoding='utf-8')
KAI, RED, GRAY = '標楷體', 'DC2626', 'CBD5E1'
CREDIT = '米克師 數題數題｜spedmix.com'
OPS = '+-−×÷='
BL = re.compile(r'\[([^\[\]#]+)#(\d+)\]')
def die(s): sys.exit('✗ ' + s)

# ───────── 驗算 ─────────
def plain(s): return BL.sub(r'\1', s)
def py(s):
    s = plain(s).replace(' ', '').replace('−', '-').replace('÷', '/').replace('×', '*')
    s = re.sub(r'<([^<>^]+)\^([^<>^]+)>', r'((\1)**(\2))', s)
    while True:
        t = re.sub(r'\|([^|]+)\|', r'A(\1)', s)
        t = re.sub(r'(\d+)\{(\d+)/(\d+)\}', r'(\1+\2/\3)', t)
        t = re.sub(r'\{([^{}/]*)/([^{}/]*)\}', r'((\1)/(\2))', t)
        if t == s: break
        s = t
    s = re.sub(r'(?<=[\dx)])(?=[x(√A])', '*', s).replace('√', 'R')
    return re.sub(r'\d+(\.\d+)?', lambda m: "F('%s')" % m[0], s)
def ev(s, x=0):
    e = py(s)
    if re.search(r"[^\dx.()+\-*/'FAR]", e): die('算式裡有看不懂的字：' + plain(s))   # 只收算式，不執行別的東西
    return eval(e, {'__builtins__': {}, 'F': F, 'A': abs, 'x': F(x), 'R': lambda v: float(v) ** .5})
def same(a, b): return a == b if isinstance(a, F) and isinstance(b, F) else abs(float(a) - float(b)) < 1e-9
def sol(s):
    if s.count('=') != 1: die('方程式一行只能有一個等號：' + plain(s))
    l, r = s.split('='); g = lambda v: ev(l, v) - ev(r, v); n, k = g(0), g(1) - g(0)
    if g(2) != n + 2*k or not k: die('不是一元一次方程式，或沒有唯一解：' + plain(s))
    return -n / k
def is_text(s): return s.startswith('答')
def verify(L):
    kind, P = L['kind'], L['problems']; seen = set(); shape = None
    for i, p in enumerate(P, 1):
        q = re.findall(r'\$([^$]+)\$', p['q']); ls = p['lines']; at = '第 %d 題' % i
        for s in q + ls:
            if s.count('[') != len(BL.findall(s)): die(at + ' 空格要寫成 [答案#排名]：' + s)
        try:
            if kind == '方程式':
                v = [sol(s) for s in q + ls]
                for s, x in zip(q + ls, v):
                    if x != v[0]: die('%s 這一行不對：%s（解應為 %s，算出 %s）' % (at, plain(s), v[0], x))
                if plain(ls[-1]).replace(' ', '').split('=')[0] != 'x': die(at + ' 最後一行要是 x=答案')
            elif kind == '算式':
                v = [ev(s.lstrip('= ')) for s in q + ls]
                for s, x in zip(q + ls, v):
                    if not same(x, v[0]): die('%s 這一行不對：%s（應為 %s，算出 %s）' % (at, plain(s), v[0], x))
            else:   # 應用題：每一行自己成立
                for s in ls:
                    if is_text(s): continue
                    v = [ev(t) for t in s.split('=')]
                    if len(v) < 2 or not all(same(v[0], x) for x in v): die('%s 這一行不成立：%s' % (at, plain(s)))
        except SystemExit: raise
        except Exception as e: die('%s 算不出來：%s' % (at, e))
        for a, b in re.findall(r'\{(\d+)/(\d+)\}', plain(ls[-1])):
            if gcd(int(a), int(b)) > 1 or b == '1': die(at + ' 答案沒有約到最簡：' + plain(ls[-1]))
        sh = [re.sub(r'\d+(\.\d+)?', 'n', BL.sub(lambda m: '[' + m[1].lstrip('-') + '@' + 'r'*int(m[2]) + ']', s)) for s in q + ls]
        if shape is None: shape = sh
        elif sh != shape: die('%s 的寫法或挖空排名和第 1 題不同：\n  第 1 題 %s\n  這一題 %s' % (at, shape, sh))
        k = p['q'].replace(' ', '')
        if k in seen: die(at + ' 和前面重複')
        seen.add(k)
    rk = sorted({int(r) for s in P[0]['lines'] for _, r in BL.findall(s)})
    if rk != list(range(1, len(rk) + 1)) or not rk: die('排名要從 1 開始連續不跳號，現在是 %s' % rk)
    for i, p in enumerate(P, 1):   # 同一個中間結果不可一處挖空、另一處印出來
        nums = lambda t: set(re.findall(r'\d+(?:\.\d+)?', t)); given = nums(p['q']); body = '\n'.join(p['lines'])
        for h in rk:
            hid = {n for t, r in BL.findall(body) if int(r) <= h for n in nums(t)}
            leak = (hid - given) & nums(BL.sub(lambda m: '□' if int(m[2]) <= h else m[1], body))
            if leak: die('第 %d 題露答案：%s 挖空了，別行卻印得出來。同一個數字每次出現都要挖、用同一個排名（湊巧同數字就換題目數字）' % (i, '、'.join(sorted(leak))))
    last = [int(r) for _, r in BL.findall(P[0]['lines'][-1])]
    if 1 not in last: die('排名第 1 要是最後一行的答案')
    print('✓ 驗算通過：%d 題、每題 %d 行，結構相同' % (len(P), len(P[0]['lines'])))
    return len(rk)

# ───────── 算式（Word 原生公式，直立不斜體）─────────
M = 'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" ' + nsdecls('w')
def mrun(t, z, extra='', bdr=False):   # rPr 子元素順序：b → noProof → color → sz → bdr
    return ('<m:r><m:rPr><m:nor/></m:rPr><w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math" w:eastAsia="%s"/>%s<w:sz w:val="%d"/><w:szCs w:val="%d"/>%s</w:rPr><m:t xml:space="preserve">%s</m:t></m:r>'
            % (KAI, extra, z, z, '<w:bdr w:val="dashed" w:sz="6" w:space="0" w:color="%s"/>' % GRAY if bdr else '', escape(t)))
def spaced(t):   # 二元運算符號兩邊留空，負號不留
    t = t.replace('-', '−').replace(' ', ''); out = ''
    for i, c in enumerate(t):
        out += '\u2005%s\u2005' % c if c in '×÷=+' or (c == '−' and i and t[i-1] not in '(+−×÷=|/') else c
    return out
def end(s, i):
    a, b = s[i], {'{': '}', '[': ']', '<': '>', '(': ')'}[s[i]]; k, j = 1, i
    while k: j += 1; k += (s[j] == a) - (s[j] == b)
    return j
def omml(s, z, hide, teacher, frac=False, extra=''):
    s = s.replace('−', '-'); out = buf = ''; i = 0
    def flush():
        nonlocal out, buf
        if buf:
            t = spaced(buf)
            if out and buf[0] == '-' : t = '\u2005−\u2005' + spaced(buf[1:])   # 前面是分數或格子：這是減號
            out += mrun(t, z, extra); buf = ''
    while i < len(s):
        c = s[i]
        if c == '[':
            flush(); j = end(s, i); t, r = BL.fullmatch(s[i:j+1]).groups()
            if int(r) > hide: out += omml(t, z, hide, teacher, frac, extra) if t not in OPS else mrun('\u2005%s\u2005' % t.replace('-', '−'), z, extra)
            elif t in OPS: out += mrun('\u2005%s\u2005' % t.replace('-', '−'), z, '<w:b/><w:color w:val="%s"/>' % RED) if teacher else mrun('◯', z + 8, '<w:color w:val="94A3B8"/>')
            elif '{' in t or '√' in t or '<' in t:   # 答案本身是分數、根號：Word 只能畫實線框，改成上下各一格或整格淺灰框
                m = re.fullmatch(r'(-?\d*)\{([^{}/]+)/([^{}/]+)\}', t)
                if m: out += omml('%s{[%s#%s]/[%s#%s]}' % ('[%s#%s]' % (m[1], r) if m[1] else '', m[2], r, m[3], r), z, hide, teacher, frac, extra)
                else: die('空格裡不要放整個根號或次方，只挖裡面的數字：' + t)
            else: out += mrun('\u00a0%s\u00a0' % (t.replace('-', '−') if teacher else '０' if frac else '００'), z + 22 if frac and not teacher else z, '<w:b/><w:noProof/><w:color w:val="%s"/>' % RED if teacher else '<w:noProof/><w:color w:val="FFFFFF"/>', True)
            i = j
        elif c == '{':
            flush(); j = end(s, i); u, d = s[i+1:j].rsplit('/', 1)
            out += '<m:f><m:num>%s</m:num><m:den>%s</m:den></m:f>' % (omml(u, z, hide, teacher, True, extra), omml(d, z, hide, teacher, True, extra)); i = j
        elif c == '<':
            flush(); j = end(s, i); u, d = s[i+1:j].rsplit('^', 1)
            out += '<m:sSup><m:e>%s</m:e><m:sup>%s</m:sup></m:sSup>' % (omml(u, z, hide, teacher, frac, extra), omml(d, z, hide, teacher, True, extra)); i = j
        elif c == '√':
            flush(); j = end(s, i+1)
            out += '<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>%s</m:e></m:rad>' % omml(s[i+2:j], z, hide, teacher, frac, extra); i = j
        elif c == '|':   # 絕對值用定界符號，直線字元會看成數字 1
            flush(); j = s.index('|', i+1)
            out += '<m:d><m:dPr><m:begChr m:val="|"/><m:endChr m:val="|"/></m:dPr><m:e>%s</m:e></m:d>' % omml(s[i+1:j], z, hide, teacher, frac, extra); i = j
        else: buf += c
        i += 1
    flush(); return out
def wrun(p, t, z, extra='', bdr=False):
    p._element.append(parse_xml('<w:r %s><w:rPr><w:rFonts w:ascii="Cambria" w:hAnsi="Cambria" w:eastAsia="%s"/>%s<w:sz w:val="%d"/><w:szCs w:val="%d"/>%s</w:rPr><w:t xml:space="preserve">%s</w:t></w:r>'
        % (nsdecls('w'), KAI, extra, z, z, '<w:bdr w:val="dashed" w:sz="6" w:space="0" w:color="%s"/>' % GRAY if bdr else '', escape(t))))
def math(p, s, z, hide, teacher):
    """只有分數、次方、根號、絕對值用 Word 公式；其餘用一般文字，虛線框才夠高，相鄰的格子也不會連成一框。"""
    s = s.replace('−', '-').replace(' ', '')
    s = re.sub(r'\[(-?\d*)\{([^{}/]+)/([^{}/]+)\}#(\d+)\]', lambda m: ('[%s#%s]' % (m[1], m[4]) if m[1] else '') + '{[%s#%s]/[%s#%s]}' % (m[2], m[4], m[3], m[4]), s)
    i, prev = 0, ''
    while i < len(s):
        c = s[i]
        if c == '[':
            j = end(s, i); t, r = BL.fullmatch(s[i:j+1]).groups(); show = t.replace('-', '−')
            if int(r) > hide: wrun(p, '\u2005%s\u2005' % show if t in OPS else show, z)
            elif t in OPS: wrun(p, '\u2005%s\u2005' % show, z, '<w:b/><w:color w:val="%s"/>' % RED) if teacher else wrun(p, '◯', z + 8, '<w:color w:val="94A3B8"/>')
            else: wrun(p, '\u00a0%s\u00a0' % (show if teacher else '００'), z, '<w:b/><w:noProof/><w:color w:val="%s"/>' % RED if teacher else '<w:noProof/><w:color w:val="FFFFFF"/>', True)
        elif c in '{<√|':
            j = s.index('|', i+1) if c == '|' else end(s, i+1 if c == '√' else i)
            p._element.append(parse_xml('<m:oMath %s>%s</m:oMath>' % (M, omml(s[i:j+1], z + (12 if c == '{' else 0), hide, teacher))))
        else:
            j = i
            while j + 1 < len(s) and s[j+1] not in '[{<√|': j += 1
            t = s[i:j+1]
            wrun(p, '\u2005−\u2005' + spaced(t[1:]) if t[0] == '-' and prev and prev not in '(+-×÷=' else spaced(t), z)
        prev = s[j] if c != '[' or t not in OPS else '+'; i = j + 1

# ───────── 版面─────────
def txt(p, s, size=14, bold=False, color=None, font=KAI):
    r = p.add_run(s); r.font.size = Pt(size); r.font.bold = bold; r.font.name = font
    f = r._element.get_or_add_rPr().get_or_add_rFonts()
    for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'): f.set(qn(a), font)
    if color: r.font.color.rgb = RGBColor.from_string(color)
    return r
def line(p, side, val, sz, col, space): p._element.get_or_add_pPr().insert_element_before(parse_xml('<w:pBdr %s><w:%s w:val="%s" w:sz="%d" w:space="%d" w:color="%s"/></w:pBdr>' % (nsdecls('w'), side, val, sz, space, col)), 'w:shd', 'w:tabs', 'w:suppressAutoHyphens', 'w:spacing', 'w:ind', 'w:jc')
def para(d, before=0, after=0, keep=False, left=0):
    p = d.add_paragraph(); f = p.paragraph_format; f.space_before, f.space_after = Pt(before), Pt(after); f.keep_with_next = keep; f.keep_together = True; f.left_indent = Mm(left); return p
def mixed(p, s, hide, teacher, z):   # $…$ 是算式，其餘是文字
    for i, t in enumerate(s.split('$')):
        if i % 2: math(p, t, z, hide, teacher)
        elif t: wrun(p, t, 28)
def build(L, n, teacher, path):
    d = Document(); s = d.sections[0]; s.page_width, s.page_height = Mm(210), Mm(297)
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Mm(15)
    p = para(d, after=4); p.alignment = AL.CENTER; txt(p, L['title'] + ('（教師版）' if teacher else ''), 18, True)
    p = para(d, after=10); txt(p, '題型：%s　　班級：＿＿＿　座號：＿＿　姓名：＿＿＿＿＿' % L['type'], 12); line(p, 'bottom', 'single', 12, '111827', 4)
    N = len(L['problems']); tall = lambda t: 2 if '{' in t else 1
    units = sum(tall(t) for q in L['problems'] for t in q['lines']) + sum(max(tall(q['q']), -(-len(q['q']) // 38)) for q in L['problems'])
    two = units > 22; per = math_ceil(N / math_ceil(units / 20)) if two else N   # 一頁排不下就平均分頁，行距也放寬
    for i, q in enumerate(L['problems']):
        hide = n if N == 1 else math_ceil(1 + (n - 1) * i / (N - 1))
        cut = i > 0 and i % per == 0; p = para(d, 0 if not i or cut else 20 if two else 10, 8 if two else 5, True); p.paragraph_format.page_break_before = cut; txt(p, '%d. ' % (i+1), 14, True); mixed(p, q['q'], 0, False, 30)
        for k, t in enumerate(q['lines']):
            last = k == len(q['lines']) - 1; p = para(d, 0, 9 if two else 5, not last, 10)
            p.paragraph_format.line_spacing_rule = LS.AT_LEAST; p.paragraph_format.line_spacing = Pt(21)
            txt(p, '　　' if not k or is_text(t) else '→　', 14, color='475569')
            if is_text(t): text_line(p, t, hide, teacher)
            else: math(p, t, 32, hide, teacher)
            if last: line(p, 'bottom', 'dashed', 6, '94A3B8', 6)
    f = s.footer.paragraphs[0]; f.alignment = AL.CENTER; txt(f, CREDIT, 9, color='555555')
    d.core_properties.author = ''
    d.save(path)
def text_line(p, t, hide, teacher):   # 答：[180#1] 公里
    for s in re.split(r'(\[[^\]]+\])', t):
        if s.startswith('['): math(p, s, 32, hide, teacher)
        elif s: txt(p, s)
def main():
    a = argparse.ArgumentParser(); a.add_argument('json'); a.add_argument('--out', default='.'); a.add_argument('--force', action='store_true'); a = a.parse_args()
    L = json.load(open(a.json, encoding='utf-8'))
    if L['kind'] not in ('方程式', '算式', '應用題'): die('kind 只能是 方程式／算式／應用題')
    n = verify(L); os.makedirs(a.out, exist_ok=True); name = re.sub(r'[\\/:*?"<>|]', '_', L['title'])
    out = [os.path.join(a.out, name + x + '.docx') for x in ('_學生版', '_教師版')]
    for o in out:
        if os.path.exists(o) and not a.force: die('檔案已存在，要覆蓋請加 --force：' + o)
    for o, t in zip(out, (False, True)): build(L, n, t, o); print('✓', o)
if __name__ == '__main__': main()
