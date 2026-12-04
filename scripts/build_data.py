"""data/units.json（Tessin準拠の隷属表）→ data/data.json
師団の月ごとの所在・上級部隊、軍団・軍・軍集団の上下関係と所在（隷下師団の中心）を組み立てる。"""
import os, re, json, collections, sys, calendar
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + '/scripts')
from geo import group_of, GROUPS, country_of

T0Y, T0M, TMAX = 1935, 3, 122  # 1935年3月〜1945年5月
ROOTHQ = '総統大本営'


def tidx(y, m):
    return (y - T0Y) * 12 + (m - T0M)


def ymstr(t):
    m = T0M - 1 + t
    return f'{T0Y + m // 12}-{m % 12 + 1:02d}'


# ---------------------------------------------------------------- 地名
def key(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', s.lower()).replace('ß', 'ss')
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z]', '', s)


REG = {}
for l in open(ROOT + '/data/regions.txt', encoding='utf-8'):
    l = l.strip()
    if l and not l.startswith('#'):
        n, a, b = l.rsplit(',', 2)
        REG[key(n)] = (float(a), float(b))
GAZ = None
CACHE_F = ROOT + '/data/places_resolved.json'
CACHE = json.load(open(CACHE_F)) if os.path.exists(CACHE_F) else {}


def gaz():
    global GAZ
    if GAZ is None:
        # 地名辞書が読めないまま続けると、地名の解決が変わった別物のデータが「成功」として出来てしまうので止める
        try:
            from gaz import build
        except ImportError as e:
            sys.exit(f'地名辞書（geonamescache）を読み込めません：{e}\n  pip install -r requirements.txt を実行してください')
        GAZ = build()
    return GAZ


WK = {'I': ('Königsberg', 54.71, 20.51), 'II': ('Stettin', 53.43, 14.55), 'III': ('Berlin', 52.52, 13.40), 'IV': ('Dresden', 51.05, 13.74),
      'V': ('Stuttgart', 48.78, 9.18), 'VI': ('Münster', 51.96, 7.63), 'VII': ('München', 48.14, 11.58), 'VIII': ('Breslau', 51.11, 17.03),
      'IX': ('Kassel', 51.31, 9.49), 'X': ('Hamburg', 53.55, 9.99), 'XI': ('Hannover', 52.37, 9.73), 'XII': ('Wiesbaden', 50.08, 8.24),
      'XIII': ('Nürnberg', 49.45, 11.08), 'XVII': ('Wien', 48.21, 16.37), 'XVIII': ('Salzburg', 47.80, 13.04), 'XX': ('Danzig', 54.35, 18.65),
      'XXI': ('Posen', 52.41, 16.93)}
NONPLACE = re.compile(r'^(Verlegung.*|im An.*|Antransport|im Abtransport|Abtransport|in Zuführung.*|Verbleib.*|unbekannt|-|\?|Gruppe|Armeereserve|Auflösung|in Aufstellung|Aufstellung.*|Motorisierung|Bahntransport.*|im Anmarsch|Ardennenoffensive|Osten|Westen|Ostfront|Verlegung.*|Rückmarsch.*|Auffrischung.*|)$', re.I)
PREF = re.compile(r'^(Raum|bei|südl\.?|nördl\.?|östl\.?|westl\.?|südlich|nördlich|östlich|westlich|ostwärts|westwärts|ostw\.|westw\.|Brückenkopf|Kessel( von)?|Front|vor|um|an der|am|im|in|zwischen|nordwestl\.?|südwestl\.?|nordöstl\.?|südöstl\.?|n\.ö\.|Gebiet|Festung|Truppenübungsplatz|Tr\.\s?Üb\.?\s?Pl(atz)?\.?|Großraum|Durchbruch|Kämpfe|Rückzug|Stellungsbau b\.)\s+', re.I)


def segs(o):
    inner = re.findall(r'\(([^)]*)\)', o)
    base = re.sub(r'\([^)]*\)', '', o)
    out = []
    for part in re.split(r'[,/;:]| und | u\. | - |–|—| bis ', base) + [x for i in inner for x in re.split(r'[,/;]| und ', i)]:
        p = part.strip(' .-"„“')
        while True:
            q = PREF.sub('', p)
            if q == p:
                break
            p = q
        if p:
            out.append(p)
    return out


def resolve(o):
    """地名文字列 → (lat, lon) or None"""
    if o in CACHE:
        return tuple(CACHE[o]) if CACHE[o] else None
    r = None
    k0 = key(o)
    if k0 in REG:
        r = REG[k0]
    else:
        for p in segs(o):
            k = key(p)
            if k in REG:
                r = REG[k]
                break
            g = gaz().get(k)
            if g and (g[3] > 3000 or len(k) > 6):
                r = (g[0], g[1])
                break
    if r is None:  # 区切りのない複数地名（"Radom Warschau"）
        for p in segs(o):
            for w in p.split():
                k = key(w)
                if len(k) > 3 and k in REG:
                    r = REG[k]
                    break
                g = gaz().get(k)
                if g and len(k) > 4 and g[3] > 10000:
                    r = (g[0], g[1])
                    break
            if r:
                break
    CACHE[o] = list(r) if r else None
    return r


def wk_of(s):
    m = re.search(r'(?:Wehrkreis|WK)\s*([IVX]+)\b', s or '')
    return m.group(1) if m and m.group(1) in WK else None


# ---------------------------------------------------------------- 名前と種別
FOREIGN = re.compile(r'ital\.|Italienische|ungar|Ungarische|rumän|Rumänische|slowak|bulgar|\bung\.|\brum\.')


def dtype(names, d):
    n = ' '.join(names)
    if d in ('SS-Divisionen', 'GrenadierdivisionenSS', 'GebirgsdivisionenSS', 'PanzergrenadierdivisonenSS', 'PanzerdivisionenSS', 'KavallerieDivisionenSS') or re.search(r'\bSS\b|SS-|der SS', n):
        return 'ss'
    if d in ('LWFelddivisionen', 'Fallschirmjagerdivisionen', 'PanzerdivisionenLw', 'PanzergrenadierdivisonenLw', 'LuftwSturmDiv', 'InfanteriedivisionenLW') or re.search(r'Fallschirm|Flieger-Division|Luftwaffen|Hermann G', n):
        return 'lw'
    if re.search(r'Panzergrenadier|Panzer-Grenadier|\(mot\.?\)|Führer-Grenadier|Führer-Begleit|Großdeutschland|Brandenburg|Kurmark', n):
        return 'pzg'
    if re.search(r'Panzer|leichte Division|leichte Panzer|Tatra|Panzerjagd', n):
        return 'pz'
    if re.search(r'Kavallerie|Kosaken|Reiter', n):
        return 'cav'
    if re.search(r'Gebirgs|Jäger|Ski|leichte Infanterie', n):
        return 'mtn'
    if d in ('SichDiv', 'FeldAusbDiv', 'DivisionsnzbV', 'Divisionen', 'Feldersatzdivision', 'Festungsdivisionen', 'LandwehrDiv') or re.search(r'Sicherungs|Reserve|Feldausbildung|Division Nr|Div\. ?Nr|z\. ?b\. ?V|Divisionsstab|Festungs|Landwehr|Feldersatz|Ersatz|Ausbildung|Grenzwacht|Landesschützen', n):
        return 'sec'
    return 'inf'


def quoted(n):
    m = re.search(r'["„“”‚‘\']([^"„“”‚‘\']{2,40})["“”‘\']', n)
    if m:
        return m.group(1).strip()
    m = re.search(r'(?:Division|Brigade|Division der SS)\s+([A-ZÄÖÜ][\w\-äöüß]+(?:\s(?:von\s)?[A-ZÄÖÜ][\w\-äöüß]+){0,3})\s*(\d)?$', n)
    if m and not re.match(r'^(Nr|der|z)', m.group(1)):
        return m.group(1) + (' ' + m.group(2) if m.group(2) else '')
    return None


SPECIAL = {'Panzer-Lehr-Division': '装甲教導師団', 'Führer-Begleit-Division': '総統護衛師団', 'Führer-Grenadier-Division': '総統擲弾兵師団',
           'Panzergrenadier-Division Großdeutschland': '装甲擲弾兵師団「Großdeutschland」', 'Infanterie-Division Großdeutschland': '歩兵師団「Großdeutschland」'}


BRIGK = [(r'(?i)panzer-?grenadier', '装甲擲弾兵旅団'), (r'Freiwilligen-Sturm', '義勇突撃旅団'), (r'Sturmbrigade|Sturm-Brigade "Dirlewanger|Waffen-Sturm', '突撃旅団'),
         (r'Waffen-Grenadier', '武装擲弾兵旅団'), (r'Waffen-Gebirgs', '武装山岳旅団'), (r'Freiwilligen-Brigade', '義勇旅団'), (r'Infanterie-Brigade', '歩兵旅団'), (r'Panzer-Jagd', '対戦車猟兵旅団'), (r'Schnelle Brigade|Panzerjäger', '快速旅団'), (r'Führer-Begleit', '総統護衛旅団'),
          (r'Führer-Grenadier', '総統擲弾兵旅団'), (r'Panzer', '装甲旅団'), (r'Sturmgeschütz|Sturmartillerie', '突撃砲旅団'), (r'Werfer|Nebeltruppe', 'ロケット砲旅団'),
          (r'Festungs', '要塞旅団'), (r'Grenadier', '擲弾兵旅団'), (r'Sturm-Brigade', '突撃旅団'), (r'Kavallerie|Reiter', '騎兵旅団'), (r'MG-Ski', '機関銃スキー旅団'),
          (r'Gebirg', '山岳旅団'), (r'Ski', 'スキー猟兵旅団'), (r'Sicherungs', '保安旅団'), (r'Artillerie', '砲兵旅団'), (r'russische', 'ロシア人旅団'), (r'Afrika', 'アフリカ旅団')]


def jname_brig(n):
    kind = next((j for p, j in BRIGK if re.search(p, n)), '旅団')
    if kind in ('総統護衛旅団', '総統擲弾兵旅団'):
        return kind
    m = re.search(r'\b(\d{1,4})\b', n)
    q = quoted(n) or (re.search(r'(?:Brigade|Verband)\s+(?:"|„)?([A-ZÄÖÜ][^\d"“]*?)(?:"|“)?$', n) or [None, None])[1]
    mv = re.search(r'\b(von [A-ZÄÖÜ]\w+)', n)
    if mv and not q:
        q = mv.group(1)
    if q:
        q = re.sub(r'\s+(Festungs|Panzer|Sturm)-.*$', '', q)
        q = re.sub(r'\s*\(.*?\)\s*', '', q).strip() or None
    if q and re.match(r'^(z\.|Nr)', q):
        q = None
    if re.search(r'\bSS\b|SS-|der SS', n):
        kind = 'SS' + kind
    nat = next((j for p, j in [('Lettische', 'ラトヴィア'), ('Estnische', 'エストニア'), ('ital', 'イタリア'), ('franz', 'フランス'), ('Weißruthen', '白ルテニア'), ('tatar', 'タタール'), ('RONA', 'ロシア'), ('Kartsj', 'カルスト')] if p in n), '')
    s = (f'第{m.group(1)}' if m else '') + nat + kind
    if q and not (m and q.strip() == m.group(1)):
        s += f'「{q.strip()}」'
    return s


