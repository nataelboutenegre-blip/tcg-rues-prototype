// Maquette « Offensives » (13/12/2026, version 2 : mises et jauge à double sens) : des calques dessinés par-dessus le vrai jeu, pour l'aperçu seulement.
window.AF = (() => {
  const OR = '#F0B429', NUIT = '#0A1428', ROUGE = '#F0606A';
  let cibles = [], menaces = [], mes = [], mises = [], KMu = 1;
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
    mises = mes.slice().sort((a, b) => km(a, cibles[0]) - km(b, cibles[0])).slice(0, cibles.length);
    return [cibles.map(c => c.nom), mises.map(c => c.nom), menaces.map(c => c.nom), bord.length];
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

  const BLEU = '#7FD0FF';
  // la jauge à double sens : à droite ce que je prends, à gauche ce qu'on me prend
  const jauge2 = (g, d, tg, td) => `<div style="position:relative;height:11px;border-radius:6px;background:rgba(255,255,255,.13);overflow:hidden;margin-top:8px">
      <div style="position:absolute;right:50%;width:${g / 2}%;top:0;bottom:0;background:${ROUGE}"></div><div style="position:absolute;left:50%;width:${d / 2}%;top:0;bottom:0;background:${OR}"></div>
      <div style="position:absolute;left:50%;top:0;bottom:0;width:2px;margin-left:-1px;background:#EAF1FB"></div></div>
    <div style="display:flex;justify-content:space-between;font-size:11.5px;margin-top:4px"><span style="color:${g ? ROUGE : '#7F92AE'}">◀ ${tg}</span><span style="color:${d ? OR : '#7F92AE'}">${td} ▶</span></div>`;
  const etiquette = (c, t, coul) => { const [x, y] = centre(c), w = t.length * 6.3 + 12; return `<rect x="${x - w / 2}" y="${y - 9}" width="${w}" height="18" rx="9" fill="${NUIT}" stroke="${coul}" stroke-width="1.6"/><text x="${x}" y="${y + 4}" text-anchor="middle" font-size="10.5" font-weight="800" fill="${coul}" font-family="Inter,system-ui,sans-serif" letter-spacing=".04em">${t}</text>`; };
  const enJeu = (l, fort) => l.map(c => `<path d="${chemin(c)}" fill="rgba(127,208,255,${fort ? .28 : .12})" stroke="${BLEU}" stroke-width="2.2" stroke-dasharray="3 4" stroke-linejoin="round"/>`).join('') + l.map(c => etiquette(c, 'EN JEU', BLEU)).join('');
  const puces = (l, coul) => `<div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:5px">${l.map(n => `<span style="border:1.4px solid ${coul};border-radius:10px;padding:3px 9px;font-size:12.5px;color:#EAF1FB">${n}</span>`).join('')}</div>`;
  const note = (t) => `<div style="font-size:12.5px;color:#9FB2CE;margin-top:6px;line-height:1.35">${t}</div>`;

  // 1. j'ouvre une offensive : les communes visées, et ce que je mets en jeu en face
  function choix(){
    const tout = cibles.map(chemin).join(''), n = cibles.length;
    calque(`<path d="${tout}" fill="${OR}" opacity=".5" filter="url(#afG)"/>` +
      cibles.map(c => `<path d="${chemin(c)}" fill="url(#afH)" stroke="${OR}" stroke-width="2.6" stroke-dasharray="7 5" stroke-linejoin="round"/>`).join('') +
      enJeu(mises, true) + cibles.map((c, i) => pastille(c, i + 1)).join(''),
      feuille(titre('Ouvrir une offensive') +
        `<div style="font-size:13px;color:#9FB2CE;margin:2px 0 6px">2 à 5 communes du même joueur, qui se touchent.</div>` +
        cibles.map((c, i) => ligne(`<b style="color:${OR}">${i + 1}</b> · ${c.nom}`, ['55', '55', '65', '55'][i] + ' pts')).join('') +
        `<div style="border-top:1px solid rgba(255,255,255,.12);margin:7px 0 6px"></div>` +
        `<div style="font-size:13px;color:${BLEU};font-weight:700">Tu mises autant que tu vises</div>` + puces(mises.map(c => c.nom), BLEU) +
        note(`Tes ${n} communes les plus proches. Si Vortex vide ta jauge, il peut te les prendre.`) +
        `<div style="border-top:1px solid rgba(255,255,255,.12);margin:8px 0 4px"></div>` +
        ligne(`Pose ${n} ⚡ + 1re vague 10 ⚡`, (n + 10) + ' ⚡') +
        bouton(`Lancer l'offensive · ${n + 10} ⚡`)));
    return 1;
  }
  // 2. l'offensive avance : la jauge est de mon côté
  function avance(){
    const [a, b, ...reste] = cibles, n = cibles.length;
    calque(`<path d="${[b, ...reste].map(chemin).join('')}" fill="${OR}" opacity=".45" filter="url(#afG)"/>` +
      `<path d="${chemin(a)}" fill="rgba(240,180,41,.62)" stroke="${OR}" stroke-width="2.6" stroke-linejoin="round"/>` +
      `<path d="${chemin(b)}" fill="url(#afH)" stroke="${OR}" stroke-width="3" stroke-linejoin="round"/>` +
      reste.map(x => `<path d="${chemin(x)}" fill="rgba(240,180,41,.08)" stroke="${OR}" stroke-width="2.2" stroke-dasharray="6 5" stroke-linejoin="round"/>`).join('') +
      enJeu(mises, false) + fleche(a, b, OR, 'afP') +
      pastille(a, '✓', '#2BD48B') + pastille(b, 2) + reste.map((x, i) => pastille(x, i + 3, NUIT, OR)).join(''),
      bandeau(`<div style="display:flex;justify-content:space-between;align-items:baseline">${titre('⚔️ Ton offensive')}<b style="font-size:13px;color:#EAF1FB">1 / ${n} · élan +5 %</b></div>` +
        jauge2(0, 62, 'il te prend', `${b.nom} 34 / 55`), 'rgba(240,180,41,.55)') +
      feuille(ligne('Énergie en attente', '9 ⚡') + ligne(`${b.nom} tombe dans`, '≈ 12 min') + ligne('En jeu de ton côté', n + ' communes') + bouton('Envoyer une vague · 6 ⚡')));
    return 1;
  }
  // 3. l'offensive se retourne : il a vidé ma jauge et pousse sur ma première commune mise en jeu
  function retournee(){
    const [a, b, ...reste] = cibles, n = cibles.length, m = mises[0];
    calque(`<path d="${chemin(m)}" fill="${ROUGE}" opacity=".5" filter="url(#afG)"/>` +
      `<path d="${chemin(a)}" fill="rgba(240,180,41,.62)" stroke="${OR}" stroke-width="2.6" stroke-linejoin="round"/>` +
      [b, ...reste].map(x => `<path d="${chemin(x)}" fill="rgba(240,180,41,.08)" stroke="${OR}" stroke-width="2.2" stroke-dasharray="6 5" stroke-linejoin="round"/>`).join('') +
      enJeu(mises.slice(1), false) +
      `<path d="${chemin(m)}" fill="url(#afR)" stroke="${ROUGE}" stroke-width="3" stroke-linejoin="round"/>` +
      fleche(b, m, ROUGE, 'afPr') +
      pastille(a, '✓', '#2BD48B') + pastille(b, 2, NUIT, OR) + reste.map((x, i) => pastille(x, i + 3, NUIT, OR)).join('') + pastille(m, '!', ROUGE, '#fff'),
      bandeau(`<div style="display:flex;justify-content:space-between;align-items:baseline">${titre('💥 Contre-offensive', ROUGE)}<b style="font-size:13px;color:#EAF1FB">1 / ${n}</b></div>` +
        `<div style="font-size:13px;color:#C9D6EA;margin-top:2px"><b>Vortex</b> a vidé ta jauge et pousse sur <b>${m.nom}</b>.</div>` +
        jauge2(45, 0, `${m.nom} 25 / 55`, 'tu lui prends'), 'rgba(240,96,106,.6)') +
      feuille(ligne(`${m.nom} tombe dans`, '≈ 9 min') + note('Ta vague le repousse d\'abord. Ce qui dépasse repart à l\'attaque.') +
        bouton('Repousser · 6 ⚡', ROUGE) + `<div style="margin-top:8px;border:1.5px solid rgba(255,255,255,.14);border-radius:12px;padding:8px;text-align:center;font-size:12.5px;color:#7F92AE">Dissoudre : impossible tant qu'il pousse</div>`));
    return 1;
  }
  function relief(){ return 0; }
  function defense(){ return 0; }
  function flechesRelief(){ return 0; }

  // QG : la carte de mon offensive dans « Mon front », et l'offensive contre moi dans « Défendre »
  function carteQG(rouge, nMises){
    document.querySelectorAll('.af').forEach(e => e.remove());
    const coul = rouge ? ROUGE : OR, bord = rouge ? 'rgba(240,96,106,.6)' : 'rgba(240,180,41,.55)';
    const d = document.createElement('div'); d.className = 'af';
    d.style.cssText = `margin:12px 0 14px;background:rgba(10,20,40,.96);border:1.5px solid ${bord};border-radius:18px;padding:14px 16px 16px;color:#EAF1FB;font-family:Inter,system-ui,sans-serif;box-shadow:0 10px 30px rgba(0,0,0,.45)`;
    const etape = (n, nom, etat, c) => `<div style="display:flex;align-items:center;gap:10px;padding:5px 0;font-size:13.5px"><span style="width:22px;height:22px;border-radius:50%;background:${c};color:${NUIT};font:800 13px 'Big Shoulders Display',Impact,sans-serif;display:flex;align-items:center;justify-content:center">${n}</span><span style="flex:1;color:#EAF1FB">${nom}</span><span style="color:#9FB2CE">${etat}</span></div>`;
    const petit = (t) => `<div style="flex:1;border:1.5px solid rgba(255,255,255,.22);border-radius:12px;padding:9px 6px;text-align:center;font:800 14px 'Big Shoulders Display',Impact,sans-serif;letter-spacing:.04em;text-transform:uppercase;color:#EAF1FB">${t}</div>`;
    const sous = (t, c) => `<div style="border-top:1px solid rgba(255,255,255,.12);margin:8px 0 0;padding-top:8px;font-size:13px;font-weight:700;color:${c}">${t}</div>`;
    d.innerHTML = rouge
      ? `<div style="display:flex;justify-content:space-between;align-items:baseline">${titre('🛡️ Offensive contre toi', ROUGE)}<b style="font-size:13px">0 / 3</b></div>
         <div style="font-size:13px;color:#C9D6EA;margin-top:2px"><b>Vortex</b> · lancée à 17 h 42</div>${jauge2(51, 0, 'Castagniers 28 / 55', 'tu lui prends')}
         <div style="height:4px"></div>
         ${etape(1, 'Castagniers', 'tombe dans ≈ 14 min', ROUGE)}${etape(2, 'Aspremont', 'ensuite · garnison 6 🛡️', 'rgba(240,96,106,.45)')}${etape(3, 'Carros', 'ensuite', 'rgba(240,96,106,.45)')}
         ${sous('Si tu vides sa jauge, tu peux lui prendre', OR)}${puces(['Gilette', 'Bonson', 'Revest-les-Roches'], OR)}
         ${bouton('Renforcer Castagniers · 6 ⚡', ROUGE)}<div style="display:flex;gap:8px;margin-top:8px">${petit('Voir sur la carte')}${petit('Poser une garnison')}</div>`
      : `<div style="display:flex;justify-content:space-between;align-items:baseline">${titre('⚔️ Ton offensive')}<b style="font-size:13px">1 / 3 · élan +5 %</b></div>
         ${jauge2(0, 62, 'il te prend', 'Saint-Martin-du-Var 34 / 55')}
         <div style="font-size:12.5px;color:#9FB2CE;margin:5px 0 4px">contre <b style="color:#EAF1FB">Vortex</b> · 9 ⚡ en attente</div>
         ${etape('✓', 'Saint-Blaise', 'prise à 17 h 31', '#2BD48B')}${etape(2, 'Saint-Martin-du-Var', 'tombe dans ≈ 12 min', OR)}${etape(3, 'La Roquette-sur-Var', 'ensuite', 'rgba(240,180,41,.4)')}
         ${sous('Tu as mis en jeu', BLEU)}${puces(nMises || ['—'], BLEU)}
         ${bouton('Envoyer une vague · 6 ⚡')}<div style="display:flex;gap:8px;margin-top:8px">${petit('Voir sur la carte')}${petit('Dissoudre')}</div>`;
    // posée au-dessus du premier bloc large de l'écran (les barres de volets existent en double, dont une cachée)
    document.body.appendChild(d); window.scrollTo(0, 0);
    let x = document.elementFromPoint(215, 300), n = 0;
    while(x && x.parentElement && n++ < 12){ const p = x.parentElement; const larges = [...p.children].filter(c => c !== d && c.getBoundingClientRect().width > 300 && c.getBoundingClientRect().height > 30); if(x.getBoundingClientRect().width > 300 && larges.length >= 3) break; x = p; }
    if(x && x.parentElement){ x.parentElement.insertBefore(d, x); d.style.margin = '0 0 14px'; }
    const r = d.getBoundingClientRect(); return [x && (x.id || x.className), Math.round(r.top), Math.round(r.width)];
  }
  return { prep, choix, avance, retournee, defense, relief, flechesRelief, vider, carteQG };
})();
