# patch574 : mallette de frappe — sur téléphone, seule la 1re ligne du clavier répondait (D.C.A, 01/12).
# Le clavier est dans une scène 3D (couvercle ouvert, parois) : le navigateur du téléphone attribue mal certains
# appuis. On ne se fie plus à l'élément touché : on regarde quelle touche (ou quelle suggestion) est sous le doigt.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
rep('app.js', """  $m('clavier').addEventListener('pointerdown', (e) => { const b = e.target.closest('.ml-k'); if(b && !b.disabled){ e.preventDefault(); mlAppuyer(b.dataset.k); } });""",
"""  $m('clavier').addEventListener('pointerdown', (e) => { const b = e.target.closest('.ml-k'); if(b && !b.disabled){ e.preventDefault(); mlAppuyer(b.dataset.k); } });
  // patch574 : on cherche la touche sous le doigt (rectangle à l'écran), quel que soit l'élément que le navigateur croit touché
  fond.addEventListener('pointerdown', (e) => {
    if(!ML || ML.etat !== 'cible') return;
    const x = e.clientX, y = e.clientY;
    const sous = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && x >= r.left && x <= r.right && y >= r.top && y <= r.bottom; };
    const k = [...fond.querySelectorAll('.ml-k')].find(b => !b.disabled && sous(b));
    if(k){ e.preventDefault(); e.stopPropagation(); mlAppuyer(k.dataset.k); return; }
    const s = [...fond.querySelectorAll('.ml-sg')].find(sous);
    if(s && !s.classList.contains('ml-loin') && !s.classList.contains('ml-vide') && ML.res[+s.dataset.i]){ e.preventDefault(); e.stopPropagation(); mlVerrouiller(ML.res[+s.dataset.i]); }
  }, true);""")
