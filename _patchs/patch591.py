# patch591 : le pass de saison à deux récompenses par niveau (serveur : s4-10), pour le pass « Sommets d'hiver » de la saison 4.
# - chaque récompense se réclame par (niveau, payant) ; le niveau 0 du pass (★) se réclame dès l'achat
# - types nouveaux : collection (le skin et son dos), choix (une collection au choix : une liste + « Choisir »)
# - le bloc d'achat dit ce qui attend déjà le joueur ; titres de la saison 4
# - ?pass=test : le modérateur voit le pass de la saison 4 avant son ouverture
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', "    const { data, error } = await sb.rpc('pass_etat');\n    passEtat = error ? null : data;",
    "    const { data, error } = await sb.rpc('pass_etat', PASS_TEST ? { p_saison: 'saison-4' } : {});   // patch591\n    passEtat = error ? null : data;")
rep('app.js', "'pass-s3-legende': 'Légende de la saison 3', 'pass-s3-veteran': 'Vétéran de la saison 3' };",
    """'pass-s3-legende': 'Légende de la saison 3', 'pass-s3-veteran': 'Vétéran de la saison 3',
  'pass-s4-pionnier': 'Pionnier de la saison 4', 'pass-s4-eclaireur': 'Éclaireur des cimes', 'pass-s4-col': 'Gardien du col',   // patch591
  'pass-s4-neiges': 'Seigneur des neiges', 'pass-s4-sommets': 'Maître des sommets', 'pass-s4-recrue': 'Recrue des neiges',
  'pass-s4-montagnard': 'Montagnard', 'pass-s4-veteran': 'Vétéran de la saison 4' };""")
rep('app.js', "lingots: 'Lingots', atelier: 'Finition de l’atelier, sur toutes tes cartes Terra' };   // patch480",
    "lingots: 'Lingots', atelier: 'Effet de l’atelier, sur toutes tes cartes Terra', collection: 'Le skin et son dos', choix: 'Le skin et son dos, parmi les collections en vente' };   // patch480, patch591")
# les visuels
rep('app.js', """  if(t === 'atelier') return `<span class="psx-or" aria-hidden="true"><i></i><b>Or</b></span>`;   // patch480 : la finition Or""",
    """  if(t === 'atelier') return `<span class="psx-or${r.valeur === 'atelier-or' ? '' : ' autre'}" aria-hidden="true"><i></i><b>${echapperTexte(String(r.nom || 'Or').replace(/^(Finition|Halo|Bordure)\\s+/, '').replace(/[«»]/g, '').trim())}</b></span>`;   // patch480, patch591
  if(t === 'collection'){   // patch591 : le skin (et son dos avec) ; pas encore dessiné : une silhouette
    const sk = skinCle((Array.isArray(r.contenu) ? r.contenu : []).find(x => /skin-/.test(x)) || '');
    return sk && SKIN_GLSL[sk] ? skinVignetteHtml(sk) : '<span class="psx-bientot" aria-hidden="true">✦</span>';
  }
  if(t === 'choix') return r.choix && r.choix !== 'tp' && SKIN_GLSL[skinCle('skin-' + String(r.choix).replace(/^pack-/, ''))]
    ? skinVignetteHtml(skinCle('skin-' + String(r.choix).replace(/^pack-/, ''))) : '<span class="psx-bientot choix" aria-hidden="true">★</span>';""")
# les boutons
rep('app.js', """const psxBouton = (r, cls) => r.type === 'paquet'
  ? `<button type="button" class="${cls}" data-ps-paquet="${r.niveau}">Ouvrir</button>`
  : `<button type="button" class="${cls}" data-ps-reclamer="${r.niveau}">Réclamer</button>`;
const psxDep = (r) => r.type === 'paquet' && r.valeur === 'paquet-departement' ? psxDepSelect() : '';""",
    """const psxBouton = (r, cls) => r.type === 'paquet'
  ? `<button type="button" class="${cls}" data-ps-paquet="${r.niveau}">Ouvrir</button>`
  : `<button type="button" class="${cls}" data-ps-reclamer="${r.niveau}" data-ps-pay="${r.payant ? 1 : 0}"${r.type === 'choix' ? ' data-ps-choix="1"' : ''}>${r.type === 'choix' ? 'Choisir' : 'Réclamer'}</button>`;   // patch591
// patch591 : la liste des collections à choisir (celles en vente que le joueur n'a pas)
function psxChoixSelect(){
  const L = (passEtat && Array.isArray(passEtat.choix_possibles)) ? passEtat.choix_possibles : [];
  if(!L.length) return '<select class="psx-dep psx-choix" aria-label="Collection"><option value="tp">Tu les as toutes : 300 TerraPoints</option></select>';
  return `<select class="psx-dep psx-choix" aria-label="Collection"><option value="">Choisis ta collection</option>${L.map(a => `<option value="${echapperTexte(a.id)}">${echapperTexte(String(a.nom || '').replace(/^Collection\\s+/, ''))}</option>`).join('')}</select>`;
}
const psxDep = (r) => r.type === 'paquet' && r.valeur === 'paquet-departement' ? psxDepSelect() : r.type === 'choix' ? psxChoixSelect() : '';""")
rep('app.js', "const psxNom = (r) => r.type === 'titre' ? String(r.nom || '').replace(/^Titre\\s*/, '').replace(/[«»]/g, '').trim() : r.nom;",
    """const psxNom = (r) => r.type === 'titre' ? String(r.nom || '').replace(/^Titre\\s*/, '').replace(/[«»]/g, '').trim()
  : r.type === 'choix' && r.choix ? (r.choix === 'tp' ? '300 TerraPoints' : 'Collection ' + String(r.choix).replace(/^pack-/, '').replace(/^./, c => c.toUpperCase())) : r.nom;   // patch591""")
