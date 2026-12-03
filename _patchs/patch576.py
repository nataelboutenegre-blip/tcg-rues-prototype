# patch576 : saison 4 — l'Italie, l'Allemagne, les Pays-Bas et le Portugal dans le jeu,
# ÉTEINTS tant que SAISON4_OUVERTE vaut false (?saison4=test pour essayer). Même chemin que l'Espagne (patch541).
# « Départements » : 110 provinces italiennes (I + sigle), 35 régions allemandes (D + NUTS 2), 12 provinces
# néerlandaises (N + 2 lettres), 18 districts portugais + Açores (P20) + Madère (P30). Serveur : s4-1, s4-2.
# Fichiers : data/s4-terre.json, data/s4-frontiere.json, data/voisins-s4.json, data/contours-s4.json, contours/<dep>.json.
# Au passage (allumé pour tous) : les fichiers du fond et des contours de loin partent tous en même temps.
import os, sys, json, re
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
J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'patch576-tables.json'), encoding='utf-8'))
js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
A = 'app.js'

# ---------------------------------------------------------------- l'interrupteur et les tables
rep(A, "const SUISSE = SUISSE_OUVERTE || BELGIQUE || LUXEMBOURG || ESPAGNE || (() => {",
"""// patch576 : saison 4 — Italie, Allemagne, Pays-Bas, Portugal : SAISON4_OUVERTE le jour de l'ouverture, ?saison4=test pour essayer.
const SAISON4_OUVERTE = false;
const SAISON4 = SAISON4_OUVERTE || (() => {
  try {
    if(/[?&]saison4=test\\b/.test(location.search)) sessionStorage.setItem('tf-saison4-test', '1');
    return sessionStorage.getItem('tf-saison4-test') === '1';
  } catch(e){ return /[?&]saison4=test\\b/.test(location.search); }
})();
const SUISSE = SUISSE_OUVERTE || BELGIQUE || LUXEMBOURG || ESPAGNE || (() => {""")

rep(A, "// patch462 : un « département » hors de France (canton suisse, province belge ; patch467 : canton luxembourgeois ; patch541 : Espagne, Andorre, Monaco)\nconst estEtrangerDep = (dep) => estCanton(dep) || estProvinceBe(dep) || estCantonLu(dep) || estProvinceEs(dep) || estMicroEtat(dep);\n",
"// patch576 : les « départements » de la saison 4 (provinces italiennes, régions allemandes, provinces néerlandaises, districts portugais)\n"
"const S4_DEPS = " + js(J['noms']) + ";\n"
"const S4_LETTRE = { I: 'IT', D: 'DE', N: 'NL', P: 'PT' };\n"
"const S4_INFOS = {\n"
"  IT: { nom: 'Italie', de: 'd’Italie', dans: 'en Italie', mot: 'province', adj: 'italiennes', rang: 'Rang ital.', emoji: '🇮🇹', tous: 'Toutes les provinces' },\n"
"  DE: { nom: 'Allemagne', de: 'd’Allemagne', dans: 'en Allemagne', mot: 'région', adj: 'allemandes', rang: 'Rang all.', emoji: '🇩🇪', tous: 'Toutes les régions' },\n"
"  NL: { nom: 'Pays-Bas', de: 'des Pays-Bas', dans: 'aux Pays-Bas', mot: 'province', adj: 'néerlandaises', rang: 'Rang néerl.', emoji: '🇳🇱', tous: 'Toutes les provinces' },\n"
"  PT: { nom: 'Portugal', de: 'du Portugal', dans: 'au Portugal', mot: 'district', adj: 'portugaises', rang: 'Rang port.', emoji: '🇵🇹', tous: 'Tous les districts' } };\n"
"const S4_ORDRE = ['IT', 'DE', 'NL', 'PT'];\n"
"// le pays d'un « département » de la saison 4, ou null\n"
"const s4PaysDep = (dep) => { dep = String(dep || ''); return Object.prototype.hasOwnProperty.call(S4_DEPS, dep) ? S4_LETTRE[dep[0]] : null; };\n"
"const estDepS4 = (dep) => !!s4PaysDep(dep);\n"
"// patch462 : un « département » hors de France (canton suisse, province belge ; patch467 : canton luxembourgeois ; patch541 : Espagne, Andorre, Monaco ; patch576 : saison 4)\n"
"const estEtrangerDep = (dep) => estCanton(dep) || estProvinceBe(dep) || estCantonLu(dep) || estProvinceEs(dep) || estMicroEtat(dep) || estDepS4(dep);\n")
rep(A, "|| (ESPAGNE && (estProvinceEs(dep) || estMicroEtat(dep)));\nif(SUISSE)", "|| (ESPAGNE && (estProvinceEs(dep) || estMicroEtat(dep))) || (SAISON4 && estDepS4(dep));\nif(SUISSE)")
rep(A, "if(ESPAGNE) Object.assign(DEPT_NAMES, PROVINCES_ES);   // patch541\n",
       "if(ESPAGNE) Object.assign(DEPT_NAMES, PROVINCES_ES);   // patch541\nif(SAISON4) Object.assign(DEPT_NAMES, S4_DEPS);   // patch576\n")

