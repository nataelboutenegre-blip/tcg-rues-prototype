# patch584 : saison 4, les troupes et le Port (serveur : s4-5). Éteints tant que siege.troupes.actif et batiments.ports_ouverts
# valent 0 : le jeu lit BATIMENTS.troupes.actif et BATIMENTS.ports_ouverts (mes_batiments), rien ne change avant.
# Troupes : 1 % de la population ; la fiche d'une commune les montre, la feuille de siège compte les troupes à 20 km
# (et celles du Port contre une commune du littoral). Port : un bâtiment sur une commune du littoral (data/littoral.json),
# construire, déplacer, améliorer (portée 150 / 200 / 300 km), annuler ; pixel art batiments/port-quai.svg.
import os, sys, json, shutil
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
ICI = os.path.dirname(os.path.abspath(__file__))

# 0. les fichiers : la liste du littoral et le dessin du Port
shutil.copy(os.path.join(ICI, '..', '_donnees', 'littoral', 'littoral.json'), os.path.join(R, 'data', 'littoral.json'))
shutil.copy(os.path.join(ICI, 'patch584-port-quai.svg'), os.path.join(R, 'batiments', 'port-quai.svg'))

# 1. les aides, l'icône et la trace sur la carte
rep('app.js', "  BT_TRACES.centrale = [new Path2D(",
    "  BT_TRACES.port = [new Path2D('M12 3a2 2 0 1 1 0 4a2 2 0 1 1 0-4M12 7v14M8 11h8M5 14a7 7 0 0 0 14 0')];   // patch584\n  BT_TRACES.centrale = [new Path2D(")
