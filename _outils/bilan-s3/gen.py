#!/usr/bin/env python3
# Construit la page « Bilan de la saison 3 » (terrafront.fr/bilan-saison-3.html) à partir de stats.txt
# et du modèle de la saison 2 (../bilan-s2/page.html), adapté aux sièges de la saison 3.
# usage : python3 gen.py <sortie.html> [prefixe-des-polices]
# stats.txt : requête du 13/12/2026 vers 10 h 35 sur la base (classement_saisons saison-3, front_sieges, historique…).
import json, sys, os
ICI = os.path.dirname(os.path.abspath(__file__))
sortie = sys.argv[1]
polices = sys.argv[2] if len(sys.argv) > 2 else 'fonts/polices.css'

# échanges de clan conclus (clan_echanges acceptés pendant la saison), par joueur
EC = {'H34VEN': 626, 'Arkhannou': 537, 'D.C.A': 475, 'Bonjean': 437, 'ASMFCB': 371, 'Ulric': 359, 'Cairnan217': 326,
      'Panours': 242, 'Stonirr': 223, 'Saaslil': 168, 'Elpoilu': 168, 'poka': 167, 'Stormhuntress': 142, 'Maroli': 129,
      'Shugah': 109, 'blacia': 90, 'Anilki': 45, 'Sireliss': 15, 'Avelia2020': 7, 'ADR_RDM': 4, 'Oshannir': 3,
      'Haut Bivoine': 2, 'zintox': 1, 'kepotx': 1}

cles = ['r', 'p', 'pts', 'c', 'leg', 'dep', 'acq', 'pr', 'pe', 'as', 'asg', 'ea', 'de', 'deg', 'ed',
        'bo', 'boc', 're', 'dons', 'jj', 'ba', 'ci', 'cin', 'bou', 'boun', 'dist', 'k']
joueurs = []
for l in open(os.path.join(ICI, 'stats.txt'), encoding='utf-8'):
    l = l.rstrip('\n')
    if not l:
        continue
    f = l.split('|')
    assert len(f) == len(cles), (len(f), l)
    j = {}
    for k, v in zip(cles, f):
        if k in ('p', 'ci', 'bou'):
            j[k] = v
        elif k == 'dist':
            j[k] = v.split() if v else []
        elif k == 'k':
            j[k] = [int(x) for x in v.split(',')]
        else:
            j[k] = int(v)
    assert len(j['k']) == 21, j['p']
    j['k'].append(j['c'])          # 22e point = la clôture (10 h 12)
    j['ec'] = EC.get(j['p'], 0)
    del j['re']
    joueurs.append(j)
assert len(joueurs) == 60

data = json.dumps({'joueurs': joueurs}, ensure_ascii=False, separators=(',', ':'))
page = open(os.path.join(ICI, '..', 'bilan-s2', 'page.html'), encoding='utf-8').read()

def rep(a, b, n=1):
    global page
    assert page.count(a) == n, (page.count(a), a[:80])
    page = page.replace(a, b)

# en-tête et textes
rep('<title>Bilan de la saison 2 — TerraFront</title>', '<title>Bilan de la saison 3 — TerraFront</title>')
rep('Le bilan de la saison 2 de TerraFront', 'Le bilan de la saison 3 de TerraFront')
rep('Jouer à la saison 3</a>', 'Jouer à la saison 4</a>')
rep('<p class="sur">Saison 2 · terminée</p>', '<p class="sur">Saison 3 · terminée</p>')
rep('Du 25 octobre au 22 novembre 2026 · 101 joueurs au palmarès', 'Du 22 novembre au 13 décembre 2026 · 60 joueurs au palmarès')
rep("<p>Chiffres arrêtés à la clôture, le 22 novembre à 10 h 03. Ne sont classés que les joueurs du palmarès.</p>",
    "<p>Chiffres arrêtés à la clôture, le 13 décembre à 10 h 12. Ne sont classés que les joueurs du palmarès.</p>")
rep("<p>Les assauts et l'énergie ne sont comptés que depuis le 3 novembre : avant, le jeu ne les enregistrait pas.</p>",
    "<p>« Sièges » : sièges lancés pendant la saison (ceux fermés par la clôture ne comptent pas). « Défenses réussies » : sièges lancés contre toi qui ont échoué (abandonnés, tombés ou libérés).</p>")