# ---------------------------------------------------------------- le fond : tout part en même temps
entre(A, "async function chargerFondSuisse(){", "function cheminsFondS3(){", """async function chargerFondSuisse(){
  try {
    // patch576 : tous les fichiers du fond partent en même temps (avant : un pays après l'autre, quatre allers-retours)
    const lire = (f) => fetch('data/' + f + (['voisins.json', 'espagne-terre.json', 'espagne-frontiere.json'].includes(f) ? '?v=2' : '?v=1'), { cache: 'force-cache' })   /* patch547 */.then(r => { if(!r.ok) throw new Error(f); return r.json(); });
    const lot = (voulu, fichiers) => voulu ? Promise.all(fichiers.map(lire)).catch(() => null) : Promise.resolve(null);
    const [base, be, lu, es, s4] = await Promise.all([
      Promise.all(['suisse-terre.json', 'suisse-frontiere.json', 'lacs-suisse.json', 'voisins.json'].map(lire)),
      lot(BELGIQUE, ['belgique-terre.json', 'belgique-frontiere.json']),   // patch462
      lot(LUXEMBOURG, ['luxembourg-terre.json', 'luxembourg-frontiere.json']),   // patch467
      lot(ESPAGNE, ['espagne-terre.json', 'espagne-frontiere.json', 'micro-etats-terre.json']),   // patch541
      lot(SAISON4, ['s4-terre.json', 's4-frontiere.json', 'voisins-s4.json'])]);
    const [terre, frontiere, lacs, voisins] = base;
    FOND_S3 = { terre, frontiere, lacs, voisins, chemins: null };
    if(be){
      FOND_S3.terre = FOND_S3.terre.concat(be[0]); FOND_S3.frontiere = FOND_S3.frontiere.concat(be[1]);
      FOND_S3.voisins = FOND_S3.voisins.filter(v => v.nom !== 'BELGIQUE');
    }
    if(lu){
      FOND_S3.terre = FOND_S3.terre.concat(lu[0]); FOND_S3.frontiere = FOND_S3.frontiere.concat(lu[1]);
      FOND_S3.voisins = FOND_S3.voisins.filter(v => v.nom !== 'LUX.');
    }
    if(es){
      const [et, ef, mt] = es;
      FOND_S3.terreEs = et.concat(mt);
      FOND_S3.terre = FOND_S3.terre.concat(et, mt); FOND_S3.frontiere = FOND_S3.frontiere.concat(ef, mt);
      FOND_S3.voisins = FOND_S3.voisins.filter(v => !['ESPAGNE', 'ANDORRE', 'MONACO'].includes(v.nom));
    }
    if(s4){   // patch576 : les quatre pays, et des voisins redessinés sur un cadre plus large
      const [st, sf, sv] = s4;
      FOND_S3.terreS4 = st;
      FOND_S3.terreEs = (FOND_S3.terreEs || []).concat(st);
      FOND_S3.terre = FOND_S3.terre.concat(st); FOND_S3.frontiere = FOND_S3.frontiere.concat(sf);
      FOND_S3.voisins = sv;
    }
  } catch(e){ FOND_S3 = null; }
}
""")

# la carte s'élargit : les seuils de zoom (communes, noms, étiquettes) gardent la même échelle au sol qu'aujourd'hui
rep(A, """  const meanLat = (latMin + latMax) / 2;
  const lonSpanCorrected = (lonMax - lonMin) * Math.cos(meanLat * Math.PI / 180);
  const latSpan = latMax - latMin;
  const ratio = lonSpanCorrected / latSpan;""", """  const meanLat = (latMin + latMax) / 2;
  const lonSpanCorrected = (lonMax - lonMin) * Math.cos(meanLat * Math.PI / 180);
  const latSpan = latMax - latMin;
  const ratio = lonSpanCorrected / latSpan;
  // patch576 : avec les quatre pays, la carte couvre bien plus de terrain. Sans correction, on passerait aux contours
  // des communes en voyant plus que la France entière (plus de 300 fichiers de contours demandés d'un coup).
  // On mesure de combien l'échelle à l'écran a rétréci par rapport à la carte d'avant, et les seuils de zoom suivent :
  // les communes apparaissent à la même distance qu'aujourd'hui.
  window.__echelleS4 = 1;
  if(FOND_S3 && FOND_S3.terreS4){
    let a = 180, b = -180, c = 90, d = -90;
    const sans = new Set(FOND_S3.terreS4);
    for(const ring of FRANCE_OUTLINE.concat(FOND_S3.terre.filter(r => !sans.has(r)))) for(const [lon, lat] of ring){ if(lon < a) a = lon; if(lon > b) b = lon; if(lat < c) c = lat; if(lat > d) d = lat; }
    if(b > a && d > c){
      // pixels par degré quand la carte tient entière dans son cadre (même calcul que sizeMapWrap)
      const pxDeg = (large, haut) => Math.min(Math.min(window.innerWidth || 390, 1200) / large, (window.innerHeight || 800) * 0.78 / haut);
      const avant = pxDeg((b - a) * (1 + 2 * pad) * Math.cos((c + d) / 2 * Math.PI / 180), (d - c) * (1 + 2 * pad));
      window.__echelleS4 = Math.max(1, avant / pxDeg(lonSpanCorrected, latSpan));
    }
  }
  const eS4 = window.__echelleS4;
  SEUIL_CONTOURS = SEUIL_CONTOURS_BASE * eS4;
  ZOOM_MINI.commun = 2.6 * eS4; ZOOM_MINI.peucommun = 1.8 * eS4;""")
rep(A, "const SEUIL_CONTOURS = 2.2;       // en dessous, on garde l'affichage simplifie",
       "const SEUIL_CONTOURS_BASE = 2.2;  // en dessous, on garde l'affichage simplifie\nlet SEUIL_CONTOURS = SEUIL_CONTOURS_BASE;   // patch576 : grandit avec la carte (computeMapBounds)\nconst zoomRel = () => mapZoom / (window.__echelleS4 || 1);   // le zoom ramené à l'échelle de la carte d'avant")
