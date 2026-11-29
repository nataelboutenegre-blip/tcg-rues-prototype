# patch563 : paquet de département de tous les pays ouverts (s3-95), rangés par pays
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', """          deps.filter(d => !estEtrangerDep(d)).map(optDep).join('')}</select>` : '';   // patch463 : pas de canton ni de province (le serveur les refuse)""",
"""          depsPaquetOptions(optDep)}</select>` : '';   // patch563 : tous les pays ouverts (s3-95)""")
rep('app.js', """  const deps = Object.keys(DEPT_NAMES).filter(d => !estEtrangerDep(d)).sort((x, y) => x.localeCompare(y, 'fr', { numeric: true }));
  return `<select class="psx-dep" aria-label="Département"><option value="">Choisis un département</option>${deps.map(d => `<option value="${d}">${d} · ${echapperTexte(DEPT_NAMES[d])}</option>`).join('')}</select>`;""",
"""  return `<select class="psx-dep" aria-label="Département"><option value="">Choisis un département</option>${depsPaquetOptions(d => `<option value="${d}">${d} · ${echapperTexte(DEPT_NAMES[d])}</option>`)}</select>`;   // patch563""")
rep('app.js', """  const deps = Object.keys(DEPT_NAMES).sort((a, b) => a.localeCompare(b, 'fr', { numeric: true }));
  zone.innerHTML = `<div class="trl-dep"><p class="tpr-t">🎯 Choisis ton département</p>
    <label class="trl-dep-l"><span>Le paquet donnera 5 communes de ce département.</span>
    <select id="trlDep">${deps.map(d => `<option value="${d}">${d} · ${echapperTexte(DEPT_NAMES[d])}</option>`).join('')}</select></label>""",
"""  zone.innerHTML = `<div class="trl-dep"><p class="tpr-t">🎯 Choisis ton département</p>
    <label class="trl-dep-l"><span>Le paquet donnera 5 communes de ce département, en France ou chez nos voisins.</span>
    <select id="trlDep">${depsPaquetOptions(d => `<option value="${d}">${d} · ${echapperTexte(DEPT_NAMES[d])}</option>`)}</select></label>""")

p = os.path.join(R, 'app.js'); t = open(p, encoding='utf-8').read()
if 'function depsPaquetOptions' not in t:
    t += r"""

// ---------- patch563 : le paquet de département pour tous les pays ouverts (s3-95) ----------
// 5 communes au moins (Glaris, Bâle-Ville et Vianden n'en ont que 3) ; l'Espagne et l'Andorre le jour de leur ouverture
function depsPaquet(){
  return Object.keys(DEPT_NAMES).filter(d => (COMMUNES_PAR_DEPT[d] || 0) >= 5
    && ((!estProvinceEs(d) && d !== 'AND') || ESPAGNE_OUVERTE));
}
function depPaysNom(d){
  return estCanton(d) ? 'Suisse' : estProvinceBe(d) ? 'Belgique' : estCantonLu(d) ? 'Luxembourg'
    : (estProvinceEs(d) || d === 'AND') ? 'Espagne et Andorre' : 'France';
}
function depsPaquetOptions(opt){
  const ordre = ['France', 'Belgique', 'Luxembourg', 'Suisse', 'Espagne et Andorre'], groupes = {};
  for(const d of depsPaquet()) (groupes[depPaysNom(d)] = groupes[depPaysNom(d)] || []).push(d);
  return ordre.filter(p => groupes[p]).map(p => {
    const ds = groupes[p].sort((x, y) => p === 'France' ? x.localeCompare(y, 'fr', { numeric: true }) : String(DEPT_NAMES[x]).localeCompare(String(DEPT_NAMES[y]), 'fr'));
    return `<optgroup label="${p}">${ds.map(opt).join('')}</optgroup>`;
  }).join('');
}
"""
    open(p, 'w', encoding='utf-8').write(t); print('app.js : ok (ajout)')
