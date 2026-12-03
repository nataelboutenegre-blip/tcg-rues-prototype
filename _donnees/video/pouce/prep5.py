# « Pouce » : le faux serveur du banc. Vraie carte du 03/12 (joueurs numérotés), compte de démonstration,
# pseudos inventés (aucun pseudo réel). La fiche publique de Saint-Flour reprend les vrais chiffres du jeu.
import json, math, unicodedata
R='/home/claude/tcg-rues-prototype'
F=json.load(open('base-s3b.json'))
d=json.load(open('/home/claude/video-promo/carte-video.json'))
cat={c[0]:c for c in F['rpc']['carte_catalogue']['c']}
CODE='15187'; LAT,LON=45.0279,3.0832
MOI='d0000000-0000-4000-8000-00000000d000'; MOI_PSEUDO='Margot'; LUI_PSEUDO='Vortex'
OPP=['#E5484D','#8E7CF6','#2EC4B6','#F76B15','#E93D82','#3DD68C','#5EB1EF','#FF977D','#9EB1FF','#12A594','#D6409F','#C2A383']
def km(c): return math.hypot((c[5]-LON)*111.32*math.cos(math.radians(LAT)), (c[4]-LAT)*110.57)
pos={p[0]:p for p in d['possessions'] if p[0] in cat}
lui=pos[CODE][1]
# mon territoire : les 14 communes les plus proches d'un point à 13 km à l'ouest
ox,oy=LON-0.17,LAT+0.01
miennes=sorted((c for c in cat.values() if c[0]!=CODE and c[4] is not None), key=lambda c: math.hypot((c[5]-ox)*0.7, c[4]-oy))[:14]
MIENS={c[0] for c in miennes}
joueurs=[[MOI,MOI_PSEUDO]]+[['%08d-0000-4000-8000-%012d'%(i+1,i+1), LUI_PSEUDO if i==lui else 'Joueur%02d'%(i+1)] for i in range(len(d['joueurs']))]
def etat(conquise):
    p=[]
    for code,(c,o,a,_) in pos.items():
        if code in MIENS: continue
        if code==CODE and conquise: continue
        p.append([code,o+1,a or d['le']-86400,0])
    for code in sorted(MIENS)+([CODE] if conquise else []): p.append([code,0,d['le']-5*86400,0])
    return {'id':1,'catalogue':F['rpc']['carte_etat']['catalogue'],'joueurs':joueurs,'p':p}
TIERS=['commun','peucommun','rare','epique','legendaire']
def ligne(c, quand):
    return {'commune_code':c[0],'acquired_at':quand,'bouclier_debut':None,'bouclier_jusqua':None,'conquise_le':None,'etiquette':None,
            'communes':{'code':c[0],'nom':c[1],'departement':c[2],'population':c[3],'latitude':c[4],'longitude':c[5],'tier':TIERS[c[6] or 0],'rang':1,'palier_total':999,
                        'photo':('15187.jpg' if c[0]==CODE else None),'photo_auteur':('J.F Ferraton' if c[0]==CODE else None),'photo_licence':('CC0' if c[0]==CODE else None),'photo_source':None}}
mes=[ligne(c,'@now-7200m') for c in miennes]
F['uid']=MOI; F['url']='?topo=test'; F['attente']=7000
F['rpc']['carte_etat']=etat(False); F['rpc']['carte_depuis']={'id':1,'ch':[],'joueurs':[]}
F['tables']={'possessions':mes}
F['rpc']['mon_clan']={'clan':None,'invitations':[]}; F['rpc']['clans_carte']=[]
pj=F['rpc'].get('profil_joueur') or {}; pj.update({'id':MOI,'pseudo':MOI_PSEUDO,'communes':len(mes),'est_moi':True}); F['rpc']['profil_joueur']=pj
F['rpc']['front_energie']=[{'energie':31,'maximum':120,'prochaine_dans':260,'recharge_s':420,'plafond':130}]
F['rpc']['mes_batiments']=None; F['rpc']['batiments_visibles']=[]
F['rpc']['sieges_contre_moi_v2']=[]; F['rpc']['mes_sieges']=[]; F['rpc']['siege_actif']=True
proches=sum(1 for c in miennes if km(c)<20)
ap={'actif':True,'commune':CODE,'tier':'rare','proprio':joueurs[lui+1][0],'proprio_pseudo':LUI_PSEUDO,'resistance':65,'resistance_base':65,'forteresse':False,'bouclier':0,'mult':1.1,
    'proches':proches,'long':False,'duree_long_min':120,'eclair_min':20,'energie_estimee':7,'pose':1,'vague_max':60,'places':8,'longs':0,'autres':0,'immunite_jusqua':None,'bouclier_jusqua':None,'siege':None,'artillerie':None}