def jname(n, t):
    if n in SPECIAL:
        return SPECIAL[n]
    num = re.match(r'^\(?(\d+)\.?\)?\s*', n)
    nn = num.group(1) if num else None
    if not nn:
        m = re.search(r'(?:Nr\.|z\.\s?b\.\s?V\.?|Division|Division Nr\.?)\s*(\d{2,4})\b', n)
        nn = m.group(1) if m else None
    q = quoted(n)
    pre = f'第{nn}' if nn else ''
    name_q = f'「{q}」' if q else ''
    ss = 'SS' if t == 'ss' else ''
    rules = [
        (r'Reichsgrenadier', '帝国擲弾兵師団'), (r'Volks-?\s?[Gg]renadier', '国民擲弾兵師団'),
        (r'Waffen-Grenadier', 'SS武装擲弾兵師団'), (r'Waffen-Gebirgs', 'SS武装山岳師団'),
        (r'Sperr-Division', '阻止師団'), (r'Panzergrenadier|Panzer-Grenadier', ss + '装甲擲弾兵師団'),
        (r'Panzer-Lehr', '装甲教導師団'), (r'Fallschirm-Panzer', '降下装甲師団'), (r'Reserve-Panzer', '予備装甲師団'),
        (r'Panzerjagd', '戦車駆逐部隊'), (r'Panzer', ss + '装甲師団'), (r'leichte Afrika', '軽アフリカ師団'),
        (r'leichte Infanterie', '軽歩兵師団'), (r'leichte', '軽師団'), (r'Kosaken-Kavallerie', 'コサック騎兵師団'),
        (r'Kosaken', 'コサック師団'), (r'Kavallerie', ss + '騎兵師団'), (r'Skijäger', 'スキー猟兵旅団' if 'Brigade' in n else 'スキー猟兵師団'),
        (r'Fallschirm', '降下猟兵師団'), (r'Flieger-Division', '航空師団（降下部隊）'), (r'Luftwaffen-Feld', '空軍野戦師団'),
        (r'Luftwaffen-Sturm', '空軍突撃師団'), (r'Gebirgs', ss + '山岳師団'), (r'Jäger', '猟兵師団'), (r'Sturm-Division', '突撃師団'),
        (r'Sicherungs', '保安師団'), (r'Reserve', '予備師団'), (r'Feldausbildungs', '野戦訓練師団'), (r'Feldersatz', '野戦補充師団'),
        (r'Division Nr|Div\. ?Nr', '号師団'), (r'Divisionsstab z', '特別任務師団司令部'), (r'z\. ?b\. ?V', '特別任務師団'),
        (r'Festungs', '要塞師団'), (r'Landwehr', '後備師団'), (r'Marine-Infanterie', '海軍歩兵師団'),
        (r'Polizei', 'SS警察師団'), (r'Grenadier', ss + '擲弾兵師団'), (r'Infanterie.*\(mot', '自動車化歩兵師団'),
        (r'Infanterie', '歩兵師団'),
    ]
    for pat, lab in rules:
        if re.search(pat, n):
            if lab.endswith('号師団'):
                return f'{pre}号師団' if nn else n
            if not nn and not q:
                return n
            if 'SS' in n and t == 'ss' and 'SS' not in lab:
                lab = 'SS' + lab
            return (pre + lab + name_q) if nn else (lab + name_q)
    if t == 'ss':
        return (pre + 'SS師団' + name_q) if (nn or q) else n
    return n


# ---------------------------------------------------------------- 上級部隊の正規化
ROMAN = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100}


def rom2int(s):
    s = s.upper()
    tot = 0
    for i, c in enumerate(s):
        v = ROMAN.get(c, 0)
        nx = ROMAN.get(s[i + 1], 0) if i + 1 < len(s) else 0
        tot += -v if v < nx else v
    return tot


NOTCORPS = re.compile(r'^(z\.?\s?V\.?\s?fg|zur Verf|in Aufst|Aufst|Reserve|Auffr|beurl|im An|Antr|in Zuf|Verbleib|unbekannt|-|—|\?|OKH|OKW|BdE|Armee|rückw|Befehl|Bfh|Militär|stellv|W\.?\s?Befh|Wehrkreis|WK|Oberost|direkt|Heeresgruppe|Hgr|Kapitul|Umgl|in Umgl|Verleg|Transport|Abtransport|Gefangen|Kampfgr|Kgr\.?|Div\.|Division|nicht|Fest|Höherer|AOK|Pz\.?\s?AOK|Kommandant|Küsten|Ob\.|OB|Gen\.?\s?z\.|General z|Heimat|Besatzung|Sicherung|Ausbild|Pz\.?Gr|Panzergruppe|LdW)', re.I)
CORPS_INFO = {}


def corps_key(s):
    s0 = re.sub(r'\s+', ' ', (s or '').strip())
    if not s0 or NOTCORPS.match(s0):
        return None
    m = re.search(r'\b([IVXLC]{1,9})\b\.?', s0.replace('XXXXV I', 'XXXXVI'))
    foreign = re.search(r'(ital|ung|rum|kroat|bulg|slow|finn)\.', s0)
    if m and rom2int(m.group(1)) > 0:
        n = rom2int(m.group(1))
        if n > 110:
            return None
        ss = bool(re.search(r'SS', s0))
        cat = 'AK'
        if re.search(r'Höh|H\.\s?Kdo|HKdo', s0):
            cat = 'HK'
        elif re.search(r'Fallsch|Fs\.', s0):
            cat = 'FS'
        elif re.search(r'Lw|Luftw', s0):
            cat = 'LW'
        elif re.search(r'Kav', s0):
            cat = 'KAV'
        elif re.search(r'Res', s0):
            cat = 'RES'
        geb = cat == 'AK' and bool(re.search(r'Geb', s0))
        k = ('F' + foreign.group(1) if foreign else '') + cat + str(n) + ('SS' if ss else '') + ('Geb' if geb else '')
        info = CORPS_INFO.setdefault(k, {'n': n, 'ss': ss, 'cat': cat, 'f': foreign.group(1) if foreign else None, 'pz': 0, 'geb': 0, 'raw': collections.Counter()})
        if re.search(r'Pz|Panzer|mot', s0):
            info['pz'] += 1
        if re.search(r'Geb', s0):
            info['geb'] += 1
        info['raw'][s0] += 1
        return k
    # 名前付きの軍団・軍団集団
    nm = None
    if re.search(r'Afrika', s0):
        nm = 'Deutsches Afrikakorps'
    elif re.match(r'^(GD|Pz\.?\s?K\.? Großdeutschland|Panzerkorps Großdeutschland|Pz\.Korps GD)$', s0):
        nm = 'Panzerkorps Großdeutschland'
    elif re.search(r'^(Korps FH|Pz\.?\s?K\.? Feldherrnhalle|Panzerkorps Feldherrnhalle)|Feldherr', s0):
        nm = 'Panzerkorps Feldherrnhalle'
    elif re.search(r'Hermann Göring|Fallsch\.?-?Pz', s0):
        nm = 'Fallschirm-Panzerkorps Hermann Göring'
    elif re.search(r'Kavallerie-Korps', s0):
        return corps_key('I. Kav.K.')
    elif re.search(r'Gebirgskorps Norwegen', s0):
        return corps_key('XIX Geb.K.')
    elif re.match(r'^(Korps|Gruppe|Korpsgruppe|Gen\.?\s?Kdo\.?|Generalkommando|Kampfgruppe)\s+[A-ZÄÖÜ]', s0):
        nm = s0
    elif re.match(r'^[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜ][a-zäöüß]+)?$', s0) and len(s0) > 3 and not re.match(r'^(Umbildung|Auffrischung|Neuaufstellung|Umgliederung|Aufstellung|Verfügung|Reserve|Transport|Verlegung|Abtransport|Antransport|Ausbildung|Küstenschutz|Kampfgruppe|Besatzung|Sicherung|Heeresgruppe|Armee|Frankreich|Polen|Italien|Norwegen|Dänemark|Ungarn|Kroatien|Serbien|Griechenland|Rumänien|Slowakei|Kurland|Ostpreußen|Westpreußen|Pommern|Schlesien|Heimat|Ersatzheer|Kommandantur|Feldkommandantur|Oberfeldkommandantur|Partisanenbekämpfung|Bandenbekämpfung|Unbekannt|Kapitulation|Gefangenschaft|Ruhe|Rückzug|Einsatz|Lehrtruppe|Unterstellung|Standortkommandantur|Süd|Nord|Ost|West|Auflösung|Wiederaufstellung|Neuafstellung|Neuaufstellung|Generalquartiermeister|Kavallerie-Korps|Mazedonien|Niederlande|Eifel|Oderkorps|Kreta|Lehr-Truppe|Küstenverteidigung|Kommandant)$', s0):
        nm = 'Gruppe ' + s0
    if nm:
        nm = re.sub(r'^Gen\.?\s?Kdo\.?\s*', 'Gen.Kdo. ', nm)
        k = 'N:' + nm
        CORPS_INFO.setdefault(k, {'name': nm, 'raw': collections.Counter()})['raw'][s0] += 1
        return k
    return None


def corps_label(k):
    i = CORPS_INFO[k]
    if 'name' in i:
        nm = i['name']
        L = {'Deutsches Afrikakorps': 'ドイツアフリカ軍団', 'Panzerkorps Großdeutschland': '装甲軍団「Großdeutschland」',
             'Panzerkorps Feldherrnhalle': '装甲軍団「Feldherrnhalle」', 'Fallschirm-Panzerkorps Hermann Göring': '降下装甲軍団「Hermann Göring」'}
        if nm in L:
            return L[nm]
        g = re.sub(r'^(Korps|Gruppe|Korpsgruppe|Gen\.?\s?Kdo\.?|Generalkommando|Kampfgruppe)\s+', '', nm)
        return f'{g}軍団集団' if nm.startswith(('Gruppe', 'Korpsgruppe')) else f'{g}軍団'
    n = i['n']
    fpre = {'ital': 'イタリア', 'ung': 'ハンガリー', 'rum': 'ルーマニア', 'kroat': 'クロアチア', 'bulg': 'ブルガリア', 'slow': 'スロヴァキア', 'finn': 'フィンランド'}.get(i['f'], '')
    tot = sum(i['raw'].values())
    kind = '軍団'
    if i['cat'] == 'HK':
        kind = '上級司令部'
    elif i['cat'] == 'FS':
        kind = '降下猟兵軍団'
    elif i['cat'] == 'LW':
        kind = '空軍野戦軍団'
    elif i['cat'] == 'KAV':
        kind = '騎兵軍団'
    elif i['cat'] == 'RES':
        kind = '予備軍団'
    elif k.endswith('Geb') or (i['ss'] and n in (5, 9)):
        kind = '山岳軍団'
    elif not i['f'] and (i['ss'] and n <= 4) or (not i['f'] and not i['ss'] and i['cat'] == 'AK' and n in (3, 14, 24, 38, 39, 40, 41, 46, 47, 48, 56, 57, 58, 76)):
        kind = '装甲軍団'

    return f'{fpre}第{n}{"SS" if i["ss"] else ""}{kind}'


ARMY_INFO = {}
PZG = {'guderian': 2, 'kleist': 1, 'hoth': 3, 'hoepner': 4, 'höpner': 4, 'west': 5, 'afrika': 'Afrika'}


def army_key(s):
    s0 = re.sub(r'\s+', ' ', (s or '').strip())
    if not s0 or re.match(r'^(-|—|z\.?\s?Vfg|OKH|OKW|BdE|Reserve|unbekannt|\?|in Aufst|direkt|Heimat|WK|Wehrkreis|Befehlshaber|Militär|Mil\.|W\.?\s?Befh)', s0, re.I):
        return None
    sl = s0.lower()
    f = re.search(r'(ital|ung|rum|kroat|bulg|slow|finn)\.', sl) or re.search(r'(italien|ungar|rumän)', sl)
    fk = {'ital': 'ital', 'italien': 'ital', 'ung': 'ung', 'ungar': 'ung', 'rum': 'rum', 'rumän': 'rum'}.get(f.group(1)) if f else None
    m = re.search(r'(\d{1,2})\.?\s*(?:pz\.?\s?|panzer-?\s?)(?:armee|aok)|pz\.?\s?aok\s?(\d{1,2})|panzergruppe\s?(\d)|pz\.?\s?gr(?:uppe|\.)?\s?(\d)', sl)
    if m and not fk:
        n = next(x for x in m.groups() if x)
        return reg_army('PzA' + n, s0)
    m = re.search(r'(?:panzergruppe|pz\.?\s?gr\w*\.?|gruppe)\s+(?:von\s)?(guderian|kleist|hoth|hoepner|höpner|west|afrika)', sl)
    if m:
        return reg_army('PzA' + str(PZG[m.group(1)]), s0)
    if re.search(r'(panzerarmee|pz\.?\s?armee) afrika|panzergruppe afrika|deutsch-ital', sl):
        return reg_army('PzAAfrika', s0)
    m = re.search(r'(\d{1,2})\.?\s*(?:geb\.?\s?|gebirgs-?)(?:armee|aok)|geb\.?\s?aok\s?(\d+)', sl)
    if m or re.search(r'lappland', sl):
        return reg_army('GebA20', s0)
    if re.search(r'norwegen', sl):
        return reg_army('ANorwegen', s0)
    m = re.search(r'(\d)\.?\s*(?:fallsch\w*\.?|fs\.?)\s*-?\s*(?:armee|aok)', sl)
    if m:
        return reg_army('FsA' + m.group(1), s0)
    m = re.search(r'^(\d{1,2})\.?\s*(?:[a-z]+\.\s*)?(?:armee|aok)\b|aok\s?(\d{1,2})\b', sl)
    if m:
        n = m.group(1) or m.group(2)
        return reg_army(('F' + fk if fk else '') + 'A' + n, s0)
    m = re.search(r'armee-?\s?abt(?:eilung|\.)?\s*([\w\-äöüß]+)|^a\.\s?a\.\s?([\w\-äöüß]+)', sl)
    if m:
        nm = (m.group(1) or m.group(2)).capitalize()
        return reg_army('AA' + nm, s0)
    m = re.search(r'armeegr(?:uppe|\.)?\s+([\w\-äöüß]+)', sl)
    if m:
        return reg_army('AG' + m.group(1).capitalize(), s0)
    if re.search(r'ostpreu', sl):
        return reg_army('AOstpreussen', s0)
    if re.search(r'^samland', sl):
        return reg_army('AASamland', s0)
    if re.search(r'ligurien', sl):
        return reg_army('ALigurien', s0)
    m = re.search(r'armee\s+([A-Za-zäöüß\-]+)', s0, re.I)
    if m:
        return reg_army('A' + m.group(1), s0)
    return None


