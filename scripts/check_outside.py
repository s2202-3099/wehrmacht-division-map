"""各月、師団の所在地が勢力圏（front.json）の外にある数を数える。引数: 表示する月（例 1945-03）"""
import json, sys, os
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(ROOT + '/data/data.json'))
F = json.load(open(ROOT + '/front/front.json'))
P = D['places']


def ti(s):
    y, m = map(int, s.split('-'))
    return (y - 1935) * 12 + (m - 3)


def terr(t):
    ps = [Polygon(c['p']).buffer(0) for c in F['chunks'] if c['s'] <= t < c['e']]
    return unary_union(ps).buffer(0.6)


def where(d, t):
    if d['f'] and ti(d['f']) > t:
        return None
    if d['e'] is not None and t >= d['e']:
        return None
    cur = None
    for m, p, *_ in d['tr']:  # tr の要素は [月, 地名, …]（3つ目以降に注記が付くことがある）
        if m <= t:
            cur = p
    return cur


def run(t, show=False):
    T = terr(t)
    out = []
    for d in D['divs']:
        p = where(d, t)
        if p and p in P and not T.contains(Point(P[p][1], P[p][0])):
            out.append((d['id'], p))
    if show:
        print(len(out), out)
    return len(out)


if __name__ == '__main__':
    for s in sys.argv[1:] or ['1943-12', '1944-03', '1944-08', '1944-10', '1945-01', '1945-03', '1945-04', '1945-05']:
        print(s, run(ti(s), show=len(sys.argv) > 1))
