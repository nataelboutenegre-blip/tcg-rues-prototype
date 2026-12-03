# Saison 4 : contours (communes, « départements », pays) et table des communes au format du jeu,
# pour l'Italie, le Portugal, les Pays-Bas et l'Allemagne. Même sortie que _donnees/espagne/prep/espagne-jeu.py.
# Entrées : le contenu de saison4-brut.zip (un dossier par pays, voir _donnees/telecharger-saison4.py).
# Usage : python3 saison4-jeu.py <dossier brut décompressé> <dossier de travail> [pays …]
#
# Codes (aucun ne croise un code existant : départements français 01…976, belges B.., V.., W.., luxembourgeois L..,
# suisses à 2 lettres, espagnols E01…E52, AND, MCO) :
#   Italie     communes IT + code ISTAT (IT058091 = Rome)     départements I + sigle de province (IRM = Rome)
#   Portugal   communes PT + code DTMN (PT1106 = Lisbonne)     départements P + n° de district (P11 = Lisbonne)
#   Pays-Bas   communes NL + code CBS (NL0363 = Amsterdam)     départements = provinces, N + 2 lettres (NNH)
#   Allemagne  communes DE + clé AGS (DE11000000 = Berlin)     départements = régions NUTS 2, D + 2 car. (D21 = Haute-Bavière)
# Rareté : proportions de la France métropolitaine, classement par population (comme l'Espagne).
# Noms : nom officiel ; nom français de Wikidata pour les villes de 20 000 habitants et plus quand il diffère.
import csv, json, os, re, subprocess, sys, unicodedata, collections
from shapely.geometry import shape
from shapely.ops import polylabel
from shapely.strtree import STRtree

BRUT, W = sys.argv[1], sys.argv[2]
VOULUS = sys.argv[3:] or ['italie', 'portugal', 'pays-bas', 'allemagne']
ICI = os.path.dirname(os.path.abspath(__file__))
SEUIL_NOM_FR = 20000
ALIAS_WD = {}   # {préfixe: {code officiel: code Wikidata}} quand les deux diffèrent
# noms français imposés (Wikidata n'en a pas, ou en a un mauvais) et noms français refusés (archaïques ou faux)
NOM_FORCE = {'PT1106': 'Lisbonne'}
NOM_REFUSE = {'municipalité de Rotterdam', 'Flardingue', 'Ryswick', "L'Écluse", 'Mont-Sainte-Gertrude', 'Alphen-sur-le-Rhin',
              'Pays de Cuijk', 'De Friese Meren', 'Tilbourg', 'Wageningue'}
norm = lambda s: re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower())


def ms(*a): subprocess.run(['mapshaper', '-quiet', *a], check=True)


def lire_csv(p):
    return list(csv.DictReader(open(p, encoding='utf-8'))) if os.path.exists(p) else []


def pop_wikidata(dossier):
    """{code: population la plus récente} ; à date égale, la plus grande valeur."""
    out = {}
    for r in lire_csv(os.path.join(dossier, 'wikidata-population.csv')):
        try: v = int(float(r['population']))
        except ValueError: continue
        k = (r['date'] or '0000', v)
        if r['code'] not in out or k > out[r['code']]: out[r['code']] = k
    return {c: v for c, (_, v) in out.items()}


def shp(dossier, chemin, nom):
    """Un shapefile en GeoJSON WGS84 (mapshaper)."""
    sortie = os.path.join(W, nom + '.json')
    if not os.path.exists(sortie):
        ms('-i', os.path.join(dossier, chemin), '-proj', 'wgs84', '-o', sortie, 'format=geojson')
    return json.load(open(sortie))['features']


# ---------------------------------------------------------------------------- Italie
REGIONS_IT = {1: 'Piémont', 2: "Vallée d'Aoste", 3: 'Lombardie', 4: 'Trentin-Haut-Adige', 5: 'Vénétie', 6: 'Frioul-Vénétie julienne',
              7: 'Ligurie', 8: 'Émilie-Romagne', 9: 'Toscane', 10: 'Ombrie', 11: 'Marches', 12: 'Latium', 13: 'Abruzzes', 14: 'Molise',
              15: 'Campanie', 16: 'Pouilles', 17: 'Basilicate', 18: 'Calabre', 19: 'Sicile', 20: 'Sardaigne'}
