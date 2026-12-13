// TerraFront — la « Vue relief » (saison 4). Chargé à la demande par app.js (reliefBasculer).
// Principe : la carte que le jeu dessine déjà (dessinerCanvas : couleurs, motifs, bâtiments, sièges…) est peinte
// dans une image, et cette image est posée sur le relief. Rien du jeu n'est redessiné ici.
// - le relief : relief/base.json (grille d'ensemble) + relief/t/X_Y.json (dalles fines, à la demande), voir _donnees/relief/relief3d.py
// - la caméra suit mapZoom / mapPanX / mapPanY (le centre de l'écran et l'échelle), plus une pente et un cap
// - ecranVersCarte() passe par R3.ecranVersCarte : un toucher trouve la commune sous le doigt, relief compris
(function(){
'use strict';
const R3 = window.R3 = { actif: false, peint: false, pret: false, erreur: null };
const rad = (d) => d * Math.PI / 180, borne = (v, a, b) => Math.min(b, Math.max(a, v));
const FOV = rad(34), TANF = Math.tan(FOV / 2), PENTE_MAX = 55, PENTE_DEPART = 46, EXAG = 2.3, EXAG_PRES = 1.6;
const MER = [13 / 255, 31 / 255, 58 / 255];
let gl, GL2, prog, U = {}, toileGL, wrap, K, HB, BW, BH, NF, NB, NC;
let X0, Z0, TX, TZ, KM, HK;                 // origine et taille d'une dalle en unités de carte ; km par unité ; unités par mètre (exagéré)
let morceaux = [], idx = {}, bufMer;
const tuiles = new Map(); let enCours = 0, tGestion = 0, DALLES_MAX = 8;
const cam = { x: 500, y: 0, z: 500, d: 2000, pente: 0, cap: 0 };
let VP = new Float32Array(16), base = null, larg = 1, haut = 1, dpr = 1;
let aDessiner = true, aPeindre = true, anim = null, memo = [0, 0, 0], ecrit = false, boucle = 0;
let prog2, U2 = {}, texI, toileI, tampons = [], bufT = null, nbT = 0, ePeint = 1;
const AW = 2048, AH = 1024; let at = null;   // la planche des indications : chacune y a sa case
let seuilAvant = null, cacheBase = [null, '', null];
let texB, texD, toileB, toileD, rectD = [0, 0, 1, 1], detailPret = false, tPeintBase = -1e9, signBase = '', TEXD = 2048;

// ---------- géographie ----------
const versX = (lon) => (lon - mapBounds.lonMin) / (mapBounds.lonMax - mapBounds.lonMin) * MAP_W;
const versZ = (lat) => (mapBounds.latMax - lat) / (mapBounds.latMax - mapBounds.latMin) * MAP_H;
function bil(A, w, a, b){ const i = Math.floor(a), j = Math.floor(b), u = a - i, v = b - j, k = j * w + i; return (A[k] * (1 - u) + A[k + 1] * u) * (1 - v) + (A[k + w] * (1 - u) + A[k + w + 1] * u) * v; }
function altitude(x, z){   // en mètres : la dalle fine si elle est chargée, sinon la grille d'ensemble
  const fx = (x - X0) / TX, fz = (z - Z0) / TZ;
  if(fx < 0 || fz < 0 || fx >= K.ntx || fz >= K.nty) return 0;
  const tx = Math.floor(fx), ty = Math.floor(fz), t = tuiles.get(tx + '_' + ty);
  if(t && t.pret) return bil(t.H, NF + 1, borne((fx - tx) * NF, 0, NF - .001), borne((fz - ty) * NF, 0, NF - .001));
  return bil(HB, BW, borne(fx * NB, 0, BW - 1.001), borne(fz * NB, 0, BH - 1.001));
}
function decoder(b64, w){   // entiers 16 bits (demi-mètres), chaque ligne en différences → mètres
  const bin = atob(b64), n = bin.length >> 1, H = new Float32Array(n);
  for(let i = 0, v = 0; i < n; i++){
    const d = bin.charCodeAt(2 * i) | (bin.charCodeAt(2 * i + 1) << 8);
    v = i % w ? (v + d) & 65535 : d;
    H[i] = v * K.unite;
  }
  return H;
}

// ---------- caméra ----------
// de loin le relief est grossi (sinon l'Europe paraît plate) ; de près il l'est moins, pour que les communes gardent leur forme
function exageration(){ const k = borne(Math.log(cam.d * KM / 250) / Math.log(1500 / 250), 0, 1); return EXAG_PRES + (EXAG - EXAG_PRES) * k; }
function calculerBase(){
  HK = exageration() / (1000 * KM);
  const sb = Math.sin(rad(cam.cap)), cb = Math.cos(rad(cam.cap)), sp = Math.sin(rad(cam.pente)), cp = Math.cos(rad(cam.pente));
  const r = [cb, 0, sb], u = [sb * cp, sp, -cb * cp], f = [sb * sp, -cp, -cb * sp];
  const C = [cam.x - f[0] * cam.d, cam.y - f[1] * cam.d, cam.z - f[2] * cam.d];
  base = { r, u, f, C, t: TANF, a: larg / haut, pres: Math.max(.02, cam.d * .03), loin: cam.d * 7 + 320 / KM, brume: cam.d * 3.3 };
  return base;
}
function calculerVP(){
  const B = calculerBase(), { r, u, f, C } = B, fo = 1 / B.t, n = B.pres, l = B.loin;
  const P = [fo / B.a, 0, 0, 0, 0, fo, 0, 0, 0, 0, (l + n) / (n - l), -1, 0, 0, 2 * l * n / (n - l), 0];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const V = [r[0], u[0], -f[0], 0, r[1], u[1], -f[1], 0, r[2], u[2], -f[2], 0, -dot(r, C), -dot(u, C), dot(f, C), 1];
  for(let c = 0; c < 4; c++) for(let li = 0; li < 4; li++){
    let s = 0; for(let k = 0; k < 4; k++) s += P[k * 4 + li] * V[c * 4 + k];
    VP[c * 4 + li] = s;
  }
}
function rayon(sx, sy){
  const B = base || calculerBase(), nx = sx / larg * 2 - 1, ny = 1 - sy / haut * 2;
  const d = [0, 1, 2].map(i => B.f[i] + B.r[i] * nx * B.t * B.a + B.u[i] * ny * B.t);
  const n = Math.hypot(d[0], d[1], d[2]);
  return [d[0] / n, d[1] / n, d[2] / n];
}
function surPlan(sx, sy, yPlan){   // où le rayon de l'écran touche le plan horizontal y = yPlan
  const d = rayon(sx, sy), C = base.C;
  if(d[1] > -.03) return null;
  const t = (yPlan - C[1]) / d[1];
  return t > 0 ? [C[0] + d[0] * t, yPlan, C[2] + d[2] * t] : null;
}
function surRelief(sx, sy){   // où le rayon de l'écran touche le relief
  const d = rayon(sx, sy), C = base.C, loin = base.loin, pas0 = .12 / KM;
  let t = 0, avant = 0;
  while(t < loin){
    avant = t; t += Math.max(pas0, t * .012);
    const x = C[0] + d[0] * t, y = C[1] + d[1] * t, z = C[2] + d[2] * t;
    if(y < altitude(x, z) * HK){
      let a = avant, b = t;
      for(let i = 0; i < 10; i++){ const m = (a + b) / 2; if(C[1] + d[1] * m < altitude(C[0] + d[0] * m, C[2] + d[2] * m) * HK) b = m; else a = m; }
      return [C[0] + d[0] * b, C[1] + d[1] * b, C[2] + d[2] * b];
    }
    if(y < -1) break;
  }
  return null;
}
function limites(){
  const ech = echelleCarte();
  return [haut / (2 * ech * zoomMaxCarte() * TANF), haut / (2 * ech * MAP_ZOOM_MIN * TANF)];
}
function limiter(){
  const [dMin, dMax] = limites();
  cam.pente = borne(cam.pente, 0, PENTE_MAX); cam.d = borne(cam.d, dMin, dMax);
  cam.x = borne(cam.x, 0, MAP_W); cam.z = borne(cam.z, 0, MAP_H);
  cam.cap = ((cam.cap + 180) % 360 + 360) % 360 - 180;
}
// la caméra d'après la vue du jeu (centre de l'écran, échelle)
function lire(){
  const e = echelleCarte() * mapZoom;
  if(!(e > 0)) return;
  cam.x = (larg / 2 - mapPanX) / e; cam.z = (haut / 2 - mapPanY) / e; cam.d = haut / (2 * e * TANF);
  memo = [mapZoom, mapPanX, mapPanY]; aDessiner = true;
}
// la vue du jeu d'après la caméra (après un geste)
function ecrire(){
  limiter();
  const e = haut / (2 * cam.d * TANF), z = e / echelleCarte(), avant = mapZoom;
  mapZoom = z; mapPanX = larg / 2 - cam.x * e; mapPanY = haut / 2 - cam.z * e;
  if(franchitUnSeuil(avant, z)) setTimeout(renderMapOverlay, 0);
  ecrit = true;
  try{ applyMapTransform(); } finally { ecrit = false; }
  cam.x = (larg / 2 - mapPanX) / e; cam.z = (haut / 2 - mapPanY) / e;   // le jeu garde la carte dans son cadre
  memo = [mapZoom, mapPanX, mapPanY]; aDessiner = true;
}
// change la caméra en gardant sous le point d'écran (sx, sy) le même point du sol
function ancrer(sx, sy, changer, sx2, sy2){
  calculerBase();
  const avant = surPlan(sx, sy, cam.y);
  changer();
  limiter(); calculerBase();
  const apres = surPlan(sx2 == null ? sx : sx2, sy2 == null ? sy : sy2, cam.y);
  if(avant && apres){ cam.x += avant[0] - apres[0]; cam.z += avant[2] - apres[2]; }
  ecrire();
}
function allerA(c, duree){
  const but = Object.assign({ pente: cam.pente, cap: cam.cap }, c);
  const dc = ((but.cap - cam.cap + 540) % 360) - 180;
  if(matchMedia('(prefers-reduced-motion: reduce)').matches || duree === 0){ cam.pente = but.pente; cam.cap = but.cap; anim = null; aDessiner = true; aPeindre = true; return; }
  anim = { t0: performance.now(), duree: duree || 800, de: { pente: cam.pente, cap: cam.cap }, but, dc };
  aDessiner = true;
}

// ---------- WebGL ----------
const VS = `attribute vec2 aP; attribute float aH; attribute vec2 aG;
uniform mat4 uVP; uniform float uEx;
varying vec2 vP; varying vec3 vN; varying float vH; varying vec3 vW;
void main(){ vec3 w = vec3(aP.x, aH * uEx, aP.y); vW = w; vH = aH; vP = aP;
  vN = vec3(-aG.x * uEx, 1., -aG.y * uEx); gl_Position = uVP * vec4(w, 1.); }`;
const FS = `#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
uniform sampler2D uTB; uniform sampler2D uTD; uniform vec4 uRB; uniform vec4 uRD; uniform float uOnD;
uniform vec3 uCam; uniform vec3 uFond; uniform float uLoin;
varying vec2 vP; varying vec3 vN; varying float vH; varying vec3 vW;
void main(){
  vec2 ub = (vP - uRB.xy) * uRB.zw, ud = (vP - uRD.xy) * uRD.zw;
  vec3 c = texture2D(uTB, ub).rgb;
  vec2 m = min(ud, 1. - ud);
  float w = uOnD * smoothstep(0., .035, min(m.x, m.y));
  if(w > 0.) c = mix(c, texture2D(uTD, ud).rgb, w);
  vec3 n = normalize(vN);
  float d = max(dot(n, normalize(vec3(-.55, .62, -.56))), 0.);
  float pente = 1. - n.y;
  float l = .57 + .69 * d;                                   // 1 sur le plat : les couleurs du jeu sont gardées
  l *= mix(1., .90, smoothstep(.2, .75, pente));
  c *= l;
  c += vec3(.14, .17, .22) * max(d - .62, 0.) * 2.0;         // les versants au soleil s'éclairent, même sur une terre sombre
  c = mix(c, vec3(.90, .94, 1.) * min(l, 1.2), .22 * smoothstep(2300., 3300., vH));   // un voile de neige en haute montagne
  float f = smoothstep(uLoin * .52, uLoin, distance(vW, uCam));
  gl_FragColor = vec4(mix(c, uFond, f * .9), 1.); }`;
// les indications (marqueurs, bâtiments, étiquettes…) : des vignettes droites, face à l'écran, découpées dans le calque
const VST = `attribute vec2 aA; attribute float aH; attribute vec2 aC; attribute vec2 aT;
uniform mat4 uVP; uniform float uEx; uniform vec2 uPx; uniform vec3 uCam; uniform float uD; uniform float uLoin;
varying vec2 vUV; varying float vF;
void main(){ vec3 w = vec3(aA.x, aH * uEx, aA.y);
  vec4 p = uVP * vec4(w, 1.), q = uVP * vec4(mix(w, uCam, .04), 1.);   // q : un peu vers la caméra, pour ne pas se cacher dans sa propre pente
  float s = clamp(uD / p.w, .6, 1.25);
  p.xy += vec2(aC.x, -aC.y) * uPx * s * p.w;
  p.z = q.z / q.w * p.w;
  vUV = aT;
  vF = 1. - .9 * smoothstep(uLoin * .52, uLoin, distance(w, uCam));
  gl_Position = p; }`;
const FST = `precision mediump float;
uniform sampler2D uTI; varying vec2 vUV; varying float vF;
void main(){ vec4 c = texture2D(uTI, vUV); if(c.a < .01) discard; gl_FragColor = c * vF; }`;
// patch599 : les bâtiments debout (pixel art) : un quart de vignette par coin, en pixels d'écran, à la profondeur de leur pied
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
  const opt = { antialias: true, alpha: false, powerPreference: 'high-performance' };
  gl = toileGL.getContext('webgl2', opt); GL2 = !!gl;
  if(!gl){ gl = toileGL.getContext('webgl', opt); if(!gl || !gl.getExtension('OES_element_index_uint')) throw new Error('Cet appareil n’affiche pas la carte en relief.'); }
  const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if(!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
  prog = gl.createProgram(); gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS));
  ['aP', 'aH', 'aG'].forEach((n, i) => gl.bindAttribLocation(prog, i, n));
  gl.linkProgram(prog);
  if(!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
  prog2 = gl.createProgram(); gl.attachShader(prog2, sh(gl.VERTEX_SHADER, VST)); gl.attachShader(prog2, sh(gl.FRAGMENT_SHADER, FST));
  ['aA', 'aH', 'aC', 'aT'].forEach((n, i) => gl.bindAttribLocation(prog2, i, n));
  gl.linkProgram(prog2);
  if(!gl.getProgramParameter(prog2, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog2));
  for(const n of ['uVP', 'uEx', 'uPx', 'uCam', 'uD', 'uLoin', 'uTI']) U2[n] = gl.getUniformLocation(prog2, n);
  gl.useProgram(prog2); gl.uniform1i(U2.uTI, 2);
  texI = gl.createTexture(); bufT = { v: gl.createBuffer(), i: gl.createBuffer() };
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
  bufB = gl.createBuffer(); bufF = gl.createBuffer(); atlasB = gl.createTexture();
  gl.useProgram(prog);
  for(const n of ['uVP', 'uEx', 'uTB', 'uTD', 'uRB', 'uRD', 'uOnD', 'uCam', 'uFond', 'uLoin']) U[n] = gl.getUniformLocation(prog, n);
  for(let i = 0; i < 3; i++) gl.enableVertexAttribArray(i);
  gl.enable(gl.DEPTH_TEST);
  gl.clearColor(MER[0], MER[1], MER[2], 1);
  gl.uniform3fv(U.uFond, MER); gl.uniform1i(U.uTB, 0); gl.uniform1i(U.uTD, 1);
  TEXD = Math.min(gl.getParameter(gl.MAX_TEXTURE_SIZE), 2048);
  texB = gl.createTexture(); texD = gl.createTexture();
}
// les triangles d'un morceau de n x n mailles, plus sa jupe (un bord qui descend, pour cacher les raccords entre morceaux)
function indices(n){
  if(idx[n]) return idx[n];
  const m = n + 1, a = new Uint32Array(n * n * 6 + 4 * n * 6); let q = 0;
  for(let j = 0; j < n; j++) for(let i = 0; i < n; i++){ const p = j * m + i; a[q++] = p; a[q++] = p + m; a[q++] = p + 1; a[q++] = p + 1; a[q++] = p + m; a[q++] = p + m + 1; }
  const S = m * m, bords = [(k) => k, (k) => n * m + k, (k) => k * m, (k) => k * m + n];
  bords.forEach((f, e) => { for(let k = 0; k < n; k++){ const p = f(k), p2 = f(k + 1), s = S + e * m + k; a[q++] = p; a[q++] = p2; a[q++] = s; a[q++] = p2; a[q++] = s + 1; a[q++] = s; } });
  const b = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, b); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, a, gl.STATIC_DRAW);
  return idx[n] = { b, nb: a.length };
}
// un morceau de relief : n x n mailles prises tous les « pas » points dans la grille A (large de w points), à partir de (i0, j0)
function creerMorceau(A, w, i0, j0, n, pas, x0, z0, px, pz, chute){
  const m = n + 1, hmax = A.length / w - 1, v = new Float32Array((m * m + 4 * m) * 5);
  const h = (i, j) => A[borne(j, 0, hmax) * w + borne(i, 0, w - 1)];
  for(let j = 0, o = 0; j < m; j++) for(let i = 0; i < m; i++, o += 5){
    const I = i0 + i * pas, J = j0 + j * pas, i1 = Math.min(w - 1, I + pas), i2 = Math.max(0, I - pas), j1 = Math.min(hmax, J + pas), j2 = Math.max(0, J - pas);
    v[o] = x0 + i * px * pas; v[o + 1] = z0 + j * pz * pas; v[o + 2] = h(I, J);
    v[o + 3] = (h(i1, J) - h(i2, J)) / ((i1 - i2) * px); v[o + 4] = (h(I, j1) - h(I, j2)) / ((j1 - j2) * pz);
  }
  const bords = [(k) => k, (k) => n * m + k, (k) => k * m, (k) => k * m + n];
  bords.forEach((f, e) => { for(let k = 0; k < m; k++){ const s = f(k) * 5, o = (m * m + e * m + k) * 5; v[o] = v[s]; v[o + 1] = v[s + 1]; v[o + 2] = v[s + 2] - chute; v[o + 3] = v[s + 3]; v[o + 4] = v[s + 4]; } });
  const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, v, gl.STATIC_DRAW);
  return b;
}
function envoyerTexture(tex, unite, toile, mip){
  gl.activeTexture(gl.TEXTURE0 + unite); gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, toile);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  if(mip){ gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); }
  else gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  const an = gl.getExtension('EXT_texture_filter_anisotropic');
  if(an) gl.texParameterf(gl.TEXTURE_2D, an.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(an.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
  gl.activeTexture(gl.TEXTURE0);
}
function visible(cx, cz, r){   // la boule de rayon r autour du morceau touche-t-elle le champ ?
  const w = VP[3] * cx + VP[11] * cz + VP[15], x = VP[0] * cx + VP[8] * cz + VP[12], y = VP[1] * cx + VP[9] * cz + VP[13], k = r * 9;
  return w > -r && Math.abs(x) < w + k && Math.abs(y) < w + k * 1.6;
}
function dessinerMorceau(vbo, n){
  gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 20, 0); gl.vertexAttribPointer(1, 1, gl.FLOAT, false, 20, 8); gl.vertexAttribPointer(2, 2, gl.FLOAT, false, 20, 12);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, idx[n].b);
  gl.drawElements(gl.TRIANGLES, idx[n].nb, gl.UNSIGNED_INT, 0);
  R3.triangles += idx[n].nb / 3;
}

