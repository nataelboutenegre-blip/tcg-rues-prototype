# patch564 : deux idées du salon #idées (30/11) + le barème des niveaux de bâtiment
#  1. ASMFCB : le temps d'immunité restant après une prise (« encore immunisée 1h42 »)
#  2. Saaslil : les lingots sur leur maximum dans le bouton Front (« 12 / 45 », en entier sur grand écran)
#  3. Cairnan217 : +40 au classement par niveau de bâtiment (réglage score_s2.bat_niveau, la fenêtre lit déjà le serveur)
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', """  else if(immunisee) note = SIEGE ? (sgMonSiege(code) ? '' : 'Prise il y a moins de 3 heures : pas de nouveau siège pour l’instant.') : 'Prise il y a moins de 3 heures : encore immunisée.';   // patch406""",
"""  else if(immunisee){   // patch406 ; patch564 : le temps qui reste (idée d'ASMFCB)
    const reste = formatDuree(c.acquiredAt + 3 * 3600e3 - maintenant);
    note = SIEGE ? (sgMonSiege(code) ? '' : `Prise il y a moins de 3 heures : pas de nouveau siège avant <b>${reste}</b>.`) : `Prise il y a moins de 3 heures : encore immunisée <b>${reste}</b>.`;
  }""")
rep('app.js', """  el.hidden = false;
  const b = el.querySelector('b'); if(b) b.textContent = String(Math.floor(lingotsActuels() || 0));
}""",
"""  el.hidden = false;
  // patch564 : le maximum, comme l'énergie (idée de Saaslil) ; en entier sur grand écran, dans l'info-bulle sur téléphone
  const n = Math.floor(lingotsActuels() || 0), max = Number(BATIMENTS.max) || 30, plein = n >= max;
  const b = el.querySelector('b'); if(b) b.textContent = String(n);
  let s = el.querySelector('.mb-sur');
  if(!s){ s = document.createElement('span'); s.className = 'mb-sur'; el.appendChild(s); }
  s.textContent = '/ ' + max;
  el.classList.toggle('plein', plein);
  el.title = `Tes lingots : ${n} sur ${max}${plein ? ' (réserve pleine)' : ''}`;
}""")
rep('index.html', """<b>+20</b> au classement par niveau.""", """<b>+40</b> au classement par niveau.""")

p = os.path.join(R, 'style.css'); t = open(p, encoding='utf-8').read()
if 'patch564' not in t:
    t += """
/* patch564 : les lingots sur leur maximum ; réserve pleine en doré */
.mode-bascule .mb-lg .mb-sur{ margin-left:2px; opacity:.75; }
.mode-bascule .mb-res .mb-lg.plein b, html.topo .mode-bascule .mb-res .mb-lg.plein b{ color:#FFD772; }
/* avec les lingots, « énergie » laisse la place au « / 45 » */
.mode-bascule .mb-res:has(.mb-lg:not([hidden])) .mb-u{ display:none; }
"""
    open(p, 'w', encoding='utf-8').write(t); print('style.css : ok')
