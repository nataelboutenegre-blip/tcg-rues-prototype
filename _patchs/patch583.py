# patch583 : le missile, un tir d'Artillerie (serveur : s3-105). Idée d'ASMFCB (Discord, 03/12/2026).
# Fiche d'une commune adverse à portée de mon Artillerie : « Tirer un missile ici » (deux appuis). La bombe détruit,
# le missile affaiblit : les garnisons à 5 km perdent la moitié de leur énergie, rien n'est soufflé (demande de Nataël).
# Le reste réutilise l'affichage des bombes (côté serveur une bombe de niveau 0 ; rayon < 10 km = missile dans les textes).
import os, sys, json
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:80]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

# 1. les aides
rep('app.js', "function s3ArtR(k, d){ const R = BATIMENTS && BATIMENTS.artillerie_reglages; return R && R[k] != null ? R[k] : d; }",
"""function s3ArtR(k, d){ const R = BATIMENTS && BATIMENTS.artillerie_reglages; return R && R[k] != null ? R[k] : d; }
// patch583 : le missile (un tir d'Artillerie ; côté serveur, une bombe de niveau 0 et de 5 km)
function s3Missile(){ return !!(s3Art() && BATIMENTS.missile && BATIMENTS.missile.ouvert); }
function s3Mi(k, d){ const M = BATIMENTS && BATIMENTS.missile; return M && M[k] != null ? M[k] : d; }
function s3MiDans(){ const p = s3Mi('pret_le', null); return p ? Math.max(0, new Date(p).getTime() - Date.now()) : 0; }
function estMissile(z){ const r = Number(z && z.rayon_km); return r > 0 && r < 10; }
function s3MissileBouton(code, c, mienne){
  if(!s3Missile() || mienne || !c || c.lat == null) return '';
  const A = BATIMENTS.artillerie;
  if(!A || btPretDans(A) > 0) return '';
  const base = collectionMap.get(String(A.code));
  if(!base || base.lat == null) return '';
  const km = distanceKm(Number(base.lat), Number(base.lon), Number(c.lat), Number(c.lon)), po = Number(A.portee_km) || s3ArtR('portee_km', 50);
  if(km > po) return '';
  const prix = s3Mi('prix', 15), r = s3Mi('rayon_km', 5), nl = lingotsActuels(), dans = s3MiDans(), a = btArme === code + '|missile';
  const zone = (BOMBES_ZONES || []).some(z => z.lat != null && distanceKm(Number(z.lat), Number(z.lon), Number(c.lat), Number(c.lon)) < Number(z.rayon_km) + r);
  const bloque = dans > 0 ? `Ton Artillerie recharge : prochain missile dans ${formatDuree(dans)}` : zone ? 'Cette zone est déjà bombardée' : nl < prix ? `Il te faut ${prix} lingots (tu en as ${nl})` : '';
  return `<button class="pc-action bt-action s3-missile${a ? ' arme' : ''}" data-pc="s3-missile" ${bloque ? 'disabled' : ''}><i class="s3-mi-ic" aria-hidden="true">🚀</i><span>${a ? `Confirmer : missile sur ${echapperHtml(c.nom)}` : 'Tirer un missile ici'}<small>${bloque || (a ? `Les garnisons à ${r} km à la ronde perdent la moitié de leur énergie, les tiennes aussi · ton Artillerie devient visible 24 h` : `${r} km à la ronde · garnisons affaiblies de moitié · +${btReglage('bombe_bonus', 15)} % en attaque pendant ${s3Mi('duree_h', 12)} h`)}</small></span><span class="prix">${prix} ${ICONE_LINGOT}</span></button>`;
}""")

# 2. le bouton dans la fiche
rep('app.js', """function s3ActionsFiche(code, c, mienne, allie){
  const out = [];""", """function s3ActionsFiche(code, c, mienne, allie){
  const out = [];
  { const m = s3MissileBouton(code, c, mienne); if(m) out.push(m); }   // patch583""")