# noms français des provinces quand ils diffèrent de l'italien (les autres gardent le nom italien)
PROV_FR = {'Torino': 'Turin', 'Genova': 'Gênes', 'Milano': 'Milan', 'Venezia': 'Venise', 'Firenze': 'Florence', 'Roma': 'Rome',
           'Napoli': 'Naples', 'Padova': 'Padoue', 'Mantova': 'Mantoue', 'Siracusa': 'Syracuse', "Valle d'Aosta/Vallée d'Aoste": 'Aoste',
           'Bolzano/Bozen': 'Bolzano', 'Trento': 'Trente', 'Pesaro e Urbino': 'Pesaro et Urbino', 'Monza e della Brianza': 'Monza et Brianza',
           'Livorno': 'Livourne', 'Ferrara': 'Ferrare', 'Perugia': 'Pérouse', 'Pisa': 'Pise', 'Siena': 'Sienne', 'Bergamo': 'Bergame',
           'Cremona': 'Crémone', 'Piacenza': 'Plaisance', 'Parma': 'Parme', 'Modena': 'Modène', 'Bologna': 'Bologne', 'Lucca': 'Lucques',
           'Reggio Calabria': 'Reggio de Calabre', "Reggio nell'Emilia": "Reggio d'Émilie", 'Palermo': 'Palerme', 'Messina': 'Messine',
           'Catania': 'Catane', 'Sassari': 'Sassari', 'Cagliari': 'Cagliari', 'Agrigento': 'Agrigente', 'Trapani': 'Trapani',
           'Bari': 'Bari', 'Brindisi': 'Brindisi', 'Ravenna': 'Ravenne', 'Ragusa': 'Raguse', 'Taranto': 'Tarente', 'Lecce': 'Lecce', 'Salerno': 'Salerne', 'Caserta': 'Caserte',
           'Benevento': 'Bénévent', 'Ancona': 'Ancône', "L'Aquila": "L'Aquila", 'Verona': 'Vérone', 'Vicenza': 'Vicence',
           'Treviso': 'Trévise', 'Udine': 'Udine', 'Trieste': 'Trieste', 'Gorizia': 'Gorizia', 'Como': 'Côme', 'Pavia': 'Pavie',
           'Novara': 'Novare', 'Alessandria': 'Alexandrie', 'Imperia': 'Imperia', 'Savona': 'Savone', 'La Spezia': 'La Spezia',
           'Massa-Carrara': 'Massa-Carrara', 'Arezzo': 'Arezzo', 'Grosseto': 'Grosseto', 'Viterbo': 'Viterbe', 'Gallura Nord-Est Sardegna': 'Gallura',
           'Medio Campidano': 'Medio Campidano', 'Sulcis Iglesiente': 'Sulcis Iglesiente', 'Barletta-Andria-Trani': 'Barletta-Andria-Trani'}


def italie(d):
    reg = {}
    prov = {}
    for f in shp(d, 'shp/ProvCM01012026_g/ProvCM01012026_g_WGS84.shp', 'it-prov'):
        p = f['properties']; prov[p['COD_UTS']] = ('I' + p['SIGLA'], PROV_FR.get(p['DEN_UTS'], p['DEN_UTS']), p['COD_REG'])
    feats, infos = [], {}
    for f in shp(d, 'shp/Com01012026_g/Com01012026_g_WGS84.shp', 'it-com'):
        p = f['properties']; dep, _, r = prov[p['COD_UTS']]; code = p['PRO_COM_T']
        feats.append({'type': 'Feature', 'geometry': f['geometry'], 'properties': {'code': 'IT' + code, 'dep': dep}})
        # « Bolzano/Bozen » : on garde la première forme (italienne), la seconde reste dans nom_officiel
        infos[code] = {'officiel': p['COMUNE'], 'court': p['COMUNE'].split('/')[0].strip(), 'dep': dep, 'region': REGIONS_IT[r]}
    # la Sardaigne a changé de provinces (et de codes ISTAT) en 2025-2026 : Wikidata a encore les anciens codes.
    # Pour une commune sans code connu, on prend la ligne Wikidata de même nom (la plus proche si homonymes).
    wd = lire_csv(os.path.join(d, 'wikidata-communes.csv')); pop = pop_wikidata(d)
    connus = {r['code'] for r in wd}; par_nom = collections.defaultdict(list)
    for r in wd:
        if r['code'] not in infos: par_nom[norm(r['nom_it'] or r['nom_fr'])].append(r)
    alias = {}
    for f in feats:
        code = f['properties']['code'][2:]
        if code in connus: continue
        cand = par_nom.get(norm(infos[code]['court']), [])
        if len(cand) > 1:
            c = shape(f['geometry']).representative_point()
            cand = sorted(cand, key=lambda r: (float(r['lat'] or 0) - c.y) ** 2 + (float(r['lon'] or 0) - c.x) ** 2)
        if cand: alias[code] = cand[0]['code']
    print('   Italie : %d communes rattachées à Wikidata par leur nom (nouveaux codes sardes)' % len(alias))
    for neuf, vieux in alias.items():
        if vieux in pop: pop[neuf] = pop[vieux]
    ALIAS_WD['IT'] = alias
    return feats, infos, {v[0]: v[1] for v in prov.values()}, pop, 'IT', ('fr', 'it', 'de')


