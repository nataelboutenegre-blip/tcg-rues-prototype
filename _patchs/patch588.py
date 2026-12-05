# patch588 : roue du Front, la Relance s'annonce telle qu'elle marche (ASMFCB, 4/12 : « deux fois deux tours offerts, j'en ai eu que deux »).
# La règle ne change pas : la Relance rend le tour joué (il revient dans les tours normaux) et ajoute 1 tour offert.
# Avant, la case et le gain disaient « 2 tours offerts » alors que le compteur des offerts ne montait que de 1.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', "  if(Number(k.relance)) return Number(k.relance) > 1 ? `${Number(k.relance)} tours offerts` : 'Un tour offert';   // patch351, patch385",
    "  if(Number(k.relance)) return Number(k.relance) > 1 ? `Tour rendu + ${Number(k.relance) - 1} offert${Number(k.relance) > 2 ? 's' : ''}` : 'Tour rendu';   // patch351, patch385, patch588")
rep('app.js', "  if(offert) parts.push(nOff > 1 ? `${nOff} tours offerts` : 'Tour offert');",
    "  if(offert) parts.push(nOff > 1 ? `Tour rendu + ${nOff - 1} offert${nOff > 2 ? 's' : ''}` : 'Tour rendu');   // patch588")
rep('app.js', "  else if(offert) note = nOff > 1 ? `Ton tour est rendu et tu gagnes ${nOff - 1 > 1 ? nOff - 1 + ' tours offerts' : 'un tour offert'}, hors des ${Number(ROUE && ROUE.par_jour) || 50} du jour : relance la roue !`",
    "  else if(offert) note = nOff > 1 ? `Ton tour revient dans tes tours du jour, et ${nOff - 1 > 1 ? nOff - 1 + ' tours offerts s’ajoutent' : 'un tour offert s’ajoute'} à ta réserve : ${nOff} tours de plus en tout !` /* patch588 */")