// ---------- le relief ----------
function preparerRelief(){
  X0 = versX(K.lon0); Z0 = versZ(K.lat1);
  TX = K.dlon / (mapBounds.lonMax - mapBounds.lonMin) * MAP_W; TZ = K.dlat / (mapBounds.latMax - mapBounds.latMin) * MAP_H;
  KM = (mapBounds.lonMax - mapBounds.lonMin) * Math.cos(rad((mapBounds.latMin + mapBounds.latMax) / 2)) * 111.32 / MAP_W;
  HK = EXAG / (1000 * KM);
  NC = NB / 3;
  indices(NB); indices(NC); indices(NF);
  morceaux = [];
  const fines = new Set(K.fines);
  for(let ty = 0; ty < K.nty; ty++) for(let tx = 0; tx < K.ntx; tx++){
    const x0 = X0 + tx * TX, z0 = Z0 + ty * TZ;
    if(x0 + TX < 0 || z0 + TZ < 0 || x0 > MAP_W || z0 > MAP_H) continue;   // hors de la carte du jeu
    let hm = 0;
    for(let j = 0; j <= NB; j++) for(let i = 0; i <= NB; i++){ const h = HB[(ty * NB + j) * BW + tx * NB + i]; if(h > hm) hm = h; }
    if(hm < 1) continue;   // la mer et les plaines au niveau de la mer : le grand plan suffit
    const cle = tx + '_' + ty;
    morceaux.push({ cle, tx, ty, x0, z0, cx: x0 + TX / 2, cz: z0 + TZ / 2, hm, fine: fines.has(cle),
                    loin: creerMorceau(HB, BW, tx * NB, ty * NB, NC, 3, x0, z0, TX / NB, TZ / NB, 400), pres: null });
  }
  // le grand plan au niveau de la mer (la mer, les terres sans relief)
  const g = 40, mx = MAP_W * 2, mz = MAP_H * 2, v = new Float32Array((g + 1) * (g + 1) * 5), ix = new Uint32Array(g * g * 6);
  for(let j = 0, o = 0; j <= g; j++) for(let i = 0; i <= g; i++, o += 5){ v[o] = -mx / 4 + i / g * mx; v[o + 1] = -mz / 4 + j / g * mz; v[o + 2] = -1; }
  for(let j = 0, q = 0; j < g; j++) for(let i = 0; i < g; i++){ const p = j * (g + 1) + i; ix[q++] = p; ix[q++] = p + g + 1; ix[q++] = p + 1; ix[q++] = p + 1; ix[q++] = p + g + 1; ix[q++] = p + g + 2; }
  bufMer = { v: gl.createBuffer(), i: gl.createBuffer(), nb: ix.length };
  gl.bindBuffer(gl.ARRAY_BUFFER, bufMer.v); gl.bufferData(gl.ARRAY_BUFFER, v, gl.STATIC_DRAW);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, bufMer.i); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ix, gl.STATIC_DRAW);
}
async function chargerTuile(m){
  const t = { cle: m.cle, pret: false, x0: m.x0, z0: m.z0, cx: m.cx, cz: m.cz };
  tuiles.set(m.cle, t); enCours++;
  try{
    const R = await fetch('relief/t/' + m.cle + '.json?v=' + K.version).then(r => { if(!r.ok) throw new Error('dalle'); return r.json(); });
    if(tuiles.get(m.cle) !== t || !gl) return;
    t.H = decoder(R.b64, NF + 1);
    t.vbo = creerMorceau(t.H, NF + 1, 0, 0, NF, 1, t.x0, t.z0, TX / NF, TZ / NF, 350);
    t.pret = true; aDessiner = true; construireTampons();
  }catch(e){ if(tuiles.get(m.cle) === t){ tuiles.delete(m.cle); m.rate = (m.rate || 0) + 1; } }
  finally{ enCours--; }
}
function gererTuiles(t){
  if(t - tGestion < 200) return;
  tGestion = t;
  const veut = [];
  if(cam.d * KM < 340){
    // le sol le plus proche de la caméra occupe le plus de place à l'écran : on charge d'abord de ce côté
    const av = -cam.d * .24 * Math.sin(rad(cam.pente)), cx = cam.x + Math.sin(rad(cam.cap)) * av, cz = cam.z - Math.cos(rad(cam.cap)) * av, R = borne(cam.d * KM * .7, 80, 190) / KM;
    for(const m of morceaux){ if(!m.fine || m.rate > 2) continue; const dd = Math.hypot(m.cx - cx, m.cz - cz); if(dd < R + 42 / KM) veut.push([dd, m]); }
    veut.sort((a, b) => a[0] - b[0]); veut.length = Math.min(veut.length, DALLES_MAX);
  }
  for(const [, m] of veut) if(!tuiles.has(m.cle) && enCours < 3) chargerTuile(m);
  if(tuiles.size > DALLES_MAX + 5){   // on libère les dalles les plus lointaines
    const garde = new Set(veut.map(v => v[1].cle));
    const loin = [...tuiles.values()].filter(x => x.pret && !garde.has(x.cle)).sort((a, b) => Math.hypot(b.cx - cam.x, b.cz - cam.z) - Math.hypot(a.cx - cam.x, a.cz - cam.z));
    for(const x of loin.slice(0, tuiles.size - DALLES_MAX - 3)){ gl.deleteBuffer(x.vbo); tuiles.delete(x.cle); }
  }
}