# 3. le tir
rep('app.js', """  if(quoi === 's3-art-dep'){
    if(btArme !== code + '|artdep'){ btArme = code + '|artdep'; rouvrir(); return true; }""", """  if(quoi === 's3-missile'){   // patch583
    if(btArme !== code + '|missile'){ btArme = code + '|missile'; rouvrir(); return true; }
    btArme = null; b.disabled = true;
    sb.rpc('missile_tirer', { p_code: code }).then(async ({ data, error }) => {
      if(error) notifier({ type: 'erreur', titre: 'Missile', texte: messageLisible(error.message) });
      else {
        const g = Number(data.garnisons) || 0, en = Number(data.energie) || 0;
        notifier({ type: 'succes', titre: `Missile sur ${data.nom}`, duree: 6000,
          texte: `${g ? `${g} garnison${g > 1 ? 's' : ''} affaiblie${g > 1 ? 's' : ''} (−${en} ⚡)` : 'Aucune garnison dans la zone'} · +${data.bonus} % en attaque dans la zone pendant ${data.duree_h} h.` });
      }
      await chargerBatiments();
      try{ if(typeof demanderDessin === 'function' && canvasActif()){ CV.donneesSignature = null; demanderDessin(); } }catch(e){}
      if(panneauCommune === code) rouvrir();
    });
    return true;
  }
  if(quoi === 's3-art-dep'){
    if(btArme !== code + '|artdep'){ btArme = code + '|artdep'; rouvrir(); return true; }""")

# 4. les textes des alertes : « a tiré un missile » et la bonne durée
rep('app.js', """<b>${a.moi ? 'Tu' : echapperHtml(a.lanceur_pseudo || 'Un joueur')}</b> ${a.moi ? 'as' : 'a'} lâché une bombe sur""",
    """<b>${a.moi ? 'Tu' : echapperHtml(a.lanceur_pseudo || 'Un joueur')}</b> ${a.moi ? 'as' : 'a'} ${estMissile(a) ? 'tiré un missile' : 'lâché une bombe'} sur""")
rep('app.js', """<small>${ilYA(a.le)}${a.etat === 'active' ? ` · +${btReglage('bombe_bonus', 15)} % en attaque dans la zone pendant ${btReglage('bombe_duree_h', 24)} h` : ''}</small>""",
    """<small>${ilYA(a.le)}${a.etat === 'active' ? ` · +${btReglage('bombe_bonus', 15)} % en attaque dans la zone pendant ${estMissile(a) ? s3Mi('duree_h', 12) : btReglage('bombe_duree_h', 24)} h` : ''}</small>""")
rep('app.js', """<span class="gc-ico">💥</span><span class="gc-tx"><b><em>${echapperTexte(a.lanceur_pseudo || 'Un joueur')}</em> a lâché une bombe sur ${echapperTexte(a.cible_nom || '')}</b>""",
    """<span class="gc-ico">${estMissile(a) ? '🚀' : '💥'}</span><span class="gc-tx"><b><em>${echapperTexte(a.lanceur_pseudo || 'Un joueur')}</em> a ${estMissile(a) ? 'tiré un missile' : 'lâché une bombe'} sur ${echapperTexte(a.cible_nom || '')}</b>""")
rep('app.js', """+${btReglage('bombe_bonus', 15)} % en attaque dans la zone pendant 24 h</small></span>`""",
    """+${btReglage('bombe_bonus', 15)} % en attaque dans la zone pendant ${estMissile(a) ? s3Mi('duree_h', 12) : 24} h</small></span>`""")

rep('app.js', """${a.garnisons} garnison${a.garnisons > 1 ? 's' : ''} et ${a.forteresses} forteresse${a.forteresses > 1 ? 's' : ''} soufflée${a.garnisons + a.forteresses > 1 ? 's' : ''}${perte ?""",
    """${estMissile(a) ? `${a.garnisons} garnison${a.garnisons > 1 ? 's' : ''} affaiblie${a.garnisons > 1 ? 's' : ''} de moitié` : `${a.garnisons} garnison${a.garnisons > 1 ? 's' : ''} et ${a.forteresses} forteresse${a.forteresses > 1 ? 's' : ''} soufflée${a.garnisons + a.forteresses > 1 ? 's' : ''}`}${perte ?""")
rep('app.js', """`Tu y perds ${[a.mes_garnisons ?""", """`${estMissile(a) ? 'Énergie divisée par deux pour' : 'Tu y perds'} ${[a.mes_garnisons ?""")

# 5. QG › Bâtiments : l'état du missile sous l'Artillerie ; la fiche de l'Artillerie
rep('app.js', """      ${pret ? `<p class="gl-vide">Pour la déplacer (${s3ArtR('deplacer_prix', 10)} lingots) : ouvre une autre de tes communes sur la carte et choisis « Déplacer l’Artillerie ici ».</p>` : ''}`;""",
    """      ${pret && s3Missile() ? `<p class="gl-vide s3-mi-etat">🚀 <b>Missile ${s3MiDans() > 0 ? 'dans ' + formatDuree(s3MiDans()) : 'prêt'}</b> · ${s3Mi('prix', 15)} lingots, un par ${s3Mi('recharge_h', 24)} h. Ouvre une commune adverse à moins de ${po} km sur la carte et choisis « Tirer un missile ici » : les garnisons à ${s3Mi('rayon_km', 5)} km à la ronde perdent la moitié de leur énergie.</p>` : ''}
      ${pret ? `<p class="gl-vide">Pour la déplacer (${s3ArtR('deplacer_prix', 10)} lingots) : ouvre une autre de tes communes sur la carte et choisis « Déplacer l’Artillerie ici ».</p>` : ''}`;""")
