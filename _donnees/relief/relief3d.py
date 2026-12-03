# Le relief de la carte en 3D (« Vue relief », saison 4) : une grille d'ensemble + des dalles fines chargées à la demande.
#   python3 relief3d.py relief-z9.zip   → ../../relief/index.json, base.json, t/X_Y.json
# Mêmes dalles d'altitude que relief.py (Terrain Tiles d'Amazon, zoom 9). Les hauteurs sont dans les coordonnées DE LA CARTE :
# les archipels en encart (Canaries, Açores, Madère) sont à leur place d'encart. L'outre-mer n'y est pas.
# Hors du territoire du jeu, le relief s'efface en 25 km (les pays voisins restent plats).
# Format d'une grille : entiers 16 bits (demi-mètres), chaque ligne en différences avec le point d'avant, en base64.
import json, glob, os, sys, math, io, zipfile, base64
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
ICI = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(ICI, '..', '..'); OUT = os.path.join(R, 'relief')
Z = 9; T = 256
DECALAGES = {'E35': (6.0, 6.8), 'E38': (6.0, 6.8), 'P20': (13.3, 2.2), 'P30': (5.6, 4.6)}
OUTRE_MER = {'971', '972', '973', '974', '976'}
DLON, DLAT = 1.0, 0.7          # une dalle : 1° x 0,7° (environ 77 km de côté)
NF, NB = 192, 24               # mailles par dalle : fine (400 m) et d'ensemble (3,2 km)
FONDU_KM = 25
VERSION = '1'                  # à monter quand les dalles changent (le jeu les redemande)
PM = 100                       # masque du territoire : 100 points par degré

# ---- le territoire du jeu, dans les coordonnées de la carte ----
deps = {}
for f in sorted(glob.glob(os.path.join(R, 'contours', '*.json'))):
    d = os.path.basename(f)[:-5]
    if d in OUTRE_MER: continue
    deps[d] = [r for rings in json.load(open(f, encoding='utf-8')).values() for r in rings if len(r) >= 3]
lons = [p[0] for rs in deps.values() for r in rs for p in r]; lats = [p[1] for rs in deps.values() for r in rs for p in r]
LON0 = math.floor(min(lons) - 0.6); LAT1 = math.ceil((max(lats) + 0.5) * 10) / 10
NTX = math.ceil((max(lons) + 0.6 - LON0) / DLON); NTY = math.ceil((LAT1 - (min(lats) - 0.5)) / DLAT)
print('carte : lon', LON0, 'à', LON0 + NTX * DLON, '; lat', round(LAT1 - NTY * DLAT, 2), 'à', LAT1, ';', NTX, 'x', NTY, 'dalles')
encarts = []                   # (lon0, lon1, lat0, lat1, dx, dy) : là, le vrai terrain est à (lon - dx, lat - dy)
for d, (dx, dy) in DECALAGES.items():
    if d not in deps: continue
    a = [p[0] for r in deps[d] for p in r]; b = [p[1] for r in deps[d] for p in r]
    encarts.append((min(a) - .3, max(a) + .3, min(b) - .3, max(b) + .3, dx, dy))
MW, MH = int(NTX * DLON * PM), int(NTY * DLAT * PM)
im = Image.new('L', (MW, MH), 0); dr = ImageDraw.Draw(im)
for rs in deps.values():
    for r in rs: dr.polygon([((p[0] - LON0) * PM, (LAT1 - p[1]) * PM) for p in r], fill=255)
terre = np.asarray(im) > 0
kmx = 111.32 * math.cos(math.radians(46)) / PM; kmy = 110.57 / PM
dist = ndimage.distance_transform_edt(~terre, sampling=(kmy, kmx))
t = np.clip(1 - dist / FONDU_KM, 0, 1); FONDU = (t * t * (3 - 2 * t)).astype(np.float32)

# ---- les dalles d'altitude ----
zf = zipfile.ZipFile(sys.argv[1]); cache = {}; noms = set(zf.namelist())
def dalle(x, y):
    if (x, y) not in cache:
        if len(cache) > 300: cache.clear()
        n = f'{Z}/{x}/{y}.png'
        if n in noms:
            a = np.asarray(Image.open(io.BytesIO(zf.read(n))).convert('RGB'), dtype=np.float32)
            cache[(x, y)] = np.maximum(a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768, 0)
        else: cache[(x, y)] = None
    return cache[(x, y)]
