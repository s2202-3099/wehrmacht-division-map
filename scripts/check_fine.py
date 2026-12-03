"""ページと同じ動き方で、10日ごとに勢力圏の外にいる部隊を数える。引数: data.json front.json old|new"""
import json, sys, math
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
D = json.load(open(sys.argv[1])); F = json.load(open(sys.argv[2])); mode = sys.argv[3]
P = D['places']
cache = {}
def terr(t):
    act = tuple(c['id'] for c in F['chunks'] if c['s'] <= t < c['e'])
    if act not in cache:
        cache[act] = unary_union([Polygon(c['p']).buffer(0) for c in F['chunks'] if c['id'] in act]).buffer(0.35)
    return cache[act]
def pos(d, t):
    tr = d['tr']
    if t < tr[0][0] or (d['e'] is not None and t >= d['e']): return None
    if any(g[0] <= t < g[1] for g in d.get('gp') or []): return None
    i = 0
    while i + 1 < len(tr) and tr[i + 1][0] <= t: i += 1
    la, lo = P[tr[i][1]][0], P[tr[i][1]][1]
    if i + 1 < len(tr):
        t1, q = tr[i + 1][0], tr[i + 1][1]
        if len(tr[i + 1]) > 2:
            T = t1 - tr[i + 1][2]
        elif mode == 'old':
            T = 1
        else:
            dk = math.hypot(P[q][0] - la, (P[q][1] - lo) * math.cos(math.radians(la))) * 111
            T = min(0.75, max(0.1, dk / 1200), max(0.02, (t1 - tr[i][0]) * 0.9))
        if T > 0 and t > t1 - T:
            f = (t - (t1 - T)) / T; la += (P[q][0] - la) * f; lo += (P[q][1] - lo) * f
    return la, lo
tot = 0; n = 0; byyear = {}
for k in range(75 * 6, 123 * 6):
    t = k / 6
    tt = math.floor(t) if mode == 'old' else t
    g = terr(tt)
    c = 0
    for d in D['divs']:
        if d['t'] in ('hq', 'ally'): continue
        p = pos(d, t)
        if p and not g.contains(Point(p[1], p[0])): c += 1
    tot += c; n += 1
    y = 1935 + (int(t) + 2) // 12
    byyear[y] = byyear.get(y, 0) + c
print(mode, 'avg outside per 5-day sample', round(tot / n, 1), {y: round(v / 72, 1) for y, v in sorted(byyear.items())})
