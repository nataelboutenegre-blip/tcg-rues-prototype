# Saison 4 : des lieux célèbres de Wikidata (brut/<pays>.json) à une liste de monuments proposés, un par commune.
#   1. on ne garde que ce qui est un monument (type : cathédrale, château, palais, temple, pont…) ; ni communes, ni montagnes, ni clubs
#   2. chaque lieu est rattaché à sa commune du jeu par ses coordonnées (contours/<dep>.json ; Açores, Madère et Canaries sont décalés)
#   3. un seul monument par commune : le plus connu (nombre de langues de sa page Wikipédia)
#   4. le dessin des grands chantiers est déduit du type (cathedrale, abbaye, fort, chateau, palais, dome, antique, edifice, phare)
# Sortie : _donnees/monuments-s4/monuments-s4-candidats.csv (tout, trié par pays et notoriété)
# Usage : python3 monuments-s4-liste.py <dossier brut>
import csv, glob, json, os, re, sys
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
BRUT = sys.argv[1]
ICI = os.path.dirname(os.path.abspath(__file__)); JEU = os.path.normpath(os.path.join(ICI, '..', '..'))
PAYS = {'italie': 'IT', 'allemagne': 'DE', 'pays-bas': 'NL', 'portugal': 'PT', 'espagne': 'ES', 'saint-marin': 'SM', 'vatican': 'VA',
        'liechtenstein': 'LI', 'malte': 'MT', 'andorre': 'AD', 'monaco': 'MC'}
# types Wikidata sans libellé français dans le téléchargement
QID = {'Q16970': 'église', 'Q16560': 'palais', 'Q174782': 'place', 'Q23413': 'château fort', 'Q751876': 'château', 'Q2977': 'cathédrale',
       'Q44613': 'monastère', 'Q160742': 'abbaye', 'Q57831': 'forteresse', 'Q12518': 'tour', 'Q12280': 'pont', 'Q39715': 'phare',
       'Q1497375': 'ensemble architectural', 'Q207694': "musée d'art", 'Q33506': 'musée', 'Q4989906': 'monument', 'Q811979': 'édifice',
       'Q41176': 'bâtiment', 'Q163687': 'basilique', 'Q317557': 'église paroissiale', 'Q34627': 'synagogue', 'Q32815': 'mosquée',
       'Q24354': 'théâtre', 'Q153562': 'opéra', 'Q483110': 'stade', 'Q1549591': 'grande ville', 'Q15089': 'province', 'Q16110': 'région',
       'Q178561': 'bataille', 'Q1288568': 'langue', 'Q15661340': 'cité antique', 'Q19860854': 'édifice détruit', 'Q839954': 'site archéologique'}
