# « Qui possède ta ville ? » : géométrie fine, propriétaires du moment et fiche de chaque ville.
import json, glob, os, re, math
R='/home/claude/tcg-rues-prototype'
d=json.load(open('/home/claude/video-promo/carte-video.json'))
fr={c[6]:c for c in json.load(open(R+'/data/communes.json'))}
VILLES=[('33063','Gironde'),('59350','Nord'),('76540','Seine-Maritime'),('63113','Puy-de-Dôme')]
ZONE=re.compile(r'^(\d\d|2A|2B|[A-Z]{2}|[BVW][A-Z]{2}|L[A-Z]{2}|E\d\d|AND|MCO)$')
polys={}
for f in glob.glob(R+'/contours/*.json'):
    dep=os.path.basename(f)[:-5]
    if not ZONE.match(dep) or re.match(r'^(I|N)[A-Z]{2}$', dep) or dep in ('SMR','VAT','LIE','MLT'): continue
    for code, rings in json.load(open(f)).items():
        if not re.match(r'^(IT|DE|NL|PT|SM|VA|LI|MT)', code): polys[code]=rings
xs=[p[0] for r in polys.values() for ring in r for p in ring]; ys=[p[1] for r in polys.values() for ring in r for p in ring]
x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys); K=math.cos(math.radians((y0+y1)/2)); s=63.0
X=lambda lon: round((lon-x0)*K*s,2); Y=lambda lat: round((y1-lat)*s,2)
codes=sorted(polys); idx={c:i for i,c in enumerate(codes)}
geo=[[[v for p in ring for v in (X(p[0]),Y(p[1]))] for ring in polys[c]] for c in codes]
prop=[-1]*len(codes); acq={}
for code,o,a,_ in d['possessions']:
    if code in idx: prop[idx[code]]=o; acq[code]=a
PAL=['#12A594','#F76B15','#6E56CF','#FF977D','#F2E8D5','#0090A8','#3DD68C','#E5484D','#00C2FF','#FF5C8A','#E93D82','#8E7CF6','#C2A383','#2EC4B6','#E8C547','#C45BD6','#4C9BE8','#B42318','#7BD88F','#FFB86B','#9AA5FF','#D6409F','#46C2A8','#F5D76E']
coul=[j['couleur'] or PAL[(i*7+3)%len(PAL)] for i,j in enumerate(d['joueurs'])]
def rarete(p): return 'LÉGENDAIRE' if p>=30000 else 'ÉPIQUE' if p>=8000 else 'RARE' if p>=2300 else 'PEU COMMUNE' if p>=450 else 'COMMUNE'
villes=[]
for code,dep in VILLES:
    c=fr[code]; o=prop[idx[code]]; j=d['joueurs'][o]; cl=d['clans'][j['clan']] if j['clan'] is not None else None
    autour=sum(1 for q,oo,_,_ in d['possessions'] if oo==o and q in fr and math.hypot((fr[q][5]-c[5])*K, fr[q][4]-c[4])<0.36)
    jours=max(1, round((d['le']-acq[code])/86400))
    villes.append({'code':code,'i':idx[code],'nom':c[0].upper(),'pop':c[2],'dep':dep,'rarete':rarete(c[2]),'x':X(c[5]),'y':Y(c[4]),'o':o,
                   'clan':cl['nom'].upper() if cl else None,'jours':jours,'autour':autour-1})
    print(villes[-1])
json.dump({'geo':geo,'prop':prop,'coul':coul,'villes':villes,'france':[X(2.4),Y(46.45)]}, open('donnees1.json','w'), separators=(',',':'), ensure_ascii=False)
print(round(os.path.getsize('donnees1.json')/1e6,1),'Mo')
