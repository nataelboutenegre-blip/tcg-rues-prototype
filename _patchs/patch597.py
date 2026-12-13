# patch597 : le minuteur du siège ajoutait toujours 30 min d'« assaut final » (question d'Arkhannou, 13/12 9 h 42 :
# « les communes "communes" c'est 5 min + 30 min, ou juste 5 min ? »).
# Côté serveur (siege_appliquer, s3-70), l'assaut final n'existe que si le siège est long ET que le propriétaire
# a renforcé (defendu). Sinon la commune tombe dès que la jauge est pleine. Le jeu affiche maintenant la même chose.
import os, sys, json
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

# 1. une fonction : y aura-t-il un assaut final ? (comme le serveur : siège long et propriétaire qui a renforcé)
rep('app.js', """const SG_ASSAUT_MIN = 30;   // patch567 : siege_n('assaut_min') côté serveur (s3-70)
""", """const SG_ASSAUT_MIN = 30;   // patch567 : siege_n('assaut_min') côté serveur (s3-70)
const sgAvecAssaut = (s) => !!(s && s.long && s.defendu);   // patch597 : sinon elle tombe dès que la jauge est pleine
""")

# 2. le minuteur sous la jauge
rep('app.js', """  return { fin: suffit ? plein + SG_ASSAUT_MIN * 60000 : plein, suffit, manque: besoin - att, nuit };""",
    """  const aa = sgAvecAssaut(s);   // patch597
  return { fin: suffit ? plein + (aa ? SG_ASSAUT_MIN * 60000 : 0) : plein, suffit, manque: besoin - att, nuit, aa };""")
rep('app.js', """  if(i.suffit && i.nuit) return `🌙 Elle peut tomber vers 7 h 30 (""",
    """  if(i.suffit && i.nuit && !i.aa) return `🌙 Elle peut tomber vers 7 h (${ms <= 0 ? 'au prochain passage' : 'dans <b class="sg-chrono">' + sgChrono(ms) + '</b>'}) : jauge pleine à 7 h, si personne ne renforce.`;   // patch597
  if(i.suffit && !i.aa) return `⏱️ Elle peut tomber ${t} : elle tombe dès que ta jauge est pleine, si personne ne renforce.`;   // patch597
  if(i.suffit && i.nuit) return `🌙 Elle peut tomber vers 7 h 30 (""")
rep('app.js', """  const i = { fin: Number(el.dataset.sgFin), suffit: el.dataset.sgSuffit === '1', nuit: el.dataset.sgNuit === '1', assaut: el.dataset.sgAssaut === '1', manque: Number(el.dataset.sgManque) || 0 };""",
    """  const i = { fin: Number(el.dataset.sgFin), suffit: el.dataset.sgSuffit === '1', nuit: el.dataset.sgNuit === '1', assaut: el.dataset.sgAssaut === '1', manque: Number(el.dataset.sgManque) || 0, aa: el.dataset.sgAa === '1' };   // patch597""")
rep('app.js', """data-sg-assaut="${i.assaut ? 1 : 0}" data-sg-manque="${i.manque}">""",
    """data-sg-assaut="${i.assaut ? 1 : 0}" data-sg-aa="${i.aa ? 1 : 0}" data-sg-manque="${i.manque}">""")

# 3. la répartition de l'énergie (« elle peut tomber dans ≈ … »)
rep('app.js', """  return { maintenant, attend: utile - maintenant, trop, att, besoin, finit: att + n >= besoin, minutes };
}""", """  return { maintenant, attend: utile - maintenant, trop, att, besoin, finit: att + n >= besoin, minutes, aa: sgAvecAssaut(s) };   // patch597
}""")
rep('app.js', """`elle peut tomber dans ≈ <b>${sgDuree(r.minutes + SG_ASSAUT_MIN)}</b> si personne ne renforce, assaut final compris`""",
    """(r.aa ? `elle peut tomber dans ≈ <b>${sgDuree(r.minutes + SG_ASSAUT_MIN)}</b> si personne ne renforce, assaut final compris` : `elle peut tomber dans ≈ <b>${sgDuree(r.minutes)}</b> si personne ne renforce`)""")

# 4. la cloche (entrée du 12/12, déjà là)
p = os.path.join(R, 'data/nouveautes.json'); d = json.load(open(p, encoding='utf-8'))
txt = "Siège : le minuteur ajoutait toujours 30 min d'assaut final. L'assaut final n'a lieu que si le propriétaire a renforcé pendant un siège long ; sinon la commune tombe dès que ta jauge est pleine (5 min au plus tôt pour une commune « commune »). Merci Arkhannou."
e = next((x for x in d if x.get('date') == '2026-12-12'), None)
if e is None or txt in e['correctifs']: print('nouveautes.json : déjà fait ou absent')
else:
    e['correctifs'].append(txt); json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('nouveautes.json : ok')
