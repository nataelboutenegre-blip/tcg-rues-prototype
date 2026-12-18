# patch611 : la feuille de siège, la nuit (signalé par DORA le 18/12 à 5 h : « −43 % de dégâts » sur toutes les communes).
# La ligne « Tes troupes » affichait l'effet de la nuit (÷ 2 de 0 h à 7 h) mélangé à celui des troupes : 637 troupes, +13 %, × 0,5 = −43 %.
# Les troupes montrent maintenant leur effet seul, et une ligne « Nuit » dit −50 %. Le calcul ne change pas.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', """  const multPct = Math.round((mult - 1) * 100);
  const proches = Number(a.proches) || 0;
  const procheTxt = proches <= 0 ? 'aucune à moins de 20 km' : `<b>${proches}</b> à moins de 20 km`;
  const multTxt = multPct ? `<b class="${multPct > 0 ? 'sg-plus' : 'sg-moins'}">${multPct > 0 ? '+' : '−'}${Math.abs(multPct)} % de dégâts</b>` : 'dégâts normaux';""",
"""  const nuitM = sgNuit() && SG_NUIT_MODE === 'moitie' ? 0.5 : 1;   // patch611 : la nuit a sa ligne, les troupes gardent leur effet seul
  const multPct = Math.round((mult / nuitM - 1) * 100);
  const proches = Number(a.proches) || 0;
  const procheTxt = proches <= 0 ? 'aucune à moins de 20 km' : `<b>${proches}</b> à moins de 20 km`;
  const multTxt = multPct ? `<b class="${multPct > 0 ? 'sg-plus' : 'sg-moins'}">${multPct > 0 ? '+' : '−'}${Math.abs(multPct)} % de dégâts</b>` : 'dégâts normaux';
  const nuitLigne = nuitM < 1 ? `<div class="sg-l"><span>🌙 Nuit (jusqu’à 7 h)</span><span><b class="sg-moins">−50 % de dégâts</b></span></div>` : '';""")
rep('app.js', """      ${typeof s4SiegeLigne === 'function' ? s4SiegeLigne(a, procheTxt, multTxt) : `<div class="sg-l"><span>Tes communes proches</span><span>${procheTxt} · ${multTxt}</span></div>`}""",
    """      ${typeof s4SiegeLigne === 'function' ? s4SiegeLigne(a, procheTxt, multTxt, nuitM) : `<div class="sg-l"><span>Tes communes proches</span><span>${procheTxt} · ${multTxt}</span></div>`}${nuitLigne}""")
rep('app.js', """function s4SiegeLigne(a, procheTxt, multTxt){
  if(a.pente && Number(a.pente.cout) > 0){   // patch590 : la pente a sa ligne ; celle des troupes garde son effet sans elle
    const m = Math.round((Number(a.mult) * Number(a.pente.cout) - 1) * 100);""",
"""function s4SiegeLigne(a, procheTxt, multTxt, nuitM){
  if(a.pente && Number(a.pente.cout) > 0){   // patch590 : la pente a sa ligne ; celle des troupes garde son effet sans elle
    const m = Math.round((Number(a.mult) * Number(a.pente.cout) / (nuitM || 1) - 1) * 100);   // patch611 : sans la nuit""")
