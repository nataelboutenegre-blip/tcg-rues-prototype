# patch601 : la frontière Pays-Bas / Allemagne (Arkhannou, #bugs, 13/12 16 h 39) : elle n'était pas dessinée, sauf des bouts de trait.
# data/s4-frontiere.json et data/s4-terre.json refaits par _donnees/s4-frontiere-nl-de.py (un contour par pays, filets comblés).
# Les deux fichiers sont en cache : leur version passe à 4.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
rep('app.js', """(f === 'voisins-s4.json' ? '?v=3' : [""", """(f === 'voisins-s4.json' ? '?v=3' : f === 's4-terre.json' || f === 's4-frontiere.json' ? '?v=4' : [""")