def reg_army(k, raw):
    ARMY_INFO.setdefault(k, collections.Counter())[raw] += 1
    return k


def army_label(k):
    m = re.match(r'^PzA(\d+)$', k)
    if m:
        return f'第{m.group(1)}装甲軍'
    if k == 'PzAAfrika':
        return 'アフリカ装甲軍'
    if k == 'GebA20':
        return '第20山岳軍'
    if k == 'ANorwegen':
        return 'ノルウェー軍'
    m = re.match(r'^FsA(\d)$', k)
    if m:
        return f'第{m.group(1)}降下猟兵軍'
    m = re.match(r'^F(ital|ung|rum|kroat|bulg|slow|finn)A(\d+)$', k)
    if m:
        return {'ital': 'イタリア', 'ung': 'ハンガリー', 'rum': 'ルーマニア'}.get(m.group(1), m.group(1)) + f'第{m.group(2)}軍'
    m = re.match(r'^A(\d+)$', k)
    if m:
        return f'第{m.group(1)}軍'
    AAJ = {'Narvik': 'ナルヴィク', 'Fretter-pico': 'フレッター＝ピコ', 'Hollidt': 'ホリト', 'Kempf': 'ケンプ', 'Narwa': 'ナルヴァ', 'Serbien': 'セルビア',
           'Zangen': 'ツァンゲン', 'Samland': 'ザムラント', 'Felber': 'フェルバー', 'Lanz': 'ランツ', 'Grasser': 'グラッサー', 'Steiner': 'シュタイナー',
           'Kleffel': 'クレッフェル', 'Witzleben': 'ヴィッツレーベン', 'Strachwitz': 'シュトラハヴィッツ', 'Wöhler': 'ヴェーラー', 'Balck': 'バルク', 'Fretter-Pico': 'フレッター＝ピコ',
           'Gotenhafen': 'ゴーテンハーフェン', 'Ostpreussen': '東プロイセン', 'Weichs': 'ヴァイクス', 'Kühne': 'キューネ', 'Hoth': 'ホト'}
    if k.startswith('AA'):
        return f'{AAJ.get(k[2:], k[2:])}軍支隊'
    if k.startswith('AG'):
        return f'{AAJ.get(k[2:], k[2:])}軍集団群'.replace('軍集団群', '軍群')
    if k == 'AOstpreussen':
        return '東プロイセン軍'
    if k == 'ALigurien':
        return 'リグーリア軍'
    return k[1:] + '軍'


HG_MAP = [(r'^(Nord-?\s?ukr|Nordurk|Nord-Ukraine)', 'Nordukraine', '北ウクライナ軍集団'), (r'^Süd-?\s?ukr', 'Südukraine', '南ウクライナ軍集団'),
          (r'^Kurland', 'Kurland', 'クールラント軍集団'), (r'^Weichsel', 'Weichsel', 'ヴァイクセル軍集団'), (r'^Don\b', 'Don', 'ドン軍集団'),
          (r'^Mitte', 'Mitte', '中央軍集団'), (r'^Süd\b|^Süd$', 'Süd', '南方軍集団'), (r'^Nord\b|^Nord$', 'Nord', '北方軍集団'),
          (r'^Afrika', 'Afrika', 'アフリカ軍集団'), (r'^Ostmark', 'Ostmark', 'オストマルク軍集団'), (r'^Oberrhein', 'Oberrhein', '上ライン軍集団'),
          (r'^(OB\.?\s?Süd ?west|Ob\.?\s?Südwest)', 'OBSW', '南西方面総軍'), (r'^(OB\.?\s?Süd ?ost|Südost|Südosten)', 'OBSO', '南東方面総軍'),
          (r'^(OB\.?\s?Süd|Ob\.?\s?Süd)\b', 'OBS', '南方総軍'), (r'^(OB\.?\s?West|Ob West|West$)', 'OBW', '西方総軍'),
          (r'^(OB\.?\s?Nord-?west|Ob\.?\s?Nordwest|Nord-?West)', 'OBNW', '北西方面総軍'),
          (r'^(Heeresgruppe\s)?([A-H])\b', None, None), (r'^(OKH|OKH-Reserve)', 'OKH', '陸軍総司令部（OKH）'), (r'^OKW', 'OKW', '国防軍最高司令部（OKW）'),
          (r'^(AOK Norwegen|Norwegen|Dänemark|Wehrmachts?-?\s?Befh)', 'OKW', '国防軍最高司令部（OKW）')]


def hg_key(s):
    s0 = re.sub(r'\s+', ' ', (s or '').strip())
    if not s0 or s0 in ('-', '?'):
        return None
    for pat, k, lab in HG_MAP:
        m = re.match(pat, s0)
        if m:
            if k is None:
                return 'HG' + m.group(2)
            return k
    return None


def hg_label(k):
    for pat, kk, lab in HG_MAP:
        if kk == k:
            return lab
    if k.startswith('HG'):
        return k[2:] + '軍集団'
    return k


HG_PARENT = {'OKH': ROOTHQ, 'OKW': ROOTHQ}
EAST_HG = {'Nord', 'Mitte', 'Süd', 'HGA', 'HGB', 'Don', 'Nordukraine', 'Südukraine', 'Kurland', 'Weichsel', 'Ostmark'}


def hg_parent(k, t):
    if k in ('OKH', 'OKW'):
        return ROOTHQ
    if k == 'HGB' and t < tidx(1941, 6):
        return 'OKH'
    if k == 'HGA' and t < tidx(1941, 6):
        return 'OKH'
    if k in EAST_HG or k in ('HGA', 'HGB'):
        return 'OKH'
    return 'OKW'


# ---------------------------------------------------------------- 師団
PREWAR = {}
for l in open(ROOT + '/data/prewar.txt', encoding='utf-8'):
    if l.strip() and not l.startswith('#'):
        a, b, c = l.strip().split('|')
        PREWAR[a] = (int(b[:4]), int(b[5:7]), c)


def main():
    U = json.load(open(ROOT + '/data/units.json'))
    if os.path.exists(ROOT + '/data/units_brig.json'):
        U += json.load(open(ROOT + '/data/units_brig.json'))
    divs = []
    PL = {}  # 表示名 → [lat, lon, group]
    unres = collections.Counter()

    def addplace(name, ll):
        if name not in PL:
            PL[name] = [round(ll[0], 3), round(ll[1], 3), GROUPS[group_of(ll[0], ll[1])]]
        return name

    for u in U:
        if u['kind'] != 'div' or not u['rows']:
            continue
        names = u['names'] or [u['id']]
        if FOREIGN.search(' '.join(names)) and not re.search(r'kroat|russ', ' '.join(names)):
            continue
        t = 'brig' if u.get('brig') else dtype(names, u['dir'])
        cands = [n for n in names if re.search(r'Division|Brigade|Div\.', n)] or names
        numd = [n for n in cands if re.match(r'^\(?\d', n)]
        nm = (numd or cands)[-1]
        nm = re.sub(r'\s+\d+\.$', '', nm).strip()
        nm = re.sub(r'(?<=[a-z)])\d+\.?$', '', nm).strip()
        # 地名・上級（txs は記録の日付そのもの。月の端数で表す）
        evs = []
        txs = []
        for y, m, d, k, a, h, o in u['rows']:
            ti = tidx(y, m) + (1 if d >= 21 else 0)
            if ti > TMAX:
                continue
            ti = max(ti, 0)
            evs.append([ti, k, a, h, o])
            txs.append(max(0.0, tidx(y, m) + (0.5 if d == 0 else (d - 1) / calendar.monthrange(y, m)[1])))  # 日のない記録はその月の半ば
        if not evs:
            continue
        home = wk_of(u['form'][3] if u['form'] else '') or wk_of(u['form'][2] if u['form'] and u['form'][2] else '')
        tr = []
        cur = None
        ex = {}
        for (ti, k, a, h, o), tx in zip(evs, txs):
            o2 = re.sub(r'\(Lagekarte\)', '', o).strip(' ,')
            p = None
            wk = wk_of(o2) or wk_of(h) or wk_of(k)
            if re.match(r'^(Heimat|Reich|Deutschland|Heimatkriegsgebiet|Heimatgarnison|beurlaubt)', o2) or (not o2 and re.search(r'BdE|beurl|Heimat', k + a + h)):
                w = wk or home
                if w:
                    p = addplace(f'{WK[w][0]}（第{w}軍管区）', WK[w][1:])
                elif cur and PL[cur][2] == 'ドイツ本国':
                    p = cur
                else:
                    p = addplace('ドイツ本国', (51.2, 10.5))
            elif wk and re.match(r'^(WK|Wehrkreis|im Wehrkreis)', o2):
                p = addplace(f'{WK[wk][0]}（第{wk}軍管区）', WK[wk][1:])
            elif o2 and not NONPLACE.match(o2):
                ll = resolve(o2)
                if ll:
                    p = addplace(o2, ll)
                else:
                    unres[o2] += 1
            if p is None:
                p = cur
            if p is None:
                continue
            if p != cur:
                if tr and tr[-1][0] == ti:
                    tr[-1][1] = p
                else:
                    tr.append([ti, p])
                ex.setdefault((ti, p), tx)
                cur = p
        if not tr:
            continue
        # 編成（開戦前）
        f = u['form']
        if nm in PREWAR:
            py, pm, pp = PREWAR[nm]
            f = [py, pm, pp, None]
        if f and f[0] and f[1]:
            ft = tidx(f[0], f[1])
            if ft < tr[0][0]:
                fp = None
                if f[2]:
                    w = wk_of(f[2])
                    if w:
                        fp = addplace(f'{WK[w][0]}（第{w}軍管区）', WK[w][1:])
                    else:
                        ll = resolve(f[2])
                        if ll:
                            fp = addplace(f[2], ll)
                if not fp and f[3] and wk_of(f[3]):
                    w = wk_of(f[3])
                    fp = addplace(f'{WK[w][0]}（第{w}軍管区）', WK[w][1:])
                if fp and fp != tr[0][1]:
                    tr.insert(0, [max(0, ft), fp])
                elif fp:
                    tr[0][0] = max(0, ft)
        # 上級部隊（月ごと）
        sup = []  # [t, ckey, akey, hkey]
        for ti, k, a, h, o in evs:
            ck = corps_key(k)
            ak = army_key(a) or (army_key(k) if re.search(r'Armee|AOK', k) else None)
            hk = hg_key(h) or (hg_key(a) if not ak else None)
            sup.append([ti, ck, ak, hk])
        divs.append({'u': u, 't': t, 'nm': nm, 'names': names, 'tr': tr, 'sup': sup, 'evs': evs, 'ex': ex})
    print('divisions', len(divs), 'places', len(PL), 'unresolved', sum(unres.values()))
    json.dump(CACHE, open(CACHE_F, 'w'), ensure_ascii=False, indent=0)
    return divs, PL, unres


if __name__ == '__main__':
    divs, PL, unres = main()
    print(unres.most_common(40))


# ---------------------------------------------------------------- 組み立て
MONTHS = {'januar': 1, 'februar': 2, 'märz': 3, 'april': 4, 'mai': 5, 'juni': 6, 'juli': 7, 'august': 8, 'september': 9, 'oktober': 10, 'november': 11, 'dezember': 12}
FATE_V = r'(aufgelöst|vernichtet|umbenannt|umgegliedert|Gefangenschaft|kapitul|aufgerieben|zerschlagen|eingegliedert|aufgegangen)'


def end_of(d):
    u = d['u']
    last = max(e[0] for e in d['evs'])
    ly = T0Y + (T0M - 1 + last) // 12
    F = u['fate']
    kind = 'annihilated' if F['v'] else 'renamed' if F['r'] else 'disbanded' if F['a'] else None
    if last >= tidx(1945, 1):
        return None, None, kind
    best = None
    for y, m in F['d']:
        t = tidx(y, m)
        if last - 1 <= t <= last + 14 and (best is None or t > best):
            best = t
    if best is None:
        best = min(last + 1, tidx(ly, 12))
    return min(best + 1, TMAX + 1), last, kind or 'disbanded'