rep('app.js', "function s3Art(){ return !!(BATIMENTS && BATIMENTS.artilleries_ouvertes); }", r"""function s3Art(){ return !!(BATIMENTS && BATIMENTS.artilleries_ouvertes); }
// patch584 : saison 4, les troupes et le Port (s4-5)
var ICONE_PORT = '<svg viewBox="0 0 24 24" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="5" r="2"/><path d="M12 7v14M8 11h8M5 14a7 7 0 0 0 14 0"/></g></svg>';
function s4Troupes(){ const T = BATIMENTS && BATIMENTS.troupes; return !!(T && T.actif); }
function s4TrR(k, d){ const T = BATIMENTS && BATIMENTS.troupes; return T && T[k] != null ? Number(T[k]) : d; }
function s4Port(){ return !!(BATIMENTS && BATIMENTS.ports_ouverts); }
function s4PortR(k, d){ const R = BATIMENTS && BATIMENTS.port_reglages; return R && R[k] != null ? R[k] : d; }
function s4TroupesDe(pop){ return Math.round((Number(pop) || 0) * s4TrR('pct', 0.01)); }
function s4TroupesMult(t){ return Math.min(s4TrR('max', 1.3), Math.max(s4TrR('min', 1), 1.1 + s4TrR('pente', 0.15) * Math.log10(Math.max(Number(t) || 0, 0.01) / s4TrR('median', 370)))); }
// mes troupes autour d'une de mes communes (elle comprise), comme le serveur
function s4TroupesAutour(code){
  const o = collectionMap.get(String(code));
  if(!o || o.lat == null) return 0;
  const r = s4TrR('rayon_km', 20);
  let pop = 0;
  for(const c of collectionMap.values()){
    if(c.lat == null) continue;
    if(String(o.dept).length === 3 ? c.dept === o.dept : distanceKm(Number(o.lat), Number(o.lon), Number(c.lat), Number(c.lon)) <= r) pop += Number(c.pop) || 0;
  }
  return Math.round(pop * s4TrR('pct', 0.01));
}
let S4_LITTORAL = null, s4LittoralCharge = null;
function s4Littoral(code){
  if(S4_LITTORAL) return S4_LITTORAL.has(String(code));
  if(!s4LittoralCharge && s4Port()){
    s4LittoralCharge = fetch('data/littoral.json?v=1').then(r => r.json()).then(l => {
      S4_LITTORAL = new Set(l);
      if(panneauCommune){ const a = panneauAncre; try{ ouvrirPanneau(panneauCommune, a ? a.x : 40, a ? a.y : 40); }catch(e){} }
    }).catch(() => { s4LittoralCharge = null; });
  }
  return false;
}
// la fiche : construire ou déplacer le Port (une de mes communes au bord de la mer)
function s4BoutonsPort(code, c){
  if(!s4Port() || !s4Littoral(code)) return [];
  const P = BATIMENTS.port, h = btReglage('construction_h', 6), nl = lingotsActuels();
  if(!P){
    const prix = s4PortR('prix', 20), a = btArme === code + '|port';
    const bloque = !mesFonderies().length ? 'Il te faut d’abord une Fonderie' : nl < prix ? `Il te faut ${prix} lingots (tu en as ${nl})` : '';
    return [`<button class="pc-action bt-action${a ? ' arme' : ''}" data-pc="bt-construire" data-bt="port" ${bloque ? 'disabled' : ''}>${ICONE_PORT}<span>${a ? `Confirmer : ${prix} lingots` : 'Construire le Port ici'}<small>${bloque || `Prêt dans ${h} h · un seul · <b class="bt-plus">tes troupes traversent la mer jusqu’à ${s4PortR('portee_km', 150)} km</b>`}</small></span><span class="prix">${prix} ${ICONE_LINGOT}</span></button>`];
  }
  if(P.code !== code && btPretDans(P) <= 0){
    const pd = s4PortR('deplacer_prix', 10), a = btArme === code + '|portdep';
    const bloque = nl < pd ? `Il te faut ${pd} lingots (tu en as ${nl})` : '';
    return [`<button class="pc-action bt-action${a ? ' arme' : ''}" data-pc="s4-port-dep" ${bloque ? 'disabled' : ''}>${ICONE_PORT}<span>${a ? `Confirmer : le Port de ${echapperHtml(P.nom)} vient ici` : 'Déplacer le Port ici'}<small>${bloque || `Prêt dans ${h} h · sans effet pendant le chantier`}</small></span><span class="prix">${pd} ${ICONE_LINGOT}</span></button>`];
  }
  return [];
}
// la fiche de la commune du Port
function s4EtatPort(code, c, mienne){
  if(!mienne || !s4Port()) return '';
  const P = BATIMENTS.port;
  if(!P || P.code !== code) return '';
  const pret = btPretDans(P) <= 0, po = Number(P.portee_km) || s4PortR('portee_km', 150);
  return `<div class="bt bt-port"><div class="bt-haut">${ICONE_PORT}Port <b>${pret ? `portée ${po} km par la mer` : (P.deplacee ? 'en route · ' : '') + 'prêt dans ' + formatDuree(btPretDans(P))}</b></div>
    <p class="bt-txt">Contre une commune du littoral à moins de ${po} km d’ici, tes troupes autour du Port (<b>${nbFr(s4TroupesAutour(code))}</b> à ${s4TrR('rayon_km', 20)} km) comptent comme si elles étaient à côté de la cible. Visible de tous. Si on te prend ${echapperHtml(c.nom)} ou qu’une bombe tombe ici, il est détruit.</p>
    ${pret ? '' : P.deplacee ? btDepAnnHtml(P, 'port') : btAnnulerHtml(code, 'port')}</div>`;
}
// QG › Bâtiments : le bloc du Port
function s4PortHtml(){
  if(!s4Port()) return '';
  const P = BATIMENTS.port, prix = s4PortR('prix', 20), po = Number(P && P.portee_km) || s4PortR('portee_km', 150);
  let corps;
  if(!P) corps = `<p class="gl-vide">${prix} lingots, une Fonderie demandée, sur une de tes communes au bord de la mer : ouvre-la sur la carte et choisis « Construire le Port ici ». Contre une commune du littoral à moins de ${po} km par la mer, tes troupes autour du Port comptent comme si elles étaient à côté de la cible. Visible de tous.</p>`;
  else {
    const pret = btPretDans(P) <= 0, a = btArme === P.code + '|annuler-port';
    const fin = pret ? '<span class="btl-etat ok">En service</span>'
      : P.deplacee ? `<span class="btl-etat cours">en route · ${formatDuree(btPretDans(P))}</span>${btDepAnnHtml(P, 'port')}`
      : `<button type="button" class="gl-r bt-ann${a ? ' arme' : ''}" data-bt-annuler="${echapperTexte(P.code)}" data-bt-type="port">${a ? 'Confirmer ?' : 'Annuler'}</button>`;
    const sous = pret ? `Portée ${po} km par la mer · ${nbFr(s4TroupesAutour(P.code))} troupes autour` : `Prêt dans ${formatDuree(btPretDans(P))}${P.deplacee ? '' : ` · ${prix} lingots rendus si tu annules`}`;
    corps = `<div class="btl"><span class="btl-ic">${ICONE_PORT}</span><span class="btl-t"><button type="button" class="btl-nom" data-voir-carte="${echapperTexte(P.code)}">${echapperTexte(P.nom)} (${echapperTexte(P.dept)})</button><small>${sous}</small></span>${fin}</div>
      ${pret ? `<p class="gl-vide">Pour le déplacer (${s4PortR('deplacer_prix', 10)} lingots) : ouvre une autre de tes communes au bord de la mer et choisis « Déplacer le Port ici ».</p>` : ''}`;
  }
  return `<div class="btl-titre">Port <em>${P ? 1 : 0} / 1</em></div>${corps}`;
}
// la feuille de siège : les troupes à la place du nombre de communes
function s4SiegeLigne(a, procheTxt, multTxt){
  if(!a.troupes_actives) return `<div class="sg-l"><span>Tes communes proches</span><span>${procheTxt} · ${multTxt}</span></div>`;
  const t = Math.round(Number(a.troupes) || 0), p = a.port, tp = p ? Math.round(Number(p.troupes) || 0) : 0, proches = Number(a.proches) || 0;
  const portGagne = p && tp > (proches > 0 ? t : -1);
  let h = `<div class="sg-l"><span>Tes troupes à ${s4TrR('rayon_km', 20)} km</span><span>${proches > 0 ? `<b>${nbFr(t)}</b>` : 'aucune commune'}${portGagne ? '' : ' · ' + multTxt}</span></div>`;
  if(p) h += `<div class="sg-l s4-port-sg"><span>${ICONE_PORT}Par ton Port</span><span>${echapperHtml(p.nom)} à ${p.km} km : <b>${nbFr(tp)}</b> troupes${portGagne ? ' · ' + multTxt : ''}</span></div>`;
  return h;
}""")

