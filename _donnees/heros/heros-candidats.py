#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TerraFront — saison 4 : les Héros (décision de Nataël, 12/12/2026 : « ok lets go »).
Événement de la 2e semaine : 100 héros, sortis par vagues de 10 par semaine ; une
commune « héros » donne +5 % aux sièges à moins de 20 km, en attaque seulement,
tant qu'on la tient ; deux héros proches ne s'additionnent pas. Uniquement des
personnes mortes depuis longtemps (avant 1926), pas de portrait sous droits.

CE QUE FAIT CE SCRIPT (étape 1 : les candidats)
  Il demande à Wikidata, pour chaque commune du jeu (14 pays), les personnes nées
  dans cette commune, mortes avant 1926, avec au moins 25 articles Wikipédia
  (signe de notoriété). Il écrit _prochain-patch/heros/candidats.csv :
  commune, personne, dates, métier, nombre d'articles, description.
  Claude fait ensuite une liste de 100 à valider (répartis sur la carte, variés,
  sans figure qui fâche), puis l'aperçu.

  - France : les communes sont retrouvées par leur code INSEE (Wikidata, P374).
  - Autres pays : par le numéro Wikidata des fichiers _donnees/<pays>/jeu/communes-*.csv.

Il n'écrit rien en base et ne touche pas au jeu. Aucune clé nécessaire.

USAGE
    cd ~/Code/tcg-rues-prototype && python3 _donnees/heros/heros-candidats.py
  Environ 15 à 25 minutes (Wikidata répond lentement). Rejouable : les paquets
  déjà faits sont gardés dans _prochain-patch/heros/faits/.
"""

import csv, glob, json, os, sys, time
import urllib.parse, urllib.request, urllib.error

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
SORTIE = os.path.join(RACINE, "_prochain-patch", "heros")
FAITS = os.path.join(SORTIE, "faits")
SPARQL = "https://query.wikidata.org/sparql"
UA = "TerraFront/1.0 (https://terrafront.fr; contact@terrafront.fr) heros-candidats"
PAQUET = 250              # communes par requête
MORT_AVANT = "1926-01-01"
ARTICLES_MIN = 25
FICHIERS = ["italie/jeu/communes-italie.csv", "allemagne/jeu/communes-allemagne.csv", "espagne/jeu/communes-espagne.csv",
            "pays-bas/jeu/communes-pays-bas.csv", "portugal/jeu/communes-portugal.csv", "luxembourg/jeu/communes-luxembourg.csv",
            "belgique/jeu/communes-belgique.csv", "suisse/jeu/communes-suisse.csv",
            "micro-etats/jeu/communes-micro-etats-s4.csv", "micro-etats/jeu/communes-andorre-monaco.csv"]


def sparql(requete, essais=5):
    corps = urllib.parse.urlencode({"query": requete, "format": "json"}).encode("utf-8")
    for n in range(1, essais + 1):
        try:
            req = urllib.request.Request(SPARQL, data=corps, headers={
                "User-Agent": UA, "Accept": "application/sparql-results+json",
                "Content-Type": "application/x-www-form-urlencoded"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8"))["results"]["bindings"]
        except urllib.error.HTTPError as e:
            attente = 60 if e.code == 429 else 5 * n
            print("      Wikidata : erreur %s, nouvel essai dans %d s" % (e.code, attente))
            if n == essais:
                raise
            time.sleep(attente)
        except Exception as e:
            print("      Wikidata : %s, nouvel essai" % e)
            if n == essais:
                raise
            time.sleep(5 * n)


def communes_france():
    """code INSEE -> numéro Wikidata (une seule requête)."""
    print("France : les communes par leur code INSEE…")
    lignes = sparql("""SELECT ?c ?insee WHERE { ?c wdt:P374 ?insee . FILTER NOT EXISTS { ?c wdt:P576 ?fin . } }""")
    out = {}
    for l in lignes:
        out.setdefault(l["insee"]["value"], l["c"]["value"].rsplit("/", 1)[1])
    print("  %d communes françaises trouvées dans Wikidata." % len(out))
    return out


def main():
    os.makedirs(FAITS, exist_ok=True)
    par_qid = {}                                   # numéro Wikidata -> code de la commune dans le jeu
    for f in FICHIERS:
        for c in csv.DictReader(open(os.path.join(RACINE, "_donnees", f), encoding="utf-8")):
            if c.get("wikidata"):
                par_qid.setdefault(c["wikidata"], c["code"])
    for insee, q in communes_france().items():
        par_qid.setdefault(q, insee)
    qids = sorted(par_qid)
    print("%d communes à interroger, par paquets de %d." % (len(qids), PAQUET))

    for i in range(0, len(qids), PAQUET):
        fait = os.path.join(FAITS, "%05d.json" % (i // PAQUET))
        if os.path.exists(fait):
            continue
        valeurs = " ".join("wd:" + q for q in qids[i:i + PAQUET])
        req = """
SELECT ?lieu ?p ?pLabel ?pDescription ?naissance ?mort ?articles (GROUP_CONCAT(DISTINCT ?metierL; separator=", ") AS ?metiers) WHERE {
  VALUES ?lieu { %s }
  ?p wdt:P19 ?lieu ; wdt:P31 wd:Q5 ; wdt:P570 ?mort ; wikibase:sitelinks ?articles .
  FILTER(?mort < "%sT00:00:00Z"^^xsd:dateTime && ?articles >= %d)
  OPTIONAL { ?p wdt:P569 ?naissance . }
  OPTIONAL { ?p wdt:P106 ?metier . ?metier rdfs:label ?metierL . FILTER(LANG(?metierL) = "fr") }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "fr,en,it,de,es,nl,pt". }
} GROUP BY ?lieu ?p ?pLabel ?pDescription ?naissance ?mort ?articles""" % (valeurs, MORT_AVANT, ARTICLES_MIN)
        lignes = sparql(req)
        json.dump(lignes, open(fait, "w", encoding="utf-8"), ensure_ascii=False)
        print("  paquet %d / %d : %d personnes" % (i // PAQUET + 1, (len(qids) + PAQUET - 1) // PAQUET, len(lignes)))
        time.sleep(1.5)

    vues, out = set(), []
    for fait in sorted(glob.glob(os.path.join(FAITS, "*.json"))):
        for l in json.load(open(fait, encoding="utf-8")):
            q = l["p"]["value"].rsplit("/", 1)[1]
            if q in vues:
                continue
            vues.add(q)
            lieu = l["lieu"]["value"].rsplit("/", 1)[1]
            v = lambda k: (l.get(k) or {}).get("value", "")
            out.append([par_qid.get(lieu, ""), lieu, q, v("pLabel"), v("naissance")[:4], v("mort")[:4], v("articles"),
                        v("metiers"), v("pDescription")])
    out.sort(key=lambda r: -int(r[6] or 0))
    with open(os.path.join(SORTIE, "candidats.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["code_commune", "wikidata_commune", "wikidata", "nom", "naissance", "mort", "articles", "metiers", "description"])
        w.writerows(out)
    print("\nFini : %d candidats dans _prochain-patch/heros/candidats.csv." % len(out))
    print("Dis à Claude que c'est prêt (il lira le fichier par le Mac).")


if __name__ == "__main__":
    main()