# 同じ名の軍集団が改称・再編で一時なくなっていた期間（始, 終＝含まない）
HG_GAPS = {'Süd': [('1939-11', '1941-04'), ('1942-07', '1943-02'), ('1944-04', '1944-10')],
           'HGA': [('1941-04', '1942-07'), ('1944-04', '1944-10')],
           'HGB': [('1941-04', '1942-07'), ('1943-02', '1943-07')],
           'HGC': [('1941-04', '1943-11')],
           'Nord': [('1939-11', '1941-04')],
           'Mitte': [('1935-03', '1941-04')]}
HG_END = {'HGA': '1945-02', 'Nordukraine': '1944-10', 'Südukraine': '1944-10', 'OBSO': '1943-09', 'Afrika': '1943-06'}
NOSUP_BRIG = '上級部隊の記載がない旅団'
HG_START = {'Nordukraine': '1944-04', 'Südukraine': '1944-04'}


def assemble(divs, PL):
    # 月ごとの上級（師団）
    for d in divs:
        e = d['e']
        s0 = d['tr'][0][0]
        end = (e if e is not None else TMAX + 1)
        if end <= s0:
            end = s0 + 1
            d['e'] = end
        d['end'] = end
        mon = {}
        cur = [None, None, None]
        si = 0
        sup = d['sup']
        for t in range(s0, end):
            while si < len(sup) and sup[si][0] <= t:
                cur = sup[si][1:]
                si += 1
            mon[t] = tuple(cur)
        d['mon'] = mon
    # 軍団→軍、軍→軍集団（月ごとの多数決）
    c2a = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    c2h = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    a2h = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for d in divs:
        for t, (ck, ak, hk) in d['mon'].items():
            if ck and ak:
                c2a[ck][t][ak] += 1
            elif ck and hk:
                c2h[ck][t][hk] += 1
            if ak and hk:
                a2h[ak][t][hk] += 1

    def series(M):
        out = {}
        for k, byt in M.items():
            ts = sorted(byt)
            out[k] = {t: byt[t].most_common(1)[0][0] for t in ts}
        return out
    C2A, C2H, A2H = series(c2a), series(c2h), series(a2h)

    def lookup(S, k, t):
        m = S.get(k)
        if not m:
            return None
        if t in m:
            return m[t]
        prev = [x for x in m if x <= t]
        if prev:
            return m[max(prev)]
        return m[min(m)]
    LBL = {}

    def lab_c(k):
        return LBL.setdefault(('c', k), corps_label(k))

    def lab_a(k):
        return LBL.setdefault(('a', k), army_label(k))

    def lab_h(k):
        return LBL.setdefault(('h', k), hg_label(k))

    def chain(ck, ak, hk, t):
        """[(種別, キー), …] 下から上へ"""
        c = []
        if ck and ck.startswith('N:Gruppe') and sum(CORPS_INFO[ck]['raw'].values()) < 4:
            ck = None
        if ck:
            c.append(('c', ck))
            if not ak:
                ak = lookup(C2A, ck, t)
            if not ak and not hk:
                hk = lookup(C2H, ck, t)
        if ak:
            c.append(('a', ak))
            if not hk:
                hk = lookup(A2H, ak, t)
        if hk:
            c.append(('h', hk))
        return c
    # 各司令部の月ごとの隷下師団
    subs = collections.defaultdict(lambda: collections.defaultdict(list))
    for d in divs:
        for t, (ck, ak, hk) in d['mon'].items():
            for kk in chain(ck, ak, hk, t):
                subs[kk][t].append(d)
    # 司令部の所在＝隷下師団の位置の中心に最も近い師団の所在
    import math

    def pos(d, t):
        p = None
        for tt, pp in d['tr']:
            if tt <= t:
                p = pp
        return p
    hqs = []
    for kk, byt in subs.items():
        if kk[0] == 'h' and kk[1] in ('OKH', 'OKW'):
            continue
        ts = sorted(byt)
        tr = []
        for t in ts:
            ps = [pos(d, t) for d in byt[t]]
            ps = [p for p in ps if p]
            if not ps:
                continue
            la = sum(PL[p][0] for p in ps) / len(ps)
            lo = sum(PL[p][1] for p in ps) / len(ps)
            # sorted：同じ距離の候補が並んだときに、実行のたびに選ぶ地名が変わらないようにする（set の順は実行ごとに変わる）
            best = min(sorted(set(ps)), key=lambda p: (PL[p][0] - la) ** 2 + ((PL[p][1] - lo) * math.cos(math.radians(la))) ** 2)
            if not tr or tr[-1][1] != best:
                tr.append([t, best])
        if not tr:
            continue
        # 隷下の師団がいる月のまとまり（3か月以内の空きはつなぐ）のうち、最も大きいものを存続期間とする
        # 同じ名の司令部が間を置いて再編された場合（南方軍集団など）は、隷下のない期間を「空白」として残す
        runs = []
        for t in ts:
            if runs and t - runs[-1][-1] <= 2:
                runs[-1].append(t)
            else:
                runs.append([t])
        wt = lambda r: sum(len(byt[t]) for t in r)
        best = max(runs, key=wt)
        keep = [r for r in runs if r is best or (wt(r) >= 8 and len(r) >= 2)]
        first, last = keep[0][0], keep[-1][-1]
        gaps = [[a[-1] + 1, b[0]] for a, b in zip(keep, keep[1:])]
        if kk[0] == 'h':  # 軍集団は改称・再編の時期が分かっているので、それで空白を決める
            first, last = min(ts), max(ts)
            gaps = [[tidx(*map(int, a.split('-'))), tidx(*map(int, b.split('-')))] for a, b in HG_GAPS.get(kk[1], [])]
            if kk[1] in HG_START:
                first = max(first, tidx(*map(int, HG_START[kk[1]].split('-'))))
            if kk[1] in HG_END:
                last = min(last, tidx(*map(int, HG_END[kk[1]].split('-'))) - 1)
            gaps = [g for g in gaps if first < g[1] and g[0] <= last]
            while gaps and gaps[0][0] <= first:
                first = gaps.pop(0)[1]
            while gaps and gaps[-1][1] > last:
                last = gaps.pop()[0] - 1
        alive = lambda t: first <= t <= last and not any(g[0] <= t < g[1] for g in gaps)
        tr = [x for x in tr if alive(x[0])] or tr[:1]
        if tr[0][0] > first:
            tr[0][0] = first
        for g in gaps:  # 空白のあとは、その時期の最初の所在から始める
            nx = [x for x in tr if x[0] >= g[1]]
            if nx and nx[0][0] > g[1]:
                nx[0][0] = g[1]
        hqs.append({'kk': kk, 'tr': tr, 'first': first, 'last': last, 'gaps': gaps, 'n': max(len(byt[t]) for r in keep for t in r)})
    return C2A, C2H, A2H, chain, lab_c, lab_a, lab_h, hqs, subs


def fmt_ym(t):
    m = T0M - 1 + t
    return f'{T0Y + m // 12}年{m % 12 + 1}月'


TJ = {'inf': '歩兵', 'mtn': '山岳・猟兵', 'pz': '装甲', 'pzg': '装甲擲弾兵・自動車化', 'cav': '騎兵', 'ss': '武装SS', 'lw': '空軍（降下猟兵・空軍野戦）', 'sec': '保安・予備・訓練・要塞'}


MONRE = r'(Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember)'


def clean_cmd(n):
    """師団長の名前に混ざった日付・注記を落とす"""
    n = re.sub(r'\s*\(.*$', '', n)
    n = re.sub(r'\s+\*.*$', '', n)
    n = re.sub(r'\s+weitere\b.*$', '', n)
    n = re.sub(r'\s+\d.*$', '', n)
    n = re.sub(r'\s+(Die|Für|bis|im|am|mit|seit|ab|' + MONRE[1:-1] + r')\b(?!.*\b(von|zu)\b).*$', '', n) if re.search(r'\s' + MONRE + r'\s*$|\s(Die|Für|bis|im|am|mit|seit|ab)\s', n) else n
    m = re.match(r'^([A-ZÄÖÜ][\wäöüß\-]+),\s*([A-ZÄÖÜ][\wäöüß\-]+)$', n)
    if m:
        n = m.group(2) + ' ' + m.group(1)
    return n.strip(' ,-–')


def fate_ja(d):
    F = d['u']['fate']
    if d['e'] is None:
        return {'ru': '終戦時にソ連軍に降伏', 'us': '終戦時に米軍に降伏', 'uk': '終戦時に英軍に降伏', 'yu': '終戦時にユーゴスラヴィア軍に降伏', 'x': '終戦時に降伏'}.get(F['cap'], '終戦時に存在')
    if d['ek'] == 'surr':
        return {'ru': 'ソ連軍に', 'us': '米軍に', 'uk': '英軍に', 'yu': 'ユーゴスラヴィア軍に'}.get(F['cap'], '') .join(['1945年4〜5月に', '降伏'])
    w = {'annihilated': '壊滅', 'renamed': '改称・改編', 'disbanded': '解隊'}[d['ek']]
    return f'{fmt_ym(d["e"] - 1 if d["ek"] == "annihilated" else d["e"])}ごろ{w}'


SNAP_FROM, SNAP_TO = tidx(1942, 11), tidx(1945, 5)
LOG = []
CUT = []


GENERIC = {'Frankreich', 'France', 'Polen', 'Norwegen', 'Ostpreußen', 'Ostpreussen', 'Brittany', 'Bretagne', 'Nordfrankreich', 'Nord-Frankreich', 'Kroatien',
           'ドイツ本国', 'Niederlande', 'Holland', 'Ungarn', 'Kanalküste', 'Kanal', 'Belgien', 'Serbien', 'Schlesien', 'Atlantik', 'Atlantikküste', 'Oberitalien',
           'Norditalien', 'Nord-Italien', 'Italien', 'Dänemark', 'Südfrankreich', 'Süd-Frankreich', 'Rumänien', 'Finnland', 'Südrußland', 'Südrussland', 'Griechenland',
           'Ukraine', 'NW-Frankreich', 'Nordwestfrankreich', 'Nordwest-Frankreich', 'Nordwesten Frankreich', 'Westfrankreich', 'West-Frankreich', 'Mittelrußland', 'Rußland',
           'Nordrußland', 'Litauen', 'Lettland', 'Estland', 'Weißrußland', 'Weißruthenien', 'Balkan', 'Afrika', 'Nordafrika', 'Libyen', 'Westpreußen', 'West Prussia',
           'Pommern', 'Jugoslawien', 'Slowakei', 'Slovakei', 'Böhmen', 'Mähren', 'Generalgouvernement', 'General-Gouvernement', 'Mittelfrankreich', 'Süditalien',
           'Mittelitalien', 'Bulgarien', 'Albanien', 'Ostfrankreich', 'Nordungarn', 'Ostungarn', 'Westungarn', 'Südpolen', 'Nordpolen', 'Baltikum', 'Ostmark',
           'Österreich', 'Tunesien', 'Süddeutschland', 'Norddeutschland', 'Westdeutschland', 'Oberschlesien', 'Mittelschlesien', 'Sachsen', 'Bayern', 'Lothringen', 'Elsaß'}


BIG = {'Frankreich', 'France', 'Polen', 'Norwegen', 'Rußland', 'Ukraine', 'Italien', 'ドイツ本国', 'Südrußland', 'Südrussland', 'Mittelrußland', 'Nordrußland',
       'Balkan', 'Afrika', 'Nordafrika', 'Libyen', 'Jugoslawien', 'Finnland', 'Rumänien', 'Griechenland', 'Generalgouvernement', 'General-Gouvernement', 'Ungarn'}


GCOUNTRY = [(r'frankreich|France|Bretagne|Brittany|Kanal|Atlantik|Elsaß|Lothringen', {'France'}), (r'italien', {'Italy'}), (r'ungarn', {'Hungary'}),
            (r'polen|Generalgouvernement|General-Gouvernement', {'Poland'}), (r'rußland|russland', {'Russia'}), (r'Niederlande|Holland', {'Netherlands'}),
            (r'Belgien', {'Belgium'}), (r'Estland', {'Estonia'}), (r'Lettland', {'Latvia'}), (r'Litauen', {'Lithuania'}), (r'Rumänien', {'Romania'}),
            (r'Norwegen', {'Norway'}), (r'Dänemark', {'Denmark'}), (r'Finnland', {'Finland', 'Russia'}), (r'Griechenland', {'Greece'}), (r'Kroatien', {'Croatia', 'Bosnia and Herz.'}),
            (r'Serbien', {'Serbia', 'Kosovo', 'Montenegro', 'Macedonia'}), (r'Bulgarien', {'Bulgaria'}), (r'Albanien', {'Albania'}), (r'Slowakei|Slovakei', {'Slovakia'}),
            (r'Ukraine', {'Ukraine'}), (r'Weißrußland|Weißruthenien', {'Belarus'}), (r'Libyen', {'Libya'}), (r'Tunesien', {'Tunisia'}), (r'Böhmen|Mähren', {'Czechia'}),
            (r'Österreich|Ostmark', {'Austria'}), (r'ドイツ本国|deutschland|preußen|preussen|Pommern|schlesien|Sachsen|Bayern|Prussia', {'Germany'})]


