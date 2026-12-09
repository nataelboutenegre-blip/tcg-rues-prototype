# patch592 : les trois premiers objets exclusifs du pass « Sommets d'hiver » (saison 4), dessinés par la carte graphique.
# - Collection Cimes : le skin (SKIN_GLSL_V2.cimes) et son dos (DOS_GLSL.cimes)
#   skin : l'aube sur la photo, des sommets enneigés sortent dans son ciel, deux crêtes au premier plan, la neige tombe
#   dos  : un grand sommet au lever du soleil, mer de nuages, sapins
# - Paquet Glacier : l'habillage n° 12 de HAB_GLSL (glace taillée, neige posée en haut)
# Rien ne se voit tant que les articles ne sont pas livrés (pass fermé ; _sql/s4-12 pour les rendre disponibles).
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

CRETE = r"""
float crete(float x,float s){ float v=0.,a=.56,f=1.;
  for(int i=0;i<4;i++){ float n=vnoise(vec2(x*f+s*7.3,s*3.1+float(i)*1.7)); v+=a*(1.-abs(2.*n-1.)); f*=2.07; a*=.46; }
  return v; }
float crete2(float x,float s){ return .56*(1.-abs(2.*vnoise(vec2(x+s*7.3,s*3.1))-1.))+.26*(1.-abs(2.*vnoise(vec2(x*2.07+s*7.3,s*3.1+1.7))-1.)); }
// une chaîne : x = 1 dans la montagne, y = neige (0..1), z = versant éclairé (0..1), w = distance sous la crête
vec4 chaine(vec2 q,float y0,float amp,float fr,float s,float neigeY,float sol){
  float x=q.x*fr; float h=crete(x,s); float yr=y0-amp*h; float d=q.y-yr;
  float m=smoothstep(-upx(),upx(),d);
  float xs=x-d*fr*.55; float pl=crete(xs+.035,s)-crete(xs-.035,s);
  float lit=smoothstep(-.03,.03,pl*sol+(vnoise(q*.35+s)-.5)*.05);
  float ng=1.-smoothstep(-4.,5.,q.y-neigeY-(fbm3(q*vec2(.11,.05)+s*5.)-.5)*26.-abs(pl)*40.);
  return vec4(m,ng*m,lit,d); }
"""
SKIN = r"""
vec3 aube(float y){ vec3 c=mix(vec3(.07,.13,.36),vec3(.3,.36,.7),smoothstep(0.,.42,y));
  c=mix(c,vec3(.86,.56,.66),smoothstep(.34,.66,y)); c=mix(c,vec3(1.,.8,.56),smoothstep(.6,.92,y)); return c; }
float cielU(vec3 p){ float L=lum(p); float bl=p.b-max(p.r,p.g)*.92; float sa=max(p.r,max(p.g,p.b))-min(p.r,min(p.g,p.b));
  return clamp(smoothstep(-.02,.1,bl)+smoothstep(.74,.92,L)*(1.-smoothstep(.07,.2,sa))*smoothstep(-.045,-.005,p.b-p.r),0.,1.); }
// le ciel de la photo : bleu ou très clair, et relié au haut de l'image sans rien croiser
// (un mur blanc sous son toit n'est pas du ciel) ; douze lectures floues de la colonne au-dessus du point
float satu(vec3 p){ return max(p.r,max(p.g,p.b))-min(p.r,min(p.g,p.b)); }
float cielC(vec2 s){ vec3 p1=pL(s,1.2); float c=cielU(p1); if(c<.02) return 0.;
  vec3 haut=pL(vec2(s.x,.03),4.);
  c*=smoothstep(-.26,-.1,lum(p1)-lum(haut));   // un toit d'ardoise est plus sombre que le ciel au-dessus de lui
  float sh=satu(haut);                          // sous un ciel bien bleu, une zone presque grise est un nuage ou un mur
  c*=mix(1.,smoothstep(.25,.45,satu(p1)/max(sh,.01)),smoothstep(.15,.3,sh));
  float pas=s.y/12.; float lod=clamp(log2(pas*float(textureSize(u_photo,0).y))+.4,2.,4.6);
  for(int i=1;i<=12;i++){ c=min(c,smoothstep(.25,.6,cielU(pL(vec2(s.x,s.y-pas*float(i)),lod)))); }
  return c*(1.-smoothstep(.45,.95,s.y)); }
vec3 face(vec2 q,vec2 uv,float t){
  float b=3.; vec4 R=photoRect(b); float ii=interior(q,b); float ip=inR(q,R);
  float an=atan(q.y-H*.5,q.x-W*.5);
  vec3 frame=mix(vec3(.16,.25,.46),vec3(.86,.93,1.),pow(.5+.5*sin(an*2.+t*.3+u_tilt.x*2.2),3.));
  frame=mix(frame,vec3(1.,.74,.62),pow(.5+.5*sin(an*2.+t*.3+u_tilt.x*2.2+1.1),12.)*.75)*(.85+.3*glint(uv,u_tilt,9.));
  float lev=u_rev<2.6?smoothstep(.1,2.3,u_rev):1.;
  vec2 s=photoUV(q,R); vec3 p=photo(s); float L=lum(p);
  // la photo à l'aube : les ombres bleuissent, le haut des façades prend la lumière rose
  vec3 ph=mix(vec3(L),p,.86)*vec3(.9,.97,1.09)+vec3(0.,.008,.03);
  float ciel=cielC(s);
  ph+=vec3(.3,.1,.04)*smoothstep(.42,.9,L)*(1.-smoothstep(.15,.75,s.y))*(1.-ciel)*lev;
  // son ciel devient un ciel d'aube, et des sommets enneigés sortent à l'horizon
  float hy=(q.y-R.y)/(R.w-R.y);
  vec3 cl=aube(clamp(hy*1.55,0.,1.));
  vec2 nq=q+vec2(t*1.4,0.); cl=mix(cl,vec3(1.,.78,.72),smoothstep(.5,.85,fbm(nq*vec2(.02,.06)+2.))*.35*smoothstep(.1,.5,hy));
  vec2 qf=q+vec2(u_tilt.x*5.,(1.-lev)*40.);
  vec4 c0=chaine(qf,112.,70.,.017,1.,84.,1.);
  vec3 roc=mix(vec3(.34,.4,.66),vec3(.56,.52,.72),c0.z);
  vec3 ng0=mix(vec3(.66,.74,.95),vec3(1.,.83,.76),c0.z);
  vec3 m0=mix(roc,ng0,c0.y/max(c0.x,1e-3)*.95);
  m0=mix(m0,cl,smoothstep(0.,70.,c0.w)*.55);
  cl=mix(cl,m0,c0.x);
  ph=mix(ph,cl,ciel*.9);
  // le bas de la carte : la nuit bleue de la montagne, les courbes de niveau, la neige
  float py=clamp((q.y-R.w)/(H-R.w),0.,1.);
  vec3 inner=mix(vec3(.05,.1,.22),vec3(.015,.03,.08),py);
  float rg=lineU(ringDist(ringsF(q,0.,0.)),.32); inner+=vec3(.5,.66,.95)*rg*.1;
  inner+=vec3(1.,.78,.62)*rg*glint(uv,u_tilt,10.)*.3;
  vec3 col=mix(inner,ph,ip);
  // deux crêtes au premier plan : elles montent sur le bas de la photo
  vec2 q1=q+vec2(u_tilt.x*9.,(1.-lev)*70.);
  vec4 c1=chaine(q1+vec2(40.,0.),196.,40.,.022,2.,176.,1.);
  vec3 r1=mix(vec3(.13,.2,.4),vec3(.24,.3,.52),c1.z);
  vec3 n1=mix(vec3(.5,.62,.9),vec3(1.,.8,.74),c1.z);
  vec3 m1=mix(r1,n1,c1.y/max(c1.x,1e-3));
  m1=mix(m1,vec3(.07,.12,.28),smoothstep(3.,30.,c1.w));
  col=mix(col,m1,c1.x*ii);
  // la brume du matin entre les deux
  float br=fbm(vec2(q.x*.03-t*.035,q.y*.09))*exp(-pow((q.y-212.)/9.,2.));
  col=mix(col,vec3(.78,.74,.9),br*.4*lev);
  vec2 q2=q+vec2(u_tilt.x*15.,(1.-lev)*110.);
  vec4 c2=chaine(q2,236.,34.,.027,3.,214.,1.);
  vec3 r2=mix(vec3(.035,.07,.17),vec3(.07,.11,.24),c2.z);
  vec3 n2=mix(vec3(.36,.48,.78),vec3(.92,.86,.95),c2.z);
  vec3 m2=mix(r2,n2,c2.y/max(c2.x,1e-3));
  float pf=smoothstep(2.,30.,c2.w);
  vec3 bas=mix(vec3(.04,.085,.2),vec3(.014,.028,.075),py);
  bas+=vec3(.5,.66,.95)*rg*.09+vec3(1.,.78,.62)*rg*glint(uv,u_tilt,10.)*.28;
  m2=mix(m2,bas,pf);
  col=mix(col,m2,c2.x*ii);
  // la neige tombe, plus près, plus vite
  for(int Lr=0;Lr<3;Lr++){ float fl=float(Lr); float cs=15.+8.*fl;
    vec2 pn=q; pn.y-=t*(6.+5.*fl); pn.x+=sin(pn.y*.05+fl*2.1)*3.+u_tilt.x*(6.+10.*fl)+t*1.5;
    vec2 id=floor(pn/cs); vec2 r=h22(id+fl*17.3); float d=length(pn-(id+.2+r*.6)*cs);
    col+=vec3(.92,.96,1.)*exp(-d*d/(.3+.42*fl))*step(.45,r.x)*(.2+.2*fl)*(.55+.45*(1.-ip))*ii; }
  // les cristaux s'allument quand on incline la carte
  vec2 gi=floor(q*1.6); float sp=h21(gi);
  float tw=pow(max(0.,sin(sp*60.+u_tilt.x*11.+u_tilt.y*8.+t*.8)),26.);
  col+=vec3(1.,.95,.92)*tw*step(.9,sp)*clamp(c1.y+c2.y,0.,1.)*1.3;
  col=mix(frame,col,ii);
  return col; }"""
