# patch587 : Vue relief, les communes se lisent mieux (retour de Nataël du 03/12 : « on ne voit plus trop les communes »).
# Sur l'image du relief, les limites entre communes sont plus épaisses et plus franches (l'ombre du relief et les motifs les noyaient).
# Dans relief3d.js : le relief est moins exagéré quand on est près (2,3 de loin → 1,6 de près), les ombres sont moins dures.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', """      ctx.fillStyle = 'rgba(22,48,79,0.75)';
      ctx.strokeStyle = '#20406A'; ctx.lineWidth = trait(0.6);""", """      const rl = (window.R3 && R3.peint) ? 2 : 1, ra = rl > 1 ? 1.7 : 1;   // patch587 : en relief, des limites de communes plus franches
      ctx.fillStyle = 'rgba(22,48,79,0.75)';
      ctx.strokeStyle = rl > 1 ? '#2C5488' : '#20406A'; ctx.lineWidth = trait(0.6 * rl);""")
rep('app.js', "      const interieur = Math.max(0, Math.min(1, (mapZoom - 4) / 4));", "      const interieur = rl > 1 ? 1 : Math.max(0, Math.min(1, (mapZoom - 4) / 4));")
rep('app.js', """            ctx.globalAlpha = opaciteJoueur(id, 0.55 * interieur);
            ctx.strokeStyle = '#07111F'; ctx.lineWidth = trait(0.7); ctx.stroke(p);""", """            ctx.globalAlpha = opaciteJoueur(id, Math.min(1, 0.55 * ra) * interieur);
            ctx.strokeStyle = '#07111F'; ctx.lineWidth = trait(0.7 * rl); ctx.stroke(p);""")
rep('app.js', """          ctx.globalAlpha = opaciteJoueur(id, 0.55 * interieur);
          ctx.strokeStyle = j.fonce; ctx.lineWidth = trait(0.7); ctx.stroke(p);""", """          ctx.globalAlpha = opaciteJoueur(id, Math.min(1, 0.55 * ra) * interieur);
          ctx.strokeStyle = rl > 1 ? '#07111F' : j.fonce; ctx.lineWidth = trait(0.7 * rl); ctx.stroke(p);""")
rep('app.js', "if(interieur > 0){ ctx.globalAlpha = opaciteJoueur(id, 0.45 * interieur); ctx.strokeStyle = '#07111F'; ctx.lineWidth = trait(0.7); ctx.stroke(p); }",
    "if(interieur > 0){ ctx.globalAlpha = opaciteJoueur(id, Math.min(1, 0.45 * ra) * interieur); ctx.strokeStyle = '#07111F'; ctx.lineWidth = trait(0.7 * rl); ctx.stroke(p); }")

# ---- les indications à plat (idée de H34VEN, 03/12) : marqueurs, bâtiments, garnisons, jauges de siège, cibles du clan,
# couronnes et étiquettes de bombes sont peints sur un calque à part ; relief3d.js les affiche droits, par-dessus le relief.
rep('app.js', """function peindreMer(ctx){""", """// patch587 : une indication peinte sur le calque du relief (centre et demi-tailles en unités de carte)
function r3T(x, y, rx, ry, px){ if(window.R3 && R3.peint && R3.ctxCalque) R3.tampon(x, y, rx, ry == null ? rx : ry, px); }
function peindreMer(ctx){""")
rep('app.js', """  if(CALQUES.raretes) dessinerMarqueursCanvas(ctx, liste, joueurs, k, mode === 'depts');""",
    """  if(window.R3 && R3.peint) ctx = R3.calque(ctx);   // patch587 : la suite va sur le calque des indications
  if(CALQUES.raretes) dessinerMarqueursCanvas(ctx, liste, joueurs, k, mode === 'depts');""")
rep('app.js', """  if(SAISON4) dessinerCapitales(ctx);   // patch577
  dessinerNomsRegions(ctx);
  }""", """  if(SAISON4) dessinerCapitales((window.R3 && R3.peint && R3.ctxCalque) || ctx);   // patch577
  dessinerNomsRegions(ctx);
  }""")
rep('app.js', """    if(x < -r * 2 || y < -r * 2 || x > CV.largeur * d + r * 2 || y > CV.hauteur * d + r * 2) continue;
    ctx.beginPath();   // une couronne""", """    if(x < -r * 2 || y < -r * 2 || x > CV.largeur * d + r * 2 || y > CV.hauteur * d + r * 2) continue;
    r3T(x, y, r * 1.6, r * 1.6, true);   // patch587
    ctx.beginPath();   // une couronne""")