# 2. la fiche : la ligne Troupes, les boutons, l'état du Port ; le clic « déplacer »
rep('app.js', "  if(c.pop != null) lignes.push(['Population', nbFr(c.pop)]);",
    "  if(c.pop != null) lignes.push(['Population', nbFr(c.pop)]);\n  if(c.pop != null && typeof s4Troupes === 'function' && s4Troupes()) lignes.push(['Troupes', nbFr(s4TroupesDe(c.pop))]);   // patch584")
rep('app.js', "      if(bt.artillerie) t.push(bt.artillerie.pret ? 'Artillerie' : 'Artillerie en construction');   // patch456",
    "      if(bt.artillerie) t.push(bt.artillerie.pret ? 'Artillerie' : 'Artillerie en construction');   // patch456\n      if(bt.port) t.push(bt.port.pret ? 'Port' : 'Port en construction');   // patch584")
rep('app.js', "${typeof s3EtatFiche === 'function' ? s3EtatFiche(code, c, !!mienne) : ''}",
    "${typeof s3EtatFiche === 'function' ? s3EtatFiche(code, c, !!mienne) : ''}${typeof s4EtatPort === 'function' ? s4EtatPort(code, c, !!mienne) : ''}")
rep('app.js', "  if(typeof s3BoutonsBt === 'function') boutons.push(...s3BoutonsBt(code, c));   // patch456",
    "  if(typeof s3BoutonsBt === 'function') boutons.push(...s3BoutonsBt(code, c));   // patch456\n  if(typeof s4BoutonsPort === 'function') boutons.push(...s4BoutonsPort(code, c));   // patch584")
rep('app.js', """function s3ClicPanneau(quoi, code, b){
  const rouvrir = () => { const a = panneauAncre; ouvrirPanneau(code, a ? a.x : 40, a ? a.y : 40); };""", """function s3ClicPanneau(quoi, code, b){
  const rouvrir = () => { const a = panneauAncre; ouvrirPanneau(code, a ? a.x : 40, a ? a.y : 40); };
  if(quoi === 's4-port-dep'){   // patch584 : déplacer le Port, en deux temps
    if(btArme !== code + '|portdep'){ btArme = code + '|portdep'; rouvrir(); return true; }
    btArme = null; b.disabled = true;
    sb.rpc('port_deplacer', { p_vers: code }).then(async ({ error }) => {
      if(error) notifier({ type: 'erreur', titre: 'Port', texte: messageLisible(error.message) });
      else notifier({ type: 'succes', titre: 'Port en route', texte: `Prêt dans ${btReglage('construction_h', 6)} h.` });
      await chargerBatiments();
      if(panneauCommune === code) rouvrir();
    });
    return true;
  }""")