# le dessin, dans l'ordre où l'on teste
DESSINS = [
 ('phare', r'\bphare'),
 ('antique', r'amphithéâtre|théâtre romain|théâtre antique|temple romain|temple grec|temple antique|arc de triomphe|aqueduc|thermes|forum|site archéologique|cité antique|nuraghe|nécropole|catacombe|villa romaine|mausolée|pont romain|ruines|cirque romain|temple étrusque|dolmen|mégalith'),
 ('abbaye', r'abbaye|monastère|couvent|chartreuse|prieuré|ermitage|sanctuaire'),
 ('cathedrale', r'cathédrale|basilique|église|collégiale|chapelle|baptistère|\bdôme|duomo|campanile|clocher|beffroi|synagogue|mosquée|tour d\'église|münster'),
 ('fort', r'château fort|forteresse|citadelle|\bfort\b|rempart|enceinte|porte de ville|alcazar|alcazaba|tour défensive|tour de guet|fortification|bastion|burg\b|kremlin|château-fort|muraille|tour fortifiée'),
 ('chateau', r'château|schloss|manoir|résidence royale|pavillon de chasse|villa\b|maison de plaisance'),
 ('dome', r'parlement|capitole|panthéon|observatoire|coupole|rotonde'),
 ('palais', r'palais|palazzo|hôtel de ville|mairie|place\b|galerie|opéra|théâtre|musée|bibliothèque|bourse|halle|ensemble architectural|complexe immobilier|palais de justice|hôpital historique|université historique'),
 ('edifice', r'\btour\b|pont|moulin|fontaine|monument|mémorial|statue|colonne|obélisque|gratte-ciel|tour d\'observation|tour inclinée|viaduc|écluse|digue|barrage|funiculaire|ascenseur|porte\b|édifice|bâtiment|gare\b|maison\b|trullo|escalier|horloge|sculpture|œuvre|habitat collectif|immeuble'),
]
# types qui écartent le lieu, quel que soit le reste
REFUS = re.compile(r"^commune|commune d|commune de|commune éparse|frazione|municipio|municipalité|^ville|grande ville|petite ville|ville d|province|région|quartier|arrondissement|district|land\b|kreis|canton|langue|dialecte|bataille|siège\b|élection|édition d|saison sportive|événement|festival|club|équipe|entreprise|université$|^université|station de métro|gare ou arrêt|aéroport|aérodrome|circuit|parc d'attractions|parc national|aire protégée|montagne|fleuve|lac\b|île\b|vallée|chaîne de montagnes|volcan|mer\b|peinture|fresque|tableau|sculpture de marbre|code|journal|radio|chaîne de télévision|discipline|compétition|course|championnat|tournoi|traité|accident|séisme|attentat|ancienne commune|localité|village|hameau|ortsteil|stadtteil|section de commune|freguesia|paroisse civile|concelho|micro-État|État|pays\b|enclave|exclave|principauté|royaume|république|duché|comté|empire|ordre\b|parti\b|parti politique|^ministère|agence|banque|musée d'un club|camp de concentration|camp d'extermination|camp de transit|camp de regroupement|camp nazi|camp d'internement|opération militaire|artéfact|artefact|objet archéologique|figurine|sommet|\bpic\b|glacier|chemin de pèlerinage|itinéraire|catastrophe|pont effondré|quartier général|bunker", re.I)
# écartés à la main : lieux liés au nazisme ou à une catastrophe, objets, routes, erreurs de coordonnées
EXCLUS = re.compile(r"Berghof|Kehlsteinhaus|Nid d'Aigle|Wolfsschanze|Führer|Reichsparteitag|congrès du parti|Gestapo|Buchenwald|Dachau|Bergen-Belsen|Sachsenhausen|Ravensbrück|Dora|Westerbork|Neuengamme|Flossenbürg|Market Garden|disque de Nebra|Homme-lion|Vénus de|Irminsul|Danevirke|Chemins de Saint-Jacques|Vía de la Plata|pont Morandi|Vajont|dôme du Goûter|Melilla|Valle de los Caídos|Cuelgamuros|mur de Berlin|Stasi|Checkpoint|Hindenburg|Stammheim|Wewelsburg|Prora|Peenemünde|Obersalzberg|Topographie|Hohle Fels|David$|La Cène|-centrale$|Düsseldorf-Ville|Parkstadion|^stade |Commerzbank|Post Tower|^Virgo$|Blautopf|Pyramide du Temps|Collection Philippi|In Tempo|Conventico|^observatoire|Observatoire de|musées de Mequinenza|Coreca", re.I)
# le monument imposé d'une commune quand le plus connu n'est pas le bon symbole
FORCES = {'IT048017': 'Q191739'}   # Florence : la cathédrale Santa Maria del Fiore plutôt que la galerie des Offices
# un musée n'est choisi que s'il est nettement plus connu que le premier monument « bâti » de la commune
PUR_MUSEE = re.compile(r"cathédrale|basilique|église|château|palais\b|palazzo|tour|temple|amphithéâtre|abbaye|monastère|forteresse|pont|porte|arc de|fontaine|théâtre|opéra|site archéologique", re.I)
def poids(x): return x['langues'] * (0.6 if x['musee'] else 1)
def taille(n): return 'grand' if n >= 45 else 'moyen' if n >= 30 else 'petit'
def dessin(noms):
    txt = ' | '.join(noms).lower()
    for d, rx in DESSINS:
        if re.search(rx, txt): return d
    return None
