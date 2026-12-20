import sys, json, math
sys.stdout.reconfigure(encoding='utf-8')
root, out = sys.argv[1], sys.argv[2]
s = open(root + '/data/qingpu_local.js', encoding='utf-8').read()
D = json.loads(s[s.index('{'):s.rindex('}') + 1])
LAT0, LON0 = D['meta']['origin']
# 以領航北路四段的 secondary（快車道）之一為軸線，每 60m 一站，左右各看一次
ways = [r for r in D['roads'] if r.get('n') == '領航北路四段' and r['k'] in ('secondary', 'primary')]
pts = []
for r in ways:
    p = r['p']; acc = 0; nxt = 0
    for i in range(0, len(p) - 2, 2):
        dx, dz = p[i + 2] - p[i], p[i + 3] - p[i + 1]; L = math.hypot(dx, dz)
        if L < 0.1: continue
        while nxt < acc + L:
            t = nxt - acc; pts.append((p[i] + dx / L * t, p[i + 1] + dz / L * t, dx / L, dz / L)); nxt += 60
        acc += L
# 去掉對向車道上重複的站（40m 內只留一個）
keep = []
for q in pts:
    if all(math.hypot(q[0] - k[0], q[1] - k[1]) > 40 for k in keep): keep.append(q)
V = []
for b in D['buildings']:
    p = b['p']
    for i in range(0, len(p), 2): V.append((p[i], p[i + 1]))
rows = []
for q in keep:
    x, z, ux, uz = q
    for sd, nm in ((1, 'R'), (-1, 'L')):
        nx, nz = -uz * sd, ux * sd
        cnt = sum(1 for v in V if 10 < (v[0] - x) * nx + (v[1] - z) * nz < 75 and abs((v[0] - x) * ux + (v[1] - z) * uz) < 30)
        hd = round(math.degrees(math.atan2(nx, -nz)) % 360)
        la = round(LAT0 - z / 110760, 5); lo = round(LON0 + x / 100900, 5)
        rows.append(f"({round(x)},{round(z)})\t{hd}\t{'has_osm_building' if cnt else 'NO_osm_building'}\thttps://www.google.com/maps/@?api=1&map_action=pano&viewpoint={la},{lo}&heading={hd}&pitch=15&fov=100")
open(out + '/lh4.tsv', 'w', encoding='utf-8').write('\n'.join(rows))
print(len(keep), 'stations', len(rows), 'views', sum('NO_' in r for r in rows), 'without OSM building')
