# patch593 : les récompenses de fin de saison 3 (clôture dimanche 13/12/2026 à 10 h, heure de Paris).
# - l'annonce : un bandeau sous le titre du classement et la fiche « Récompenses de la saison 3 » (modèle : patch419) ;
# - la Collection Lauriers · S3 du podium (skin + dos, or / argent / bronze) : le dos de la saison 2 repris avec
#   trois étoiles, et un skin (la photo gardée, lauriers, trois étoiles, le podium où la marche du joueur s'allume) ;
# - les badges, les titres et la médaille de la saison 3 (attribués à la clôture par recompenses_s3_attribuer, s4-13).
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

SKIN = r"""
// une petite couronne de lauriers (centre C, rayon R, n nœuds) posée sur col
vec3 couronne(vec3 col,vec2 q,vec2 C,float R,float lev,vec3 L,float t){
  float sx=q.x<C.x?-1.:1.; vec2 qq=vec2(C.x+abs(q.x-C.x),q.y); vec2 d=qq-C;
  float ph=atan(d.x,d.y);
  const float P0=.34, DP=.36; const int N=7;
  float vu=lev*float(N)+.3;
  float tige=abs(length(d)-R); float onT=step(P0-.22,ph)*step(ph,P0+DP*min(float(N-1),vu)+.05);
  float wT=R*.03*(1.-.45*clamp((ph-P0)/(DP*float(N)),0.,1.))+.25;
  float cT=(1.-smoothstep(wT-upx(),wT+upx(),tige))*onT;
  vec2 rq=normalize(d); float sd=clamp((length(d)-R)/wT,-1.,1.);
  col=mix(col,metal(normalize(vec3(rq.x*sx*sd*.8,-rq.y*sd*.8,1.)),L,t)*.85,cT);
  float k0=floor((ph-P0)/DP);
  for(int j=-1;j<=2;j++){ float k=k0+float(j); if(k<0.||k>float(N-1)||k>vu) continue;
    float a=P0+k*DP; vec2 P=C+R*vec2(sin(a),cos(a)); vec2 T=vec2(cos(a),-sin(a)), O=vec2(sin(a),cos(a));
    float Lf=R*mix(.36,.2,k/float(N-1))*clamp(vu-k,0.,1.);
    for(int s=0;s<2;s++){ float be=s==0?.62:-.58; vec2 ax=normalize(T*cos(be)+O*sin(be)); vec2 bx=vec2(-ax.y,ax.x);
      vec2 p=vec2(dot(qq-P,ax),dot(qq-P,bx)); vec2 g; float df=feuille(p,Lf*(s==0?1.:.86),Lf*.3,g);
      if(df<1.){ vec2 gq=g.x*ax+g.y*bx; gq.x*=sx;
        vec3 Nl=normalize(vec3(-gq.x*.55,gq.y*.55,1.));
        vec3 mc=metal(Nl,L,t)*(1.-.32*smoothstep(-1.4,0.,df));
        col=mix(col,mc,1.-smoothstep(-upx(),upx(),df)); } } }
  return col; }
// deux branches de laurier qui montent le long de la photo, depuis ses coins du bas, et se penchent l'une vers l'autre
float brX(float y){ float u=clamp((177.-y)/98.,0.,1.2); return 81.2-8.5*u*u; }
vec3 branches(vec3 col,vec2 q,float lev,vec3 L,float t){
  const float Y0=177., PAS=14.; const int N=7;
  float sx=q.x<94.?-1.:1.; vec2 qq=vec2(abs(q.x-94.),q.y);
  float vu=lev*float(N)+.3;
  float yTop=Y0-PAS*min(float(N-1),vu)-4.;
  float xT=brX(q.y);
  float wT=1.35*(1.-.5*clamp((Y0-q.y)/(PAS*float(N)),0.,1.));
  float dT=abs(qq.x-xT);
  float cT=(1.-smoothstep(wT-upx(),wT+upx(),dT))*step(yTop,q.y)*step(q.y,Y0+3.);
  col=mix(col,metal(normalize(vec3(sx*clamp((qq.x-xT)/wT,-1.,1.)*.8,0.,1.)),L,t)*.85,cT);
  float k0=floor((Y0-q.y)/PAS);
  for(int j=-1;j<=2;j++){ float k=k0+float(j); if(k<0.||k>float(N-1)||k>vu) continue;
    float yk=Y0-k*PAS; vec2 P=vec2(brX(yk),yk);
    float th=atan(17.*(Y0-yk)/98.,98.);
    vec2 T=vec2(-sin(th),-cos(th)), O=vec2(cos(th),-sin(th));
    float Lf=mix(16.,9.,k/float(N-1))*clamp(vu-k,0.,1.);
    for(int s2=0;s2<2;s2++){ float be=s2==0?.58:-.64; vec2 ax=normalize(T*cos(be)+O*sin(be)); vec2 bx=vec2(-ax.y,ax.x);
      vec2 p=vec2(dot(qq-P,ax),dot(qq-P,bx)); vec2 g; float df=feuille(p,Lf*(s2==0?.88:1.),Lf*.3,g);
      if(df<1.6){ vec2 gq=g.x*ax+g.y*bx; gq.x*=sx;
        vec3 Nl=normalize(vec3(-gq.x*.55,gq.y*.55,1.));
        vec3 mc=metal(Nl,L,t)*(1.-.32*smoothstep(-1.4,0.,df));
        col=mix(col,vec3(.02,.03,.08),(1.-smoothstep(.2,1.5,df))*.45);
        col=mix(col,mc,1.-smoothstep(-upx(),upx(),df)); } } }
  return col; }
vec3 face(vec2 q,vec2 uv,float t){
  float b=3.; vec4 R=photoRect(b); float ii=interior(q,b);
  vec3 L=lumiere(t);
  float lev=u_rev<2.6?smoothstep(.1,2.3,u_rev):1.;
  // le cadre : le métal de la place
  float an=atan(q.y-H*.5,q.x-W*.5);
  vec3 frame=metal(normalize(vec3(cos(an*2.+1.)*.55,sin(an*2.+1.)*.55,1.)),L,t)*(.9+.25*glint(uv,u_tilt,9.));
  vec2 rc=(R.xy+R.zw)*.5, rh=(R.zw-R.xy)*.5; float dR=sdBox(q-rc,rh,3.);
  float ip=1.-smoothstep(-upx(),upx(),dR);
  // la photo reste la photo : un rien de métal dans les ombres, les bords qui s'assombrissent
  vec2 s=photoUV(q,R); vec3 p=photo(s); float Lp=lum(p);
  vec3 ph=p*mix(vec3(1.),M2,.13)+M1*.05*(1.-Lp);
  ph*=1.-.34*smoothstep(.55,1.25,length((q-rc)/rh));
  // un reflet de métal la traverse de temps en temps
  float pz=fract(t/7.5)*2.8; float xs=mix(-60.,W+60.,pz)+(q.y-80.)*.35;
  ph+=M2*exp(-pow((q.x-xs)/15.,2.))*step(pz,1.)*.2*lev;
  ph+=M3*exp(-pow((q.x-xs-13.)/.9,2.))*step(pz,1.)*.3*lev;
  // le bas : la nuit, les courbes de niveau en métal
  vec3 inner=nuitFond(vec2(uv.x,.2+uv.y*.6))*(.9+.2*fbm(q*.05));
  float rg=lineU(ringDist(ringsF(q,0.,0.)),.33);
  inner+=M1*rg*.1+M2*rg*glint(uv,u_tilt,9.)*.3;
  float ry=q.y-R.w; inner+=M1*exp(-max(ry,0.)/16.)*.1;
  vec3 col=mix(inner,ph,ip);
  // le double filet autour de la photo
  float f1=lineU(abs(dR-.2),.6), f2=lineU(abs(dR+3.1),.24);
  col=mix(col,metal(normalize(vec3(cos(an)*.4,sin(an)*.4,1.)),L,t),f1);
  col=mix(col,M2*.9,f2*.55);
  // les lauriers montent le long de la photo
  col=branches(col,q,lev,L,t);
  // l'emblème, en bas à droite : la couronne, et le podium où ta marche est allumée
  vec2 C=vec2(150.,236.);
  col+=M1*exp(-dot(q-C,q-C)/(30.*30.))*.07;
  col=couronne(col,q,C,23.,lev,L,t);
  vec2 nb=q-vec2(C.x,C.y+23.6); float noeud=length(nb*vec2(.8,1.25))-1.9;
  col=mix(col,metal(normalize(vec3(nb.x*.3,-nb.y*.3,1.)),L,t),1.-smoothstep(-upx(),upx(),noeud));
  vec2 pb=q-vec2(C.x,C.y+9.);
  for(int m=0;m<3;m++){ float fm=float(m); float x0=(fm-1.)*9.2; float hh=m==0?7.:m==1?11.:4.6; float pl=m==0?2.:m==1?1.:3.;
    float db=sdBox(pb-vec2(x0,-hh*.5),vec2(4.1,hh*.5),.6);
    if(abs(pl-PLACE)<.1){ col+=M2*exp(-max(db,0.)*.45)*.22;
      col=mix(col,metal(normalize(vec3(0.,.15,1.)),L,t)*1.1,1.-smoothstep(-upx(),upx(),db)); }
    else{ col=mix(col,M1*.16,1.-smoothstep(-upx(),upx(),db));
      col=mix(col,M1*.75,1.-smoothstep(.3-upx(),.3+upx(),abs(db+.3))); } }
  // trois étoiles sur le haut du cadre
  float pop=u_rev<2.9?smoothstep(1.5,2.6,u_rev):1.;
  for(int e=0;e<3;e++){ float fe=float(e)-1.; vec2 ep=q-vec2(94.+fe*20.,e==1?9.4:11.); float re=(e==1?9.8:5.8)*pop;
    float de=etoile5(ep,re,.46);
    col+=M2*exp(-max(de,0.)*.35)*.12*pop;
    col=mix(col,vec3(.03,.05,.12),(1.-smoothstep(1.1-upx(),1.1+upx(),de))*.85*pop);
    col=mix(col,metal(normalize(vec3(ep.x*.13,-ep.y*.13,1.)),L,t)*1.08,(1.-smoothstep(-upx(),upx(),de))*pop); }
  // des paillettes qui tombent
  col+=(ember(q,t,16.,-7.,.45,.42,2.,M2*.75)+ember(q,t*1.2,27.,-11.,.8,.36,7.,M3*.6))*(1.-.6*ip);
  col=mix(frame,col,ii);
  return col; }"""
