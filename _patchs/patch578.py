# patch578 : saison 4, les micro-États — Saint-Marin (SMR, 9 castelli), Vatican (VAT), Liechtenstein (LIE, 11), Malte (MLT, 68).
# Éteints avec SAISON4, comme les quatre pays (patch576). Serveur : s4-3. Saint-Marin, Vatican et Malte sont dans le paquet
# Italie, le Liechtenstein dans le paquet Suisse (comme l'Andorre dans le paquet Espagne). Chacun est numéroté à part (comme Monaco).
# Fichiers de carte de la saison 4 refaits avec eux : ?v=2.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait ({a[:50]!r})'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:80]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok ({a[:50]!r})')
A = 'app.js'

rep(A, "const S4_ORDRE = ['IT', 'DE', 'NL', 'PT'];\n", """const S4_ORDRE = ['IT', 'DE', 'NL', 'PT'];
// patch578 : les micro-États de la saison 4 (« département » → nom, tournure, paquet Terra, début des codes de commune, nombre de communes, par rareté)
const S4_MICRO = {
  SMR: { nom: 'Saint-Marin', dans: 'à Saint-Marin', pays: 'IT', pre: 'SM', n: 9, tiers: { epique: 1, rare: 4, peucommun: 4 } },
  VAT: { nom: 'Vatican', dans: 'au Vatican', pays: 'IT', pre: 'VA', n: 1, tiers: { legendaire: 1 } },
  LIE: { nom: 'Liechtenstein', dans: 'au Liechtenstein', pays: 'CH', pre: 'LI', n: 11, tiers: { rare: 8, peucommun: 3 } },
  MLT: { nom: 'Malte', dans: 'à Malte', pays: 'IT', pre: 'MT', n: 68, tiers: { legendaire: 1, epique: 25, rare: 31, peucommun: 10, commun: 1 } } };
const estMicroS4 = (dep) => Object.prototype.hasOwnProperty.call(S4_MICRO, String(dep || ''));
// le micro-État d'une commune d'après son code (SM07, VA00, LI11, MT60), ou null
const microS4Code = (code) => { const m = /^(SM|VA|LI|MT)\\d\\d$/.exec(String(code || '')); return m ? ({ SM: 'SMR', VA: 'VAT', LI: 'LIE', MT: 'MLT' })[m[1]] : null; };
""")
rep(A, "|| estProvinceEs(dep) || estMicroEtat(dep) || estDepS4(dep);\n", "|| estProvinceEs(dep) || estMicroEtat(dep) || estDepS4(dep) || estMicroS4(dep);\n")
rep(A, "|| (SAISON4 && estDepS4(dep));\nif(SUISSE)", "|| (SAISON4 && (estDepS4(dep) || estMicroS4(dep)));\nif(SUISSE)")
rep(A, "if(SAISON4) Object.assign(DEPT_NAMES, S4_DEPS);   // patch576\n",
       "if(SAISON4) Object.assign(DEPT_NAMES, S4_DEPS);   // patch576\nif(SAISON4) for(const d in S4_MICRO) DEPT_NAMES[d] = S4_MICRO[d].nom;   // patch578\n")
rep(A, "if(SAISON4) Object.assign(DEP_REGION, S4_REGIONS);\n",
       "for(const d in S4_MICRO) S4_REGIONS[d] = S4_MICRO[d].nom;   // patch578 : un micro-État est sa propre région\nif(SAISON4) Object.assign(DEP_REGION, S4_REGIONS);\n")
rep(A, "// patch576 : les « départements » de la saison 4\nif(SAISON4) '", "if(SAISON4) for(const d in S4_MICRO) COMMUNES_PAR_DEPT[d] = S4_MICRO[d].n;   // patch578\n// patch576 : les « départements » de la saison 4\nif(SAISON4) '")
rep(A, "  if(cc === 'MC00') return 'MCO';\n", "  if(cc === 'MC00') return 'MCO';\n  if(microS4Code(cc)) return microS4Code(cc);   // patch578\n")
rep(A, "|| (SAISON4 && estDepS4(d.toUpperCase()))){ deps.push", "|| (SAISON4 && (estDepS4(d.toUpperCase()) || estMicroS4(d.toUpperCase())))){ deps.push")
rep(A, "? 'province' : estMicroEtat(d) ? 'pays' : 'département';   // patch576", "? 'province' : estMicroEtat(d) || estMicroS4(d) ? 'pays' : 'département';   // patch576")
rep(A, "  : d === 'P20' ? 'aux Açores (Portugal)'", "  : estMicroS4(d) ? S4_MICRO[d].dans   // patch578\n  : d === 'P20' ? 'aux Açores (Portugal)'")
# la bulle : un micro-État se montre sur la carte du pays de son paquet
rep(A, "  const pays = s4PaysDep(d) || (estCanton(d) ? 'CH'", "  const pays = s4PaysDep(d) || (estMicroS4(d) ? S4_MICRO[d].pays : estCanton(d) ? 'CH'")
rep(A, "for(const d in C) if(s4PaysDep(d) === pays) du[d] = C[d];", "for(const d in C) if(s4PaysDep(d) === pays || (estMicroS4(d) && S4_MICRO[d].pays === pays)) du[d] = C[d];")
rep(A, "fetch('data/contours-s4.json?v=1'", "fetch('data/contours-s4.json?v=2'")
rep(A, "      SAISON4 ? 'data/contours-s4.json?v=1' : null,", "      SAISON4 ? 'data/contours-s4.json?v=2' : null,")
rep(A, "(['voisins.json', 'espagne-terre.json', 'espagne-frontiere.json'].includes(f) ? '?v=2' : '?v=1')",
       "(['voisins.json', 'espagne-terre.json', 'espagne-frontiere.json', 's4-terre.json', 's4-frontiere.json', 'voisins-s4.json'].includes(f) ? '?v=2' : '?v=1')")