rep(A, "  const opacite = mapZoom <= 1.6 ? 1 : mapZoom >= 2.6 ? 0 : (2.6 - mapZoom) / 1;", "  const opacite = zoomRel() <= 1.6 ? 1 : zoomRel() >= 2.6 ? 0 : (2.6 - zoomRel()) / 1;   // patch576")
rep(A, "  const px = mapZoom < 2 ? 4.5 : mapZoom < 12 ? 6.5 : 10;   // plus discret de loin", "  const px = zoomRel() < 2 ? 4.5 : zoomRel() < 12 ? 6.5 : 10;   // plus discret de loin")
rep(A, "    if(mapZoom >= 12){   // de près : le pourcentage", "    if(zoomRel() >= 12){   // de près : le pourcentage")
rep(A, "    const h = mapZoom < 3 ? 17 : 23;            // hauteur du bouclier à l'écran, en px", "    const h = zoomRel() < 3 ? 17 : 23;            // hauteur du bouclier à l'écran, en px")
rep(A, "  const px = mapZoom < 2 ? 7 : mapZoom < 12 ? 10 : 15;", "  const px = zoomRel() < 2 ? 7 : zoomRel() < 12 ? 10 : 15;")

# ---------------------------------------------------------------- les contours de loin : tout part en même temps
entre(A, "    const deps = await rep.json();\n    if(SUISSE){   // patch331", "    CONTOURS_DEPTS = deps;", """    const deps = await rep.json();
    // patch576 : les fichiers des pays partent en même temps (avant : l'un après l'autre)
    const plus = await Promise.all([
      SUISSE ? 'data/contours-cantons.json?v=2' : null,           // patch331
      BELGIQUE ? 'data/contours-provinces-be.json?v=2' : null,    // patch462
      LUXEMBOURG ? 'data/contours-cantons-lu.json?v=1' : null,    // patch467
      ESPAGNE ? 'data/contours-provinces-es.json?v=2' : null,     // patch541
      SAISON4 ? 'data/contours-s4.json?v=1' : null,               // patch576
    ].map(f => f ? fetch(f, { cache: 'force-cache' }).then(r => r.json()).catch(() => null) : null));
    for(const d of plus) if(d) Object.assign(deps, d);
""")
rep(A, "if(LUXEMBOURG) 'LCA:9,LCL:5,LDI:10,LEC:7,LES:14,LGR:8,LLU:11,LME:10,LRE:9,LRM:7,LVI:3,LWI:7'\n  .split(',').forEach(x => { const [d, n] = x.split(':'); COMMUNES_PAR_DEPT[d] = Number(n); });\n",
"if(LUXEMBOURG) 'LCA:9,LCL:5,LDI:10,LEC:7,LES:14,LGR:8,LLU:11,LME:10,LRE:9,LRM:7,LVI:3,LWI:7'\n  .split(',').forEach(x => { const [d, n] = x.split(':'); COMMUNES_PAR_DEPT[d] = Number(n); });\n"
"// patch576 : les « départements » de la saison 4\n"
"if(SAISON4) '" + J['n'] + "'\n  .split(',').forEach(x => { const [d, n] = x.split(':'); COMMUNES_PAR_DEPT[d] = Number(n); });\n")

# les régions
t = open(os.path.join(R, A), encoding='utf-8').read()
m = re.search(r"if\(ESPAGNE\) Object\.assign\(DEP_REGION, \{[^\n]*\}\);   // patch541 : communautés autonomes\n", t)
assert m, 'DEP_REGION ES introuvable'
if 'const S4_REGIONS' not in t:
    t = t[:m.end()] + "const S4_REGIONS = " + js(J['reg']) + ";   // patch576\nif(SAISON4) Object.assign(DEP_REGION, S4_REGIONS);\n" + t[m.end():]
    open(os.path.join(R, A), 'w', encoding='utf-8').write(t); print('app.js : ok (DEP_REGION)')
t = open(os.path.join(R, A), encoding='utf-8').read()
m = re.search(r"const ZD_NOUVEAU = new Set\(\['Suisse', 'Belgique', 'Luxembourg'\]\.concat\(ESPAGNE \? \[\.\.\.new Set\(Object\.values\(\{[^\n]*\}\)\)\] : \[\]\)\);", t)
assert m or 'ZD_NOUVEAU = new Set(SAISON4' in t, 'ZD_NOUVEAU introuvable'
if m:
    # saison 4 : ce sont les régions des quatre pays qui sont « nouvelles » ; l'Espagne ne l'est plus
    t = t[:m.start()] + "const ZD_NOUVEAU = new Set(SAISON4 ? Object.values(S4_REGIONS) : ['Suisse', 'Belgique', 'Luxembourg'].concat(ESPAGNE ? Object.values(DEP_REGION).filter((r, i, l) => l.indexOf(r) === i && Object.keys(DEP_REGION).some(d => DEP_REGION[d] === r && (estProvinceEs(d) || estMicroEtat(d)))) : []));" + t[m.end():]
    open(os.path.join(R, A), 'w', encoding='utf-8').write(t); print('app.js : ok (ZD_NOUVEAU)')