ETOILES = r"""
  for(int e=0;e<2;e++){ vec2 e2=q-vec2(e==0?74.5:113.5,64.); float d2=etoile5(e2,5.4,.46);
    col+=M2*exp(-max(d2,0.)*.4)*.06;
    col=mix(col,metal(normalize(vec3(e2.x*.17,-e2.y*.17,1.)),L,t),1.-smoothstep(-upx(),upx(),d2)); }"""
CSS = r"""/* Collection Lauriers · S3 : le skin (textes) et le dos (liseré, chiffre) du podium de la saison 3 */
.mini[class*="skin-podium-s3-"] .mini-nom{ text-shadow: 0 1px 1px rgba(3,6,16,.95), 0 0 5px rgba(3,6,16,.85), 0 0 11px rgba(3,6,16,.6); }
.mini[class*="skin-podium-s3-"] .mini-num{ text-shadow: 0 1px 2px rgba(3,6,16,.9); }
html.topo:not(.sans-cartes) .mini[class*="skin-podium-s3-"] .mini-num{ position: absolute; left: 6px; bottom: calc(36% - 9px); margin: 0; z-index: 3; }
.mini[class*="skin-podium-s3-"] .mini-art::after{ display: none; }
.mini.skin-podium-s3-or{ --sk-acc: #F2C35A; }
.mini.skin-podium-s3-or .mini-nom{ color: #FFF6D8; } .mini.skin-podium-s3-or .mini-num{ color: #E9D9A8; } .mini.skin-podium-s3-or .mini-rarete{ color: #F7CD66 !important; } .mini.skin-podium-s3-or .mini-dept{ color: rgba(255,246,216,.4); }
.mini.skin-podium-s3-argent{ --sk-acc: #DCE4EE; }
.mini.skin-podium-s3-argent .mini-nom{ color: #FFFFFF; } .mini.skin-podium-s3-argent .mini-num{ color: #C9D3DF; } .mini.skin-podium-s3-argent .mini-rarete{ color: #E6EDF5 !important; } .mini.skin-podium-s3-argent .mini-dept{ color: rgba(255,255,255,.4); }
.mini.skin-podium-s3-bronze{ --sk-acc: #E39A5E; }
.mini.skin-podium-s3-bronze .mini-nom{ color: #FFEBD6; } .mini.skin-podium-s3-bronze .mini-num{ color: #E0BFA2; } .mini.skin-podium-s3-bronze .mini-rarete{ color: #F0A870 !important; } .mini.skin-podium-s3-bronze .mini-dept{ color: rgba(255,235,214,.4); }
.sk-p-podium-s3-or{ background: linear-gradient(135deg, #7A5510, #F7CD66 55%, #FFF6D2); }
.sk-p-podium-s3-argent{ background: linear-gradient(135deg, #59626F, #D5DEE8 55%, #FFFFFF); }
.sk-p-podium-s3-bronze{ background: linear-gradient(135deg, #6A3312, #E59C60 55%, #FFE3C6); }
/* ---------- patch593 : les dos du podium de la saison 3 (lauriers ; or, argent, bronze) ---------- */
/* sans WebGL : le fond nuit, le liseré et le chiffre restent */
body[data-dos^="podium-s3-"], .bq-dos-apercu[data-dos^="podium-s3-"]{
  --dos-fond: radial-gradient(circle at 50% 45%, #15244A 0%, #0A1428 60%, #040814 100%);
  --dos-anneau: rgba(4,8,20,.92); --dos-embleme: #070D1C;
}
body[data-dos="podium-s3-or"], .bq-dos-apercu[data-dos="podium-s3-or"]{
  --dos-or: #F2C35A; --dos-liseret: rgba(242,195,90,.78); --dos-halo: rgba(255,200,90,.45); --pd-num: "1";
  --pd-chiffre: linear-gradient(180deg, #FFF6D2 0%, #F7CD66 46%, #B57C1C 100%);
}
body[data-dos="podium-s3-argent"], .bq-dos-apercu[data-dos="podium-s3-argent"]{
  --dos-or: #DCE4EE; --dos-liseret: rgba(220,228,238,.75); --dos-halo: rgba(205,222,255,.35); --pd-num: "2";
  --pd-chiffre: linear-gradient(180deg, #FFFFFF 0%, #D5DEE8 48%, #7D8998 100%);
}
body[data-dos="podium-s3-bronze"], .bq-dos-apercu[data-dos="podium-s3-bronze"]{
  --dos-or: #E39A5E; --dos-liseret: rgba(227,154,94,.75); --dos-halo: rgba(240,150,90,.38); --pd-num: "3";
  --pd-chiffre: linear-gradient(180deg, #FFE3C6 0%, #E59C60 48%, #8A4A1D 100%);
}
body[data-dos^="podium-s3-"] .face-back:not(.bq-dos-apercu .face-back) .dos-embleme,
.bq-dos-apercu[data-dos^="podium-s3-"] .face-back .dos-embleme{
  background: radial-gradient(circle at 50% 30%, #1A2C56 0%, #0A1430 55%, #050A1A 100%);
  box-shadow: 0 0 0 2px var(--dos-or), 0 0 0 6px var(--dos-anneau), 0 0 0 7.5px var(--dos-liseret), 0 0 24px var(--dos-halo);
}
body[data-dos^="podium-s3-"] .face-back:not(.bq-dos-apercu .face-back) .dos-embleme svg,
.bq-dos-apercu[data-dos^="podium-s3-"] .face-back .dos-embleme svg{ display: none; }
body[data-dos^="podium-s3-"] .face-back:not(.bq-dos-apercu .face-back) .dos-embleme::after,
.bq-dos-apercu[data-dos^="podium-s3-"] .face-back .dos-embleme::after{
  content: var(--pd-num); position: relative; font-family: var(--titre); font-weight: 900; font-size: 48px; line-height: 1; margin-top: -10px;
  background: var(--pd-chiffre); -webkit-background-clip: text; background-clip: text; color: transparent;
  filter: drop-shadow(0 1.5px 0 rgba(0,0,0,.55));
}
body[data-dos^="podium-s3-"] .face-back:not(.bq-dos-apercu .face-back) .dos-embleme::before,
.bq-dos-apercu[data-dos^="podium-s3-"] .face-back .dos-embleme::before{
  content: "SAISON 3"; position: absolute; left: 0; right: 0; bottom: 11px; text-align: center;
  font-family: var(--texte); font-weight: 700; font-size: 6.4px; letter-spacing: .22em; color: var(--dos-or); opacity: .92;
}
"""