# codes, badges, rangs
rep(A, "function estS4Code(code){ return !!s4PaysCode(code); }", "function estS4Code(code){ return !!s4PaysCode(code) || !!microS4Code(code); }   // patch578 : micro-États compris")
rep(A, "function s4Classe(code){ const p = s4PaysCode(code); return p ? ' s4-' + p.toLowerCase() : ''; }",
"""function s4Classe(code){ const p = s4PaysCode(code), m = microS4Code(code); return p ? ' s4-' + p.toLowerCase() : m ? ' s4-' + S4_MICRO[m].pre.toLowerCase() : ''; }
// patch578 : les drapeaux des micro-États
function microDrapeau(dep){
  const v = (a, b) => `<svg viewBox="0 0 3 2" aria-hidden="true"><rect width="3" height="2" fill="${b}" stroke="none"/><rect width="1.5" height="2" fill="${a}" stroke="none"/></svg>`;
  const h = (a, b) => `<svg viewBox="0 0 3 2" aria-hidden="true"><rect width="3" height="2" fill="${b}" stroke="none"/><rect width="3" height="1" fill="${a}" stroke="none"/></svg>`;
  return dep === 'SMR' ? h('#fff', '#5EB6E4') : dep === 'VAT' ? v('#FFE000', '#fff') : dep === 'LIE' ? h('#002B7F', '#CE1126') : v('#fff', '#CF142B');
}
function s4RangLong(code){ const m = microS4Code(code); return 'Rang ' + (m ? S4_MICRO[m].dans : S4_INFOS[s4PaysCode(code)].dans); }
function s4RangCourt(code){ return microS4Code(code) ? 'Rang' : S4_INFOS[s4PaysCode(code)].rang; }""")
rep(A, "function s4Badge(code, mini){\n  const p = s4PaysCode(code);\n",
"""function s4Badge(code, mini){
  const m = microS4Code(code);
  if(m) return `<span class="ch-badge s4-badge s4-badge-${S4_MICRO[m].pre.toLowerCase()}${mini ? ' ch-mini' : ''}" title="Commune : ${S4_MICRO[m].nom}">${microDrapeau(m)}${mini ? '' : '<b>' + S4_MICRO[m].nom + '</b>'}</span>`;
  const p = s4PaysCode(code);
""")
rep(A, "estS4Code(code) ? 'Rang ' + S4_INFOS[s4PaysCode(code)].dans : 'Rang national'", "estS4Code(code) ? s4RangLong(code) : 'Rang national'")
rep(A, "estS4Code(draw.code) ? S4_INFOS[s4PaysCode(draw.code)].rang : 'Rang'", "estS4Code(draw.code) ? s4RangCourt(draw.code) : 'Rang'")
rep(A, "function paysDuCode(code){ return s4PaysCode(code) || (estSuisseCode(code)", "function paysDuCode(code){ return s4PaysCode(code) || (microS4Code(code) ? S4_MICRO[microS4Code(code)].pays : estSuisseCode(code)")

# Terra : les totaux par rareté d'un paquet comptent ses micro-États (numérotés à part : leur « n° x / y » ne remplace pas le total du pays)
rep(A, "  for(const e of terraCollection.values()) if(paysDuCode(e.code) === p && e.tierSize) t[e.tier.id] = Number(e.tierSize);",
"""  for(const e of terraCollection.values()) if(paysDuCode(e.code) === p && e.tierSize && !microS4Code(e.code)) t[e.tier.id] = Number(e.tierSize);
  if(SAISON4) for(const d in S4_MICRO) if(S4_MICRO[d].pays === p) for(const k in S4_MICRO[d].tiers) t[k] = (t[k] || 0) + S4_MICRO[d].tiers[k];   // patch578""")

