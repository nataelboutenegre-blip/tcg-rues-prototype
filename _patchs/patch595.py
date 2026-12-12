# patch595 : le jour J de la saison 4 (dimanche 13/12/2026). À appliquer APRÈS la clôture et les SQL du jour J
# (cloture_s3_s4, s4-2, s4-7, s4-6, s4-9, s4-11), puis maj-version.py et push.
# - SAISON4_OUVERTE et RELIEF_OUVERT à true : les 4 pays, les micro-États, les capitales et la vue relief ;
# - une pastille rouge sur le bouton « Relief » tant que le joueur ne l'a pas ouvert une fois (décision du 06/12) ;
# - les mentions légales des nouvelles données (Italie, Allemagne, Pays-Bas, Portugal, micro-États, relief) ;
# - la ligne de la cloche du 13/12.
import os, sys, json
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

# ---------- 1. on ouvre ----------
rep('app.js', "const SAISON4_OUVERTE = false;", "const SAISON4_OUVERTE = true;   // 13/12/2026 : la saison 4 (patch595)")
rep('app.js', "const RELIEF_OUVERT = false;", "const RELIEF_OUVERT = true;   // 13/12/2026 : la vue relief, au bouton (patch595)")

# ---------- 2. la pastille rouge du bouton Relief ----------
rep('app.js', """  muet(b); b.addEventListener('click', (e) => { e.stopPropagation(); reliefBasculer(); });
  wrap.appendChild(b);""", """  let vu = false; try{ vu = localStorage.getItem('tf-relief-vu') === '1'; }catch(e){}
  if(!vu){ b.classList.add('neuf'); b.insertAdjacentHTML('beforeend', '<span class="map-relief-pastille" aria-hidden="true"></span>'); b.setAttribute('aria-label', 'Relief : nouveau'); }   // patch595
  muet(b); b.addEventListener('click', (e) => { e.stopPropagation(); reliefBasculer(); });
  wrap.appendChild(b);""")
rep('app.js', """    if(oui){ await reliefCharger(); fermerPanneau(); if(RG.actif) rgBasculer(false); await R3.activer(true); }""",
    """    if(oui){
      try{ localStorage.setItem('tf-relief-vu', '1'); }catch(e){}   // patch595 : la pastille s'en va une fois le relief ouvert
      if(b){ b.classList.remove('neuf'); b.querySelector('.map-relief-pastille')?.remove(); b.removeAttribute('aria-label'); }
      await reliefCharger(); fermerPanneau(); if(RG.actif) rgBasculer(false); await R3.activer(true);
    }""")
p = os.path.join(R, 'style.css'); t = open(p, encoding='utf-8').read()
if 'map-relief-pastille' in t: print('style.css : déjà fait')
else:
    open(p, 'w', encoding='utf-8').write(t.rstrip('\n') + """

/* ---------- patch595 : la pastille rouge du bouton Relief (jusqu'à la première ouverture) ---------- */
.map-relief-btn.neuf{ overflow:visible; }
.map-relief-pastille{ position:absolute; top:-4px; right:-4px; width:11px; height:11px; border-radius:50%; background:#E5484D;
  box-shadow:0 0 0 2px #0B1830; pointer-events:none; }
.map-relief-pastille::after{ content:''; position:absolute; inset:0; border-radius:50%; background:#E5484D; animation:reliefPastille 1.8s ease-out infinite; }
@keyframes reliefPastille{ 0%{ transform:scale(1); opacity:.7; } 100%{ transform:scale(2.4); opacity:0; } }
@media (prefers-reduced-motion: reduce){ .map-relief-pastille::after{ animation:none; display:none; } }
"""); print('style.css : ok')

