# patch562 : Terra — réserve de 20 paquets, « Tout ouvrir », roue Terra à lots (s3-93, idée de Maroli)
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
def ajout(f, s):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if 'patch562' in t and s.strip()[:60] in t: print(f'{f} : déjà fait'); return
    open(p, 'a', encoding='utf-8').write(s); print(f'{f} : ok (ajout)')

# 1. la réserve : 3 en Front, terra_roue.reserve en Terra
rep('app.js', """  const j = Number(packStatusCache.jetons_actuels);
  if(j >= 3) return j;   // patch152 : un paquet offert peut faire depasser la reserve de 3
  return Math.min(3, j + elapsedMin / minParPaquet());""",
"""  const j = Number(packStatusCache.jetons_actuels), cap = capJetons();   // patch562
  if(j >= cap) return j;   // patch152 : un paquet offert peut faire depasser la reserve
  return Math.min(cap, j + elapsedMin / minParPaquet());""")
rep('app.js', """  const puces = [`<span class="puce"><b>${dispo > 3 ? dispo : dispo + ' sur 3'}</b> paquets gratuits</span>`];
  if(dispo < 3){""",
"""  const cap = capJetons();   // patch562
  const puces = [`<span class="puce"><b>${dispo > cap ? dispo : dispo + ' sur ' + cap}</b> paquets gratuits</span>`];
  if(dispo < cap){""")
rep('app.js', """  } else if(dispoPrecedente !== null && dispo > dispoPrecedente && !paquetEnCours && !raBloque() && !roueRemplace()){   // patch322, patch445""",
"""  } else if(dispoPrecedente !== null && dispo > dispoPrecedente && !paquetEnCours && !raBloque() && !roueRemplace()
            && (cap <= 3 || dispoPrecedente === 0)){   // patch322, patch445 ; patch562 : avec 20 en réserve, seulement le premier""")
rep('app.js', """    consigne.innerHTML = `<b>${dispo > 3 ? dispo : dispo + ' / 3'} gratuit${dispo > 1 ? 's' : ''}</b> · touche le paquet ou coupe les pointillés`;""",
"""    consigne.innerHTML = `<b>${dispo > cap ? dispo : dispo + ' / ' + cap} gratuit${dispo > 1 ? 's' : ''}</b> · touche le paquet ou coupe les pointillés`;""")
rep('app.js', """  tpRendre();   // patch407
}
function paquetPretAffiche(){""",
"""  tpRendre();   // patch407
  trlRendre();   // patch562
}
function paquetPretAffiche(){""")
rep('app.js', """  packStatusFetchedAt = Date.now();
  majBascule();
  renderPackStatus();
  if(!packStatusInterval) packStatusInterval = setInterval(renderPackStatus, 5000);
}""",
"""  packStatusFetchedAt = Date.now();
  majBascule();
  renderPackStatus();
  if(!packStatusInterval) packStatusInterval = setInterval(renderPackStatus, 5000);
  trlCharger();   // patch562 : la roue Terra
}""")
rep('app.js', """packStatusCache && Number(packStatusCache.jetons_actuels) >= 3){""",
              """packStatusCache && Number(packStatusCache.jetons_actuels) >= capJetons()){   // patch562""")
# l'ancienne roue « Au hasard » s'efface quand la roue à lots est réglée
rep('app.js', """function tprOuverte(){ return !!(TPR_CFG && Number(TPR_CFG.ouverte) === 1 && SUISSE); }""",
"""function tprOuverte(){ return !!(TPR_CFG && Number(TPR_CFG.ouverte) === 1 && SUISSE && !TPR_CFG.lots); }   // patch562""")
rep('app.js', """TPR_CFG = error ? { ouverte: 0 } : (data || { ouverte: 0 }); TPR_LECTURE = null; const z = document.getElementById('tpPays'); if(z) z.dataset.etat = ''; tpRendre(); })""",
"""TPR_CFG = error ? { ouverte: 0 } : (data || { ouverte: 0 }); TPR_LECTURE = null; const z = document.getElementById('tpPays'); if(z) z.dataset.etat = ''; tpRendre(); if(packStatusCache) renderPackStatus(); })""")

