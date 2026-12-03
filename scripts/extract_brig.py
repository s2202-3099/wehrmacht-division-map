"""Lexikon der Wehrmacht の旅団のページ（読み取った本文・隷属表）から、事実データだけを data/units_brig.json に書く。
旅団のページの多くは隷属表を持たず、経過が文章で書かれている。文中の「年月」と「場所（前置詞の後の地名）」、
「unterstellt/zugeteilt」の文にある軍団・軍・軍集団を拾って、師団と同じ形の行にする（概略）。
入力: 読み取った生データ（リポジトリには含めない）"""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract import MON, formation, fate_facts, parse_cmd, month_of
from build_data import resolve

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/brig/allbrig.json'
MONTHS = 'Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember'
DRE = re.compile(r'(?:(\d{1,2})\.\s*)?(?:(Anfang|Mitte|Ende)\s+)?(' + MONTHS + r')(?:\s+(19[3-4]\d))?')
PREP = r'(?:in|bei|nach|um|im Raum|in den Raum|Raum|über|bis|zwischen|südlich|nördlich|östlich|westlich|südwestlich|nordwestlich|südöstlich|nordöstlich|vor|an der|am|auf dem Truppenübungsplatz|Truppenübungsplatz|zum Truppenübungsplatz|auf den Truppenübungsplatz|aus dem Raum|im Gebiet|Gebiet um|Brückenkopf|gegen|durch|Kämpfe um|Kämpfen um|Einsatz bei|Einsatz in|nördlich von|südlich von|östlich von|westlich von|an den|an die|auf)'
PRE = re.compile(r'\b' + PREP + r'\s+(?:(?:der|die|den|dem|das)\s+)?((?:Bad |Groß |St\. |Sankt |Neu )?[A-ZÄÖÜ][\wäöüß\-]+(?:\s[A-ZÄÖÜ][\wäöüß\-]+)?)')
STOP = re.compile(r'^(Armee|Division|Brigade|Heeresgruppe|Korps|Panzer|Infanterie|Regiment|Bataillon|Abteilung|Batterie|Kompanie|Stab|Verband|Rahmen|Einsatz|Ersatz|'
                  + MONTHS + r'|Juli|Anfang|Mitte|Ende|Laufe|Zuge|Folge|Verlauf|Front|Ostfront|Westfront|Osten|Westen|Norden|Süden|Bereich|Abschnitt|Kampf|Kämpfe|Heimat|Reich|Sicherung|Teil|Teile|Mann|Unterstellung|Bahn|Bahntransport|Fußmarsch|Marsch|Zeit|Jahr|Jahres|Kessel|Gegenangriff|Angriff|Rückzug|Raum|Gebiet|Fronteinsatz|Reserve|Truppenübungsplatz|Wehrkreis|Feldheer|Ersatzheer|OKH|OKW|Führer|Generalkommando|Sturmgeschütz|Sturmgeschütze|Werfer|Gruppe|Kampfgruppe|Lehr|Befehl|Verfügung|Neuaufstellung|Auffrischung|Aufstellung|Ausbildung)\b')
CORPS = re.compile(r'\b([IVXL]+)\.\s*(SS-)?(?:(?:Panzer|Gebirgs|Armee|Reserve)-?)?[Kk]orps')
ARMY = re.compile(r'\b(\d{1,2})\.\s*(Panzer-?|Gebirgs-?)?[Aa]rmee')
HG = re.compile(r'Heeresgruppe\s+["„]?(Nordukraine|Südukraine|Kurland|Weichsel|Oberrhein|Ostmark|Afrika|Nord|Mitte|Süd|Don|[A-H])\b')
LINK = re.compile(r'unterstellt|zugeteilt|zugeführt|im Verband|im Rahmen|zur Verfügung|eingegliedert in|Unterstellung')
FATE = re.compile(r'(aufgelöst|vernichtet|umbenannt|umgegliedert|Gefangenschaft|kapitul|aufgerieben|zerschlagen|eingegliedert|aufgegangen)')
EXCLUDE = re.compile(r'^(\d+)\. Panzer-Grenadier-Brigade$|^Panzer-Brigade (1|2|3|4|5|6|8|10|18|21)$|^schwere S$|^Kommandeur der Nebeltruppen$|^\d+$')
EUROPE = lambda ll: ll and 25 <= ll[0] <= 72 and -12 <= ll[1] <= 50


def sentences(t):
    return [s.strip() for s in re.split(r'(?<=[a-zäöüß)\d])\.\s+(?=[A-ZÄÖÜ])', t) if s.strip()]