DOS = r"""
vec3 dos(vec2 q,vec2 uv,float t){
  vec2 c0=vec2(W,H)*.5;
  // le ciel de l'aube, ses dernières étoiles
  float y=uv.y;
  vec3 col=mix(vec3(.03,.06,.19),vec3(.14,.2,.5),smoothstep(0.,.34,y));
  col=mix(col,vec3(.62,.42,.66),smoothstep(.24,.5,y));
  col=mix(col,vec3(1.,.7,.5),smoothstep(.42,.64,y));
  col+=stars(q,u_tilt*2.,t,.13)*(1.-smoothstep(.08,.4,y));
  // le soleil se lève derrière le sommet : il suit l'inclinaison
  vec2 sun=vec2(W*(.5+u_tilt.x*.55),150.-u_tilt.y*26.);
  float sd=length(q-sun);
  col+=vec3(1.,.74,.46)*exp(-sd*sd/(74.*74.))*.55+vec3(1.,.9,.74)*exp(-sd*sd/(22.*22.))*.5;
  float ra=atan(q.y-sun.y,q.x-sun.x);
  col+=vec3(1.,.82,.6)*pow(.5+.5*sin(ra*9.+t*.12),5.)*exp(-sd/90.)*.16*step(q.y,sun.y+30.);
  float sol=1.;
  // la chaîne du fond
  vec4 a=chaine(q+vec2(u_tilt.x*3.,0.),168.,54.,.019,5.,140.,sol);
  vec3 ma=mix(mix(vec3(.4,.4,.68),vec3(.66,.5,.7),a.z),mix(vec3(.7,.74,.95),vec3(1.,.82,.76),a.z),a.y/max(a.x,1e-3));
  ma=mix(ma,vec3(.8,.6,.68),smoothstep(0.,60.,a.w)*.5);
  col=mix(col,ma,a.x);
  // le grand sommet, derrière l'épingle
  vec2 qb=q+vec2(u_tilt.x*6.,0.); float xb=(qb.x-W*.5)/W;
  float xc=xb+.02; float pic=pow(max(0.,1.-abs(xc)*(xc<0.?1.8:2.3)),1.1);
  float hb=crete(qb.x*.03,8.); float yr=196.-150.*pic-26.*hb; float db=qb.y-yr;
  float mb=smoothstep(-upx(),upx(),db);
  float xs=qb.x*.03-db*.009; float pl=(crete2(xs+.05,8.)-crete2(xs-.05,8.))*.55-xc*.5-.02;
  float lit=smoothstep(-.03,.03,pl+(vnoise(qb*.3)-.5)*.05);
  float ngb=1.-smoothstep(-5.,6.,qb.y-150.-(fbm3(qb*vec2(.1,.045)+3.)-.5)*34.-abs(crete2(xs+.05,8.)-crete2(xs-.05,8.))*26.);
  vec3 rocb=mix(vec3(.12,.17,.4),vec3(.33,.3,.52),lit);
  vec3 neb=mix(vec3(.5,.6,.92),vec3(1.,.84,.76),lit);
  float strie=fbm3(vec2(xs*2.4,db*.035)+4.);
  vec3 mbc=mix(rocb,neb,ngb*(.6+.4*smoothstep(.34,.56,strie)));
  mbc+=vec3(1.,.85,.7)*lit*ngb*glint(uv,u_tilt,7.)*.3;
  mbc=mix(mbc,vec3(.2,.24,.5),smoothstep(30.,120.,db)*.6);
  col=mix(col,mbc,mb);
  // les courbes de niveau du jeu, gravées dans la roche
  float rg=lineU(ringDist(ringsF(q,0.,0.)),.32);
  col+=(vec3(.6,.72,1.)*.1+vec3(1.,.8,.6)*glint(uv,u_tilt,9.)*.3)*rg*mb;
  // la mer de nuages
  float nu=fbm(vec2(q.x*.022-t*.03,q.y*.075+1.))*exp(-pow((q.y-197.)/15.,2.));
  col=mix(col,vec3(.95,.8,.84),smoothstep(.2,.62,nu)*.75);
  // les crêtes proches, et leurs sapins
  vec4 c=chaine(q+vec2(u_tilt.x*11.+30.,0.),232.,36.,.024,11.,209.,sol);
  vec3 mc=mix(mix(vec3(.06,.1,.25),vec3(.12,.16,.34),c.z),mix(vec3(.4,.5,.82),vec3(.95,.84,.9),c.z),c.y/max(c.x,1e-3));
  mc=mix(mc,vec3(.04,.075,.19),smoothstep(3.,36.,c.w));
  col=mix(col,mc,c.x);
  vec2 qd=q+vec2(u_tilt.x*17.,0.);
  float hd=crete(qd.x*.021,14.); float yd=262.-30.*hd;
  float cel=floor(qd.x/4.6); float hs=h21(vec2(cel,3.)); float tx=abs(fract(qd.x/4.6)-.5)*2.;
  float sap=step(.3,hs)*(5.+7.*hs)*(1.-tx)*(1.-.25*step(.5,fract((yd-qd.y)/2.6)));
  float md=smoothstep(-upx(),upx(),qd.y-yd+sap);
  col=mix(col,mix(vec3(.02,.04,.11),vec3(.012,.022,.06),smoothstep(yd-12.,H,qd.y)),md);
  // la neige tombe
  for(int L=0;L<3;L++){ float fl=float(L); float cs=15.+8.*fl;
    vec2 pn=q; pn.y-=t*(6.+5.*fl); pn.x+=sin(pn.y*.05+fl*2.1)*3.+u_tilt.x*(6.+10.*fl)+t*1.5;
    vec2 id=floor(pn/cs); vec2 r=h22(id+fl*17.3); float d=length(pn-(id+.2+r*.6)*cs);
    col+=vec3(.92,.96,1.)*exp(-d*d/(.3+.42*fl))*step(.45,r.x)*(.22+.2*fl); }
  vec2 gi=floor(q*1.6); float sp=h21(gi);
  float tw=pow(max(0.,sin(sp*60.+u_tilt.x*11.+u_tilt.y*8.+t*.8)),26.);
  col+=vec3(1.,.95,.92)*tw*step(.9,sp)*clamp(ngb*mb+c.y,0.,1.)*1.3;
  return col*vign(uv,.28); }"""