# ---------------------------------------------------------------- le département d'une commune depuis son code
rep(A, "  if(/^ES\\d{5}$/.test(cc)) return 'E' + cc.slice(2, 4);   // patch541\n",
"  if(/^ES\\d{5}$/.test(cc)) return 'E' + cc.slice(2, 4);   // patch541\n"
"  if(/^(IT|DE|NL|PT)\\d/.test(cc)){   // patch576 : le début du code officiel donne le « département »\n"
"    const p = cc.slice(0, 2), d = S4_CODE_DEP[p][cc.slice(2, 2 + S4_CODE_DEP_N[p])];\n"
"    if(d) return d;\n"
"  }\n")
rep(A, "const depDuCode = (cc) => {", "const S4_CODE_DEP_N = { IT: 3, DE: 3, NL: 4, PT: 2 };   // patch576 : chiffres du code officiel qui suffisent\n"
    "const S4_CODE_DEP = " + js(J['cd']) + ";\nconst depDuCode = (cc) => {")
rep(A, "|| (ESPAGNE && (estProvinceEs(d.toUpperCase()) || estMicroEtat(d.toUpperCase())))){ deps.push",
       "|| (ESPAGNE && (estProvinceEs(d.toUpperCase()) || estMicroEtat(d.toUpperCase()))) || (SAISON4 && estDepS4(d.toUpperCase()))){ deps.push")

# ---------------------------------------------------------------- les mots
rep(A, "const motDep = (d) => estCanton(d) || estCantonLu(d) ? 'canton' : estProvinceBe(d) || estProvinceEs(d) ? 'province' : estMicroEtat(d) ? 'pays' : 'département';",
       "const motDep = (d) => estDepS4(d) ? S4_INFOS[s4PaysDep(d)].mot : estCanton(d) || estCantonLu(d) ? 'canton' : estProvinceBe(d) || estProvinceEs(d) ? 'province' : estMicroEtat(d) ? 'pays' : 'département';   // patch576")
rep(A, "  : d === 'AND' ? 'en Andorre' : d === 'MCO' ? 'à Monaco'   // patch541\n",
"  : d === 'AND' ? 'en Andorre' : d === 'MCO' ? 'à Monaco'   // patch541\n"
"  : d === 'P20' ? 'aux Açores (Portugal)' : d === 'P30' ? 'à Madère (Portugal)'   // patch576\n"
"  : estDepS4(d) ? `dans ${S4_INFOS[s4PaysDep(d)].mot === 'district' ? 'le district' : 'la ' + S4_INFOS[s4PaysDep(d)].mot} ${/^[AEIOUÉÈÎÖÜ]/i.test(S4_DEPS[d]) ? 'd’' : 'de '}${S4_DEPS[d]} (${S4_INFOS[s4PaysDep(d)].nom})`\n")

# ---------------------------------------------------------------- codes, drapeaux, badges
rep(A, "function estEtrangerCode(code){ return estSuisseCode(code) || estBelgeCode(code) || estLuxCode(code) || estEsCode(code) || estAdCode(code); }\nfunction paysDuCode(code){ return estSuisseCode(code) ? 'CH' : estBelgeCode(code) ? 'BE' : estLuxCode(code) ? 'LU' : estEsCode(code) || estAdCode(code) ? 'ES' : 'FR'; }",
"""// patch576 : saison 4 — IT, DE, NL, PT + code officiel
function s4PaysCode(code){ const m = /^(IT|DE|NL|PT)\\d/.exec(String(code || '')); return m ? m[1] : null; }
function estS4Code(code){ return !!s4PaysCode(code); }
function s4Drapeau(pays, cls){
  const c = cls ? ` class="${cls}"` : '';
  if(pays === 'IT') return `<svg${c} viewBox="0 0 3 2" aria-hidden="true"><rect width="1" height="2" fill="#009246" stroke="none"/><rect x="1" width="1" height="2" fill="#fff" stroke="none"/><rect x="2" width="1" height="2" fill="#CE2B37" stroke="none"/></svg>`;
  if(pays === 'DE') return `<svg${c} viewBox="0 0 3 2" aria-hidden="true"><rect width="3" height="2" fill="#DD0000" stroke="none"/><rect width="3" height=".667" fill="#111" stroke="none"/><rect y="1.333" width="3" height=".667" fill="#FFCE00" stroke="none"/></svg>`;
  if(pays === 'NL') return `<svg${c} viewBox="0 0 3 2" aria-hidden="true"><rect width="3" height="2" fill="#fff" stroke="none"/><rect width="3" height=".667" fill="#AE1C28" stroke="none"/><rect y="1.333" width="3" height=".667" fill="#21468B" stroke="none"/></svg>`;
  return `<svg${c} viewBox="0 0 3 2" aria-hidden="true"><rect width="3" height="2" fill="#DA291C" stroke="none"/><rect width="1.2" height="2" fill="#046A38" stroke="none"/><circle cx="1.2" cy="1" r=".42" fill="#FFE900" stroke="none"/></svg>`;
}
function s4Classe(code){ const p = s4PaysCode(code); return p ? ' s4-' + p.toLowerCase() : ''; }
function s4Badge(code, mini){
  const p = s4PaysCode(code);
  return `<span class="ch-badge s4-badge s4-badge-${p.toLowerCase()}${mini ? ' ch-mini' : ''}" title="Commune : ${S4_INFOS[p].nom}">${s4Drapeau(p)}${mini ? '' : '<b>' + S4_INFOS[p].nom + '</b>'}</span>`;
}
function estEtrangerCode(code){ return estSuisseCode(code) || estBelgeCode(code) || estLuxCode(code) || estEsCode(code) || estAdCode(code) || estS4Code(code); }
function paysDuCode(code){ return s4PaysCode(code) || (estSuisseCode(code) ? 'CH' : estBelgeCode(code) ? 'BE' : estLuxCode(code) ? 'LU' : estEsCode(code) || estAdCode(code) ? 'ES' : 'FR'); }""")
rep(A, "estIberCode(code) ? iberRang(code) : 'Rang national'", "estIberCode(code) ? iberRang(code) : estS4Code(code) ? 'Rang ' + S4_INFOS[s4PaysCode(code)].dans : 'Rang national'")
rep(A, "estLuxCode(draw.code) ? ' luxembourg' : iberClasse(draw.code)", "estLuxCode(draw.code) ? ' luxembourg' : iberClasse(draw.code) + s4Classe(draw.code)")
rep(A, "estIberCode(draw.code) ? iberBadge(draw.code, false) : ''", "estIberCode(draw.code) ? iberBadge(draw.code, false) : estS4Code(draw.code) ? s4Badge(draw.code, false) : ''")
rep(A, "estEsCode(draw.code) ? 'Rang esp.' : 'Rang'", "estEsCode(draw.code) ? 'Rang esp.' : estS4Code(draw.code) ? S4_INFOS[s4PaysCode(draw.code)].rang : 'Rang'")
rep(A, "estLuxCode(entry.code) ? ' luxembourg' : iberClasse(entry.code)", "estLuxCode(entry.code) ? ' luxembourg' : iberClasse(entry.code) + s4Classe(entry.code)")
rep(A, "estIberCode(entry.code) ? iberBadge(entry.code, true) : ''", "estIberCode(entry.code) ? iberBadge(entry.code, true) : estS4Code(entry.code) ? s4Badge(entry.code, true) : ''")
rep(A, "estLuxCode(e.code) ? ' luxembourg' : iberClasse(e.code)", "estLuxCode(e.code) ? ' luxembourg' : iberClasse(e.code) + s4Classe(e.code)")
rep(A, "estIberCode(e.code) ? iberBadge(e.code, true) : ''", "estIberCode(e.code) ? iberBadge(e.code, true) : estS4Code(e.code) ? s4Badge(e.code, true) : ''")