# 3. la feuille de siège
rep('app.js', "      <div class=\"sg-l\"><span>Tes communes proches</span><span>${procheTxt} · ${multTxt}</span></div>",
    "      ${typeof s4SiegeLigne === 'function' ? s4SiegeLigne(a, procheTxt, multTxt) : `<div class=\"sg-l\"><span>Tes communes proches</span><span>${procheTxt} · ${multTxt}</span></div>`}")
rep('app.js', """  if(!s3Art()) return '';
  const proches = Number(a.proches) || 0;
  if(a.artillerie){""", """  if(!s3Art()) return '';
  const proches = Number(a.proches) || 0;
  if(a.port) return '';   // patch584 : le Port fait mieux que l'Artillerie
  if(a.artillerie){""")
rep('app.js', "      <li><b>Tes dégâts</b> dépendent de tes communes à moins de 20 km (aucune : −20 %, une ou deux : −10 %, trois à cinq : normal, six ou plus : +10 %).",
    "      <li><b>Tes dégâts</b> ${typeof s4Troupes === 'function' && s4Troupes() ? `dépendent de tes troupes à moins de 20 km (1 % de la population de tes communes) : aucune commune −20 %, puis de normal à +30 % (370 troupes : +10 %) ; contre une commune du littoral, celles autour de ton Port comptent aussi.` : 'dépendent de tes communes à moins de 20 km (aucune : −20 %, une ou deux : −10 %, trois à cinq : normal, six ou plus : +10 %).'}")

# 4. QG › Bâtiments, Mon front, les listes de types
rep('app.js', "    ${typeof s3ArtillerieHtml === 'function' ? s3ArtillerieHtml() : ''}",
    "    ${typeof s3ArtillerieHtml === 'function' ? s3ArtillerieHtml() : ''}\n    ${typeof s4PortHtml === 'function' ? s4PortHtml() : ''}")
rep('app.js', "artillerie: 'Artillerie', centrale: 'Centrale de clan' };   // patch456\nfunction btPucesHtml(code){",
    "artillerie: 'Artillerie', centrale: 'Centrale de clan', port: 'Port' };   // patch456, patch584\nfunction btPucesHtml(code){")
rep('app.js', "artillerie: ICONE_ARTILLERIE, centrale: ICONE_CENTRALE };   // patch456\n  for(const t of ['forteresse', 'fonderie', 'banque', 'centre', 'radar', 'artillerie', 'centrale']){",
    "artillerie: ICONE_ARTILLERIE, centrale: ICONE_CENTRALE, port: ICONE_PORT };   // patch456, patch584\n  for(const t of ['forteresse', 'fonderie', 'banque', 'centre', 'radar', 'artillerie', 'centrale', 'port']){")
rep('app.js', "    const types = ['fonderie', 'forteresse', 'centre', 'banque', 'radar', 'artillerie', 'centrale'].filter(t => bt[t] && BT_TRACES[t]);   // patch456\n",
    "    const types = ['fonderie', 'forteresse', 'centre', 'banque', 'radar', 'artillerie', 'centrale', 'port'].filter(t => bt[t] && BT_TRACES[t]);   // patch456, patch584\n")
rep('app.js', "    const types = ['fonderie', 'forteresse', 'centre', 'banque', 'radar', 'artillerie', 'centrale'].filter(t => bt[t] && BT_TRACES[t]);   // patch456   // patch260, patch354, patch371",
    "    const types = ['fonderie', 'forteresse', 'centre', 'banque', 'radar', 'artillerie', 'centrale', 'port'].filter(t => bt[t] && BT_TRACES[t]);   // patch456, patch584   // patch260, patch354, patch371")
rep('app.js', "type === 'artillerie' ? 'Artillerie' : type === 'centrale' ? 'Centrale de clan' : 'Forteresse';",
    "type === 'artillerie' ? 'Artillerie' : type === 'centrale' ? 'Centrale de clan' : type === 'port' ? 'Port' : 'Forteresse';")
