"""地名の座標から、地図の色分けに使う地域区分を決める。
現在の国境（world-atlas）で国を判定し、1937年のドイツ領（東プロイセン・ポンメルン・シュレージエンなど）は本国に寄せる。"""
import json, os
import shapely.ops
from shapely.geometry import shape, Point, box
from shapely.prepared import prep

def _clamp_geom(geom):
    """日付変更線をまたぐ環（ロシアなど）の西半球側の点を180度に寄せる"""
    def fix(ring):
        xs = [p[0] for p in ring]
        if max(xs) - min(xs) > 300:
            return [[180.0 if x < -100 else x, y] for x, y in ring]
        return ring
    g = dict(geom)
    if g['type'] == 'Polygon':
        g['coordinates'] = [fix(r) for r in g['coordinates']]
    elif g['type'] == 'MultiPolygon':
        g['coordinates'] = [[fix(r) for r in p] for p in g['coordinates']]
    return g

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GROUPS = ['ドイツ本国', 'ポーランド', '西方', '北欧', 'バルト・北部ロシア', '中部ロシア・白ロシア', 'ウクライナ・南部ロシア', 'ドナウ諸国', 'バルカン', 'イタリア', '北アフリカ']
C2G = {
    'Germany': 0, 'Austria': 0, 'Czechia': 0, 'Czech Rep.': 0, 'Liechtenstein': 0,
    'Poland': 1,
    'France': 2, 'Belgium': 2, 'Netherlands': 2, 'Luxembourg': 2, 'Jersey': 2, 'Guernsey': 2, 'United Kingdom': 2, 'Monaco': 2, 'Andorra': 2, 'Spain': 2, 'Switzerland': 2,
    'Norway': 3, 'Denmark': 3, 'Finland': 3, 'Sweden': 3, 'Åland': 3, 'Aland': 3, 'Faeroe Is.': 3,
    'Estonia': 4, 'Latvia': 4, 'Lithuania': 4,
    'Belarus': 5,
    'Ukraine': 6, 'Moldova': 6, 'Georgia': 6,
    'Hungary': 7, 'Romania': 7, 'Slovakia': 7, 'Bulgaria': 7,
    'Serbia': 8, 'Croatia': 8, 'Bosnia and Herz.': 8, 'Slovenia': 8, 'Montenegro': 8, 'Macedonia': 8, 'North Macedonia': 8, 'Albania': 8, 'Greece': 8, 'Kosovo': 8, 'Turkey': 8, 'Cyprus': 8,
    'Italy': 9, 'San Marino': 9, 'Vatican': 9, 'Malta': 9,
    'Libya': 10, 'Tunisia': 10, 'Egypt': 10, 'Algeria': 10, 'Morocco': 10,
}
_P = None


def _load():
    global _P
    if _P is None:
        F = json.load(open(ROOT + '/front/countries50.json'))
        _P = []
        for f in F['features']:
            n = f['properties']['name']
            if n in C2G or n == 'Russia':
                g = shape(_clamp_geom(f['geometry'])).buffer(0)
                if n == 'Russia':
                    import shapely
                    g = g.intersection(box(19, 40, 75, 80))
                g = g.intersection(box(-30, 15, 75, 80))
                _P.append((n, g, prep(g)))
    return _P


def reich1937(lat, lon):
    """1937年のドイツ東部領（概略）: 東プロイセン・ポンメルン・東ブランデンブルク・シュレージエン"""
    if 53.25 <= lat <= 55.3 and 19.3 <= lon <= 22.9:  # 東プロイセン（メーメルを含む概略）
        return True
    if 53.0 <= lat <= 54.6 and 14.1 <= lon <= 17.4:  # ポンメルン
        return True
    if 51.9 <= lat <= 53.0 and 14.1 <= lon <= 15.6:  # 東ブランデンブルク
        return True
    if 50.0 <= lat <= 51.9 and 14.8 <= lon <= 18.7 and not (lat < 50.6 and lon > 18.3):  # シュレージエン
        return True
    return False


def group_of(lat, lon):
    if reich1937(lat, lon):
        return 0
    p = Point(lon, lat)
    best = None
    for n, g, pg in _load():
        if pg.contains(p):
            best = n
            break
    if best is None:  # 海上・島嶼: 最も近い国
        dmin = 9e9
        for n, g, pg in _load():
            d = g.distance(p)
            if d < dmin:
                dmin, best = d, n
    if best == 'Russia':
        if lon < 23.5:
            return 0  # カリーニングラード＝東プロイセン
        if lat >= 56.8:
            return 4
        if lat >= 52.3:
            return 5
        return 6
    return C2G.get(best, 2)


def country_of(lat, lon):
    if reich1937(lat, lon):
        return 'Germany'
    p = Point(lon, lat)
    for n, g, pg in _load():
        if pg.contains(p):
            return n
    return None
