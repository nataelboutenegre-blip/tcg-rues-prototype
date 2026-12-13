// Maquette « Fronts » (13/12/2026) : des calques dessinés par-dessus le vrai jeu, pour l'aperçu seulement.
window.AF = (() => {
  const OR = '#F0B429', NUIT = '#0A1428', ROUGE = '#F0606A';
  let cibles = [], menaces = [], mes = [], KMu = 1;
  const km = (a, b) => Math.hypot(a.x - b.x, a.y - b.y) * KMu;
  function prep(noms){
    KMu = 111.19 / (Math.abs(project(44, 7).y - project(43, 7).y) * MAP_H);
    const d = territoiresVisiblesCache();
    mes = d.liste.filter(c => c.joueur === ID_MOI);
    const autres = d.liste.filter(c => c.joueur !== ID_MOI).map(c => [c, Math.min(...mes.map(m => km(c, m)))]);
    const bord = autres.filter(p => p[1] < 4.5).map(p => p[0]);
    // la graine : une commune du bord, au nord-est ; puis ses trois plus proches voisines du bord
    const graine = bord.slice().sort((a, b) => (a.y - a.x * .4) - (b.y - b.x * .4))[Math.floor(bord.length * .25)];
    cibles = bord.slice().sort((a, b) => km(a, graine) - km(b, graine)).slice(0, 4);
    if(noms){ const t = noms.map(n => d.liste.find(c => c.nom === n && c.joueur !== ID_MOI)).filter(Boolean); if(t.length >= 3) cibles = t; }
    menaces = mes.slice().sort((a, b) => km(a, cibles[1]) - km(b, cibles[1])).slice(0, 3);
    return [cibles.map(c => c.nom), menaces.map(c => c.nom), bord.length];
  }
  function ecran(X, Y){
    if(window.R3 && R3.actif){ const p = R3.carteVersEcran(X, Y); return Array.isArray(p) ? p : [p.x, p.y]; }
    const ech = echelleCarte() * mapZoom; return [X * ech + mapPanX, Y * ech + mapPanY];
  }
  function anneaux(c){
    const ct = CONTOURS.get(c.dept); const poly = ct && ct !== 'erreur' ? ct[c.code] : null;
    if(!poly) return [];
    return poly.map(r => r.map(([lon, lat]) => { const p = project(lat, lon); return ecran(p.x * MAP_W, p.y * MAP_H); }));
  }
  const chemin = (c) => anneaux(c).map(r => 'M' + r.map(p => p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join('L') + 'Z').join('');
  const centre = (c) => ecran(c.x, c.y);
  function vider(){ document.querySelectorAll('.af').forEach(e => e.remove()); }
  function calque(svg, html){
    vider();
    const w = document.getElementById('mapWrap'), r = w.getBoundingClientRect();
    const s = document.createElement('div'); s.className = 'af';
    s.style.cssText = 'position:absolute;inset:0;z-index:40;pointer-events:none;font-family:Inter,system-ui,sans-serif;';
    s.innerHTML = `<svg width="${r.width}" height="${r.height}" style="position:absolute;inset:0;overflow:visible">
      <defs>
        <pattern id="afH" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="9" height="9" fill="rgba(240,180,41,.20)"/><rect width="4" height="9" fill="rgba(240,180,41,.55)"/></pattern>
        <pattern id="afR" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="9" height="9" fill="rgba(240,96,106,.16)"/><rect width="4" height="9" fill="rgba(240,96,106,.5)"/></pattern>
        <marker id="afP" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10z" fill="${OR}"/></marker>
        <marker id="afPr" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10z" fill="${ROUGE}"/></marker>
        <filter id="afG" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="5"/></filter>
      </defs>${svg}</svg>${html}`;
    w.appendChild(s);
  }
  const pastille = (c, t, coul = OR, txt = NUIT) => { const [x, y] = centre(c); return `<circle cx="${x}" cy="${y}" r="13" fill="${coul}" stroke="${NUIT}" stroke-width="2.5"/><text x="${x}" y="${y + 5}" text-anchor="middle" font-size="15" font-weight="800" fill="${txt}" font-family="'Big Shoulders Display',Impact,sans-serif">${t}</text>`; };
  const fleche = (a, b, coul, m) => { const [x1, y1] = centre(a), [x2, y2] = centre(b), dx = x2 - x1, dy = y2 - y1, l = Math.hypot(dx, dy) || 1, ux = dx / l, uy = dy / l;
    const mx = (x1 + x2) / 2 - uy * l * .18, my = (y1 + y2) / 2 + ux * l * .18, ex = x2 - ux * 18, ey = y2 - uy * 18;
    return `<path d="M${x1} ${y1}Q${mx} ${my} ${ex} ${ey}" fill="none" stroke="${NUIT}" stroke-width="7" stroke-linecap="round" opacity=".75"/><path d="M${x1} ${y1}Q${mx} ${my} ${ex} ${ey}" fill="none" stroke="${coul}" stroke-width="3.4" stroke-linecap="round" marker-end="url(#${m})"/>`; };
  const proche = (c) => mes.slice().sort((a, b) => km(a, c) - km(b, c))[0];
  const feuille = (h) => `<div style="position:absolute;left:10px;right:10px;bottom:12px;background:rgba(10,20,40,.96);border:1.5px solid rgba(240,180,41,.55);border-radius:18px;padding:14px 16px 16px;color:#EAF1FB;box-shadow:0 12px 40px rgba(0,0,0,.6)">${h}</div>`;
  const bandeau = (h, coul) => `<div style="position:absolute;left:10px;right:10px;top:62px;background:rgba(10,20,40,.95);border:1.5px solid ${coul};border-radius:14px;padding:10px 14px;color:#EAF1FB;box-shadow:0 8px 26px rgba(0,0,0,.55)">${h}</div>`;
  const titre = (t, coul = OR) => `<div style="font:800 21px 'Big Shoulders Display',Impact,sans-serif;letter-spacing:.04em;text-transform:uppercase;color:${coul}">${t}</div>`;
  const ligne = (g, d) => `<div style="display:flex;justify-content:space-between;font-size:13.5px;padding:3px 0;color:#C9D6EA"><span>${g}</span><b style="color:#EAF1FB">${d}</b></div>`;
  const bouton = (t, coul = OR) => `<div style="margin-top:10px;background:${coul};color:${NUIT};font:800 17px 'Big Shoulders Display',Impact,sans-serif;letter-spacing:.05em;text-transform:uppercase;text-align:center;border-radius:12px;padding:11px">${t}</div>`;
  const jauge = (p, coul = OR) => `<div style="height:9px;border-radius:5px;background:rgba(255,255,255,.12);overflow:hidden;margin-top:7px"><div style="width:${p}%;height:100%;background:${coul}"></div></div>`;

  // 1. je choisis mon front : quatre communes qui se touchent
  function choix(){
    const tout = cibles.map(chemin).join('');
    calque(`<path d="${tout}" fill="${OR}" opacity=".5" filter="url(#afG)"/>` +
      cibles.map(c => `<path d="${chemin(c)}" fill="url(#afH)" stroke="${OR}" stroke-width="2.6" stroke-dasharray="7 5" stroke-linejoin="round"/>`).join('') +
      cibles.map((c, i) => pastille(c, i + 1)).join(''),
      feuille(titre('Ouvrir un front') +
        `<div style="font-size:13px;color:#9FB2CE;margin:2px 0 8px">Touche jusqu'à 5 communes ennemies qui se touchent.</div>` +
        cibles.map((c, i) => ligne(`<b style="color:${OR}">${i + 1}</b> · ${c.nom}`, ['55', '55', '65', '55'][i] + ' pts')).join('') +
        `<div style="border-top:1px solid rgba(255,255,255,.12);margin:7px 0 4px"></div>` +
        ligne('Résistance du front', '230 pts') + ligne('Énergie (dont +15 % de front)', '22 ⚡') + ligne('Au plus tôt', '≈ 35 min') +
        bouton('Lancer l\'offensive · 22 ⚡')));
    return 1;
  }
  // 2. le front avance : une seule jauge, les communes tombent l'une après l'autre
  function avance(){
    const [a, b, c, d] = cibles;
    calque(`<path d="${[b, c, d].map(chemin).join('')}" fill="${OR}" opacity=".45" filter="url(#afG)"/>` +
      `<path d="${chemin(a)}" fill="rgba(240,180,41,.62)" stroke="${OR}" stroke-width="2.6" stroke-linejoin="round"/>` +
      `<path d="${chemin(b)}" fill="url(#afH)" stroke="${OR}" stroke-width="3" stroke-linejoin="round"/>` +
      [c, d].map(x => `<path d="${chemin(x)}" fill="rgba(240,180,41,.08)" stroke="${OR}" stroke-width="2.2" stroke-dasharray="6 5" stroke-linejoin="round"/>`).join('') +
      fleche(proche(b), b, OR, 'afP') + fleche(a, c, OR, 'afP') +
      pastille(a, '✓', '#2BD48B') + pastille(b, 2) + pastille(c, 3, NUIT, OR) + pastille(d, 4, NUIT, OR),
      bandeau(`<div style="display:flex;justify-content:space-between;align-items:baseline">${titre('⚔️ Front de ' + a.nom)}<b style="font-size:13px;color:#EAF1FB">1 / 4</b></div>` +
        jauge(41) + `<div style="display:flex;justify-content:space-between;font-size:12.5px;color:#9FB2CE;margin-top:5px"><span>${b.nom} tombe dans ≈ 12 min</span><span>94 / 230</span></div>`, 'rgba(240,180,41,.55)') +
      feuille(ligne('Vague en attente', '9 ⚡') + ligne('Défenseur', 'a renforcé 1 fois') + bouton('Envoyer une vague sur le front · 6 ⚡')));
    return 1;
  }
  // 3. vu par le défenseur : une seule alerte, un seul bouton
  function defense(){
    const att = cibles[1];
    calque(`<path d="${menaces.map(chemin).join('')}" fill="${ROUGE}" opacity=".4" filter="url(#afG)"/>` +
      menaces.map(c => `<path d="${chemin(c)}" fill="url(#afR)" stroke="${ROUGE}" stroke-width="2.6" stroke-linejoin="round"/>`).join('') +
      menaces.map(c => fleche(att, c, ROUGE, 'afPr')).join('') + menaces.map((c, i) => pastille(c, i + 1, ROUGE, '#fff')).join(''),
      bandeau(titre('🛡️ Un front contre toi', ROUGE) + `<div style="font-size:13px;color:#C9D6EA;margin-top:2px"><b>Vortex</b> attaque ${menaces.length} de tes communes d'un coup.</div>` + jauge(28, ROUGE) +
        `<div style="font-size:12.5px;color:#9FB2CE;margin-top:5px">${menaces[0].nom} tombe en premier, dans ≈ 40 min</div>`, 'rgba(240,96,106,.6)') +
      feuille(ligne('Renforcer tient tout le front', '−25 % sur sa jauge') + ligne('Garnison sur une commune', 'le front s\'arrête devant') + bouton('Renforcer le front · 6 ⚡', ROUGE)));
    return 1;
  }
  // 4. en relief : les flèches du jeu (déjà en ligne) et les communes du front
  function relief(){
    const [a, b, c, d] = cibles;
    calque(cibles.map((x, i) => `<path d="${chemin(x)}" fill="${i ? 'rgba(240,180,41,.22)' : 'rgba(240,180,41,.5)'}" stroke="${OR}" stroke-width="2.2" ${i > 1 ? 'stroke-dasharray="6 5"' : ''} stroke-linejoin="round"/>`).join('') +
      pastille(a, '✓', '#2BD48B') + pastille(b, 2) + pastille(c, 3, NUIT, OR) + pastille(d, 4, NUIT, OR),
      bandeau(`<div style="display:flex;justify-content:space-between;align-items:baseline">${titre('⚔️ Front de ' + a.nom)}<b style="font-size:13px;color:#EAF1FB">1 / 4</b></div>` + jauge(41), 'rgba(240,180,41,.55)'));
    return 1;
  }
  function flechesRelief(){ sgMes = cibles.slice(1).map((c, i) => ({ commune: c.code, resistance: 55, degats: 20 })); sgMenaces = []; R3.demander(); return sgMes.length; }

  // QG : la carte du front en cours, au-dessus des sièges ; et le front contre moi dans Défendre
  function carteQG(rouge){
    document.querySelectorAll('.af').forEach(e => e.remove());
    const coul = rouge ? ROUGE : OR, bord = rouge ? 'rgba(240,96,106,.6)' : 'rgba(240,180,41,.55)';
    const d = document.createElement('div'); d.className = 'af';
    d.style.cssText = `margin:12px 0 14px;background:rgba(10,20,40,.96);border:1.5px solid ${bord};border-radius:18px;padding:14px 16px 16px;color:#EAF1FB;font-family:Inter,system-ui,sans-serif;box-shadow:0 10px 30px rgba(0,0,0,.45)`;
    const etape = (n, nom, etat, c) => `<div style="display:flex;align-items:center;gap:10px;padding:5px 0;font-size:13.5px"><span style="width:22px;height:22px;border-radius:50%;background:${c};color:${NUIT};font:800 13px 'Big Shoulders Display',Impact,sans-serif;display:flex;align-items:center;justify-content:center">${n}</span><span style="flex:1;color:#EAF1FB">${nom}</span><span style="color:#9FB2CE">${etat}</span></div>`;
    const petit = (t) => `<div style="flex:1;border:1.5px solid rgba(255,255,255,.22);border-radius:12px;padding:9px 6px;text-align:center;font:800 14px 'Big Shoulders Display',Impact,sans-serif;letter-spacing:.04em;text-transform:uppercase;color:#EAF1FB">${t}</div>`;
    d.innerHTML = rouge
      ? `<div style="display:flex;justify-content:space-between;align-items:baseline">${titre('🛡️ Offensive contre toi', ROUGE)}<b style="font-size:13px">0 / 3</b></div>
         <div style="font-size:13px;color:#C9D6EA;margin-top:2px"><b>Vortex</b> · lancé à 17 h 42</div>${jauge(28, ROUGE)}
         <div style="font-size:12.5px;color:#9FB2CE;margin:5px 0 6px">52 / 185 · Castagniers tombe en premier, dans ≈ 40 min</div>
         ${etape(1, 'Castagniers', 'attaquée', ROUGE)}${etape(2, 'Aspremont', 'ensuite · garnison 6 🛡️', 'rgba(240,96,106,.45)')}${etape(3, 'Carros', 'ensuite', 'rgba(240,96,106,.45)')}
         ${bouton('Renforcer Castagniers · 6 ⚡', ROUGE)}<div style="display:flex;gap:8px;margin-top:8px">${petit('Voir sur la carte')}${petit('Poser une garnison')}</div>`
      : `<div style="display:flex;justify-content:space-between;align-items:baseline">${titre('⚔️ Ton offensive · Saint-Blaise')}<b style="font-size:13px">1 / 4</b></div>
         ${jauge(41)}<div style="font-size:12.5px;color:#9FB2CE;margin:5px 0 6px">94 / 230 · élan +5 % · réserve 9 ⚡</div>
         ${etape('✓', 'Saint-Blaise', 'prise à 17 h 31', '#2BD48B')}${etape(2, 'Saint-Martin-du-Var', 'tombe dans ≈ 12 min', OR)}${etape(3, 'La Roquette-sur-Var', 'ensuite', 'rgba(240,180,41,.4)')}${etape(4, 'Le Broc', 'ensuite', 'rgba(240,180,41,.4)')}
         ${bouton('Envoyer une vague · 6 ⚡')}<div style="display:flex;gap:8px;margin-top:8px">${petit('Voir sur la carte')}${petit('Dissoudre')}</div>`;
    const v = [...document.querySelectorAll('[data-volet="defense"]')].find(e => e.offsetParent).parentNode; v.after(d);
    d.scrollIntoView({ block: 'start' }); window.scrollBy(0, -130);
    return 1;
  }
  return { prep, choix, avance, defense, relief, flechesRelief, vider, carteQG };
})();
