# patch577 : saison 4, les nouveautés de la carte (toutes derrière SAISON4, donc éteintes jusqu'au jour J ; ?saison4=test)
#  1. de loin, les noms des pays ; les régions en zoomant
#  2. la carte s'ouvre cadrée sur le territoire du joueur ; bouton « Europe » / « Chez moi »
#  3. sur téléphone, le cadre de la carte garde la hauteur d'avant (la carte à neuf pays est plus large que haute)
#  4. l'onglet « France » de la carte du Front devient « Europe »
#  6. les capitales marquées d'une couronne (la règle d'objectif de clan viendra à part)
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait ({a[:50]!r})'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:80]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok ({a[:50]!r})')
def entre(f, debut, fin, nouveau):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if nouveau in t: print(f'{f} : déjà fait ({debut[:40]!r})'); return
    assert t.count(debut) == 1 and t.count(fin) >= 1, (debut, t.count(debut), t.count(fin))
    a = t.index(debut); b = t.index(fin, a)
    open(p, 'w', encoding='utf-8').write(t[:a] + nouveau + t[b:]); print(f'{f} : ok ({debut[:40]!r})')
A = 'app.js'

rep(A, "const S4_ORDRE = ['IT', 'DE', 'NL', 'PT'];\n", """const S4_ORDRE = ['IT', 'DE', 'NL', 'PT'];
// patch577 : les noms de pays affichés de loin (latitude, longitude), les îles qui gardent leur nom, les capitales
const S4_PAYS_CARTE = [['FRANCE', 46.6, 2.4], ['ESPAGNE', 40.0, -3.6], ['ITALIE', 43.0, 12.3], ['ALLEMAGNE', 51.0, 10.2], ['PORTUGAL', 39.6, -8.1],
  ['PAYS-BAS', 52.3, 5.6], ['BELGIQUE', 50.6, 4.6], ['SUISSE', 46.8, 8.2], ['LUX.', 49.7, 6.1]];
const S4_ILES_CARTE = ['CORSE', 'SARDAIGNE', 'SICILE', 'ÎLES BALÉARES', 'CANARIES', 'AÇORES', 'MADÈRE'];
const S4_CAPITALES = [['Paris', 48.8566, 2.3522], ['Madrid', 40.4168, -3.7038], ['Rome', 41.9028, 12.4964], ['Berlin', 52.52, 13.405], ['Lisbonne', 38.7223, -9.1393],
  ['Amsterdam', 52.3676, 4.9041], ['Bruxelles', 50.8467, 4.3525], ['Berne', 46.948, 7.4474], ['Luxembourg', 49.6116, 6.1319]];
let s4CadreFait = false, s4VueCadree = false;
""")

# 3. le cadre
rep(A, "  wrap.style.height = (finalWidth / ratio) + 'px';",
"""  // patch577 : la carte à neuf pays est plus large que haute ; le cadre garde la hauteur d'avant, la carte s'y centre
  wrap.style.height = (SAISON4 ? Math.min(availHeightPx, Math.max(finalWidth / ratio, finalWidth / 0.97)) : finalWidth / ratio) + 'px';""")

# 4. l'onglet
rep(A, "[['france', 'France'], ['outremer', 'Outre-mer']]", "[['france', SAISON4 ? 'Europe' : 'France'], ['outremer', 'Outre-mer']]")

# 1. les noms des pays
rep(A, "  CV.frontieres = { fDept, fReg, etiquettes };",
"""  // patch577 : de loin, les noms des pays (et des îles) ; les régions prennent le relais en zoomant
  const etiquettesPays = !SAISON4 ? null : S4_PAYS_CARTE.map(([nom, lat, lon]) => { const p = project(lat, lon); return { nom, x: p.x * MAP_W, y: p.y * MAP_H }; })
    .concat(etiquettes.filter(e => S4_ILES_CARTE.includes(e.nom)));
  CV.frontieres = { fDept, fReg, etiquettes, etiquettesPays };""")
