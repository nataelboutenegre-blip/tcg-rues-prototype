# Saison 4 : les fichiers de carte du jeu pour l'Italie, l'Allemagne, les Pays-Bas et le Portugal.
#   data/s4-terre.json        la terre des quatre pays (+ une couture vers les pays déjà en jeu), anneaux [lon, lat]
#   data/s4-frontiere.json    leur frontière (le contour des quatre pays)
#   data/contours-s4.json     les 177 « départements » vus de loin {code: anneaux}
#   data/voisins-s4.json      les pays voisins non jouables, cadre élargi (Natural Earth, domaine public)
#   contours/<dep>.json       les communes de chaque « département » (copie de _donnees/<pays>/jeu/contours)
# Usage : python3 saison4-fond.py <dossier de travail de saison4-jeu.py> <ne_10m_admin_0_countries.geojson>
import json, os, shutil, subprocess, sys
from shapely.geometry import shape, Polygon, box
from shapely.ops import unary_union

W, NE = sys.argv[1], sys.argv[2]
ICI = os.path.dirname(os.path.abspath(__file__)); JEU = os.path.dirname(ICI)
PAYS = ['italie', 'allemagne', 'pays-bas', 'portugal']
SIMPLE = {'italie': '30%', 'allemagne': '30%', 'pays-bas': '60%', 'portugal': '45%'}
lire = lambda p: json.load(open(p, encoding='utf-8'))
poly = lambda rings: unary_union([Polygon(r).buffer(0) for r in rings if len(r) >= 4])


def anneaux(g, tol=None, prec=4, aire_min=0):
    if tol: g = g.simplify(tol, preserve_topology=True)
    out = []
    for p in getattr(g, 'geoms', [g]):
        if p.geom_type != 'Polygon' or p.area <= aire_min: continue
        out.append([[round(x, prec), round(y, prec)] for x, y in p.exterior.coords])
    return out


# 1. les « départements » vus de loin : simplifiés ensemble (pas de trou entre voisins), 3 décimales
deps = {}
for p in PAYS:
    src, dst = os.path.join(W, p, 'deps.json'), os.path.join(W, p, 'deps-loin.json')
    subprocess.run(['mapshaper', '-quiet', '-i', src, '-simplify', SIMPLE[p], 'weighted', 'keep-shapes', '-clean',
                    '-o', dst, 'format=geojson', 'precision=0.001'], check=True)
    for f in lire(dst)['features']:
        g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        deps[f['properties']['dep']] = [pl[0] for pl in polys if len(pl[0]) >= 4]
json.dump(deps, open(os.path.join(JEU, 'data', 'contours-s4.json'), 'w'), separators=(',', ':'))

# 2. la terre et la frontière des quatre pays
contours = {p: poly(lire(os.path.join(ICI, p, 'jeu', p + '-contour.json'))) for p in PAYS}
s4 = unary_union(list(contours.values()))
deja = unary_union([poly(lire(os.path.join(JEU, 'data', f))) for f in
                    ['france-outline.json', 'suisse-terre.json', 'belgique-terre.json', 'luxembourg-terre.json', 'espagne-terre.json', 'micro-etats-terre.json']])
# la couture : les contours viennent de sources différentes, un filet de fond apparaît aux frontières communes
couture = s4.buffer(0.03).intersection(deja.buffer(0.03))
terre = unary_union([s4, couture])
json.dump(anneaux(terre, tol=0.0015, aire_min=2e-6), open(os.path.join(JEU, 'data', 's4-terre.json'), 'w'), separators=(',', ':'))
json.dump(anneaux(s4, tol=0.0015, aire_min=2e-6), open(os.path.join(JEU, 'data', 's4-frontiere.json'), 'w'), separators=(',', ':'))

# 3. les voisins, cadre élargi ; les quatre pays, et ceux déjà en jeu, n'y sont plus
NOMS = {'GBR': 'ROYAUME-UNI', 'IRL': 'IRLANDE', 'DNK': 'DANEMARK', 'SWE': 'SUÈDE', 'POL': 'POLOGNE', 'CZE': 'TCHÉQUIE', 'AUT': 'AUTRICHE',
        'SVK': 'SLOVAQUIE', 'HUN': 'HONGRIE', 'SVN': 'SLOVÉNIE', 'HRV': 'CROATIE', 'BIH': 'BOSNIE', 'MNE': 'MONTÉNÉGRO', 'SRB': 'SERBIE',
        'ALB': 'ALBANIE', 'LIE': 'LIECHT.', 'SMR': 'SAINT-MARIN', 'VAT': 'VATICAN', 'MLT': 'MALTE', 'MAR': 'MAROC', 'DZA': 'ALGÉRIE',
        'TUN': 'TUNISIE', 'LBY': 'LIBYE'}
ETIQ = {'ROYAUME-UNI': [-2.2, 52.4], 'IRLANDE': [-8.0, 53.2], 'DANEMARK': [9.3, 55.9], 'POLOGNE': [16.8, 52.3], 'TCHÉQUIE': [15.2, 49.8],
        'AUTRICHE': [14.3, 47.6], 'HONGRIE': [18.4, 47.1], 'CROATIE': [16.4, 45.6], 'BOSNIE': [17.8, 44.2], 'SLOVÉNIE': [14.8, 46.1],
        'MAROC': [-5.2, 34.2], 'ALGÉRIE': [3.0, 35.4], 'TUNISIE': [9.5, 35.4]}
cadre = box(-20.0, 33.2, 20.6, 56.4)
jouable = unary_union([deja, s4])
zone_couture = jouable.buffer(0.06).difference(jouable)
voisins = []
for f in lire(NE)['features']:
    pr = f['properties']; iso = pr.get('ADM0_A3') or pr.get('ISO_A3')
    if iso not in NOMS: continue
    g = shape(f['geometry']).buffer(0).intersection(cadre)
    if g.is_empty: continue
    g = unary_union([g, zone_couture.intersection(g.buffer(0.06))]).difference(jouable)
    a = anneaux(g, tol=0.008, prec=3, aire_min=3e-4)
    if a: voisins.append({'nom': NOMS[iso], 'a': a, 'e': ETIQ.get(NOMS[iso])})
json.dump(voisins, open(os.path.join(JEU, 'data', 'voisins-s4.json'), 'w'), separators=(',', ':'), ensure_ascii=False)

# 4. les communes de chaque « département »
n = 0
for p in PAYS:
    d = os.path.join(ICI, p, 'jeu', 'contours')
    for f in os.listdir(d):
        shutil.copyfile(os.path.join(d, f), os.path.join(JEU, 'contours', f)); n += 1

for f in ['s4-terre.json', 's4-frontiere.json', 'contours-s4.json', 'voisins-s4.json']:
    print('%-22s %6.1f Ko' % (f, os.path.getsize(os.path.join(JEU, 'data', f)) / 1e3))
print('départements :', len(deps), '· points :', sum(len(r) for v in deps.values() for r in v), '· fichiers de communes :', n)
print('voisins :', ', '.join(v['nom'] for v in voisins))
lons = [x for r in anneaux(terre) for x, _ in r]; lats = [y for r in anneaux(terre) for _, y in r]
print('cadre des quatre pays : lon %.2f à %.2f, lat %.2f à %.2f' % (min(lons), max(lons), min(lats), max(lats)))
