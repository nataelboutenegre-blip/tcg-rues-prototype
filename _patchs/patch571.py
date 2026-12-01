# patch571 : 5 paquets de boutique par jour (s3-99, demande d'ASMFCB) ;
# Succès : toucher un département déplie les communes jamais découvertes (idée de D.C.A)
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
# --- 5 paquets ---
rep('app.js', "[/deja achete 3 paquets en boutique/i, 'Tu as déjà acheté 3 paquets en boutique aujourd\\'hui. Reviens demain.'],",
    "[/deja achete (\\d+) paquets en boutique/i, (x) => `Tu as déjà acheté ${x[1]} paquets en boutique aujourd'hui. Reviens demain.`],   // patch571")
rep('app.js', "Elles ne comptent pas dans les 3 paquets de boutique par jour.", "Elles ne comptent pas dans les 5 paquets de boutique par jour.", 2)
rep('index.html', "3 paquets de boutique par jour au maximum.", "5 paquets de boutique par jour au maximum.")
rep('index.html', "3 paquets de Boutique par jour au plus ;", "5 paquets de Boutique par jour au plus ;")
# --- Succès : les communes qui manquent ---
rep('app.js', """let succesListe = [];
let succesTout = false;""", """let succesListe = [];
let succesTout = false;
let scOuvert = null; const scManq = new Map();   // patch571""")
rep('app.js', """  return `
    <div class="obj ${fini && !d.reclame ? 'pret' : ''} ${d.reclame ? 'fait' : ''}">
      <div class="obj-texte">
        <b>${echapperTexte(nom)} <span class="sc-num">(${echapperTexte(d.departement)})</span></b>
        <span class="obj-barre"><i style="width:${pct}%"></i></span>
      </div>""", """  const reste = total - possedees, ouvert = scOuvert === d.departement;   // patch571
  return `
    <div class="obj ${fini && !d.reclame ? 'pret' : ''} ${d.reclame ? 'fait' : ''}${reste > 0 ? ' sc-ouvrable' : ''}"${reste > 0 ? ` data-sc-dep="${echapperTexte(d.departement)}" role="button" tabindex="0" aria-expanded="${ouvert}"` : ''}>
      <div class="obj-texte">
        <b>${echapperTexte(nom)} <span class="sc-num">(${echapperTexte(d.departement)})</span></b>
        <span class="obj-barre"><i style="width:${pct}%"></i></span>
        ${reste > 0 && !ouvert ? `<span class="sc-voir">▼ voir ${reste > 1 ? `les ${reste.toLocaleString('fr-FR')} qui manquent` : 'celle qui manque'}</span>` : ''}
      </div>""")
rep('app.js', """        <span class="obj-gain gain-points">${Number(d.recompense).toLocaleString('fr-FR')} TP</span>
        ${etat}
      </div>
    </div>`;""", """        <span class="obj-gain gain-points">${Number(d.recompense).toLocaleString('fr-FR')} TP</span>
        ${etat}
      </div>
      ${ouvert ? scManqHtml(d.departement, reste) : ''}
    </div>`;""")
rep('app.js', """// le solde s'affiche a trois endroits : on les remet a jour ensemble
async function rafraichirSoldes(){""", """// patch571 : les communes jamais découvertes d'un département (idée de D.C.A)
function scManqHtml(dep, reste){
  const l = scManq.get(dep);
  if(!l) return '<div class="sc-manq"><span class="sc-manq-t">Chargement…</span></div>';
  if(l.erreur) return `<div class="sc-manq"><span class="sc-manq-t">${echapperTexte(l.erreur)}</span></div>`;
  const nomT = (t) => (TIERS.find(x => x.id === t) || {}).label || '';
  return `<div class="sc-manq"><span class="sc-manq-t">Il te manque ${reste > 1 ? `${reste.toLocaleString('fr-FR')} communes` : '1 commune'}${l.length < reste ? ` (les ${l.length} premières)` : ''} :</span>
    <div class="sc-manq-l">${l.map(c => `<button type="button" class="sc-manq-c" data-voir-carte="${echapperTexte(String(c.code))}">${echapperTexte(c.nom)} <i class="${echapperTexte(c.tier || '')}">· ${nomT(c.tier).toLowerCase()}</i></button>`).join('')}</div>
    <span class="sc-manq-p">Touche une commune pour la voir sur la carte · <button type="button" class="sc-replier" data-sc-replier>▲ replier</button></span></div>`;
}
async function scBasculer(dep){
  scOuvert = scOuvert === dep ? null : dep;
  renderSucces();
  if(!scOuvert || scManq.has(dep)) return;
  const { data, error } = await sb.rpc('succes_manquantes', { p_dep: dep });
  scManq.set(dep, error ? { erreur: messageLisible(error.message) } : (data || []));
  if(scOuvert === dep) renderSucces();
}

// le solde s'affiche a trois endroits : on les remet a jour ensemble
async function rafraichirSoldes(){""")
rep('app.js', """  const btn = e.target.closest('[data-departement]');
  if(!btn) return;
  btn.disabled = true;
  try{
    const { data, error } = await sb.rpc('reclamer_departement',""", """  if(e.target.closest('[data-sc-replier]')){ scBasculer(scOuvert); return; }   // patch571
  if(e.target.closest('[data-voir-carte]')) return;
  const ouv = !e.target.closest('[data-departement]') && e.target.closest('[data-sc-dep]');
  if(ouv){ scBasculer(ouv.dataset.scDep); return; }
  const btn = e.target.closest('[data-departement]');
  if(!btn) return;
  btn.disabled = true;
  try{
    const { data, error } = await sb.rpc('reclamer_departement',""")
rep('app.js', """    await loadSucces();
    await rafraichirSoldes();
  } catch(err){
    notifier({ type: 'erreur', titre: 'Impossible de récupérer',""", """    await loadSucces();
    await rafraichirSoldes();
  } catch(err){
    notifier({ type: 'erreur', titre: 'Impossible de récupérer',""")
rep('style.css', """  #scPlus{ margin-top:10px; }""", """  #scPlus{ margin-top:10px; }
  /* patch571 : les communes qui manquent */
  .sc-liste .obj.sc-ouvrable{ cursor:pointer; flex-wrap:wrap; }
  .sc-voir{ font-size:.74rem; color: var(--brume); }
  .sc-manq{ flex-basis:100%; width:100%; display:flex; flex-direction:column; gap:6px; padding-top:4px; cursor:default; }
  .sc-manq-t{ font-size:.8rem; color:#C9D3E3; }
  .sc-manq-l{ display:flex; flex-wrap:wrap; gap:6px; }
  .sc-manq-c{ font:inherit; font-size:.78rem; color:#fff; background:none; border:1px solid rgba(169,188,212,.35); border-radius:8px; padding:4px 9px; cursor:pointer; }
  .sc-manq-c:hover{ border-color: rgba(240,180,41,.7); }
  .sc-manq-c i{ font-style:normal; color: var(--brume); }
  .sc-manq-p{ font-size:.72rem; color: var(--brume); }
  .sc-replier{ font:inherit; color:inherit; background:none; border:0; padding:0; text-decoration:underline; cursor:pointer; }""")
