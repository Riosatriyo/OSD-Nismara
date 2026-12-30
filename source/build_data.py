#!/usr/bin/env python3
"""Ubah data mentah Overpass (data/osm_raw.json) menjadi data/city.json
dalam meter lokal (x = timur, z = selatan), siap dipakai Three.js."""
import json, math, random

CENTER = (-6.1568734, 106.9866750)  # lat, lon (Nismara, OSM way 1378236756)
HALF = 500  # setengah sisi area, meter (total 1 km x 1 km)

lat0, lon0 = CENTER
M_LAT = 111320.0
M_LON = 111320.0 * math.cos(math.radians(lat0))

def proj(g):
    return [round((p['lon'] - lon0) * M_LON, 2) for p in g], [round(-(p['lat'] - lat0) * M_LAT, 2) for p in g]

def pts(geom):
    return [[round((p['lon'] - lon0) * M_LON, 2), round(-(p['lat'] - lat0) * M_LAT, 2)] for p in geom]

def area(poly):
    s = 0
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
        s += x1 * y2 - x2 * y1
    return s / 2

def num(v):
    try:
        return float(str(v).replace('m', '').replace(',', '.').strip().split()[0])
    except Exception:
        return None

# Perkiraan tingkat bangunan per tipe (min, max)
LEVELS = {
    'house': (1, 2), 'residential': (1, 2), 'detached': (1, 2), 'semidetached_house': (1, 2),
    'terrace': (1, 2), 'yes': (1, 2), 'apartments': (4, 8), 'commercial': (2, 3),
    'retail': (1, 2), 'school': (2, 3), 'university': (2, 4), 'mosque': (1, 1),
    'church': (1, 1), 'hospital': (3, 5), 'office': (2, 4), 'industrial': (1, 1),
    'warehouse': (1, 1), 'hotel': (3, 6),
}
FIXED = {'garage': 3, 'garages': 3, 'shed': 2.5, 'roof': 3, 'carport': 2.8, 'kiosk': 3,
         'hut': 2.5, 'service': 3, 'greenhouse': 3, 'static_caravan': 3}

def estimate(tags, a, wid):
    """Return (tinggi_m, sumber): 'osm' | 'levels' | 'est'."""
    h = num(tags.get('height'))
    if h and h > 0:
        return h, 'osm'
    lv = num(tags.get('building:levels'))
    if lv and lv > 0:
        return lv * 3.2 + 0.8, 'levels'
    t = tags.get('building', 'yes')
    rnd = random.Random(wid)  # deterministik per bangunan
    if t in FIXED:
        return FIXED[t], 'est'
    if a < 25:  # bangunan sangat kecil: pos jaga, gudang kecil
        return round(rnd.uniform(2.6, 3.4), 1), 'est'
    lo, hi = LEVELS.get(t, (1, 2))
    levels = rnd.randint(lo, hi)
    if t in ('house', 'residential', 'yes', 'detached', 'terrace') and a > 90:
        levels = max(levels, 2)  # rumah besar biasanya 2 lantai
    return round(levels * 3.2 + 0.8 + rnd.uniform(-0.3, 0.3), 1), 'est'

ROAD_W = {'primary': 12, 'secondary': 10, 'tertiary': 8, 'tertiary_link': 6, 'unclassified': 6,
          'residential': 6, 'living_street': 5, 'service': 4, 'construction': 5,
          'footway': 1.6, 'path': 1.5, 'pedestrian': 3, 'track': 3}

raw = json.load(open('data/osm_raw.json'))
buildings, roads = [], []
for e in raw['elements']:
    t = e.get('tags', {})
    if e['type'] != 'way' or 'geometry' not in e:
        continue
    if 'building' in t:
        p = pts(e['geometry'])
        if len(p) > 1 and p[0] == p[-1]:
            p = p[:-1]
        if len(p) < 3:
            continue
        a = area(p)
        if abs(a) < 4:
            continue
        if a < 0:  # pastikan berlawanan arah jarum jam
            p.reverse()
        h, src = estimate(t, abs(a), e['id'])
        buildings.append({'id': e['id'], 'p': p, 'h': round(h, 1), 's': src,
                          'n': t.get('name'), 't': t.get('building')})
    elif 'highway' in t:
        hw = t['highway']
        w = num(t.get('width')) or ROAD_W.get(hw, 4)
        roads.append({'id': e['id'], 'p': pts(e['geometry']), 'w': w, 'k': hw, 'n': t.get('name')})

out = {'center': {'lat': lat0, 'lon': lon0}, 'half': HALF, 'buildings': buildings, 'roads': roads}
json.dump(out, open('data/city.json', 'w'), separators=(',', ':'))
src = {}
for b in buildings:
    src[b['s']] = src.get(b['s'], 0) + 1
print(len(buildings), 'bangunan', src, '|', len(roads), 'jalan')