# ---------- 1. les dessins ----------
rep('app.js', "(() => {\n  const METAUX = {   // [place, M0 sombre, M1 moyen, M2 clair, M3 reflet]",
    "const LAUR_S3 = {};   // patch593 : par métal, les couleurs et les outils des lauriers, pour le skin du podium de la saison 3\n(() => {\n  const METAUX = {   // [place, M0 sombre, M1 moyen, M2 clair, M3 reflet]")
rep('app.js', "const float PLACE=${place}.;` + LAURIERS;\n})();",
    "const float PLACE=${place}.;` + LAURIERS;\n"
    "  // patch593 : la Collection Lauriers · S3. Le dos : deux petites étoiles de plus, et les courbes de niveau prennent la lumière\n"
    "  const L3 = LAURIERS.replace(\"col+=M1*lineU(ringDist(f),.35)*.10;\", \"col+=M1*lineU(ringDist(f),.35)*.10; col+=M2*lineU(ringDist(f),.3)*glint(uv,u_tilt,9.)*.32;\")\n"
    "    .replace(\"col=mix(col,metal(Ne,L,t)*1.08,1.-smoothstep(-upx(),upx(),de));\", \"col=mix(col,metal(Ne,L,t)*1.08,1.-smoothstep(-upx(),upx(),de));\" + `" + ETOILES + "`);\n"
    "  for(const [m, [place, M0, M1, M2, M3]] of Object.entries(METAUX)){\n"
    "    const tete = `\nconst vec3 M0=vec3(${M0}), M1=vec3(${M1}), M2=vec3(${M2}), M3=vec3(${M3});\nconst float PLACE=${place}.;`;\n"
    "    DOS_GLSL['podium-s3-' + m] = tete + L3;\n"
    "    LAUR_S3[m] = tete + LAURIERS.slice(0, LAURIERS.indexOf('vec3 dos('));\n"
    "  }\n})();")
