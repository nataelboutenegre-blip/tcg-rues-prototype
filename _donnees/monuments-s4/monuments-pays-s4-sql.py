# Monuments d'Italie, d'Allemagne, des Pays-Bas, du Portugal et des micro-États (saison 4) : de la liste proposée
# (monuments-s4-proposes.csv, 20 langues et plus) au SQL du jour J, à lancer APRÈS s4-2 (les communes doivent exister).
# Même méthode que l'Espagne (monuments-espagne-sql.py) : noms français retouchés, dessins corrigés, lieux qui ne sont pas
# des bâtiments et futures merveilles laissés hors des grands chantiers, deux fiches administratives écartées.
# Usage : python3 monuments-pays-s4-sql.py   → _sql/s4-7-monuments-pays.sql
import csv, os, re
ICI = os.path.dirname(os.path.abspath(__file__))
L = [x for x in csv.DictReader(open(os.path.join(ICI, 'monuments-s4-proposes.csv'), encoding='utf-8')) if x['pays'] not in ('ES', 'AD', 'MC')]
ECARTES = {'DE06414000': "Office fédéral de la statistique (Wiesbaden) : un bâtiment administratif",
           'DE05314000': 'Fondation Friedrich-Ebert (Bonn) : une fondation, pas un monument'}
NOMS = {'IT052032': 'cathédrale de Sienne', 'IT013075': 'cathédrale de Côme', 'DE07318000': 'cathédrale de Spire',
        'DE15003000': 'cathédrale de Magdebourg', 'DE06431016': 'abbaye de Lorsch', 'PT1004': 'monastère de Batalha',
        'PT1109': 'palais national de Mafra', 'PT0914': "sites d'art rupestre de la vallée de Côa", 'MT59': 'temples de Tarxien',
        'MT44': 'temples de Mnajdra', 'MT31': "temples de Ta' Ħaġrat", 'MT61': 'temples de Ġgantija', 'IT001272': 'palais royal de Turin',
        'DE09461000': 'cathédrale de Bamberg', 'IT038008': 'cathédrale de Ferrare', 'IT087015': 'cathédrale de Catane',
        'DE09362000': 'cathédrale de Ratisbonne', 'NL0344': "cathédrale Saint-Martin d'Utrecht", 'IT056050': 'nécropoles de Tarquinia', 'DE08111000': 'vieux château de Stuttgart'}
DESSINS = {'IT056050': 'antique', 'IT037006': 'edifice', 'PT1111': 'palais', 'PT1109': 'palais', 'IT001292': 'palais', 'DE03153017': 'edifice',
           'DE03103000': 'edifice', 'MT50': 'phare', 'IT024116': 'palais', 'IT024053': 'palais', 'IT020030': 'palais', 'NL1940': 'edifice',
           'NL1949': 'edifice', 'NL0479': 'edifice', 'IT016024': 'palais'}
SANS_CHANTIER = {'PT0914': 'art rupestre', 'DE08128138': 'frontière romaine', 'DE09676169': 'frontière romaine',   # pas des bâtiments
                 'IT058091': 'future merveille', 'VA00': 'future merveille', 'IT050026': 'future merveille', 'DE09777169': 'future merveille',
                 'DE05315000': 'future merveille', 'DE11000000': 'future merveille', 'PT1106': 'future merveille', 'NL0363': 'future merveille'}
TYPES = [('palazzo', 'palais'), ('vieux château', 'château'), ('cathédrale', 'cathédrale'), ('co-cathédrale', 'cathédrale'), ('dôme', 'cathédrale'), ('basilique', 'basilique'), ('église', 'église'),
         ('nieuwe kerk', 'église'), ('frauenkirche', 'église'), ('temple malatesta', 'église'), ('monastère', 'monastère'), ('abbaye', 'abbaye'),
         ('chartreuse', 'monastère'), ('couvent', 'monastère'), ('sanctuaire', 'sanctuaire'), ('palais', 'palais'), ('résidence', 'palais'),
         ('villa', 'villa'), ('château', 'château'), ('châteaux', 'château'), ('forteresse', 'forteresse'), ('fort', 'fort'), ('citadelle', 'citadelle'),
         ('tour de belém', 'tour fortifiée'), ('tour de pise', 'campanile'), ('tour de dwejra', 'tour de guet'), ('muiderslot', 'château'),
         ('marksburg', 'château'), ('holstentor', 'porte fortifiée'), ('porta nigra', 'porte romaine'), ('porte de brandebourg', 'porte monumentale'),
         ('musée', 'musée'), ('rijksmuseum', 'musée'), ('académie', 'musée'), ('bibliothèque', 'bibliothèque'), ('opéra', 'opéra'), ('teatro', 'opéra'),
         ('elbphilharmonie', 'salle de concert'), ('pont', 'pont'), ('passerelle', 'pont'), ('göltzschtalbrücke', 'viaduc'), ('aqueduc', 'aqueduc'),
         ('arènes', 'amphithéâtre romain'), ('colisée', 'amphithéâtre romain'), ('temples', 'site antique'), ('vallée des temples', 'site antique'),
         ('nécropoles', 'site antique'), ('hypogée', 'site antique'), ('mausolée', 'monument antique'), ('limes', 'frontière romaine'),
         ('sites', 'art rupestre'), ('jardins', 'jardin'), ('bergpark', 'parc'), ('arcades', 'arcades'), ('walhalla', 'mémorial'),
         ('monument', 'mémorial'), ('hermannsdenkmal', 'mémorial'), ('messeturm', 'gratte-ciel'), ('afsluitdijk', 'digue'), ('pont-canal', 'pont-canal'),
         ('mines', 'mine'), ('autostadt', 'site industriel'), ('usine', 'site industriel'), ('station de pompage', 'site industriel'),
         ('planétarium', 'planétarium'), ('zaanse schans', 'village de moulins'), ('pavillon', 'pavillon de chasse'), ('externsteine', 'site naturel sacré'),
         ('su nuraxi', 'site antique'), ('villa romaine', 'site antique'), ('villa d', 'site antique'), ('herculanum', 'site antique'), ('pompéi', 'site antique')]
