import sys, json, math, collections
sys.stdout.reconfigure(encoding='utf-8')
s = open(sys.argv[1] + '/data/qingpu_local.js', encoding='utf-8').read()
D = json.loads(s[s.index('{'):s.rindex('}') + 1])
by = collections.defaultdict(list)
for r in D['roads']:
    if r.get('o') and r.get('n') and not r.get('t'): by[r['n']].append(r)
for n, ws in by.items():
    if len(ws) < 2: continue
    res = collections.Counter(); ex = []
    for a in ws:
        p = a['p']
        for i in range(0, len(p) - 2, 2):
            x = (p[i] + p[i + 2]) / 2; z = (p[i + 1] + p[i + 3]) / 2
            dx = p[i + 2] - p[i]; dz = p[i + 3] - p[i + 1]; L = math.hypot(dx, dz)
            if L < 8: continue
            ux, uz = dx / L, dz / L
            for sd in (1, -1):
                best = None
                for b in ws:
                    if b is a: continue
                    q = b['p']
                    for j in range(0, len(q) - 2, 2):
                        ex_, ez_ = q[j + 2] - q[j], q[j + 3] - q[j + 1]; el = math.hypot(ex_, ez_) or 1
                        dot = (ex_ * ux + ez_ * uz) / el
                        if abs(dot) < 0.9: continue
                        t = max(0, min(1, ((x - q[j]) * ex_ + (z - q[j + 1]) * ez_) / el / el))
                        qx, qz = q[j] + ex_ * t - x, q[j + 1] + ez_ * t - z; d = math.hypot(qx, qz)
                        if (qx * -uz + qz * ux) * sd <= 0 or abs(qx * ux + qz * uz) > 0.25 * d + 0.5: continue
                        if d < 34 and (not best or d < best[0]): best = (d, a['w'], b['w'], a['k'][:3], b['k'][:3], 'same' if dot > 0 else 'opp')
                if best:
                    key = (best[3], best[4], best[5], round(best[0] / 2) * 2, best[1], best[2]); res[key] += L
    top = sorted(res.items(), key=lambda x: -x[1])[:6]
    print(n, ' | '.join(f"{k[0]}-{k[1]} {k[2]} d~{k[3]} w{k[4]}/{k[5]}: {v:.0f}m" for k, v in top))
