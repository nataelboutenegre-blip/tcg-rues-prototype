# patch590 : saison 4, les règles de relief (idée de H34VEN, chiffres validés le 6/12 à 21 h 13). Côté serveur : s4-8 (éteint), s4-9 (allumage).
# - feuille de siège : une ligne « Relief » (altitude de la cible, commune de départ, dénivelé, énergie en plus ou en moins)
# - fiche de la Forteresse : la zone suit le relief
# - règles : un paragraphe, montré quand le serveur allume le relief (BATIMENTS.relief.actif)
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', """function s4SiegeLigne(a, procheTxt, multTxt){""", """// patch590 : la pente (s4-8). a.pente n'arrive que si le relief est allumé et qu'une de mes communes est à 20 km.
function s4Relief(){ const R = BATIMENTS && BATIMENTS.relief; return !!(R && Number(R.actif) >= 1); }
function s4ReliefR(k, d){ const R = BATIMENTS && BATIMENTS.relief; return R && R[k] != null ? Number(R[k]) : d; }
function s4PenteLigne(a){
  const p = a && a.pente;
  if(!p) return '';
  const d = Number(p.delta) || 0, pct = Number(p.pct) || 0;
  const sgn = (x) => x > 0 ? '+' : x < 0 ? '−' : '';
  const effet = pct ? `<b class="${pct > 0 ? 'sg-moins' : 'sg-plus'}">${sgn(pct)}${Math.abs(pct)} % d’énergie</b>` : 'pas d’effet';
  return `<div class="sg-l s4-pente"><span>Relief</span><span>${nbFr(p.cible_alt)} m, depuis ${echapperHtml(p.depart_nom || '')} (${nbFr(p.depart_alt)} m) : ${d ? `${sgn(d)}${nbFr(Math.abs(d))} m · ` : ''}${effet}</span></div>`;
}
function s4SiegeLigne(a, procheTxt, multTxt){""")
rep('app.js', """function s4SiegeLigne(a, procheTxt, multTxt){
  if(!a.troupes_actives)""", """function s4SiegeLigne(a, procheTxt, multTxt){
  if(a.pente && Number(a.pente.cout) > 0){   // patch590 : la pente a sa ligne ; celle des troupes garde son effet sans elle
    const m = Math.round((Number(a.mult) * Number(a.pente.cout) - 1) * 100);
    multTxt = m ? `<b class="${m > 0 ? 'sg-plus' : 'sg-moins'}">${m > 0 ? '+' : '−'}${Math.abs(m)} % de dégâts</b>` : 'dégâts normaux';
  }
  if(!a.troupes_actives)""")
rep('app.js', """      ${typeof s3SiegeLigne === 'function' ? s3SiegeLigne(a) : ''}""", """      ${typeof s4PenteLigne === 'function' ? s4PenteLigne(a) : ''}
      ${typeof s3SiegeLigne === 'function' ? s3SiegeLigne(a) : ''}""")
rep('app.js', """et <b>+${btReglage('forteresse_appui', 5)} %</b> à tes attaques à moins de ${btReglage('rayon_km', 20)} km.""",
    """et <b>+${btReglage('forteresse_appui', 5)} %</b> à tes attaques à moins de ${btReglage('rayon_km', 20)} km${typeof s4Relief === 'function' && s4Relief() ? ' (plus loin vers le bas, moins loin vers le haut : la zone suit le relief)' : ''}.""")
rep('app.js', """    document.body.classList.toggle('port-on', !!BATIMENTS.ports_ouverts);""", """    document.body.classList.toggle('port-on', !!BATIMENTS.ports_ouverts);
    document.body.classList.toggle('relief-r-on', s4Relief());   // patch590""")
rep('index.html', """            <p data-s3="missile">""", """            <p data-s3="relief-r"><b>Relief</b> : monter coûte. Le dénivelé se mesure entre l'altitude moyenne de ta cible et celle de <b>ta commune la plus proche</b> (à moins de 20 km) : <b>+10 % d'énergie par 250 m</b> de montée (jusqu'à +60 %), <b>5 % de moins par 250 m</b> de descente (jusqu'à −20 %). Par l'Artillerie ou le Port, pas de pente. La zone d'une <b>Forteresse</b> suit aussi le relief : <b>10 % plus loin par 250 m</b> vers les communes plus basses qu'elle, 10 % moins loin vers les plus hautes (entre la moitié et une fois et demie de sa portée). La feuille de siège montre l'altitude et le dénivelé.</p><!-- patch590 -->
            <p data-s3="missile">""")
rep('style.css', """/* patch457 : les règles de l'Artillerie, de la Centrale et des ordres, montrées quand le serveur les allume */""", """/* patch590 : les règles de relief, montrées quand le serveur les allume */
#panel-regles [data-s3="relief-r"]{ display:none !important; }
body.relief-r-on #panel-regles [data-s3="relief-r"]{ display:revert !important; }
/* patch457 : les règles de l'Artillerie, de la Centrale et des ordres, montrées quand le serveur les allume */""")
