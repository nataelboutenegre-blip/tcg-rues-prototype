# patch596 : deux retours de joueurs du 10 et du 12/12.
#  1. Banque (D.C.A, 10/12 17 h 46) : au-delà de 60 lingots, la ligne « +N cette nuit » baissait puis tombait à
#     « Moins de 10 lingots… ». Le serveur paie bien 10 % jusqu'à la capacité du niveau (des banques sont à 120) :
#     seul l'affichage plafonnait au niveau 1 (60).
#  2. Carte (ASMFCB, 12/12 16 h 23) : un morceau détaché d'une commune (Malancourt-la-Montagne, enclave d'Amnéville,
#     à 6 km du bourg) ne se sélectionnait pas : le doigt cherche le centre de commune le plus proche, et celui
#     d'Amnéville est loin. Même chose pour les enclaves espagnoles. On regarde d'abord si le point tombe dans une
#     commune en plusieurs morceaux.
import os, sys, json
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

# 1. l'intérêt affiché suit la capacité du niveau de la banque
rep('app.js', """const bqInteretNuit = (contenu) => { const res = Number(bqReglage('reserve', 60)) || 60, c = Number(contenu) || 0;""",
    """const bqInteretNuit = (contenu, cap) => { const res = Number(cap) || Number(bqReglage('reserve', 60)) || 60, c = Number(contenu) || 0; /* patch596 : capacité du niveau */""")
rep('app.js', """  const nuit = bqInteretNuit(dedans);""", """  const nuit = bqInteretNuit(dedans, res);   // patch596""")

# 2. les communes en plusieurs morceaux se sélectionnent sur chacun de leurs morceaux
rep('app.js', """function communeSousLePoint(xCss, yCss){
  const r = CV.reperage;
  if(!r) return null;
  const p = ecranVersCarte(xCss, yCss);
""", """// patch596 : une commune en plusieurs morceaux (enclave) : le point est-il dans l'un d'eux ?
// Pair-impair sur tous ses anneaux, pour qu'un trou ne compte pas.
function communeEnMorceaux(r, p){
  if(zoomDepts()) return null;
  for(const c of r.liste){
    const ct = CONTOURS.get(c.dept);
    if(!ct || ct === 'erreur') continue;
    const poly = ct[c.code];
    if(!poly || poly.length < 2) continue;
    const b = boiteCommune(c.code, poly);
    if(p.x < b[0] || p.x > b[2] || p.y < b[1] || p.y > b[3]) continue;
    let dedans = false;
    for(const anneau of poly){
      const n = anneau.length;
      for(let i = 0, j = n - 1; i < n; j = i++){
        const a = project(anneau[i][1], anneau[i][0]), d = project(anneau[j][1], anneau[j][0]);
        const xi = a.x * MAP_W, yi = a.y * MAP_H, xj = d.x * MAP_W, yj = d.y * MAP_H;
        if((yi > p.y) !== (yj > p.y) && p.x < (xj - xi) * (p.y - yi) / (yj - yi) + xi) dedans = !dedans;
      }
    }
    if(dedans) return c;
  }
  return null;
}

function communeSousLePoint(xCss, yCss){
  const r = CV.reperage;
  if(!r) return null;
  const p = ecranVersCarte(xCss, yCss);
  const enc = communeEnMorceaux(r, p);   // patch596
  if(enc) return { commune: enc, joueur: r.joueurs.get(enc.joueur) };
""")

# 3. la cloche
p = os.path.join(R, 'data/nouveautes.json'); d = json.load(open(p, encoding='utf-8'))
if any(x.get('date') == '2026-12-12' for x in d): print('nouveautes.json : déjà fait')
else:
    d.insert(0, {"date": "2026-12-12", "nouveautes": [], "correctifs": [
        "Banque : au-delà de 60 lingots, l'intérêt de la nuit était mal affiché (il baissait, puis « Moins de 10 lingots »). Les intérêts versés étaient justes : 10 % jusqu'à la capacité de ta banque. Merci D.C.A.",
        "Carte : les morceaux détachés d'une commune (enclaves, comme Malancourt-la-Montagne pour Amnéville, ou en Espagne) se sélectionnent maintenant. Merci ASMFCB."]})
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('nouveautes.json : ok')
