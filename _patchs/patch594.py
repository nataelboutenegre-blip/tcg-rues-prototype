# patch594 : la roue du Front, affichage des tours offerts (retour d'ASMFCB, 09/12 22 h 03 :
# « ça les mentionne en décalé, et je me suis fait bouffer deux tours »).
# Le serveur compte juste (vérifié sur sa soirée du 09/12 : 8 Relances, 8 tours offerts joués). Trois défauts d'affichage :
#  1. les compteurs changeaient dès le départ de la roue, 4 s avant qu'elle s'arrête : le +1 d'une Relance s'affichait
#     avant la Relance, et un tour offert disparaissait avant le résultat. Ils changent maintenant quand la roue s'arrête ;
#  2. le texte de la Relance promettait « 2 tours de plus en tout » alors que le compteur ne monte que d'un
#     (le tour joué est rendu, et un tour offert s'ajoute) ;
#  3. pendant la soirée, les tours offerts gagnés restaient cachés et n'apparaissaient qu'après le dernier tour du soir.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

# 1. les compteurs suivent la roue : mis à jour quand elle s'arrête
rep('app.js', """  ROUE.jetons = Number(data.jetons); roueLu = Date.now();
  ROUE.tours_jour = Number(data.tours_jour); if(data.par_jour) ROUE.par_jour = Number(data.par_jour);
  if(data.soir !== undefined){ ROUE.soir = !!data.soir; ROUE.soir_restants = Number(data.soir_restants) || 0; }   // patch388
  if(data.offerts !== undefined) ROUE.offerts = Number(data.offerts) || 0;   // patch389
  if(packStatusCache && !ROUE.propres){ packStatusCache.jetons_actuels = Number(data.jetons); packStatusFetchedAt = Date.now(); dispoPrecedente = Math.floor(Number(data.jetons)); }   // patch445
  renderRoueInfos();
  await roueAnimer(data.case);
  if(el) el.classList.remove('tourne');
  roueTourne = false;
""", """  await roueAnimer(data.case);   // patch594 : les compteurs changent quand la roue s'arrête, pas quand elle part
  ROUE.jetons = Number(data.jetons); roueLu = Date.now();
  ROUE.tours_jour = Number(data.tours_jour); if(data.par_jour) ROUE.par_jour = Number(data.par_jour);
  if(data.soir !== undefined){ ROUE.soir = !!data.soir; ROUE.soir_restants = Number(data.soir_restants) || 0; }   // patch388
  if(data.offerts !== undefined) ROUE.offerts = Number(data.offerts) || 0;   // patch389
  if(packStatusCache && !ROUE.propres){ packStatusCache.jetons_actuels = Number(data.jetons); packStatusFetchedAt = Date.now(); dispoPrecedente = Math.floor(Number(data.jetons)); }   // patch445
  if(el) el.classList.remove('tourne');
  roueTourne = false;
""")

# 2. le texte de la Relance : le tour est rendu, un tour offert s'ajoute (un de plus au compteur, pas deux)
rep('app.js', "else if(offert) note = nOff > 1 ? `Ton tour revient dans tes tours du jour, et ${nOff - 1 > 1 ? nOff - 1 + ' tours offerts s’ajoutent' : 'un tour offert s’ajoute'} à ta réserve : ${nOff} tours de plus en tout !` /* patch588 */",
    "else if(offert) note = nOff > 1 ? `Ce tour ne t’a rien coûté, et ${nOff - 1 > 1 ? nOff - 1 + ' tours offerts s’ajoutent' : 'un tour offert s’ajoute'} à ta réserve${Number(d.offerts) > 0 ? ` (${d.offerts} en réserve)` : ''}` /* patch588, patch594 */")

# 3. pendant la soirée : les tours offerts gagnés se voient, et on dit qu'ils viennent après
rep('app.js', "  if(r > 0) return `<span class=\"rdf-lune\">🌙</span><span><b>Soirée de la roue</b> · ${r} tour${r > 1 ? 's' : ''} offert${r > 1 ? 's' : ''} jusqu’à ${h(f)}</span>`;",
    "  const o = Math.max(0, Number(ROUE.offerts) || 0);   // patch594 : les tours offerts gagnés pendant la soirée se jouent après\n"
    "  if(r > 0) return `<span class=\"rdf-lune\">🌙</span><span><b>Soirée de la roue</b> · ${r} tour${r > 1 ? 's' : ''} du soir jusqu’à ${h(f)}${o ? ` · <b class=\"rdf-offerts\">+ ${o} offert${o > 1 ? 's' : ''} ensuite</b>` : ''}</span>`;")
