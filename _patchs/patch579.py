# patch579 : la cloche annonçait un échange de clan à l'envers (« Tu reçois X, tu donnes Y » inversés). Signalé par Ulric le 03/12.
# Dans une proposition reçue, « donne » est la commune que JE donne et « recoit » celle que JE reçois (comme dans l'écran du clan).
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:80]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
rep('app.js', "s: `Tu reçois ${echapperTexte((x.donne && x.donne.nom) || '')}, tu donnes ${echapperTexte((x.recoit && x.recoit.nom) || '')}`,",
              "s: `Tu reçois ${echapperTexte((x.recoit && x.recoit.nom) || '')}, tu donnes ${echapperTexte((x.donne && x.donne.nom) || '')}`,   // patch579")