rep('app.js', """ou qu’une bombe tombe ici, elle est détruite.</p>
      ${pret ? '' : A.deplacee ? btDepAnnHtml(A, 'artillerie') : btAnnulerHtml(code, 'artillerie')}</div>`;""",
    """ou qu’une bombe tombe ici, elle est détruite.${s3Missile() ? ` 🚀 <b>Missile ${s3MiDans() > 0 ? 'dans ' + formatDuree(s3MiDans()) : 'prêt'}</b> : ouvre une commune adverse à portée et choisis « Tirer un missile ici ».` : ''}</p>
      ${pret ? '' : A.deplacee ? btDepAnnHtml(A, 'artillerie') : btAnnulerHtml(code, 'artillerie')}</div>`;""")

# 6. le détail du score : un missile ne rapporte rien, il n'a pas de ligne
rep('app.js', "const bombes = (b.bombes || []).map(x => ligne(", "const bombes = (b.bombes || []).filter(x => Number(x.niveau) > 0).map(x => ligne(")

# 7. les règles
rep('app.js', "document.body.classList.toggle('art-on', s3Art());   // patch457 : les règles",
    "document.body.classList.toggle('art-on', s3Art());   // patch457 : les règles\n  document.body.classList.toggle('missile-on', s3Missile());   // patch583")
rep('style.css', 'body.art-on #panel-regles [data-s3="artillerie"],', 'body.missile-on #panel-regles [data-s3="missile"], body.art-on #panel-regles [data-s3="artillerie"],')
rep('index.html', "Prise avec sa commune, soufflée par une bombe. La déplacer : 10 lingots, 6 h sans effet.</p>",
    "Prise avec sa commune, soufflée par une bombe. La déplacer : 10 lingots, 6 h sans effet.</p>\n            <p data-s3=\"missile\"><b>Missile</b> : ton Artillerie peut tirer un <b>missile</b> sur une commune adverse à sa portée (ouvre la commune sur la carte, « Tirer un missile ici »). <b>15 lingots</b>, tir immédiat, <b>un par 24 h</b>. La bombe détruit, le missile <b>affaiblit</b> : dans un rayon de <b>5 km</b>, chaque garnison perd <b>la moitié de son énergie</b> (les tiennes aussi) et ne peut pas être renforcée tant que la zone est active ; aucun bâtiment n'est touché. Puis <b>+15 % de dégâts</b> pour tous dans la zone pendant <b>12 h</b>. Ton nom est donné à l'impact et ton Artillerie devient <b>visible 24 h</b>. Pas de missile sur une zone déjà bombardée. Un missile ne rapporte pas de points au classement.</p>")
rep('style.css', '#panel-regles [data-s3]{ display:none !important; }', '#panel-regles [data-s3]{ display:none !important; }\n.pc-actions .pc-action.s3-missile{ grid-column:1 / -1; }   /* patch583 : le missile, sur toute la largeur */\n.pc-action.s3-missile .s3-mi-ic{ font-style:normal; font-size:1.15rem; line-height:1; flex:none; }')

# 8. les nouveautés
p = os.path.join(R, 'data/nouveautes.json'); d = json.load(open(p, encoding='utf-8'))
ligne = "🚀 Les missiles arrivent : ton Artillerie peut tirer un missile sur une commune adverse à sa portée (ouvre la commune sur la carte, « Tirer un missile ici »). 15 lingots, tir immédiat, un par 24 h. La bombe détruit, le missile affaiblit : dans un rayon de 5 km, les garnisons perdent la moitié de leur énergie et ne peuvent pas être renforcées, puis +15 % de dégâts pour tous pendant 12 h. Aucun bâtiment n'est touché. Ton nom est donné et ton Artillerie devient visible 24 h (idée d'ASMFCB)."
e = next(x for x in d if x.get('date') == '2026-12-03')
if not any('Les missiles arrivent' in x for x in e['nouveautes']):
    e['nouveautes'].insert(0, ligne); open(p, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=1) + '\n'); print('nouveautes : ok')
else: print('nouveautes : déjà fait')