# 2. le code : réserve, Tout ouvrir, roue Terra
ajout('app.js', r"""

// ---------- patch562 : Terra — réserve de 20, « Tout ouvrir », roue Terra à lots (s3-93, idée de Maroli) ----------
function capJetons(){
  const c = typeof TPR_CFG !== 'undefined' && TPR_CFG ? Number(TPR_CFG.reserve) : 0;
  return enTerra() && c > 3 ? c : 3;
}
var TRL = null, TRL_LECTURE = null;
const TRL_LOTS = {
  garanti:     { i: '⭐', c: 'vio', court: 'Garanti',      long: 'Paquet garanti',               sous: 'au moins une rare, épique ou légendaire' },
  departement: { i: '🗺️', c: 'ble', court: 'Département',  long: 'Paquet d’un département',      sous: 'le département est tiré au hasard' },
  choix:       { i: '🎯', c: 'or',  court: 'Au choix',     long: 'Paquet du département de ton choix', sous: 'tu choisis le département' },
  tp:          { i: '🪙', c: 'or',  court: 'TP',           long: 'TP',                           sous: 'sur ton solde' },
  jetons:      { i: '📦', c: '',    court: 'Paquets',      long: 'Paquets gratuits',             sous: 'dans ta réserve' },
};
function trlActive(){ return !!(TRL && TRL.active && enTerra()); }
function trlCourt(k){ return k === 'tp' ? `+${TRL ? TRL.tp : 100} TP` : k === 'jetons' ? `+${TRL ? TRL.jetons : 2} paquets` : (TRL_LOTS[k] || { court: k }).court; }
function trlLong(k){ return k === 'tp' ? `${TRL ? TRL.tp : 100} TP` : k === 'jetons' ? `${TRL ? TRL.jetons : 2} paquets gratuits` : (TRL_LOTS[k] || { long: k }).long; }
function trlCharger(){
  if(TRL_LECTURE || typeof sb === 'undefined') return;
  TRL_LECTURE = sb.rpc('terra_roue_etat').then(({ data, error }) => {
    TRL_LECTURE = null;
    if(!error && data){ TRL = data; const z = document.getElementById('terraPlus'); if(z) z.dataset.etat = ''; trlRendre(); }
  }).catch(() => { TRL_LECTURE = null; });
}
function trlPct(){
  const L = (TRL && TRL.lots) || {}, tot = Object.values(L).reduce((s, w) => s + Math.max(0, Number(w) || 0), 0) || 1;
  return Object.keys(TRL_LOTS).filter(k => Number(L[k]) > 0).map(k => ({ k, pc: Math.round(100 * Number(L[k]) / tot) }));
}
// sous les boutons du Tirage : « Tout ouvrir » et la roue Terra
function trlRendre(){
  const panel = document.getElementById('panel-tirage');
  if(!panel) return;
  let z = document.getElementById('terraPlus');
  if(!enTerra() || (!trlActive() && capJetons() <= 3)){ if(z) z.remove(); return; }
  const btns = panel.querySelector('.pack-buttons');
  if(!btns) return;
  if(!z){ z = document.createElement('div'); z.id = 'terraPlus'; z.className = 'trl-zone'; btns.insertAdjacentElement('afterend', z); }
  const dispo = Math.floor(liveJetons()), n = Math.min(20, dispo), pays = tpPays();
  const tout = capJetons() > 3 && n >= 2;
  const etat = [tout ? n : 0, pays, paquetEnCours ? 1 : 0, trlActive() ? `${TRL.restants}/${TRL.par_jour}/${TRL.attente}` : '-'].join('|');
  if(z.dataset.etat === etat) return;
  z.dataset.etat = etat;
  let h = '';
  if(tout) h += `<button type="button" class="tto-btn" data-tto ${paquetEnCours ? 'disabled' : ''}><span class="tto-ic" aria-hidden="true">📦</span><span><b>Tout ouvrir</b><small>${n} paquets ${pays === 'FR' ? 'France' : TP_NOMS[pays] || ''} d’un coup</small></span></button>`;
  if(trlActive()){
    const r = Number(TRL.restants) || 0, att = Number(TRL.attente) || 0;
    h += `<div class="trl">
      <div class="trl-h"><span class="trl-ic" aria-hidden="true">🎡</span><div class="trl-t"><b>Roue Terra</b><small>${r ? `${r} tour${r > 1 ? 's' : ''} sur ${TRL.par_jour} aujourd’hui` : 'Plus de tour aujourd’hui, reviens demain'}</small></div>
        <button type="button" class="trl-go" data-trl="tourner" ${!r || paquetEnCours ? 'disabled' : ''}>${r ? 'Tourner' : 'Demain'}</button></div>
      ${att ? `<button type="button" class="trl-att" data-trl="choix" ${paquetEnCours ? 'disabled' : ''}>🎯 Choisis ton département${att > 1 ? ` (${att})` : ''}</button>` : ''}
      <details class="trl-lots"><summary>Les lots</summary><ul>${trlPct().map(({ k, pc }) => `<li><span aria-hidden="true">${TRL_LOTS[k].i}</span><span>${trlLong(k)}<small>${TRL_LOTS[k].sous}</small></span><b>${pc} %</b></li>`).join('')}</ul>
        <p class="trl-note">Les tours de roue ne coûtent pas de jeton de paquet. Ses paquets ne comptent pas pour les quêtes.</p></details>
    </div>`;
  }
  z.innerHTML = h;
}

// la bande des lots qui défile et s'arrête sur le lot tiré
function trlAnimer(zone, r, suite){
  const ks = trlPct().map(x => x.k), N = 26, CIBLE = 22, L = 110;
  const poids = trlPct(), tot = poids.reduce((s, x) => s + x.pc, 0) || 1;
  const auHasard = () => { let x = Math.random() * tot; for(const p of poids){ if(x < p.pc) return p.k; x -= p.pc; } return ks[0] || 'garanti'; };
  const items = Array.from({ length: N }, (_, i) => i === CIBLE ? r.lot : auHasard());
  const it = k => `<span class="tpr-i trl-i ${(TRL_LOTS[k] || {}).c || ''}"><span class="trl-gros" aria-hidden="true">${(TRL_LOTS[k] || { i: '🎁' }).i}</span><b>${trlCourt(k)}</b></span>`;
  zone.innerHTML = `<div class="tpr trl-roue"><p class="tpr-t">🎡 La roue Terra tourne…</p>
    <div class="tpr-fen trl-fen"><div class="tpr-bande">${items.map(it).join('')}</div><i class="tpr-curseur trl-curseur" aria-hidden="true"></i></div>
    <div class="trl-res" role="status"></div></div>`;
  const bande = zone.querySelector('.tpr-bande'), fen = zone.querySelector('.tpr-fen');
  const rapide = REDUCED_MOTION || (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const fin = () => {
    const res = zone.querySelector('.trl-res'), t = zone.querySelector('.tpr-t');
    if(t) t.textContent = '🎡 La roue Terra a choisi';
    const dep = r.departement ? (DEPT_NAMES[r.departement] || r.departement) : '';
    const titre = r.lot === 'departement' ? `Paquet ${echapperTexte(dep)} !` : r.lot === 'tp' ? `+${Number(r.tp) || 0} TP !` : r.lot === 'jetons' ? `+${Number(r.jetons) || 0} paquets gratuits !` : `${trlLong(r.lot)} !`;
    const sous = r.lot === 'departement' ? `5 communes de ce département (${echapperTexte(r.departement)}).` : r.lot === 'garanti' ? 'Au moins une rare, épique ou légendaire dedans.'
      : r.lot === 'choix' ? 'Choisis le département, puis ouvre le paquet.' : r.lot === 'jetons' ? 'Ils sont dans ta réserve.' : 'Ajoutés à ton solde.';
    if(res) res.innerHTML = `<b class="trl-gr">${titre}</b><p>${sous}</p>`;
    const g = bande && bande.children[CIBLE]; if(g) g.classList.add('gagne');
    setTimeout(suite, r.lot === 'tp' || r.lot === 'jetons' ? 1900 : 1300);
  };
  requestAnimationFrame(() => {
    const w = fen ? fen.clientWidth : 300;
    bande.style.transition = `transform ${rapide ? 0.25 : 2.6}s cubic-bezier(.12,.62,.1,1)`;
    bande.style.transform = `translateX(${Math.round(w / 2 - (CIBLE + 0.5) * L)}px)`;
    setTimeout(fin, rapide ? 300 : 2700);
  });
}
function trlHabiller(zone, titre, bande){
  const pack = zone && zone.querySelector('.paquet');
  if(!pack) return;
  pack.classList.add('paquet-roue');
  const et = pack.querySelector('.paquet-etiquette'); if(et) et.innerHTML = `<span class="tpr-emb" aria-hidden="true">🎡</span><span class="paquet-titre">${titre}</span>`;
  const bd = pack.querySelector('.paquet-bande'); if(bd) bd.textContent = bande;
}
// un paquet de la roue : les cartes sont déjà tirées, il reste à le déchirer
function trlPaquet(zone, r){
  terraPaquet = Array.isArray(r.cartes) ? r.cartes : [];
  tpPaquetPaye = 'FR'; terraPaquetBloque = false;
  viderBilanTerra();
  afficherPaquetATirer('gratuit', 5);
  const dep = r.departement ? (DEPT_NAMES[r.departement] || r.departement) : '';
  if(r.lot === 'garanti') trlHabiller(zone, 'Paquet garanti', 'Au moins une rare');
  else trlHabiller(zone, 'Paquet ' + echapperTexte(dep), '5 communes · ' + echapperTexte(r.departement || ''));
}
async function trlTourner(){
  if(paquetEnCours || !trlActive() || !(Number(TRL.restants) > 0)) return;
  const zone = document.getElementById('packZone');
  if(!zone) return;
  paquetEnCours = true;
  renderPackStatus();
  const { data, error } = await sb.rpc('terra_roue_tourner');
  if(error || !data || !data.lot){
    paquetEnCours = false;
    notifier({ type: 'erreur', titre: 'Roue Terra', texte: messageLisible(error ? error.message : 'La roue n’a pas répondu') });
    TRL_LECTURE = null; trlCharger(); renderPackStatus();
    return;
  }
  TRL.restants = Number(data.restants) || 0;
  if(data.lot === 'choix') TRL.attente = (Number(TRL.attente) || 0) + 1;
  trlRendre();
  trlAnimer(zone, data, () => {
    if(data.lot === 'garanti' || data.lot === 'departement') return trlPaquet(zone, data);
    if(data.lot === 'choix') return trlChoixAfficher(zone);
    notifier({ type: 'succes', titre: '🎡 Roue Terra', texte: data.lot === 'tp' ? `+${Number(data.tp) || 0} TP sur ton solde.` : `+${Number(data.jetons) || 0} paquets gratuits dans ta réserve.` });
    paquetSansCarte(zone);
  });
}
function trlChoixAfficher(zone){
  zone = zone || document.getElementById('packZone');
  if(!zone) return;
  paquetEnCours = true;
  const deps = Object.keys(DEPT_NAMES).sort((a, b) => a.localeCompare(b, 'fr', { numeric: true }));
  zone.innerHTML = `<div class="trl-dep"><p class="tpr-t">🎯 Choisis ton département</p>
    <label class="trl-dep-l"><span>Le paquet donnera 5 communes de ce département.</span>
    <select id="trlDep">${deps.map(d => `<option value="${d}">${d} · ${echapperTexte(DEPT_NAMES[d])}</option>`).join('')}</select></label>
    <button type="button" class="open-btn" data-trl="ouvrir-dep">Ouvrir ce paquet</button>
    <button type="button" class="trl-tard" data-trl="plus-tard">Plus tard</button></div>`;
  renderPackStatus();
}
async function trlChoixOuvrir(){
  const zone = document.getElementById('packZone'), sel = document.getElementById('trlDep');
  if(!zone || !sel) return;
  const b = zone.querySelector('[data-trl="ouvrir-dep"]'); if(b) b.disabled = true;
  const { data, error } = await sb.rpc('terra_roue_choisir', { p_dep: sel.value });
  if(error || !data){
    if(b) b.disabled = false;
    notifier({ type: 'erreur', titre: 'Roue Terra', texte: messageLisible(error ? error.message : 'Pas de réponse') });
    return;
  }
  TRL.attente = Math.max(0, (Number(TRL.attente) || 0) - 1);
  trlRendre();
  trlPaquet(zone, data);
}

// « Tout ouvrir » : tous les paquets gratuits d'un coup (20 au plus), pensé pour le stream
async function ttoOuvrir(){
  if(paquetEnCours) return;
  const pays = tpPays();
  paquetEnCours = true;
  renderPackStatus();
  const { data, error } = await sb.rpc('terra_ouvrir_tout', { p_pays: pays });
  paquetEnCours = false;
  if(error || !data || !Array.isArray(data.cartes)){
    notifier({ type: 'erreur', titre: 'Impossible d’ouvrir les paquets', texte: messageLisible(error ? error.message : 'Pas de réponse') });
    loadPackStatus();
    return;
  }
  terraPaquetBloque = false;
  const draws = data.cartes.map(row => {
    const e = terraCollection.get(row.code);
    const d = { code: row.code, nom: row.nom, dept: row.departement, pop: row.population,
      lat: row.latitude, lon: row.longitude, tier: TIERS.find(t => t.id === row.tier) || TIERS[0],
      rank: row.rang, tierSize: row.palier_total, terraNouvelle: !!row.nouvelle,
      terraExemplaires: (e ? Number(e.exemplaires) || 0 : 0) + 1, aurore: !!row.aurore, brillante: Number(row.brillante) || 0 };
    if(terraCharge) terraCarteRetournee(d);
    return d;
  });
  onbMarque('paquet_terra');
  ttoAfficher(Number(data.paquets) || 0, data.pays || pays, draws);
  loadPackStatus();
}
function ttoAfficher(n, pays, draws){
  const vieux = document.getElementById('ttoFond'); if(vieux) vieux.remove();
  const tries = trierPourRevelation(draws);
  const nb = id => draws.filter(d => d.tier && d.tier.id === id).length;
  const nouv = draws.filter(d => d.terraNouvelle).length, bri = draws.filter(d => d.brillante).length, aur = draws.filter(d => d.aurore).length;
  const puces = [`<span><b>${draws.length}</b> cartes</span>`, `<span><b>${nouv}</b> nouvelle${nouv > 1 ? 's' : ''}</span>`]
    .concat(nb('rare') ? [`<span class="r-rare"><b>${nb('rare')}</b> rare${nb('rare') > 1 ? 's' : ''}</span>`] : [])
    .concat(nb('epique') ? [`<span class="r-epique"><b>${nb('epique')}</b> épique${nb('epique') > 1 ? 's' : ''}</span>`] : [])
    .concat(nb('legendaire') ? [`<span class="r-legendaire"><b>${nb('legendaire')}</b> légendaire${nb('legendaire') > 1 ? 's' : ''}</span>`] : [])
    .concat(bri ? [`<span><b>${bri}</b> brillante${bri > 1 ? 's' : ''} ✨</span>`] : [])
    .concat(aur ? [`<span><b>${aur}</b> Aurore${aur > 1 ? 's' : ''}</span>`] : []);
  const fond = document.createElement('div');
  fond.id = 'ttoFond';
  fond.className = 'tto' + (REDUCED_MOTION ? ' vite' : '');
  fond.setAttribute('role', 'dialog'); fond.setAttribute('aria-modal', 'true'); fond.setAttribute('aria-label', `${n} paquets ouverts`);
  fond.innerHTML = `<div class="tto-boite">
    <div class="tto-tete"><h2>${n} paquet${n > 1 ? 's' : ''} ${pays === 'FR' ? 'France' : TP_NOMS[pays] || ''} ouvert${n > 1 ? 's' : ''}</h2><button type="button" class="tto-x" data-tto-fermer aria-label="Fermer">×</button></div>
    <p class="tto-sous">Les cartes arrivent des moins rares aux plus rares. Touche la grille pour tout voir d’un coup.</p>
    <div class="tto-grille">${tries.map((d, i) => `<div class="tt-c tto-c" style="--i:${i}"><span class="tt-tag ${d.terraNouvelle ? 'neuf' : 'dbl'}">${d.terraNouvelle ? 'NOUVELLE' : 'DOUBLON'}</span>${miniTerra({ code: d.code, nom: d.nom, dept: d.dept, tier: d.tier, brillante: d.brillante || 0, exemplaires: d.terraExemplaires, rank: d.rank, tierSize: d.tierSize, aurore: d.aurore ? 1 : 0, atelier: atlPour(d.code, 0) })}</div>`).join('')}</div>
    <div class="tto-bilan" style="--i:${tries.length}">${puces.join('')}</div>
    <button type="button" class="open-btn tto-ok" data-tto-fermer style="--i:${tries.length}">Continuer</button>
  </div>`;
  document.body.appendChild(fond);
  document.body.classList.add('tto-ouvert');
  const grille = fond.querySelector('.tto-grille');
  grille.addEventListener('click', () => fond.classList.add('vite'));
  const ok = fond.querySelector('.tto-ok'); if(ok) setTimeout(() => ok.focus({ preventScroll: true }), 50);
}
function ttoFermer(){
  const f = document.getElementById('ttoFond'); if(f) f.remove();
  document.body.classList.remove('tto-ouvert');
  const ouvert = document.querySelector('.tab.active[data-tab]');
  if(ouvert && ouvert.dataset.tab === 'collection' && enTerra()) ouvrirCollectionTerra();
}
document.addEventListener('click', (ev) => {
  if(ev.target.closest('[data-tto-fermer]')){ ttoFermer(); return; }
  if(ev.target.closest('[data-tto]')){ ttoOuvrir(); return; }
  const b = ev.target.closest('[data-trl]');
  if(!b || b.disabled) return;
  const q = b.dataset.trl;
  if(q === 'tourner') trlTourner();
  else if(q === 'choix'){ if(!paquetEnCours) trlChoixAfficher(); }
  else if(q === 'ouvrir-dep') trlChoixOuvrir();
  else if(q === 'plus-tard') paquetSansCarte(document.getElementById('packZone'));
});
document.addEventListener('keydown', (ev) => { if(ev.key === 'Escape' && document.getElementById('ttoFond')) ttoFermer(); });
""")

