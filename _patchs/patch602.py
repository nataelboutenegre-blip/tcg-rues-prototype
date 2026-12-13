# patch602 : en relief, mes garnisons en petits soldats (pixel art) à la place du bouclier (« ok pour les troupes », 13/12 17 h 05).
# 1 soldat pour 1 à 3 d'énergie, 2 pour 4 à 6, 3 à partir de 7 ; un fanion donne le chiffre (vert ≥ 4, or 1 à 3, bleu 0).
# Seules MES garnisons sont montrées, comme à plat (celles des autres restent secrètes). La carte à plat ne change pas.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

# l'atlas passe de 4 à 6 lignes (les troupes : jusqu'à 11 cases)
rep('relief3d.js', "t.width = AT * ACOL; t.height = AT * 4;", "t.width = AT * ACOL; t.height = AT * ALIG;")
rep('relief3d.js', "const AT = 96, ACOL = 16;", "const AT = 96, ACOL = 16, ALIG = 6;   // patch602 : 6 lignes")
rep('relief3d.js', "if(atlasN >= ACOL * 4){ atlasCases.set(nom, -1); return -1; }", "if(atlasN >= ACOL * ALIG){ atlasCases.set(nom, -1); return -1; }")
rep('relief3d.js', "v0 = Math.floor(c / ACOL) * AT / (AT * 4);", "v0 = Math.floor(c / ACOL) / ALIG;")
rep('relief3d.js', "const du = 1 / ACOL, dv = 1 / 4, s = halo ? 1.75 : 1,", "const du = 1 / ACOL, dv = 1 / ALIG, s = halo ? 1.75 : 1,")

# le dessin d'une troupe : des soldats en pixels et un fanion avec le chiffre
rep('relief3d.js', """function majObjets(){
  const bats = [], fleches = [];""", """// patch602 : une garnison = 1 à 3 soldats (pixel art dessiné ici) et un fanion avec son énergie
const SOLDAT = ['....hhhh....', '...hhhhhh...', '..hhsssshh..', '....ssss....', '..bbbbbbbb..', '.bbbbbbbbbb.', '.bsbbccbbsb.', '.bsbbbbbbsb.', '..dddddddd..', '..bbb..bbb..', '..bbb..bbb..', '..kkk..kkk..'];
function atlasTroupe(n){
  const nom = 'troupe-' + n;
  if(atlasCases.has(nom)) return atlasCases.get(nom);
  const t = atlasToile();
  if(atlasN >= ACOL * ALIG){ atlasCases.set(nom, -1); return -1; }
  const i = atlasN++, ox = (i % ACOL) * AT, oy = Math.floor(i / ACOL) * AT, g = t.g, P = 4;
  const ton = n >= 4 ? ['#2BD48B', '#17865A', '#0C3024', '#D8FFEC'] : n >= 1 ? ['#F0B429', '#B07A10', '#3A280A', '#FFEBB0'] : ['#6EA8FF', '#3B6CC0', '#0E1E3A', '#D6E4FF'];
  const coul = { h: '#55606F', s: '#F2C9A0', b: ton[0], c: ton[3], d: ton[1], k: '#1A2233' };
  const combien = n >= 7 ? 3 : n >= 4 ? 2 : 1, places = combien === 3 ? [[6, 34], [42, 34], [24, 44]] : combien === 2 ? [[10, 40], [38, 44]] : [[24, 44]];
  for(const [sx, sy] of places){
    g.fillStyle = '#0A1428';   // le liseré sombre : lisible sur toutes les couleurs
    SOLDAT.forEach((l, r) => [...l].forEach((ch, c) => { if(ch !== '.') g.fillRect(ox + sx + c * P - 2, oy + sy + r * P - 2, P + 4, P + 4); }));
    g.fillRect(ox + sx + 11 * P - 1, oy + sy - 14, P + 2, 14 + 12 * P);   // la lance
    SOLDAT.forEach((l, r) => [...l].forEach((ch, c) => { if(ch !== '.'){ g.fillStyle = coul[ch]; g.fillRect(ox + sx + c * P, oy + sy + r * P, P, P); } }));
    g.fillStyle = '#C9D3E0'; g.fillRect(ox + sx + 11 * P + 1, oy + sy - 8, P - 2, 8 + 12 * P);
    g.fillStyle = '#F4F7FB'; g.fillRect(ox + sx + 11 * P - 1, oy + sy - 14, P + 2, 8);
  }
  // le fanion
  g.fillStyle = '#0A1428'; g.fillRect(ox + 58, oy + 2, 36, 30);
  g.fillStyle = ton[2]; g.fillRect(ox + 60, oy + 4, 32, 26);
  g.fillStyle = ton[0]; g.fillRect(ox + 60, oy + 4, 32, 4); g.fillRect(ox + 60, oy + 26, 32, 4); g.fillRect(ox + 60, oy + 4, 4, 26); g.fillRect(ox + 88, oy + 4, 4, 26);
  g.fillStyle = ton[3]; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '800 ' + (n >= 10 ? 17 : 20) + 'px "Big Shoulders Display", Impact, sans-serif';
  g.fillText(String(n), ox + 76, oy + 18);
  atlasCases.set(nom, i);
  if(gl) atlasEnvoyer();
  return i;
}
function majObjets(){
  const bats = [], fleches = [];""")
rep('relief3d.js', """    // les flèches : mes sièges (or), les sièges contre moi (rouge)""", """    // patch602 : mes garnisons, à gauche de la commune (les bâtiments sont à droite)
    if(typeof garnisonsMoi !== 'undefined' && garnisonsMoi.size && !(typeof CALQUES !== 'undefined' && CALQUES.batiments === false)){
      for(const c of liste){
        if(c.joueur !== ID_MOI) continue;
        const gn = garnisonsMoi.get(String(c.code)); if(!gn) continue;
        const n = Math.max(0, Math.min(10, Number(gn.energie) || 0));
        atlasTroupe(n);
        bats.push({ x: c.x, z: c.y, k: 0, n: 1, nom: 'troupe-' + n, moi: false, pret: true, troupe: true });
      }
    }
    // les flèches : mes sièges (or), les sièges contre moi (rouge)""")
rep('relief3d.js', """    const ec = (b.k - (b.n - 1) / 2) * 1.6 / KM, x = b.x + ec * base.r[0], z = b.z + ec * base.r[2];""",
    """    const ec = b.troupe ? -2.1 / KM : (b.k - (b.n - 1) / 2) * 1.6 / KM, x = b.x + ec * base.r[0], z = b.z + ec * base.r[2];   // patch602""")
rep('relief3d.js', """    dessines.push([x, y, z, borne(brut, 38, 84), i, b]);""", """    dessines.push([x, y, z, borne(brut, 38, 84) * (b.troupe ? .78 : 1), i, b]);""")
rep('relief3d.js', """R3.batimentsDebout = true;""", """R3.batimentsDebout = true;
R3.troupesDebout = true;   // patch602 : les garnisons sont des soldats debout (le bouclier à plat n'est plus peint en relief)""")
rep('app.js', """function dessinerGarnisonsCanvas(ctx, liste){
  const vue = vueCarteUnites(12);""", """function dessinerGarnisonsCanvas(ctx, liste){
  if(window.R3 && R3.peint && R3.troupesDebout) return;   // patch602 : en relief, des soldats debout
  const vue = vueCarteUnites(12);""")
