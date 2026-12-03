# patch586 : saison 4, la « Vue relief » — la carte du jeu posée sur le relief (inclinée, montagnes en volume).
# Cachée : le bouton « Relief » n'apparaît qu'avec ?relief=test (RELIEF_OUVERT = true le jour de l'ouverture).
# Le moteur est dans relief3d.js (chargé à la demande) ; les données dans relief/ (_donnees/relief/relief3d.py).
# Ici, les branchements : ecranVersCarte et demanderDessin passent par le relief quand il est affiché ; le bouton et la boussole.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', "const SUISSE = SUISSE_OUVERTE || BELGIQUE", r"""// patch586 : la Vue relief (carte inclinée). RELIEF_OUVERT le jour de l'ouverture, ?relief=test pour essayer.
const RELIEF_OUVERT = false;
const RELIEF = RELIEF_OUVERT || (() => {
  try {
    if(/[?&]relief=test\b/.test(location.search)) sessionStorage.setItem('tf-relief-test', '1');
    return sessionStorage.getItem('tf-relief-test') === '1';
  } catch(e){ return /[?&]relief=test\b/.test(location.search); }
})();
const SUISSE = SUISSE_OUVERTE || BELGIQUE""")

rep('app.js', """function ecranVersCarte(x, y){
""", """function ecranVersCarte(x, y){
  if(window.R3 && R3.actif && !R3.peint) return R3.ecranVersCarte(x, y);   // patch586 : le point du relief sous le doigt
""")
rep('app.js', """function demanderDessin(){
""", """function demanderDessin(){
  if(window.R3 && R3.actif){ R3.demander(); return; }   // patch586 : en vue relief, c'est elle qui repeint
""")
rep('app.js', """function memoriserInstantane(k, tx, ty){
  if(!RENDU_INSTANTANE) return;""", """function memoriserInstantane(k, tx, ty){
  if(!RENDU_INSTANTANE || (window.R3 && R3.peint)) return;   // patch586""")
rep('app.js', """function peindreMer(ctx){
  const L = CV.largeur * CV.dpr, H = CV.hauteur * CV.dpr;
""", """function peindreMer(ctx){
  const L = CV.largeur * CV.dpr, H = CV.hauteur * CV.dpr;
  if(window.R3 && R3.peint){ ctx.fillStyle = '#0D1F3A'; ctx.fillRect(0, 0, L, H); return; }   // patch586 : une mer unie, la même sur toutes les images du relief
""")
rep('app.js', """    initCanvas();
    brancherSurvolCanvas();""", """    initCanvas();
    if(RELIEF) reliefBouton();   // patch586
    brancherSurvolCanvas();""")
rep('app.js', """  const w = wrap.clientWidth, h = wrap.clientHeight;
  // patch118 : hauteur de la CARTE (et non du cadre, plus haut en plein ecran)""", """  let w = wrap.clientWidth, h = wrap.clientHeight;
  if(window.R3 && R3.peint){ w = CV.largeur; h = CV.hauteur; }   // patch586 : l'image du relief couvre plus que l'écran
  // patch118 : hauteur de la CARTE (et non du cadre, plus haut en plein ecran)""")
rep('app.js', """  if(SAISON4) dessinerCapitales(ctx);   // patch577
  dessinerNomsRegions(ctx);
  memoriserInstantane(k, tx, ty);   // patch145""", """  if(!(window.R3 && R3.sansNoms)){   // patch586 : pas de noms sur l'image du lointain
  if(SAISON4) dessinerCapitales(ctx);   // patch577
  dessinerNomsRegions(ctx);
  }
  memoriserInstantane(k, tx, ty);   // patch145""")
rep('app.js', "  if(CALQUES.raretes) dessinerMarqueursCanvas(ctx, liste, joueurs, k, mode === 'depts');",
    "  if(window.R3 && R3.sansNoms) return;   // patch586 : l'image du lointain n'a que les couleurs et les frontières\n  if(CALQUES.raretes) dessinerMarqueursCanvas(ctx, liste, joueurs, k, mode === 'depts');")
rep('app.js', "function s4VueEurope(){", r"""// patch586 : la Vue relief. Le moteur (relief3d.js) n'est chargé qu'au premier toucher du bouton.
let reliefScript = null;
function reliefCharger(){
  if(!reliefScript) reliefScript = new Promise((ok, ko) => {
    const s = document.createElement('script');
    s.src = 'relief3d.js?v=' + VERSION_JEU;
    s.onload = ok; s.onerror = () => { reliefScript = null; s.remove(); ko(new Error('relief3d.js')); };
    document.head.appendChild(s);
  });
  return reliefScript;
}
async function reliefBasculer(oui){
  const b = document.getElementById('mapReliefBtn');
  if(oui == null) oui = !(window.R3 && R3.actif);
  if(b) b.classList.add('charge');
  try{
    if(oui){ await reliefCharger(); fermerPanneau(); if(RG.actif) rgBasculer(false); await R3.activer(true); }
    else if(window.R3) R3.activer(false);
  }catch(e){
    console.warn('relief', e);
    notifier({ type: 'info', titre: 'Vue relief', texte: 'Le relief n’a pas pu s’afficher sur cet appareil. La carte à plat reste là.' });
    if(window.R3){ try{ R3.activer(false); }catch(x){} }
  }finally{
    const on = !!(window.R3 && R3.actif);
    if(b){ b.classList.remove('charge'); b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); }
  }
}
function reliefBouton(){
  const wrap = document.getElementById('mapWrap');
  if(!wrap || !RELIEF || !MODE_CANVAS || document.getElementById('mapReliefBtn')) return;
  const muet = (el) => ['mousedown', 'touchstart', 'pointerdown', 'wheel'].forEach(t => el.addEventListener(t, (e) => e.stopPropagation(), { passive: true }));
  const b = document.createElement('button');
  b.type = 'button'; b.id = 'mapReliefBtn'; b.className = 'map-relief-btn'; b.setAttribute('aria-pressed', 'false');
  b.innerHTML = '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 19.5L9 7.5l4 7 2.5-3.5 6 8.5z"/></svg>Relief';
  muet(b); b.addEventListener('click', (e) => { e.stopPropagation(); reliefBasculer(); });
  wrap.appendChild(b);
  const n = document.createElement('button');
  n.type = 'button'; n.id = 'mapBoussole'; n.className = 'map-boussole droit'; n.setAttribute('aria-label', 'Remettre le nord en haut, ou redresser la carte');
  n.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M12 3l3.6 9H8.4z" fill="#E5484D"/><path d="M12 21l-3.6-9h7.2z" fill="#C9D6E8"/></svg>';
  muet(n); n.addEventListener('click', (e) => { e.stopPropagation(); if(window.R3 && R3.actif) R3.nord(); });
  wrap.appendChild(n);
}
function s4VueEurope(){""")

rep('style.css', ".map-regle-btn[hidden], .map-wrap.outremer .map-regle-btn{ display:none; }", """.map-regle-btn[hidden], .map-wrap.outremer .map-regle-btn{ display:none; }
/* patch586 : la Vue relief */
#mapRelief{ position:absolute; inset:0; width:100%; height:100%; display:block; pointer-events:none; }
#mapRelief[hidden]{ display:none; }
.map-relief-btn{ position:absolute; z-index:4; right:10px; top:46px; display:inline-flex; align-items:center; gap:6px; background:rgba(11,24,48,.92); color:#E8F0FA;
  border:1px solid rgba(169,188,212,.4); border-radius:9px; padding:6px 10px; font:700 .74rem var(--texte); cursor:pointer; }
.map-relief-btn.on{ background:#F6D77A; border-color:#F6D77A; color:#0B1830; }
.map-relief-btn.charge{ opacity:.6; pointer-events:none; }
.map-boussole{ position:absolute; z-index:4; right:10px; top:84px; width:38px; height:38px; border-radius:50%; display:none; place-items:center; padding:0;
  background:rgba(11,24,48,.92); border:1px solid rgba(169,188,212,.4); cursor:pointer; }
.map-boussole svg{ transition:none; }
.map-wrap.relief-on .map-boussole{ display:grid; }
.map-wrap.relief-on .map-boussole.droit{ opacity:.5; }
.map-wrap.plein-ecran .map-relief-btn{ right:auto; left:10px; top:calc(10px + env(safe-area-inset-top, 0px)); }
.map-wrap.plein-ecran .map-boussole{ right:auto; left:10px; top:calc(48px + env(safe-area-inset-top, 0px)); }
.map-wrap.relief-on .map-echelle, .map-wrap.relief-on #mapIdf, .map-wrap.relief-on .map-regle-btn, .map-wrap.relief-on #mapBombeFx{ display:none !important; }
.map-wrap.outremer #mapRelief, .map-wrap.outremer .map-relief-btn, .map-wrap.outremer .map-boussole,
.map-wrap.panneau-ouvert .map-relief-btn, .map-wrap.panneau-ouvert .map-boussole{ display:none !important; }""")