def hauteurs(lo, la):          # lo, la : grilles 2D de longitudes et latitudes DE LA CARTE → mètres
    lo = lo.copy(); la = la.copy()
    for (a, b, c, d, dx, dy) in encarts:
        m = (lo >= a) & (lo <= b) & (la >= c) & (la <= d); lo[m] -= dx; la[m] -= dy
    n = 2 ** Z * T
    X = (lo + 180) / 360 * n - .5; r = np.radians(la); Y = (1 - np.log(np.tan(r) + 1 / np.cos(r)) / math.pi) / 2 * n - .5
    out = np.zeros(lo.shape, np.float32)
    # par paquets de dalles (les encarts sautent loin) : on traite chaque dalle source touchée
    tx = np.floor(X / T).astype(int); ty = np.floor(Y / T).astype(int)
    for (a, b) in set(zip(tx.ravel().tolist(), ty.ravel().tolist())):
        m = (tx == a) & (ty == b)
        # mosaïque 2 x 2 autour, pour interpoler aux bords
        mo = np.zeros((T + 2, T + 2), np.float32)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                s = dalle(a + i, b + j)
                if s is None: continue
                ys = slice(0, 1) if j < 0 else slice(1, T + 1) if j == 0 else slice(T + 1, T + 2)
                xs = slice(0, 1) if i < 0 else slice(1, T + 1) if i == 0 else slice(T + 1, T + 2)
                sy = slice(T - 1, T) if j < 0 else slice(0, T) if j == 0 else slice(0, 1)
                sx = slice(T - 1, T) if i < 0 else slice(0, T) if i == 0 else slice(0, 1)
                mo[ys, xs] = s[sy, sx]
        out[m] = ndimage.map_coordinates(mo, [Y[m] - b * T + 1, X[m] - a * T + 1], order=1, mode='nearest')
    return out
def fondu(lo, la):
    return ndimage.map_coordinates(FONDU, [(LAT1 - la) * PM - .5, (lo - LON0) * PM - .5], order=1, mode='nearest')
def coder(h):
    u = np.clip(np.round(h * 2), 0, 65535).astype(np.int32)
    d = u.copy(); d[:, 1:] = u[:, 1:] - u[:, :-1]
    return base64.b64encode((d & 0xFFFF).astype('<u2').tobytes()).decode()

os.makedirs(os.path.join(OUT, 't'), exist_ok=True)
for f in glob.glob(os.path.join(OUT, 't', '*.json')): os.remove(f)
BW, BH = NTX * NB + 1, NTY * NB + 1
base = np.zeros((BH, BW), np.float32); fines = []; poids = 0; haut = 0
for ty in range(NTY):
    for tx in range(NTX):
        m = FONDU[int(ty * DLAT * PM):int((ty + 1) * DLAT * PM) + 1, int(tx * DLON * PM):int((tx + 1) * DLON * PM) + 1]
        if m.max() <= 0: continue
        lo, la = np.meshgrid(LON0 + tx * DLON + np.arange(NF + 1) / NF * DLON, LAT1 - ty * DLAT - np.arange(NF + 1) / NF * DLAT)
        h = hauteurs(lo, la) * fondu(lo, la)
        # la grille d'ensemble : la moyenne autour de chaque point (pas un point isolé)
        g = ndimage.uniform_filter(h, size=NF // NB + 1, mode='nearest')[::NF // NB, ::NF // NB]
        base[ty * NB:ty * NB + NB + 1, tx * NB:tx * NB + NB + 1] = g
        if terre[int(ty * DLAT * PM):int((ty + 1) * DLAT * PM), int(tx * DLON * PM):int((tx + 1) * DLON * PM)].any() and h.max() >= 1:
            t_ = json.dumps({'b64': coder(h)}); open(os.path.join(OUT, 't', f'{tx}_{ty}.json'), 'w').write(t_)
            fines.append(f'{tx}_{ty}'); poids += len(t_); haut = max(haut, float(h.max()))
    print('rang', ty + 1, '/', NTY, len(fines), 'dalles fines', flush=True)
json.dump({'w': BW, 'h': BH, 'b64': coder(base)}, open(os.path.join(OUT, 'base.json'), 'w'))
json.dump({'lon0': LON0, 'lat1': LAT1, 'ntx': NTX, 'nty': NTY, 'dlon': DLON, 'dlat': DLAT, 'nf': NF, 'nb': NB, 'unite': 0.5, 'version': VERSION, 'fines': fines},
          open(os.path.join(OUT, 'index.json'), 'w'), separators=(',', ':'))
print('dalles fines', len(fines), ';', round(poids / 1e6, 1), 'Mo ; ensemble', BW, 'x', BH, os.path.getsize(os.path.join(OUT, 'base.json')), 'octets ; point le plus haut', round(haut))
Image.fromarray(np.clip(base / 3000 * 255, 0, 255).astype(np.uint8)).save('/tmp/relief3d-controle.png')