HAB = r"""
  else if(u_paq==12){
    // la glace taillée : de grandes facettes, chacune prend la lumière à sa façon
    vec2 gq=q*3.7+vec2(fbm3(q*1.6)*.5,fbm3(q*1.6+5.)*.3)+vec2(.3,.1); vec2 gn=floor(gq),gf=fract(gq); float md=9.; vec2 mr=vec2(0.),mg=vec2(0.);
    for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){ vec2 g=vec2(float(i),float(j)); vec2 o=.12+.76*h22(gn+g+4.2); vec2 r=g+o-gf; float d=dot(r,r); if(d<md){ md=d; mr=r; mg=g; } }
    float e=9.;
    for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){ vec2 g=mg+vec2(float(i),float(j)); vec2 o=.12+.76*h22(gn+g+4.2); vec2 r=g+o-gf; vec2 dr=r-mr; if(dot(dr,dr)>1e-5) e=min(e,dot(.5*(mr+r),normalize(dr))); }
    e/=3.7; vec2 mid=gn+mg; float hf=h21(mid+1.3);
    vec2 nf=(h22(mid+7.)-.5)*1.7;
    vec3 Ng=normalize(vec3(N.xy+nf,1.));
    float df=max(dot(Ng,Ld),0.); float spf=pow(max(reflect(-Ld,Ng).z,0.),18.);
    float prof=fbm(q*2.2+hf*3.);
    col=mix(vec3(.012,.13,.36),vec3(.17,.66,.86),clamp(smoothstep(-.85,.8,q.y)*.66+.36*prof,0.,1.));
    col*=.55+.6*df+.22*hf;
    // la taille : des stries fines à l'intérieur de chaque facette
    float as=hf*PI; float st=sin(dot(q,vec2(cos(as),sin(as)))*150.+hf*40.);
    col+=vec3(.5,.85,1.)*smoothstep(.55,1.,st)*.07*(.4+df);
    col+=vec3(.82,.97,1.)*spf*.8;
    // les arêtes : un trait clair, une ombre juste derrière
    col*=.8+.2*smoothstep(.0,.03,e);
    col=mix(col,vec3(.9,.99,1.),(1.-smoothstep(.001,.006,e))*(.45+.5*df));
    // deux crevasses, bleu de nuit
    float cv=abs(fbm3(q*vec2(1.5,.6)+3.)-.5); float cre=1.-smoothstep(0.,.006,cv);
    col=mix(col,vec3(.004,.06,.2),cre*.75); col+=vec3(.45,.88,1.)*(1.-smoothstep(.006,.022,cv))*(1.-cre)*.2;
    // la neige posée en haut du paquet
    float ny=uv.y-(.115+.05*fbm3(vec2(q.x*5.,2.))+.012*sin(q.x*23.));
    float neige=1.-smoothstep(-.004,.004,ny);
    vec3 nc=vec3(.9,.95,1.)*(.84+.2*dif)-vec3(.12,.08,0.)*smoothstep(-.05,0.,ny);
    col=mix(col,nc,neige);
    col+=vec3(.75,.95,1.)*exp(-max(ny,0.)*26.)*.2*(1.-neige);
    col=mix(col,vec3(.92,1.,1.),rg*.2*(1.-neige));
    // des éclats qui s'allument quand le paquet bouge
    vec2 sq=q*26.; vec2 si=floor(sq); vec2 sh=h22(si+9.); vec2 sv=(sq-si-.2-sh*.6)/26.;
    float on=step(.72,sh.x)*pow(max(0.,sin(sh.y*70.+u_tilt.x*12.+u_tilt.y*9.+t*1.1)),14.);
    col+=vec3(.95,1.,1.)*on*(exp(-dot(sv,sv)*60000.)*1.3+(exp(-abs(sv.x)*1100.)*exp(-abs(sv.y)*110.)+exp(-abs(sv.y)*1100.)*exp(-abs(sv.x)*110.))*.5);
    float gb=dot(q,normalize(vec2(1.,.6)))-u_tilt.x*.4-u_tilt.y*.25-sin(t*.35)*.2;
    col+=vec3(.8,.95,1.)*exp(-gb*gb*70.)*.14; }"""