rep('app.js', """      ctx.beginPath(); ctx.arc(c.x, c.y, (seuleLoin === 'rare' ? 2.4 : 3.2) * e, 0, Math.PI * 2);""",
    """      r3T(c.x, c.y, 5 * e);   // patch587
      ctx.beginPath(); ctx.arc(c.x, c.y, (seuleLoin === 'rare' ? 2.4 : 3.2) * e, 0, Math.PI * 2);""")
rep('app.js', """    ctx.globalAlpha = opaciteJoueur(c.joueur, 1);
    if(au){ dessinerEtoileAurore""", """    ctx.globalAlpha = opaciteJoueur(c.joueur, 1);
    r3T(x, y, (au ? 12 : c.tier === 'legendaire' ? 9 : 4.5) * e);   // patch587
    if(au){ dessinerEtoileAurore""")
rep('app.js', """      const cx = x + 9 * e + r + i * (2 * r + 2 * e), cy = y;
      ctx.globalAlpha = bt[t].pret ? 1 : 0.65;""", """      const cx = x + 9 * e + r + i * (2 * r + 2 * e), cy = y;
      r3T(cx, cy, r * 2);   // patch587
      ctx.globalAlpha = bt[t].pret ? 1 : 0.65;""")
rep('app.js', """    const cx = x - (h * 0.5 + 6) * u, cy = y;   // à gauche du point (les bâtiments sont à droite)
    ctx.save();""", """    const cx = x - (h * 0.5 + 6) * u, cy = y;   // à gauche du point (les bâtiments sont à droite)
    r3T(cx, cy, h * u * 0.95);   // patch587
    ctx.save();""")
rep('app.js', """    const coul = j.moi ? '#F0B429' : '#E5484D';
    ctx.save();
    ctx.lineCap = 'round';""", """    const coul = j.moi ? '#F0B429' : '#E5484D';
    r3T(c.x, c.y, rayon + ep + 6 * u);   // patch587
    ctx.save();
    ctx.lineCap = 'round';""")
rep('app.js', """      const w = ctx.measureText(txt).width + 8 * u, h = 15 * u, x = c.x - w / 2, y = c.y + rayon + 4 * u;""",
    """      const w = ctx.measureText(txt).width + 8 * u, h = 15 * u, x = c.x - w / 2, y = c.y + rayon + 4 * u;
      r3T(c.x, y + h / 2, w / 2 + 2 * u, h / 2 + 2 * u);   // patch587""")
rep('app.js', """    ctx.save();
    ctx.lineCap = 'round';
    ctx.beginPath(); ctx.arc(c.x, c.y, r, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(7,17,31,.85)'; ctx.lineWidth = 4.4 * u; ctx.stroke();""", """    r3T(c.x, c.y, r * 2.4);   // patch587
    ctx.save();
    ctx.lineCap = 'round';
    ctx.beginPath(); ctx.arc(c.x, c.y, r, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(7,17,31,.85)'; ctx.lineWidth = 4.4 * u; ctx.stroke();""")
# les bombes : le cercle reste au sol, l'étiquette passe sur le calque
rep('app.js', """    ctx.save();
    ctx.beginPath(); ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(229,72,77,0.15)'; ctx.fill();
    ctx.setLineDash([trait(6), trait(4)]);
    ctx.strokeStyle = 'rgba(255,90,82,0.95)'; ctx.lineWidth = trait(1.8); ctx.stroke();
    ctx.setLineDash([]);
    const f = trait(11),""", """    const cs = (window.R3 && R3.peint && R3.ctxSol) || ctx;   // patch587 : en relief, le cercle reste posé au sol
    cs.save();
    cs.beginPath(); cs.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
    cs.fillStyle = 'rgba(229,72,77,0.15)'; cs.fill();
    cs.setLineDash([trait(6), trait(4)]);
    cs.strokeStyle = 'rgba(255,90,82,0.95)'; cs.lineWidth = trait(1.8); cs.stroke();
    cs.setLineDash([]);
    cs.restore();
    const f = trait(11),""")
rep('app.js', """    poses.push(r); BOMBE_ETIQS.push(Object.assign({ z }, r));
    ctx.fillStyle = 'rgba(229,72,77,0.92)';""", """    poses.push(r); BOMBE_ETIQS.push(Object.assign({ z }, r));
    r3T(cx, y + h / 2, w / 2 + trait(2), h / 2 + trait(2));   // patch587
    ctx.save();
    ctx.fillStyle = 'rgba(229,72,77,0.92)';""")