rep('app.js', "const skinV2Casse = new Set();\n",
    "// patch593 : le skin de la Collection Lauriers · S3 (podium de la saison 3), un par métal\n"
    "for(const m of Object.keys(LAUR_S3)) SKIN_GLSL_V2['podium-s3-' + m] = LAUR_S3[m] + `" + SKIN + "`;\nconst skinV2Casse = new Set();\n")
rep('app.js', "kintsugi: 'Kintsugi', cimes: 'Cimes' };   // patch454, patch592",
    "kintsugi: 'Kintsugi', cimes: 'Cimes',\n  'podium-s3-or': 'Lauriers d’or · S3', 'podium-s3-argent': 'Lauriers d’argent · S3', 'podium-s3-bronze': 'Lauriers de bronze · S3' };   // patch454, patch592, patch593")

# ---------- 2. les badges, les titres, la médaille ----------
rep('app.js', "// la définition d'un badge, selon sa saison (les ids de la S1 et de la S2 se recoupent)\nfunction badgeDef(b){\n",
r"""// patch593 : la saison 3. Les combats ont laissé la place aux sièges : le Rempart compte les sièges repoussés, le Gardien
// l'énergie mise en défense, et le Mécène (dons au coffre du clan) remplace le Rebelle (plus de rébellions).
const BADGES_S3 = {
  ...BADGES_S2,
  'podium-1':  { ico: '🥇', nom: 'Champion de la saison 3', texte: '1er du classement du Front', u: 'points', cls: 'or', ordre: 1 },
  'podium-2':  { ico: '🥈', nom: 'Vice-champion de la saison 3', texte: '2e du classement du Front', u: 'points', cls: 'argent', ordre: 1 },
  'podium-3':  { ico: '🥉', nom: '3e de la saison 3', texte: '3e du classement du Front', u: 'points', cls: 'bronze', ordre: 1 },
  'top10':     { ico: '🏅', nom: 'Top 10 de la saison 3', texte: 'Dans les 10 premiers du Front', u: 'points', cls: 'top', ordre: 2 },
  'clan-champion': { ico: '🏆', nom: 'Clan champion', texte: 'Membre du 1er clan à la fin de la saison', u: 'points du clan', cls: 'clan', ordre: 3 },
  rempart:     { ico: '🛡️', nom: 'Le Rempart', texte: 'Le plus de sièges repoussés', u: 'sièges repoussés', ordre: 4 },
  gardien:     { ico: '🏰', nom: 'Le Gardien', texte: 'Le plus d’énergie mise à défendre ses communes', u: 'énergie', ordre: 4 },
  mecene:      { ico: '🤲', nom: 'Le Mécène', texte: 'Le plus de lingots donnés au coffre de son clan', u: 'lingots', ordre: 4 },
  diplomate:   { ico: '🤝', nom: 'Le Diplomate', texte: 'Le plus d’échanges conclus', u: 'échanges', ordre: 4 },
  cible:       { ico: '🎯', nom: 'La Cible', texte: 'Le plus assiégé', u: 'sièges subis', ordre: 4 },
  assiegeant:  { ico: '🚩', nom: 'Assiégeant de la saison 3', texte: 'A tenu une commune du Front pendant la saison 3', cls: 'pionnier', ordre: 7 },
};
delete BADGES_S3.rebelle; delete BADGES_S3.pionnier;
// « de la Charente », « du canton de Vaud », « de la province de Liège », « du Brabant flamand », « d’Andorre »
function seigneurDe(d){
  const voy = (n) => /^[AEIOUÉÈÁÍÓÚÎ]/i.test(n || '') ? 'd’' : 'de ';
  if(estCanton(d)) return 'du canton ' + cantonDe(d);
  if(estProvinceBe(d)){ const n = PROVINCE_DANS[d] || d; return n.startsWith('le ') ? 'du ' + n.slice(3) : 'de ' + n; }
  if(estCantonLu(d)) return 'du canton ' + voy(CANTONS_LU[d]) + (CANTONS_LU[d] || d);
  if(d === 'AND') return 'd’Andorre';
  if(d === 'MCO') return 'de Monaco';
  if(estProvinceEs(d)) return 'de la province ' + voy(DEPT_NAMES[d]) + (DEPT_NAMES[d] || d);
  return DEP_DE(d);
}
const ARTICLE_REGION_S3 = { 'Suisse': 'de Suisse', 'Belgique': 'de Belgique', 'Luxembourg': 'du Luxembourg', 'Andorre': 'd’Andorre', 'Monaco': 'de Monaco',
  'Andalousie': 'd’Andalousie', 'Aragon': 'd’Aragon', 'Asturies': 'des Asturies', 'Canaries': 'des Canaries', 'Cantabrie': 'de Cantabrie',
  'Castille-et-León': 'de Castille-et-León', 'Castille-La Manche': 'de Castille-La Manche', 'Catalogne': 'de Catalogne', 'Ceuta': 'de Ceuta',
  'Communauté de Madrid': 'de la Communauté de Madrid', 'Communauté valencienne': 'de la Communauté valencienne', 'Estrémadure': 'd’Estrémadure',
  'Galice': 'de Galice', 'Îles Baléares': 'des Îles Baléares', 'La Rioja': 'de La Rioja', 'Melilla': 'de Melilla', 'Navarre': 'de Navarre',
  'Pays basque': 'du Pays basque', 'Région de Murcie': 'de la Région de Murcie' };
const slugRegion = (r) => r.toLowerCase().replace(/[ ']/g, '-').normalize('NFD').replace(/\p{M}/gu, '');
function maitreDe(slug){
  const r = regionDeSlug(slug);
  if(r) return articleRegion(r);
  const e = Object.keys(ARTICLE_REGION_S3).find(x => slugRegion(x) === slug);
  return e ? ARTICLE_REGION_S3[e] : null;
}
// la définition d'un badge, selon sa saison (les ids de la S1 et de la S2 se recoupent)
function badgeDef(b){
  if(b.saison === 'saison-3'){   // patch593
    if(BADGES_S3[b.badge]) return BADGES_S3[b.badge];
    if(/^seigneur-/.test(b.badge)){ const d = b.badge.slice(9); return { ico: '👑', nom: 'Seigneur ' + seigneurDe(d), texte: 'Territoire tenu à 50 % ou plus à la fin de la saison', u: '% du territoire', cls: 'terre', ordre: 5, dep: d }; }
    if(/^maitre-/.test(b.badge)){ const a = maitreDe(b.badge.slice(7)); return a ? { ico: '⚜️', nom: 'Maître ' + a, texte: 'Bonus de région à la fin de la saison', u: 'territoires', cls: 'terre', ordre: 6 } : null; }
    return null;
  }
""")
rep('app.js', "  const fixes = { 'champion-s2': 'Champion de la saison 2', 'vice-champion-s2': 'Vice-champion de la saison 2', 'troisieme-s2': '3e de la saison 2', 'top10-s2': 'Top 10 de la saison 2' };\n  if(fixes[t]) return fixes[t];\n",
    "  const fixes = { 'champion-s2': 'Champion de la saison 2', 'vice-champion-s2': 'Vice-champion de la saison 2', 'troisieme-s2': '3e de la saison 2', 'top10-s2': 'Top 10 de la saison 2',\n"
    "    'champion-s3': 'Champion de la saison 3', 'vice-champion-s3': 'Vice-champion de la saison 3', 'troisieme-s3': '3e de la saison 3', 'top10-s3': 'Top 10 de la saison 3' };   // patch593\n"
    "  if(fixes[t]) return fixes[t];\n"
    "  let m3 = /^seigneur-s3-(.+)$/.exec(t || '');   // patch593 : la saison 3 (cantons, provinces, pays voisins)\n"
    "  if(m3 && DEPT_NAMES[m3[1]]) return 'Seigneur ' + seigneurDe(m3[1]);\n"
    "  m3 = /^maitre-s3-(.+)$/.exec(t || '');\n"
    "  if(m3){ const a = maitreDe(m3[1]); if(a) return 'Maître ' + a; }\n")