# ---------------------------------------------------------------- la bulle du « département » : la petite carte du pays
rep(A, "  if(pays === 'CH' || pays === 'BE' || pays === 'LU' || pays === 'ES'){\n    if(DEP_PAYS[pays]) return Promise.resolve(DEP_PAYS[pays]);",
"""  if(S4_INFOS[pays]){   // patch576 : un seul fichier pour les quatre pays, on garde ceux du pays demandé
    if(DEP_PAYS[pays]) return Promise.resolve(DEP_PAYS[pays]);
    if(!DEP_PAYS_P.S4) DEP_PAYS_P.S4 = fetch('data/contours-s4.json?v=1', { cache: 'force-cache' }).then(r => r.json()).catch(() => { DEP_PAYS_P.S4 = null; return null; });
    return DEP_PAYS_P.S4.then(C => {
      if(!C) return null;
      const du = {}; for(const d in C) if(s4PaysDep(d) === pays) du[d] = C[d];
      return (DEP_PAYS[pays] = depCheminsTracer(du, false, pays));
    });
  }
  if(pays === 'CH' || pays === 'BE' || pays === 'LU' || pays === 'ES'){
    if(DEP_PAYS[pays]) return Promise.resolve(DEP_PAYS[pays]);""")
rep(A, "  const pays = estCanton(d) ? 'CH' : estProvinceBe(d) ? 'BE' : estCantonLu(d) ? 'LU' : estProvinceEs(d) || estMicroEtat(d) ? 'ES' : 'FR', ch = pays !== 'FR'",
       "  const pays = s4PaysDep(d) || (estCanton(d) ? 'CH' : estProvinceBe(d) ? 'BE' : estCantonLu(d) ? 'LU' : estProvinceEs(d) || estMicroEtat(d) ? 'ES' : 'FR'), ch = pays !== 'FR'")

# ---------------------------------------------------------------- filtres par pays (échanges de clan, Attaquer, paquet de département)
rep(A, "const CE_PAYS = { FR: '🇫🇷 France', CH: '🇨🇭 Suisse', BE: '🇧🇪 Belgique', LU: '🇱🇺 Luxembourg', ES: '🇪🇸 Espagne' };   // patch568",
       "const CE_PAYS = { FR: '🇫🇷 France', CH: '🇨🇭 Suisse', BE: '🇧🇪 Belgique', LU: '🇱🇺 Luxembourg', ES: '🇪🇸 Espagne', IT: '🇮🇹 Italie', DE: '🇩🇪 Allemagne', NL: '🇳🇱 Pays-Bas', PT: '🇵🇹 Portugal' };   // patch568, patch576")
rep(A, "${['FR', 'CH', 'BE', 'LU', 'ES'].filter(p => lp.includes(p))", "${['FR', 'CH', 'BE', 'LU', 'ES', 'IT', 'DE', 'NL', 'PT'].filter(p => lp.includes(p))")
rep(A, "${pays && pays !== 'FR' ? (pays === 'BE' || pays === 'ES' ? 'Toutes les provinces' : 'Tous les cantons') : 'Tous les départements'}",
       "${pays && pays !== 'FR' ? (S4_INFOS[pays] ? S4_INFOS[pays].tous : pays === 'BE' || pays === 'ES' ? 'Toutes les provinces' : 'Tous les cantons') : 'Tous les départements'}")
