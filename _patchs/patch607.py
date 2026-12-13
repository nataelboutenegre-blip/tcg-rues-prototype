# patch607 : deux bugs des échanges de clan (signalés par H34VEN le 13/12).
#  1. « Tu reçois » : un filtre pays (ou département) resté sur un pays que la liste ne contient plus (après le choix de sa commune,
#     la liste ne garde que la même rareté) cachait des communes alors que le menu affichait « Tous les pays ». Le filtre se remet à zéro.
#     Et la liste, coupée à 80 communes, le dit maintenant (« 80 sur 312 : filtre par pays ou cherche »).
#  2. Recherche : un code exact de province / région / canton (« ICE » = Caserte) ne cherche plus ces lettres dans les noms (« Nice »).
#     Vaut pour toutes les recherches du jeu (même fonction).
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', """function correspondRecherche(nom, dept, recherche){
  if(!recherche) return true;
  return sansAccents(nom).includes(recherche)""", """function correspondRecherche(nom, dept, recherche){
  if(!recherche) return true;
  { const U = String(recherche).trim().toUpperCase(); if(U.length >= 2 && estEtrangerDep(U)) return String(dept).toUpperCase() === U; }   // patch607 : « ICE » = la province de Caserte, pas « Nice »
  return sansAccents(nom).includes(recherche)""")

rep('app.js', """  if(!l.length) return '<p class="ce-attente">Aucune commune.</p>';
  const pro = cePropose(cote);   // patch537
  return l.slice(0, 80).map(c => {""", """  if(!l.length) return '<p class="ce-attente">Aucune commune.</p>';
  const pro = cePropose(cote);   // patch537
  const plus = l.length > 80 ? `<p class="ce-attente" style="margin:6px 4px 2px">80 communes affichées sur ${l.length} : filtre par pays ou cherche un département.</p>` : '';   // patch607
  return plus + l.slice(0, 80).map(c => {""")

rep('app.js', """  const leurs = ceLeursFiltrees();
  const f1 = document.getElementById('ceF1'), f2 = document.getElementById('ceF2');   // patch534""", """  const leurs = ceLeursFiltrees();
  // patch607 : un filtre resté sur un pays ou un département que la liste ne contient plus (autre coéquipier, autre rareté) se remet à zéro
  for(const [cote, l] of [[1, clanEch.mes], [2, leurs]]){
    if(!l) continue;
    if(clanEch['p' + cote] && !l.some(c => cePays(c.departement) === clanEch['p' + cote])){ clanEch['p' + cote] = ''; clanEch['d' + cote] = ''; }
    if(clanEch['d' + cote] && !l.some(c => String(c.departement) === clanEch['d' + cote])) clanEch['d' + cote] = '';
  }
  const f1 = document.getElementById('ceF1'), f2 = document.getElementById('ceF2');   // patch534""")