rep("celles prises à un autre joueur, ou perdues face à un autre joueur.", "celles prises à un autre joueur par un siège, ou perdues face à un autre joueur.")

# les 22 points de la courbe : fins de journée du 22/11 au 12/12, puis la clôture
rep("// dates des 29 points : fin des journées du 25/10 au 21/11, puis la clôture", "// dates des 22 points : fin des journées du 22/11 au 12/12, puis la clôture")
rep("for(let i = 0; i < 28; i++){ const d = new Date(Date.UTC(2026, 9, 25 + i));", "for(let i = 0; i < 21; i++){ const d = new Date(Date.UTC(2026, 10, 22 + i));")
rep("JOURS.push('22/11');", "JOURS.push('13/12');")
rep("i === 28 ? 'Clôture, 22/11 à 10 h 03'", "i === 21 ? 'Clôture, 13/12 à 10 h 12'")
rep("const x = i => m.l + iw * i / 28;", "const x = i => m.l + iw * i / 21;")
rep("[0, 7, 14, 21, 28].forEach(i => {", "[0, 7, 14, 21].forEach(i => {")
rep("text-anchor=\"${i === 28 ? 'end'", "text-anchor=\"${i === 21 ? 'end'")
rep("y(e.j.k[28])", "y(e.j.k[21])")
rep("Math.min(28, Math.round((sx - m.l) / iw * 28))", "Math.min(21, Math.round((sx - m.l) / iw * 21))")

# catégories
rep("{k:'as', l:'Assauts', u:'assauts', note:'Assauts lancés depuis le 3 novembre.'},", "{k:'as', l:'Sièges', u:'sièges', note:'Sièges lancés pendant la saison.'},")
rep("  {k:'taux', l:'Réussite', u:'%', note:'Part des assauts gagnés, pour les joueurs qui en ont lancé au moins 500.', dec:true},\n", "")
rep("{k:'en', l:'Énergie', u:'⚡', note:\"Énergie dépensée en assauts et en défenses, depuis le 3 novembre.\"},", "{k:'en', l:'Énergie', u:'⚡', note:\"Énergie dépensée en sièges et en défenses.\"},")
rep("{k:'deg', l:'Défenses', u:'réussies', note:'Défenses réussies.'},", "{k:'deg', l:'Défenses', u:'réussies', note:'Sièges lancés contre eux qui ont échoué.'},")
rep("{k:'re', l:'Rébellions', u:'rébellions', note:'Rébellions financées.'},", "{k:'dons', l:'Lingots au clan', u:'lingots', note:'Lingots donnés au coffre de leur clan.'},")
rep("note:'Départements où ils tenaient au moins une commune à la clôture.'}", "note:'Départements, cantons et provinces où ils tenaient au moins une commune à la clôture.'}")

# fiche du joueur
rep("${tuile('Assauts', fmt(j.as), 'as', j.as ? taux + ' % gagnés' : '')}", "${tuile('Sièges', fmt(j.as), 'as', j.as ? taux + ' % gagnés' : '')}")
rep("${tuile('Rébellions', fmt(j.re), 're')}", "${tuile('Lingots au clan', fmt(j.dons), 'dons')}")
rep("${tuile('Jours joués', j.jj + ' / 29', null)}", "${tuile('Jours joués', j.jj + ' / 22', null)}")

# la saison en chiffres
rep("[fmt(s('as')), 'assauts lancés (depuis le 3/11)'],", "[fmt(s('as')), 'sièges lancés'],")
rep("[fmt(s('en')), 'énergie dépensée (depuis le 3/11)'],", "[fmt(s('en')), 'énergie dépensée'],")
rep("[fmt(s('re')), 'rébellions financées'],", "[fmt(s('dons')), 'lingots donnés aux clans'],")