def generic_countries(p):
    out = set()
    for rx, cs in GCOUNTRY:
        if re.search(rx, p, re.I):
            out |= cs
    return out


def is_generic(p):
    segs_ = [x.strip(' .') for x in re.split(r'[,/;()]|\s-\s| und ', p) if x.strip(' .')]
    return bool(segs_) and all(x in GENERIC for x in segs_)


def refine_generic(divs, PL):
    """「フランス」のような国名・地方名だけの所在を、同じ月に同じ軍団（なければ軍）の隷下にいた部隊の具体的な所在から絞り込む"""
    import math
    def months(d):
        end = d['e'] if d['e'] is not None else TMAX + 1
        out = {}
        tr = d['tr']
        for k, (t, p) in enumerate(tr):
            t1 = tr[k + 1][0] if k + 1 < len(tr) else end
            for m in range(t, max(t1, t + 1)):
                out[m] = p
        cur = [None, None, None]
        si = 0
        sup = {}
        for m in sorted(out):
            while si < len(d['sup']) and d['sup'][si][0] <= m:
                cur = d['sup'][si][1:]
                si += 1
            sup[m] = tuple(cur)
        return out, sup
    M = [months(d) for d in divs]
    byc = collections.defaultdict(list)
    bya = collections.defaultdict(list)
    for i, (pm, sm) in enumerate(M):
        for m, p in pm.items():
            if is_generic(p):
                continue
            ck, ak, hk = sm[m]
            if ck:
                byc[(m, ck)].append((i, p))
            if ak:
                bya[(m, ak)].append((i, p))
    n = 0
    for i, d in enumerate(divs):
        pm, sm = M[i]
        newp = {}
        for m, p in pm.items():
            if not is_generic(p):
                continue
            ck, ak, hk = sm[m]
            la, lo = PL[p][0], PL[p][1]
            rad = 900 if any(x in BIG for x in re.split(r'[,/;()]', p)) else 350
            best = None
            for pool in ((byc.get((m, ck)) if ck else None), (bya.get((m, ak)) if ak else None)):
                if not pool:
                    continue
                cs = generic_countries(p)
                c = collections.Counter(q for j, q in pool if j != i and PL[q][2] == PL[p][2] and (not cs or country_of(PL[q][0], PL[q][1]) in cs)
                                        and math.hypot(PL[q][0] - la, (PL[q][1] - lo) * math.cos(math.radians(la))) * 111 < rad)
                if c:
                    best = c.most_common(1)[0][0]
                    break
            if best:
                k = f'{p}@{best}'
                if k not in PL:
                    PL[k] = PL[best][:3]
                newp[m] = k
                n += 1
        if newp:
            out = []
            for m in sorted(pm):
                q = newp.get(m, pm[m])
                if not out or out[-1][1] != q:
                    out.append([m, q])
            d['tr'] = out
    print('refined generic months', n)


def fine_adjust(out, PL, step=1 / 6):
    """ページで見る日単位の時間で、部隊が勢力圏の外に出ないように所在の切り替わりを直す。
    ・前線が下がって勢力圏の外に残るとき：次の所在が圏内ならそこへ早めに向かい、なければ最寄りの圏内の地名（推定）へ移る
    ・記録の所在が前線より先にあるとき：前の所在（圏内）で待ち、圏内になってから着く。最後まで圏外なら最寄りの圏内の地名（推定）に置く
    tr の要素に3つ目の値があれば、それは前の所在を出発する時刻（ページの移動の始まり）"""
    import math
    from shapely.geometry import Polygon, Point
    from shapely.ops import unary_union
    from shapely.prepared import prep
    F = json.load(open(ROOT + '/front/front.json'))
    T0 = tidx(1941, 6) + 0.7
    cache = {}

    def terr(t):
        ks = tuple(c['id'] for c in F['chunks'] if c['s'] <= t + 1e-6 < c['e'])
        if ks not in cache:
            g = unary_union([Polygon(c['p']).buffer(0) for c in F['chunks'] if c['id'] in ks]).buffer(0)
            outer, inner = prep(g.buffer(0.35)), prep(g.buffer(-0.08))
            cand = [p for p, v in PL.items() if '〔推定〕' not in p and '@' not in p and inner.contains(Point(v[1], v[0]))]
            cache[ks] = (outer, cand)
        return cache[ks]

    def inside(p, t):
        return terr(t)[0].contains(Point(PL[p][1], PL[p][0]))

    def nearest(p, t):
        _, cand = terr(t)
        if not cand:
            return None
        la, lo = PL[p][0], PL[p][1]
        c = math.cos(math.radians(la))
        dist = lambda x: math.hypot(PL[x][0] - la, (PL[x][1] - lo) * c) * 111
        best = min(cand, key=dist)
        if dist(best) > 400:
            same = [x for x in cand if PL[x][2] == PL[p][2] and dist(x) <= 1500]
            if same:
                best = min(same, key=dist)
        k = best + '〔推定〕'
        if k not in PL:
            PL[k] = PL[best][:3]
        return k
    n_early = n_delay = n_snap = 0
    for d in out:
        if d['t'] in ('hq', 'ally'):
            continue
        tr = [list(x) for x in d['tr']]
        end = d['e'] if d['e'] is not None else TMAX + 0.99
        res = []
        i = 0
        guard = 0
        while i < len(tr) and guard < 400:
            guard += 1
            t0, p = tr[i][0], tr[i][1]
            t1 = tr[i + 1][0] if i + 1 < len(tr) else end
            res.append(list(tr[i]))
            if t1 <= T0 or t1 - t0 < 1e-3:
                i += 1
                continue
            # この所在にいる間の時刻を見ていく
            s = max(t0, T0) + 0.01
            bad = None
            while s < t1 - 1e-6:
                if not inside(p, s):
                    bad = s
                    break
                s = math.floor(s / step + 1e-6) * step + step + 0.001  # 前線の線が切り替わる時刻（10日ごと）の直後を見る
            if bad is None:
                i += 1
                continue
            arrival = bad <= max(t0, T0) + 0.02
            if arrival and len(res) >= 2 and inside(res[-2][1], bad):
                # 前線より先に着いてしまう：圏内になるまで前の所在で待つ
                s2 = bad
                while s2 < t1 - 1e-6 and not inside(p, s2):
                    s2 += step
                if s2 < t1 - 1e-6:
                    res[-1][0] = round(s2, 3)
                    if len(res[-1]) > 2:
                        res[-1] = res[-1][:2]
                    n_delay += 1
                    i += 1
                    continue
                # この所在にいる間ずっと前線より先：前の所在にとどまる
                res.pop()
                n_delay += 1
                i += 1
                continue
            q = tr[i + 1][1] if i + 1 < len(tr) else None
            if q is not None and not arrival and inside(q, bad) and inside(q, min(t1, end) - 0.01):
                # 前線が下がった：次の所在へ早めに向かう（出発 bad、着くのは最大でも bad+0.3）
                arr = min(t1, bad + 0.2)
                tr[i + 1] = [round(arr, 3), q, round(max(t0 + 0.01, bad - 0.04), 3)]
                n_early += 1
                i += 1
                continue
            sub = nearest(p, bad)
            if sub is None or sub.replace('〔推定〕', '') == p:
                i += 1
                continue
            # 最寄りの圏内の地名へ移り、そこから続きを見る
            tsub = round(bad + (0.0 if arrival else 0.15), 3)
            if arrival:
                res[-1][1] = sub
            else:
                tr.insert(i + 1, [tsub, sub, round(max(t0 + 0.01, bad - 0.04), 3)])
            n_snap += 1
            i += 1
        # 時刻の並びを整える
        clean = []
        for x in res:
            if clean and x[0] <= clean[-1][0] + 0.01:
                x[0] = round(clean[-1][0] + 0.02, 3)
            if len(x) > 2 and (x[2] < (clean[-1][0] if clean else -1) or x[2] >= x[0]):
                x = x[:2]
            if clean and clean[-1][1] == x[1]:
                continue
            clean.append(x)
        if d['e'] is not None:
            clean = [x for x in clean if x[0] < d['e']] or clean[:1]
        d['tr'] = clean
    print('fine adjust: early departures', n_early, 'delayed arrivals', n_delay, 'snapped', n_snap)


def snap_stale(divs, PL):
    """前線が下がったあとも古い所在のままになっている月を、その月の勢力圏の中で最も近い地名の付近（推定）に移す"""
    import math
    from shapely.geometry import Polygon, Point
    from shapely.ops import unary_union
    F = json.load(open(ROOT + '/front/front.json'))
    cache = {}

    def terr(t):
        ks = tuple(c['id'] for c in F['chunks'] if c['s'] <= t < c['e'])
        if ks not in cache:
            g = unary_union([Polygon(c['p']).buffer(0) for c in F['chunks'] if c['id'] in ks]).buffer(0)
            inner = g.buffer(-0.08)
            cand = [p for p, v in PL.items() if '〔推定〕' not in p and inner.contains(Point(v[1], v[0]))]
            cache[ks] = (g.buffer(0.35), cand)
        return cache[ks]
    n = 0
    for d in divs:
        tr = d['tr']
        end = d['e'] if d['e'] is not None else TMAX + 1
        mon = []
        for k, (t, p) in enumerate(tr):
            t1 = tr[k + 1][0] if k + 1 < len(tr) else end
            for m in range(t, max(t1, t + 1)):
                mon.append([m, p])
        # 壊滅・解隊の前の数か月、勢力圏の外の同じ所在のまま残るときは、外に出た月で打ち切る
        if d['e'] is not None and mon:
            k = len(mon)
            while k > 0 and SNAP_FROM <= mon[k - 1][0] < SNAP_TO and mon[k - 1][1] == mon[-1][1] and not terr(mon[k - 1][0])[0].contains(Point(PL[mon[k - 1][1]][1], PL[mon[k - 1][1]][0])):
                k -= 1
            if k < len(mon) and len(mon) - k <= 4 and k > 0 and tr[-1][0] <= mon[k][0]:
                d['e'] = mon[k][0]
                mon = mon[:k]
                CUT.append((d['nm'], d['e']))
        # 終戦の月（1945年5月）に最後の勢力圏の外にいる部隊は、4月中に降伏したものとして5月には出さない
        if d['e'] is None and mon and mon[-1][0] == TMAX:
            g, _ = terr(TMAX)
            if not g.contains(Point(PL[mon[-1][1]][1], PL[mon[-1][1]][0])) and len(mon) > 1:
                d['e'] = TMAX
                d['ek'] = 'surr'
                mon = mon[:-1]
                CUT.append((d['nm'], 'surr'))
        out = []
        for m, p in mon:
            q = p
            if SNAP_FROM <= m < SNAP_TO:
                g, cand = terr(m)
                la, lo = PL[p][0], PL[p][1]
                if not g.contains(Point(lo, la)):
                    nxt = [x for t, x in tr if m < t <= m + 18 and g.contains(Point(PL[x][1], PL[x][0]))]
                    c = math.cos(math.radians(la))
                    if nxt:  # 次に記録された所在が勢力圏内なら、そこへ早めに移す
                        q = nxt[0]
                        LOG.append((-1, d['nm'], m, p, q))
                    elif cand:
                        dist = lambda x: math.hypot(PL[x][0] - la, (PL[x][1] - lo) * c) * 111
                        same = [x for x in cand if PL[x][2] == PL[p][2] and dist(x) <= 1500]
                        best = min(cand, key=dist)
                        if dist(best) > 400:
                            best = min(same, key=dist) if same else None
                        km = dist(best) if best else 0
                        if best:
                            q = best + '〔推定〕'
                            if q not in PL:
                                PL[q] = PL[best][:3]
                            LOG.append((round(km), d['nm'], m, p, best))
                    n += 1
            if not out or out[-1][1] != q:
                out.append([m, q])
        d['tr'] = out
    print('snapped months', n, 'cut', len(CUT))
    json.dump(LOG, open('/tmp/snaplog.json', 'w'), ensure_ascii=False)