CSS = r"""/* Collection Cimes (skin + dos) et Paquet Glacier : pass « Sommets d'hiver » */
.mini.skin-cimes{ --sk-acc: #FFC9B5; }
.mini.skin-cimes .mini-nom{ color: #F6F9FF; text-shadow: 0 1px 1px rgba(4,10,28,.95), 0 0 5px rgba(4,10,28,.85), 0 0 11px rgba(4,10,28,.6); }
.mini.skin-cimes .mini-num{ color: #DCE6FA; text-shadow: 0 1px 2px rgba(4,10,28,.9); } .mini.skin-cimes .mini-rarete{ color: #FFC9B5 !important; } .mini.skin-cimes .mini-dept{ color: rgba(235,242,255,.36); }
.sk-p-cimes{ background: linear-gradient(160deg, #1B2C66 20%, #E79AA6 62%, #FFD08F); }
body[data-dos="cimes"], .bq-dos-apercu[data-dos="cimes"]{
  --dos-fond: linear-gradient(180deg, #0A1438 0%, #3A3F86 42%, #E9A08E 70%, #0A1430 100%);
  --dos-liseret: rgba(255,214,196,.6); --dos-or: #FFD9C4; --dos-embleme: #0A1532; --dos-anneau: rgba(10,21,50,.92); --dos-halo: rgba(255,170,130,.42);
}
:is(.paquet.hab-glacier, .hab-vignette[data-hab="glacier"]){
  --hab-fond: linear-gradient(180deg, #EAF6FF 0 9%, #2FA9D6 16%, #0B4F8F 70%, #062A5C);
  --hab-texte: #fff; --hab-bande: #062447; --hab-bande-texte: #C9F1FF; --hab-lueur: 0 2px 8px rgba(0,26,60,.6); }
"""