rep(A, "    && ((!estProvinceEs(d) && d !== 'AND') || ESPAGNE_OUVERTE));", "    && ((!estProvinceEs(d) && d !== 'AND') || ESPAGNE_OUVERTE) && (!estDepS4(d) || SAISON4_OUVERTE));   // patch576")
rep(A, "    : (estProvinceEs(d) || d === 'AND') ? 'Espagne et Andorre' : 'France';", "    : (estProvinceEs(d) || d === 'AND') ? 'Espagne et Andorre' : estDepS4(d) ? S4_INFOS[s4PaysDep(d)].nom : 'France';")
rep(A, "  const ordre = ['France', 'Belgique', 'Luxembourg', 'Suisse', 'Espagne et Andorre'], groupes = {};", "  const ordre = ['France', 'Belgique', 'Luxembourg', 'Suisse', 'Espagne et Andorre', 'Italie', 'Allemagne', 'Pays-Bas', 'Portugal'], groupes = {};")
rep(A, "  return estCanton(d) ? 'CH' : estProvinceBe(d) ? 'BE' : estCantonLu(d) ? 'LU' : (estProvinceEs(d) || d === 'AND') ? 'ES' : 'FR';",
       "  return s4PaysDep(d) || (estCanton(d) ? 'CH' : estProvinceBe(d) ? 'BE' : estCantonLu(d) ? 'LU' : (estProvinceEs(d) || d === 'AND') ? 'ES' : 'FR');   // patch576")
rep(A, "  return [['FR', '🇫🇷', 'France'], ['BE', '🇧🇪', 'Belgique'], ['LU', '🇱🇺', 'Luxembourg'], ['CH', '🇨🇭', 'Suisse'], ['ES', '🇪🇸', 'Espagne']]\n    .filter(([c]) => c === 'FR' || (c === 'BE' && BELGIQUE) || (c === 'LU' && LUXEMBOURG) || (c === 'CH' && SUISSE) || (c === 'ES' && ESPAGNE));",
       "  return [['FR', '🇫🇷', 'France'], ['BE', '🇧🇪', 'Belgique'], ['LU', '🇱🇺', 'Luxembourg'], ['CH', '🇨🇭', 'Suisse'], ['ES', '🇪🇸', 'Espagne']]\n    .concat(S4_ORDRE.map(c => [c, S4_INFOS[c].emoji, S4_INFOS[c].nom]))   // patch576\n    .filter(([c]) => c === 'FR' || (c === 'BE' && BELGIQUE) || (c === 'LU' && LUXEMBOURG) || (c === 'CH' && SUISSE) || (c === 'ES' && ESPAGNE) || (S4_INFOS[c] && SAISON4));")

# ---------------------------------------------------------------- Terra : les paquets et la collection par pays
rep(A, "const TP_NOMS = { FR: 'France', CH: 'Suisse', BE: 'Belgique', LU: 'Luxembourg', ES: 'Espagne' };", "const TP_NOMS = { FR: 'France', CH: 'Suisse', BE: 'Belgique', LU: 'Luxembourg', ES: 'Espagne', IT: 'Italie', DE: 'Allemagne', NL: 'Pays-Bas', PT: 'Portugal' };")
rep(A, "LUXEMBOURG ? ['LU'] : [], ESPAGNE ? ['ES'] : []); }", "LUXEMBOURG ? ['LU'] : [], ESPAGNE ? ['ES'] : [], SAISON4 ? S4_ORDRE : []); }")
rep(A, "  if(pays === 'ES') return esDrapeau('tp-drap tp-drap-es');   // patch541\n",
       "  if(pays === 'ES') return esDrapeau('tp-drap tp-drap-es');   // patch541\n  if(S4_INFOS[pays]) return s4Drapeau(pays, 'tp-drap tp-drap-s4');   // patch576\n")
rep(A, "function tpNouveauVu(p){ return tpLire(p === 'BE'", "function tpNouveauVu(p){ return tpLire(S4_INFOS[p] ? 'tf-terra-' + p.toLowerCase() + '-vu' : p === 'BE'")
rep(A, "  tpEcrire(p === 'BE' ? 'tf-terra-be-vu' : p === 'LU' ? 'tf-terra-lu-vu' : p === 'ES' ? 'tf-terra-es-vu' : 'tf-terra-ch-vu', '1');",
       "  tpEcrire(S4_INFOS[p] ? 'tf-terra-' + p.toLowerCase() + '-vu' : p === 'BE' ? 'tf-terra-be-vu' : p === 'LU' ? 'tf-terra-lu-vu' : p === 'ES' ? 'tf-terra-es-vu' : 'tf-terra-ch-vu', '1');")
rep(A, "(pays !== 'CH' && pays !== 'BE' && pays !== 'LU' && pays !== 'ES')) return;", "(pays !== 'CH' && pays !== 'BE' && pays !== 'LU' && pays !== 'ES' && !S4_INFOS[pays])) return;")
rep(A, "  if(bd) bd.textContent = '5 communes ' + (pays === 'LU' ? 'du ' : pays === 'ES' ? 'd’' : 'de ') + TP_NOMS[pays];",
       "  if(bd) bd.textContent = '5 communes ' + (S4_INFOS[pays] ? S4_INFOS[pays].de : (pays === 'LU' ? 'du ' : pays === 'ES' ? 'd’' : 'de ') + TP_NOMS[pays]);")