def build():
    divs, PL, unres = main()
    for d in divs:
        e, last, kind = end_of(d)
        d['e'], d['ek'] = e, (kind if e is not None else None)
    out = []
    # 系統（同じ番号で前後に続くページ）
    SSKW = [('Leibstandarte', 1), ('LSSAH', 1), ('Reich', 2), ('Totenkopf', 3), ('SSDivTK', 3), ('Polizei-Division', 4), ('SSDivPolizei', 4), ('Wiking', 5), ('Germania', 5),
            ('Nord', 6), ('Prinz Eugen', 7), ('Florian Geyer', 8), ('SS-Kavallerie-Division', 8), ('Hohenstaufen', 9), ('Frundsberg', 10), ('Nordland', 11), ('Hitlerjugend', 12)]

    def fam(d):
        n = re.match(r'^\(?(\d+)', d['nm']) or re.match(r'^(\d+)', d['u']['id'])
        if not n and d['t'] == 'ss':
            s = ' '.join(d['names']) + ' ' + d['u']['id']
            for kw, num in SSKW:
                if kw in s:
                    return (str(num), 'ss')
        if not n:
            return None
        br = 'ss' if d['t'] == 'ss' else 'lw' if d['t'] == 'lw' else 'pz' if d['t'] == 'pz' else 'h'
        return (n.group(1), br)
    byfam = collections.defaultdict(list)
    for d in divs:
        f = fam(d)
        if f:
            byfam[f].append(d)
    used_ids = set()
    for i, d in enumerate(divs):
        u = d['u']
        did = re.sub(r'[^A-Za-z0-9]', '', u['id'])
        while did in used_ids:
            did += 'x'
        used_ids.add(did)
        d['id'] = did
    OKLINK = {('inf', 'pzg'), ('inf', 'mtn'), ('inf', 'inf'), ('pzg', 'pzg'), ('pzg', 'pz'), ('mtn', 'mtn'), ('inf', 'sec'), ('sec', 'inf'), ('sec', 'sec'),
              ('ss', 'ss'), ('lw', 'lw'), ('lw', 'pz'), ('pz', 'pz'), ('cav', 'pz'), ('cav', 'cav')}
    for f, L in byfam.items():
        L.sort(key=lambda d: d['tr'][0][0])
        taken = set()
        for a in L:
            if a['e'] is None:
                continue
            best = None
            for b in L:
                if b is a or id(b) in taken or b['tr'][0][0] <= a['tr'][0][0] or (a['t'], b['t']) not in OKLINK or (a['t'] == 'inf' and b['t'] == 'mtn' and not re.search(r'leichte|Jäger', b['nm'])):
                    continue
                bf = b['u']['form']
                bft = tidx(bf[0], bf[1]) if bf and bf[0] and bf[1] else None
                gap = min(abs(b['tr'][0][0] - a['e']), abs(bft - a['e']) if bft is not None else 99)
                if gap <= 3 and (best is None or gap < best[0]):
                    best = (gap, b, bft)
            if best:
                _, b, bft = best
                taken.add(id(b))
                a['to'] = b['id']
                a['ek'] = 'renamed'
                if bft is not None and bft < b['tr'][0][0]:  # 改称から最初の隷属表までの空白を前の所在で埋める
                    b['tr'].insert(0, [max(bft, 0), b['tr'][0][1]])  # 再編成の地で埋める
                    b['sup'].insert(0, [max(bft, 0)] + (a['sup'][-1][1:] if a['sup'] else [None, None, None]))
                    a['e'] = max(bft, a['tr'][0][0] + 1)
    refine_generic(divs, PL)
    snap_stale(divs, PL)
    C2A, C2H, A2H, chain, lab_c, lab_a, lab_h, hqs, subs = assemble(divs, PL)
    for d in divs:
        u = d['u']
        end = d['e'] if d['e'] is not None else TMAX + 1
        ob = []
        for t in sorted(d['mon']):
            if t >= end:
                break
            ck, ak, hk = d['mon'][t]
            c = chain(ck, ak, hk, t)
            sup = None
            if c:
                kind, k = c[0]
                sup = {'c': lab_c, 'a': lab_a, 'h': lab_h}[kind](k)
            elif d['t'] == 'brig':
                sup = NOSUP_BRIG
            else:
                sup = '陸軍総司令部（OKH）' if t >= tidx(1939, 9) else ROOTHQ
            if not ob or ob[-1][1] != sup:
                ob.append([t, sup])
        grp = []
        for t, p in d['tr']:
            if t < end:
                g = PL[p][2]
                if not grp or grp[-1] != g:
                    grp.append(g)
        trs = [x for x in d['tr'] if x[0] < end] or d['tr'][:1]
        cm = []
        for k, (nm, rk, y, m) in enumerate(u['cmd']):
            s = tidx(y, m) if y and m else ((-1 if trs[0][0] <= 0 else trs[0][0]) if k == 0 else None)
            if s is None:
                continue
            cm.append([clean_cmd(nm), rk, max(-1, s), None])
        cm.sort(key=lambda x: x[2])
        for k in range(len(cm)):
            cm[k][3] = cm[k + 1][2] if k + 1 < len(cm) else end
        cm = [c for c in cm if c[3] > c[2] and c[2] < end]
        f = u['form']
        if d['nm'] in PREWAR:
            f = list(PREWAR[d['nm']]) + [None]
        fstr = f'{f[0]}-{f[1]:02d}' if f and f[0] and f[1] else ymstr(trs[0][0])
        nmj = jname_brig(d['nm']) if d['t'] == 'brig' else jname(d['nm'], d['t'])
        alias = [n for n in d['names'] if n != d['nm']]
        out.append({'par': None, 'w': u['url'], 'id': d['id'], 'n': nmj, 't': d['t'], 'c': d['nm'], 'b': trs[0][1], 'f': fstr,
                    'a': ob[-1][1] if ob else '', 'fl': trs[-1][1], 's': '→'.join(grp) + '。' + fate_ja(d) + (('（別名: ' + '、'.join(alias[:3]) + '）') if alias else ''),
                    'tr': trs, 'e': d['e'], 'ek': d['ek'], 'cm': cm, 'ob': ob, 'st': [], 'to': d.get('to'), '_ex': d.get('ex', {})})
    # 司令部
    HQP = {}
    for u in json.load(open(ROOT + '/data/units.json')):
        if u['kind'] == 'div':
            continue
        nm = (u['names'] or [u['id']])
        k = None
        if u['kind'] == 'corps':
            m = re.match(r'^([IVXLC]+)(SS)?', u['id'])
            if m:
                n = rom2int(m.group(1))
                ss = 'SS' in u['id'] or u['dir'] == 'KorpsSS'
                cat = 'AK'
                k = ('c', f'{cat}{n}{"SS" if ss else ""}')
        elif u['kind'] == 'army':
            k = ('a', army_key(nm[-1]) or army_key(u['id']) or army_key(re.sub(r'(\d+)(\D+)', r'\1. \2', u['id'])))
        elif u['kind'] == 'hg':
            hk = hg_key(re.sub(r'^Heeresgruppe', '', u['id'])) or hg_key(u['id'].replace('Heeresgruppe', 'Heeresgruppe '))
            k = ('h', hk)
        if k and k[1]:
            HQP.setdefault(k, u)
    arm = {}
    hq_out = []
    rank = {'h': 'hg', 'a': 'army', 'c': 'corps'}
    from shapely.geometry import Polygon as _P2, Point as _Pt2
    from shapely.ops import unary_union as _uu
    _FR = json.load(open(ROOT + '/front/front.json'))
    _tc = {}

    def inside(m, la, lo):
        ks = tuple(c['id'] for c in _FR['chunks'] if c['s'] <= m < c['e'])
        if ks not in _tc:
            _tc[ks] = _uu([_P2(c['p']).buffer(0) for c in _FR['chunks'] if c['id'] in ks]).buffer(0.5)
        return _tc[ks].contains(_Pt2(lo, la))

    def own_rows(src):
        """司令部自身の隷属表 → {月: (所在, 軍団, 軍, 軍集団)}（所在は具体的な地名のみ）"""
        out = {}
        rows = []
        for y, m, dd, kk_, aa, hh, o in src['rows']:
            t = tidx(y, m) + (1 if dd >= 21 else 0)
            if t > TMAX:
                continue
            o2 = re.sub(r'\(Lagekarte\)', '', o or '').strip(' ,')
            p = None
            if o2 and not NONPLACE.match(o2) and not is_generic(o2):
                ll = resolve(o2)
                if ll and 25 <= ll[0] <= 72 and -12 <= ll[1] <= 50:
                    if o2 not in PL:
                        PL[o2] = [round(ll[0], 3), round(ll[1], 3), GROUPS[group_of(ll[0], ll[1])]]
                    p = o2
            rows.append((max(t, 0), p, aa, hh))
        rows.sort(key=lambda r: r[0])
        for i, (t, p, aa, hh) in enumerate(rows):
            t1 = rows[i + 1][0] if i + 1 < len(rows) else t + 1
            for m in range(t, min(max(t1, t + 1), t + 5)):  # 記録から4か月までを有効とする
                out[m] = (p, aa, hh)
        return out
    n_own = 0
    for h in hqs:
        kind, k = h['kk']
        lab = {'c': lab_c, 'a': lab_a, 'h': lab_h}[kind](k)
        src0 = HQP.get((kind, k))
        own = own_rows(src0) if src0 and src0.get('rows') else {}
        # 所在：自身の記録があり、その月の勢力圏の内にあればそれを使う
        if own:
            mon = {}
            for j, (t, p) in enumerate(h['tr']):
                t1 = h['tr'][j + 1][0] if j + 1 < len(h['tr']) else h['last'] + 1
                for m in range(t, max(t1, t + 1)):
                    mon[m] = p
            used = 0
            for m in list(mon):
                o = own.get(m)
                if o and o[0] and inside(m, PL[o[0]][0], PL[o[0]][1]):
                    mon[m] = o[0]
                    used += 1
            if used:
                n_own += 1
                ntr = []
                for m in sorted(mon):
                    if not ntr or ntr[-1][1] != mon[m]:
                        ntr.append([m, mon[m]])
                h['tr'] = ntr
                h['own'] = used / max(1, len(mon))
        # 一時的な遠出を消す：800km以上離れた所に6か月以内だけ行って、元の場所の近く（600km以内）に戻る区間は、
        # 隷下の師団の重心から所在を求めた月に、壊滅後に各地で再建中の師団や転用中の師団の隷属が残っていて
        # 重心がずれたもの（スターリングラード後の第6軍がクロアチアに出るなど）なので、前の所在のままにする。
        # 終わり際の遠出は、あとの「飛ぶ前で打ち切る」処理に任せるので、ここでは戻ってくる区間だけを消す
        def _km(p, q):
            from math import hypot, cos, radians
            return hypot(PL[p][0] - PL[q][0], (PL[p][1] - PL[q][1]) * cos(radians(PL[q][0]))) * 111
        tr_ = h['tr']
        i = 1
        while i < len(tr_) - 1:
            a, b, c = tr_[i - 1][1], tr_[i][1], tr_[i + 1][1]
            if tr_[i + 1][0] - tr_[i][0] <= 6 and _km(a, b) > 800 and _km(b, c) > 800 and _km(a, c) < 600:
                del tr_[i]
                if tr_[i][1] == tr_[i - 1][1]:
                    del tr_[i]
                i = max(1, i - 1)
            else:
                i += 1
        # 上級の推移
        ob = []
        for t in range(h['first'], h['last'] + 1):
            o = own.get(t)
            if o and kind == 'c' and o[1] and army_key(o[1]):
                sup = lab_a(army_key(o[1]))
            elif o and kind in ('c', 'a') and o[2] and hg_key(o[2]) and hg_key(o[2]) not in ('OKH', 'OKW'):
                sup = lab_h(hg_key(o[2]))
            elif kind == 'c':
                p = lookup2(C2A, k, t)
                sup = lab_a(p) if p else (lab_h(lookup2(C2H, k, t)) if lookup2(C2H, k, t) else '陸軍総司令部（OKH）')
            elif kind == 'a':
                p = lookup2(A2H, k, t)
                sup = lab_h(p) if p else '陸軍総司令部（OKH）'
            else:
                sup = lab_h(hg_parent(k, t)) if hg_parent(k, t) != ROOTHQ else ROOTHQ
            if not ob or ob[-1][1] != sup:
                ob.append([t, sup])
        arm[lab] = [list(x) for x in ob]
        src = HQP.get((kind, k))
        raw = ''
        if kind == 'c' and k in CORPS_INFO and 'raw' in CORPS_INFO[k]:
            raw = CORPS_INFO[k]['raw'].most_common(1)[0][0]
        elif kind == 'a' and k in ARMY_INFO:
            raw = ARMY_INFO[k].most_common(1)[0][0]
        else:
            raw = k
        cm = []
        if src:
            for j, (nm, rk, y, m) in enumerate(src['cmd']):
                s = tidx(y, m) if y and m else (h['first'] if j == 0 else None)
                if s is not None:
                    cm.append([clean_cmd(nm), rk, max(-1, s), None])
            cm.sort(key=lambda x: x[2])
            for j in range(len(cm)):
                cm[j][3] = cm[j + 1][2] if j + 1 < len(cm) else h['last'] + 1
            cm = [c for c in cm if c[3] > c[2]]
        e = h['last'] + 1 if h['last'] < TMAX else None
        hq_out.append({'par': None, 'w': src['url'] if src else '', 'id': 'H' + re.sub(r'[^A-Za-z0-9]', '', kind + k), 'n': lab, 't': 'hq', 'k': rank[kind], 'an': lab,
                       'c': (src['names'][-1] if src and src['names'] else raw), 'b': h['tr'][0][1], 'f': ymstr(h['first']), 'a': ob[-1][1] if ob else '',
                       'fl': h['tr'][-1][1], 's': (f'所在は司令部自身の隷属表による（全期間の約{round(h["own"] * 100)}%。記録のない月は隷下の師団の所在から求めた概略）' if h.get('own') else '所在は隷下の師団の所在から求めた概略') + f'。最大で{h["n"]}個師団を隷下に置いた月がある',
                       'tr': h['tr'], 'e': e, 'ek': 'disbanded' if e else None, 'cm': cm, 'ob': ob, 'st': [], 'gp': h['gaps']})
        if h['gaps']:
            hq_out[-1]['s'] += '。' + '、'.join(f'{fmt_ym(a)}〜{fmt_ym(b - 1)}' for a, b in h['gaps']) + 'は隷下の部隊がなく、表示していない（改称・再編による空白）'
    print('hq with own location', n_own, 'of', len(hqs))
    # 同盟国の軍（参考表示）。ドイツの部隊を隷下に置いたときにできる同名の司令部の旗は出さない
    FOREIGN_HQ = re.compile(r'^(イタリア|ルーマニア|ハンガリー|フィンランド|ブルガリア|スロヴァキア|クロアチア)')
    hq_out = [h for h in hq_out if not FOREIGN_HQ.match(h['n'])]
    NOCMD = '同盟国の軍（ドイツ軍の指揮下にない時期）'
    arm[NOCMD] = [[0, ROOTHQ]]
    ally_out = []
    for l in open(ROOT + '/data/allies.txt', encoding='utf-8'):
        l = l.rstrip('\n')
        if not l.strip() or l.startswith('#'):
            continue
        f_ = l.split('|') + ['', '']
        n, orig, trs, end, sups, desc, kind, fate = f_[:8]
        kind = kind.strip() or 'army'
        tr = []
        for x in trs.split(';'):
            ym, rest = x.split('=')
            pn, ll = rest.split('@')
            la, lo = map(float, ll.split(','))
            if pn not in PL:
                PL[pn] = [la, lo, GROUPS[group_of(la, lo)]]
            tr.append([tidx(*map(int, ym.split('-'))), pn])
        e = tidx(*map(int, end.split('-'))) if end else None
        ob = [[tidx(*map(int, x.split('=')[0].split('-'))), x.split('=')[1]] for x in sups.split(';') if x] or [[tr[0][0], NOCMD]]
        if ob[0][0] > tr[0][0]:
            ob.insert(0, [tr[0][0], NOCMD])
        aid = 'X' + re.sub(r'[^A-Za-z0-9]', '', orig)
        ally_out.append({'par': None, 'w': '', 'id': aid, 'n': n, 't': 'ally', 'k': kind, 'c': orig, 'b': tr[0][1], 'f': ymstr(tr[0][0]), 'a': ob[-1][1],
                         'fl': tr[-1][1], 's': desc + '（同盟国の軍。所在は一般的な戦史による概略）', 'tr': tr, 'e': e, 'ek': 'disbanded' if e else None,
                         'cm': [], 'ob': ob, 'st': [], 'fate': fate.strip()})
    # 同盟国の軍・軍団は、隷下を持つものだけ編制の木で枝にする
    anames = {a['n'] for a in ally_out}
    for a in ally_out:
        for _, sup in a['ob']:
            if sup != NOCMD and sup not in anames and sup not in arm and not any(h['n'] == sup for h in hq_out):
                print('ally sup?', a['n'], sup)
    parents = {sup for a in ally_out for _, sup in a['ob'] if sup in anames}
    for a in ally_out:
        if a['n'] in parents:
            a['an'] = a['n']
            arm[a['n']] = [list(x) for x in a['ob']]
        if a.get('fate'):
            fa_ = a.pop('fate')
            a['es'] = fa_ if re.match(r'^\d{4}年', fa_) else (f"{fmt_ym(a['e'] - 1)} " if a['e'] is not None else '1945年5月 ') + fa_
        elif a['e'] is not None:
            ds_ = a['s']
            w_ = '降伏' if '降伏し' in ds_ or '降伏した' in ds_ else '壊滅' if re.search('壊滅|全滅', ds_) else '休戦・離反' if re.search('離反|休戦', ds_) else '解体・改編'
            a['es'] = f"{fmt_ym(a['e'] - 1)} {w_}"
        a['s'] = a['s'].replace('（同盟国の軍。', '（同盟国の' + {'army': '軍', 'corps': '軍団', 'div': '師団'}.get(a['k'], '軍') + '。')
    ally_out.sort(key=lambda a: {'army': 0, 'corps': 1, 'div': 2}.get(a['k'], 0))
    print('allied units', len(ally_out), collections.Counter(a['k'] for a in ally_out))
    # 作戦・戦闘
    import math
    events = []
    byid = {d['id']: d for d in divs}
    hqid = {h['kk']: 'H' + re.sub(r'[^A-Za-z0-9]', '', h['kk'][0] + h['kk'][1]) for h in hqs}
    for l in open(ROOT + '/data/events.txt', encoding='utf-8'):
        l = l.rstrip('\n')
        if not l.strip() or l.startswith('#'):
            continue
        f = l.split('|')
        f += [''] * (11 - len(f))
        n, s, e, p, keys, x, k, lab, opp, cmdr, res = f[:11]
        ts, te = tidx(int(s[:4]), int(s[5:7])), tidx(int(e[:4]), int(e[5:7]))
        def fday(ds, end):
            y, m = int(ds[:4]), int(ds[5:7])
            t0 = tidx(y, m)
            if len(ds) < 10:
                return t0 + (1 if end else 0)
            dim = calendar.monthrange(y, m)[1]
            d = int(ds[8:10])
            return t0 + (d if end else d - 1) / dim
        fs, fe = max(0.0, fday(s, False)), fday(e, True)
        ll = resolve(p)
        if not ll:
            print('event place?', p)
            continue
        if p not in PL:
            PL[p] = [round(ll[0], 3), round(ll[1], 3), GROUPS[group_of(ll[0], ll[1])]]
        keys = [x for x in keys.split(',') if x]
        ids = []
        rad = 0.5 if k == '包囲戦' else 1.0
        def collect(keys):
          ids = []
          for d in divs:
              hit = False
              for t in sorted({ts, (ts + te) // 2}):
                  if t not in d['mon']:
                      continue
                  if keys:
                      ck, ak, hk = d['mon'][t]
                      ch = [kk for _, kk in chain(ck, ak, hk, t)]
                      if any(kk in keys for kk in ch):
                          hit = True
                          break
                  else:
                      pp = None
                      for x_ in d['tr']:
                          if x_[0] <= (fs + fe) / 2:
                              pp = x_[1]
                      if pp and math.hypot(PL[pp][0] - ll[0], (PL[pp][1] - ll[1]) * math.cos(math.radians(ll[0]))) < rad:
                          hit = True
                          break
              if hit:
                  ids.append(d['id'])
          return ids
        if not keys and k in ('事件', '降伏'):
            ids = []
        else:
            ids = collect(keys)
        if keys and not any(not str(i_).startswith('H') for i_ in ids):
            ids = collect([])
        for kk, hid in hqid.items():
            if kk[1] in keys:
                ids.append(hid)
        ev = {'n': n, 's': ts, 'e': te, 'fs': round(fs, 3), 'fe': round(fe, 3), 'p': p, 'd': ids, 'x': x, 'k': k}
        if len(s) == 10 or len(e) == 10:
            ev['ds'], ev['de'] = s, e
        for kk_, vv in (('o', opp), ('c', cmdr), ('r', res)):
            if vv.strip():
                ev[kk_] = vv.strip()
        if lab == '*':
            ev['lab'] = 1
        events.append(ev)
    # 軍集団の上（OKH/OKW → 総統大本営）
    arm['陸軍総司令部（OKH）'] = [[0, ROOTHQ]]
    arm['国防軍最高司令部（OKW）'] = [[0, ROOTHQ]]
    arm[ROOTHQ] = [[0, ROOTHQ]]
    arm[NOSUP_BRIG] = [[0, ROOTHQ]]
    places = {k: v for k, v in PL.items()}
    events.sort(key=lambda e: (e['s'], e['e']))
    print('events', len(events), [ (e['n'][:8], len(e['d'])) for e in events][:60])
    def okey(x):
        m = re.match(r'^\(?(\d+)', x['c'] or '')
        return (int(m.group(1)) if m else 99999, x['c'] or '')
    out.sort(key=okey)
    hq_out.sort(key=lambda x: ({'hg': 0, 'army': 1, 'corps': 2}[x['k']], okey(x)))
    # 司令部の所在が終わり際に遠くへ飛ぶとき（改称後に古い名で残った隷属表など）は、飛ぶ前で打ち切る
    import math
    for h in hq_out:
        tr = h['tr']
        end = h['e'] if h['e'] is not None else TMAX + 1
        for k in range(1, len(tr)):
            a, b = PL[tr[k - 1][1]], PL[tr[k][1]]
            km = math.hypot(a[0] - b[0], (a[1] - b[1]) * math.cos(math.radians(a[0]))) * 111
            if km > 900 and end - tr[k][0] <= 7 and tr[k][0] - tr[k - 1][0] <= 3:
                h['e'], h['ek'] = tr[k][0], 'disbanded'
                h['tr'] = tr[:k]
                h['fl'] = tr[k - 1][1]
                h['ob'] = [o for o in h['ob'] if o[0] < h['e']] or h['ob'][:1]
                h['cm'] = [c for c in h['cm'] if c[2] < h['e']]
                break
    # 包囲・孤立した地域にいた月（地図で輪を付ける）
    from shapely.geometry import Polygon as _Poly, Point as _Pt
    KES = [(k['n'], k['s'], k['e'], k['k'], [_Poly(r).buffer(0.08) for r in k['p']]) for k in json.load(open(ROOT + '/front/front.json')).get('kessel', [])]
    def supl(d, m):
        r = None
        for t0, lab in d['ob']:
            if t0 <= m:
                r = lab
        return r
    hits = collections.defaultdict(list)  # (包囲名, 月) → [(部隊, 上級)]
    for d in out:
        end = d['e'] if d['e'] is not None else TMAX + 1
        for k, (t, p) in enumerate(d['tr']):
            t1 = d['tr'][k + 1][0] if k + 1 < len(d['tr']) else end
            pt = _Pt(PL[p][1], PL[p][0])
            for m in range(t, min(t1, end)):
                hit = next(((n, kk) for n, s0, e0, kk, gs in KES if s0 <= m < e0 and any(g.contains(pt) for g in gs)), None)
                if hit:
                    hits[(hit, m)].append((d, supl(d, m)))
    # 大きな包囲では、同じ上級部隊（軍団・軍）の部隊が二つ以上中にいる場合だけ包囲下とする（地域名の代表点で外の部隊を拾うのを避ける）
    marks = collections.defaultdict(list)
    for ((n, kk), m), L in hits.items():
        cnt = collections.Counter(s for _, s in L)
        for d, s in L:
            if kk == 'k' and len(L) > 3 and cnt[s] < 2:
                continue
            marks[id(d)].append((m, n, kk))
    for d in out:
        kz = []
        for m, n, kk in sorted(marks.get(id(d), [])):
            if kz and kz[-1][1] == m and kz[-1][2] == n:
                kz[-1][1] = m + 1
            else:
                kz.append([m, m + 1, n, kk])
        if kz:
            d['kz'] = kz
    print('encircled units', sum(1 for d in out if d.get('kz')))
    # 所在の切り替わりを、月の頭でなく記録の日付にする（推定で置いた所在は月の頭のまま）
    nx = 0
    for d in out:
        ex = d.pop('_ex', {})
        end = d['e'] if d['e'] is not None else TMAX + 1
        prev = None
        ntr = []
        for k, (t, p) in enumerate(d['tr']):
            tt = t
            if k > 0 and '〔推定〕' not in p:
                x = ex.get((t, p.split('@')[0]))
                if x is not None:
                    tt = x
                    nx += 1
            if prev is not None and tt < prev + 0.03:
                tt = prev + 0.03
            if tt >= end:
                tt = end - 0.02
            tt = round(tt, 3)
            ntr.append([tt, p])
            prev = tt
        d['tr'] = ntr
    print('exact-date moves', nx)
    fine_adjust(out, PL)
    for k, v in PL.items():
        if k not in places:
            places[k] = v
    places, ren = kana_places(places)
    hq_out += ally_out
    for d in out + hq_out:
        d['b'] = ren[d['b']]
        d['fl'] = ren[d['fl']]
        d['tr'] = [[x[0], ren[x[1]]] + list(x[2:]) for x in d['tr']]
        d['s'] = d['s']
    for ev in events:
        ev['p'] = ren[ev['p']]
    # 隷属表の記録が欠ける司令部の補い（一般的な戦史による）
    HQ_FIX = {'HhWeichsel': {'pre': [[118.77, 'ドイチュ・クローネ', 53.27, 16.47, 'ドイツ本国', 'Deutsch Krone']],
                             'cm': [['Heinrich Himmler', '親衛隊全国指導者', 118, 120], ['Gotthard Heinrici', '上級大将', 120, 122], ['Kurt von Tippelskirch', '歩兵大将（代行）', 122, 123]],
                             'f': '1945-01', 'note': '1945年1月24日、ソ連軍のヴィスワ＝オーデル攻勢で生じたポンメルンとオーデル川の穴を埋めるために新設された。最初の司令官は野戦指揮の経験に乏しいヒムラー（上ライン軍集団に続く指揮）で、3月20日にハインリーツィに代わった。ベルリンの戦いではゼーロウ高地とオーデル川下流を守り、4月末に北西へ退いた。'}}
    HQ_FIX.update({
        'HaA9': {'cm': [['Johannes Blaskowitz', '上級大将', 62, 63], ['Adolf Strauß', '上級大将', 63, 82], ['Walter Model', '上級大将', 82, 86], ['Albrecht Schubert', '大将（代行）', 86, 90],
                        ['Heinrich von Vietinghoff', '上級大将（代行）', 90, 93], ['Walter Model', '上級大将', 93, 104], ['Josef Harpe', '大将', 104, 110], ['Hans Jordan', '大将', 110, 111],
                        ['Nikolaus von Vormann', '大将', 111, 114], ['Smilo von Lüttwitz', '大将', 114, 118], ['Theodor Busse', '大将', 118, 123]]},
        'HaA2': {'cm': [['Maximilian von Weichs', '上級大将', 55, 88], ['Hans von Salmuth', '大将', 88, 95], ['Walter Weiß', '上級大将', 95, 120], ['Dietrich von Saucken', '大将', 120, 123]]},
        'HaPzA3': {'cm': [['Hermann Hoth', '上級大将', 73, 79], ['Georg-Hans Reinhardt', '上級大将', 79, 113], ['Erhard Raus', '上級大将', 113, 120], ['Hasso von Manteuffel', '大将', 120, 123]]},
        'HaA11': {'cm': [['Eugen Ritter von Schobert', '上級大将', 67, 78], ['Erich von Manstein', '元帥', 78, 92], ['Felix Steiner', 'SS大将', 119, 121], ['Walther Lucht', '大将', 121, 123]]},
    })
    # 指揮官の記録が欠けている主な司令部（一般的な戦史による。年月は着任・離任の月）
    CMS = {
        '南方軍集団': [('Gerd von Rundstedt', '上級大将', '1939-08', '1939-11'), ('Gerd von Rundstedt', '元帥', '1941-06', '1941-12'), ('Walter von Reichenau', '元帥', '1941-12', '1942-02'),
                  ('Fedor von Bock', '元帥', '1942-02', '1942-08'), ('Erich von Manstein', '元帥', '1943-02', '1944-04'), ('Johannes Frießner', '上級大将', '1944-10', '1945-01'),
                  ('Otto Wöhler', '大将', '1945-01', '1945-04'), ('Lothar Rendulic', '上級大将', '1945-04', '1945-06')],
        '南ウクライナ軍集団': [('Ferdinand Schörner', '上級大将', '1944-04', '1944-08'), ('Johannes Frießner', '上級大将', '1944-08', '1944-10')],
        '南方総軍': [('Albert Kesselring', '元帥', '1941-12', '1945-03'), ('Heinrich von Vietinghoff', '上級大将', '1945-03', '1945-06')],
        '南東方面総軍': [('Wilhelm List', '元帥', '1941-06', '1941-10'), ('Walter Kuntze', '大将', '1941-10', '1942-08'), ('Alexander Löhr', '上級大将', '1942-08', '1943-08'), ('Maximilian von Weichs', '元帥', '1943-08', '1945-04')],
        '西方総軍': [('Gerd von Rundstedt', '元帥', '1944-09', '1945-03'), ('Albert Kesselring', '元帥', '1945-03', '1945-06')],
        '北西方面総軍': [('Ernst Busch', '元帥', '1945-03', '1945-06')],
        '第4装甲軍': [('Erich Hoepner', '上級大将', '1941-02', '1942-01'), ('Richard Ruoff', '大将', '1942-01', '1942-06'), ('Hermann Hoth', '上級大将', '1942-06', '1943-12'),
                  ('Erhard Raus', '大将', '1943-12', '1944-05'), ('Josef Harpe', '上級大将', '1944-05', '1944-07'), ('Hermann Balck', '大将', '1944-07', '1944-09'), ('Fritz-Hubert Gräser', '大将', '1944-09', '1945-06')],
        '第6軍': [('Walter von Reichenau', '上級大将', '1939-10', '1942-01'), ('Friedrich Paulus', '大将', '1942-01', '1943-02'), ('Karl-Adolf Hollidt', '大将', '1943-03', '1944-04'),
                 ('Maximilian de Angelis', '大将（代行）', '1944-04', '1944-07'), ('Maximilian Fretter-Pico', '大将', '1944-07', '1944-12'), ('Hermann Balck', '大将', '1944-12', '1945-06')],
        '第8軍': [('Johannes Blaskowitz', '大将', '1939-08', '1939-11'), ('Otto Wöhler', '大将', '1943-08', '1944-12'), ('Hans Kreysing', '大将', '1944-12', '1945-06')],
        '第17軍': [('Carl-Heinrich von Stülpnagel', '大将', '1940-12', '1941-10'), ('Hermann Hoth', '上級大将', '1941-10', '1942-06'), ('Richard Ruoff', '上級大将', '1942-06', '1943-06'),
                  ('Erwin Jaenecke', '上級大将', '1943-06', '1944-05'), ('Karl Allmendinger', '大将', '1944-05', '1944-07'), ('Friedrich Schulz', '大将', '1944-07', '1945-03'), ('Wilhelm Hasse', '大将', '1945-03', '1945-06')],
        '第20山岳軍': [('Eduard Dietl', '上級大将', '1942-01', '1944-06'), ('Lothar Rendulic', '上級大将', '1944-06', '1945-01'), ('Franz Böhme', '大将', '1945-01', '1945-06')],
        'アフリカ装甲軍': [('Erwin Rommel', '大将', '1941-02', '1942-06'), ('Erwin Rommel', '元帥', '1942-06', '1942-09'), ('Georg Stumme', '大将（代行）', '1942-09', '1942-10'), ('Erwin Rommel', '元帥', '1942-10', '1943-03')],
        'ノルウェー軍': [('Nikolaus von Falkenhorst', '上級大将', '1940-04', '1944-12'), ('Lothar Rendulic', '上級大将', '1944-12', '1945-01'), ('Franz Böhme', '大将', '1945-01', '1945-06')],
        'ナルヴィク軍支隊': [('Ferdinand Jodl', '大将', '1944-12', '1945-06')],
        'ホリト軍支隊': [('Karl-Adolf Hollidt', '大将', '1942-12', '1943-03')],
        'ケンプ軍支隊': [('Werner Kempf', '大将', '1943-02', '1943-08')],
        'ナルヴァ軍支隊': [('Johannes Frießner', '大将', '1944-02', '1944-07'), ('Anton Grasser', '大将', '1944-07', '1944-10')],
        'リグーリア軍': [('Rodolfo Graziani', 'イタリア元帥', '1944-08', '1945-05')],
        '第6装甲軍': [('Josef Dietrich', 'SS上級大将', '1944-09', '1945-06')],
        'セルビア軍支隊': [('Hans Felber', '大将', '1944-09', '1944-12')],
    }
    def _ti(ym):
        return tidx(int(ym[:4]), int(ym[5:7]))
    for h in hq_out:
        if h['n'] in CMS:
            h['cm'] = [[a, b, _ti(c), _ti(d)] for a, b, c, d in CMS[h['n']]]
    for h in hq_out:
        fx = HQ_FIX.get(h['id'])
        if not fx:
            continue
        for t_, nm, la, lo, g, orig in fx.get('pre', []):
            places.setdefault(nm, [la, lo, g, orig])
            if not h['tr'] or h['tr'][0][0] > t_:
                h['tr'].insert(0, [t_, nm])
                h['b'] = nm
        if 'cm' in fx:
            h['cm'] = fx['cm']
        if 'f' in fx:
            h['f'] = fx['f']
        if 'note' in fx:
            h['s'] = fx['note'] + h['s']
        if h['ob'] and h['tr'][0][0] < h['ob'][0][0]:
            h['ob'][0][0] = int(h['tr'][0][0])
            arm[h['an']] = [list(x) for x in h['ob']]
    data = {'divs': out + hq_out, 'places': places, 'regions': GROUPS, 'arm': arm, 'events': events, 'rail': load_routes(), 'regs': [], 'ihq': []}
    json.dump(data, open(ROOT + '/data/data.json', 'w'), ensure_ascii=False)
    print('divs', len(out), 'hq', len(hq_out), collections.Counter(x['t'] for x in out), collections.Counter(x['k'] for x in hq_out))
    return data



def load_routes():
    """data/routes.txt → 鉄道・道路の折れ線"""
    import math
    out, bad = [], []
    for l in open(ROOT + '/data/routes.txt', encoding='utf-8'):
        l = l.strip()
        if not l or l.startswith('#'):
            continue
        k, n, a, b, pts = l.split('|')
        P = []
        for q in pts.split(';'):
            if '=' in q:
                nm, ll = q.split('=')
                P.append([float(x) for x in ll.split(',')])
                continue
            r = resolve(q)
            if not r:
                bad.append((n, q))
                continue
            P.append([round(r[0], 3), round(r[1], 3)])
        for i in range(len(P) - 1):
            d = math.hypot(P[i + 1][0] - P[i][0], (P[i + 1][1] - P[i][1]) * math.cos(math.radians(P[i][0])))
            if d > 5:
                bad.append((n, f'jump {pts.split(";")[i]}->{pts.split(";")[i+1]} {d:.1f}'))
        s = 0 if not a else max(0, tidx(int(a[:4]), int(a[5:7])))
        e = 999 if not b else tidx(int(b[:4]), int(b[5:7]))
        out.append({'k': k, 'n': n, 's': s, 'e': e, 'p': P})
    for x in bad:
        print('route?', *x)
    return out

def kana_places(PL):
    """地名の見出しを日本語表記に置き換える。元のドイツ語は4番目に残す（検索用）"""
    import math
    from kana import kana
    ren, out = {}, {}
    for k, v in PL.items():
        if '@' in k:
            est = k.endswith('〔推定〕')
            a, b = k.replace('〔推定〕', '').split('@', 1)
            j = kana(a) + '（' + kana(b) + '付近）' + ('（推定）' if est else '')
        else:
            j = kana(k)
        n = j
        i = 2
        while n in out and math.hypot(out[n][0] - v[0], out[n][1] - v[1]) > 1.5:
            n = f'{j}（{i}）'
            i += 1
        if n in out:
            if k not in out[n][3].split(' / '):
                out[n][3] += ' / ' + k
        else:
            out[n] = [v[0], v[1], v[2], k]
        ren[k] = n
    return out, ren


def lookup2(S, k, t):
    m = S.get(k)
    if not m:
        return None
    if t in m:
        return m[t]
    prev = [x for x in m if x <= t]
    return m[max(prev)] if prev else m[min(m)]


if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'all':
    build()