// ---------- la carte du jeu, peinte dans une image ----------
function peindreToile(toile, zoom, dens, x0, y0){
  const sv = [CV.ctx, CV.dpr, CV.largeur, CV.hauteur, mapZoom, mapPanX, mapPanY, CV.geste];
  const e = echelleCarte() * zoom;
  CV.ctx = toile.g; CV.dpr = dens; CV.largeur = toile.width / dens; CV.hauteur = toile.height / dens;
  mapZoom = zoom; mapPanX = -x0 * e; mapPanY = -y0 * e; CV.geste = false;
  R3.peint = true;
  try{ dessinerCanvas(); }
  catch(err){ R3.erreur = err; }
  finally{ R3.peint = false; [CV.ctx, CV.dpr, CV.largeur, CV.hauteur, mapZoom, mapPanX, mapPanY, CV.geste] = sv; }
}
function construireTampons(){
  if(!gl || !bufT) return;
  const n = tampons.length, v = new Float32Array(n * 28), ix = new Uint32Array(n * 6);
  for(let i = 0, o = 0; i < n; i++){
    const [x, z, rx, rz, cx, cy, cw, ch] = tampons[i], h = altitude(x, z);
    for(const [sx, sz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]){
      v[o++] = x; v[o++] = z; v[o++] = h; v[o++] = sx * rx; v[o++] = sz * rz;
      v[o++] = (cx + (sx > 0 ? cw : 0)) / AW; v[o++] = (cy + (sz > 0 ? ch : 0)) / AH;
    }
    const p = i * 4, q = i * 6; ix[q] = p; ix[q + 1] = p + 2; ix[q + 2] = p + 1; ix[q + 3] = p + 1; ix[q + 4] = p + 2; ix[q + 5] = p + 3;
  }
  gl.bindBuffer(gl.ARRAY_BUFFER, bufT.v); gl.bufferData(gl.ARRAY_BUFFER, v, gl.DYNAMIC_DRAW);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, bufT.i); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ix, gl.DYNAMIC_DRAW);
  nbT = n * 6; aDessiner = true;
}
function signature(){
  try{ return [jetonCarte(collectionMap), collectionMap.size, jetonCarte(othersMap), othersMap.size, showOthers ? 1 : 0, Object.keys(CALQUES).map(k => CALQUES[k] ? 1 : 0).join('')].join('|'); }
  catch(e){ return ''; }
}
// le sol que l'écran montre : son cadre (en unités de carte), borné en profondeur
function empreinte(){
  calculerBase();
  const C = base.C, lim = cam.d * 2.4, P = [];
  for(const [sx, sy] of [[0, 0], [larg, 0], [larg, haut], [0, haut], [larg / 2, haut]]){
    const d = rayon(sx, sy);
    let t = d[1] < -.02 ? (0 - C[1]) / d[1] : lim;
    t = Math.min(t, lim);
    P.push([C[0] + d[0] * t, C[2] + d[2] * t]);
  }
  const xs = P.map(p => p[0]), zs = P.map(p => p[1]);
  return [Math.min(...xs), Math.min(...zs), Math.max(...xs), Math.max(...zs), C[0], C[2]];
}
function peindre(t){
  if(!toileB){
    toileB = document.createElement('canvas'); toileB.width = 1024; toileB.height = Math.max(64, Math.round(1024 * MAP_H / MAP_W)); toileB.g = toileB.getContext('2d');
    toileD = document.createElement('canvas'); toileD.width = toileD.height = TEXD; toileD.g = toileD.getContext('2d');
  }
  const ech = echelleCarte(), s = signature(), t0 = performance.now();
  // 1. la carte entière, de loin (les départements) : sert au loin, hors du cadre net
  if(s !== signBase || t - tPeintBase > 30000){
    signBase = s; tPeintBase = t;
    // l'image d'ensemble garde ses propres listes : celles du jeu (la commune sous le doigt…) restent au zoom affiché
    const sv = [CV.donnees, CV.donneesSignature, CV.reperage];
    [CV.donnees, CV.donneesSignature, CV.reperage] = cacheBase;
    R3.sansNoms = true;
    peindreToile(toileB, MAP_ZOOM_MIN, toileB.width / (MAP_W * ech * MAP_ZOOM_MIN), 0, 0);
    R3.sansNoms = false;
    cacheBase = [CV.donnees, CV.donneesSignature, CV.reperage];
    [CV.donnees, CV.donneesSignature, CV.reperage] = sv;
    envoyerTexture(texB, 0, toileB, GL2);
    R3.msBase = Math.round(performance.now() - t0);
  }
  // 2. le cadre net, autour de ce que l'écran montre, à l'échelle de l'écran
  // L'image suit la forme de ce sol (en hauteur sur un téléphone tenu droit) ; si elle ne peut pas tout couvrir
  // en restant nette, elle couvre le côté de la caméra et le lointain garde l'image d'ensemble.
  const e = ech * mapZoom, [ax, az, bx, bz, fx, fz] = empreinte(), t1 = performance.now();
  const lw = (bx - ax) * 1.05, lh = (bz - az) * 1.05, forme = lw / lh;
  const tw = forme < .7 ? TEXD / 2 : TEXD, th = forme > 1.43 ? TEXD / 2 : TEXD;
  if(toileD.width !== tw || toileD.height !== th){ toileD.width = tw; toileD.height = th; }
  if(!toileI){ toileI = document.createElement('canvas'); toileI.width = AW; toileI.height = AH; toileI.g = toileI.getContext('2d'); }
  toileI.g.setTransform(1, 0, 0, 1, 0, 0); toileI.g.clearRect(0, 0, AW, AH);
  const densMax = Math.min(2, window.devicePixelRatio || 1), densMin = Math.min(1.25, densMax);
  const dens = borne(Math.min(tw / (lw * e), th / (lh * e)), densMin, densMax);
  const cw = tw / (dens * e), ch = th / (dens * e);
  const placer = (a, b, f, c) => (b - a) <= c ? (a + b) / 2 - c / 2 : (f < (a + b) / 2 ? a - c * .02 : b - c * .98);
  const x0 = placer(ax, bx, fx, cw), z0 = placer(az, bz, fz, ch);
  tampons = []; R3.ctxSol = toileD.g; R3.ctxCalque = toileI.g;
  at = { x: 0, y: 0, rang: 0, ouvert: false, k: e * dens, x0, z0 };
  peindreToile(toileD, mapZoom, dens, x0, z0);
  if(at.ouvert) toileI.g.restore();
  R3.ctxSol = R3.ctxCalque = null;
  envoyerTexture(texD, 1, toileD, true);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  envoyerTexture(texI, 2, toileI, false);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
  ePeint = e; construireTampons(); majObjets();   // patch599
  rectD = [x0, z0, 1 / cw, 1 / ch]; detailPret = true;
  R3.msDetail = Math.round(performance.now() - t1); R3.dens = dens;
  aDessiner = true;
}

