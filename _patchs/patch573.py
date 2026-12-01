# patch573 : le Radar se déplace (s3-100) : « Déplacer le Radar ici » sur la fiche d'une autre de ses communes,
# 10 lingots, 6 h sans effet, annulable 10 min ; fiche et QG › Bâtiments disent qu'il est en route
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
# fiche de la commune où est le Radar : en route + annuler le déplacement
rep('app.js', """    const pret = btPretDans(rd) <= 0, nv = (rd.voit || []).length + (rd.voit_banques || []).length, po = Number(rd.portee_km) || rdReglage('portee_km', 50);   // patch555   // patch375
    html += `<div class="bt bt-radar">
      <div class="bt-haut">${ICONE_RADAR}Radar <b>${pret ? (nv ? nv + ' bâtiment' + (nv > 1 ? 's' : '') + ' en vue' : 'rien en vue') : 'prêt dans ' + formatDuree(btPretDans(rd))}</b></div>
      <p class="bt-txt">Il voit""", """    const pret = btPretDans(rd) <= 0, nv = (rd.voit || []).length + (rd.voit_banques || []).length, po = Number(rd.portee_km) || rdReglage('portee_km', 50);   // patch555   // patch375
    const route = !!rd.deplacee && !pret;   // patch573
    html += `<div class="bt bt-radar">
      <div class="bt-haut">${ICONE_RADAR}Radar <b>${pret ? (nv ? nv + ' bâtiment' + (nv > 1 ? 's' : '') + ' en vue' : 'rien en vue') : (route ? 'en route · ' : '') + 'prêt dans ' + formatDuree(btPretDans(rd))}</b></div>
      <p class="bt-txt">${route ? '<b>Déplacement en cours</b> : il ne voit rien avant la fin du chantier. ' : ''}Il voit""")
rep('app.js', """Visible de tous : si on te prend ${echapperHtml(c.nom)}, il est détruit. Le détail est dans ${nCombat()} › Bâtiments.</p>
      ${pret ? '' : btAnnulerHtml(code, 'radar')}""", """Visible de tous : si on te prend ${echapperHtml(c.nom)}, il est détruit.${pret ? ` Tu peux le déplacer pour ${rdDepPrix()} lingots : « Déplacer le Radar ici » sur une autre de tes communes.` : ''} Le détail est dans ${nCombat()} › Bâtiments.</p>
      ${pret ? '' : route ? btDepAnnHtml(rd, 'radar') : btAnnulerHtml(code, 'radar')}""")
# fiche d'une autre de ses communes : le bouton
rep('app.js', """  if(B.bombes_ouvertes && B.centre && B.centre.code !== code && btPretDans(B.centre) <= 0){   // patch371 : déménager le Centre ici""",
"""  if(B.radars_ouverts && B.radar && B.radar.code !== code && btPretDans(B.radar) <= 0){   // patch573 : déplacer le Radar ici
    const pd = rdDepPrix(), nl = lingotsActuels();
    const bloque = nl < pd ? `Il te faut ${pd} lingots (tu en as ${nl})` : '';
    boutons.push(`<button class="pc-action bt-action${arme('rddep') ? ' arme' : ''}" data-pc="bt-rd-dep" ${bloque ? 'disabled' : ''}>${ICONE_RADAR}<span>${arme('rddep') ? `Confirmer : le Radar de ${echapperHtml(B.radar.nom)} vient ici` : 'Déplacer le Radar ici'}<small>${bloque || `Prêt dans ${h} h · ne voit rien pendant le chantier · annulable 10 min`}</small></span><span class="prix">${pd} ${ICONE_LINGOT}</span></button>`);
  }
  if(B.bombes_ouvertes && B.centre && B.centre.code !== code && btPretDans(B.centre) <= 0){   // patch371 : déménager le Centre ici""")
rep('app.js', """  if(quoi === 'bt-bq-dep'){   // patch375 : en deux temps""", """  if(quoi === 'bt-rd-dep'){   // patch573 : en deux temps
    if(btArme !== code + '|rddep'){ btArme = code + '|rddep'; const a = panneauAncre; ouvrirPanneau(code, a ? a.x : 40, a ? a.y : 40); return; }
    btArme = null; b.disabled = true; radarDeplacer(code); return;
  }
  if(quoi === 'bt-bq-dep'){   // patch375 : en deux temps""")
rep('app.js', """async function banqueDeplacer(code){""", """// patch573 : le Radar se déplace (s3-100)
const rdDepPrix = () => Number(btReglage('radar_deplacer_prix', 10)) || 10;
async function radarDeplacer(code){
  const { error } = await sb.rpc('radar_deplacer', { p_vers: code });
  if(error) notifier({ type: 'erreur', titre: 'Déplacer le Radar', texte: messageLisible(error.message) });
  else {
    const c = collectionMap.get(code);
    notifier({ type: 'succes', titre: 'Radar en route', texte: `${c ? c.nom + ' : p' : 'P'}rêt dans ${btReglage('construction_h', 6)} h. Il ne voit rien d’ici là. Tu peux annuler pendant 10 minutes.` });
  }
  await chargerBatiments();
  if(panneauCommune === code && collectionMap.get(code)){ const a = panneauAncre; ouvrirPanneau(code, a ? a.x : 40, a ? a.y : 40); }
}
async function banqueDeplacer(code){""")
# QG › Bâtiments : en route + annuler le déplacement
rep('app.js', """    const pret = btPretDans(r) <= 0, a = btArme === r.code + '|annuler-radar';
    const fin = pret ? '<span class="btl-etat ok">Actif</span>'
      : btSousAssaut(r.code)""", """    const pret = btPretDans(r) <= 0, a = btArme === r.code + '|annuler-radar', route = !!r.deplacee && !pret;   // patch573
    const fin = pret ? '<span class="btl-etat ok">Actif</span>'
      : route ? (btDepAnnHtml(r, 'radar') || `<span class="btl-etat cours">en route</span>`)
      : btSousAssaut(r.code)""")
rep('app.js', """    const sous = pret ? `Voit à ${po} km autour` : `Prêt dans ${formatDuree(btPretDans(r))} · ${prix} lingots rendus si tu annules`;""",
"""    const sous = pret ? `Voit à ${po} km autour · pour le déplacer (${rdDepPrix()} lingots), touche une autre de tes communes sur la carte` : route ? `En route · prêt dans ${formatDuree(btPretDans(r))}` : `Prêt dans ${formatDuree(btPretDans(r))} · ${prix} lingots rendus si tu annules`;   // patch573""")
# règles
rep('index.html', """et leur propriétaire est prévenu.<!-- patch375 --> Le Radar est visible de tous ; si on prend sa commune, il est détruit.</p>""",
"""et leur propriétaire est prévenu.<!-- patch375 --> Le Radar est visible de tous ; si on prend sa commune, il est détruit. Il se <b>déplace</b> sur une autre de tes communes pour <b>10 lingots</b> (la fiche de la commune) : 6 h de chantier pendant lesquelles il ne voit rien ; tu peux l'annuler pendant <b>10 minutes</b>.<!-- patch573 --></p>""")