# le dos (et l'outil des crêtes, commun au dos et au skin)
rep('app.js', "const DOS_T_FIXE = { orage: 4.62, juillet: .9, topo: 4. };   // patch468 : topo\n",
    "const DOS_T_FIXE = { orage: 4.62, juillet: .9, topo: 4. };   // patch468 : topo\n"
    + "// patch592 : Collection Cimes (pass de la saison 4). CIMES_CRETE : le profil des crêtes, commun au dos et au skin\n"
    + "const CIMES_CRETE = `" + CRETE + "`;\nDOS_GLSL.cimes = CIMES_CRETE + `" + DOS + "`;\n")
# le skin
rep('app.js', "const skinV2Casse = new Set();\n",
    "// patch592 : Skin Cimes (pass de la saison 4)\nSKIN_GLSL_V2.cimes = SKIN_PRE2 + CIMES_CRETE + `" + SKIN + "`;\nconst skinV2Casse = new Set();\n")
rep('app.js', "aquarelle: 'Aquarelle', kintsugi: 'Kintsugi' };   // patch454", "aquarelle: 'Aquarelle', kintsugi: 'Kintsugi', cimes: 'Cimes' };   // patch454, patch592")
# le paquet
rep('app.js', "vendanges: 10, 'sous-bois': 11 };   // patch255-256", "vendanges: 10, 'sous-bois': 11, glacier: 12 };   // patch255-256, patch592")
rep('app.js', "(u_paq==8?.3:.9)", "(u_paq==8||u_paq==12?.3:.9)")
rep('app.js', "\n  else {\n    float P=3.7;", HAB + "\n  else {\n    float P=3.7;")
# la vignette du pass : les skins récents ne sont que dans SKIN_GLSL_V2 (patch591 regardait SKIN_GLSL seul)
rep('app.js', "return sk && SKIN_GLSL[sk] ? skinVignetteHtml(sk)", "return skinConnu(sk) ? skinVignetteHtml(sk)")
rep('app.js', "r.choix !== 'tp' && SKIN_GLSL[skinCle('skin-' + String(r.choix).replace(/^pack-/, ''))]", "r.choix !== 'tp' && skinConnu(skinCle('skin-' + String(r.choix).replace(/^pack-/, '')))")
# les couleurs
p = os.path.join(R, 'style.css'); t = open(p, encoding='utf-8').read()
if '.mini.skin-cimes' in t: print('style.css : déjà fait')
else: open(p, 'w', encoding='utf-8').write(t.rstrip('\n') + '\n\n/* ---------- patch592 : Collection Cimes et Paquet Glacier (pass « Sommets d\'hiver ») ---------- */\n' + CSS.split('*/\n', 1)[1]); print('style.css : ok')
