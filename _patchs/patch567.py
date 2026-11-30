# patch567 : le minuteur de l'attaquant tient compte de l'assaut final (Arkhannou, 30/11)
# Depuis s3-70, la jauge s'arrête juste sous le maximum : l'assaut final est annoncé, et la commune
# tombe 30 min plus tard si personne ne repousse la jauge. Le minuteur disait encore « au prochain passage ».
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', """function sgMinuteurInfo(){
  const a = SG.ap; if(!a) return null;
  const s = a.siege && !a.siege.resultat ? a.siege : null; if(!s) return null;""",
"""const SG_ASSAUT_MIN = 30;   // patch567 : siege_n('assaut_min') côté serveur (s3-70)
function sgMinuteurInfo(){
  const a = SG.ap; if(!a) return null;
  const s = a.siege && !a.siege.resultat ? a.siege : null; if(!s) return null;
  const assaut = s.assaut_le ? new Date(s.assaut_le).getTime() : 0;   // patch567 : l'assaut final est lancé
  if(assaut > Date.now()) return { fin: assaut, suffit: true, manque: 0, nuit: false, assaut: true };""")
rep('app.js', """  return { fin: nuit ? Math.max(Date.now() + min * 60000, Date.now() + sgFinNuitMs()) : Date.now() + min * 60000, suffit, manque: besoin - att, nuit };""",
"""  const plein = nuit ? Math.max(Date.now() + min * 60000, Date.now() + sgFinNuitMs()) : Date.now() + min * 60000;
  // patch567 : jauge pleine, puis 30 min d'assaut final avant la chute
  return { fin: suffit ? plein + SG_ASSAUT_MIN * 60000 : plein, suffit, manque: besoin - att, nuit };""")
rep('app.js', """function sgMinuteurTexte(i){
  const ms = i.fin - Date.now();""",
"""function sgMinuteurTexte(i){
  const ms = i.fin - Date.now();
  if(i.assaut) return ms > 0   // patch567
    ? `🚨 Assaut final : elle tombe à <b>${sgHeure(new Date(i.fin).toISOString())}</b> (dans <b class="sg-chrono">${sgChrono(ms)}</b>), si personne ne repousse ta jauge.`
    : '🚨 Assaut final : elle tombe au prochain passage (toutes les 5 min), si personne ne repousse ta jauge.';""")
rep('app.js', """  if(i.suffit && i.nuit) return `🌙 Elle peut tomber à 7 h (${ms <= 0 ? 'au prochain passage' : 'dans <b class="sg-chrono">' + sgChrono(ms) + '</b>'}), si personne ne renforce.`;   // patch510
  return i.suffit ? `⏱️ Elle peut tomber ${t}, si personne ne renforce.`""",
"""  if(i.suffit && i.nuit) return `🌙 Elle peut tomber vers 7 h 30 (${ms <= 0 ? 'au prochain passage' : 'dans <b class="sg-chrono">' + sgChrono(ms) + '</b>'}) : jauge pleine à 7 h, puis 30 min d'assaut final, si personne ne renforce.`;   // patch510, patch567
  return i.suffit ? `⏱️ Elle peut tomber ${t} : ta jauge se remplit, puis l'assaut final dure 30 min, si personne ne renforce.`""")
rep('app.js', """  return `<p class="sg-minuteur" data-sg-fin="${Math.round(i.fin)}" data-sg-suffit="${i.suffit ? 1 : 0}" data-sg-nuit="${i.nuit ? 1 : 0}" data-sg-manque="${i.manque}">${sgMinuteurTexte(i)}</p>`;""",
"""  return `<p class="sg-minuteur${i.assaut ? ' alerte' : ''}" data-sg-fin="${Math.round(i.fin)}" data-sg-suffit="${i.suffit ? 1 : 0}" data-sg-nuit="${i.nuit ? 1 : 0}" data-sg-assaut="${i.assaut ? 1 : 0}" data-sg-manque="${i.manque}">${sgMinuteurTexte(i)}</p>`;""")
rep('app.js', """  const i = { fin: Number(el.dataset.sgFin), suffit: el.dataset.sgSuffit === '1', nuit: el.dataset.sgNuit === '1', manque: Number(el.dataset.sgManque) || 0 };""",
"""  const i = { fin: Number(el.dataset.sgFin), suffit: el.dataset.sgSuffit === '1', nuit: el.dataset.sgNuit === '1', assaut: el.dataset.sgAssaut === '1', manque: Number(el.dataset.sgManque) || 0 };""")
rep('app.js', """`elle peut tomber dans ≈ <b>${sgDuree(r.minutes)}</b> si personne ne renforce`""",
"""`elle peut tomber dans ≈ <b>${sgDuree(r.minutes + SG_ASSAUT_MIN)}</b> si personne ne renforce, assaut final compris`""")
