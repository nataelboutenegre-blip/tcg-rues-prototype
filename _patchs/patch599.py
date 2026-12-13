# patch599 : en relief, les bâtiments debout en pixel art et les flèches des sièges en arc (demande de Nataël, 13/12 11 h 01,
# d'après la maquette du 27/11 : « exactement à ça que je pensais » pour la flèche, « Parfait ! » pour les bâtiments).
#  - Bâtiments : les dessins du jeu (batiments/<type>-<style>.svg), debout sur le relief, face à l'écran, cachés par les crêtes,
#    avec un halo (doré : les miens). En construction : à moitié transparents. Ils remplacent les pastilles à plat en relief.
#  - Flèches : mes sièges en cours (or) et les sièges contre moi (rouge), en arc au-dessus du relief, avec des impulsions
#    lumineuses. Départ : la commune de l'attaquant la plus proche de la cible (comme la règle de la pente), à 300 km au plus.
#  - La carte à plat ne change pas.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

# ---------- relief3d.js ----------
# 1. les deux programmes : les bâtiments (vignettes en pixels, à la profondeur de leur pied) et le ruban des flèches
rep('relief3d.js', """function initGL(){
  const opt = { antialias: true, alpha: false, powerPreference: 'high-performance' };""", """// patch599 : les bâtiments debout (pixel art) : un quart de vignette par coin, en pixels d'écran, à la profondeur de leur pied
const VSB = `attribute vec3 aP; attribute vec2 aC; attribute vec2 aT; attribute float aA;
uniform mat4 uVP; uniform vec2 uPx; uniform vec3 uCam; uniform float uLoin;
varying vec2 vUV; varying float vF;
void main(){ vec4 p = uVP * vec4(aP, 1.), q = uVP * vec4(mix(aP, uCam, .03), 1.);
  p.xy += aC * uPx * p.w; p.z = q.z / q.w * p.w;
  vUV = aT; vF = aA * (1. - .9 * smoothstep(uLoin * .52, uLoin, distance(aP, uCam))); gl_Position = p; }`;
const FSB = `precision mediump float;
uniform sampler2D uTA; uniform float uHalo; varying vec2 vUV; varying float vF;
void main(){ vec4 c = texture2D(uTA, vUV);
  if(uHalo > .5){ gl_FragColor = c * vF; return; }
  if(c.a < .5) discard; gl_FragColor = vec4(c.rgb * vF, vF); }`;
// les flèches : un ruban, avec des impulsions qui avancent vers la cible
const VSF = `attribute vec3 aP; attribute float aU; uniform mat4 uVP; varying float vU;
void main(){ vU = aU; gl_Position = uVP * vec4(aP, 1.); }`;
const FSF = `precision mediump float;
uniform vec4 uCol; uniform float uT; uniform float uOn; varying float vU;
void main(){ float p = pow(max(0., sin(6.2832 * (vU * 3. - uT))), 6.);
  gl_FragColor = vec4(mix(uCol.rgb, vec3(1., .98, .9), uOn * p) * uCol.a, uCol.a); }`;
let progB, UB = {}, progF, UF = {}, bufB = null, bufF = null, atlasB = null, atlasCases = new Map(), atlasN = 0, atlasPret = false;
let objets = { bats: [], fleches: [] };
const ARC_N = 40;
function initGL(){
  const opt = { antialias: true, alpha: false, powerPreference: 'high-performance' };""")
rep('relief3d.js', """  texI = gl.createTexture(); bufT = { v: gl.createBuffer(), i: gl.createBuffer() };""", """  texI = gl.createTexture(); bufT = { v: gl.createBuffer(), i: gl.createBuffer() };
  // patch599
  progB = gl.createProgram(); gl.attachShader(progB, sh(gl.VERTEX_SHADER, VSB)); gl.attachShader(progB, sh(gl.FRAGMENT_SHADER, FSB));
  ['aP', 'aC', 'aT', 'aA'].forEach((n, i) => gl.bindAttribLocation(progB, i, n));
  gl.linkProgram(progB);
  if(!gl.getProgramParameter(progB, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(progB));
  for(const n of ['uVP', 'uPx', 'uCam', 'uLoin', 'uTA', 'uHalo']) UB[n] = gl.getUniformLocation(progB, n);
  gl.useProgram(progB); gl.uniform1i(UB.uTA, 3);
  progF = gl.createProgram(); gl.attachShader(progF, sh(gl.VERTEX_SHADER, VSF)); gl.attachShader(progF, sh(gl.FRAGMENT_SHADER, FSF));
  ['aP', 'aU'].forEach((n, i) => gl.bindAttribLocation(progF, i, n));
  gl.linkProgram(progF);
  if(!gl.getProgramParameter(progF, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(progF));
  for(const n of ['uVP', 'uCol', 'uT', 'uOn']) UF[n] = gl.getUniformLocation(progF, n);
  bufB = gl.createBuffer(); bufF = gl.createBuffer(); atlasB = gl.createTexture();""")

