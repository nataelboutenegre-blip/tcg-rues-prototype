# Saison 4 : Saint-Marin (9 castelli), Vatican (1), Liechtenstein (11 communes), Malte (68 conseils locaux), au format du jeu.
# Entrée : brut/osm--micro-etats-s4.json (OpenStreetMap, ODbL) et, s'il est là, brut/wikidata-micro-etats-s4.json (CC0).
# Codes : communes « SM », « LI », « MT » + numéro ISO 3166-2 (SM07 = Saint-Marin, LI11 = Vaduz, MT60 = La Valette), « VA00 » ;
# « départements » SMR, VAT, LIE, MLT (3 lettres, comme AND et MCO). Régions : Saint-Marin, Vatican, Liechtenstein, Malte.
# Rareté : seuils de population de la France, comme Andorre et Monaco (trop peu de communes pour des proportions).
# Le Vatican est légendaire par exception (décision de Nataël, 03/12/2026).
# Sorties : _donnees/micro-etats/jeu/contours/<dep>.json, communes-micro-etats-s4.csv, micro-s4-carte.json (contours de loin, terre).
# Usage : python3 micro-etats-s4-jeu.py <dossier brut> <dossier de travail>
import csv, json, os, subprocess, sys
from shapely.geometry import shape, LineString, mapping
from shapely.ops import polylabel, polygonize, unary_union
BRUT, W = sys.argv[1], sys.argv[2]
ICI = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(ICI, '..', 'jeu')
os.makedirs(W, exist_ok=True); os.makedirs(os.path.join(OUT, 'contours'), exist_ok=True)
PAYS = {'SM': ('SMR', 'Saint-Marin'), 'LI': ('LIE', 'Liechtenstein'), 'MT': ('MLT', 'Malte'), 'VA': ('VAT', 'Vatican')}
SIMPLE = {'SMR': '35%', 'LIE': '25%', 'MLT': '12%', 'VAT': '60%'}
NOMS = {'VA00': 'Vatican', 'SM07': 'Saint-Marin',   # imposés
        'MT45': 'Victoria (Gozo)', 'MT65': 'Żebbuġ (Gozo)'}   # deux Rabat et deux Żebbuġ à Malte : ceux de Gozo sont précisés
TIERS = {'VA00': 'legendaire'}   # imposés
def tier(p):
    return 'legendaire' if p >= 30000 else 'epique' if p >= 8000 else 'rare' if p >= 2300 else 'peucommun' if p >= 450 else 'commun'
wd_f = os.path.join(BRUT, 'wikidata-micro-etats-s4.json')
WD = json.load(open(wd_f, encoding='utf-8')) if os.path.exists(wd_f) else {}
def pop_wd(q):
    best = None
    for c in WD.get(q, {}).get('claims', {}).get('P1082', []):
        try: v = int(float(c['mainsnak']['datavalue']['value']['amount']))
        except Exception: continue
        t = ''
        for qu in c.get('qualifiers', {}).get('P585', []):
            try: t = qu['datavalue']['value']['time']
            except Exception: pass
        cle = (c.get('rank') == 'preferred', t)
        if best is None or cle > best[0]: best = (cle, v)
    return best[1] if best else None
feats, lignes = [], []
for e in json.load(open(os.path.join(BRUT, 'osm--micro-etats-s4.json'), encoding='utf-8'))['elements']:
    t = e.get('tags', {})
    if e.get('type') != 'relation': continue
    if t.get('admin_level') == '8' and t.get('ISO3166-2'): p2, num = t['ISO3166-2'].split('-')
    elif t.get('admin_level') == '2' and t.get('ISO3166-1') == 'VA': p2, num = 'VA', '00'
    else: continue
    dep, region = PAYS[p2]; code = p2 + num
    traits = [LineString([(g['lon'], g['lat']) for g in m['geometry']]) for m in e['members']
              if m.get('type') == 'way' and m.get('role') in ('outer', '') and len(m.get('geometry', [])) > 1]
    g = unary_union(list(polygonize(unary_union(traits))))
    if g.is_empty: print('   ! pas de contour :', code, t.get('name')); continue
    feats.append({'type': 'Feature', 'geometry': mapping(g), 'properties': {'code': code, 'dep': dep}})
    q = t.get('wikidata', ''); f = WD.get(q, {})
    nom = NOMS.get(code) or f.get('labels', {}).get('fr', {}).get('value') or t.get('name:fr') or t.get('name:en') or t['name']
    pop = pop_wd(q)
    if pop is None and t.get('population', '').isdigit(): pop = int(t['population'])
    img = ''
    try: img = f['claims']['P18'][0]['mainsnak']['datavalue']['value']
    except Exception: pass
    lignes.append({'code': code, 'nom': nom, 'nom_officiel': t['name'], 'departement': dep, 'region': region, 'population': '' if pop is None else pop,
                   'tier': TIERS.get(code) or ('' if pop is None else tier(pop)), 'wikidata': q, 'article_fr': f.get('sitelinks', {}).get('frwiki', {}).get('title', ''),
                   'photo': img, 'contour': 'OpenStreetMap (ODbL)'})