# ---------------------------------------------------------------------------- Portugal
REGIONS_PT = {'Viana do Castelo': 'Nord du Portugal', 'Braga': 'Nord du Portugal', 'Porto': 'Nord du Portugal', 'Vila Real': 'Nord du Portugal', 'Bragança': 'Nord du Portugal',
              'Aveiro': 'Centre du Portugal', 'Viseu': 'Centre du Portugal', 'Guarda': 'Centre du Portugal', 'Coimbra': 'Centre du Portugal', 'Castelo Branco': 'Centre du Portugal', 'Leiria': 'Centre du Portugal',
              'Lisboa': 'Lisbonne et vallée du Tage', 'Santarém': 'Lisbonne et vallée du Tage', 'Setúbal': 'Lisbonne et vallée du Tage',
              'Portalegre': 'Alentejo', 'Évora': 'Alentejo', 'Beja': 'Alentejo', 'Faro': 'Algarve'}
DIST_FR = {'Lisboa': 'Lisbonne', 'Porto': 'Porto', 'Bragança': 'Bragance', 'Évora': 'Évora', 'Setúbal': 'Setúbal', 'Santarém': 'Santarém',
           'Faro': 'Faro'}


DECALAGE_MADERE = (5.6, 4.6)     # Madère (≈ −17°, 32,7°) → au large de l'Algarve, au-dessus de l'encart des Canaries
DECALAGE_ACORES = (13.3, 2.2)    # Açores (−31 à −25°, 37 à 39,7°) → au large de Lisbonne et de Coimbra


def portugal(d):
    feats, infos, deps = [], {}, {}
    for f in json.load(open(os.path.join(d, 'dgt--municipios.geojson')))['features']:
        p = f['properties']; code = p['dtmn']; dep = 'P' + code[:2]
        deps[dep] = DIST_FR.get(p['distrito_ilha'], p['distrito_ilha'])
        feats.append({'type': 'Feature', 'geometry': f['geometry'], 'properties': {'code': 'PT' + code, 'dep': dep}})
        infos[code] = {'officiel': p['municipio'], 'court': p['municipio'], 'dep': dep, 'region': REGIONS_PT[p['distrito_ilha']]}
    pop = pop_wikidata(d)
    # Açores et Madère : OpenStreetMap (osm--iles.json, telecharger-iles.py), dessinées dans un encart au large du
    # Portugal, comme les Canaries pour l'Espagne (décision du 01/12). Même décalage pour tout un archipel.
    iles = os.path.join(d, 'osm--iles.json')
    if os.path.exists(iles):
        from shapely.geometry import LineString, mapping
        from shapely.ops import polygonize, unary_union
        from shapely import affinity
        par_qid = {r['wikidata']: r['code'] for r in lire_csv(os.path.join(d, 'wikidata-communes.csv'))}   # Corvo n'a pas de ref:ine
        for e in json.load(open(iles))['elements']:
            if e.get('type') != 'relation': continue
            t = e['tags']; code = t.get('ref:ine', '').split(';')[0] or par_qid.get(t.get('wikidata', ''), '')
            if not re.match(r'^[34]\d{3}$', code): print('   ! île sans code INE :', t.get('name')); continue
            traits = [LineString([(g['lon'], g['lat']) for g in m['geometry']]) for m in e['members']
                      if m.get('type') == 'way' and m.get('role') == 'outer' and len(m.get('geometry', [])) > 1]
            g = unary_union(list(polygonize(unary_union(traits))))
            madere = code[0] == '3'
            dx, dy = DECALAGE_MADERE if madere else DECALAGE_ACORES
            g = affinity.translate(g, dx, dy)
            dep = 'P30' if madere else 'P20'
            deps[dep] = 'Madère' if madere else 'Açores'
            feats.append({'type': 'Feature', 'geometry': mapping(g), 'properties': {'code': 'PT' + code, 'dep': dep}})
            infos[code] = {'officiel': t['name'], 'court': t['name'], 'dep': dep, 'region': deps[dep]}
            if code not in pop and t.get('population', '').isdigit(): pop[code] = int(t['population'])
        print('   Portugal : %d municípios des îles ajoutés' % sum(1 for c in infos if c[0] in '34'))
    return feats, infos, deps, pop, 'PT', ('fr', 'pt')


