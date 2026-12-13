# patch603 : les offensives, côté jeu (règles : claude/idee-fronts.md, serveur : _sql/s4-15-offensives.sql).
# CACHÉ : rien n'apparaît tant que OFFENSIVES_OUVERTES est faux, sauf avec ?offensive=test (mémorisé ; ?offensive=non l'enlève).
# Le serveur refuse de toute façon tant que le joueur n'est pas dans « testeurs » ou que « actif » vaut 0.
#  - fiche du siège : « Ouvrir une offensive ici » → sélection par liste (les voisines du même joueur), mises montrées, coût
#  - QG › Mon front : carte « Ton offensive » (jauge à double sens, cibles, mises, vague, dissoudre)
#  - QG › Défendre : carte « Offensive contre toi » (renforcer, ce qu'on peut lui prendre, garnison sur la suivante)
#  - carte à plat : les numéros des cibles, un losange bleu sur mes communes mises en jeu (rouge si attaquée)
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

# 1. les lectures suivent celles des sièges
rep('app.js', """  renderMesSieges();
  if(typeof mfoRendre === 'function') mfoRendre();
}
function renderMesSieges(){""", """  renderMesSieges();
  if(typeof mfoRendre === 'function') mfoRendre();
  if(typeof offChargerMienne === 'function') offChargerMienne();   // patch603
}
function renderMesSieges(){""")
rep('app.js', """  renderMenacesSiege();
  if(typeof sgaCharger === 'function') sgaCharger();   // patch458""", """  renderMenacesSiege();
  if(typeof offChargerContre === 'function') offChargerContre();   // patch603
  if(typeof sgaCharger === 'function') sgaCharger();   // patch458""")

# 2. Mon front : la carte de mon offensive tout en haut
rep('app.js', """  z.innerHTML = blocDanger + (typeof sgaMfo === 'function' ? sgaMfo() : '')""",
    """  z.innerHTML = (typeof offMfoHtml === 'function' ? offMfoHtml() : '') /* patch603 */ + blocDanger + (typeof sgaMfo === 'function' ? sgaMfo() : '')""")

# 3. la fiche du siège : l'entrée
rep('app.js', """  b.innerHTML = tete + chiffres + jauge + retour + sgNuitHtml() + lignes + avert + autres + choix + bouton + places +""",
    """  b.innerHTML = tete + chiffres + jauge + retour + sgNuitHtml() + lignes + avert + autres + choix + bouton + (typeof offEntreeHtml === 'function' ? offEntreeHtml(a, s, proprio) : '') /* patch603 */ + places +""")
rep('app.js', """  if(act === 'fermer'){ sgFermer(); return; }
  if(act === 'calc'){""", """  if(act === 'fermer'){ sgFermer(); return; }
  if(act === 'offensive'){ const c = SG.code; sgFermer(); offOuvrir(c); return; }   // patch603
  if(act === 'calc'){""")

# 4. la carte à plat
rep('app.js', """  if(typeof s3DessinerOrdres === 'function') s3DessinerOrdres(ctx, liste);   // patch456 : les cibles du clan""",
    """  if(typeof offDessinerCanvas === 'function') offDessinerCanvas(ctx, liste);   // patch603 : mon offensive
  if(typeof s3DessinerOrdres === 'function') s3DessinerOrdres(ctx, liste);   // patch456 : les cibles du clan""")

