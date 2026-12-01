# patch572 : Mes sièges — numéro du département et bouton « Carte » à côté du nom (idée d'Arkhannou)
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
rep('app.js', """      <span class="sg-mes-t"><i class="sg-rar" style="--c:${tier.color}"></i><b>${echapperTexte(s.nom || s.commune)}</b><small>""",
    """      <span class="sg-mes-t"><i class="sg-rar" style="--c:${tier.color}"></i><b>${echapperTexte(s.nom || s.commune)}</b>${badgeDept(s.dept || depDuCode(String(s.commune)))}<small>""")
rep('app.js', """      ${sgBarre(deg, res, true)}<span class="sg-mes-p">${res ? Math.round(100 * deg / res) : 0} %</span></button>`;""",
    """      <span class="sg-mes-carte" role="button" tabindex="0" data-voir-carte="${echapperTexte(String(s.commune))}" aria-label="Voir ${echapperTexte(s.nom || s.commune)} sur la carte"><svg viewBox="0 0 24 24" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2z"/><path d="M9 4v14M15 6v14"/></svg>Carte</span>
      ${sgBarre(deg, res, true)}<span class="sg-mes-p">${res ? Math.round(100 * deg / res) : 0} %</span></button>`;   // patch572""")
rep('app.js', """  if(t.dataset.sgOuvrir){ ouvrirSiege(t.dataset.sgOuvrir); return; }""",
    """  if(t.dataset.sgOuvrir){ if(ev.target.closest('[data-voir-carte],.dep[data-dep]')) return; ouvrirSiege(t.dataset.sgOuvrir); return; }   // patch572 : la carte et la bulle du département n'ouvrent pas le siège""")
rep('style.css', """.sg-mes-l{ display:grid; grid-template-columns:minmax(0, 1fr) 90px 40px;""",
    """.sg-mes-l{ display:grid; grid-template-columns:minmax(0, 1fr) auto 70px 38px;""")
rep('style.css', """.sg-mes-t small{ flex:1 0 100%; font-size:.72rem; color:var(--brume); }""",
    """.sg-mes-t small{ flex:1 0 100%; font-size:.72rem; color:var(--brume); }
.sg-mes-t .dep{ margin-left:-2px; }   /* patch572 */
.sg-mes-carte{ display:inline-flex; align-items:center; gap:4px; font-size:.7rem; color:#C9D3E3; border:1px solid rgba(169,188,212,.35); border-radius:8px; padding:4px 7px; cursor:pointer; }
.sg-mes-carte:hover{ border-color:rgba(240,180,41,.7); color:#fff; }
.sg-mes-carte svg{ width:13px; height:13px; stroke:currentColor; }""")