# ---------------------------------------------------------------------------- Pays-Bas
PROV_NL = {'PV20': ('NGR', 'Groningue'), 'PV21': ('NFR', 'Frise'), 'PV22': ('NDR', 'Drenthe'), 'PV23': ('NOV', 'Overijssel'),
           'PV24': ('NFL', 'Flevoland'), 'PV25': ('NGE', 'Gueldre'), 'PV26': ('NUT', 'Utrecht'), 'PV27': ('NNH', 'Hollande-Septentrionale'),
           'PV28': ('NZH', 'Hollande-Méridionale'), 'PV29': ('NZE', 'Zélande'), 'PV30': ('NNB', 'Brabant-Septentrional'), 'PV31': ('NLI', 'Limbourg néerlandais')}
REGION_NL = {'NGR': 'Pays-Bas du Nord', 'NFR': 'Pays-Bas du Nord', 'NDR': 'Pays-Bas du Nord', 'NOV': "Pays-Bas de l'Est",
             'NFL': "Pays-Bas de l'Est", 'NGE': "Pays-Bas de l'Est", 'NUT': "Pays-Bas de l'Ouest", 'NNH': "Pays-Bas de l'Ouest",
             'NZH': "Pays-Bas de l'Ouest", 'NZE': "Pays-Bas de l'Ouest", 'NNB': 'Pays-Bas du Sud', 'NLI': 'Pays-Bas du Sud'}


def pays_bas(d):
    an = lambda fs: [f for f in fs if f['properties'].get('jaarcode') == 2026]
    provs = an(json.load(open(os.path.join(d, 'cbs--provincie_gegeneraliseerd.geojson')))['features'])
    geoms = [shape(f['geometry']) for f in provs]; arbre = STRtree(geoms)
    feats, infos = [], {}
    for f in an(json.load(open(os.path.join(d, 'cbs--gemeente_gegeneraliseerd.geojson')))['features']):
        p = f['properties']; code = p['statcode'][2:]
        pt = shape(f['geometry']).representative_point()
        i = next((i for i in arbre.query(pt) if geoms[i].contains(pt)), None)
        dep = PROV_NL[provs[i]['properties']['statcode']][0]
        feats.append({'type': 'Feature', 'geometry': f['geometry'], 'properties': {'code': 'NL' + code, 'dep': dep}})
        infos[code] = {'officiel': p['statnaam'], 'court': p['statnaam'], 'dep': dep, 'region': REGION_NL[dep]}
    pop = {}
    for f in json.load(open(os.path.join(d, 'cbs--wijkenbuurten-gemeenten.geojson')))['features']:
        p = f['properties']
        if (p.get('aantal_inwoners') or -1) > 0: pop[p['gemeentecode'][2:]] = p['aantal_inwoners']
    wd = pop_wikidata(d)
    for c in infos:
        if c not in pop and c in wd: pop[c] = wd[c]
    return feats, infos, dict(PROV_NL.values()), pop, 'NL', ('fr', 'nl', 'fy')


