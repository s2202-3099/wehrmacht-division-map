"""Lexikon der Wehrmacht の師団・軍団・軍・軍集団ページ（Tessin『Verbände und Truppen』の隷属表を整理したもの）
から、事実データだけを取り出して data/units.json に書く。

入力: ページを読み取った生データ（リポジトリには含めない。tools/README 参照）
出力: data/units.json  … ページごとに
  id, kind(div/corps/army/hg), dir, names[], rows[[年,月,日,軍団,軍,軍集団,地域]], form[年,月,地名], fate[], cmd[[名,階級,年,月]]
"""
import json, re, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/ldw_full.json'

MON = {'januar': 1, 'jan': 1, 'jänner': 1, 'februar': 2, 'feb': 2, 'märz': 3, 'mär': 3, 'maerz': 3, 'april': 4, 'apr': 4,
       'mai': 5, 'juni': 6, 'jun': 6, 'juli': 7, 'jul': 7, 'august': 8, 'aug': 8, 'september': 9, 'sept': 9, 'sep': 9,
       'oktober': 10, 'okt': 10, 'november': 11, 'nov': 11, 'dezember': 12, 'dez': 12}
MRE = r'(Januar|Jänner|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember|Jan\.|Febr?\.|Sept?\.|Okt\.|Nov\.|Dez\.|Aug\.)'


def month_of(s):
    s = s.lower()
    for k in sorted(MON, key=len, reverse=True):
        if re.search(r'(^|[^a-zäöü])' + k + r'($|[^a-zäöü])', s):
            return MON[k]
    return None


CMD_DIRS = re.compile(r'/(Heeresgruppen|Armeen|ArmeenGeb|ArmeenPz|ArmeenLW|ArmeeAbteilung|Korps|KorpsGeb|KorpsPz|KorpsSonstige|KorpsReserve|KorpsAbteilung|KorpsSS|HKdo)/')


def kind_of(d):
    m = CMD_DIRS.search(d)
    if not m:
        return 'div'
    k = m.group(1)
    if k == 'Heeresgruppen':
        return 'hg'
    if k.startswith('Armee'):
        return 'army'
    return 'corps'


def colmap(h):
    h = [x.lower().strip() for x in h]
    m = {}
    for i, s in enumerate(h):
        if s.startswith('datum'):
            m['d'] = i
        elif s.startswith(('armeekorps', 'armekorps', 'korps')):
            m['k'] = i
        elif s.startswith(('heeresgr', 'heersgr', 'heresgr')):
            m['h'] = i
        elif s.startswith('armeegruppe'):
            m.setdefault('a', i)
        elif s.startswith('armee'):
            m['a'] = i
        elif s.startswith('ort'):
            m['o'] = i
    return m


RANKS = [('Generalfeldmarschall', '元帥'), ('Generaloberst', '上級大将'), ('General der', '大将'), ('Generalleutnant', '中将'),
         ('Generalmajor', '少将'), ('Oberstleutnant', '中佐'), ('Oberst', '大佐'), ('Major', '少佐'),
         ('SS-Oberst-Gruppenführer', 'SS上級大将'), ('SS-Obergruppenführer', 'SS大将'), ('SS-Gruppenführer', 'SS中将'),
         ('SS-Brigadeführer', 'SS少将'), ('SS-Oberführer', 'SS上級大佐'), ('SS-Standartenführer', 'SS大佐'),
         ('Oberst-Gruppenführer', 'SS上級大将'), ('Obergruppenführer', 'SS大将'), ('Gruppenführer', 'SS中将'),
         ('Brigadeführer', 'SS少将'), ('Oberführer', 'SS上級大佐'), ('Standartenführer', 'SS大佐')]
RANK_RE = re.compile(r'(?:Waffen-)?(' + '|'.join(re.escape(r[0]) if r[0]!='General der' else r'General(?= der)' for r in RANKS) + r')(?: der (?:Infanterie|Artillerie|Panzertruppe|Panzertruppen|Gebirgstruppe|Gebirgstruppen|Kavallerie|Pioniere|Nachrichtentruppe|Flieger|Fallschirmtruppe|Luftwaffe|Flakartillerie|Waffen-SS|Polizei))?(?: und Generalleutnant der Waffen-SS| und Generalmajor der Waffen-SS| und General der Waffen-SS| der Waffen-SS| der Polizei)?')
DATE_RE = re.compile(r'(?:(\d{1,2})\.\s*)?' + MRE + r'\s*(19[3-4]\d)')