entre(A, "  ctx.globalAlpha = opacite;\n  const poses = [];\n", "  const s3 = SUISSE ? cheminsFondS3() : null;   // patch331 : les voisins, éteints",
"""  // patch577 : les pays jusqu'à un zoom de 1,25, fondu avec les régions jusqu'à 1,7
  const loin = f.etiquettesPays ? (mapZoom <= 1.25 ? 1 : mapZoom >= 1.7 ? 0 : (1.7 - mapZoom) / 0.45) : 0;
  const poses = [];
  for(const [liste, alpha] of [[f.etiquettesPays || [], opacite * loin], [f.etiquettes, opacite * (1 - loin)]]){
    if(alpha <= 0.02) continue;
    ctx.globalAlpha = alpha;
    for(const e of liste){
      const x = e.x * ech + mapPanX * CV.dpr, y = e.y * ech + mapPanY * CV.dpr;
      if(x < -80 || y < -20 || x > CV.largeur * CV.dpr + 80 || y > CV.hauteur * CV.dpr + 20) continue;
      const demiL = ctx.measureText(e.nom).width / 2 + 3 * CV.dpr;
      const demiH = taille * 0.78;
      const boite = [x - demiL, y - demiH, x + demiL, y + demiH];
      if(poses.some(b => boite[0] < b[2] && boite[2] > b[0] && boite[1] < b[3] && boite[3] > b[1])) continue;
      poses.push(boite);
      ctx.strokeStyle = 'rgba(7,17,31,0.85)'; ctx.lineWidth = 3.4 * CV.dpr;
      ctx.strokeText(e.nom, x, y);
      ctx.fillStyle = 'rgba(224,236,250,0.82)';
      ctx.fillText(e.nom, x, y);
    }
  }
  ctx.globalAlpha = opacite;
""")

# 6. les capitales
rep(A, "  ctx.setTransform(1, 0, 0, 1, 0, 0);\n  dessinerNomsRegions(ctx);\n  memoriserInstantane(k, tx, ty);   // patch145",
       "  ctx.setTransform(1, 0, 0, 1, 0, 0);\n  if(SAISON4) dessinerCapitales(ctx);   // patch577\n  dessinerNomsRegions(ctx);\n  memoriserInstantane(k, tx, ty);   // patch145")