# le bloc d'achat
rep('app.js', "  const mots = { dos: ['dos', 'dos'], habillage: ['habillage de paquet', 'habillages de paquet'], skin: ['skin', 'skins'], titre: ['titre', 'titres'] };",
    "  const mots = { collection: ['collection exclusive (skin + dos)', 'collections exclusives (skin + dos)'], choix: ['collection au choix', 'collections au choix'], dos: ['dos', 'dos'], habillage: ['habillage de paquet', 'habillages de paquet'], skin: ['skin', 'skins'], atelier: ['effet de carte', 'effets de carte'], titre: ['titre', 'titres'] };   // patch591")
rep('app.js', """      ? `<div class="psx-achat"><div><b>Pass complet</b><p>${contenu}.${atteintesPass ? ` Tu reçois tout de suite ${atteintesPass > 1 ? `les ${atteintesPass} déjà atteintes` : 'celle déjà atteinte'}.` : ''} Achat unique, gardé à vie.</p></div>""",
    """      ? `<div class="psx-achat${atteintesPass > 1 ? ' attend' : ''}"><div><b>${atteintesPass > 1 ? `${atteintesPass} récompenses du pass t’attendent déjà` : 'Pass complet'}</b><p>${contenu}.${atteintesPass ? ` Tu reçois tout de suite ${atteintesPass > 1 ? `les ${atteintesPass} déjà atteintes` : 'la première'}.` : ''} Uniquement de l’apparence, aucun tirage au sort. Achat unique, gardé à vie.</p></div>""")
rep('app.js', """        <span class="psx-n">${r.niveau}</span>
        <div class="psx-carte"><div class="psx-vis t-${r.type}">${psxVisuel(r)}</div>""",
    """        <span class="psx-n">${r.niveau || '★'}</span>
        <div class="psx-carte"><div class="psx-vis t-${r.type}">${psxVisuel(r)}</div>""")
rep('app.js', """    return `<li class="psx-l${r.niveau <= e.niveau ? ' atteint' : ''}${r.niveau === e.niveau + 1 ? ' courant' : ''}${r.payant ? ' pass' : ''}${st === 'recu' ? ' recu' : ''}">""",
    """    return `<li class="psx-l${r.niveau <= e.niveau ? ' atteint' : ''}${r.niveau === e.niveau + 1 ? ' courant' : ''}${r.payant ? ' pass' : ''}${st === 'recu' ? ' recu' : ''}${doubles && r.payant && r.niveau ? ' suite' : ''}">""")
rep('app.js', """  const lignes = recs.map(r => {
    const st = psEtatRecompense(r, e), verrou = r.payant && !e.possede;""", """  const doubles = recs.some(r => r.payant && recs.some(x => !x.payant && x.niveau === r.niveau));   // patch591 : deux récompenses par niveau
  const lignes = recs.map(r => {
    const st = psEtatRecompense(r, e), verrou = r.payant && !e.possede;""")
rep('app.js', """          <div class="psx-txt"><b>${echapperTexte(psxNom(r))}</b><span>${PSX_TYPE[r.type] || ''}</span>${st === 'pret' ? psxDep(r) : ''}</div>""",
    """          <div class="psx-txt"><b>${echapperTexte(psxNom(r))}</b><span>${PSX_TYPE[r.type] || ''}${doubles ? (r.payant ? ' · pass' : ' · pour tous') : ''}</span>${st === 'pret' ? psxDep(r) : ''}</div>""")
