import sys, json, math, collections
sys.stdout.reconfigure(encoding='utf-8')
root, out = sys.argv[1], sys.argv[2]
s = open(root + '/data/qingpu_local.js', encoding='utf-8').read()
D = json.loads(s[s.index('{'):s.rindex('}') + 1])
LAT0, LON0 = D['meta']['origin']
ll = lambda x, z: (round(LAT0 - z / 110760, 5), round(LON0 + x / 100900, 5))
DR = {'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'service'}
segs = []
for r in D['roads']:
    if r['k'] in DR and not r.get('t'):
        p = r['p']
        for i in range(0, len(p) - 2, 2): segs.append((p[i], p[i + 1], p[i + 2], p[i + 3]))
def nearest(x, z):
    best = None
    for a in segs:
        ex, ez = a[2] - a[0], a[3] - a[1]; e2 = ex * ex + ez * ez or 1
        t = max(0, min(1, ((x - a[0]) * ex + (z - a[1]) * ez) / e2)); qx, qz = a[0] + ex * t, a[1] + ez * t
        d = math.hypot(qx - x, qz - z)
        if not best or d < best[0]: best = (d, qx, qz)
    return best
# ---- 招牌核對：把店家點位依 45m 分群 ----
P = [p for p in D['pois'] if p.get('n')]
used = [False] * len(P); cl = []
for i, p in enumerate(P):
    if used[i]: continue
    g = [p]; used[i] = True
    for j in range(i + 1, len(P)):
        if not used[j] and math.hypot(P[j]['p'][0] - p['p'][0], P[j]['p'][1] - p['p'][1]) < 45: g.append(P[j]); used[j] = True
    cl.append(g)
rows = []
for g in cl:
    cx = sum(q['p'][0] for q in g) / len(g); cz = sum(q['p'][1] for q in g) / len(g)
    d, qx, qz = nearest(cx, cz)
    if d > 70 or d < 3: continue
    hd = round(math.degrees(math.atan2(cx - qx, -(cz - qz))) % 360); la, lo = ll(qx, qz)
    rows.append(f"S{len(rows)+1}\t({round(qx)},{round(qz)})\t{hd}\t{round(d)}\t{'、'.join(q['n'] for q in g)}\thttps://www.google.com/maps/@?api=1&map_action=pano&viewpoint={la},{lo}&heading={hd}&pitch=5&fov=90")
n = len(rows); h = (n + 1) // 2
open(out + '/signsA.tsv', 'w', encoding='utf-8').write('\n'.join(rows[:h]))
open(out + '/signsB.tsv', 'w', encoding='utf-8').write('\n'.join(rows[h:]))
print('sign clusters', n)
# ---- 巷弄：還沒看過、長度 >= 450m 的有名字道路，各 3 點 ----
done = set(l.split('\t')[0] for l in open(out + '/pts.tsv', encoding='utf-8'))
R = collections.defaultdict(list)
for r in D['roads']:
    n_ = r.get('n')
    if n_ and r['k'] in DR and not r.get('t') and n_ not in done: R[n_].append(r)
B = D['meta']['bounds']; rows = []
for n_, ws in R.items():
    sg = []
    for r in ws:
        p = r['p']
        for i in range(0, len(p) - 2, 2): sg.append((p[i], p[i + 1], p[i + 2], p[i + 3]))
    tot = sum(math.hypot(a[2] - a[0], a[3] - a[1]) for a in sg)
    if tot < 450: continue
    xs = [a[0] for a in sg]; zs = [a[1] for a in sg]; ax = 0 if max(xs) - min(xs) > max(zs) - min(zs) else 1
    sg.sort(key=lambda a: a[ax])
    for f in (0.2, 0.5, 0.8):
        t = tot * f; acc = 0
        for a in sg:
            l = math.hypot(a[2] - a[0], a[3] - a[1])
            if acc + l >= t:
                u = (t - acc) / (l or 1); x = a[0] + (a[2] - a[0]) * u; z = a[1] + (a[3] - a[1]) * u
                if B[0] < x < B[2] and B[1] < z < B[3]:
                    hd = round(math.degrees(math.atan2(a[2] - a[0], -(a[3] - a[1]))) % 360); la, lo = ll(x, z)
                    rows.append(f"{n_}\t({round(x)},{round(z)})\thttps://www.google.com/maps/@?api=1&map_action=pano&viewpoint={la},{lo}&heading={hd}&pitch=-5&fov=100")
                break
            acc += l
h = (len(rows) + 1) // 2
open(out + '/lanesA.tsv', 'w', encoding='utf-8').write('\n'.join(rows[:h]))
open(out + '/lanesB.tsv', 'w', encoding='utf-8').write('\n'.join(rows[h:]))
print('lane points', len(rows), 'roads', len(set(r.split('\t')[0] for r in rows)))