# 5. le bloc
rep('app.js', """// ---------- patch406 : le siège sur la fiche de la carte, la vague animée, « Comment c'est calculé » ----------""", r"""// ---------- patch603 : les offensives ----------
// Une file de 2 à 5 communes d'un même joueur, attaquées l'une après l'autre ; en face, autant de mes communes mises en jeu.
// La jauge va dans les deux sens : à droite ce que je prends, à gauche ce qu'on me prend.
var OFFENSIVES_OUVERTES = false;   // l'ouverture à tous (le serveur : config_jeu › offensives › actif)
var OFF_TEST = false;
try{ const q = new URLSearchParams(location.search).get('offensive'); if(q === 'test') localStorage.setItem('tf-offensive', '1'); if(q === 'non') localStorage.removeItem('tf-offensive'); OFF_TEST = localStorage.getItem('tf-offensive') === '1'; }catch(e){}
var OFF = { mienne: null, contre: [], sel: null, envoi: false, inv: null, invN: -1 };
function offActif(){ return typeof SIEGE !== 'undefined' && !!SIEGE && (OFFENSIVES_OUVERTES || OFF_TEST); }
async function offChargerMienne(){
  if(!offActif()) return;
  const { data, error } = await sb.rpc('mon_offensive');
  if(error) return;
  OFF.mienne = data && data.id && !data.fini_le ? data : null;
  offApresLecture();
}
async function offChargerContre(){
  if(!offActif()) return;
  const { data, error } = await sb.rpc('offensives_contre_moi');
  if(error) return;
  OFF.contre = Array.isArray(data) ? data : [];
  offApresLecture();
}
function offApresLecture(){
  if(typeof canvasActif === 'function' && canvasActif()) demanderDessin();
  if(typeof mfoRendre === 'function') mfoRendre();
  offRendreContre();
}
function offPct(s){ const r = s ? Number(s.resistance) || 0 : 0; return r > 0 ? Math.max(0, Math.min(100, 100 * (Number(s.degats) || 0) / r)) : 0; }
function offJauge2(g, d, tg, td){
  return `<div class="off-j2"><i class="off-j2g" style="width:${(g / 2).toFixed(1)}%"></i><i class="off-j2d" style="width:${(d / 2).toFixed(1)}%"></i><i class="off-j2m"></i></div>
    <div class="off-j2t"><span${g > 0 ? ' class="g"' : ''}>◀ ${tg}</span><span${d > 0 ? ' class="d"' : ''}>${td} ▶</span></div>`;
}
function offNom(o, code){ const c = (o.cibles || []).concat(o.mises || []).find(x => String(x.code) === String(code)); return echapperTexte((c && c.nom) || code || ''); }
function offSiegeTxt(o, s){ return `${offNom(o, s.commune)} ${sgNb(s.degats)} / ${sgNb(s.resistance)}`; }
function offEtape(n, nom, etat, cl){ return `<div class="off-e ${cl}"><i>${n}</i><span>${nom}</span><small>${etat}</small></div>`; }
function offVagues(attr, extra){ return `<div class="off-v">${[5, 10, 20].map(x => `<button type="button" ${attr}="${x}"${extra || ''}>${x} ⚡</button>`).join('')}</div>`; }
// QG › Mon front : mon offensive
function offMfoHtml(){
  const o = OFF.mienne;
  if(!offActif() || !o) return '';
  const n = (o.cibles || []).length, t = o.tete, k = o.contre, adv = echapperTexte(o.defenseur_pseudo || 'ton adversaire');
  const etapes = (o.cibles || []).map((c, i) => c.etat === 'prise' ? offEtape('✓', echapperTexte(c.nom), 'prise', 'ok')
    : c.etat === 'en_cours' ? offEtape(i + 1, echapperTexte(c.nom), k ? 'en pause' : t && sgAssautMin(t) ? `assaut final · ${sgAssautMin(t)} min` : `${Math.round(offPct(t))} %`, 'cours')
    : c.etat === 'a_venir' ? offEtape(i + 1, echapperTexte(c.nom), 'ensuite', 'apres') : offEtape('–', echapperTexte(c.nom), 'sautée', 'saut')).join('');
  const mises = (o.mises || []).map(m => `<span class="${m.etat === 'attaquee' ? 'att' : m.etat === 'perdue' ? 'perdue' : m.etat === 'sortie' ? 'sortie' : ''}">${echapperTexte(m.nom)}${m.etat === 'perdue' ? ' · perdue' : m.etat === 'attaquee' ? ' · attaquée' : ''}</span>`).join('');
  const att = t ? Number(t.attente) || 0 : 0;
  const voir = k ? k.commune : t ? t.commune : ((o.cibles || [])[Math.max(0, (o.rang || 1) - 1)] || {}).code;
  return `<div class="mfo-t off-carte${k ? ' off-rouge' : ''}">
    <div class="off-h"><b>${k ? '💥 Contre-offensive' : '⚔️ Ton offensive'}</b><span>${o.prises || 0} / ${n}${Number(o.elan_pct) > 0 ? ` · élan +${o.elan_pct} %` : ''}</span></div>
    ${k ? `<p class="off-p"><b>${adv}</b> a vidé ta jauge et pousse sur <b>${offNom(o, k.commune)}</b>.</p>` : ''}
    ${offJauge2(offPct(k), offPct(t), k ? offSiegeTxt(o, k) : 'il te prend', t && !k ? offSiegeTxt(o, t) : 'tu lui prends')}
    ${k ? '' : `<p class="off-p">contre <b>${adv}</b>${att > 0 ? ` · ${att} ⚡ en attente` : ''}</p>`}
    ${etapes}
    <div class="off-st off-bleu">Tu as mis en jeu</div><div class="off-puces bleu">${mises}</div>
    <div class="off-st">${k ? 'Repousser (ce qui dépasse repart à l\'attaque)' : 'Envoyer une vague'}</div>${offVagues('data-off-vague')}
    <div class="off-b"><button type="button" data-voir-carte="${echapperTexte(String(voir || ''))}">Voir sur la carte</button><button type="button" data-off-dissoudre="1"${k ? ' disabled' : ''}>${k ? 'Dissoudre : pas tant qu\'il pousse' : 'Dissoudre'}</button></div>
  </div>`;
}
// QG › Défendre : les offensives contre moi
function offContreHtml(o){
  const n = (o.cibles || []).length, t = o.tete, k = o.contre, adv = echapperTexte(o.attaquant_pseudo || 'un joueur');
  const quand = o.cree_le ? new Date(o.cree_le).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' }).replace(':', ' h ') : '';
  const etapes = (o.cibles || []).map((c, i) => c.etat === 'prise' ? offEtape('✗', echapperTexte(c.nom), 'perdue', 'perdu')
    : c.etat === 'en_cours' ? offEtape(i + 1, echapperTexte(c.nom), t && sgAssautMin(t) ? `🚨 tombe dans ${sgAssautMin(t)} min` : t ? `jauge à ${Math.round(offPct(t))} %` : 'en pause', 'cours')
    : c.etat === 'a_venir' ? offEtape(i + 1, echapperTexte(c.nom), 'ensuite', 'apres') : offEtape('–', echapperTexte(c.nom), 'hors jeu', 'saut')).join('');
  const gains = (o.mises || []).map(m => `<span class="${m.etat === 'perdue' ? 'gagnee' : m.etat === 'attaquee' ? 'cours' : m.etat === 'sortie' ? 'sortie' : ''}">${echapperTexte(m.nom)}${m.etat === 'perdue' ? ' · à toi ✓' : m.etat === 'attaquee' ? ' · tu pousses' : ''}</span>`).join('');
  const suiv = (o.cibles || []).find(c => c.etat === 'a_venir');
  const action = t ? `<div class="off-st">${offPct(t) > 0 ? `Renforcer ${offNom(o, t.commune)}` : `Sa jauge est vide : pousser sur ${k ? offNom(o, k.commune) : 'ses communes'}`}</div>${offVagues('data-sg-renf', ` class="sg-renf" data-code="${echapperTexte(String(t.commune))}" data-att="${echapperTexte(String(o.attaquant))}"`)}`
    : k ? `<button type="button" class="off-go" data-sg-ouvrir="${echapperTexte(String(k.commune))}">Continuer sur ${offNom(o, k.commune)}</button>` : '';
  return `<div class="off-carte off-rouge">
    <div class="off-h"><b>🛡️ Offensive contre toi</b><span>${o.prises || 0} / ${n}${Number(o.elan_contre_pct) > 0 ? ` · ton élan +${o.elan_contre_pct} %` : ''}</span></div>
    <p class="off-p"><b>${adv}</b>${quand ? ` · lancée à ${quand}` : ''}</p>
    ${offJauge2(offPct(t), offPct(k), t ? offSiegeTxt(o, t) : 'il te prend', k ? offSiegeTxt(o, k) : 'tu lui prends')}
    ${etapes}
    <div class="off-st off-or">Si tu vides sa jauge, tu peux lui prendre</div><div class="off-puces or">${gains}</div>
    ${action}
    <div class="off-b">${t ? `<button type="button" data-voir-carte="${echapperTexte(String(t.commune))}">Voir sur la carte</button>` : ''}${suiv ? `<button type="button" data-sg-gn="${echapperTexte(String(suiv.code))}">Garnison sur ${echapperTexte(suiv.nom)} · 5 ⚡</button>` : ''}</div>
  </div>`;
}
function offRendreContre(){
  const bloc = document.getElementById('combatMenaces');
  if(!bloc) return;
  let el = document.getElementById('offContre');
  const l = offActif() ? (OFF.contre || []) : [];
  if(!l.length){ if(el){ el.hidden = true; el.innerHTML = ''; } return; }
  if(!el){ el = document.createElement('div'); el.id = 'offContre'; el.className = 'off-contre'; bloc.parentNode.insertBefore(el, bloc); }
  el.hidden = false;
  el.innerHTML = l.map(offContreHtml).join('');
}
// la fiche du siège : l'entrée
function offEntreeHtml(a, s, proprio){
  if(!offActif() || s || OFF.mienne || !a || a.tier === 'legendaire') return '';
  return `<button type="button" class="off-entree" data-sg="offensive">⚔️ Ouvrir une offensive ici</button>
    <p class="off-entree-n">2 à 5 communes de ${proprio} qui se touchent, l'une après l'autre. Tu mises autant de communes que tu en vises.</p>`;
}
// la sélection, par liste : les voisines du même joueur
function offVoisinesTopo(code){   // null : les contours de cette commune ne sont pas chargés
  const ci = TOPO.communes.get(String(code));
  if(ci === undefined) return null;
  if(!OFF.inv || OFF.invN !== TOPO.segsCommune.length){ OFF.inv = []; for(const [k, i] of TOPO.communes) OFF.inv[i] = k; OFF.invN = TOPO.segsCommune.length; }
  const s = new Set();
  for(const g of TOPO.segsCommune[ci]){
    let x = TOPO.c1[g] === ci ? TOPO.c2[g] : TOPO.c1[g];
    if(x < 0) x = TOPO.c3[g];
    if(x >= 0 && x !== ci) s.add(OFF.inv[x]);
  }
  return s;
}
function offKm(a, b){ const r = Math.PI / 180; return 6371 * Math.hypot((b.lon - a.lon) * r * Math.cos((Number(a.lat) + Number(b.lat)) * r / 2), (b.lat - a.lat) * r); }
function offCandidates(){
  const S = OFF.sel, prem = S && othersMap.get(S.codes[0]);
  if(!prem) return [];
  const pris = new Set(S.codes), vus = new Map();
  for(const c of S.codes){
    const o = othersMap.get(c);
    if(!o) continue;
    const t = offVoisinesTopo(c);
    if(t){ for(const k of t){ const v = othersMap.get(k); if(v && v.joueurId === prem.joueurId && !pris.has(k)) vus.set(k, v); } }
    else { for(const [k, v] of othersMap){ if(v.joueurId === prem.joueurId && !pris.has(k) && v.lat != null && offKm(o, v) <= 5) vus.set(k, v); } }   // sans contours : les très proches
  }
  return [...vus.values()].filter(v => !v.tier || v.tier.id !== 'legendaire').sort((x, y) => offKm(prem, x) - offKm(prem, y)).slice(0, 8);
}
function offVoileEl(){ return document.getElementById('offVoile'); }
function offOuvrir(code){
  let v = offVoileEl();
  if(!v){
    v = document.createElement('div');
    v.className = 'pc-voile sg-voile'; v.id = 'offVoile'; v.hidden = true;
    v.innerHTML = '<div class="pc-boite sg-boite off-boite" id="offBoite" role="dialog" aria-modal="true" aria-label="Ouvrir une offensive"></div>';
    v.addEventListener('click', offClic);
    document.body.appendChild(v);
  }
  OFF.sel = { codes: [String(code)], n: 10, est: null, err: '', envoi: false, jeton: 0 };
  offSelRendre();
  v.hidden = false;
  requestAnimationFrame(() => v.classList.add('ouvert'));
  if(energieEtat === null || energieEtat === undefined) majEnergie();
  offEstimer();
}
function offFermer(){
  const v = offVoileEl();
  if(!v || v.hidden) return;
  v.classList.remove('ouvert');
  setTimeout(() => { v.hidden = true; }, 180);
  OFF.sel = null;
}
async function offEstimer(){
  const S = OFF.sel;
  if(!S) return;
  const j = ++S.jeton;
  const { data, error } = await sb.rpc('offensive_estimer', { p_codes: S.codes });
  if(OFF.sel !== S || S.jeton !== j) return;
  if(error){ S.err = messageLisible(error.message); S.est = null; } else { S.est = data || null; S.err = ''; }
  offSelRendre();
}
function offSelRendre(){
  const b = document.getElementById('offBoite'), S = OFF.sel;
  if(!b || !S) return;
  const E = S.est, max = E ? Number(E.max) || 5 : 5, n = S.codes.length;
  const prem = othersMap.get(S.codes[0]) || {}, adv = echapperTexte(prem.pseudo || 'ce joueur');
  const cE = (code) => E && Array.isArray(E.cibles) ? E.cibles.find(x => String(x.code) === String(code)) : null;
  const nomC = (code) => { const o = othersMap.get(code), e = cE(code); return echapperTexte((o && o.nom) || (e && e.nom) || code); };
  const lignes = S.codes.map((c, i) => `<div class="off-l"><i>${i + 1}</i><span>${nomC(c)}</span><small>${cE(c) ? sgNb(cE(c).resistance) + ' pts' : ''}</small>${i === n - 1 && i > 0 ? `<button type="button" data-off="retirer" aria-label="Retirer ${nomC(c)}">×</button>` : '<u></u>'}</div>`).join('');
  const cand = n < max ? offCandidates() : [];
  const ajout = n >= max ? `<p class="off-note">${max} communes : c'est le maximum.</p>`
    : cand.length ? `<div class="off-st">Ajouter une voisine</div><div class="off-cand">${cand.map(v => `<button type="button" data-off-ajouter="${echapperTexte(v.code)}">+ ${echapperTexte(v.nom)}</button>`).join('')}</div>`
    : `<p class="off-note">Aucune autre commune de ${adv} ne touche ${n > 1 ? 'celles-ci' : 'celle-ci'}.</p>`;
  const mises = E && Array.isArray(E.mises) ? E.mises.slice(0, Math.max(n, 2)) : [];
  const km = E ? Number(E.base_km) || 20 : 20;
  const blocMises = `<div class="off-st off-bleu">Tu mises autant que tu vises</div>`
    + (mises.length ? `<div class="off-puces bleu">${mises.map(m => `<span>${echapperTexte(m.nom)}</span>`).join('')}</div>` : '')
    + `<p class="off-note">${mises.length ? `Tes communes les plus proches (${km} km au plus). Si ${adv} vide ta jauge, il peut te les prendre.` : E ? `Tu n'as aucune commune à moins de ${km} km : il en faut autant que de cibles.` : 'Un instant…'}</p>`;
  const e = sgEnergie(), pose = E && n >= 1 ? Number(E.pose) || n : n, cout = pose + S.n, manque = e !== null && cout > e;
  const refus = n < 2 ? '' : (S.err || (E && E.refus) || '');
  const choix = `<div class="sg-energie"><span class="sg-el">Première vague</span><div class="sg-vite">${[5, 10, 20].map(x => `<button type="button" data-off-n="${x}"${x === S.n ? ' class="on"' : ''}>${x}</button>`).join('')}</div>${e !== null ? `<small>Tu as <b>${e} ⚡</b></small>` : ''}</div>`;
  const bouton = `<button type="button" class="pc-go" data-off="lancer"${n < 2 || !E || refus || manque || S.envoi ? ' disabled' : ''}>${S.envoi ? 'Un instant…' : n < 2 ? 'Ajoute au moins une voisine' : !E && !S.err ? 'Un instant…' : manque ? `Il te faut ${cout} ⚡` : `Lancer l'offensive · ${cout} ⚡`}</button>`;
  b.innerHTML = `<div class="pc-poignee"></div><div class="pc-titre sg-nom">Ouvrir une offensive</div>
    <p class="pc-txt sg-sous">2 à ${max} communes de <b>${adv}</b> qui se touchent, attaquées l'une après l'autre.</p>
    ${lignes}${ajout}${blocMises}${choix}
    <p class="off-note">Pose ${pose} ⚡ + première vague ${S.n} ⚡. ${adv} est prévenu au lancement.</p>
    ${refus ? `<p class="sg-err">${echapperTexte(refus)}</p>` : ''}${bouton}
    <div class="pc-sec"><span></span><button type="button" data-off="fermer">Fermer</button></div>`;
}
async function offClic(ev){
  const S = OFF.sel;
  if(ev.target === offVoileEl()){ offFermer(); return; }
  const t = ev.target.closest('[data-off],[data-off-ajouter],[data-off-n]');
  if(!t || t.disabled || !S) return;
  if(t.dataset.offAjouter){ S.codes.push(t.dataset.offAjouter); S.est = null; S.err = ''; offSelRendre(); offEstimer(); return; }
  if(t.dataset.offN){ S.n = Number(t.dataset.offN); offSelRendre(); return; }
  if(t.dataset.off === 'retirer'){ if(S.codes.length > 1){ S.codes.pop(); S.est = null; S.err = ''; offSelRendre(); offEstimer(); } return; }
  if(t.dataset.off === 'fermer'){ offFermer(); return; }
  if(t.dataset.off === 'lancer'){
    if(S.envoi) return;
    S.envoi = true; S.err = ''; offSelRendre();
    const { data, error } = await sb.rpc('offensive_lancer', { p_codes: S.codes, p_energie: S.n });
    S.envoi = false;
    if(OFF.sel !== S) return;
    if(error){ S.err = messageLisible(error.message); offSelRendre(); return; }
    OFF.mienne = data && data.id && !data.fini_le ? data : null;
    offFermer();
    notifier({ type: 'succes', titre: 'Offensive lancée', texte: `${(data && data.cibles || []).length} communes visées. Suis-la dans QG › Mon front.` });
    majEnergie(); sgChargerMes(); offApresLecture();
    if(data && Number(data.prises) > 0) sgApresFin();
  }
}
// les actions de la carte « Ton offensive »
document.addEventListener('click', async (ev) => {
  const t = ev.target.closest('[data-off-vague],[data-off-dissoudre]');
  if(!t || t.disabled || OFF.envoi) return;
  const avant = OFF.mienne;
  if(t.dataset.offVague){
    OFF.envoi = true; t.disabled = true;
    const { data, error } = await sb.rpc('offensive_vague', { p_energie: Number(t.dataset.offVague) });
    OFF.envoi = false;
    if(error){ notifier({ type: 'erreur', titre: 'Offensive', texte: messageLisible(error.message) }); t.disabled = false; return; }
    const o = data || {}, pris = (Number(o.prises) || 0) > (avant ? Number(avant.prises) || 0 : 0);
    OFF.mienne = o.id && !o.fini_le ? o : null;
    if(o.fini_le) notifier({ type: 'succes', titre: o.resultat === 'victoire' ? 'Offensive réussie !' : 'Offensive terminée', texte: `${o.prises || 0} commune${o.prises > 1 ? 's' : ''} prise${o.prises > 1 ? 's' : ''}.` });
    else if(pris) notifier({ type: 'succes', titre: 'Une commune de plus !', texte: `${o.prises} / ${(o.cibles || []).length} · ton énergie passe à la suivante.` });
    else if(avant && avant.contre && !o.contre) notifier({ type: 'succes', titre: 'Contre-offensive repoussée', texte: 'Ce qui dépassait est reparti à l\'attaque.' });
    else notifier({ type: 'info', titre: avant && avant.contre ? 'Tu le repousses' : 'Vague envoyée', texte: o.tete && Number(o.tete.attente) > 0 ? `${o.tete.attente} ⚡ attendent leur tour.` : '' });
    majEnergie(); sgChargerMes(); offApresLecture();
    if(pris || o.fini_le) sgApresFin();
    return;
  }
  if(!confirm('Dissoudre ton offensive ? Tu gardes ce que tu as pris, l\'énergie en attente te revient.')) return;
  OFF.envoi = true;
  const { error } = await sb.rpc('offensive_dissoudre');
  OFF.envoi = false;
  if(error){ notifier({ type: 'erreur', titre: 'Offensive', texte: messageLisible(error.message) }); return; }
  OFF.mienne = null;
  notifier({ type: 'info', titre: 'Offensive dissoute' });
  majEnergie(); sgChargerMes(); offApresLecture();
});
// la carte à plat : les numéros de mes cibles, un losange sur mes communes mises en jeu
function offDessinerCanvas(ctx, liste){
  const o = OFF.mienne;
  if(!o || !offActif() || zoomRel() < 3) return;
  const m = new Map();
  (o.cibles || []).forEach((c, i) => { if(c.etat !== 'sautee') m.set(String(c.code), { t: c.etat === 'prise' ? '✓' : String(i + 1), fond: c.etat === 'prise' ? '#2BD48B' : c.etat === 'en_cours' ? '#F0B429' : '#0A1428', txt: c.etat === 'a_venir' ? '#F0B429' : '#0A1428' }); });
  (o.mises || []).forEach(c => { if(c.etat === 'en_jeu' || c.etat === 'attaquee') m.set(String(c.code), { jeu: true, coul: c.etat === 'attaquee' ? '#F0606A' : '#7FD0FF' }); });
  if(!m.size) return;
  const vue = vueCarteUnites(24), u = 1 / (echelleCarte() * mapZoom);
  for(const c of liste){
    const e = m.get(String(c.code));
    if(!e || c.x < vue[0] || c.x > vue[2] || c.y < vue[1] || c.y > vue[3]) continue;
    ctx.save();
    if(e.jeu){   // un losange bleu (rouge si elle est attaquée) : assez petit pour des communes voisines
      const r = 6.5 * u;
      r3T(c.x, c.y, r + 3 * u);
      ctx.beginPath(); ctx.moveTo(c.x, c.y - r); ctx.lineTo(c.x + r, c.y); ctx.lineTo(c.x, c.y + r); ctx.lineTo(c.x - r, c.y); ctx.closePath();
      ctx.fillStyle = '#0A1428'; ctx.fill(); ctx.strokeStyle = e.coul; ctx.lineWidth = 2 * u; ctx.lineJoin = 'round'; ctx.stroke();
      ctx.beginPath(); ctx.arc(c.x, c.y, 1.9 * u, 0, Math.PI * 2); ctx.fillStyle = e.coul; ctx.fill();
    } else {   // le numéro, au centre (dans l'anneau du siège pour la commune de tête)
      const r = 7 * u;
      r3T(c.x, c.y, r + 3 * u);
      ctx.beginPath(); ctx.arc(c.x, c.y, r, 0, Math.PI * 2);
      ctx.fillStyle = e.fond; ctx.fill(); ctx.strokeStyle = e.fond === '#0A1428' ? '#F0B429' : '#0A1428'; ctx.lineWidth = 1.5 * u; ctx.stroke();
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.font = `800 ${9.5 * u}px Inter, system-ui, sans-serif`;
      ctx.fillStyle = e.txt; ctx.fillText(e.t, c.x, c.y + 0.5 * u);
    }
    ctx.restore();
  }
}

// ---------- patch406 : le siège sur la fiche de la carte, la vague animée, « Comment c'est calculé » ----------""")

