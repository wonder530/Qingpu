#!/usr/bin/env python3
"""青埔 3D：OSM 資料 → GeoJSON → 本地公尺座標。

用法：
  python tools/build_data.py            # 用現有 data/overpass_raw.json 轉檔
  python tools/build_data.py --fetch    # 先重新向 Overpass 抓資料再轉檔

輸出：
  data/qingpu.geojson    WGS84 經緯度（原始資料，含 OSM tags）
  data/qingpu_local.js   本地公尺座標，window.QINGPU = {...}（給 index.html 以 <script> 載入，
                         這樣直接雙擊開啟 file:// 也能用，不必架伺服器）

座標系：原點 = OSM 的「高鐵桃園站」節點；+x = 正東，+z = 正南（three.js 中 -z 為真北），單位公尺。
資料來源：© OpenStreetMap contributors，ODbL 授權。
"""
import json, math, os, sys, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'overpass_raw.json')
RAW_POI = os.path.join(ROOT, 'data', 'overpass_pois.json')       # 店家／設施名稱（招牌用）
BBOX = (24.998, 121.198, 25.028, 121.232)          # 南, 西, 北, 東
ORIGIN = (25.0137163, 121.2141381)                  # OSM node 1256740812 高鐵桃園站
MARGIN = 120                                        # bbox 外保留的公尺數
MIRRORS = ['https://overpass-api.de/api/interpreter',
           'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
           'https://overpass.kumi.systems/api/interpreter']
QUERY = """[out:json][timeout:120][bbox:%f,%f,%f,%f];
(way["building"];relation["building"];way["highway"];way["railway"];
 way["natural"="water"];relation["natural"="water"];way["waterway"];
 way["leisure"];relation["leisure"];way["landuse"];way["amenity"="parking"];
 node["railway"~"station|halt"];node["highway"="traffic_signals"];);
out body geom;""" % BBOX

POI_QUERY = """[out:json][timeout:90][bbox:%f,%f,%f,%f];
(node["name"]["shop"];node["name"]["amenity"];node["name"]["tourism"];node["name"]["office"];node["name"]["leisure"];
 way["name"]["shop"];way["name"]["amenity"~"restaurant|cafe|fast_food|bank|pharmacy|fuel|cinema"];);
out center tags;""" % BBOX
POI_SKIP = {'bicycle_rental', 'parking', 'parking_entrance', 'artwork', 'bench', 'toilets', 'atm', 'vending_machine',
            'recycling', 'waste_basket', 'shelter', 'drinking_water', 'post_box', 'telephone', 'park', 'playground', 'pitch'}

# ---------- 座標 ----------
LAT0 = math.radians(ORIGIN[0])
MY = 111132.92 - 559.82 * math.cos(2 * LAT0) + 1.175 * math.cos(4 * LAT0)   # 每緯度公尺
MX = 111412.84 * math.cos(LAT0) - 93.5 * math.cos(3 * LAT0)                 # 每經度公尺

def to_local(lat, lon):
    """經緯度 → (x 東, z 南) 公尺。3km 範圍內等距圓柱近似誤差 < 0.5m。"""
    return (round((lon - ORIGIN[1]) * MX, 1), round(-(lat - ORIGIN[0]) * MY, 1))

X0, Z1 = to_local(BBOX[0], BBOX[1]); X1, Z0 = to_local(BBOX[2], BBOX[3])
X0 -= MARGIN; X1 += MARGIN; Z0 -= MARGIN; Z1 += MARGIN
inside = lambda p: X0 <= p[0] <= X1 and Z0 <= p[1] <= Z1

def clip_line(pts):
    """把折線切成落在範圍內的數段（端點內插到邊界）。"""
    out, cur = [], []
    def cut(a, b):  # a 在內 b 在外，回傳邊界交點
        t = 1.0
        for i, lo, hi in ((0, X0, X1), (1, Z0, Z1)):
            d = b[i] - a[i]
            if d > 0 and b[i] > hi: t = min(t, (hi - a[i]) / d)
            if d < 0 and b[i] < lo: t = min(t, (lo - a[i]) / d)
        return (round(a[0] + (b[0] - a[0]) * t, 1), round(a[1] + (b[1] - a[1]) * t, 1))
    for i, p in enumerate(pts):
        if inside(p):
            if not cur and i > 0: cur.append(cut(p, pts[i - 1]))
            cur.append(p)
        elif cur:
            cur.append(cut(cur[-1], p)); out.append(cur); cur = []
    if cur: out.append(cur)
    return [s for s in out if len(s) >= 2]

def area(p):
    return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) / 2

def centroid(p):
    return (sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p))

def num(s):
    try: return float(str(s).replace('m', '').split(';')[0].strip())
    except Exception: return None