# ---------------------------------------------------------------------------- Allemagne
LANDER = {'01': 'Schleswig-Holstein', '02': 'Hambourg', '03': 'Basse-Saxe', '04': 'Brême', '05': 'Rhénanie-du-Nord-Westphalie',
          '06': 'Hesse', '07': 'Rhénanie-Palatinat', '08': 'Bade-Wurtemberg', '09': 'Bavière', '10': 'Sarre', '11': 'Berlin',
          '12': 'Brandebourg', '13': 'Mecklembourg-Poméranie-Occidentale', '14': 'Saxe', '15': 'Saxe-Anhalt', '16': 'Thuringe'}
NUTS2_DE = {'DE11': 'Stuttgart', 'DE12': 'Karlsruhe', 'DE13': 'Fribourg-en-Brisgau', 'DE14': 'Tübingen', 'DE21': 'Haute-Bavière',
            'DE22': 'Basse-Bavière', 'DE23': 'Haut-Palatinat', 'DE24': 'Haute-Franconie', 'DE25': 'Moyenne-Franconie',
            'DE26': 'Basse-Franconie', 'DE27': 'Souabe', 'DE30': 'Berlin', 'DE40': 'Brandebourg et Berlin', 'DE50': 'Brême', 'DE60': 'Hambourg',
            'DE71': 'Darmstadt', 'DE72': 'Giessen', 'DE73': 'Cassel', 'DE80': 'Mecklembourg-Poméranie-Occidentale', 'DE91': 'Brunswick',
            'DE92': 'Hanovre', 'DE93': 'Lunebourg et Brême', 'DE94': 'Weser-Ems', 'DEA1': 'Düsseldorf', 'DEA2': 'Cologne', 'DEA3': 'Münster',
            'DEA4': 'Detmold', 'DEA5': 'Arnsberg', 'DEB1': 'Coblence', 'DEB2': 'Trèves', 'DEB3': 'Hesse-rhénane-Palatinat',
            'DEC0': 'Sarre', 'DED2': 'Dresde', 'DED4': 'Chemnitz', 'DED5': 'Leipzig', 'DEE0': 'Saxe-Anhalt', 'DEF0': 'Schleswig-Holstein et Hambourg',
            'DEG0': 'Thuringe'}


# villes-États : une commune (Berlin, Hambourg) ou deux (Brême) ; rattachées au « département » et au Land qui les entourent
VILLES_ETATS = {'D30': ('D40', 'Brandebourg'), 'D60': ('DF0', 'Schleswig-Holstein'), 'D50': ('D93', 'Basse-Saxe')}


def allemagne(d):
    from shapely.geometry import mapping
    from shapely.ops import unary_union
    feats, infos, pop, libres = [], {}, {}, []
    for f in shp(d, 'shp/vg250-ew_ebenen_1231/VG250_GEM.shp', 'de-gem'):
        p = f['properties']
        if p['GF'] != 4: continue   # 4 = terres (2 = lacs, mer : pas des communes)
        if p['BEZ'] == 'Gemeindefreies Gebiet':   # forêts et landes sans commune : fondues plus bas dans une voisine
            libres.append(shape(f['geometry'])); continue
        code = p['AGS']; dep = 'D' + p['NUTS'][2:4]
        region = LANDER[p['SN_L']]
        if dep in VILLES_ETATS: dep, region = VILLES_ETATS[dep]
        infos[code] = {'officiel': p['GEN'], 'court': p['GEN'], 'dep': dep, 'region': region}
        pop[code] = int(p['EWZ'] or 0)
        feats.append({'type': 'Feature', 'geometry': f['geometry'], 'properties': {'code': 'DE' + code, 'dep': dep}})
    geoms = [shape(f['geometry']) for f in feats]; arbre = STRtree(geoms); ajouts = collections.defaultdict(list)
    for z in libres:
        voisins = [i for i in arbre.query(z.buffer(0.0005)) if geoms[i].distance(z) < 0.0005]
        if not voisins: print('   ! zone sans commune isolée, laissée de côté'); continue
        i = max(voisins, key=lambda i: geoms[i].buffer(0.0005).intersection(z.boundary).length)
        ajouts[i].append(z)
    for i, zs in ajouts.items():
        feats[i]['geometry'] = mapping(unary_union([geoms[i].buffer(0)] + [z.buffer(0) for z in zs]))
    print('   Allemagne : %d zones sans commune fondues dans %d communes voisines' % (len(libres), len(ajouts)))
    return feats, infos, {'D' + k[2:]: v for k, v in NUTS2_DE.items() if 'D' + k[2:] not in VILLES_ETATS}, pop, 'DE', ('fr', 'de')


