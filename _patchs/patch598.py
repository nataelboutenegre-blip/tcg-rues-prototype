# patch598 : le fond de l'Afrique du Nord (retour de Nataël, 13/12 10 h 56 : « il manque des pays », la côte coupée net).
# data/voisins-s4.json refait par _donnees/voisins-afrique.py : Maroc, Algérie, Tunisie jusqu'à 27° N, Libye et Grèce ajoutées.
# Le fichier est en cache (force-cache) : sa version passe à 3.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
rep('app.js', """    const lire = (f) => fetch('data/' + f + (['voisins.json',""", """    const lire = (f) => fetch('data/' + f + (f === 'voisins-s4.json' ? '?v=3' : ['voisins.json',""")