# 3. le style
ajout('style.css', r"""

/* patch562 : Terra — Tout ouvrir et roue Terra */
.trl-zone{ display:flex; flex-direction:column; gap:10px; width:100%; max-width:520px; margin:4px auto 10px; }
.tto-btn{ display:flex; align-items:center; gap:12px; width:100%; padding:12px 16px; border-radius:14px; border:0; background:var(--c-legendaire); color:#1b1302; font:inherit; text-align:left; cursor:pointer; box-shadow:0 6px 18px rgba(240,180,41,.22); }
.tto-btn b{ display:block; font-family:var(--titre); font-weight:900; font-size:1.25rem; letter-spacing:.3px; line-height:1.05; }
.tto-btn small{ display:block; font-size:.8rem; opacity:.8; }
.tto-btn .tto-ic{ font-size:1.6rem; }
.tto-btn:disabled{ opacity:.5; cursor:default; }
.trl{ padding:12px 14px; border-radius:14px; background:var(--nuit-2); border:1px solid rgba(240,180,41,.35); color:var(--papier); }
.trl-h{ display:flex; align-items:center; gap:12px; }
.trl-ic{ font-size:1.7rem; }
.trl-t{ flex:1; min-width:0; }
.trl-t b{ display:block; font-family:var(--titre); font-weight:800; font-size:1.15rem; color:#FFE3A3; }
.trl-t small{ display:block; font-size:.8rem; color:var(--brume); }
.trl-go{ padding:9px 18px; border-radius:999px; border:0; background:var(--c-legendaire); color:#1b1302; font:inherit; font-weight:800; cursor:pointer; }
.trl-go:disabled{ background:#2a4064; color:var(--brume); cursor:default; }
.trl-att{ display:block; width:100%; margin-top:10px; padding:9px 12px; border-radius:12px; border:1px solid rgba(240,180,41,.6); background:rgba(240,180,41,.12); color:#FFE3A3; font:inherit; font-weight:700; cursor:pointer; }
.trl-lots{ margin-top:8px; font-size:.84rem; }
.trl-lots summary{ cursor:pointer; color:var(--brume); }
.trl-lots ul{ list-style:none; margin:8px 0 0; padding:0; }
.trl-lots li{ display:flex; align-items:center; gap:10px; padding:5px 0; border-bottom:1px dashed rgba(169,188,212,.18); }
.trl-lots li > span:nth-child(2){ flex:1; }
.trl-lots li small{ display:block; color:var(--brume); font-size:.74rem; }
.trl-lots li b{ color:#FFE3A3; font-variant-numeric:tabular-nums; }
.trl-note{ margin:8px 0 0; font-size:.74rem; color:var(--brume); }
.trl-fen{ width:min(330px, 90vw); height:112px; }
.trl-i{ flex:0 0 110px; text-align:center; line-height:1.15; padding:0 6px; }
.trl-gros{ width:46px; height:46px; border-radius:12px; display:grid; place-items:center; font-size:1.5rem; background:#16294a; border:1px solid #27416b; }
.trl-i.or .trl-gros{ background:rgba(240,180,41,.18); border-color:rgba(240,180,41,.6); }
.trl-i.vio .trl-gros{ background:rgba(155,92,246,.2); border-color:rgba(155,92,246,.6); }
.trl-i.ble .trl-gros{ background:rgba(47,124,246,.2); border-color:rgba(47,124,246,.6); }
.trl-curseur{ width:110px; }
.trl-res{ min-height:3.4em; text-align:center; }
.trl-gr{ display:block; font-family:var(--titre); font-weight:900; font-size:1.8rem; color:#FFD772; line-height:1.05; }
.trl-res p{ margin:4px 0 0; font-size:.88rem; color:#DCE6F2; }
.trl-dep{ display:flex; flex-direction:column; align-items:center; gap:12px; padding:22px 0 10px; width:min(360px, 92vw); margin:0 auto; }
.trl-dep-l{ display:flex; flex-direction:column; gap:6px; width:100%; font-size:.85rem; color:var(--brume); }
.trl-dep select{ width:100%; padding:11px 12px; border-radius:12px; background:#0c1a30; border:1px solid #2a4064; color:var(--papier); font:inherit; font-size:1rem; }
.trl-tard{ background:none; border:0; color:var(--brume); font:inherit; text-decoration:underline; cursor:pointer; }
.tto{ position:fixed; inset:0; z-index:1200; background:#07101f; overflow-y:auto; padding:18px 12px 40px; }
body.tto-ouvert{ overflow:hidden; }
.tto-boite{ max-width:760px; margin:0 auto; color:var(--papier); }
.tto-tete{ display:flex; align-items:center; justify-content:space-between; gap:10px; }
.tto-tete h2{ margin:0; font-family:var(--titre); font-weight:900; font-size:1.6rem; color:#FFE3A3; }
.tto-x{ width:40px; height:40px; border-radius:50%; border:1px solid #2a4064; background:var(--nuit-2); color:var(--papier); font-size:1.4rem; cursor:pointer; }
.tto-sous{ margin:4px 0 16px; font-size:.84rem; color:var(--brume); }
.tto-grille{ display:grid; grid-template-columns:repeat(5, minmax(0,1fr)); gap:14px 8px; }
@media (min-width:640px){ .tto-grille{ grid-template-columns:repeat(8, minmax(0,1fr)); } }
.tto-c, .tto-bilan, .tto-ok{ animation:tto-in .35s ease-out both; animation-delay:calc(var(--i) * 45ms); }
.tto.vite .tto-c, .tto.vite .tto-bilan, .tto.vite .tto-ok{ animation:none; }
@keyframes tto-in{ from{ opacity:0; transform:translateY(10px) scale(.92); } to{ opacity:1; transform:none; } }
.tto-bilan{ display:flex; flex-wrap:wrap; gap:8px; margin:18px 0 14px; }
.tto-bilan span{ font-size:.84rem; padding:6px 11px; border-radius:999px; background:#16294a; border:1px solid #27416b; }
.tto-bilan b{ color:#FFD772; }
.tto-bilan .r-rare{ border-color:var(--c-rare); } .tto-bilan .r-epique{ border-color:var(--c-epique); } .tto-bilan .r-legendaire{ border-color:var(--c-legendaire); }
.tto-ok{ display:block; width:100%; max-width:320px; margin:0 auto; }
""")

# 4. les règles
rep('index.html', """<div class="chiffre-bloc"><b>30 min</b><span>pour recharger un paquet gratuit (3 en réserve)</span></div>""",
"""<div class="chiffre-bloc"><b>30 min</b><span>pour recharger un paquet gratuit (20 en réserve)</span></div>""")
rep('index.html', """            <p><b>Boutique</b> (en TerraPoints) : le paquet <b>garanti</b>""",
"""            <p><b>Tout ouvrir</b> : tes paquets gratuits s'accumulent jusqu'à <b>20</b>. Le bouton « Tout ouvrir » les ouvre d'un coup, dans le pays choisi, avec les mêmes chances qu'un par un.</p>
            <p><b>La roue Terra</b> : <b>3 tours par jour</b>, gratuits, sans jeton de paquet. Elle donne un paquet garanti (au moins une rare), le paquet d'un département tiré au hasard, le paquet du département de ton choix, des TP ou des paquets gratuits en plus. Les chances sont affichées sous « Les lots ». Ses paquets ne comptent pas pour les quêtes. Idée de Maroli.</p>
            <p><b>Boutique</b> (en TerraPoints) : le paquet <b>garanti</b>""")