def rank_ja(r):
    for k, v in RANKS:
        k = 'General ' if k == 'General der' else k
        if r.startswith(k) or r.startswith('Waffen-' + k):
            return v
    return ''


def parse_cmd(text):
    """「師団長」節の文から [名前, 階級, 年, 月] を拾う。書式がまちまちなので取れる範囲で"""
    m = re.search(r'(Divisionskommandeure?|Kommandeure?|Kommandierende Generale|Kommandierender General|Oberbefehlshaber|Befehlshaber|Führer)\s*:', text)
    if not m:
        return []
    t = text[m.end():]
    t = re.split(r'\b(?:3\.\s*Gliederung|Chef des Generalstabes|Ia\s*:|Gliederung:|Literatur|Erster Generalstabsoffizier)', t)[0][:1600]
    out = []
    # 形式A: 日付 階級 氏名 …
    toks = []
    for mm in DATE_RE.finditer(t):
        toks.append((mm.start(), mm.end(), 'D', (int(mm.group(3)), MON.get(mm.group(2).lower().rstrip('.'), month_of(mm.group(2))))))
    for mm in re.finditer(r'\bAufstellung\b', t):
        toks.append((mm.start(), mm.end(), 'D', None))
    for mm in RANK_RE.finditer(t):
        toks.append((mm.start(), mm.end(), 'R', mm.group(0)))
    toks.sort()
    if not toks:
        return []
    if not any(k == 'R' for _, _, k, _ in toks):  # 形式C: 「姓, 名 日付」
        for mm in re.finditer(r"([A-ZÄÖÜ][\wäöüß\-]+(?: von [\wäöüß]+)?), ([A-ZÄÖÜ][\wäöüß\-]+)[,\s]+" + DATE_RE.pattern, t):
            out.append([mm.group(2) + ' ' + mm.group(1), '', int(mm.group(5)), MON.get(mm.group(4).lower().rstrip('.'), month_of(mm.group(4)))])
        return out
    fmtB = toks[0][2] == 'R'
    for i, (s, e, k, v) in enumerate(toks):
        if k != 'R':
            continue
        nxt = toks[i + 1][0] if i + 1 < len(toks) else len(t)
        name = t[e:nxt].strip(' ,-–:;')
        name = re.sub(r'\s+(-|–|bis|nach Neuaufstellung.*|nach Wiederaufstellung.*)$', '', name).strip(' ,-–')
        name = re.sub(r'\s*\(.*?\)\s*', ' ', name).strip()
        if not name or len(name) > 60 or not re.match(r"^(Dr\.\s|von\s|Freiherr\s|Graf\s|Ritter\s|Edler\s)?[A-ZÄÖÜ]", name):
            continue
        # 日付: 直前の日付トークン（形式A）か、直後の日付（形式B）
        d = None
        if fmtB:
            if i + 1 < len(toks) and toks[i + 1][2] == 'D':
                d = toks[i + 1][3]
        elif i > 0 and toks[i - 1][2] == 'D' and s - toks[i - 1][1] < 6:
            d = toks[i - 1][3]
        out.append([name, rank_ja(v), d[0] if d else None, d[1] if d else None])
    return out


def formation(intro):
    """編成の年月と場所を導入文から拾う"""
    s = intro.split('Unterstellung:', 1)[-1][:700]
    sent = re.split(r'(?<=[a-zäöü)])\.\s', s)
    for x in sent[:4]:
        if re.search(r'aufgestellt|gebildet|entstand|errichtet|Aufgestellt|umbenannt|mobil', x):
            d = DATE_RE.search(x)
            pl = None
            m = re.search(r'\b(?:in|bei|auf dem Truppenübungsplatz|auf den Truppenübungsplätzen|im Raum|in der Gegend von)\s+((?:Bad |Groß |St\. )?[A-ZÄÖÜ][\wäöüß\-]+(?:\s[A-ZÄÖÜ][\wäöüß\-]+)?)', x)
            if m:
                pl = m.group(1)
                if pl in ('Wehrkreis', 'Frankreich', 'Polen'):
                    mm = re.search(r'Wehrkreis\s+([IVX]+)', x)
                    pl = 'WK ' + mm.group(1) if mm else pl
            wk = re.search(r'(?:Wehrkreis|WK)\s+([IVX]+)', x)
            if d:
                return [int(d.group(3)), MON.get(d.group(2).lower().rstrip('.'), month_of(d.group(2))), pl, 'WK ' + wk.group(1) if wk else None]
    return None