def siege(deg, assaut=None, mise=6):
    return {'id':1,'commune':CODE,'tier':'rare','attaquant':MOI,'defenseur':joueurs[lui+1][0],'attaquant_pseudo':MOI_PSEUDO,'degats':deg,'resistance':78,'bouclier':0,'long':True,'long_depuis':'@now-170m',
            'rythme_h':39,'plafond':78,'envoyes_long':deg,'attente':0,'defendu':True,'garnison_touchee':False,'energie_mise':mise,'energie_defense':2,'cree_le':'@now-180m',
            'derniere_vague':'@now-180m' if not assaut else '@now-0m','tombe_le':'@now+1260m','fini_le':None,'resultat':None,'assaut_le':assaut}
F['rpc']['siege_apercu']=ap
ap2=dict(ap, resistance=78, long=True, longs=1, siege=siege(52)); ap3=dict(ap2, siege=siege(78,'@now+30m',9))
ms=lambda s:[{'commune':CODE,'nom':'Saint-Flour','dept':'15','tier':'rare','long':True,'attente':0,'degats':s['degats'],'resistance':78,'proprio_pseudo':LUI_PSEUDO}]
F['phases']={'2':{'rpc':{'siege_apercu':ap2,'mes_sieges':ms(ap2['siege'])}},
             '3':{'rpc':{'siege_apercu':ap3,'siege_vague':ap3['siege'],'mes_sieges':ms(ap3['siege']),'front_energie':[{'energie':28,'maximum':120,'prochaine_dans':260,'recharge_s':420,'plafond':130}]}},
             '4':{'rpc':{'carte_etat':etat(True),'carte_depuis':{'id':2,'ch':[[2,CODE,MOI,d['le'],0]],'joueurs':[[MOI,MOI_PSEUDO]]},'mes_sieges':[],'siege_apercu':None},'tables':{'possessions':mes+[ligne(cat[CODE],'@now-0m')]}}}
# la page d'accueil : la recherche et la fiche publique (vrais chiffres du jeu, relevés le 03/12 ; seul le pseudo est inventé)
def norm(s): return ''.join(ch for ch in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(ch)!='Mn')
fr=[c for c in cat.values() if c[0][:2].isdigit() or c[0][:2] in ('2A','2B')]
F['chercher']=sorted(([norm(c[1]), {'nom':c[1],'code':c[0],'dept':c[2],'tier':TIERS[c[6] or 0],'adresse':norm(c[1]).replace(' ','-').replace("'",'-')+'-'+c[2].lower(),'population':c[3]}] for c in fr if norm(c[1]).startswith('s')), key=lambda x:-x[1]['population'])
vois=[]
for c in cat.values():
    if c[0]==CODE or c[4] is None or km(c)>12: continue
    p=pos.get(c[0]); o=p[1] if p else None
    vois.append({'c':c[0],'d':c[2],'h':(1000+o if o is not None else None),'couleur':((d['joueurs'][o]['couleur'] or OPP[o%12]) if o is not None else None)})
F['rpc']['commune_publique']={'lat':LAT,'lon':LON,'nom':'Saint-Flour','code':CODE,'dept':'15','rang':369,'tier':'rare','photo':'15187.jpg','depuis':'2026-11-24T15:15:00.069068+00:00','prises':2,
    'adresse':'saint-flour-15','population':6423,'palier_total':3406,'photo_auteur':'J.F Ferraton','photo_source':'https://commons.wikimedia.org/wiki/File:Saint-Flour_depuis_les_berges_de_L%27Ander.jpg','photo_licence':'CC0',
    'proprio':{'pseudo':LUI_PSEUDO,'h':1101475778,'couleur':'#12A594','clan':None},'voisines':vois}
json.dump(F, open('faux-pouce.json','w'), ensure_ascii=False, separators=(',',':'))
print('miennes', [c[1] for c in miennes], 'proches', proches, '| voisines', len(vois), '| lui', lui, '| recherche', len(F['chercher']))