// ---------- patch599 : les bâtiments debout et les flèches des sièges ----------
const BAT_TYPES = ['fonderie', 'forteresse', 'centre', 'banque', 'radar', 'artillerie', 'centrale', 'port'];
const AT = 96, ACOL = 16, ALIG = 6;   // patch602 : 6 lignes   // une case de l'atlas : 96 px ; 16 cases par ligne (les 2 premières : les halos)
function atlasToile(){
  if(atlasToile.t) return atlasToile.t;
  const t = document.createElement('canvas'); t.width = AT * ACOL; t.height = AT * ALIG; t.g = t.getContext('2d');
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
  if(atlasN >= ACOL * ALIG){ atlasCases.set(nom, -1); return -1; }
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
// patch602 : une garnison = 1 à 3 soldats (pixel art dessiné ici) et un fanion avec son énergie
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
    // patch602 : mes garnisons, à gauche de la commune (les bâtiments sont à droite)
    if(typeof garnisonsMoi !== 'undefined' && garnisonsMoi.size && !(typeof CALQUES !== 'undefined' && CALQUES.batiments === false)){
      for(const c of liste){
        if(c.joueur !== ID_MOI) continue;
        const gn = garnisonsMoi.get(String(c.code)); if(!gn) continue;
        const n = Math.max(0, Math.min(10, Number(gn.energie) || 0));
        atlasTroupe(n);
        bats.push({ x: c.x, z: c.y, k: 0, n: 1, nom: 'troupe-' + n, moi: false, pret: true, troupe: true });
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
    const ec = b.troupe ? -2.1 / KM : (b.k - (b.n - 1) / 2) * 1.6 / KM, x = b.x + ec * base.r[0], z = b.z + ec * base.r[2];   // patch602
    const y = altitude(x, z) * HK, dist = Math.hypot(C[0] - x, C[1] - y, C[2] - z);
    const brut = 3.2 / KM / (dist * Kp);   // 3,2 km de haut (comme la maquette)
    if(brut < 16 || dist > base.brume) continue;   // trop loin : la carte garde l'essentiel
    dessines.push([x, y, z, borne(brut, 38, 84) * (b.troupe ? .78 : 1), i, b]);
  }
  if(!dessines.length) return;
  for(const halo of [true, false]) for(const [x, y, z, px, i, b] of dessines){
    const c = halo ? (b.moi ? 1 : 0) : i, u0 = (c % ACOL) * AT / (AT * ACOL), v0 = Math.floor(c / ACOL) / ALIG;
    const du = 1 / ACOL, dv = 1 / ALIG, s = halo ? 1.75 : 1, bas = halo ? -.28 * px : 0, w = px * s / 2, h = px * s, a = b.pret ? 1 : .55;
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
function taille(){
  dpr = Math.min(2, window.devicePixelRatio || 1);
  larg = wrap.clientWidth || 1; haut = wrap.clientHeight || 1;
  const w = Math.round(larg * dpr), h = Math.round(haut * dpr);
  if(toileGL.width !== w || toileGL.height !== h){ toileGL.width = w; toileGL.height = h; }
  gl.viewport(0, 0, w, h); DALLES_MAX = larg < 700 ? 7 : 10;
  aDessiner = true; aPeindre = true;
}
function image(t){
  if(!R3.actif){ boucle = 0; return; }
  boucle = requestAnimationFrame(image);
  if(!wrap.clientWidth || !wrap.clientHeight) return;   // carte cachée
  if(wrap.clientWidth !== larg || wrap.clientHeight !== haut){ taille(); lire(); }
  if(anim){
    const k = Math.min(1, (t - anim.t0) / anim.duree), e = k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
    cam.pente = anim.de.pente + (anim.but.pente - anim.de.pente) * e; cam.cap = anim.de.cap + anim.dc * e;
    if(k >= 1){ anim = null; aPeindre = true; }
    limiter(); aDessiner = true; majBoussole();
  }
  gererTuiles(t);
  const sol = altitude(cam.x, cam.z) * HK;
  if(Math.abs(sol - cam.y) > .0005 * cam.d){ cam.y += (sol - cam.y) * .14; aDessiner = true; }
  if(aPeindre && !CV.geste && (!anim || !detailPret)){ aPeindre = false; peindre(t); }
  if(objets.fleches.length && !matchMedia('(prefers-reduced-motion: reduce)').matches && (R3.images & 1)) aDessiner = true;   // patch599 : les impulsions
  if(!aDessiner){ R3.images = (R3.images || 0) + 1; return; }
  aDessiner = false;
  calculerVP();
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.uniformMatrix4fv(U.uVP, false, VP); gl.uniform1f(U.uEx, HK); gl.uniform3fv(U.uCam, base.C); gl.uniform1f(U.uLoin, base.brume);
  gl.uniform4f(U.uRB, 0, 0, 1 / MAP_W, 1 / MAP_H); gl.uniform4f(U.uRD, rectD[0], rectD[1], rectD[2], rectD[3]); gl.uniform1f(U.uOnD, detailPret ? 1 : 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, texD); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, texB);
  R3.triangles = 0;
  // le plan de la mer
  gl.bindBuffer(gl.ARRAY_BUFFER, bufMer.v);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 20, 0); gl.vertexAttribPointer(1, 1, gl.FLOAT, false, 20, 8); gl.vertexAttribPointer(2, 2, gl.FLOAT, false, 20, 12);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, bufMer.i); gl.drawElements(gl.TRIANGLES, bufMer.nb, gl.UNSIGNED_INT, 0);
  // le relief : la dalle fine si elle est prête, sinon la grille d'ensemble (plus ou moins serrée selon la distance)
  const C = base.C, pres = 1300 / KM, r = Math.hypot(TX, TZ) * .75;
  for(const m of morceaux){
    if(!visible(m.cx, m.cz, r)) continue;
    const dm = Math.hypot(m.cx - C[0], m.cz - C[2], C[1]);
    if(dm > base.brume + r) continue;   // perdu dans la brume
    const f = tuiles.get(m.cle);
    if(f && f.pret){ dessinerMorceau(f.vbo, NF); continue; }
    if(dm < pres){
      if(!m.pres) m.pres = creerMorceau(HB, BW, m.tx * NB, m.ty * NB, NB, 1, m.x0, m.z0, TX / NB, TZ / NB, 400);
      dessinerMorceau(m.pres, NB);
    } else dessinerMorceau(m.loin, NC);
  }
  try{ dessinerBatiments(); dessinerFleches(t); } catch(e){ R3.erreurObjets = String(e); }   // patch599
  for(let i = 0; i < 3; i++) gl.enableVertexAttribArray(i);
  if(nbT && detailPret){
    gl.useProgram(prog2);
    gl.uniformMatrix4fv(U2.uVP, false, VP); gl.uniform1f(U2.uEx, HK);
    gl.uniform2f(U2.uPx, ePeint * 2 / larg, ePeint * 2 / haut); gl.uniform3fv(U2.uCam, base.C); gl.uniform1f(U2.uD, cam.d); gl.uniform1f(U2.uLoin, base.brume);
    gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, texI); gl.activeTexture(gl.TEXTURE0);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
    gl.bindBuffer(gl.ARRAY_BUFFER, bufT.v); gl.enableVertexAttribArray(3);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 28, 0); gl.vertexAttribPointer(1, 1, gl.FLOAT, false, 28, 8); gl.vertexAttribPointer(2, 2, gl.FLOAT, false, 28, 12); gl.vertexAttribPointer(3, 2, gl.FLOAT, false, 28, 20);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, bufT.i); gl.drawElements(gl.TRIANGLES, nbT, gl.UNSIGNED_INT, 0);
    gl.disableVertexAttribArray(3); gl.depthMask(true); gl.disable(gl.BLEND);
    gl.useProgram(prog);
  }
  R3.images = (R3.images || 0) + 1;
}

