# « La carte vivante » : prépare la géométrie (en pixels) et la chronologie réelle de la saison 3.
import json, glob, os, re, math, random, time, calendar
R='/home/claude/tcg-rues-prototype'
d=json.load(open('/home/claude/video-promo/carte-video.json'))
random.seed(3)
DEBUT=calendar.timegm((2026,11,22,9,0,0)); FIN=d['le']
ZONE=re.compile(r'^(\d\d|2A|2B|[A-Z]{2}|[BVW][A-Z]{2}|L[A-Z]{2}|E\d\d|AND|MCO)$')
polys={}; pays={}
for f in glob.glob(R+'/contours/*.json'):
    dep=os.path.basename(f)[:-5]
    if not ZONE.match(dep) or re.match(r'^(I|N)[A-Z]{2}$', dep) or dep in ('SMR','VAT','LIE','MLT'): continue
    for code, rings in json.load(open(f)).items():
        if re.match(r'^(IT|DE|NL|PT|SM|VA|LI|MT)', code): continue
        polys[code]=rings; pays[code]='ES' if code.startswith(('ES','AD')) else 'FR' if code[0].isdigit() or code.startswith('MC') else code[:2]
print(len(polys), 'communes dessinées')
xs=[p[0] for r in polys.values() for ring in r for p in ring]; ys=[p[1] for r in polys.values() for ring in r for p in ring]
x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys); K=math.cos(math.radians((y0+y1)/2))
L,H,HAUT=1080,1920,470
s=min((L-36)/((x1-x0)*K), 1290/(y1-y0)); ox=(L-(x1-x0)*K*s)/2
print('bornes', x0,x1,y0,y1,'échelle',round(s,1),'hauteur carte',round((y1-y0)*s))
codes=sorted(polys); idx={c:i for i,c in enumerate(codes)}
geo=[[ [round(ox+(p[0]-x0)*K*s,1) if j%2==0 else 0 for j in range(0)] ] for c in []]
geo=[]
for c in codes:
    geo.append([[v for p in ring for v in (round(ox+(p[0]-x0)*K*s,1), round(HAUT+(y1-p[1])*s,1))] for ring in polys[c]])
# chronologie : (t, commune, propriétaire, prise d'assaut ?)
prises={}
for code,a,df,t in d['prises']:
    if code in idx and a is not None: prises.setdefault(code,[]).append((t,a,df))
ev=[]
for code,o,acq,conq in d['possessions']:
    if code not in idx: continue
    i=idx[code]; lp=sorted(prises.get(code,[]))
    if not lp:
        ev.append((max(DEBUT,acq or DEBUT) if (acq or 0)>=DEBUT else DEBUT, i, o, 0)); continue
    t1,a1,d1=lp[0]
    if d1 is not None: ev.append((max(DEBUT, t1-random.randint(3600, 36*3600)), i, d1, 0))   # entrée en jeu du premier défenseur : date inconnue, placée peu avant
    for t,a,df in lp: ev.append((t,i,a,1))
    if o!=lp[-1][1] and (acq or 0)>lp[-1][0]: ev.append((acq,i,o,0))
vus=set(c for c,*_ in d['possessions'])
for code,lp in prises.items():
    if code in vus: continue
    i=idx[code]; lp=sorted(lp)
    if lp[0][2] is not None: ev.append((max(DEBUT, lp[0][0]-random.randint(3600, 36*3600)), i, lp[0][2], 0))
    for t,a,df in lp: ev.append((t,i,a,1))
ev.sort()
print(len(ev), 'événements,', sum(e[3] for e in ev), "prises d'assaut ; du", time.strftime('%d/%m %H:%M', time.gmtime(ev[0][0])), 'au', time.strftime('%d/%m %H:%M', time.gmtime(ev[-1][0])))
PAL=['#12A594','#F76B15','#6E56CF','#FF977D','#F2E8D5','#0090A8','#3DD68C','#E5484D','#00C2FF','#FF5C8A','#E93D82','#8E7CF6','#C2A383','#2EC4B6','#E8C547','#C45BD6','#4C9BE8','#B42318','#7BD88F','#FFB86B','#9AA5FF','#D6409F','#46C2A8','#F5D76E']
coul=[j['couleur'] or PAL[(i*7+3)%len(PAL)] for i,j in enumerate(d['joueurs'])]
es=[i for i,c in enumerate(codes) if pays[c]=='ES']
json.dump({'geo':geo,'ev':[[e[0]-DEBUT,e[1],e[2],e[3]] for e in ev],'coul':coul,'duree':FIN-DEBUT,'es':[es[0],es[-1]] if es else None,'pays':[pays[c] for c in codes]}, open('donnees.json','w'), separators=(',',':'))
print(os.path.getsize('donnees.json')/1e6, 'Mo ; Espagne : première prise', time.strftime('%d/%m %H:%M', time.gmtime(DEBUT+min(e[0]-DEBUT for e in ev if pays[codes[e[1]]]=='ES'))))
