# patch565 : deux « Luxembourg » dans le jeu (Arkhannou, 30/11) : la province belge (WLX, 43 communes)
# et le canton de Luxembourg-Ville (LLU). La bulle de la collection, la recherche par nom et les listes
# les confondaient. La province s'appelle maintenant « Luxembourg belge ».
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
rep('app.js', '"WLG":"Liège","VLI":"Limbourg","WLX":"Luxembourg","WNA":"Namur"', '"WLG":"Liège","VLI":"Limbourg","WLX":"Luxembourg belge","WNA":"Namur"')