ANTIQUES = {'Paestum', 'Élée', 'Cumes', 'Sélinonte', 'Ségeste', 'Sybaris', 'Himère', 'Tusculum', 'Camarina', 'Métaponte', 'Héracléa Minoa', 'Vulci',
            'Megara Hyblaea', 'Solonte', 'Naxos', 'Lavinium', 'Tarxien', 'Għar Dalam', 'Castel del Monte'}
MAJ = r'^(Tour|Château|Châteaux|Cathédrale|Palais|Musée|Abbaye|Dôme|Arènes|Hypogée|Forteresse|Bibliothèque|Résidences|Sites|Office) '
def q(s): return "'" + str(s).replace("'", "''") + "'"
lignes, chantiers = [], []
for x in L:
    code = x['code']
    if code in ECARTES: continue
    nom = NOMS.get(code, x['monument'])
    if re.match(MAJ, nom): nom = nom[0].lower() + nom[1:]
    bas = nom.lower()
    typ = ('château' if x['monument'] == 'Castel del Monte' else 'grotte' if 'Dalam' in nom else 'site antique') if x['monument'] in ANTIQUES \
        else next((t for k, t in TYPES if bas.startswith(k)), None) or 'monument'
    n = int(x['langues']); dessin = DESSINS.get(code, x['dessin'])
    lignes.append((code, nom, typ, n, x['image'], x['wikidata']))
    if code not in SANS_CHANTIER:
        chantiers.append((code, dessin, 'grand' if n >= 45 else 'moyen' if n >= 30 else 'petit'))
codes = ', '.join(q(l[0]) for l in lignes)
with open(os.path.join(ICI, '..', '..', '_sql', 's4-7-monuments-pays.sql'), 'w', encoding='utf-8') as fh:
    fh.write("""-- s4-7 : JOUR J (13/12/2026), APRÈS s4-2 : les monuments d'Italie, d'Allemagne, des Pays-Bas, du Portugal, de Saint-Marin,
-- du Vatican, du Liechtenstein et de Malte (décidé par Nataël le 03/12 : « il faudra rajouter les monuments et les chantiers »).
-- %d monuments (un par commune, 20 langues et plus sur Wikipédia), dont %d dans les grands chantiers.
-- Hors chantiers : les 8 futures merveilles (Colisée, basilique Saint-Pierre, tour de Pise, Neuschwanstein, cathédrale de Cologne,
-- porte de Brandebourg, tour de Belém, Rijksmuseum : dessin à faire) et 3 lieux qui ne sont pas des bâtiments (art rupestre de Côa,
-- deux tronçons du limes). Écartés : l'Office fédéral de la statistique (Wiesbaden), la Fondation Friedrich-Ebert (Bonn).
-- Ensuite, les photos : python3 _sql/monuments-2-images.py (Nataël, avec sa clé ; il ne prend que les monuments sans photo).
-- Écrit par _donnees/monuments-s4/monuments-pays-s4-sql.py. Relançable sans dégât (on conflict do nothing).
begin;

do $$
declare n integer;
begin
  select count(*) into n from communes where code in (%s);
  if n <> %d then raise exception 'Il manque %% communes sur %d : lancer d''abord s4-2 (entrée des pays)', %d - n; end if;
end $$;

insert into public.monuments (commune_code, nom, type, langues, image, wikidata) values
%s
on conflict (commune_code) do nothing;

insert into public.chantiers_monuments (commune_code, dessin, taille) values
%s
on conflict (commune_code) do nothing;

commit;

select (select count(*) from monuments) monuments, (select count(*) from chantiers_monuments) chantiers,
       (select count(*) from monuments where photo is null) sans_photo;
""" % (len(lignes), len(chantiers), codes, len(lignes), len(lignes), len(lignes),
       ',\n'.join('  (%s, %s, %s, %d, %s, %s)' % (q(a), q(b), q(c), d, q(e), q(f)) for a, b, c, d, e, f in lignes),
       ',\n'.join('  (%s, %s, %s)' % (q(a), q(b), q(c)) for a, b, c in chantiers)))
print(len(lignes), 'monuments,', len(chantiers), 'chantiers')
import collections
print(collections.Counter(l[2] for l in lignes).most_common())
for l in lignes:
    if l[2] == 'monument': print('  sans type :', l[0], l[1])