def fate_facts(fs):
    """末路の文から事実だけ（壊滅・改称・解隊・降伏先・年月）を取り出す。原文は残さない"""
    t = ' '.join(fs)
    out = {'v': bool(re.search(r'vernichtet|aufgerieben|zerschlagen|unterging|untergegangen', t)),
           'r': bool(re.search(r'umbenannt|umgegliedert|aufgegangen|eingegliedert', t)),
           'a': bool(re.search(r'aufgelöst', t)),
           'cap': 'ru' if re.search(r'russische|sowjetische', t) else 'us' if re.search(r'amerikanische', t) else 'uk' if re.search(r'englische|britische|kanadische', t) else 'yu' if re.search(r'jugoslawische', t) else 'x' if re.search(r'kapitul|Gefangenschaft', t) else '',
           'd': []}
    for f in fs:
        if re.search(r'(aufgelöst|vernichtet|umbenannt|umgegliedert|Gefangenschaft|kapitul|aufgerieben|zerschlagen|eingegliedert|aufgegangen)', f):
            for m in re.finditer(r'(Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember)\s+(19[3-4]\d)', f):
                out['d'].append([int(m.group(2)), MON[m.group(1).lower()]])
    return out


def clean_names(h):
    parts = [p.strip() for p in h.split(' / ')]
    out = []
    for p in parts:
        if re.match(r'^(\d\.\s*)?(Einsatz|Lebenslauf|Feldpost|Zeichen|Kommandeur|Geschichte|Gliederung|Allgemein|\*)', p) or 'Einsatz und Unterstellung' in p:
            break
        p = re.sub(r'\s+', ' ', p.replace('﻿', '').replace('ï»¿', '')).strip()
        if p and len(p) < 90:
            out.append(p)
    return out


def main():
    D = json.load(open(SRC))
    seen = {}
    units = []
    for x in D:
        if not x.get('t'):
            continue
        u = x['u']
        uid = re.sub(r'(-R)?\.html?$', '', u.split('/')[-1])
        if uid in seen:
            if seen[uid] == x['d']:  # 同じページが二つの目次から拾われた
                continue
            if any(v['url'] == u for v in units):
                continue
            uid = re.sub(r'[^A-Za-z]', '', x['d'].split('/')[2])[:6] + uid  # 別の目次にある同名ファイル
        seen[uid] = x['d']
        kind = kind_of(x['d'])
        rows = []
        for t in x['t']:
            if not t['h'] or not t['h'][0].lower().startswith('datum'):
                continue
            cm = colmap(t['h'])
            for r in t['r']:
                if not r or not r[0].strip():
                    continue
                ds = r[0]
                y = t['y']
                my = re.search(r'(19[3-4]\d)', ds)
                if my:
                    y = int(my.group(1))
                if not y:
                    continue
                mo = month_of(ds)
                if not mo:
                    continue
                dd = re.match(r'^\s*(\d{1,2})\.', ds)
                day = int(dd.group(1)) if dd else (25 if re.search(r'Ende', ds) else 15 if re.search(r'Mitte', ds) else 0)
                g = lambda k: (r[cm[k]].strip() if k in cm and cm[k] < len(r) else '')
                rows.append([y, mo, day, g('k'), g('a'), g('h'), g('o')])
        rows.sort(key=lambda r: (r[0], r[1], r[2]))
        units.append({'id': uid, 'kind': kind, 'dir': x['d'].split('/')[2], 'url': u, 'names': clean_names(x['h']),
                      'rows': rows, 'form': formation(x['i']), 'fate': fate_facts(x['f']),
                      'cmd': parse_cmd(x['k'] or x['i'])})
    json.dump(units, open(ROOT + '/data/units.json', 'w'), ensure_ascii=False, indent=0)
    import collections
    print(len(units), collections.Counter(u['kind'] for u in units), 'rows', sum(len(u['rows']) for u in units),
          'cmd', sum(1 for u in units if u['cmd']))


if __name__ == '__main__':
    main()
