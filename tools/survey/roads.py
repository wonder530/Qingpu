import sys, json, math, collections
sys.stdout.reconfigure(encoding='utf-8')
s = open(sys.argv[1] + '/data/qingpu_local.js', encoding='utf-8').read()
D = json.loads(s[s.index('{'):s.rindex('}') + 1])
R = collections.defaultdict(lambda: dict(L=0, n=0, k=collections.Counter(), w=[], ow=0, pts=[]))
for r in D['roads']:
    n = r.get('n')
    if not n or r['k'] in ('footway', 'path', 'steps', 'cycleway', 'pedestrian'): continue
    p = r['p']; L = sum(math.hypot(p[i + 2] - p[i], p[i + 3] - p[i + 1]) for i in range(0, len(p) - 2, 2))
    a = R[n]; a['L'] += L; a['n'] += 1; a['k'][r['k']] += 1; a['w'].append(r['w']); a['ow'] += 1 if r.get('o') else 0
    for i in range(0, len(p), 2): a['pts'].append((p[i], p[i + 1]))
print('keys of a road:', list(D['roads'][0].keys()), 'meta', D.get('meta'))
for n, a in sorted(R.items(), key=lambda x: -x[1]['L']):
    if a['L'] < 250: continue
    xs = [q[0] for q in a['pts']]; zs = [q[1] for q in a['pts']]
    print(f"{n}\tL={a['L']:.0f}\tways={a['n']}\toneway={a['ow']}\t{dict(a['k'])}\tw={min(a['w']):.1f}-{max(a['w']):.1f}\tx[{min(xs):.0f},{max(xs):.0f}] z[{min(zs):.0f},{max(zs):.0f}]")