rep('app.js', """: '<span>Impairs : pour tous · pairs : pass</span>'}</div>
      <ol class="psx-piste">""", """: `<span>${doubles ? 'À chaque niveau : une pour tous, une avec le pass' : 'Impairs : pour tous · pairs : pass'}</span>`}</div>
      <ol class="psx-piste">""")
rep('app.js', "e.apercu ? 'Le pass ouvrira avec la saison 3. Les joueurs ne le voient pas encore.'",
    "e.apercu ? `Le pass ouvrira avec la ${nomSaison(e.saison).toLowerCase()}. Les joueurs ne le voient pas encore.`")
# réclamer : (niveau, payant, choix)
rep('app.js', """async function passReclamer(niveau, bouton){
  if(bouton) bouton.disabled = true;
  const { data, error } = await sb.rpc('pass_reclamer', { p_niveau: niveau == null ? null : Number(niveau) });""",
    """async function passReclamer(niveau, bouton, payant, choix){
  if(bouton) bouton.disabled = true;
  const args = { p_niveau: niveau == null ? null : Number(niveau) };   // patch591
  if(niveau != null && payant != null) args.p_payant = !!payant;
  if(choix) args.p_choix = choix;
  const { data, error } = await sb.rpc('pass_reclamer', args);""")
rep('app.js', "  const r = niveau != null && avant ? avant.recompenses.find(x => x.niveau === Number(niveau)) : null;\n  notifier({ type: 'succes'",
    "  const r = niveau != null && avant ? avant.recompenses.find(x => x.niveau === Number(niveau) && (payant == null || !!x.payant === !!payant)) : null;\n  notifier({ type: 'succes'")
rep('app.js', "r.type === 'dos' || r.type === 'habillage' || r.type === 'skin' ? ' : dans Profil › Personnaliser.'",
    "r.type === 'dos' || r.type === 'habillage' || r.type === 'skin' || r.type === 'collection' || r.type === 'choix' ? ' : dans Profil › Personnaliser.'")
rep('app.js', "` Réserve de lingots pleine : ${Number(data.tp_repli)} TP à la place.`", "` Déjà à toi, ou réserve de lingots pleine : ${Number(data.tp_repli)} TP à la place.`")
rep('app.js', "  if(r){ passReclamer(r.dataset.psReclamer, r); return; }",
    """  if(r){   // patch591
    let choix = null;
    if(r.dataset.psChoix){
      const boite = r.closest('.psx-une, .psx-l, .ps-niv'), sel = boite ? boite.querySelector('select.psx-choix') : null;
      choix = sel ? sel.value : '';
      if(!choix){ notifier({ type: 'erreur', titre: 'Choisis d’abord ta collection' }); if(sel) sel.focus(); return; }
    }
    passReclamer(r.dataset.psReclamer, r, r.dataset.psPay == null ? null : r.dataset.psPay === '1', choix); return;
  }""")
rep('app.js', "  const e = passEtat, r = e && e.recompenses ? e.recompenses.find(x => x.niveau === Number(niveau)) : null;\n  if(!r) return;\n  if(paquetEnCours)",
    "  const e = passEtat, r = e && e.recompenses ? e.recompenses.find(x => x.niveau === Number(niveau) && x.type === 'paquet') : null;   // patch591\n  if(!r) return;\n  if(paquetEnCours)")
rep('style.css', ".psx-or i{ position:absolute; inset:0;", """/* patch591 : le pass à deux récompenses par niveau */
.psx-or.autre{ background:linear-gradient(160deg, #2A3A58, #16233C); border:1px solid rgba(169,188,212,.35); }
.psx-or.autre b{ color:#E8F0FA; text-shadow:none; font-size:11px; bottom:8px; padding:0 2px; }
.psx-bientot{ display:grid; place-items:center; width:46px; height:66px; margin:auto; border-radius:6px; font-size:22px; color:#F0B429;
  background:linear-gradient(160deg, #2B2410, #1A1608); border:1px dashed rgba(240,180,41,.6); }
.psx-l.suite .psx-n{ visibility:hidden; }
.psx-l.suite{ margin-top:-4px; }
.psx-achat.attend{ border-color:#F0B429; }
.psx-or i{ position:absolute; inset:0;""")
rep('app.js', "  const directs = prets.filter(r => r.type !== 'paquet').length;   // « Tout réclamer » laisse les paquets : ils s'ouvrent",
    "  const directs = prets.filter(r => r.type !== 'paquet' && r.type !== 'choix').length;   // « Tout réclamer » laisse les paquets (ils s'ouvrent) et les collections au choix")