json.dump({'type': 'FeatureCollection', 'features': feats}, open(os.path.join(W, 'brut.json'), 'w'))
par, centre, pts, loin, terre = {}, {}, 0, {}, []
for dep in ('SMR', 'LIE', 'MLT', 'VAT'):
    src = os.path.join(W, dep + '-brut.json'); dst = os.path.join(W, dep + '.json')
    json.dump({'type': 'FeatureCollection', 'features': [f for f in feats if f['properties']['dep'] == dep]}, open(src, 'w'))
    subprocess.run(['mapshaper', '-quiet', '-i', src, '-dissolve', 'code', 'copy-fields=dep', '-clean', '-simplify', SIMPLE[dep], 'weighted', 'keep-shapes',
                    '-o', dst, 'format=geojson'], check=True)
    geoms = []
    for f in json.load(open(dst))['features']:
        g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        a = [[[round(x, 4), round(y, 4)] for x, y in r] for p in polys for r in p]
        pts += sum(len(r) for r in a); par.setdefault(dep, {})[f['properties']['code']] = a
        s = shape(g).buffer(0); geoms.append(s)
        gros = max(getattr(s, 'geoms', [s]), key=lambda x: x.area)
        c = polylabel(gros, tolerance=0.0002)
        if not gros.contains(c): c = gros.representative_point()
        centre[f['properties']['code']] = (round(c.y, 4), round(c.x, 4))
    u = unary_union(geoms).buffer(0.0004).buffer(-0.0004).simplify(0.0008, preserve_topology=True)   # le pays entier, sans filets entre communes
    a = [[[round(x, 4), round(y, 4)] for x, y in p.exterior.coords] for p in getattr(u, 'geoms', [u]) if p.area > 2e-7]
    loin[dep] = a; terre += a
    open(os.path.join(OUT, 'contours', dep + '.json'), 'w').write(json.dumps(par[dep], separators=(',', ':')))
    print('%s : %d communes, %.1f Ko, contour du pays %d points' % (dep, len(par[dep]), os.path.getsize(os.path.join(OUT, 'contours', dep + '.json')) / 1e3, sum(len(r) for r in a)))
json.dump({'loin': loin, 'terre': terre}, open(os.path.join(OUT, 'micro-s4-carte.json'), 'w'), separators=(',', ':'))
for l in lignes: l['latitude'], l['longitude'] = centre[l['code']]
# le rang dans le micro-État, par population
for dep in ('SMR', 'LIE', 'MLT', 'VAT'):
    for i, l in enumerate(sorted([x for x in lignes if x['departement'] == dep], key=lambda x: (-(x['population'] or 0), x['code'])), 1): l['rang'] = i
with open(os.path.join(OUT, 'communes-micro-etats-s4.csv'), 'w', newline='', encoding='utf-8') as fh:
    wr = csv.DictWriter(fh, fieldnames=['code', 'nom', 'departement', 'region', 'population', 'latitude', 'longitude', 'tier', 'rang', 'nom_officiel', 'wikidata', 'article_fr', 'photo', 'contour'])
    wr.writeheader(); wr.writerows(sorted(lignes, key=lambda l: l['code']))
print('%d communes, %d points en tout ; sans population : %d' % (len(lignes), pts, sum(1 for l in lignes if l['population'] == '')))
