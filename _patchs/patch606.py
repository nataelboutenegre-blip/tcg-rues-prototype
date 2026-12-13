# patch606 : de près, tous les départements à l'écran montrent leurs communes (signalé par ASMFCB le 13/12 : « Les départements se couvrent »).
# Avant : un département français sans aucune commune possédée ne chargeait pas ses contours → un aplat uni à côté des départements
# maillés, très visible depuis la remise à zéro de la saison 4. Les cantons, provinces et régions des autres pays le faisaient déjà (patch462).
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
rep('app.js', "        if(!estEtrangerDep(d) || !estZoneCarte(d)) continue;",
              "        if(!estZoneCarte(d)) continue;   // patch606 : la France aussi (avant : seulement les autres pays)")