def rows_from_text(txt):
    rows = []
    y = None
    m = d = None
    for s in sentences(txt):
        nd = list(re.finditer(r'\b(\d{1,2})\.(\d{1,2})\.(?:19)?([34]\d)\b', s))
        nd = [x for x in nd if 1 <= int(x.group(2)) <= 12]
        if nd:
            x = nd[-1]
            y, m, d = 1900 + int(x.group(3)), int(x.group(2)), int(x.group(1))
        dates = list(DRE.finditer(s))
        for dm in dates:
            if dm.group(4):
                y = int(dm.group(4))
        if not dates:
            ys = re.findall(r'\b(19[3-4]\d)\b', s)
            if ys:
                y = int(ys[-1])
        if dates and y and not nd:
            dm = dates[-1]
            m = MON[dm.group(3).lower()]
            d = int(dm.group(1)) if dm.group(1) else (25 if dm.group(2) == 'Ende' else 15 if dm.group(2) == 'Mitte' else 1)
        if not (y and m):
            continue
        places = []
        for pm in PRE.finditer(s):
            c = re.sub(r'^Richtung\s+', '', pm.group(1))
            if STOP.match(c) or re.search(r'-(Division|Brigade|Armee|Korps|Regiment|Abteilung)', c):
                continue
            ll = resolve(c)
            if EUROPE(ll):
                places.append(c)
        k = a = h = ''
        if LINK.search(s):
            mc = CORPS.search(s)
            if mc:
                k = mc.group(1) + ('. SS' if mc.group(2) else '')
            ma = ARMY.search(s)
            if ma:
                a = ma.group(1) + '. ' + ('Panzerarmee' if ma.group(2) and ma.group(2).startswith('Panzer') else 'Gebirgsarmee' if ma.group(2) else 'Armee')
            mh = HG.search(s)
            if mh:
                h = mh.group(1)
        if places or k or a or h:
            rows.append([y, m, d, k, a, h, places[-1] if places else ''])
    # 場所の書かれていない行は直前の場所を引き継ぐ
    last = ''
    for r in rows:
        if r[6]:
            last = r[6]
        else:
            r[6] = last
    return [r for r in rows if r[6] and 1935 <= r[0] <= 1945]


def rows_from_tables(tabs):
    rows = []
    for tb in tabs:
        y = None
        hdr = None
        for r in tb:
            j = ' '.join(r)
            if len(r) == 1 or (re.fullmatch(r'\s*(19[3-4]\d)\s*', r[0] or '') and not any(x.strip() for x in r[1:])):
                my = re.search(r'(19[3-4]\d)', j)
                if my:
                    y = int(my.group(1))
                continue
            if r[0].lower().startswith('datum'):
                hdr = [x.lower() for x in r]
                continue
            if not hdr:
                continue
            ds = r[0]
            my = re.search(r'(19[3-4]\d)', ds)
            if my:
                y = int(my.group(1))
            mo = month_of(ds)
            if not (y and mo):
                continue
            dd = re.match(r'^\s*(\d{1,2})\.', ds)
            day = int(dd.group(1)) if dd else 1

            def g(*keys):
                for i, hname in enumerate(hdr):
                    if hname.startswith(keys) and i < len(r):
                        return r[i].strip()
                return ''
            rows.append([y, mo, day, g('armeekorps', 'korps'), g('armee'), g('heeresgr'), g('ort')])
    return rows


def main():
    B = json.load(open(SRC))
    out = []
    seen = set()
    for b in B:
        n = b['n'].strip()
        if EXCLUDE.match(n) or b['ru'] in seen:
            continue
        seen.add(b['ru'])
        txt = b['txt']
        rows = rows_from_tables(b['tabs']) if b['tabs'] else []
        if not rows:
            rows = rows_from_text(txt)
        if not rows:
            continue
        rows.sort(key=lambda r: (r[0], r[1], r[2]))
        title = re.match(r'^(.{3,80}?)\s+(?:Feldpostnummer|Mit |Die |Der |Das |Am |Im |Auf |Aufgestellt|Ab |Nach |Zur |Zum |Bereits )', txt)
        names = [n]
        if title and title.group(1).strip() != n:
            names = [title.group(1).strip(), n]
        uid = 'B' + re.sub(r'[^A-Za-z0-9]', '', b['ru'].split('/')[-1].replace('-R.htm', '').replace('.htm', ''))
        fs = [s for s in sentences(txt) if FATE.search(s)]
        out.append({'id': uid, 'kind': 'div', 'brig': 1, 'dir': b['ru'].split('/')[2], 'url': b['ru'], 'names': names, 'rows': rows,
                    'form': formation(txt), 'fate': fate_facts(fs), 'cmd': parse_cmd(txt), 'src': 'table' if b['tabs'] else 'text'})
    json.dump(out, open(ROOT + '/data/units_brig.json', 'w'), ensure_ascii=False, indent=0)
    import collections
    print(len(out), collections.Counter(u['dir'] for u in out), 'rows', sum(len(u['rows']) for u in out), collections.Counter(u['src'] for u in out))


if __name__ == '__main__':
    main()