rep('app.js', "artillerie: ['canon'], centrale: ['turbine'] };", "artillerie: ['canon'], centrale: ['turbine'], port: ['quai'] };")
rep('app.js', "var BT_STYLE_NOMS = { canon: 'Canon',", "var BT_STYLE_NOMS = { quai: 'Quai', canon: 'Canon',")
rep('app.js', "const btFem = (type) => type !== 'centre' && type !== 'radar';", "const btFem = (type) => type !== 'centre' && type !== 'radar' && type !== 'port';")
rep('app.js', "  if(BATIMENTS.artillerie && BATIMENTS.artilleries_ouvertes) l.push(Object.assign({}, BATIMENTS.artillerie, { type: 'artillerie' }));   // patch456\n  return l;",
    "  if(BATIMENTS.artillerie && BATIMENTS.artilleries_ouvertes) l.push(Object.assign({}, BATIMENTS.artillerie, { type: 'artillerie' }));   // patch456\n  if(BATIMENTS.port && BATIMENTS.ports_ouverts) l.push(Object.assign({}, BATIMENTS.port, { type: 'port' }));   // patch584\n  return l;")
rep('app.js', "  if(type === 'centrale') return `${(S3C.centrale && S3C.centrale.part) || 8} énergie par jour pour chaque membre de son clan`;",
    "  if(type === 'centrale') return `${(S3C.centrale && S3C.centrale.part) || 8} énergie par jour pour chaque membre de son clan`;\n  if(type === 'port') return `Ses troupes traversent la mer : contre une commune du littoral à moins de ${s4PortR('portee_km', 150)} km, elles comptent comme si elles étaient à côté`;   // patch584")
rep('app.js', "  if(b.type === 'artillerie') return b.devoilee ? { t: 'Visible : elle a tiré', c: 'rouge' } : { t: 'Secrète', c: 'or' };   // patch456\n  if(b.type === 'radar')",
    "  if(b.type === 'artillerie') return b.devoilee ? { t: 'Visible : elle a tiré', c: 'rouge' } : { t: 'Secrète', c: 'or' };   // patch456\n  if(b.type === 'port') return { t: `Portée ${Number(b.portee_km) || s4PortR('portee_km', 150)} km`, c: 'ok' };   // patch584\n  if(b.type === 'radar')")
rep('app.js', "['artillerie', 'Artilleries'], ['centrale', 'Centrales']];", "['artillerie', 'Artilleries'], ['centrale', 'Centrales'], ['port', 'Ports']];")
rep('app.js', "radar: 'Radar', artillerie: 'Artillerie', centrale: 'Centrale de clan' }[x.t] || 'bâtiment';",
    "radar: 'Radar', artillerie: 'Artillerie', centrale: 'Centrale de clan', port: 'Port' }[x.t] || 'bâtiment';")
rep('app.js', "    if(x.t === 'artillerie') return '<b>ton Artillerie</b>';   // patch456",
    "    if(x.t === 'artillerie') return '<b>ton Artillerie</b>';   // patch456\n    if(x.t === 'port') return '<b>ton Port</b>';   // patch584")

# 5. les améliorations
rep('app.js', "const BTN_NOMS = { fonderie: 'la Fonderie', banque: 'la Banque', radar: 'le Radar', artillerie: 'l’Artillerie', forteresse: 'la Forteresse' };",
    "const BTN_NOMS = { fonderie: 'la Fonderie', banque: 'la Banque', radar: 'le Radar', artillerie: 'l’Artillerie', forteresse: 'la Forteresse', port: 'le Port' };")
rep('app.js', "  if(type === 'artillerie') return `portée <b>${e.suiv} km</b>`;", "  if(type === 'artillerie' || type === 'port') return `portée <b>${e.suiv} km</b>`;")
rep('app.js', "artillerie: 'km de portée', forteresse: 'km d’appui' }[type] || '';", "artillerie: 'km de portée', forteresse: 'km d’appui', port: 'km de portée' }[type] || '';")
rep('app.js', "['artillerie', typeof ICONE_ARTILLERIE !== 'undefined' ? ICONE_ARTILLERIE : ''], ['banque', ICONE_BANQUE]]",
    "['artillerie', typeof ICONE_ARTILLERIE !== 'undefined' ? ICONE_ARTILLERIE : ''], ['banque', ICONE_BANQUE], ['port', typeof ICONE_PORT !== 'undefined' ? ICONE_PORT : '']]")
