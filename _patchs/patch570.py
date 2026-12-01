# patch570 : garnison — dire la vraie valeur après une recharge, et relire les garnisons au retour sur l'appli
# (ASMFCB : « 5 à Gap, j'ai rajouté 1, j'ai 1 » : le siège long de l'attaquant avait vidé la garnison entre-temps,
#  l'écran montrait encore 5)
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
rep('app.js', """async function garnisonAction(code, n){
  const rpc =""", """async function garnisonAction(code, n){
  const avant = garnisonsMoi.get(code) ? Number(garnisonsMoi.get(code).energie) || 0 : 0;   // patch570
  const rpc =""")
rep('app.js', """  if(n === 'retirer') notifier({ type: 'info', titre: 'Garnison retirée',""", """  if(n !== 'retirer' && r){   // patch570 : la vraie valeur, et pourquoi elle est plus basse que prévu
    const apres = Number(r.energie) || 0, nom = (garnisonsMoi.get(code) || {}).nom || (collectionMap.get(code) || {}).nom || 'ta commune';
    notifier({ type: 'info', titre: `Garnison : ${apres} / 10`, texte: apres < Math.min(10, avant + Number(n))
      ? `Un siège sur ${nom} l'avait entamée depuis ton dernier coup d'œil (elle était à ${Math.max(0, apres - Number(n))}) : la garnison encaisse les coups à ta place.`
      : `+${Math.min(Number(n), apres)} énergie à ${nom}.` });
  }
  if(n === 'retirer') notifier({ type: 'info', titre: 'Garnison retirée',""")
rep('app.js', """document.addEventListener('visibilitychange', () => {
  if(!document.hidden && packStatusCache) loadPackStatus();
});""", """document.addEventListener('visibilitychange', () => {
  if(!document.hidden && packStatusCache) loadPackStatus();
  if(!document.hidden && SAISON2 && typeof chargerGarnisons === 'function' && modeJeu === 'front') chargerGarnisons();   // patch570
});""")
