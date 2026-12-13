# Saison 4 (13/12/2026) : le fond de l'Afrique du Nord et de la Grèce, dans data/voisins-s4.json.
# Avant : le cadre s'arrêtait à 33,2° N (Maroc, Algérie, Tunisie coupés net, Libye absente, Grèce absente).
# Ici : Maroc, Algérie, Tunisie, Libye et Grèce refaits sur un cadre qui descend à 27° N ; les autres voisins ne bougent pas.
# Usage : python3 voisins-afrique.py <ne_10m_admin_0_countries.geojson>   (Natural Earth, domaine public)
import json, os, sys
from shapely.geometry import shape, Polygon, box
from shapely.ops import unary_union
ICI = os.path.dirname(os.path.abspath(__file__)); JEU = os.path.dirname(ICI)
lire = lambda p: json.load(open(p, encoding='utf-8'))
poly = lambda rings: unary_union([Polygon(r).buffer(0) for r in rings if len(r) >= 4])
def anneaux(g, tol, prec=3, aire_min=3e-4):
    g = g.simplify(tol, preserve_topology=True); out = []
    for p in getattr(g, 'geoms', [g]):
        if p.geom_type != 'Polygon' or p.area <= aire_min: continue
        out.append([[round(x, prec), round(y, prec)] for x, y in p.exterior.coords])
    return out
NOMS = {'MAR': 'MAROC', 'DZA': 'ALGÉRIE', 'TUN': 'TUNISIE', 'LBY': 'LIBYE', 'GRC': 'GRÈCE'}
ETIQ = {'MAROC': [-5.2, 32.6], 'ALGÉRIE': [3.0, 32.0], 'TUNISIE': [9.4, 34.2], 'LIBYE': [15.5, 30.0], 'GRÈCE': [20.2, 39.4]}
cadre = box(-20.0, 27.0, 20.6, 56.4)
jouable = unary_union([poly(lire(os.path.join(JEU, 'data', f))) for f in ['espagne-terre.json', 'micro-etats-terre.json', 's4-terre.json']])
nouveaux = []
for f in lire(sys.argv[1])['features']:
    pr = f['properties']; iso = pr.get('ADM0_A3') or pr.get('ISO_A3')
    if iso not in NOMS: continue
    g = shape(f['geometry']).buffer(0).intersection(cadre).difference(jouable)
    a = anneaux(g, tol=0.008)
    if a: nouveaux.append({'nom': NOMS[iso], 'a': a, 'e': ETIQ[NOMS[iso]]})
p = os.path.join(JEU, 'data', 'voisins-s4.json')
v = [x for x in lire(p) if x['nom'] not in NOMS.values()] + nouveaux
json.dump(v, open(p, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
for x in nouveaux: print(x['nom'], len(x['a']), 'anneaux', sum(len(r) for r in x['a']), 'points')
print('voisins :', len(v), '·', round(os.path.getsize(p) / 1e3, 1), 'Ko')