rep('app.js', "  const b = (p.badges || []).find(x => x.saison === 'saison-2' && /^podium-[123]$/.test(x.badge));\n  if(!b) return '';\n  const d = BADGES_S2[b.badge];",
    "  const pod = (s) => (p.badges || []).find(x => x.saison === s && /^podium-[123]$/.test(x.badge));\n  const b = pod('saison-3') || pod('saison-2');   // patch593 : le podium le plus récent\n  if(!b) return '';\n  const d = (b.saison === 'saison-3' ? BADGES_S3 : BADGES_S2)[b.badge];")
rep('app.js', "const avecTitres = saisons.length > 1 || saisons[0] === 'saison-2';", "const avecTitres = saisons.length > 1 || saisons[0] === 'saison-2' || saisons[0] === 'saison-3';   // patch593")
rep('app.js', "nom: `Seigneur de ${seig.length} départements`, texte: 'Départements tenus à 50 % ou plus à la fin de la saison'",
    "nom: `Seigneur de ${seig.length} ${s === 'saison-3' ? 'territoires' : 'départements'}`, texte: 'Départements tenus à 50 % ou plus à la fin de la saison'")
rep('app.js', "/-s2(-|$)/.test(t) ? 'Récompense de la saison 2' : '']));   // patch443",
    "/-s2(-|$)/.test(t) ? 'Récompense de la saison 2' : /-s3(-|$)/.test(t) ? 'Récompense de la saison 3' : '']));   // patch443, patch593")
