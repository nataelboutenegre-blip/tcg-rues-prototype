# patch600 : les fleuves sur la carte (demande de Nataël, 13/12 12 h 12 ; aperçu validé « Ok parfait » 12 h 16).
# data/fleuves.json (_donnees/fleuves/fleuves.py) : 175 tronçons, Natural Earth 1:10 000 000 (domaine public).
# De loin : les grands fleuves ; les rivières en zoomant. De très près, ils s'effacent : à cette échelle le tracé
# n'est plus assez précis (quelques centaines de mètres d'écart avec le vrai lit). Version précise (OpenStreetMap) : plus tard.
import os, sys, json
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
rep('app.js', """let FOND_S3 = null;
async function chargerFondSuisse(){""", """let FOND_S3 = null;
// patch600 : les fleuves (Natural Earth) : quatre rangs, du plus grand (0) au plus petit (3)
let FLEUVES = null, FLEUVES_CH = null;
const FLEUVES_PRES = [27, 35];   // zoom (ramené à la carte d'avant) où ils commencent à s'effacer, puis disparaissent
async function chargerFleuves(){
  try{ const r = await fetch('data/fleuves.json?v=1', { cache: 'force-cache' }); if(r.ok){ FLEUVES = await r.json(); FLEUVES_CH = null; if(typeof demanderDessin === 'function'){ CV.fond = null; demanderDessin(); } } }catch(e){}
}
function cheminsFleuves(){
  if(!FLEUVES || !mapBounds) return null;
  if(FLEUVES_CH) return FLEUVES_CH;
  const ch = [new Path2D(), new Path2D(), new Path2D(), new Path2D()];
  for(const [rang, , pts] of FLEUVES){
    // une courbe qui passe par les milieux : le tracé reste souple quand on zoome
    const P = pts.map(([lon, lat]) => { const p = project(lat, lon); return [p.x * MAP_W, p.y * MAP_H]; });
    const c = ch[rang]; c.moveTo(P[0][0], P[0][1]);
    for(let i = 1; i < P.length - 1; i++){ const mx = (P[i][0] + P[i + 1][0]) / 2, my = (P[i][1] + P[i + 1][1]) / 2; c.quadraticCurveTo(P[i][0], P[i][1], mx, my); }
    const d = P[P.length - 1]; c.lineTo(d[0], d[1]);
  }
  return FLEUVES_CH = ch;
}
function dessinerFleuves(ctx, trait){
  const ch = cheminsFleuves(); if(!ch) return;
  const z = zoomRel();
  const a = z <= FLEUVES_PRES[0] ? 1 : z >= FLEUVES_PRES[1] ? 0 : 1 - (z - FLEUVES_PRES[0]) / (FLEUVES_PRES[1] - FLEUVES_PRES[0]);   // de très près, ils s'effacent
  if(a <= 0) return;
  const larg = [z < 2 ? 1.9 : z < 8 ? 2.6 : 3.6, z < 2 ? 1.3 : z < 8 ? 2 : 2.9, z < 2 ? 0 : z < 8 ? 1.4 : 2.2, z < 3.5 ? 0 : z < 8 ? 1 : 1.7];
  ctx.save(); ctx.globalAlpha = a; ctx.lineJoin = ctx.lineCap = 'round';
  for(const passe of [0, 1]) for(let r = 3; r >= 0; r--){
    if(!larg[r]) continue;
    ctx.strokeStyle = passe ? (r <= 1 ? '#5DB4F0' : '#4C9FDD') : 'rgba(6,14,30,.6)';
    ctx.lineWidth = trait(passe ? larg[r] : larg[r] + 1.8);
    ctx.stroke(ch[r]);
  }
  ctx.restore();
}
async function chargerFondSuisse(){""")
rep('app.js', """    ctx.strokeStyle = 'rgba(169,188,212,0.25)'; ctx.lineWidth = trait(0.8); ctx.stroke(s3.lacs);
  }
  dessinerFrontieres(ctx, trait, mode === 'contours');""", """    ctx.strokeStyle = 'rgba(169,188,212,0.25)'; ctx.lineWidth = trait(0.8); ctx.stroke(s3.lacs);
  }
  dessinerFleuves(ctx, trait);   // patch600
  if(s3){ ctx.fillStyle = '#0D2240'; ctx.fill(s3.lacs); }   // les lacs par-dessus : le fleuve y entre et en sort
  dessinerFrontieres(ctx, trait, mode === 'contours');""")
rep('app.js', """  if(SUISSE) await chargerFondSuisse();   // patch331""", """  if(SUISSE) await chargerFondSuisse();   // patch331
  chargerFleuves();   // patch600""")

p = os.path.join(R, 'data/nouveautes.json'); d = json.load(open(p, encoding='utf-8'))
e = next(x for x in d if x.get('date') == '2026-12-13')
t = "🌊 Les fleuves et les rivières sont sur la carte : les grands fleuves de loin (Loire, Rhin, Rhône, Danube, Pô, Tage, Èbre…), les rivières en zoomant. En relief, ils suivent leurs vallées."
if t in e['nouveautes']: print('nouveautes.json : déjà fait')
else: e['nouveautes'].append(t); json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('nouveautes.json : ok')
