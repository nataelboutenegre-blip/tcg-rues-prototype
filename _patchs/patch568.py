# patch568 : l'Espagne dans le filtre « Pays » des échanges de clan (D.C.A, 30/11)
# Les communes espagnoles étaient rangées avec la France.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
rep('app.js', """const CE_PAYS = { FR: '🇫🇷 France', CH: '🇨🇭 Suisse', BE: '🇧🇪 Belgique', LU: '🇱🇺 Luxembourg' };
function cePays(dep){ return estCanton(dep) ? 'CH' : estProvinceBe(dep) ? 'BE' : estCantonLu(dep) ? 'LU' : 'FR'; }""",
"""const CE_PAYS = { FR: '🇫🇷 France', CH: '🇨🇭 Suisse', BE: '🇧🇪 Belgique', LU: '🇱🇺 Luxembourg', ES: '🇪🇸 Espagne' };   // patch568
function cePays(dep){ return paysDuDep(dep); }   // patch568 : l'Espagne (et l'Andorre) à part""")
rep('app.js', """${['FR', 'CH', 'BE', 'LU'].filter(p => lp.includes(p))""", """${['FR', 'CH', 'BE', 'LU', 'ES'].filter(p => lp.includes(p))""")
rep('app.js', """(pays === 'BE' ? 'Toutes les provinces' : 'Tous les cantons')""", """(pays === 'BE' || pays === 'ES' ? 'Toutes les provinces' : 'Tous les cantons')""")
