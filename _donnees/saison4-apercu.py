import json, os, csv, glob, collections
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
D='/home/claude/tcg-rues-prototype'; J=D+'/_donnees/%s/jeu'
PAYS=['italie','portugal','pays-bas','allemagne']
RAR={'legendaire':'#E8B931','epique':'#9B5DE5','rare':'#3A86FF','peucommun':'#2BB673','commun':'#B8C2CC'}
def outline(ax, f, **kw):
    d=json.load(open(f))
    if isinstance(d,dict): d=d.get('coordinates') or d.get('features') or []
    rings=[]
    def walk(x):
        if isinstance(x,list) and x and isinstance(x[0],list) and x[0] and isinstance(x[0][0],(int,float)): rings.append(x)
        elif isinstance(x,list):
            for y in x: walk(y)
    walk(d)
    ax.add_collection(PolyCollection(rings, **kw))
def fond(ax):
    for f in ['data/france-outline.json','data/espagne-terre.json','data/suisse-terre.json','data/belgique-terre.json','data/luxembourg-terre.json']:
        try: outline(ax, D+'/'+f, facecolor='#2a3550', edgecolor='#56658a', linewidths=0.4)
        except Exception as e: print('fond', f, e)
def communes(ax, pays, couleur):
    tiers={r['code']:r for r in csv.DictReader(open(J%pays+'/communes-%s.csv'%pays))}
    polys, cols = [], []
    for f in glob.glob(J%pays+'/contours/*.json'):
        for code, rings in json.load(open(f)).items():
            for r in rings: polys.append(r); cols.append(couleur(code, tiers[code], os.path.basename(f)[:-5]))
    ax.add_collection(PolyCollection(polys, facecolors=cols, edgecolors='#0d1626', linewidths=0.08))
    deps=json.load(open(J%pays+'/departements.json'))
    ax.add_collection(PolyCollection([r for v in deps.values() for r in v], facecolor='none', edgecolor='#ffffff', linewidths=0.5))
    return tiers
import hashlib
pal=['#5B8DEF','#F26B6B','#F2B84B','#4CC38A','#B07CE8','#46C2CF','#F28C4B','#8FA0B8','#E86FA9','#9BCB4B']
def par_dep(code, r, dep): return pal[int(hashlib.md5(dep.encode()).hexdigest(),16)%len(pal)]
def par_rar(code, r, dep): return RAR[r['tier']]
for nom, fn, titre in [('departements', par_dep, 'Les 4 pays de la saison 4 : « départements »'), ('raretes', par_rar, 'Les 4 pays : raretés')]:
    fig, ax = plt.subplots(figsize=(9, 11), dpi=150); fig.patch.set_facecolor('#0f1a2e'); ax.set_facecolor('#0f1a2e')
    fond(ax)
    for p in PAYS: communes(ax, p, fn)
    ax.set_xlim(-10, 19.5); ax.set_ylim(35.5, 55.5); ax.set_aspect(1.45); ax.axis('off')
    ax.set_title(titre, color='white', fontsize=14)
    if nom=='raretes':
        for i,(t,c) in enumerate(RAR.items()): ax.text(-9.5, 54.8-i*0.55, '■ '+{'legendaire':'légendaire','epique':'épique','rare':'rare','peucommun':'peu commune','commun':'commune'}[t], color=c, fontsize=10)
    fig.savefig('s4-%s.png'%nom, facecolor=fig.get_facecolor(), bbox_inches='tight'); plt.close(fig); print('ok', nom)