rep(A, "+ (tpNouveauVu('ES') ? 'e' : '');", "+ (tpNouveauVu('ES') ? 'e' : '') + (SAISON4 ? S4_ORDRE.map(x => tpNouveauVu(x) ? x : '').join('') : '');")
rep(A, "  const n = { FR: 0, CH: 0, BE: 0, LU: 0, ES: 0 };", "  const n = { FR: 0, CH: 0, BE: 0, LU: 0, ES: 0, IT: 0, DE: 0, NL: 0, PT: 0 };")
rep(A, "communes ${p === 'BE' ? 'belges' : p === 'LU' ? 'luxembourgeoises' : p === 'ES' ? 'd’Espagne et d’Andorre' : 'suisses'} <span", "communes ${S4_INFOS[p] ? S4_INFOS[p].adj : p === 'BE' ? 'belges' : p === 'LU' ? 'luxembourgeoises' : p === 'ES' ? 'd’Espagne et d’Andorre' : 'suisses'} <span")
rep(A, "${x === 'LU' ? 'au' : 'en'} ${TP_NOMS[x]}</span>`", "${S4_INFOS[x] ? S4_INFOS[x].dans : (x === 'LU' ? 'au ' : 'en ') + TP_NOMS[x]}</span>`")
rep(A, "    : p === 'ES' ? { legendaire: 71, epique: 242, rare: 799, peucommun: 3006, commun: 4021 }   // patch541 : 8 132 + 7 (Andorre)\n",
       "    : p === 'ES' ? { legendaire: 71, epique: 242, rare: 799, peucommun: 3006, commun: 4021 }   // patch541 : 8 132 + 7 (Andorre)\n"
       "    : S4_INFOS[p] ? Object.assign({}, " + js(J['tiers']) + "[p])   // patch576\n")
rep(A, "document.body.classList.toggle('espagne-on', !!ESPAGNE);   // patch541",
       "document.body.classList.toggle('espagne-on', !!ESPAGNE);   // patch541\ndocument.body.classList.toggle('saison4-on', !!SAISON4);   // patch576")
rep(A, "  const pays3 = ESPAGNE ? 'de France, de Suisse, de Belgique, du Luxembourg ou d’Espagne' :",
       "  const pays3 = SAISON4 ? 'de France ou de l’un des huit pays voisins' : ESPAGNE ? 'de France, de Suisse, de Belgique, du Luxembourg ou d’Espagne' :")
rep(A, "Mêmes jetons et même prix pour ${ESPAGNE ? 'les cinq paquets' :", "Mêmes jetons et même prix pour ${SAISON4 ? 'les neuf paquets' : ESPAGNE ? 'les cinq paquets' :")
rep(A, "les raretés tombent aussi souvent dans ${ESPAGNE ? 'les cinq' :", "les raretés tombent aussi souvent dans ${SAISON4 ? 'les neuf' : ESPAGNE ? 'les cinq' :")
rep(A, "p === 'ES' ? '5 vraies communes d’Espagne ou d’Andorre. ' : ''}", "p === 'ES' ? '5 vraies communes d’Espagne ou d’Andorre. ' : S4_INFOS[p] ? `5 vraies communes ${S4_INFOS[p].adj}. ` : ''}")

# ---------------------------------------------------------------- les styles
S = 'style.css'
rep(S, ".es-badge{ background:#AA151B; color:#fff; } .ad-badge{ background:#10069F; color:#fff; } .mc-badge{ background:#CE1126; color:#fff; }",
""".es-badge{ background:#AA151B; color:#fff; } .ad-badge{ background:#10069F; color:#fff; } .mc-badge{ background:#CE1126; color:#fff; }
/* patch576 : saison 4 — Italie, Allemagne, Pays-Bas, Portugal */
.s4-badge{ color:#fff; } .s4-badge-it{ background:#0A7A3E; } .s4-badge-de{ background:#2A2A2A; } .s4-badge-nl{ background:#21468B; } .s4-badge-pt{ background:#046A38; }
.s4-badge svg{ width:15px; height:10px; border-radius:2px; box-shadow:0 0 0 1px rgba(255,255,255,.35); }
.card.s4-it .carte-lisere span:nth-child(1), .mini.s4-it .mini-lisere span:nth-child(1){ background:#009246; }
.card.s4-it .carte-lisere span:nth-child(2), .mini.s4-it .mini-lisere span:nth-child(2){ background:#fff; }
.card.s4-it .carte-lisere span:nth-child(3), .mini.s4-it .mini-lisere span:nth-child(3){ background:#CE2B37; }
.card.s4-de .carte-lisere span:nth-child(1), .mini.s4-de .mini-lisere span:nth-child(1){ background:#111; }
.card.s4-de .carte-lisere span:nth-child(2), .mini.s4-de .mini-lisere span:nth-child(2){ background:#DD0000; }
.card.s4-de .carte-lisere span:nth-child(3), .mini.s4-de .mini-lisere span:nth-child(3){ background:#FFCE00; }
.card.s4-nl .carte-lisere span:nth-child(1), .mini.s4-nl .mini-lisere span:nth-child(1){ background:#AE1C28; }
.card.s4-nl .carte-lisere span:nth-child(2), .mini.s4-nl .mini-lisere span:nth-child(2){ background:#fff; }
.card.s4-nl .carte-lisere span:nth-child(3), .mini.s4-nl .mini-lisere span:nth-child(3){ background:#21468B; }
.card.s4-pt .carte-lisere span:nth-child(1), .mini.s4-pt .mini-lisere span:nth-child(1){ background:#046A38; }
.card.s4-pt .carte-lisere span:nth-child(2), .mini.s4-pt .mini-lisere span:nth-child(2){ background:#FFE900; }
.card.s4-pt .carte-lisere span:nth-child(3), .mini.s4-pt .mini-lisere span:nth-child(3){ background:#DA291C; }
.paquet.paquet-it .paquet-etiquette .tp-drap, .paquet.paquet-de .paquet-etiquette .tp-drap, .paquet.paquet-nl .paquet-etiquette .tp-drap, .paquet.paquet-pt .paquet-etiquette .tp-drap{ width:30px; height:20px; }
/* neuf pays : les drapeaux seuls sur deux rangées si besoin, et le nom du pays choisi */
body.saison4-on .tp-pays{ flex-wrap:wrap; gap:4px; justify-content:center; border-radius:18px; width:auto; }
body.saison4-on .tp-pays button{ padding:7px 9px; gap:5px; font-size:.82rem; }
body.saison4-on .tp-pays small{ display:none; }
body.saison4-on .tp-pays button:not(.on) .tp-nom{ display:none; }
body.saison4-on .tp-pays .tp-long{ display:inline; } body.saison4-on .tp-pays .tp-court{ display:none; }
body.saison4-on .tp-pays button.on{ box-shadow:inset 0 0 0 1px rgba(240,180,41,.6); }
body.saison4-on .cbp{ flex-wrap:wrap; }""")
rep(S, 'body.luxembourg-on #panel-regles [data-s3="luxembourg"], body.espagne-on #panel-regles [data-s3="espagne"],',
       'body.luxembourg-on #panel-regles [data-s3="luxembourg"], body.espagne-on #panel-regles [data-s3="espagne"], body.saison4-on #panel-regles [data-s3="saison4"],')