# ---------- 估計規則 ----------
ROAD_W = {'motorway': 26, 'trunk': 24, 'primary': 24, 'secondary': 18, 'tertiary': 14, 'unclassified': 9,
          'residential': 8, 'living_street': 6, 'service': 5, 'busway': 7, 'construction': 8, 'track': 3.5,
          'pedestrian': 6, 'footway': 2.4, 'path': 2, 'cycleway': 2.6, 'steps': 2.4}
DRIVE = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street',
         'service', 'busway'}

def road_width(t):
    kind = t['highway'].replace('_link', '')
    w = num(t.get('width'))
    if w and 1.5 < w < 60: return kind, round(w, 1)
    ln = num(t.get('lanes'))
    if ln and kind in DRIVE: return kind, round(ln * 3.3 + 1.5, 1)
    w = ROAD_W.get(kind)
    if w and t['highway'].endswith('_link'): w = 7
    if w and t.get('oneway') == 'yes' and kind in ('primary', 'secondary', 'tertiary'): w = round(w * 0.55, 1)
    return kind, w

def building_height(t, a, oid):
    """回傳 (高度公尺, 是否為估計值)。OSM 青埔只有約 4% 建築有樓層資料，其餘依用途與基地面積估計。"""
    h = num(t.get('height'))
    if h: return round(h, 1), 0
    lv = num(t.get('building:levels'))
    if lv: return round(lv * 3.3 + (1.5 if lv > 3 else 0), 1), 0
    b = t.get('building')
    v = ((oid * 2654435761) >> 7) % 1000 / 1000.0       # 以 OSM id 產生固定亂數，重跑結果不變
    if b == 'apartments': fl = 12 + int(v * 13) if a > 250 else 5 + int(v * 3)      # 估計：青埔集合住宅多為 12–24 樓
    elif b == 'residential': fl = (11 + int(v * 12)) if a > 450 else (4 + int(v * 2) if a > 160 else 2 + int(v * 2))
    elif b in ('house', 'detached', 'terrace'): fl = 2 + int(v * 2)
    elif b == 'hotel': fl = 12
    elif b in ('commercial', 'office'): fl = 5 + int(v * 6)
    elif b == 'retail': return 9.0, 1
    elif b == 'industrial': return round(7 + v * 4, 1), 1
    elif b in ('school', 'university', 'kindergarten'): fl = 4
    elif b in ('shed', 'greenhouse', 'roof', 'garage', 'garages', 'hut', 'carport'): return 3.5, 1
    elif b in ('temple', 'church', 'shrine'): return 9.0, 1
    elif b == 'stadium': return 28.0, 1
    elif b == 'construction': fl = 3 + int(v * 12)
    else: fl = (4 + int(v * 4)) if a > 300 else 2 + int(v * 2)
    return round(fl * 3.3 + (1.5 if fl > 3 else 0), 1), 1

GREEN = {'park': 'park', 'garden': 'park', 'pitch': 'pitch', 'playground': 'park', 'golf_course': 'park',
         'grass': 'grass', 'forest': 'wood', 'meadow': 'grass', 'recreation_ground': 'park', 'village_green': 'park',
         'farmland': 'farm', 'orchard': 'farm', 'greenfield': 'grass', 'cemetery': 'grass', 'nature_reserve': 'park',
         'construction': 'site', 'brownfield': 'site', 'basin': 'water', 'reservoir': 'water'}

# ---------- 軌道串接 ----------
MAIN = {'hsr': [], 'mrt': []}
OVERRIDES = {}