# --- les communes du jeu, par leurs contours
polys, codes = [], []
for f in glob.glob(os.path.join(JEU, 'contours', '*.json')):
    dep = os.path.basename(f)[:-5]
    if not (re.match(r'^(I[A-Z]{2}|D[0-9A-G][0-9]|N[A-Z]{2}|P\d\d|E\d\d|AND|MCO|SMR|VAT|LIE|MLT)$', dep)): continue
    for code, rings in json.load(open(f)).items():
        if not re.match(r'^(IT|DE|NL|PT|ES|AD|MC|SM|VA|LI|MT)', code): continue
        for r in rings:
            if len(r) >= 4:
                p = Polygon(r)
                if not p.is_valid: p = p.buffer(0)
                if not p.is_empty: polys.append(p); codes.append((code, dep))
arbre = STRtree(polys)
DECALAGES = {'PT': [(0, 0), (5.6, 4.6), (13.3, 2.2)], 'ES': [(0, 0), (6.0, 6.8)]}
def commune(lon, lat, pays):
    for dx, dy in DECALAGES.get(pays, [(0, 0)]):
        pt = Point(lon + dx, lat + dy)
        for i in arbre.query(pt):
            if codes[i][0].startswith(pays) and polys[i].covers(pt): return codes[i]
        if pays in ('VA', 'MC'):   # un seul morceau, coordonnées parfois au bord
            i = arbre.nearest(pt)
            if codes[i][0].startswith(pays) and polys[i].distance(pt) < 0.01: return codes[i]
    return None
noms_communes = {}
for f in glob.glob(os.path.join(JEU, '_donnees', '*', 'jeu', 'communes-*.csv')):
    for r in csv.DictReader(open(f, encoding='utf-8')): noms_communes[r['code']] = r['nom']
lignes, bilan = [], {}
for nom, p2 in PAYS.items():
    d = json.load(open(os.path.join(BRUT, nom + '.json'), encoding='utf-8')); T = d['types']
    vus = hors = 0; par = {}
    for l in d['lieux']:
        noms = [T.get(t) or QID.get(t) or t for t in l['types']]
        if any(REFUS.search(n) for n in noms): continue
        ds = dessin(noms)
        if not ds or EXCLUS.search(l['fr'] or l['en'] or ''): continue
        if not (l['fr'] or l['en']): continue
        m = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', l['coord'])
        if not m: continue
        vus += 1
        c = commune(float(m.group(1)), float(m.group(2)), p2)
        if not c: hors += 1; continue
        x = {'pays': p2, 'code': c[0], 'departement': c[1], 'commune': noms_communes.get(c[0], ''), 'monument': l['fr'] or l['en'], 'langues': l['langues'],
             'dessin': ds, 'type': next((n for n in noms if not re.match(r'^Q\d+$', n)), ''), 'image': l['image'], 'wikidata': l['q'], 'autres': 0,
             'musee': any('musée' in n.lower() for n in noms) and not any(PUR_MUSEE.search(n) for n in noms)}
        par.setdefault(c[0], []).append(x)
    for code, xs in par.items():
        xs.sort(key=lambda x: (x['wikidata'] != FORCES.get(code), -poids(x), x['wikidata']))
        xs[0]['autres'] = len(xs) - 1
        xs[0]['suivants'] = ' ; '.join('%s (%d)' % (x['monument'], x['langues']) for x in xs[1:4])
        xs[0]['taille'] = taille(xs[0]['langues']); lignes.append(xs[0])
    bilan[p2] = (vus, hors, len(par))
ordre = list(PAYS.values())
lignes.sort(key=lambda x: (ordre.index(x['pays']), -x['langues'], x['code']))
with open(os.path.join(ICI, 'monuments-s4-candidats.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=['pays', 'code', 'departement', 'commune', 'monument', 'langues', 'dessin', 'taille', 'type', 'image', 'wikidata', 'autres', 'suivants'], extrasaction='ignore')
    w.writeheader(); w.writerows(lignes)
for p2 in ordre:
    v, h, n = bilan[p2]; l = [x for x in lignes if x['pays'] == p2]
    print('%s : %5d monuments vus, %4d hors communes, %4d communes | ≥15 : %4d  ≥20 : %4d  ≥25 : %4d  ≥30 : %4d  ≥40 : %3d | sans image ≥20 : %d'
          % (p2, v, h, n, *(sum(1 for x in l if x['langues'] >= s) for s in (15, 20, 25, 30, 40)), sum(1 for x in l if x['langues'] >= 20 and not x['image'])))