// ---------- gestes (à la place de ceux de la carte à plat, tant que le relief est affiché) ----------
function brancher(){
  const surCarte = (e) => R3.actif && e.target && (e.target.id === 'mapCanvas' || e.target === wrap);
  const pos = (c) => { const r = wrap.getBoundingClientRect(); return [c.clientX - r.left, c.clientY - r.top]; };
  const C = { capture: true, passive: false };
  let prise = null, deux = null, pts = [], souris = null;
  const saisir = (p) => { calculerBase(); const sol = surRelief(p[0], p[1]); return { y: sol ? sol[1] : cam.y, sol: sol || surPlan(p[0], p[1], cam.y) }; };
  const glisser = (p) => {
    if(!prise || !prise.sol) return;
    calculerBase();
    const q = surPlan(p[0], p[1], prise.y);
    if(q){ cam.x += prise.sol[0] - q[0]; cam.z += prise.sol[2] - q[2]; ecrire(); }
  };
  wrap.addEventListener('touchstart', (e) => {
    if(!surCarte(e)) return;
    e.stopPropagation(); anim = null;
    pts = [...e.touches].map(pos);
    if(pts.length === 1){ prise = saisir(pts[0]); deux = null; }
    else if(pts.length === 2){
      const [a, b] = pts;
      deux = { mode: null, a0: a.slice(), b0: b.slice(), d0: Math.hypot(a[0] - b[0], a[1] - b[1]), ang0: Math.atan2(b[1] - a[1], b[0] - a[0]) };
      prise = null;
    }
  }, C);
  wrap.addEventListener('touchmove', (e) => {
    if(!surCarte(e)) return;
    e.stopPropagation(); e.preventDefault();
    const now = [...e.touches].map(pos);
    if(now.length === 1 && prise) glisser(now[0]);
    else if(now.length === 2 && deux && pts.length === 2){
      const [a0, b0] = pts, [a1, b1] = now;
      if(!deux.mode){
        const dya = a1[1] - deux.a0[1], dyb = b1[1] - deux.b0[1], d = Math.hypot(a1[0] - b1[0], a1[1] - b1[1]);
        let da = Math.atan2(b1[1] - a1[1], b1[0] - a1[0]) - deux.ang0; da = Math.atan2(Math.sin(da), Math.cos(da));
        const ecart = Math.abs(d - deux.d0), arc = Math.abs(da) * deux.d0;
        if(dya * dyb > 0 && Math.min(Math.abs(dya), Math.abs(dyb)) > 7 && ecart < 14 && arc < 14) deux.mode = 'pencher';
        else if(Math.max(ecart, arc, Math.abs(dya), Math.abs(dyb), Math.abs(a1[0] - deux.a0[0]), Math.abs(b1[0] - deux.b0[0])) > 12) deux.mode = 'pincer';
      }
      if(deux.mode === 'pencher'){
        cam.pente += ((a0[1] - a1[1]) + (b0[1] - b1[1])) * .2;
        ecrire(); majBoussole();
      } else if(deux.mode === 'pincer'){
        const c0 = [(a0[0] + b0[0]) / 2, (a0[1] + b0[1]) / 2], c1 = [(a1[0] + b1[0]) / 2, (a1[1] + b1[1]) / 2];
        const d0 = Math.hypot(a0[0] - b0[0], a0[1] - b0[1]), d1 = Math.hypot(a1[0] - b1[0], a1[1] - b1[1]);
        let da = Math.atan2(b1[1] - a1[1], b1[0] - a1[0]) - Math.atan2(b0[1] - a0[1], b0[0] - a0[0]); da = Math.atan2(Math.sin(da), Math.cos(da));
        ancrer(c0[0], c0[1], () => { if(d1 > 1) cam.d *= d0 / d1; cam.cap -= da * 180 / Math.PI; }, c1[0], c1[1]);
        majBoussole();
      }
    }
    pts = now;
  }, C);
  const finDoigt = (e) => {
    if(!R3.actif || (!prise && !deux)) return;
    e.stopPropagation();
    pts = [...e.touches].map(pos);
    if(pts.length === 1){ prise = saisir(pts[0]); deux = null; }   // un doigt levé pendant un pincement : on continue à déplacer
    else if(pts.length === 0){ prise = null; deux = null; aPeindre = true; if(typeof majPleinEcran === 'function') majPleinEcran(); }
  };
  wrap.addEventListener('touchend', finDoigt, C); wrap.addEventListener('touchcancel', finDoigt, C);
  // souris : glisser = déplacer ; clic droit ou Maj + glisser = tourner et pencher
  wrap.addEventListener('mousedown', (e) => {
    if(!surCarte(e)) return;
    e.stopPropagation(); anim = null;
    const p = pos(e);
    souris = { tourne: e.button === 2 || e.shiftKey || e.ctrlKey, p };
    if(!souris.tourne) prise = saisir(p);
  }, C);
  window.addEventListener('mousemove', (e) => {
    if(!souris || !R3.actif) return;
    const p = pos(e);
    if(souris.tourne){ cam.cap += (p[0] - souris.p[0]) * .3; cam.pente -= (p[1] - souris.p[1]) * .3; ecrire(); majBoussole(); }
    else glisser(p);
    souris.p = p;
  });
  window.addEventListener('mouseup', () => { if(souris){ souris = null; prise = null; aPeindre = true; } });
  wrap.addEventListener('contextmenu', (e) => { if(surCarte(e)) e.preventDefault(); });
  wrap.addEventListener('wheel', (e) => {
    if(!surCarte(e)) return;
    e.stopPropagation(); e.preventDefault(); anim = null;
    const p = pos(e);
    let dy = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY; dy = borne(dy, -150, 150);
    if(e.shiftKey && !e.ctrlKey){ cam.pente -= dy * .08; ecrire(); majBoussole(); return; }
    ancrer(p[0], p[1], () => { cam.d *= Math.exp(dy * (e.ctrlKey ? .012 : .002)); });
  }, C);
  // pincement et rotation du pavé tactile sur Safari (Mac)
  let g0 = null;
  wrap.addEventListener('gesturestart', (e) => { if(!R3.actif) return; e.stopPropagation(); e.preventDefault(); g0 = { d: cam.d, cap: cam.cap }; }, C);
  wrap.addEventListener('gesturechange', (e) => {
    if(!R3.actif || !g0) return;
    e.stopPropagation(); e.preventDefault();
    if(pts.length) return;   // au doigt, le pincement est déjà géré
    const p = pos(e);
    ancrer(p[0], p[1], () => { cam.d = g0.d / (e.scale || 1); cam.cap = g0.cap + (e.rotation || 0); });
    majBoussole();
  }, C);
  wrap.addEventListener('gestureend', (e) => { if(!R3.actif) return; e.stopPropagation(); e.preventDefault(); g0 = null; }, C);
}
function majBoussole(){
  const b = document.getElementById('mapBoussole');
  if(!b) return;
  const a = b.firstElementChild; if(a) a.style.transform = 'rotate(' + (-cam.cap) + 'deg)';
  b.classList.toggle('droit', Math.abs(cam.cap) < .5 && cam.pente < .5);
}

