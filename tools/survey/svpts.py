import sys, json, math, collections
sys.stdout.reconfigure(encoding='utf-8')
s = open(sys.argv[1] + '/data/qingpu_local.js', encoding='utf-8').read()
D = json.loads(s[s.index('{'):s.rindex('}') + 1])
LAT0, LON0 = D['meta']['origin']
names = sys.argv[2].split(',')
out = {}
for nm in names:
    ways = [r for r in D['roads'] if r.get('n') == nm and not r.get('t')]
    if not ways: print('none', nm); continue
    # 取樣：把所有路段依長度串起來，在 10/30/50/70/90% 的位置取點（雙向分隔的路會在兩個方向各取到）
    segs = []
    for r in ways:
        p = r['p']
        for i in range(0, len(p) - 2, 2):
            segs.append((p[i], p[i + 1], p[i + 2], p[i + 3]))
    # 沿主軸排序
    xs = [a[0] for a in segs]; zs = [a[1] for a in segs]
    ax = 0 if (max(xs) - min(xs)) > (max(zs) - min(zs)) else 1
    segs.sort(key=lambda a: a[ax])
    tot = sum(math.hypot(a[2] - a[0], a[3] - a[1]) for a in segs)
    res = []
    for f in (0.1, 0.3, 0.5, 0.7, 0.9):
        t = tot * f; acc = 0
        for a in segs:
            l = math.hypot(a[2] - a[0], a[3] - a[1])
            if acc + l >= t:
                u = (t - acc) / (l or 1); x = a[0] + (a[2] - a[0]) * u; z = a[1] + (a[3] - a[1]) * u
                hd = math.degrees(math.atan2(a[2] - a[0], -(a[3] - a[1]))) % 360
                res.append((round(LAT0 - z / 110760, 5), round(LON0 + x / 100900, 5), round(hd), round(x), round(z)))
                break
            acc += l
    out[nm] = res
    for q in res:
        print(f"{nm}\t({q[3]},{q[4]})\thttps://www.google.com/maps/@?api=1&map_action=pano&viewpoint={q[0]},{q[1]}&heading={q[2]}&pitch=-5&fov=100")