def build_tracks(segs, win):
    """把正線的 OSM 線段首尾相接成整條軌道，每 10m 重新取樣，並把高程沿線平滑成坡道。
    高程是依 layer/bridge/tunnel 標籤推估的（估計值），不是測量資料。回傳 [[x,y,z,...], ...]。"""
    segs = [([(p[0], p[1], y) for p in pts], y) for pts, y in segs]
    near = lambda a, b: abs(a[0] - b[0]) < 1.0 and abs(a[1] - b[1]) < 1.0
    chains = []
    while segs:
        c = segs.pop(0)[0]
        grown = True
        while grown:
            grown = False
            for i, (s, _) in enumerate(segs):
                if near(s[0], c[-1]): c = c + s[1:]
                elif near(s[-1], c[-1]): c = c + s[-2::-1]
                elif near(s[-1], c[0]): c = s[:-1] + c
                elif near(s[0], c[0]): c = s[:0:-1] + c
                else: continue
                segs.pop(i); grown = True; break
        chains.append(c)
    out = []
    for c in chains:
        if c[0][0] - c[0][1] > c[-1][0] - c[-1][1]: c = c[::-1]      # 一律從西南端開始
        cum = [0.0]
        for i in range(1, len(c)): cum.append(cum[-1] + math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1]))
        if cum[-1] < 500: continue
        n = int(cum[-1] // 10); res = []; j = 0
        for k in range(n + 1):
            s = min(k * 10.0, cum[-1])
            while j < len(c) - 2 and cum[j + 1] < s: j += 1
            t = (s - cum[j]) / max(1e-6, cum[j + 1] - cum[j])
            res.append([c[j][0] + (c[j + 1][0] - c[j][0]) * t, c[j][1] + (c[j + 1][1] - c[j][1]) * t, c[j][2] if t < 0.5 else c[j + 1][2]])
        w = win // 10; ys = [r[2] for r in res]
        for k, r in enumerate(res):
            a = ys[max(0, k - w):k + w + 1]; r[2] = sum(a) / len(a)
        out.append([round(v, 1) for r in res for v in (r[0], r[2], r[1])])
    return out

# ---------- 主流程 ----------
def fetch(query=None, dest=None):
    query = query or QUERY; dest = dest or RAW
    body = urllib.parse.urlencode({'data': query}).encode()
    for u in MIRRORS:
        try:
            print('fetch', u)
            req = urllib.request.Request(u, data=body, headers={'User-Agent': 'qingpu3d-script/1.0'})
            raw = urllib.request.urlopen(req, timeout=170).read()
            json.loads(raw)
            open(dest, 'wb').write(raw); return
        except Exception as e:
            print('  failed:', e)
    sys.exit('所有 Overpass 鏡像都失敗，稍後再試')

def rings_of(e):
    """way → [環]；relation → 把 outer 成員首尾相接成環。回傳經緯度點列。"""
    if e['type'] == 'way':
        return [[(g['lat'], g['lon']) for g in e.get('geometry', []) if g]]
    segs = [[(g['lat'], g['lon']) for g in m['geometry']] for m in e.get('members', [])
            if m.get('role') != 'inner' and m.get('geometry')]
    rings = []
    while segs:
        r = segs.pop(0)
        while r[0] != r[-1]:
            for i, s in enumerate(segs):
                if s[0] == r[-1]: r += s[1:]; segs.pop(i); break
                if s[-1] == r[-1]: r += s[-2::-1]; segs.pop(i); break
            else: break
        rings.append(r)
    return rings

def main():
    if '--fetch' in sys.argv or not os.path.exists(RAW): fetch()
    if '--fetch' in sys.argv or not os.path.exists(RAW_POI): fetch(POI_QUERY, RAW_POI)
    els = json.load(open(RAW, encoding='utf-8'))['elements']
    ovp = os.path.join(ROOT, 'data', 'height_overrides.json')
    if os.path.exists(ovp): OVERRIDES.update({k: v for k, v in json.load(open(ovp, encoding='utf-8')).items() if not k.startswith('_')})
    feats = []
    L = dict(roads=[], buildings=[], water=[], streams=[], green=[], yard=[], parking=[], signals=[], stations=[], areas=[])
    for e in els:
        t = e.get('tags', {})
        if e['type'] == 'node':
            feats.append({'type': 'Feature', 'id': 'node/%d' % e['id'], 'properties': t,
                          'geometry': {'type': 'Point', 'coordinates': [e['lon'], e['lat']]}})
            p = to_local(e['lat'], e['lon'])
            if t.get('highway') == 'traffic_signals' and inside(p): L['signals'].append(list(p))
            elif 'railway' in t: L['stations'].append({'n': t.get('name', ''), 'p': list(p), 'net': t.get('network', '')})
            continue
        for ring in rings_of(e):
            if len(ring) < 2: continue
            closed = ring[0] == ring[-1] and len(ring) >= 4
            is_area = closed and not ('highway' in t and t.get('area') != 'yes') and 'railway' not in t and 'waterway' not in t \
                      or (closed and t.get('railway') == 'platform')
            ll = [[lon, lat] for lat, lon in ring]
            feats.append({'type': 'Feature', 'id': '%s/%d' % (e['type'], e['id']), 'properties': t,
                          'geometry': {'type': 'Polygon', 'coordinates': [ll]} if is_area else
                                      {'type': 'LineString', 'coordinates': ll}})
            pts = [to_local(lat, lon) for lat, lon in ring]
            name = t.get('name', '')
            layer = int(num(t.get('layer')) or 0)
            if is_area:
                poly = pts[:-1]
                if len(poly) < 3 or not inside(centroid(poly)): continue
                flat = [c for p in poly for c in p]
                a = area(poly)
                if 'building' in t:
                    if a < 12: continue
                    h, est = building_height(t, a, e['id'])
                    ov = OVERRIDES.get(str(e['id']))
                    if ov: h, est = float(ov['h']), 0            # 手動校正值（data/height_overrides.json）
                    o = {'p': flat, 'h': h, 't': t['building'], 'i': e['id']}
                    if est: o['e'] = 1                      # e=1：高度為估計值
                    if name: o['n'] = name
                    if layer < 0: continue
                    mh = num(t.get('min_height'))
                    if mh: o['y0'] = mh
                    L['buildings'].append(o)
                elif t.get('natural') == 'water' or t.get('landuse') in ('basin', 'reservoir'):
                    L['water'].append({'p': flat, 'n': name})
                elif t.get('amenity') == 'parking':
                    if layer >= 0 and t.get('parking') not in ('underground', 'multi-storey'): L['parking'].append({'p': flat})
                elif t.get('railway') == 'platform':
                    L['areas'].append({'p': flat, 'k': 'platform', 'l': layer})
                elif t.get('highway') in ('pedestrian', 'footway'):
                    L['areas'].append({'p': flat, 'k': 'plaza'})
                else:
                    k = GREEN.get(t.get('leisure')) or GREEN.get(t.get('landuse'))
                    if t.get('leisure') == 'stadium': k = 'stadium'
                    if k == 'water': L['water'].append({'p': flat, 'n': name})
                    elif k:
                        o = {'p': flat, 'k': k}
                        if name: o['n'] = name
                        if t.get('sport'): o['s'] = t['sport']
                        L['green'].append(o)
                continue
            for seg in clip_line(pts):
                flat = [c for p in seg for c in p]
                if 'highway' in t:
                    kind, w = road_width(t)
                    if kind == 'construction': kind, w = 'construction', ROAD_W.get(t.get('construction'), 8)
                    if not w: continue
                    o = {'p': flat, 'k': kind, 'w': w}
                    if name: o['n'] = name
                    if layer: o['l'] = layer
                    if t.get('bridge'): o['b'] = 1
                    if t.get('tunnel'): o['t'] = 1
                    if t.get('oneway') == 'yes': o['o'] = 1
                    L['roads'].append(o)
                elif t.get('railway') in ('rail', 'subway', 'light_rail'):
                    hsr = t['railway'] == 'rail'
                    if t.get('service'):                    # 側線／機廠線：只保留地面的機捷機廠軌
                        if not hsr and layer == 0: L['yard'].append({'p': flat})
                        continue
                    if hsr:   # 高鐵：站區為地下隧道，往東北爬升成高架
                        y = -10 if t.get('tunnel') else (-5 if layer < 0 else (13 if layer >= 2 else (5 if t.get('bridge') else 1)))
                    else:     # 機捷：全線高架
                        y = 16 if layer >= 2 else (12 if layer >= 1 else 1)
                    MAIN['hsr' if hsr else 'mrt'].append(([tuple(q) for q in seg], y))
                elif 'waterway' in t and t.get('tunnel') is None:
                    L['streams'].append({'p': flat, 'w': num(t.get('width')) or {'river': 14, 'canal': 6, 'stream': 4}.get(t['waterway'], 2.5), 'n': name})
    L['pois'] = []
    for e in json.load(open(RAW_POI, encoding='utf-8'))['elements']:
        t = e.get('tags', {}); c = e.get('center') or e
        kind = next((t[k] for k in ('shop', 'amenity', 'tourism', 'office', 'leisure') if k in t), '')
        if kind in POI_SKIP or 'lat' not in c: continue
        p = to_local(c['lat'], c['lon'])
        if inside(p): L['pois'].append({'n': t.get('name', ''), 'k': kind, 'p': list(p)})
    L['tracks'] = {k: build_tracks(v, 120 if k == 'hsr' else 60) for k, v in MAIN.items()}
    json.dump({'type': 'FeatureCollection', 'features': feats}, open(os.path.join(ROOT, 'data', 'qingpu.geojson'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    L['meta'] = {'origin': ORIGIN, 'bounds': [X0 + MARGIN, Z0 + MARGIN, X1 - MARGIN, Z1 - MARGIN],
                 'axes': '+x=east, +z=south, metres', 'source': 'OpenStreetMap contributors (ODbL)'}
    js = 'window.QINGPU=' + json.dumps(L, ensure_ascii=False, separators=(',', ':')) + ';\n'
    open(os.path.join(ROOT, 'data', 'qingpu_local.js'), 'w', encoding='utf-8').write(js)
    est = sum(1 for b in L['buildings'] if b.get('e'))
    print('features', len(feats), '| local js %.0f KB' % (len(js.encode()) / 1024))
    print({k: len(v) for k, v in L.items() if isinstance(v, list)})
    print('buildings with estimated height: %d / %d' % (est, len(L['buildings'])))
    print('bounds', L['meta']['bounds'])
    print('tracks', {k: [len(t) // 3 * 10 for t in v] for k, v in L['tracks'].items()}, 'overrides', len(OVERRIDES))

if __name__ == '__main__':
    main()