# 6. le style
p = os.path.join(R, 'style.css'); t = open(p, encoding='utf-8').read()
CSS = r"""
/* ---------- patch603 : les offensives ---------- */
.off-carte{ border-radius:18px; border:1.5px solid rgba(240,180,41,.55); background:rgba(10,20,40,.96); padding:14px 16px 16px; color:#EAF1FB; text-align:left; box-shadow:0 10px 30px rgba(0,0,0,.4); box-sizing:border-box; min-width:0; }
.off-carte.off-rouge{ border-color:rgba(240,96,106,.6); }
.off-contre{ display:grid; gap:12px; margin:0 0 16px; }
.off-h{ display:flex; justify-content:space-between; align-items:baseline; gap:10px; }
.off-h b{ font:800 1.3rem/1.1 var(--titre); letter-spacing:.04em; text-transform:uppercase; color:#F0B429; }
.off-rouge .off-h b{ color:#F0606A; }
.off-h span{ font-size:.8rem; font-weight:700; white-space:nowrap; }
.off-p{ font-size:.8rem; color:#C9D6EA; margin:4px 0 0; }
.off-p b{ color:#fff; }
.off-j2{ position:relative; height:11px; border-radius:6px; background:rgba(255,255,255,.13); overflow:hidden; margin-top:9px; }
.off-j2 i{ position:absolute; top:0; bottom:0; }
.off-j2g{ right:50%; background:#F0606A; }
.off-j2d{ left:50%; background:#F0B429; }
.off-j2m{ left:50%; width:2px; margin-left:-1px; background:#EAF1FB; }
.off-j2t{ display:flex; justify-content:space-between; gap:8px; font-size:.72rem; color:#7F92AE; margin:4px 0 6px; }
.off-j2t .g{ color:#F0606A; } .off-j2t .d{ color:#F0B429; }
.off-e{ display:flex; align-items:center; gap:10px; padding:5px 0; font-size:.85rem; }
.off-e i{ flex:none; width:22px; height:22px; border-radius:50%; display:flex; align-items:center; justify-content:center; font:800 .8rem var(--titre); font-style:normal; background:rgba(240,180,41,.4); color:#0A1428; }
.off-e.cours i{ background:#F0B429; } .off-e.ok i{ background:#2BD48B; } .off-e.perdu i{ background:#F0606A; color:#fff; } .off-e.saut i{ background:rgba(255,255,255,.2); }
.off-rouge .off-e.apres i{ background:rgba(240,96,106,.45); } .off-rouge .off-e.cours i{ background:#F0606A; color:#fff; }
.off-e span{ flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.off-e small{ color:#9FB2CE; font-size:.78rem; white-space:nowrap; }
.off-st{ border-top:1px solid rgba(255,255,255,.12); margin:9px 0 0; padding-top:9px; font-size:.8rem; font-weight:700; color:#C9D6EA; }
.off-st.off-bleu{ color:#7FD0FF; } .off-st.off-or{ color:#F0B429; }
.off-puces{ display:flex; flex-wrap:wrap; gap:6px; margin-top:6px; }
.off-puces span{ border:1.4px solid rgba(255,255,255,.3); border-radius:10px; padding:3px 9px; font-size:.78rem; }
.off-puces.bleu span{ border-color:#7FD0FF; } .off-puces.or span{ border-color:#F0B429; }
.off-puces span.att, .off-puces span.perdue{ border-color:#F0606A; color:#FFB3B8; }
.off-puces span.gagnee{ border-color:#2BD48B; color:#9AF0C8; } .off-puces span.cours{ background:rgba(240,180,41,.16); }
.off-puces span.sortie{ opacity:.45; text-decoration:line-through; }
.off-v{ display:flex; gap:8px; margin-top:8px; }
.off-v button{ flex:1; min-height:44px; border:0; border-radius:12px; background:#F0B429; color:#0A1428; font:800 1.05rem var(--titre); letter-spacing:.03em; cursor:pointer; }
.off-rouge .off-v button{ background:#F0606A; }
.off-v button:disabled{ opacity:.5; }
.off-go{ display:block; width:100%; min-height:44px; margin-top:10px; border:0; border-radius:12px; background:#F0B429; color:#0A1428; font:800 1.05rem var(--titre); cursor:pointer; }
.off-b{ display:flex; gap:8px; margin-top:8px; }
.off-b button{ flex:1; min-height:40px; border:1.5px solid rgba(255,255,255,.22); border-radius:12px; background:none; color:#EAF1FB; font:800 .85rem var(--titre); letter-spacing:.04em; text-transform:uppercase; padding:6px; cursor:pointer; }
.off-b button:disabled{ color:#7F92AE; border-color:rgba(255,255,255,.12); text-transform:none; font-weight:600; letter-spacing:0; }
.off-entree{ display:block; width:100%; min-height:44px; margin-top:10px; border:1.5px solid rgba(240,180,41,.6); border-radius:13px; background:rgba(240,180,41,.1); color:#FFD98A; font:800 1.05rem var(--titre); letter-spacing:.02em; cursor:pointer; }
.off-entree-n{ font-size:.74rem; color:var(--brume); margin:6px 0 0; text-align:center; }
.off-l{ display:flex; align-items:center; gap:10px; padding:6px 0; font-size:.9rem; color:#fff; }
.off-l i{ flex:none; width:24px; height:24px; border-radius:50%; background:#F0B429; color:#0A1428; display:flex; align-items:center; justify-content:center; font:800 .85rem var(--titre); font-style:normal; }
.off-l span{ flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.off-l small{ color:var(--brume); font-size:.8rem; }
.off-l button{ flex:none; width:32px; height:32px; border-radius:9px; border:1px solid rgba(169,188,212,.3); background:none; color:#fff; font-size:1.1rem; cursor:pointer; }
.off-l u{ flex:none; width:32px; }
.off-cand{ display:flex; flex-wrap:wrap; gap:6px; margin-top:7px; }
.off-cand button{ min-height:38px; border-radius:11px; border:1.4px dashed rgba(240,180,41,.6); background:rgba(240,180,41,.08); color:#FFD98A; font:inherit; font-size:.82rem; font-weight:700; padding:6px 11px; cursor:pointer; }
.off-note{ font-size:.76rem; color:var(--brume); margin:7px 0 0; line-height:1.35; }
.off-boite .sg-energie{ margin:12px 0 0; }
.off-boite .pc-go{ margin-top:12px; }
"""
if 'patch603 : les offensives' in t: print('style.css : déjà fait')
else: open(p, 'w', encoding='utf-8').write(t.rstrip('\n') + '\n' + CSS); print('style.css : ok')