# paquet de département
rep(A, "&& (!estDepS4(d) || SAISON4_OUVERTE));   // patch576", "&& ((!estDepS4(d) && !estMicroS4(d)) || SAISON4_OUVERTE));   // patch576, patch578")
rep(A, ": estDepS4(d) ? S4_INFOS[s4PaysDep(d)].nom : 'France';\n}", ": estDepS4(d) ? S4_INFOS[s4PaysDep(d)].nom : estMicroS4(d) ? (S4_MICRO[d].pays === 'CH' ? 'Suisse' : 'Italie') : 'France';\n}")
rep(A, "  return s4PaysDep(d) || (estCanton(d) ? 'CH' : estProvinceBe(d) ? 'BE' : estCantonLu(d) ? 'LU' : (estProvinceEs(d) || d === 'AND') ? 'ES' : 'FR');   // patch576",
       "  return s4PaysDep(d) || (estMicroS4(d) ? S4_MICRO[d].pays : estCanton(d) ? 'CH' : estProvinceBe(d) ? 'BE' : estCantonLu(d) ? 'LU' : (estProvinceEs(d) || d === 'AND') ? 'ES' : 'FR');   // patch576, patch578")

rep('style.css', ".s4-badge svg{ width:15px; height:10px;", """.s4-badge-sm{ background:#2F7FB5; } .s4-badge-va{ background:#8A6D00; } .s4-badge-li{ background:#002B7F; } .s4-badge-mt{ background:#A80F22; }   /* patch578 */
.card.s4-sm .carte-lisere span:nth-child(1), .mini.s4-sm .mini-lisere span:nth-child(1){ background:#fff; }
.card.s4-sm .carte-lisere span:nth-child(2), .mini.s4-sm .mini-lisere span:nth-child(2){ background:linear-gradient(90deg, #fff 50%, #5EB6E4 50%); }
.card.s4-sm .carte-lisere span:nth-child(3), .mini.s4-sm .mini-lisere span:nth-child(3){ background:#5EB6E4; }
.card.s4-va .carte-lisere span:nth-child(1), .mini.s4-va .mini-lisere span:nth-child(1){ background:#FFE000; }
.card.s4-va .carte-lisere span:nth-child(2), .mini.s4-va .mini-lisere span:nth-child(2){ background:linear-gradient(90deg, #FFE000 50%, #fff 50%); }
.card.s4-va .carte-lisere span:nth-child(3), .mini.s4-va .mini-lisere span:nth-child(3){ background:#fff; }
.card.s4-li .carte-lisere span:nth-child(1), .mini.s4-li .mini-lisere span:nth-child(1){ background:#002B7F; }
.card.s4-li .carte-lisere span:nth-child(2), .mini.s4-li .mini-lisere span:nth-child(2){ background:linear-gradient(90deg, #002B7F 50%, #CE1126 50%); }
.card.s4-li .carte-lisere span:nth-child(3), .mini.s4-li .mini-lisere span:nth-child(3){ background:#CE1126; }
.card.s4-mt .carte-lisere span:nth-child(1), .mini.s4-mt .mini-lisere span:nth-child(1){ background:#fff; }
.card.s4-mt .carte-lisere span:nth-child(2), .mini.s4-mt .mini-lisere span:nth-child(2){ background:linear-gradient(90deg, #fff 50%, #CF142B 50%); }
.card.s4-mt .carte-lisere span:nth-child(3), .mini.s4-mt .mini-lisere span:nth-child(3){ background:#CF142B; }
.s4-badge svg{ width:15px; height:10px;""")

I = 'index.html'
rep(I, "<h2>Italie, Allemagne, Pays-Bas, Portugal<small>19 297 communes de plus</small></h2>", "<h2>Italie, Allemagne, Pays-Bas, Portugal<small>19 386 communes de plus, avec quatre micro-États</small></h2>")
rep(I, "            <p><b>Front</b> : elles sortent des paquets du Front et s'assiègent comme les autres ; les frontières ne comptent pas pour la proximité.",
"""            <p>Avec eux, quatre <b>micro-États</b> : <b>Saint-Marin</b> (9 castelli), le <b>Vatican</b> (une seule commune, légendaire), le <b>Liechtenstein</b> (11 communes) et <b>Malte</b> (68 conseils locaux). Chacun compte comme un « département » et une région à lui, comme Andorre et Monaco. Dans Terra, Saint-Marin, le Vatican et Malte tombent dans le paquet Italie, le Liechtenstein dans le paquet Suisse. Leur rareté suit les seuils de population français.</p>
            <p><b>Front</b> : elles sortent des paquets du Front et s'assiègent comme les autres ; les frontières ne comptent pas pour la proximité.""")
rep(I, "Açores et Madère © contributeurs d'OpenStreetMap (ODbL) ; population Wikidata.", "Açores et Madère © contributeurs d'OpenStreetMap (ODbL) ; population Wikidata. Saint-Marin, Vatican, Liechtenstein, Malte : contours © contributeurs d'OpenStreetMap (ODbL), population Wikidata.")
print('patch578 : fini')
