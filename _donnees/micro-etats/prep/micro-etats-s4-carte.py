# Saison 4 : ajoute Saint-Marin, le Vatican, le Liechtenstein et Malte aux fichiers de carte des quatre pays.
# À lancer UNE fois sur les fichiers sortis de _donnees/saison4-fond.py (sinon : git checkout de data/s4-*.json, data/contours-s4.json, data/voisins-s4.json).
#   data/contours-s4.json   + SMR, VAT, LIE, MLT (vus de loin)
#   data/s4-terre.json      + leur terre (le Liechtenstein déborde de ≈ 500 m : pas de filet de fond côté Autriche, source différente)
#   data/s4-frontiere.json  + leur frontière
#   data/voisins-s4.json    − LIECHT. et MALTE, qui deviennent jouables
#   contours/<dep>.json     les communes
# Usage : python3 micro-etats-s4-carte.py   (après micro-etats-s4-jeu.py)
import json, os, shutil
from shapely.geometry import Polygon
ICI = os.path.dirname(os.path.abspath(__file__)); JEU = os.path.normpath(os.path.join(ICI, '..', '..', '..')); SRC = os.path.join(ICI, '..', 'jeu')
D = lambda f: os.path.join(JEU, 'data', f)
ecrire = lambda f, o: json.dump(o, open(D(f), 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
m = json.load(open(os.path.join(SRC, 'micro-s4-carte.json')))
c = json.load(open(D('contours-s4.json')))
if 'SMR' in c: raise SystemExit('Déjà fait : contours-s4.json contient SMR.')
for d, a in m['loin'].items(): c[d] = [[[round(x, 3), round(y, 3)] for x, y in r] for r in a]
ecrire('contours-s4.json', c)
t = json.load(open(D('s4-terre.json'))); f = json.load(open(D('s4-frontiere.json')))
for d, a in m['loin'].items():
    for r in a:
        g = Polygon(r).buffer(0.005) if d == 'LIE' else Polygon(r)
        t.append([[round(x, 4), round(y, 4)] for x, y in g.exterior.coords]); f.append(r)
ecrire('s4-terre.json', t); ecrire('s4-frontiere.json', f)
v = [x for x in json.load(open(D('voisins-s4.json'), encoding='utf-8')) if x['nom'] not in ('LIECHT.', 'MALTE')]
ecrire('voisins-s4.json', v)
for d in m['loin']: shutil.copyfile(os.path.join(SRC, 'contours', d + '.json'), os.path.join(JEU, 'contours', d + '.json'))
print('départements :', len(c), '· terre :', len(t), 'anneaux · frontière :', len(f), '· voisins :', len(v))