# 2. l'ouverture sur son territoire
rep(A, "function zoomerSurDept(dep){", """// ---------- patch577 : saison 4, la carte s'ouvre sur le territoire du joueur ; les capitales ----------
function dessinerCapitales(ctx){
  if(typeof frontZone !== 'undefined' && frontZone !== 'france') return;
  const d = CV.dpr, ech = echelleCarte() * mapZoom * d, r = (zoomRel() < 2 ? 5 : 7.5) * d;
  ctx.lineJoin = 'round';
  for(const [, lat, lon] of S4_CAPITALES){
    const p = project(lat, lon), x = p.x * MAP_W * ech + mapPanX * d, y = p.y * MAP_H * ech + mapPanY * d;
    if(x < -r * 2 || y < -r * 2 || x > CV.largeur * d + r * 2 || y > CV.hauteur * d + r * 2) continue;
    ctx.beginPath();   // une couronne
    ctx.moveTo(x - r, y + r * 0.62); ctx.lineTo(x - r, y - r * 0.55); ctx.lineTo(x - r * 0.48, y - r * 0.02); ctx.lineTo(x, y - r * 0.85);
    ctx.lineTo(x + r * 0.48, y - r * 0.02); ctx.lineTo(x + r, y - r * 0.55); ctx.lineTo(x + r, y + r * 0.62); ctx.closePath();
    ctx.strokeStyle = '#0B1830'; ctx.lineWidth = 2.6 * d; ctx.stroke();
    ctx.fillStyle = '#F6C445'; ctx.fill();
  }
}
// le rectangle qui tient le territoire (carte de 0 à MAP_W / MAP_H) ; les 5 % les plus éloignés de chaque côté sont laissés
function s4BoiteChezMoi(){
  if(!mapBounds || !MAP_W) return null;
  const xs = [], ys = [];
  for(const e of collectionMap.values()){
    if(e.lat == null || !estZoneCarte(e.dept)) continue;
    const p = project(e.lat, e.lon); xs.push(p.x * MAP_W); ys.push(p.y * MAP_H);
  }
  if(!xs.length) return null;
  xs.sort((a, b) => a - b); ys.sort((a, b) => a - b);
  const g = xs.length >= 20 ? 0.05 : 0;
  const q = (l, t) => l[Math.min(l.length - 1, Math.max(0, Math.round((l.length - 1) * t)))];
  return { x0: q(xs, g), x1: q(xs, 1 - g), y0: q(ys, g), y1: q(ys, 1 - g) };
}
function s4CadrerChezMoi(){
  const wrap = document.getElementById('mapWrap'), b = s4BoiteChezMoi();
  if(!wrap || !b || !wrap.clientWidth || !wrap.clientHeight) return false;
  const L = wrap.clientWidth, H = wrap.clientHeight, ech = echelleCarte();
  // jamais plus près qu'un département ; un territoire à l'échelle de l'Europe garde la vue d'ensemble
  const z = Math.min(8 * (window.__echelleS4 || 1), L * 0.62 / Math.max(1e-6, (b.x1 - b.x0) * ech), H * 0.62 / Math.max(1e-6, (b.y1 - b.y0) * ech));
  if(z < 1.35) return false;
  mapZoom = Math.min(zoomMaxCarte(), z);
  mapPanX = L / 2 - (b.x0 + b.x1) / 2 * ech * mapZoom;
  mapPanY = H / 2 - (b.y0 + b.y1) / 2 * ech * mapZoom;
  s4VueCadree = true;   // cadrée par le jeu, pas par un geste : la carte reste dans son cadre (pas de plein écran)
  applyMapTransform(); renderMapOverlay(); demanderDessin();
  return true;
}
// à la première ouverture de la carte, si le joueur ne l'a pas déjà placée
function s4PremiereVue(essai){
  if(s4CadreFait) return;
  if(mapZoom !== MAP_ZOOM_MIN || frontZone !== 'france' || carteEnPleinEcran()){ s4CadreFait = true; return; }
  if(!collectionMap.size){ if(!essai) setTimeout(() => { const p = document.getElementById('panel-territoire'); if(p && p.classList.contains('active')) s4PremiereVue(1); }, 1500); return; }
  s4CadreFait = true;
  s4CadrerChezMoi();
}
function s4VueEurope(){
  s4VueCadree = false;
  mapZoom = MAP_ZOOM_MIN; mapPanX = 0; mapPanY = 0;
  if(carteEnPleinEcran()) quitterPleinEcran();
  applyMapTransform(); renderMapOverlay(); demanderDessin();
}
// le bouton en haut à droite de la carte : « Europe » quand on est zoomé, « Chez moi » depuis la vue d'ensemble
function s4BoutonMaj(){
  const wrap = document.getElementById('mapWrap');
  if(!wrap) return;
  let b = document.getElementById('mapEuropeBtn');
  if(!b){
    b = document.createElement('button');
    b.type = 'button'; b.id = 'mapEuropeBtn'; b.className = 'map-europe-btn';
    ['mousedown', 'touchstart', 'pointerdown', 'wheel'].forEach(t => b.addEventListener(t, (e) => e.stopPropagation(), { passive: true }));
    b.addEventListener('click', (e) => { e.stopPropagation(); if(b.dataset.vue === 'europe') s4VueEurope(); else s4CadrerChezMoi(); });
    wrap.appendChild(b);
  }
  const vue = mapZoom > MAP_ZOOM_MIN + 0.05 ? 'europe' : 'moi';
  if(b.dataset.vue !== vue){ b.dataset.vue = vue; b.textContent = vue === 'europe' ? '🌍 Europe' : '🎯 Chez moi'; }
  const cache = vue === 'moi' && !collectionMap.size;
  if(b.hidden !== cache) b.hidden = cache;
}

function zoomerSurDept(dep){""")
rep(A, "  majEchelle();   // patch394\n", "  majEchelle();   // patch394\n  if(SAISON4) s4BoutonMaj();   // patch577\n")
rep(A, """      sizeMapWrap(window.__mapAspectRatio);
      // patch349 : laissée zoomée en plein écran, la carte y revient au même endroit
      if(!carteEnPleinEcran() && mapZoom > PLEIN_ECRAN_SEUIL && pleinEcranPossible()) entrerPleinEcran();""",
"""      sizeMapWrap(window.__mapAspectRatio);
      if(SAISON4) s4PremiereVue();   // patch577 : la carte s'ouvre sur le territoire du joueur
      // patch349 : laissée zoomée en plein écran, la carte y revient au même endroit
      if(!carteEnPleinEcran() && mapZoom > PLEIN_ECRAN_SEUIL && pleinEcranPossible() && !s4VueCadree) entrerPleinEcran();""")
rep(A, "function majPleinEcran(){\n", "function majPleinEcran(){\n  s4VueCadree = false;   // patch577 : le joueur a pris la main\n")

rep('style.css', ".map-regle-btn.on{ background:#F0B429; color:#13233B; border-color:#F0B429; }",
""".map-regle-btn.on{ background:#F0B429; color:#13233B; border-color:#F0B429; }
/* patch577 : saison 4, le bouton « Europe » / « Chez moi » en haut à droite de la carte */
.map-europe-btn{ position:absolute; z-index:4; right:10px; top:10px; background:rgba(11,24,48,.92); color:#E8F0FA;
  border:1px solid rgba(169,188,212,.4); border-radius:9px; padding:6px 10px; font:700 .74rem var(--texte); cursor:pointer; }
.map-europe-btn[hidden], .map-wrap.outremer .map-europe-btn, .map-wrap.plein-ecran .map-europe-btn,
.map-wrap.regle-on .map-europe-btn, .map-wrap.panneau-ouvert .map-europe-btn{ display:none; }""")
print('patch577 : fini')