// ---------- ce que le jeu appelle ----------
// Une indication va être peinte autour de (x, y) : elle reçoit sa case sur la planche, et tout ce qui est peint ensuite
// y tombe, jusqu'à l'indication suivante. px : coordonnées en points de l'image (les couronnes), sinon en unités de carte.
const ETATS = ['globalAlpha', 'lineJoin', 'lineCap', 'font', 'textAlign', 'textBaseline', 'fillStyle', 'strokeStyle', 'lineWidth'];
R3.tampon = function(x, y, rx, ry, px){
  const c = R3.ctxCalque; if(!c || !at) return;
  const k = px ? 1 : at.k;
  const w = Math.ceil(2 * rx * k) + 2, h = Math.ceil(2 * ry * k) + 2;
  if(at.x + w > AW){ at.x = 0; at.y += at.rang; at.rang = 0; }
  const plein = at.y + h > AH || w > AW;
  const etat = ETATS.map(n => c[n]);
  if(at.ouvert) c.restore();
  c.save(); at.ouvert = true;
  c.setTransform(1, 0, 0, 1, 0, 0); c.beginPath();
  if(plein) c.rect(0, 0, 0, 0); else c.rect(at.x, at.y, w, h);
  c.clip();
  // l'endroit de l'image où l'indication aurait été peinte arrive dans sa case
  c.setTransform(k, 0, 0, k, at.x + 1 - (x - rx) * k, at.y + 1 - (y - ry) * k);
  ETATS.forEach((n, i) => { c[n] = etat[i]; });
  if(plein) return;
  const u = px ? 1 / at.k : 1;   // vers les unités de carte
  tampons.push([px ? at.x0 + x / at.k : x, px ? at.z0 + y / at.k : y, rx * u, ry * u, at.x + 1, at.y + 1, w - 2, h - 2]);
  at.x += w; at.rang = Math.max(at.rang, h);
};
// le jeu passe sur le calque des indications : rien n'y est peint hors d'une case
R3.calque = function(ctx){
  const c = R3.ctxCalque; if(!c || !at) return ctx;
  if(!at.ouvert){ c.save(); at.ouvert = true; c.setTransform(1, 0, 0, 1, 0, 0); c.beginPath(); c.rect(0, 0, 0, 0); c.clip(); }
  c.setTransform(ctx.getTransform());
  return c;
};
R3.ecranVersCarte = function(x, y){
  if(!base) calculerBase();
  calculerBase();
  const p = surRelief(x, y) || surPlan(x, y, 0);
  return p ? { x: p[0], y: p[2] } : { x: -1e6, y: -1e6 };
};
// la position à l'écran d'un point de la carte (pour ce que le jeu place par-dessus)
R3.carteVersEcran = function(x, y){
  calculerVP();
  const h = altitude(x, y) * HK, w = VP[3] * x + VP[7] * h + VP[11] * y + VP[15];
  if(w <= 0) return null;
  const nx = (VP[0] * x + VP[4] * h + VP[8] * y + VP[12]) / w, ny = (VP[1] * x + VP[5] * h + VP[9] * y + VP[13]) / w;
  return { x: (nx * .5 + .5) * larg, y: (1 - (ny * .5 + .5)) * haut };
};
R3.demander = function(){
  if(!R3.pret) return;
  if(!ecrit && (mapZoom !== memo[0] || mapPanX !== memo[1] || mapPanY !== memo[2])) lire();
  aDessiner = true;
  if(!CV.geste) aPeindre = true;
};
R3.nord = function(){ allerA(Math.abs(cam.cap) < .5 ? { pente: cam.pente > 5 ? 0 : PENTE_DEPART } : { cap: 0 }, 600); };
R3.etat = function(){ return { tampons: tampons.length, msBase: R3.msBase, msDetail: R3.msDetail, dens: R3.dens, toile: toileD ? [toileD.width, toileD.height] : null, cam: Object.assign({}, cam), larg, haut, tuiles: tuiles.size, morceaux: morceaux.length, triangles: R3.triangles, images: R3.images, rectD, KM, gl2: GL2 }; };
R3.toiles = function(){ return [toileB, toileD]; };
R3.objets = function(){ return { bats: objets.bats.length, fleches: objets.fleches.length, atlas: atlasN, pret: atlasPret }; };   // patch599
R3.batimentsDebout = true;
R3.troupesDebout = true;   // patch602 : les garnisons sont des soldats debout (le bouclier à plat n'est plus peint en relief)   // patch599 : en relief, les bâtiments sont dessinés debout (les pastilles à plat ne sont plus peintes)
R3.regler = function(o){ Object.assign(cam, o); limiter(); ecrire(); aPeindre = true; majBoussole(); };
R3.activer = async function(oui){
  wrap = document.getElementById('mapWrap');
  if(!oui){
    if(!R3.actif) return;
    R3.actif = false; anim = null;
    if(seuilAvant != null){ SEUIL_CONTOURS = seuilAvant; seuilAvant = null; }
    if(toileGL) toileGL.hidden = true;
    wrap.classList.remove('relief-on');
    redimensionnerCanvas(); demanderDessin();
    return;
  }
  if(R3.actif || R3.charge) return;
  R3.charge = true;
  try{
    if(!R3.pret){
      if(!mapBounds) throw new Error('La carte n’est pas encore prête.');
      const v = (typeof VERSION_JEU === 'string' && VERSION_JEU) || '1';
      const [k, b] = await Promise.all([fetch('relief/index.json?v=' + v).then(r => r.json()), fetch('relief/base.json?v=' + v).then(r => r.json())]);
      K = k; K.version = k.version || v; NF = K.nf; NB = K.nb; BW = b.w; BH = b.h;
      HB = decoder(b.b64, BW);
      toileGL = document.createElement('canvas'); toileGL.id = 'mapRelief'; toileGL.setAttribute('aria-hidden', 'true');
      const apres = document.getElementById('mapCanvas');
      apres.parentNode.insertBefore(toileGL, apres.nextSibling);
      initGL(); preparerRelief(); brancher();
      toileGL.addEventListener('webglcontextlost', (e) => { e.preventDefault(); R3.activer(false); R3.pret = false; gl = null; toileGL.remove(); toileGL = null; toileB = null; toileI = null; bufT = null; nbT = 0; tuiles.clear(); detailPret = false; idx = {}; });
      R3.pret = true;
    }
    toileGL.hidden = false; wrap.classList.add('relief-on');
    R3.actif = true;
    // l'image du relief couvre plus de terrain que l'écran : on passe aux contours des communes un peu plus tard
    if(seuilAvant == null){ seuilAvant = SEUIL_CONTOURS; SEUIL_CONTOURS = seuilAvant * 1.3; }
    taille(); lire(); cam.pente = 0; cam.cap = 0; cam.y = altitude(cam.x, cam.z) * HK;
    signBase = ''; aPeindre = true; aDessiner = true;
    allerA({ pente: PENTE_DEPART }, 900);
    majBoussole();
    if(!boucle) boucle = requestAnimationFrame(image);
  } finally { R3.charge = false; }
};
})();