# le message, une fois, au joueur qui reçoit la collection du podium
rep('app.js', "  try{ const { data, error } = await sb.rpc('garde_robe_skins'); mesSkins = error ? [] : (data || []); }catch(e){ mesSkins = []; }\n  return mesSkins;",
    "  try{ const { data, error } = await sb.rpc('garde_robe_skins'); mesSkins = error ? [] : (data || []); }catch(e){ mesSkins = []; }\n"
    "  try{   // patch593 : la Collection Lauriers · S3 vient d'arriver\n"
    "    const pod = mesSkins.find(x => /^skin-podium-s3-/.test(x.id));\n"
    "    if(pod && localStorage.getItem('tf-podium-s3-vu') !== '1'){\n"
    "      localStorage.setItem('tf-podium-s3-vu', '1');\n"
    "      notifier({ type: 'succes', titre: 'Bravo pour ton podium de la saison 3 !', texte: 'Ta Collection Lauriers (le skin et son dos) t’attend dans Profil › Personnaliser.' });\n"
    "    }\n"
    "  }catch(e){}\n"
    "  return mesSkins;")

# ---------- 3. l'annonce ----------
rep('app.js', "  if(typeof rs2Bandeau === 'function') rs2Bandeau();   // patch419\n",
    "  if(typeof rs2Bandeau === 'function') rs2Bandeau();   // patch419\n  if(typeof rs3Bandeau === 'function') rs3Bandeau();   // patch593\n")
