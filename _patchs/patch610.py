# patch610 : les paquets gagnés hors de l'ouverture du jeu (roue « Paquet Front », paquets du soir) s'affichent sans recharger
# (signalé par D.C.A le 14/12 : sur téléphone, les paquets de la roue n'apparaissaient pas, il a dû passer par son PC).
# Avant : un paquet en attente n'était cherché qu'au démarrage du jeu ; l'appli du téléphone reste ouverte des heures.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', """  if(pf) parts.push(`+${pf} paquet${pf > 1 ? 's' : ''} Front`);""",
    """  if(pf) parts.push(`+${pf} paquet${pf > 1 ? 's' : ''} Front`);
  if(pf) setTimeout(() => { if(typeof verifierTiragesEnAttente === 'function' && !paquetEnCours) verifierTiragesEnAttente(); }, 2500);   // patch610 : le paquet se montre même sans toucher « Ouvrir le paquet »""")
rep('app.js', """async function verifierTiragesEnAttente(){""", """// patch610 : au retour sur le jeu (appli du téléphone restée ouverte), un paquet en attente se montre
var TAE_LU = 0;
document.addEventListener('visibilitychange', () => {
  if(document.visibilityState !== 'visible' || Date.now() - TAE_LU < 60000) return;
  if(typeof modeJeu !== 'undefined' && modeJeu !== 'front') return;
  TAE_LU = Date.now();
  if(!paquetEnCours && typeof verifierTiragesEnAttente === 'function') verifierTiragesEnAttente();
});
async function verifierTiragesEnAttente(){""")
