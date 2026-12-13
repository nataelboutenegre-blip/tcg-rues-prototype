# Les fleuves de la carte (13/12/2026, demande de Nataël) : data/fleuves.json
# Source : Natural Earth 1:10 000 000 (domaine public), couches rivers_lake_centerlines_scale_rank et rivers_europe
# (dépôt GitHub nvkelso/natural-earth-vector). Gardés : les tronçons sur le territoire du jeu (Europe, hors encarts).
# Format : [[rang, nom ou "", [[lon, lat], …]], …] ; rang 0 (les plus grands) à 3.
# Usage : python3 fleuves.py <dossier avec les deux .geojson>
import json, os, sys
from shapely.geometry import shape, Polygon, LineString
from shapely.ops import unary_union, linemerge
ICI = os.path.dirname(os.path.abspath(__file__)); JEU = os.path.dirname(os.path.dirname(ICI)); SRC = sys.argv[1]
lire = lambda p: json.load(open(p, encoding='utf-8'))
poly = lambda rings: unary_union([Polygon(r).buffer(0) for r in rings if len(r) >= 4])
terre = unary_union([poly(lire(os.path.join(JEU, 'data', f))) for f in
    ['france-outline.json', 'suisse-terre.json', 'belgique-terre.json', 'luxembourg-terre.json', 'espagne-terre.json', 'micro-etats-terre.json', 's4-terre.json']]).buffer(0.02)
par = {}   # (nom, rang) -> lignes
for f in ['ne_10m_rivers_lake_centerlines_scale_rank', 'ne_10m_rivers_europe']:
    for ft in lire(os.path.join(SRC, f + '.geojson'))['features']:
        pr = ft['properties']
        if pr.get('featurecla') not in ('River', 'Lake Centerline') or not ft['geometry']: continue
        g = shape(ft['geometry'])
        if not g.intersects(terre): continue
        g = g.intersection(terre)
        if g.is_empty: continue
        sr = pr.get('scalerank') or 12
        rang = 0 if sr <= 5 else 1 if sr <= 7 else 2 if sr <= 9 else 3
        nom = pr.get('name_fr') or pr.get('name') or ''
        par.setdefault((nom, rang, pr.get('rivernum')), []).extend(getattr(g, 'geoms', [g]))
out = []
for (nom, rang, _), ls in par.items():
    ls = [l for l in ls if l.geom_type == 'LineString' and l.length > 0]
    if not ls: continue
    m = linemerge(ls) if len(ls) > 1 else ls[0]
    for l in getattr(m, 'geoms', [m]):
        if l.length < 0.05: continue
        l = l.simplify(0.0015, preserve_topology=False)
        out.append([rang, nom, [[round(x, 4), round(y, 4)] for x, y in l.coords]])
out.sort(key=lambda x: x[0])
p = os.path.join(JEU, 'data', 'fleuves.json')
json.dump(out, open(p, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
import collections
print(len(out), 'tronçons,', sum(len(x[2]) for x in out), 'points,', round(os.path.getsize(p) / 1e3), 'Ko', collections.Counter(x[0] for x in out))
print(sorted({x[1] for x in out if x[0] <= 1 and x[1]}))
