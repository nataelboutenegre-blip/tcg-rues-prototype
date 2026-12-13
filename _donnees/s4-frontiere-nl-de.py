# 13/12/2026 (Arkhannou, #bugs) : la frontière entre les Pays-Bas et l'Allemagne n'était pas dessinée, sauf des bouts.
# Cause : data/s4-frontiere.json était le contour des quatre pays réunis ; la limite entre deux d'entre eux n'en fait pas partie,
# et les deux sources (CBS, BKG) ne se recouvrent pas exactement : des filets de quelques dizaines de mètres donnaient des morceaux de trait.
# Ici : un contour par pays ; les filets entre Pays-Bas et Allemagne sont comblés (rattachés aux Pays-Bas) pour que les deux tracés coïncident.
# Refait data/s4-frontiere.json et data/s4-terre.json. Usage : python3 s4-frontiere-nl-de.py
import json, os
from shapely.geometry import Polygon
from shapely.ops import unary_union
ICI = os.path.dirname(os.path.abspath(__file__)); JEU = os.path.dirname(ICI)
lire = lambda p: json.load(open(p, encoding='utf-8'))
poly = lambda rings: unary_union([Polygon(r).buffer(0) for r in rings if len(r) >= 4])
def anneaux(g, tol=0.0015, prec=4, aire_min=2e-6):
    g = g.simplify(tol, preserve_topology=True); out = []
    for p in getattr(g, 'geoms', [g]):
        if p.geom_type != 'Polygon' or p.area <= aire_min: continue
        out.append([[round(x, prec), round(y, prec)] for x, y in p.exterior.coords])
    return out
c = {p: poly(lire(os.path.join(ICI, p, 'jeu', p + '-contour.json'))) for p in ['italie', 'allemagne', 'pays-bas', 'portugal']}
de, nl = c['allemagne'], c['pays-bas']
ferme = unary_union([de, nl]).buffer(0.006).buffer(-0.006)          # les filets entre les deux pays sont comblés
filets = ferme.difference(unary_union([de, nl]))
pres = unary_union([p for p in getattr(filets, 'geoms', [filets]) if p.distance(nl) < 0.01 and p.distance(de) < 0.01]) if not filets.is_empty else filets
nl2 = unary_union([nl, pres]).difference(de).buffer(0)
nl2 = unary_union([p for p in getattr(nl2, 'geoms', [nl2]) if p.area > 2e-6])
print('filets comblés : %.1f km²' % (pres.area * 111 * 67), '· Pays-Bas : %.0f → %.0f km²' % (nl.area * 111 * 67, nl2.area * 111 * 67))
front = anneaux(c['italie']) + anneaux(c['portugal']) + anneaux(de) + anneaux(nl2)
s4 = unary_union([c['italie'], c['portugal'], de, nl2])
deja = unary_union([poly(lire(os.path.join(JEU, 'data', f))) for f in
                    ['france-outline.json', 'suisse-terre.json', 'belgique-terre.json', 'luxembourg-terre.json', 'espagne-terre.json', 'micro-etats-terre.json']])
terre = unary_union([s4, s4.buffer(0.03).intersection(deja.buffer(0.03))])
for f, a in [('s4-frontiere.json', front), ('s4-terre.json', anneaux(terre))]:
    p = os.path.join(JEU, 'data', f); avant = lire(p)
    json.dump(a, open(p, 'w'), separators=(',', ':'))
    print(f, ':', len(avant), '→', len(a), 'anneaux,', sum(len(r) for r in avant), '→', sum(len(r) for r in a), 'points,', round(os.path.getsize(p) / 1e3), 'Ko')
