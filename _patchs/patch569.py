# patch569 : annuler un déplacement de bâtiment pendant 10 minutes (s3-97, demande d'Arkhannou)
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
# la fiche de la commune
rep('app.js', "      ${prete || route ? '' : btAnnulerHtml(code, 'fonderie')}", "      ${prete ? '' : route ? btDepAnnHtml(ici, 'fonderie') : btAnnulerHtml(code, 'fonderie')}")
rep('app.js', "      ${prete || route ? '' : btAnnulerHtml(code, 'forteresse')}", "      ${prete ? '' : route ? btDepAnnHtml(fort, 'forteresse') : btAnnulerHtml(code, 'forteresse')}")
rep('app.js', "      ${pret || route ? '' : btAnnulerHtml(code, 'banque')}", "      ${pret ? '' : route ? btDepAnnHtml(bq, 'banque') : btAnnulerHtml(code, 'banque')}")
rep('app.js', "      ${pret || A.deplacee ? '' : btAnnulerHtml(code, 'artillerie')}</div>`;", "      ${pret ? '' : A.deplacee ? btDepAnnHtml(A, 'artillerie') : btAnnulerHtml(code, 'artillerie')}</div>`;")
# QG › Bâtiments
rep('app.js', "        ? ligne(ICONE_FONDERIE, x, 'En déplacement · ne produit rien pendant le chantier')", "        ? ligne(ICONE_FONDERIE, x, 'En déplacement · ne produit rien pendant le chantier') + btDepAnnHtml(x, 'fonderie')")
rep('app.js', "        ? ligne(ICONE_FORTERESSE, x, `En déplacement · sans effet pendant le chantier`)", "        ? ligne(ICONE_FORTERESSE, x, `En déplacement · sans effet pendant le chantier`) + btDepAnnHtml(x, 'forteresse')")
rep('app.js', "      : A.deplacee ? `<span class=\"btl-etat cours\">en route · ${formatDuree(btPretDans(A))}</span>`",
              "      : A.deplacee ? `<span class=\"btl-etat cours\">en route · ${formatDuree(btPretDans(A))}</span>${btDepAnnHtml(A, 'artillerie')}`")

p = os.path.join(R, 'app.js'); t = open(p, encoding='utf-8').read()
if 'function btDepAnnHtml' not in t:
    t += r"""

// ---------- patch569 : annuler un déplacement pendant 10 minutes (s3-97) ----------
let btDepAnnArme = null;
function btDepAnnHtml(b, type){
  const fin = b && b.annulable_jusqua ? new Date(b.annulable_jusqua).getTime() - Date.now() : 0;
  if(fin <= 0) return '';
  const k = b.code + '|' + type, a = btDepAnnArme === k, min = Math.max(1, Math.ceil(fin / 60000));
  return `<button type="button" class="bt-annuler bt-dep-ann${a ? ' arme' : ''}" data-bt-dep-ann="${echapperTexte(b.code)}" data-bt-type="${type}">${a
    ? 'Confirmer : le remettre à sa place'
    : `Annuler le déplacement · encore ${min} min`}</button>`;
}
async function btDepAnnuler(code, type){
  const { error } = await sb.rpc('batiment_deplacement_annuler', { p_code: code, p_type: type });
  btDepAnnArme = null;
  if(error) notifier({ type: 'erreur', titre: 'Annuler le déplacement', texte: messageLisible(error.message) });
  else notifier({ type: 'succes', titre: 'Déplacement annulé', texte: `Ton bâtiment est revenu à sa place, prêt, et tes lingots t'ont été rendus.` });
  await chargerBatiments();
  if(panneauCommune && collectionMap.get(panneauCommune)){ const an = panneauAncre; ouvrirPanneau(panneauCommune, an ? an.x : 40, an ? an.y : 40); }
}
document.addEventListener('click', (ev) => {
  const b = ev.target.closest('[data-bt-dep-ann]');
  if(!b || b.disabled) return;
  ev.preventDefault(); ev.stopPropagation();
  const k = b.dataset.btDepAnn + '|' + b.dataset.btType;
  if(btDepAnnArme !== k){
    btDepAnnArme = k;
    b.classList.add('arme'); b.textContent = 'Confirmer : le remettre à sa place';
    return;
  }
  b.disabled = true;
  btDepAnnuler(b.dataset.btDepAnn, b.dataset.btType);
}, true);
"""
    open(p, 'w', encoding='utf-8').write(t); print('app.js : ok (ajout)')
rep('index.html', "6 h de chantier sans production, pas pendant un assaut, et ça ne s'annule pas.<!-- patch384 -->",
    "6 h de chantier sans production, pas pendant un assaut ; tu peux l'annuler pendant <b>10 minutes</b> (elle revient à sa place, prête, et tes lingots sont rendus).<!-- patch384, patch569 -->")
rep('index.html', "6 h de chantier sans effet, pas pendant un assaut, et ça ne s'annule pas.<!-- patch374 -->",
    "6 h de chantier sans effet, pas pendant un assaut ; tu peux l'annuler pendant <b>10 minutes</b> (elle revient à sa place, prête, et tes lingots sont rendus).<!-- patch374, patch569 -->")
