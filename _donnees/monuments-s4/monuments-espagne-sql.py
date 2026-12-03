# Monuments d'Espagne, d'Andorre et de Monaco : de la liste des candidats (monuments-s4-candidats.csv, 20 langues et plus) au SQL.
# Décidé par Nataël le 03/12/2026 : l'Espagne entre tout de suite, sans attendre la saison 4.
# Retouches à la main : noms français, dessins corrigés, quelques monuments imposés, lieux non constructibles (grottes, art rupestre)
# et futures merveilles (Sagrada Família, Alhambra) laissés hors des grands chantiers.
# Usage : python3 monuments-espagne-sql.py <dossier brut>   → _sql/s3-103-monuments-espagne.sql
import csv, json, os, re, sys
ICI = os.path.dirname(os.path.abspath(__file__)); BRUT = sys.argv[1]
L = [x for x in csv.DictReader(open(os.path.join(ICI, 'monuments-s4-candidats.csv'), encoding='utf-8')) if x['pays'] in ('ES', 'AD', 'MC') and int(x['langues']) >= 20]
brut = {}
for p in ('espagne', 'andorre', 'monaco'):
    for l in json.load(open(os.path.join(BRUT, p + '.json'), encoding='utf-8'))['lieux']: brut[l['q']] = l
# le monument imposé d'une commune (identifiant Wikidata)
IMPOSES = {'ES08127': 'Q771935',    # Monistrol de Montserrat : l'abbaye plutôt que la statue de la Vierge
           'ES06083': 'Q2700544',   # Mérida : le théâtre romain plutôt que « Augusta Emerita »
           'AD07': 'Q1046548'}      # Andorre-la-Vieille : la Casa de la Vall plutôt que la bibliothèque nationale
NOMS = {'ES29067': 'cathédrale de Malaga', 'ES23050': 'cathédrale de Jaén', 'ES11012': 'cathédrale de Cadix', 'ES04013': "Alcazaba d'Almería",
        'ES29084': 'Puente Nuevo de Ronda', 'ES08127': 'abbaye de Montserrat', 'AD07': 'Casa de la Vall', 'MC00': 'palais princier de Monaco',
        'ES10087': 'monastère royal de Guadalupe', 'ES28131': "monastère de l'Escurial", 'ES26130': 'monastère de San Millán de la Cogolla',
        'ES33044': 'église Santa María del Naranco', 'ES15030': "tour d'Hercule", 'ES27019': 'basilique Saint-Martin de Mondoñedo',
        'ES46250': 'Cité des arts et des sciences', 'ES38038': 'auditorium de Tenerife', 'ES38020': 'pyramides de Güímar'}
DESSINS = {'ES22149': 'fort', 'ES09358': 'abbaye', 'ES50297': 'cathedrale', 'ES28131': 'abbaye', 'ES08127': 'abbaye', 'ES06083': 'antique', 'AD07': 'palais',
           'ES29084': 'edifice', 'ES48078': 'edifice'}
SANS_CHANTIER = {'ES39076': 'grotte ornée', 'ES07033': 'grotte', 'ES37096': 'art rupestre',      # pas des bâtiments
                 'ES08019': 'future merveille', 'ES18087': 'future merveille'}                     # dessin à faire
TYPES = [('cathédrale', 'cathédrale'), ('mosquée-cathédrale', 'cathédrale'), ('basilique', 'basilique'), ('église', 'église'), ('monastère', 'monastère'), ('abbaye', 'abbaye'),
         ('palais', 'palais'), ('musée', 'musée'), ('théâtre-musée', 'musée'), ('aqueduc', 'aqueduc romain'), ('pont', 'pont'), ('puente', 'pont'), ('château', 'château fort'),
         ('muraille', 'muraille'), ('alcazaba', 'forteresse'), ('tour', 'phare romain'), ('grotte', 'grotte'), ('dolmen', 'dolmen'), ('théâtre', 'théâtre romain'),
         ('pyramides', 'site archéologique'), ('cité', 'complexe culturel'), ('auditorium', 'auditorium'), ('centre', 'centre culturel'), ('casa', 'ancien parlement')]
PAR_DEFAUT = {'ES37274': 'cathédrale', 'ES39076': 'grotte ornée', 'ES08019': 'basilique', 'ES18087': 'palais fortifié', 'ES41089': 'site antique', 'ES17062': 'site antique', 'ES37096': 'art rupestre'}
def q(s): return "'" + str(s).replace("'", "''") + "'"
lignes, chantiers = [], []
for x in L:
    code = x['code']
    if code in IMPOSES:
        l = brut[IMPOSES[code]]; x = dict(x, monument=l['fr'] or l['en'], langues=l['langues'], image=l['image'], wikidata=l['q'])
    nom = NOMS.get(code, x['monument'])
    nom = nom[0].lower() + nom[1:] if re.match(r'^(Tour|Château|Cathédrale|Palais|Musée|Abbaye|Observatoire|Bibliothèque) ', nom) else nom
    typ = PAR_DEFAUT.get(code) or next((t for k, t in TYPES if nom.lower().startswith(k)), None) or 'monument'
    n = int(x['langues']); dessin = DESSINS.get(code, x['dessin'])
    lignes.append((code, nom, typ, n, x['image'], x['wikidata']))
    if code not in SANS_CHANTIER:
        chantiers.append((code, dessin, 'grand' if n >= 45 else 'moyen' if n >= 30 else 'petit'))
with open(os.path.join(ICI, '..', '..', '_sql', 's3-103-monuments-espagne.sql'), 'w', encoding='utf-8') as fh:
    fh.write("""-- s3-103 : les monuments d'Espagne, d'Andorre et de Monaco (décidé par Nataël le 03/12/2026).
-- %d monuments (un par commune, 20 langues et plus sur Wikipédia), dont %d dans les grands chantiers.
-- Hors chantiers : la grotte d'Altamira, les grottes du Drach, Siega Verde (pas des bâtiments) ; la Sagrada Família et l'Alhambra
-- (futures merveilles, dessin à faire). Les photos viennent ensuite : python3 _sql/monuments-2-images.py (Nataël, avec sa clé).
-- Écrit par _donnees/monuments-s4/monuments-espagne-sql.py. Peut être relancé sans dégât (on conflict do nothing).
begin;

insert into public.monuments (commune_code, nom, type, langues, image, wikidata) values
%s
on conflict (commune_code) do nothing;

insert into public.chantiers_monuments (commune_code, dessin, taille) values
%s
on conflict (commune_code) do nothing;

commit;
""" % (len(lignes), len(chantiers),
       ',\n'.join('  (%s, %s, %s, %d, %s, %s)' % (q(a), q(b), q(c), d, q(e), q(f)) for a, b, c, d, e, f in lignes),
       ',\n'.join('  (%s, %s, %s)' % (q(a), q(b), q(c)) for a, b, c in chantiers)))
print(len(lignes), 'monuments,', len(chantiers), 'chantiers')
for l in lignes: print('  ', l[3], l[0], '|', l[1], '|', l[2])