rep('app.js', "  const b = (BATIMENTS && [BATIMENTS.banque, BATIMENTS.radar, BATIMENTS.artillerie, ...(BATIMENTS.fonderies || [])",
    "  const b = (BATIMENTS && [BATIMENTS.banque, BATIMENTS.radar, BATIMENTS.artillerie, BATIMENTS.port, ...(BATIMENTS.fonderies || [])")

# 6. l'état allumé ou éteint (règles), et la liste du littoral chargée d'avance
rep('app.js', "    document.body.classList.toggle('art-on', !!BATIMENTS.artilleries_ouvertes);   // patch457",
    "    document.body.classList.toggle('art-on', !!BATIMENTS.artilleries_ouvertes);   // patch457\n    document.body.classList.toggle('troupes-on', !!(BATIMENTS.troupes && BATIMENTS.troupes.actif));   // patch584\n    document.body.classList.toggle('port-on', !!BATIMENTS.ports_ouverts);\n    if(BATIMENTS.ports_ouverts && typeof s4Littoral === 'function') s4Littoral('');")
rep('style.css', 'body.missile-on #panel-regles [data-s3="missile"],',
    'body.troupes-on #panel-regles [data-s3="troupes"], body.port-on #panel-regles [data-s3="port"], body.missile-on #panel-regles [data-s3="missile"],')
rep('style.css', '.pc-actions .pc-action.s3-missile{ grid-column:1 / -1; }',
    """.pc-actions .pc-action.s3-missile{ grid-column:1 / -1; }
/* patch584 : les troupes et le Port */
.s4-avec-troupes{ display:none; }
body.troupes-on .s4-avec-troupes{ display:inline; }
body.troupes-on .s4-sans-troupes{ display:none; }
.sg-l.s4-port-sg svg, .bt-port .bt-haut svg{ width:15px; height:15px; vertical-align:-2px; margin-right:4px; color:#6EC3F0; }""")
rep('index.html', "<p><b>Tes dégâts</b> selon tes communes à moins de 20 km : aucune <b>× 0,8</b>, une ou deux <b>× 0,9</b>, trois à cinq <b>× 1</b>, six ou plus <b>× 1,1</b> ;",
    "<p><span class=\"s4-sans-troupes\"><b>Tes dégâts</b> selon tes communes à moins de 20 km : aucune <b>× 0,8</b>, une ou deux <b>× 0,9</b>, trois à cinq <b>× 1</b>, six ou plus <b>× 1,1</b> ;</span><span class=\"s4-avec-troupes\"><b>Tes dégâts</b> selon tes <b>troupes</b> à moins de 20 km (voir Troupes) : aucune commune <b>× 0,8</b>, sinon de <b>× 1</b> à <b>× 1,3</b> ;</span>")
rep('index.html', "            <p data-s3=\"missile\">",
    """            <p data-s3="troupes"><b>Troupes</b> : chaque commune donne <b>1 % de sa population</b> en troupes (Lyon 5 220, un village de 300 habitants 3). Tes dégâts ne dépendent plus du nombre de tes communes à moins de 20 km de ta cible, mais de leurs troupes : <b>× 1</b> avec 85 troupes, <b>× 1,1</b> avec 370, <b>× 1,2</b> avec 1 800, <b>× 1,3</b> au plus (8 000 et plus). Sans aucune commune à moins de 20 km : <b>× 0,8</b>, comme avant. La défense ne change pas.</p>
            <p data-s3="port"><b>Port</b> : avec une Fonderie, construis un <b>Port</b> sur une de tes communes au bord de la mer (20 lingots, un seul, prêt en 6 h). Contre une commune du littoral à moins de <b>150 km</b> par la mer, tes troupes autour du Port comptent comme si elles étaient à côté de la cible : la Corse, la Sardaigne, la Sicile, les Baléares, Malte deviennent attaquables de loin. Amélioré, il porte à <b>200 km</b> puis <b>300 km</b>. Visible de tous, soufflé par une bombe, détruit si on te prend sa commune. Le déplacer : 10 lingots, sur une autre de tes communes au bord de la mer, 6 h sans effet.</p>
            <p data-s3="missile">""")
print('patch584 terminé')
