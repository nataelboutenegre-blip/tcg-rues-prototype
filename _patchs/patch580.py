# patch580 : une commune échangée peut repartir au bout de 3 h au lieu de 48 h (serveur : s3-101). Les textes suivent.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t and a not in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:80]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
rep('app.js', "échangée il y a moins de 48 h", "échangée il y a moins de 3 h", 2)
rep('index.html', "échangée il y a moins de 48 h", "échangée il y a moins de 3 h")
