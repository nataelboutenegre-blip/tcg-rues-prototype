# patch560 : la cloche ne remonte plus en haut quand la liste se redessine (ASMFCB, 28/11)
# (ouvrir « Nouveautés et correctifs », l'arrivée des nouveautés ou une mise à jour des notifications refaisaient le panneau et remettaient le défilement à zéro)
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:80]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
rep('app.js', """function ncRendre(){
  const el = document.getElementById('ncPanneau');
  if(!el) return;
  if(NC.vue === 'reglages') return ncRendreReglages(el);""", """function ncRendre(){
  const el = document.getElementById('ncPanneau');
  if(!el) return;
  // patch560 : on garde la position de défilement quand la même vue se redessine
  const vueAvant = el.dataset.vue, corpsAvant = el.querySelector('.nc-corps'), yAvant = vueAvant === NC.vue && corpsAvant ? corpsAvant.scrollTop : 0;
  el.dataset.vue = NC.vue;
  if(yAvant) requestAnimationFrame(() => { const c = el.querySelector('.nc-corps'); if(c) c.scrollTop = yAvant; });
  if(NC.vue === 'reglages') return ncRendreReglages(el);""")