# ---------- 3. les mentions légales ----------
rep('mentions-legales.html', """<p>Les communes suisses (noms officiels, populations, contours) et les lacs proviennent de swissBOUNDARIES3D""",
"""<p>Italie : contours des communes, des provinces et des régions, source : <a href="https://www.istat.it" rel="noopener">Istat</a> (confini delle unità amministrative a fini statistici, 2026), sous licence <a href="https://creativecommons.org/licenses/by/4.0/deed.fr" rel="noopener">CC BY 4.0</a>, contours simplifiés par TerraFront ; population : Wikidata.</p>
<p>Allemagne : contours et population, © GeoBasis-DE / <a href="https://www.bkg.bund.de" rel="noopener">BKG</a> (2026), sous licence <a href="https://www.govdata.de/dl-de/by-2-0" rel="noopener">Datenlizenz Deutschland – Namensnennung – Version 2.0</a>, contours simplifiés et regroupés par TerraFront.</p>
<p>Pays-Bas : contours et population, source : <a href="https://www.cbs.nl" rel="noopener">CBS</a> (Centraal Bureau voor de Statistiek), par <a href="https://www.pdok.nl" rel="noopener">PDOK</a>, sous licence <a href="https://creativecommons.org/licenses/by/4.0/deed.fr" rel="noopener">CC BY 4.0</a>, contours simplifiés par TerraFront.</p>
<p>Portugal : « Informação geográfica cedida pela Direção-Geral do Território » (Carta Administrativa Oficial de Portugal, CAOP), sous licence <a href="https://creativecommons.org/licenses/by/4.0/deed.fr" rel="noopener">CC BY 4.0</a>, contours simplifiés par TerraFront ; Açores et Madère : contours © <a href="https://www.openstreetmap.org/copyright" rel="noopener">contributeurs d'OpenStreetMap</a>, sous licence ODbL ; population : Wikidata.</p>
<p>Saint-Marin, Vatican, Liechtenstein et Malte : contours © <a href="https://www.openstreetmap.org/copyright" rel="noopener">contributeurs d'OpenStreetMap</a>, sous licence ODbL ; population : Wikidata.</p>
<p>Relief (vue relief et altitudes des communes) : dalles « Terrain Tiles » de Mapzen, sur Amazon Web Services Open Data. Europe terrain data produced using Copernicus data and information funded by the European Union – EU-DEM layers ; Austria terrain data © offene Daten Österreichs – Digitales Geländemodell (DGM) Österreich ; global ETOPO1 terrain data U.S. National Oceanic and Atmospheric Administration ; global GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey.</p>
<p>Les communes suisses (noms officiels, populations, contours) et les lacs proviennent de swissBOUNDARIES3D""")

# ---------- 4. la cloche ----------
p = os.path.join(R, 'data/nouveautes.json'); d = json.load(open(p, encoding='utf-8'))
if any(x.get('date') == '2026-12-13' for x in d): print('nouveautes.json : déjà fait')
else:
    d.insert(0, {"date": "2026-12-13", "nouveautes": [
        "🌍 La saison 4 est ouverte ! Quatre nouveaux pays : l'Italie, l'Allemagne, les Pays-Bas et le Portugal (avec les Açores et Madère), plus Saint-Marin, le Vatican (légendaire), le Liechtenstein et Malte. Plus de 19 000 communes à prendre.",
        "👑 Les capitales (Paris, Madrid, Rome, Berlin, Lisbonne, Amsterdam, Bruxelles, Berne, Luxembourg) rapportent 2 000 points au classement des clans. Paris compte pour le clan qui tient au moins 11 arrondissements.",
        "⛰️ La carte en relief : touche « Relief » sur la carte pour la pencher et voir les montagnes. Et le relief compte : attaquer en montée coûte plus d'énergie (+10 % par 250 m, jusqu'à +60 %), en descente moins (−5 % par 250 m) ; la zone d'une forteresse va plus loin vers le bas, moins loin vers le haut (idée de H34VEN).",
        "⚔️ Les troupes : la population de tes communes à 20 km de ta cible renforce ton siège (jusqu'à +30 %). ⚓ Le Port : un par joueur, sur une commune du littoral ; tes troupes autour du Port comptent contre les côtes à portée (150 km, puis 200 et 300 km).",
        "🎟️ Le pass « Sommets d'hiver » : deux récompenses par niveau, une pour tous et une pour le pass (3,50 €), avec la Collection Cimes dès l'achat. Fin de la saison le dimanche 10 janvier à 10 h."],
        "correctifs": []})
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('nouveautes.json : ok')
