# patch566 : filtrer les cibles d'attaque par pays (idée d'Arkhannou, 30/11)
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', """  if(combatFilterTier !== 'tous'){
    const ch = combatTiersChoisis();   // patch361
    cibles = cibles.filter(c => ch.has(c.communes.tier));
  }""", """  if(combatFilterTier !== 'tous'){
    const ch = combatTiersChoisis();   // patch361
    cibles = cibles.filter(c => ch.has(c.communes.tier));
  }
  cbpRendre();   // patch566 : le pays
  if(CBP.choix !== 'tous') cibles = cibles.filter(c => paysDuDep(c.communes.departement) === CBP.choix);""")

p = os.path.join(R, 'app.js'); t = open(p, encoding='utf-8').read()
if 'function cbpRendre' not in t:
    t += r"""

// ---------- patch566 : filtrer les cibles d'attaque par pays (idée d'Arkhannou) ----------
function paysDuDep(d){
  d = String(d || '').toUpperCase();
  return estCanton(d) ? 'CH' : estProvinceBe(d) ? 'BE' : estCantonLu(d) ? 'LU' : (estProvinceEs(d) || d === 'AND') ? 'ES' : 'FR';
}
const CBP = { choix: (() => { try{ return localStorage.getItem('tf-combat-pays') || 'tous'; }catch(e){ return 'tous'; } })() };
function cbpPays(){
  return [['FR', '🇫🇷', 'France'], ['BE', '🇧🇪', 'Belgique'], ['LU', '🇱🇺', 'Luxembourg'], ['CH', '🇨🇭', 'Suisse'], ['ES', '🇪🇸', 'Espagne']]
    .filter(([c]) => c === 'FR' || (c === 'BE' && BELGIQUE) || (c === 'LU' && LUXEMBOURG) || (c === 'CH' && SUISSE) || (c === 'ES' && ESPAGNE));
}
function cbpRendre(){
  const apres = document.getElementById('combatFilters');
  if(!apres) return;
  const pays = cbpPays();
  let z = document.getElementById('combatPays');
  if(pays.length < 2){ if(z) z.remove(); CBP.choix = 'tous'; return; }
  if(!pays.some(([c]) => c === CBP.choix)) CBP.choix = 'tous';
  if(!z){ z = document.createElement('div'); z.id = 'combatPays'; z.className = 'bourse-filters cbp'; z.setAttribute('aria-label', 'Pays'); apres.insertAdjacentElement('afterend', z); }
  if(z.dataset.etat === CBP.choix) return;
  z.dataset.etat = CBP.choix;
  // 30/11 : les drapeaux seuls, pour tenir sur une rangée ; le nom dans l'info-bulle et pour les lecteurs d'écran
  z.innerHTML = `<button class="filter-pill${CBP.choix === 'tous' ? ' active' : ''}" data-cbp="tous" aria-pressed="${CBP.choix === 'tous'}" title="Tous les pays">Tous</button>`
    + pays.map(([c, dr, nom]) => `<button class="filter-pill cbp-dr${CBP.choix === c ? ' active' : ''}" data-cbp="${c}" aria-pressed="${CBP.choix === c}" aria-label="${nom}" title="${nom}">${dr}</button>`).join('');
}
document.addEventListener('click', (ev) => {
  const b = ev.target.closest('[data-cbp]');
  if(!b) return;
  CBP.choix = b.dataset.cbp;
  try{ localStorage.setItem('tf-combat-pays', CBP.choix); }catch(e){}
  renderCombatGrid();
});
"""
    open(p, 'w', encoding='utf-8').write(t); print('app.js : ok (ajout)')
