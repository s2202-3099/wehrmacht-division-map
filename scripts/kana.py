"""隷属表の所在地（ドイツ語）を日本語表記にする。辞書にない語はそのまま残す。"""
import re
from kana_dict1 import W1
from kana_dict2 import W2
from kana_dict3 import W3, WORDS, DIR, JOIN
from kana_dict4 import W4
from kana_dict5 import W5

W = {**W1, **W2, **W3, **W4, **W5}
PHRASES = sorted([k for k in W if re.search(r"[\s']", k)], key=len, reverse=True)
PREFIX = {**DIR, 'Festung': '要塞', 'Raum': '地域', 'Großraum': '一帯', 'bei': '付近', 'b': '付近', 'Truppenübungsplatz': '演習場', 'Übungsplatz': '演習場',
          'Tr.Übungsplatz': '演習場', 'Tr.Üb.Platz': '演習場', 'Tr.Üb.Pl': '演習場', 'Tr.Ü.Pl': '演習場', 'Tr.Ob.Platz': '演習場', 'Teile': '（一部）', 'Richtung': '方面', 'TrÜbPl': '演習場'}
SUFFIX = {'Kessel': '包囲陣', '-Kessel': '包囲陣', 'Küste': '沿岸', 'Inseln': '諸島', 'Brückenkopf': '橋頭堡', 'Grenze': '国境', 'See': '湖', 'Meer': '海'}
UNKNOWN = {}


def word(w):
    w0 = w
    if w in W:
        return W[w]
    w = w.rstrip('.')
    if w in W:
        return W[w]
    if w in WORDS:
        return WORDS[w]
    if '-' in w:
        parts = [p for p in w.split('-') if p]
        out = []
        for p in parts:
            if p in SUFFIX and out:
                out[-1] += SUFFIX[p]
            else:
                out.append(word(p))
        return '・'.join(out)
    UNKNOWN[w0] = UNKNOWN.get(w0, 0) + 1
    return w0


def kana(s):
    tail = ''
    m = re.search(r'(（第[IVX]+軍管区）|〔推定〕)+$', s)
    if m:
        tail = m.group(0)
        s = s[:m.start()]
    ph = {}
    for k in PHRASES:
        if k in s:
            key = f'\x00{len(ph)}\x00'
            ph[key] = W[k]
            s = s.replace(k, f' {key} ')
    toks = re.findall(r'\x00\d+\x00|[^\s,/;()\x00"„“:]+|[,/;()]', s)
    out = []  # [(kind, text)] kind: w=地名, s=区切り
    pend = []
    for t in toks:
        if t in ph:
            txt = ph[t]
        elif t in (',', '/', ';'):
            out.append(('s', '・'))
            continue
        elif t == '(':
            out.append(('s', '（'))
            continue
        elif t == ')':
            out.append(('s', '）'))
            continue
        elif t.rstrip('.') in PREFIX or t in PREFIX:
            pend.append(PREFIX.get(t, PREFIX.get(t.rstrip('.'))))
            continue
        elif t in SUFFIX and out and out[-1][0] == 'w':
            out[-1] = ('w', out[-1][1] + SUFFIX[t])
            continue
        elif t in JOIN:
            j = JOIN[t]
            if j:
                out.append(('s', j))
            continue
        elif t == '-':
            out.append(('s', '〜'))
            continue
        else:
            m2 = re.match(r'^(nördl|südl|westl|östl)\.(.+)$', t)
            if m2:
                txt = word(m2.group(2)) + DIR[m2.group(1)]
                out.append(('w', txt))
                continue
            txt = word(t)
        if pend:
            txt = txt + ''.join(reversed(pend))
            pend = []
        if out and out[-1][0] == 'w':
            out.append(('s', '・'))
        out.append(('w', txt))
    r = ''.join(x for _, x in out).strip('・')
    r = re.sub(r'・+', '・', r).replace('（・', '（').replace('・）', '）')
    return r + tail.replace('〔推定〕', '（推定）')


if __name__ == '__main__':
    import json, sys, os, collections
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    P = json.load(open(ROOT + '/data/data.json'))['places']
    res = {k: kana(k) for k in P}
    for k in list(P)[:: max(1, len(P) // 60)]:
        print(k, '→', res[k])
    print(len(UNKNOWN), sorted(UNKNOWN.items(), key=lambda x: -x[1])[:200])
    c = collections.Counter(res.values())
    print('dups', [(v, n) for v, n in c.items() if n > 1][:30])
