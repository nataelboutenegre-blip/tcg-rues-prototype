# patch605 : QG › Attaquer, la recherche par départements (signalé par Arkhannou le 13/12).
# « D94, D93, D92, D91, D01, ISO, … » ne donnait rien : « D01 » n'existe pas, et un code inconnu devenait un « nom de commune »
# que toutes les cibles devaient contenir. Un code inconnu (2 à 4 caractères avec un chiffre, qui n'est dans aucun nom de commune) est maintenant ignoré, et dit.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', """    const deps = [], pseudos = [], noms = [];
    for(const t of searchText.split(/[,;]/).map(s => s.trim()).filter(Boolean)){
      const ds = codesDepartements(t);   // patch368 : « corse » = 2A et 2B ; patch369 : une région""",
"""    const deps = [], pseudos = [], noms = [], inconnus = [];   // patch605
    for(const t of searchText.split(/[,;]/).map(s => s.trim()).filter(Boolean)){
      const ds = codesDepartements(t);   // patch368 : « corse » = 2A et 2B ; patch369 : une région""")
rep('app.js', """      if([...owners].some(x => x.includes(t))) pseudos.push(t); else noms.push(t);
    }
    cibles = cibles.filter(c => {
      const dept = String(c.communes.departement).toUpperCase();""",
"""      if([...owners].some(x => x.includes(t))) pseudos.push(t);
      else if(/^[a-z0-9]{2,4}$/.test(t) && /\\d/.test(t) && !combatCibles.some(c => sansAccents(c.communes.nom).includes(t))) inconnus.push(t.toUpperCase());   // patch605 : un code de département qui n'existe pas (« D01 ») ne vide plus la liste ; « 13e » reste un nom (Paris 13e)
      else noms.push(t);
    }
    combatCodesInconnus(inconnus);
    cibles = cibles.filter(c => {
      const dept = String(c.communes.departement).toUpperCase();""")
rep('app.js', """function majAideCombat(searchText){
  const grid = document.getElementById('combatGrid');
  if(!grid) return;""", """// patch605 : les codes de département tapés qui n'existent pas, dits au-dessus de la liste
function combatCodesInconnus(l){
  const grid = document.getElementById('combatGrid');
  if(!grid) return;
  let el = document.getElementById('combatInconnu');
  if(!l || !l.length){ if(el) el.hidden = true; return; }
  if(!el){ el = document.createElement('p'); el.id = 'combatInconnu'; el.className = 'combat-aide'; el.style.cssText = 'margin:8px 2px 10px;color:#FFD98A'; grid.before(el); }
  el.hidden = false;
  el.textContent = `⚠️ ${l.join(', ')} : ${l.length > 1 ? 'codes inconnus, ignorés' : 'code inconnu, ignoré'}. France : le numéro seul (94). Allemagne : D + code (D94). Italie : I + sigle (IMI). Espagne : E + numéro (E08).`;
}
function majAideCombat(searchText){
  const grid = document.getElementById('combatGrid');
  if(!grid) return;
  if(!searchText) combatCodesInconnus(null);""")