# les noms de région trop longs pour la carte
rep(A, "    etiquettes.push({ nom: nom.toUpperCase(), x: p.x * MAP_W, y: p.y * MAP_H, poids: r.n });",
       "    etiquettes.push({ nom: (S4_REGION_COURT[nom] || nom).toUpperCase(), x: p.x * MAP_W, y: p.y * MAP_H, poids: r.n });   // patch576")
rep(A, "const S4_ORDRE = ['IT', 'DE', 'NL', 'PT'];\n", "const S4_ORDRE = ['IT', 'DE', 'NL', 'PT'];\n"
    "const S4_REGION_COURT = { 'Mecklembourg-Poméranie-Occidentale': 'Mecklembourg', 'Rhénanie-du-Nord-Westphalie': 'Rhénanie-du-Nord', 'Lisbonne et vallée du Tage': 'Lisbonne', 'Frioul-Vénétie julienne': 'Frioul', 'Trentin-Haut-Adige': 'Trentin' };   // sur la carte\n")

# ---------------------------------------------------------------- les règles (cachées tant que la saison 4 est éteinte)
I = 'index.html'
rep(I, '          <a href="#s3-espagne" data-s3="espagne">Espagne</a>\n',
       '          <a href="#s3-espagne" data-s3="espagne">Espagne</a>\n          <a href="#s4-pays" data-s3="saison4">Italie, Allemagne, Pays-Bas, Portugal</a>\n')
rep(I, '<span data-s3="espagne">, provinces espagnoles, Andorre, Monaco</span>)',
       '<span data-s3="espagne">, provinces espagnoles, Andorre, Monaco</span><span data-s3="saison4">, provinces italiennes et néerlandaises, régions allemandes, districts portugais</span>)')
rep(I, "        </details><!-- patch541 -->\n",
"""        </details><!-- patch541 -->
        <details class="regle" id="s4-pays" data-s3="saison4">
          <summary>
            <span class="regle-icone"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18"/></svg></span>
            <h2>Italie, Allemagne, Pays-Bas, Portugal<small>19 297 communes de plus</small></h2>
            <svg class="chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M6 9l6 6 6-6"/></svg>
          </summary>
          <div class="regle-corps">
            <p>Quatre pays rejoignent la carte : l'<b>Italie</b> (7 896 communes), l'<b>Allemagne</b> (10 751), les <b>Pays-Bas</b> (342) et le <b>Portugal</b> (308 municipalités, avec les <b>Açores</b> et <b>Madère</b> dessinés dans un encart au large).</p>
            <p>Ce qui joue le rôle des départements : les <b>110 provinces</b> italiennes (IRM pour Rome, IMI pour Milan), les <b>35 régions</b> allemandes (D21 pour la Haute-Bavière, DA2 pour Cologne ; Berlin, Hambourg et Brême sont rattachées à la région qui les entoure), les <b>12 provinces</b> néerlandaises et les <b>18 districts</b> portugais, plus les Açores et Madère. Les régions : les 20 régions italiennes, les Länder allemands, quatre parties des Pays-Bas et cinq du Portugal.</p>
            <p>La rareté suit la population, dans les mêmes proportions qu'en France, pays par pays : 69 légendaires en Italie (Rome, Milan, Naples…), 94 en Allemagne (Berlin, Hambourg, Munich…), 3 aux Pays-Bas, 3 au Portugal. Les communes gardent leur nom officiel ; les villes de plus de 20 000 habitants connues en France prennent leur nom français (Munich, Aix-la-Chapelle, Turin, Lisbonne…).</p>
            <p><b>Front</b> : elles sortent des paquets du Front et s'assiègent comme les autres ; les frontières ne comptent pas pour la proximité. Les îles (Sardaigne, Sicile, Açores, Madère) suivent les mêmes règles que la Corse.</p>
            <p><b>Terra</b> : au Tirage, un paquet par pays, mêmes jetons et même prix.</p>
            <p>Pas encore de ces pays dans les mini-jeux (Commune du jour, Radar, Rafale, Plus ou moins), ni dans les contrats.</p>
            <p class="regle-source">Italie : contours ISTAT (confini delle unità amministrative, 2026), population Wikidata. Allemagne : contours et population © BKG (dl-de/by-2-0). Pays-Bas : CBS, par PDOK (CC BY 4.0). Portugal : CAOP, Direção-Geral do Território ; Açores et Madère © contributeurs d'OpenStreetMap (ODbL) ; population Wikidata. Pays voisins : Natural Earth (domaine public).</p>
          </div>
        </details><!-- patch576 -->
""")
print('patch576 : fini')
