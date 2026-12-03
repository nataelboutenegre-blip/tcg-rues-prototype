# L'altitude de chaque commune du jeu (minimum, moyenne, maximum), pour les règles de relief (saison 4, en cours de saison).
# Vérifié le 03/12 sur la Savoie (dalles fabriquées depuis les SRTM de la maquette) : 7 m d'écart médian avec la maquette.
# Source : les dalles « Terrain Tiles » d'Amazon (format terrarium, zoom 9, environ 200 à 300 m par point), données
# libres (SRTM, ETOPO1, GMTED… : attribution dans les mentions légales).
#   python3 relief.py tuiles                → tuiles-z9.json (les dalles à télécharger, d'après les contours du jeu)
#   python3 relief.py calcul relief-z9.zip  → altitudes.json  {code: [min, moyenne, max]} en mètres
# Le téléchargement se fait sur le Mac de Nataël : telecharger-relief.py (le conteneur de Claude n'a pas accès à Internet).
import json, glob, os, sys, math, io, zipfile
ICI = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(ICI, '..', '..')
Z = 9; T = 256
# les archipels placés en encart sur la carte : leurs contours sont décalés (voir saison4-jeu.py et monuments-s4-liste.py)
DECALAGES = {'E35': (6.0, 6.8), 'E38': (6.0, 6.8), 'P20': (13.3, 2.2), 'P30': (5.6, 4.6)}

def communes():
    for f in sorted(glob.glob(os.path.join(R, 'contours', '*.json'))):
        dep = os.path.basename(f)[:-5]; dx, dy = DECALAGES.get(dep, (0, 0))
        for code, rings in json.load(open(f, encoding='utf-8')).items():
            yield code, dep, [[(p[0] - dx, p[1] - dy) for p in r] for r in rings]

def px(lon, lat):   # coordonnées en points du zoom Z (Web Mercator)
    n = 2 ** Z * T; lat = max(-85, min(85, lat))
    return (lon + 180) / 360 * n, (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n

if sys.argv[1] == 'tuiles':
    S = set()
    for code, dep, rings in communes():
        pts = [px(*p) for r in rings for p in r]
        x0, x1 = int(min(p[0] for p in pts) // T), int(max(p[0] for p in pts) // T)
        y0, y1 = int(min(p[1] for p in pts) // T), int(max(p[1] for p in pts) // T)
        S.update((x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1))
    # une dalle de plus tout autour : la carte en relief (relief3d.py) efface le relief en 25 km hors du territoire, il lui faut ces abords
    S |= {(x + i, y + j) for (x, y) in S for i in (-1, 0, 1) for j in (-1, 0, 1)}
    json.dump({'zoom': Z, 'url': 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png', 'tuiles': sorted(S)},
              open(os.path.join(ICI, 'tuiles-z9.json'), 'w'), separators=(',', ':'))
    print(len(S), 'dalles')

elif sys.argv[1] == 'calcul':
    import numpy as np
    from PIL import Image, ImageDraw
    zf = zipfile.ZipFile(sys.argv[2]); cache = {}
    def dalle(x, y):
        if (x, y) not in cache:
            try:
                a = np.asarray(Image.open(io.BytesIO(zf.read(f'{Z}/{x}/{y}.png'))).convert('RGB'), dtype=np.float32)
                cache[(x, y)] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
            except KeyError: cache[(x, y)] = None
        return cache[(x, y)]
    out, sans = {}, []
    for code, dep, rings in communes():
        pts = [[px(*p) for p in r] for r in rings]
        allp = [p for r in pts for p in r]
        X0, X1 = int(min(p[0] for p in allp)), int(max(p[0] for p in allp)) + 1
        Y0, Y1 = int(min(p[1] for p in allp)), int(max(p[1] for p in allp)) + 1
        W, H = X1 - X0 + 1, Y1 - Y0 + 1
        grille = np.full((H, W), np.nan, np.float32)
        for tx in range(X0 // T, X1 // T + 1):
            for ty in range(Y0 // T, Y1 // T + 1):
                a = dalle(tx, ty)
                if a is None: continue
                gx0, gy0 = max(X0, tx * T), max(Y0, ty * T); gx1, gy1 = min(X1, tx * T + T - 1), min(Y1, ty * T + T - 1)
                grille[gy0 - Y0:gy1 - Y0 + 1, gx0 - X0:gx1 - X0 + 1] = a[gy0 - ty * T:gy1 - ty * T + 1, gx0 - tx * T:gx1 - tx * T + 1]
        m = Image.new('1', (W, H), 0); d = ImageDraw.Draw(m)
        for r in pts:
            if len(r) >= 3: d.polygon([(p[0] - X0, p[1] - Y0) for p in r], fill=1)
        masque = np.asarray(m, dtype=bool) & ~np.isnan(grille)
        v = grille[masque]
        if v.size == 0:   # commune plus petite qu'un point : le point de son centre
            cx = sum(p[0] for p in allp) / len(allp) - X0; cy = sum(p[1] for p in allp) / len(allp) - Y0
            g = grille[min(H - 1, int(cy)), min(W - 1, int(cx))]
            if np.isnan(g): sans.append(code); continue
            v = np.array([g])
        v = np.maximum(v, 0)   # la mer à 0
        haut = float(v.max())
        if v.size >= 20: haut = min(haut, float(np.percentile(v, 99.5)) + 500)   # les points aberrants des dalles (Saint-Joseph, La Réunion : 5 389 m)
        out[code] = [int(round(float(v.min()))), int(round(float(v.mean()))), int(round(haut))]
        if len(cache) > 400: cache.clear()
    json.dump(out, open(os.path.join(ICI, 'altitudes.json'), 'w'), separators=(',', ':'))
    print(len(out), 'communes ;', len(sans), 'sans altitude', sans[:20])