# 2. après chaque peinture : la liste des bâtiments et des flèches, d'après les données du jeu
rep('relief3d.js', """  ePeint = e; construireTampons();""", """  ePeint = e; construireTampons(); majObjets();   // patch599""")
rep('relief3d.js', """// ---------- dessin ----------
function taille(){""", """// ---------- patch599 : les bâtiments debout et les flèches des sièges ----------
const BAT_TYPES = ['fonderie', 'forteresse', 'centre', 'banque', 'radar', 'artillerie', 'centrale', 'port'];
const AT = 96, ACOL = 16;   // une case de l'atlas : 96 px ; 16 cases par ligne (les 2 premières : les halos)
function atlasToile(){
  if(atlasToile.t) return atlasToile.t;
  const t = document.createElement('canvas'); t.width = AT * ACOL; t.height = AT * 4; t.g = t.getContext('2d');
  for(const [i, coul] of [[0, '5,10,22'], [1, '240,180,41']]){   // halo sombre (les autres) et doré (les miens)
    const h = t.g.createRadialGradient(AT * (i + .5), AT / 2, AT * .1, AT * (i + .5), AT / 2, AT * .5);
    h.addColorStop(0, `rgba(${coul},${i ? .55 : .8})`); h.addColorStop(.55, `rgba(${coul},${i ? .3 : .5})`); h.addColorStop(1, `rgba(${coul},0)`);
    t.g.fillStyle = h; t.g.fillRect(AT * i, 0, AT, AT);
  }
  atlasN = 2;
  return atlasToile.t = t;
}
function atlasEnvoyer(){
  gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, atlasB);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, atlasToile());
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.activeTexture(gl.TEXTURE0);
  atlasPret = true; aDessiner = true;
}
// la case d'un dessin (« fonderie-brique ») : chargée la première fois qu'on en a besoin
function atlasCase(nom){
  if(atlasCases.has(nom)) return atlasCases.get(nom);
  const t = atlasToile();
  if(atlasN >= ACOL * 4){ atlasCases.set(nom, -1); return -1; }
  const i = atlasN++; atlasCases.set(nom, null);
  const im = new Image();
  im.onload = () => {
    t.g.imageSmoothingEnabled = false;
    t.g.drawImage(im, (i % ACOL) * AT + 6, Math.floor(i / ACOL) * AT + 6, AT - 12, AT - 12);
    atlasCases.set(nom, i); if(gl) atlasEnvoyer();
  };
  im.onerror = () => atlasCases.set(nom, -1);
  im.src = 'batiments/' + nom + '.svg?v=' + ((typeof VERSION_JEU === 'string' && VERSION_JEU) || '1');
  return null;
}
function majObjets(){
  const bats = [], fleches = [];
  try{
    const d = typeof territoiresVisiblesCache === 'function' ? territoiresVisiblesCache() : null;
    const liste = d && d.liste ? d.liste : [];
    const parCode = new Map(liste.map(c => [String(c.code), c]));
    // les bâtiments
    if(typeof BATIMENTS_CARTE !== 'undefined' && BATIMENTS_CARTE.size){
      for(const c of liste){
        const bt = BATIMENTS_CARTE.get(String(c.code)); if(!bt) continue;
        const types = BAT_TYPES.filter(t => bt[t]);
        types.forEach((t, k) => {
          let style = '';
          try{ const mien = bt[t].moi && BATIMENTS && BATIMENTS[t]; style = btStyleDe(t, mien && !Array.isArray(mien) ? mien.style : ''); }catch(e){}
          const nom = style ? t + '-' + style : t;
          bats.push({ x: c.x, z: c.y, k, n: types.length, nom, moi: !!bt[t].moi, pret: !!bt[t].pret });
          atlasCase(nom);
        });
      }
    }
    // les flèches : mes sièges (or), les sièges contre moi (rouge)
    const depart = (cible, joueur) => {
      let best = null, bd = Infinity;
      for(const c of liste){
        if(c.joueur !== joueur || c.code === cible.code) continue;
        const dd = (c.x - cible.x) ** 2 + (c.y - cible.y) ** 2;
        if(dd < bd){ bd = dd; best = c; }
      }
      return best && Math.sqrt(bd) * KM <= 300 ? best : null;
    };
    const ajouter = (code, joueur, moi) => {
      const b = parCode.get(String(code)); if(!b || fleches.length >= 12) return;
      const a = depart(b, joueur); if(a) fleches.push({ a: [a.x, a.y], b: [b.x, b.y], moi });
    };
    if(typeof sgMes !== 'undefined') for(const s of sgMes) ajouter(s.commune, ID_MOI, true);
    if(typeof sgMenaces !== 'undefined'){
      const laisses = typeof sgLaisses === 'function' ? sgLaisses() : new Set();
      for(const m of sgMenaces) if(!laisses.has(m.id)) ajouter(m.commune, m.attaquant, false);
    }
  } catch(e){ R3.erreurObjets = String(e); }
  objets = { bats, fleches };
}
// le pied d'un bâtiment : un peu à droite de la commune s'il y en a plusieurs ; sa taille à l'écran selon la distance
function dessinerBatiments(){
  const L = objets.bats; if(!L.length || !atlasPret) return;
  const C = base.C, Kp = 2 * base.t / haut, v = [], dessines = [];
  for(const b of L){
    const i = atlasCases.get(b.nom); if(i == null || i < 0) continue;
    const ec = (b.k - (b.n - 1) / 2) * 1.6 / KM, x = b.x + ec * base.r[0], z = b.z + ec * base.r[2];
    const y = altitude(x, z) * HK, dist = Math.hypot(C[0] - x, C[1] - y, C[2] - z);
    const brut = 3.2 / KM / (dist * Kp);   // 3,2 km de haut (comme la maquette)
    if(brut < 16 || dist > base.brume) continue;   // trop loin : la carte garde l'essentiel
    dessines.push([x, y, z, borne(brut, 38, 84), i, b]);
  }
  if(!dessines.length) return;
  for(const halo of [true, false]) for(const [x, y, z, px, i, b] of dessines){
    const c = halo ? (b.moi ? 1 : 0) : i, u0 = (c % ACOL) * AT / (AT * ACOL), v0 = Math.floor(c / ACOL) * AT / (AT * 4);
    const du = 1 / ACOL, dv = 1 / 4, s = halo ? 1.75 : 1, bas = halo ? -.28 * px : 0, w = px * s / 2, h = px * s, a = b.pret ? 1 : .55;
    const coin = (cx, cy, tu, tv) => v.push(x, y, z, cx, cy, tu, tv, a);
    coin(-w, bas, u0, v0 + dv); coin(w, bas, u0 + du, v0 + dv); coin(w, bas + h, u0 + du, v0);
    coin(-w, bas, u0, v0 + dv); coin(w, bas + h, u0 + du, v0); coin(-w, bas + h, u0, v0);
  }
  const n = dessines.length * 6;
  gl.useProgram(progB);
  gl.uniformMatrix4fv(UB.uVP, false, VP); gl.uniform2f(UB.uPx, 2 / larg, 2 / haut); gl.uniform3fv(UB.uCam, base.C); gl.uniform1f(UB.uLoin, base.brume);
  gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, atlasB); gl.activeTexture(gl.TEXTURE0);
  gl.bindBuffer(gl.ARRAY_BUFFER, bufB); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(3);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 32, 0); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 32, 12); gl.vertexAttribPointer(2, 2, gl.FLOAT, false, 32, 20); gl.vertexAttribPointer(3, 1, gl.FLOAT, false, 32, 28);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.uniform1f(UB.uHalo, 1);
  gl.drawArrays(gl.TRIANGLES, 0, n);
  gl.depthMask(true); gl.uniform1f(UB.uHalo, 0);
  gl.drawArrays(gl.TRIANGLES, n, n);
  gl.disable(gl.BLEND); gl.disableVertexAttribArray(3);
  gl.useProgram(prog);
}
function dessinerFleches(t){
  const L = objets.fleches; if(!L.length) return;
  const C = base.C, Kp = 2 * base.t / haut, N = ARC_N, v = new Float32Array(((N + 1) * 2 + 3) * 4);
  gl.useProgram(progF); gl.bindBuffer(gl.ARRAY_BUFFER, bufF);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 16, 0); gl.vertexAttribPointer(1, 1, gl.FLOAT, false, 16, 12);
  gl.uniformMatrix4fv(UF.uVP, false, VP); gl.uniform1f(UF.uT, (t / 1400) % 1);
  gl.depthMask(false); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  for(const f of L){
    const [ax, az] = f.a, [bx, bz] = f.b, d = Math.hypot(bx - ax, bz - az);
    if(d < 1e-6) continue;
    const lift = .25 / KM, ya = altitude(ax, az) * HK + lift, yb = altitude(bx, bz) * HK + lift * 1.6;
    let hm = Math.max(.6 / KM, d * .28);   // assez haut pour passer au-dessus des crêtes
    for(let i = 2; i <= N - 2; i++){ const k = i / N, sol = altitude(ax + (bx - ax) * k, az + (bz - az) * k) * HK + 1.2 * lift; hm = Math.max(hm, (sol - (ya + (yb - ya) * k)) / (4 * k * (1 - k))); }
    const P = []; for(let i = 0; i <= N; i++){ const k = i / N; P.push([ax + (bx - ax) * k, ya + (yb - ya) * k + hm * 4 * k * (1 - k), az + (bz - az) * k]); }
    const mid = P[N >> 1]; if(Math.hypot(C[0] - mid[0], C[1] - mid[1], C[2] - mid[2]) > base.brume) continue;
    const passe = (px, col, lueur) => {
      let o = 0, dir = null, Sf = null, hwFin = 0;
      for(let i = 0; i <= N; i++){
        const p = P[i], A = P[Math.max(0, i - 1)], B = P[Math.min(N, i + 1)];
        let T = [B[0] - A[0], B[1] - A[1], B[2] - A[2]]; const nt = Math.hypot(T[0], T[1], T[2]) || 1; T = [T[0] / nt, T[1] / nt, T[2] / nt];
        const V = [C[0] - p[0], C[1] - p[1], C[2] - p[2]], dist = Math.hypot(V[0], V[1], V[2]);
        let S = [T[1] * V[2] - T[2] * V[1], T[2] * V[0] - T[0] * V[2], T[0] * V[1] - T[1] * V[0]]; const ns = Math.hypot(S[0], S[1], S[2]) || 1;
        S = [S[0] / ns, S[1] / ns, S[2] / ns];
        const hw = dist * Kp * px / 2 * (i > N - 5 ? .15 + .85 * (N - i) / 5 : 1);   // le ruban s'affine sous la pointe
        v[o++] = p[0] + S[0] * hw; v[o++] = p[1] + S[1] * hw; v[o++] = p[2] + S[2] * hw; v[o++] = i / N;
        v[o++] = p[0] - S[0] * hw; v[o++] = p[1] - S[1] * hw; v[o++] = p[2] - S[2] * hw; v[o++] = i / N;
        if(i === N){ dir = T; Sf = S; hwFin = dist * Kp * px / 2; }
      }
      const tip = P[N], Lp = hwFin * 7, W = hwFin * 3.4, q = [tip[0] - dir[0] * Lp, tip[1] - dir[1] * Lp, tip[2] - dir[2] * Lp];
      for(const s of [0, 1, -1]){ v[o++] = s ? q[0] + Sf[0] * W * s : tip[0]; v[o++] = s ? q[1] + Sf[1] * W * s : tip[1]; v[o++] = s ? q[2] + Sf[2] * W * s : tip[2]; v[o++] = 1; }
      gl.bufferData(gl.ARRAY_BUFFER, v, gl.DYNAMIC_DRAW);
      gl.uniform4fv(UF.uCol, col); gl.uniform1f(UF.uOn, lueur);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, (N + 1) * 2); gl.drawArrays(gl.TRIANGLES, (N + 1) * 2, 3);
    };
    passe(10, [.03, .06, .13, .8], 0);
    passe(5, f.moi ? [1, .78, .26, 1] : [.93, .3, .32, 1], 1);
  }
  gl.disable(gl.BLEND); gl.depthMask(true);
  gl.useProgram(prog);
}

// ---------- dessin ----------
function taille(){""")