# distinctions et noms (cantons, provinces, régions de la saison 3)
rep("'geographe':'Géographe','cible':'Cible','flair':'Flair','eclair':'Éclair','batisseur':'Bâtisseur','navigateur':'Navigateur','rempart':'Rempart'};",
    "'geographe':'Géographe','cible':'Cible','flair':'Flair','eclair':'Éclair','batisseur':'Bâtisseur','navigateur':'Navigateur','rempart':'Rempart',\n"
    "  'mecene':'Mécène','assiegeant':'🚩 Assiégeant de la saison 3'};\n"
    "Object.assign(DEP, " + json.dumps({
        "AG":"Argovie","AI":"Appenzell Rh.-Int.","AR":"Appenzell Rh.-Ext.","BE":"Berne","BL":"Bâle-Campagne","BS":"Bâle-Ville","FR":"Fribourg","GE":"Genève","GL":"Glaris","GR":"Grisons","JU":"Jura (canton)","LU":"Lucerne","NE":"Neuchâtel","NW":"Nidwald","OW":"Obwald","SG":"Saint-Gall","SH":"Schaffhouse","SO":"Soleure","SZ":"Schwytz","TG":"Thurgovie","TI":"Tessin","UR":"Uri","VD":"Vaud","VS":"Valais","ZG":"Zoug","ZH":"Zurich",
        "VAN":"Anvers","VBR":"Brabant flamand","WBR":"Brabant wallon","VWV":"Flandre-Occidentale","VOV":"Flandre-Orientale","WHT":"Hainaut","WLG":"Liège","VLI":"Limbourg","WLX":"Luxembourg belge","WNA":"Namur","BRU":"Bruxelles-Capitale",
        "LCA":"Capellen","LCL":"Clervaux","LDI":"Diekirch","LEC":"Echternach","LES":"Esch-sur-Alzette","LGR":"Grevenmacher","LLU":"Luxembourg (canton)","LME":"Mersch","LRE":"Redange","LRM":"Remich","LVI":"Vianden","LWI":"Wiltz",
        "E01":"Alava","E02":"Albacete","E03":"Alicante","E04":"Almería","E05":"Ávila","E06":"Badajoz","E07":"Îles Baléares","E08":"Barcelone","E09":"Burgos","E10":"Cáceres","E11":"Cadix","E12":"Castellón","E13":"Ciudad Real","E14":"Cordoue","E15":"La Corogne","E16":"Cuenca","E17":"Gérone","E18":"Grenade","E19":"Guadalajara","E20":"Guipuscoa","E21":"Huelva","E22":"Huesca","E23":"Jaén","E24":"León","E25":"Lérida","E26":"La Rioja","E27":"Lugo","E28":"Madrid","E29":"Malaga","E30":"Murcie","E31":"Navarre","E32":"Ourense","E33":"Asturies","E34":"Palencia","E35":"Las Palmas","E36":"Pontevedra","E37":"Salamanque","E38":"Santa Cruz de Tenerife","E39":"Cantabrie","E40":"Ségovie","E41":"Séville","E42":"Soria","E43":"Tarragone","E44":"Teruel","E45":"Tolède","E46":"Valence","E47":"Valladolid","E48":"Biscaye","E49":"Zamora","E50":"Saragosse","E51":"Ceuta","E52":"Melilla","AND":"Andorre","MCO":"Monaco"}, ensure_ascii=False) + ");\n"
    "Object.assign(REG, " + json.dumps({
        "andalousie":"Andalousie","andorre":"Andorre","aragon":"Aragon","asturies":"Asturies","auvergne-rhone-alpes":"Auvergne-Rhône-Alpes","belgique":"Belgique","bourgogne-franche-comte":"Bourgogne-Franche-Comté","bretagne":"Bretagne","canaries":"Canaries","cantabrie":"Cantabrie","castille-la-manche":"Castille-La Manche","catalogne":"Catalogne","centre-val-de-loire":"Centre-Val de Loire","ceuta":"Ceuta","communaute-de-madrid":"Communauté de Madrid","communaute-valencienne":"Communauté valencienne","corse":"Corse","estremadure":"Estrémadure","galice":"Galice","ile-de-france":"Île-de-France","iles-baleares":"Îles Baléares","la-rioja":"La Rioja","luxembourg":"Luxembourg","melilla":"Melilla","monaco":"Monaco","navarre":"Navarre","normandie":"Normandie","nouvelle-aquitaine":"Nouvelle-Aquitaine","occitanie":"Occitanie","pays-basque":"Pays basque","provence-alpes-cote-d-azur":"Provence-Alpes-Côte d'Azur","region-de-murcie":"Région de Murcie","suisse":"Suisse"}, ensure_ascii=False) + ");")
# l'ordre : DEP et REG doivent exister avant ce bloc (vérifié par le test)

assert page.count('__DATA__') == 1 and page.count('__POLICES__') == 1
page = page.replace('__DATA__', data).replace('__POLICES__', polices)
open(sortie, 'w', encoding='utf-8').write(page)
print('ok', sortie, len(page), 'octets')
