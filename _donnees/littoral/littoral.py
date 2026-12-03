# Les communes du littoral (pour le Port, saison 4) : depuis les contours du jeu.
# Méthode : on dessine toutes les communes sur une grille de 0,01° (≈ 1 km) ; une case vide qui n'est pas dans un pays
# voisin et qui communique avec le bord de la grille est de la mer (les lacs, fermés, n'en sont pas). On « ouvre » la mer
# (érosion puis dilatation de 2 cases) pour ne pas prendre les fentes entre deux contours pour un bras de mer ;
# les rades reliées au large par un goulet (Brest, Lorient) sont rattrapées.
# Une commune est du littoral si une de ses cases touche la mer (à 2 cases près, ≈ 2 km).
# Usage : python3 _donnees/littoral/littoral.py   → _donnees/littoral/littoral.json et resume
import json, glob, os, collections
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
PAS = 0.005
ILES_A_PART = {'E35', 'E38', 'P20', 'P30'}          # placées en encart sur la carte : traitées seules, sans pays voisin
polys = {}
for f in glob.glob(os.path.join(R, 'contours', '*.json')):
    dep = os.path.basename(f)[:-5]
    for code, rings in json.load(open(f, encoding='utf-8')).items():
        polys.setdefault(dep, {})[code] = rings
voisins = [v['a'] for v in json.load(open(os.path.join(R, 'data', 'voisins-s4.json'), encoding='utf-8'))]

def anneaux(a):   # les anneaux d'un pays voisin, quelle que soit la profondeur
    if a and isinstance(a[0][0], (int, float)): yield a; return
    for x in a: yield from anneaux(x)

def calculer(deps, avec_voisins):
    codes = [c for d in deps for c in polys[d]]
    pts = [p for d in deps for c in polys[d] for ring in polys[d][c] for p in ring]
    x0, x1 = min(p[0] for p in pts) - 0.3, max(p[0] for p in pts) + 0.3
    y0, y1 = min(p[1] for p in pts) - 0.3, max(p[1] for p in pts) + 0.3
    W, H = int((x1 - x0) / PAS) + 1, int((y1 - y0) / PAS) + 1
    pix = lambda ring: [((p[0] - x0) / PAS, (y1 - p[1]) / PAS) for p in ring]
    lab = Image.new('I', (W, H), 0); dl = ImageDraw.Draw(lab)
    for i, c in enumerate(codes, 1):
        d = next(d for d in deps if c in polys[d])
        for ring in polys[d][c]:
            if len(ring) >= 3: dl.polygon(pix(ring), fill=i)
    L = np.array(lab, dtype=np.int32)
    terre = L > 0
    if avec_voisins:
        vo = Image.new('1', (W, H), 0); dv = ImageDraw.Draw(vo)
        for a in voisins:
            for ring in anneaux(a):
                if len(ring) >= 3: dv.polygon(pix(ring), fill=1)
        terre |= ndimage.binary_dilation(np.array(vo, dtype=bool), iterations=4)
    vide = ~terre
    ouvert = ndimage.binary_opening(vide, iterations=2)
    et, n = ndimage.label(ouvert)
    bords = set(np.unique(np.concatenate([et[0], et[-1], et[:, 0], et[:, -1]]))) - {0}
    # les rades et les estuaires (Brest, Lorient) : assez larges pour rester après l'ouverture, mais reliés au large
    # par un goulet plus étroit. On les garde s'ils communiquent avec le large dans la grille brute (sans ouverture).
    brut, _ = ndimage.label(vide)
    large = set(np.unique(brut[np.isin(et, list(bords))])) - {0}
    garder = [k for k in range(1, n + 1) if k in bords]
    reste = np.unique(et[(et > 0) & np.isin(brut, list(large))])
    mer = np.isin(et, list(set(garder) | set(reste.tolist())))
    pres = ndimage.binary_dilation(mer, iterations=3)
    touches = np.unique(L[pres & (L > 0)])
    return {codes[i - 1] for i in touches if i > 0}, codes

# ports réels que la grille ne voit pas : rade étroite (Lorient), golfe recouvert par le contour simplifié de la Slovénie
# (Trieste, Muggia), ria couverte par les contours (Bilbao)
FORCES = {'56121': 'Lorient', '56098': 'Lanester', 'IT032006': 'Trieste', 'IT032003': 'Muggia', 'ES48020': 'Bilbao', 'ES48078': 'Portugalete'}
principal = [d for d in polys if len(d) <= 3 and not (d.isdigit() and len(d) == 3) and d not in ILES_A_PART]
littoral, tous = calculer(principal, True)
for d in sorted(ILES_A_PART | {d for d in polys if d.isdigit() and len(d) == 3}):
    l, c = calculer([d], False); littoral |= l; tous += c
def pays(c):
    for p in ('IT', 'DE', 'NL', 'PT', 'ES', 'BE', 'LU', 'CH', 'AD', 'MC', 'SM', 'VA', 'LI', 'MT'):
        if c.startswith(p): return p
    return 'FR'
littoral |= set(FORCES)
cnt = collections.Counter(pays(c) for c in littoral); tot = collections.Counter(pays(c) for c in tous)
json.dump(sorted(littoral), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'littoral.json'), 'w'), separators=(',', ':'))
print(len(littoral), 'communes du littoral sur', len(tous))
for p, n in cnt.most_common(): print(f'  {p} {n} / {tot[p]}')