# 3. dans la boucle : les impulsions des flèches demandent une image sur deux ; on dessine bâtiments et flèches avant les vignettes
rep('relief3d.js', """  if(!aDessiner) return;
  aDessiner = false;
  calculerVP();""", """  if(objets.fleches.length && !matchMedia('(prefers-reduced-motion: reduce)').matches && (R3.images & 1)) aDessiner = true;   // patch599 : les impulsions
  if(!aDessiner){ R3.images = (R3.images || 0) + 1; return; }
  aDessiner = false;
  calculerVP();""")
rep('relief3d.js', """  if(nbT && detailPret){
    gl.useProgram(prog2);""", """  try{ dessinerBatiments(); dessinerFleches(t); } catch(e){ R3.erreurObjets = String(e); }   // patch599
  for(let i = 0; i < 3; i++) gl.enableVertexAttribArray(i);
  if(nbT && detailPret){
    gl.useProgram(prog2);""")
rep('relief3d.js', """R3.toiles = function(){ return [toileB, toileD]; };""", """R3.toiles = function(){ return [toileB, toileD]; };
R3.objets = function(){ return { bats: objets.bats.length, fleches: objets.fleches.length, atlas: atlasN, pret: atlasPret }; };   // patch599
R3.batimentsDebout = true;   // patch599 : en relief, les bâtiments sont dessinés debout (les pastilles à plat ne sont plus peintes)""")

# ---------- app.js : en relief, plus de pastilles à plat pour les bâtiments ----------
rep('app.js', """function dessinerBatimentsCanvas(ctx, liste){
  if(!BT_TRACES) return;""", """function dessinerBatimentsCanvas(ctx, liste){
  if(!BT_TRACES) return;
  if(window.R3 && R3.peint && R3.batimentsDebout) return;   // patch599 : en relief, ils sont debout""")