PAYS = {'italie': (italie, os.environ.get('IT_SIMPLE', '6%')), 'portugal': (portugal, os.environ.get('PT_SIMPLE', '0.8%')),
        'pays-bas': (pays_bas, os.environ.get('NL_SIMPLE', '12%')), 'allemagne': (allemagne, os.environ.get('DE_SIMPLE', '4%'))}
PARTS = [('legendaire', 0.0087), ('epique', 0.0292), ('rare', 0.0980), ('peucommun', 0.3696)]


def anneaux(g, avec_trous=True):
    polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    out = []
    for p in polys:
        for i, r in enumerate(p):
            if i and not avec_trous: break
            out.append([[round(x, 4), round(y, 4)] for x, y in r])
    return out


def preparer(nom):
    fonction, simple = PAYS[nom]
    d = os.path.join(BRUT, nom); w = os.path.join(W, nom); os.makedirs(w, exist_ok=True)
    out = os.path.join(ICI, nom, 'jeu'); os.makedirs(os.path.join(out, 'contours'), exist_ok=True)
    print('\n=== %s' % nom.upper())
    feats, infos, deps, pop, pre, langues = fonction(d)
    json.dump({'type': 'FeatureCollection', 'features': feats}, open(os.path.join(w, 'communes-codes.json'), 'w'))
    ms('-i', os.path.join(w, 'communes-codes.json'), 'name=communes', '-simplify', simple, 'weighted', 'keep-shapes',
       '-clean', '-o', os.path.join(w, 'communes.json'), 'format=geojson',
       '-dissolve', 'dep', '+', 'name=deps', '-o', os.path.join(w, 'deps.json'), 'format=geojson', 'target=deps',
       '-dissolve', 'target=communes', '+', 'name=pays', '-o', os.path.join(w, 'pays.json'), 'format=geojson', 'target=pays')
    par, base, points = {}, {}, 0
    for f in json.load(open(os.path.join(w, 'communes.json')))['features']:
        p = f['properties']
        if not f['geometry']: print('   ! géométrie vide :', p['code']); continue
        a = anneaux(f['geometry']); points += sum(len(r) for r in a)
        par.setdefault(p['dep'], {})[p['code']] = a
        g = shape(f['geometry']); gros = max(getattr(g, 'geoms', [g]), key=lambda x: x.area)
        try: c = polylabel(gros.buffer(0), tolerance=0.001)
        except Exception: c = gros.representative_point()
        if not gros.contains(c): c = gros.representative_point()
        base[p['code']] = {'dep': p['dep'], 'lat': round(c.y, 4), 'lon': round(c.x, 4)}
    tailles = {}
    for k, v in par.items():
        t = json.dumps(v, separators=(',', ':')); open(os.path.join(out, 'contours', k + '.json'), 'w').write(t); tailles[k] = len(t)
    dep_c = {f['properties']['dep']: anneaux(f['geometry'], False) for f in json.load(open(os.path.join(w, 'deps.json')))['features']}
    json.dump(dep_c, open(os.path.join(out, 'departements.json'), 'w'), separators=(',', ':'))
    P = json.load(open(os.path.join(w, 'pays.json')))
    contour = [r for g in (P.get('geometries') or [f['geometry'] for f in P.get('features', [])]) if g for r in anneaux(g, False)]
    json.dump(contour, open(os.path.join(out, nom + '-contour.json'), 'w'), separators=(',', ':'))

    wd = {}
    for r in lire_csv(os.path.join(d, 'wikidata-communes.csv')): wd.setdefault(r['code'], r)
    for neuf, vieux in ALIAS_WD.get(pre, {}).items():
        if vieux in wd and neuf not in wd: wd[neuf] = wd[vieux]
    ph = {r['code']: r for r in lire_csv(os.path.join(d, 'photos-inventaire.csv'))}
    for neuf, vieux in ALIAS_WD.get(pre, {}).items():
        if pre + vieux in ph and pre + neuf not in ph: ph[pre + neuf] = ph[pre + vieux]
    def photo(k):
        r = ph.get(k)
        return r['fichier'] if r and (r['auteur'] or r['licence'] in ('Public domain', 'CC0')) else ''
    sans_pop = [k for k in base if not pop.get(k[2:])]
    codes = sorted(base, key=lambda k: (-pop.get(k[2:], 0), k)); n = len(codes); bornes, cumul = [], 0.0
    for t, p in PARTS:
        cumul += p; bornes.append((t, round(cumul * n)))
    tier = lambda rang: next((t for t, b in bornes if rang <= b), 'commun')
    lignes, francises = [], []
    for rang, k in enumerate(codes, 1):
        c, b, i = k[2:], base[k], infos[k[2:]]; wk = wd.get(c) or {}
        nomv = re.sub(r'\s*\((?:[A-Z][A-Za-z]{0,4}\.?|Oldb|Rhld\.?|Allgäu|Saale)\)$', '', i['court']); fr = (wk.get('nom_fr') or '').strip()
        if 'municipalit' in fr.lower() or fr in NOM_REFUSE: fr = ''
        if k in NOM_FORCE:
            fr = NOM_FORCE[k]
        if fr and (pop.get(c, 0) >= SEUIL_NOM_FR or k in NOM_FORCE) and norm(fr) != norm(nomv) and not any(norm(fr) == norm(x) for x in i['officiel'].split('/')):
            nomv = fr; francises.append((i['court'], fr, pop.get(c, 0)))
        ligne = {'code': k, 'nom': nomv, 'departement': b['dep'], 'region': i['region'], 'population': pop.get(c, 0),
                 'latitude': b['lat'], 'longitude': b['lon'], 'tier': tier(rang), 'rang': rang, 'nom_officiel': i['officiel']}
        for l in langues[1:]: ligne['nom_' + l] = wk.get('nom_' + l, '')
        ligne.update({'wikidata': wk.get('wikidata', ''), 'article_fr': wk.get('article_fr', ''), 'photo': photo(k)})
        lignes.append(ligne)
    with open(os.path.join(out, 'communes-%s.csv' % nom), 'w', newline='', encoding='utf-8') as fh:
        wr = csv.DictWriter(fh, fieldnames=list(lignes[0].keys())); wr.writeheader(); wr.writerows(sorted(lignes, key=lambda l: l['code']))
    json.dump(deps, open(os.path.join(out, 'departements-noms.json'), 'w'), ensure_ascii=False, indent=0)
    par_dep = collections.Counter(l['departement'] for l in lignes)
    resume = {'communes': n, 'departements': len(dep_c), 'population': sum(l['population'] for l in lignes), 'sans_population': len(sans_pop),
              'points_par_commune': round(points / max(1, n), 1), 'contours_mo': round(sum(tailles.values()) / 1e6, 2),
              'plus_gros_fichier_ko': round(max(tailles.values()) / 1e3), 'raretes': dict(collections.Counter(l['tier'] for l in lignes)),
              'communes_par_dep_min_max': [min(par_dep.values()), max(par_dep.values())],
              'deps_petits': sorted((k, v) for k, v in par_dep.items() if v < 5),
              'photos': sum(1 for l in lignes if l['photo']), 'wikidata': sum(1 for l in lignes if l['wikidata']),
              'legendaires': [(l['nom'], l['population']) for l in sorted(lignes, key=lambda l: l['rang']) if l['tier'] == 'legendaire'],
              'noms_francais': ['%s → %s' % (a, b) for a, b, _ in sorted(francises, key=lambda x: -x[2])]}
    json.dump(resume, open(os.path.join(out, 'resume.json'), 'w'), ensure_ascii=False, indent=1)
    for k, v in resume.items():
        if k not in ('legendaires', 'noms_francais'): print('   %s : %s' % (k, v))
    print('   légendaires : %s' % ', '.join('%s (%d)' % x for x in resume['legendaires']))
    print('   noms français (%d) : %s' % (len(francises), '; '.join(resume['noms_francais'][:40])))
    if sans_pop: print('   sans population : %s' % ', '.join(infos[k[2:]]['officiel'] for k in sans_pop[:15]))


for nom in VOULUS:
    preparer(nom)
