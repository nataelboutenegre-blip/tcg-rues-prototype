# patch575 : carte en « Raretés » — toucher une rareté de la légende n'affiche qu'elle (idée d'Arkhannou, 02/12)
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
rep('app.js', """figer: false, couleur: 'joueurs', clanVue: 'contour' };""", """figer: false, couleur: 'joueurs', clanVue: 'contour', rarSeule: null };   // patch575 : rarSeule""")
rep('app.js', """          ctx.globalAlpha = opaciteJoueur(id, 0.9);
          ctx.fillStyle = COULEURS_FILTRE[t] || '#7E8BA0'; ctx.fill(p);""", """          const eteinte = CALQUES.rarSeule && CALQUES.rarSeule !== t;   // patch575 : une seule rareté affichée
          ctx.globalAlpha = eteinte ? 1 : opaciteJoueur(id, 0.9);
          ctx.fillStyle = eteinte ? '#1C2B45' : (COULEURS_FILTRE[t] || '#7E8BA0'); ctx.fill(p);""")
rep('app.js', """      const b = e.target.closest('[data-couleur]');
      if(!b || b.dataset.couleur === CALQUES.couleur) return;""", """      const rs = e.target.closest('[data-rarseule]');   // patch575
      if(rs){
        CALQUES.rarSeule = CALQUES.rarSeule === rs.dataset.rarseule ? null : rs.dataset.rarseule;
        enregistrerCalques(); couleursRendre(); CV.donneesSignature = ''; demanderDessin();
        return;
      }
      const b = e.target.closest('[data-couleur]');
      if(!b || b.dataset.couleur === CALQUES.couleur) return;""")
rep('app.js', """    ${r ? `<span class="mc-leg">${['commun', 'peucommun', 'rare', 'epique', 'legendaire'].map(t => `<span><i style="background:${COULEURS_FILTRE[t]}"></i>${LIB[t]}</span>`).join('')}</span>` : ''}""",
"""    ${r ? `<span class="mc-leg">${['commun', 'peucommun', 'rare', 'epique', 'legendaire'].map(t => { const s = CALQUES.rarSeule === t, off = CALQUES.rarSeule && !s;   // patch575 : boutons
        return `<button type="button" class="mc-rar${s ? ' on' : ''}${off ? ' off' : ''}" data-rarseule="${t}" aria-pressed="${s}"><i style="background:${COULEURS_FILTRE[t]}"></i>${LIB[t]}${s ? ' seules' : ''}</button>`; }).join('')}</span>
      <span class="mc-aide">${CALQUES.rarSeule ? 'Touche-la encore pour tout revoir.' : 'Touche une rareté pour ne voir qu’elle.'}</span>` : ''}""")
rep('style.css', """.mc-leg i{ display:inline-block; width:9px; height:9px; border-radius:3px; margin-right:4px; vertical-align:-1px; }""",
""".mc-leg i{ display:inline-block; width:9px; height:9px; border-radius:3px; margin-right:4px; vertical-align:-1px; }
/* patch575 : la légende des raretés devient des boutons */
.mc-leg{ gap:5px; }
.mc-rar{ font:inherit; font-size:.74rem; color:#E9EDF3; background:none; border:1px solid rgba(169,188,212,.3); border-radius:8px; padding:3px 7px; cursor:pointer; }
.mc-rar.on{ border-color:#E8B931; background:rgba(232,185,49,.12); }
.mc-rar.off{ color:#6f7f9c; }
.mc-rar.off i{ opacity:.4; }
.mc-aide{ flex-basis:100%; font-size:.7rem; color:var(--brume); }""")
# vue des départements (de loin) : les communes ne sont pas peintes une à une ; on pose un point par commune
# de la rareté choisie (rare, épique ou légendaire), à sa couleur
rep('app.js', """  const rarCouleur = SAISON2 && CALQUES.couleur === 'raretes' && !zoomDepts();   // patch294, patch514
  for(const c of liste){""", """  const rarCouleur = SAISON2 && CALQUES.couleur === 'raretes' && !zoomDepts();   // patch294, patch514
  const seuleLoin = SAISON2 && CALQUES.couleur === 'raretes' && zoomDepts() && ['rare', 'epique', 'legendaire'].includes(CALQUES.rarSeule) ? CALQUES.rarSeule : null;   // patch575
  if(seuleLoin){
    for(const c of liste){
      if(c.tier !== seuleLoin || c.x < vue[0] || c.x > vue[2] || c.y < vue[1] || c.y > vue[3] || !joueurs.get(c.joueur)) continue;
      ctx.globalAlpha = opaciteJoueur(c.joueur, 1);
      ctx.beginPath(); ctx.arc(c.x, c.y, (seuleLoin === 'rare' ? 2.4 : 3.2) * e, 0, Math.PI * 2);
      ctx.fillStyle = COULEURS_FILTRE[seuleLoin]; ctx.fill();
      ctx.strokeStyle = '#07111F'; ctx.lineWidth = 0.8 * e; ctx.stroke();
    }
    ctx.globalAlpha = 1;
    return;
  }
  for(const c of liste){""")
# une seule rareté : les bords des territoires s'effacent un peu, pour que la rareté choisie ressorte
rep('app.js', """          ctx.save();
          ctx.clip(chemin);
          ctx.globalAlpha = opaciteJoueur(id, 1);
          ctx.strokeStyle = j.couleur; ctx.lineWidth = trait(j.moi ? 10 : 8); ctx.stroke(bord);""", """          ctx.save();
          ctx.clip(chemin);
          ctx.globalAlpha = opaciteJoueur(id, CALQUES.rarSeule ? 0.3 : 1);   // patch575
          ctx.strokeStyle = j.couleur; ctx.lineWidth = trait(j.moi ? 10 : 8); ctx.stroke(bord);""")