rep('app.js', "\n// ---------- patch422 (12/11/2026) : le clan sur le profil, la fiche d'un clan, les pseudos du tchat (idée d'Oshannir) ----------",
r"""
// ---------- patch593 : les récompenses de fin de saison 3 (annonce) ----------
// Même principe que patch419 : un bandeau sous le titre du classement jusqu'à la clôture (dimanche 13/12, 10 h à Paris)
// et la fiche qui détaille les récompenses. L'attribution se fait à la clôture (recompenses_s3_attribuer, s4-13).
const RS3_FIN = Date.UTC(2026, 11, 13, 9, 0);
const RS3_DIST = [
  ['🗺️', 'Le Conquérant', 'le plus de conquêtes'],
  ['🛡️', 'Le Rempart', 'le plus de sièges repoussés'],
  ['🏰', 'Le Gardien', 'le plus d’énergie mise à défendre ses communes'],
  ['🧱', 'Le Bâtisseur', 'le plus de bâtiments terminés'],
  ['💣', 'L’Artificier', 'le plus de bombes lancées'],
  ['🤲', 'Le Mécène', 'le plus de lingots donnés au coffre de son clan'],
  ['🤝', 'Le Diplomate', 'le plus d’échanges conclus'],
  ['🎯', 'La Cible', 'le plus assiégé'],
  ['🃏', 'Le Collectionneur', 'la plus grande collection Terra'],
  ['📍', 'Le Géographe', 'le plus de Communes du jour trouvées'],
  ['📡', 'Le Navigateur', 'le meilleur classement au Radar'],
  ['⚡', 'L’Éclair', 'le meilleur classement à Rafale'],
  ['🔮', 'Le Flair', 'le meilleur classement à Plus ou moins'],
];
function rs3Actif(){ return typeof SAISON2 !== 'undefined' && SAISON2 && Date.now() < RS3_FIN; }
function rs3Bandeau(){
  const cl = document.getElementById('classement');
  if(!cl) return;
  let b = document.getElementById('rs3Bandeau');
  if(!rs3Actif()){ if(b) b.remove(); return; }
  if(!b){
    b = document.createElement('button');
    b.type = 'button'; b.id = 'rs3Bandeau'; b.className = 'rs2-bandeau';
    b.setAttribute('data-rs3', '');
    const tete = cl.querySelector('.cl-tete');
    (tete || cl.firstChild).after(b);
  }
  const j = Math.ceil((RS3_FIN - Date.now()) / 86400000);
  b.innerHTML = `<span class="rs2-ico">🏆</span><span class="rs2-txt"><b>Fin de la saison 3</b> dimanche 13/12 à 10 h${j <= 7 ? ` · J−${j}` : ''}</span><span class="rs2-voir">Les récompenses ›</span>`;
}
function rs3Html(){
  const moi = (typeof classementDonnees !== 'undefined' && classementMode === 'general') ? classementDonnees.find(l => l.est_moi) : null;
  const rang = moi && moi.rang ? `<p class="rs2-moi">Aujourd’hui, tu es <b>${moi.rang}${moi.rang === 1 ? 'er' : 'e'}</b> du Front.</p>` : '';
  const dist = RS3_DIST.map(([i, n, t]) => `<div class="rs2-d"><span>${i}</span><b>${n}</b><small>${t}</small></div>`).join('');
  const coll = [['or', '1er'], ['argent', '2e'], ['bronze', '3e']].map(([m, p]) =>
    `<div class="rs3-c">${skinVignetteHtml('podium-s3-' + m)}${dosApercuHtml('dos-podium-s3-' + m)}<small>${p}</small></div>`).join('');
  return `
    <div class="fenetre profil rs2" role="dialog" aria-modal="true" aria-labelledby="rs3Titre" style="--joueur:#F0B429">
      <div class="pr-tete">
        <button class="pr-fermer" data-rs3-fermer aria-label="Fermer">✕</button>
        <div class="rs2-coupe">🏆</div>
        <h2 id="rs3Titre">Récompenses de la saison 3</h2>
        <p class="pr-sous">Le classement du Front est figé <b>dimanche 13 décembre à 10 h</b> (heure de Paris).</p>
        ${rang}
      </div>
      <div class="pr-corps">
        <h3>Le podium et le top 10</h3>
        <div class="rs2-podium">
          <div class="rs2-m or"><span>🥇</span><b>Champion de la saison 3</b><small>titre, médaille d’or, Collection Lauriers d’or</small></div>
          <div class="rs2-m argent"><span>🥈</span><b>Vice-champion de la saison 3</b><small>titre, médaille d’argent, Collection Lauriers d’argent</small></div>
          <div class="rs2-m bronze"><span>🥉</span><b>3e de la saison 3</b><small>titre, médaille de bronze, Collection Lauriers de bronze</small></div>
          <div class="rs2-m"><span>🎖️</span><b>Top 10 de la saison 3</b><small>du 4e au 10e : le titre</small></div>
        </div>
        <div class="rs3-coll">${coll}</div>
        <p class="rs2-note">La Collection Lauriers · S3 : un skin de carte et son dos, en or, en argent ou en bronze selon la place. Un seul exemplaire de chaque, jamais en vente.</p>

        <h3>Les clans</h3>
        <p class="rs2-p">Les trois premiers clans du classement à la clôture gardent leurs <b>lauriers</b> (or, argent, bronze) autour de leur blason. Chaque membre du 1er reçoit le badge <b>Clan champion</b>, s’il est dans le clan depuis au moins 7 jours.</p>

        <h3>Les distinctions</h3>
        <p class="rs2-p">Une par joueur : si tu en gagnes deux, tu gardes la plus nette et l’autre passe au suivant.</p>
        <div class="rs2-dist">${dist}</div>

        <h3>Seigneurs de territoire</h3>
        <p class="rs2-p">Un titre pour chaque département, canton ou province que tu tiens à <b>50 % ou plus</b> à la clôture (<b>Seigneur de la Charente</b>, <b>Seigneur du canton de Vaud</b>), et pour chaque région où tu as le bonus de région (<b>Maître de Bretagne</b>). Tu choisis ton titre dans ton profil.</p>

        <h3>Pour tous</h3>
        <p class="rs2-p">Tous ceux qui ont tenu une commune du Front cette saison reçoivent le badge <b>Assiégeant de la saison 3</b> et <b>1 paquet Terra</b> offert à la clôture.</p>
        <p class="rs2-note">Les récompenses sont du prestige : aucune ne donne d’avantage au Front.</p>
      </div>
    </div>`;
}
let rs3Fermer = null;
document.addEventListener('click', (e) => {
  if(e.target.closest('[data-rs3-fermer]')){ if(rs3Fermer) rs3Fermer(null); return; }
  if(!e.target.closest('[data-rs3]')) return;
  rs3Fermer = ouvrirFenetre(rs3Html(), () => { rs3Fermer = null; });
});

// ---------- patch422 (12/11/2026) : le clan sur le profil, la fiche d'un clan, les pseudos du tchat (idée d'Oshannir) ----------""")

# ---------- 4. les couleurs ----------
p = os.path.join(R, 'style.css'); t = open(p, encoding='utf-8').read()
if 'skin-podium-s3-or' in t: print('style.css : déjà fait')
else:
    open(p, 'w', encoding='utf-8').write(t.rstrip('\n') + "\n\n/* ---------- patch593 : les récompenses de fin de saison 3, la Collection Lauriers · S3 ---------- */\n" + CSS.split('*/\n', 1)[1]
        + "/* la fiche des récompenses : les trois collections (le skin, son dos) */\n"
          ".rs3-coll{ display: grid; grid-template-columns: repeat(3, auto); justify-content: center; gap: 12px; margin: 14px 0 10px; }\n"
          ".rs3-c{ display: grid; justify-items: center; gap: 6px; }\n"
          ".rs3-c .bq-dos-apercu, .rs3-c .sk-vig{ margin: 0; }\n"
          ".rs3-c small{ font-size: .74rem; font-weight: 700; color: var(--brume); }\n"); print('style.css : ok')
