#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TerraFront — saison 4 : l'inventaire des lieux célèbres des nouveaux pays (monuments et grands chantiers).

  Même mesure que pour la France : le nombre de versions linguistiques de la page Wikipédia du lieu.
  Pour chaque pays, on demande à Wikidata tous les lieux qui ont des coordonnées et au moins 12 langues,
  avec leur type et leur image. Le tri (communes, rivières, clubs de foot… à écarter), le rattachement
  à la bonne commune (par les coordonnées) et le choix se font après, chez Claude, à partir de ces fichiers.

  Pays : Italie, Allemagne, Pays-Bas, Portugal, Espagne (qui n'a pas encore de monuments), Saint-Marin,
  Vatican, Liechtenstein, Malte, Andorre, Monaco.

  NE TÉLÉCHARGE AUCUNE IMAGE, N'ÉCRIT RIEN dans la base, ne touche pas au jeu.
  Sortie : _donnees/monuments-s4/brut/<pays>.json
  Lancement : python3 _donnees/monuments-s4/telecharger-monuments-s4.py      (10 à 30 minutes)
  Reprenable : un pays déjà fini n'est pas refait ; relancer la même commande reprend là où ça s'est arrêté.
"""
import json, os, sys, time, urllib.parse, urllib.request

ICI = os.path.dirname(os.path.abspath(__file__))
BRUT = os.path.join(ICI, "brut")
UA = "TerraFront/1.0 (https://terrafront.fr; contact@terrafront.fr) python-urllib"
WDQS = "https://query.wikidata.org/sparql"
PAYS = [("vatican", "Q237"), ("saint-marin", "Q238"), ("liechtenstein", "Q347"), ("monaco", "Q235"), ("andorre", "Q228"),
        ("malte", "Q233"), ("portugal", "Q45"), ("pays-bas", "Q55"), ("italie", "Q38"), ("espagne", "Q29"), ("allemagne", "Q183")]
MINI, MAXI = 12, 400

# Les lieux d'un pays dont le nombre de langues est dans [bas, haut[. La ligne « rangeSafe » fait partir Wikidata
# du nombre de langues (peu de lieux) et non du pays (des millions de fiches) : sans elle, la requête n'aboutit pas.
REQUETE = """
SELECT ?item ?langues ?coord ?type ?image ?fr ?en WHERE {
  ?item wikibase:sitelinks ?langues . hint:Prior hint:rangeSafe true .
  FILTER(?langues >= %d && ?langues < %d)
  ?item wdt:P17 wd:%s .
  ?item wdt:P625 ?coord .
  OPTIONAL { ?item wdt:P31 ?type }
  OPTIONAL { ?item wdt:P18 ?image }
  OPTIONAL { ?item rdfs:label ?fr FILTER(LANG(?fr) = "fr") }
  OPTIONAL { ?item rdfs:label ?en FILTER(LANG(?en) = "en") }
}
"""
TYPES = """
SELECT ?t ?fr ?en WHERE {
  VALUES ?t { %s }
  OPTIONAL { ?t rdfs:label ?fr FILTER(LANG(?fr) = "fr") }
  OPTIONAL { ?t rdfs:label ?en FILTER(LANG(?en) = "en") }
}
"""


def sparql(requete, attente=75):
    url = WDQS + "?" + urllib.parse.urlencode({"query": requete, "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/sparql-results+json"})
    with urllib.request.urlopen(req, timeout=attente) as r:
        return json.loads(r.read().decode("utf-8"))["results"]["bindings"]


def tranche(qid, bas, haut, rates):
    """Les lignes de [bas, haut[ ; si Wikidata n'y arrive pas, on coupe la tranche en deux."""
    for essai in (1, 2):
        try:
            lignes = sparql(REQUETE % (bas, haut, qid))
            time.sleep(1.5)
            return lignes
        except Exception as ex:
            print("      ! %d à %d : %s" % (bas, haut - 1, str(ex)[:80]))
            time.sleep(8 * essai)
    if haut - bas <= 1:
        rates.append(bas)
        return []
    milieu = (bas + haut) // 2
    return tranche(qid, bas, milieu, rates) + tranche(qid, milieu, haut, rates)


def main():
    os.makedirs(BRUT, exist_ok=True)
    for nom, qid in PAYS:
        cible = os.path.join(BRUT, nom + ".json")
        if os.path.exists(cible):
            print("%-14s déjà fait" % nom)
            continue
        print("%-14s …" % nom)
        rates, lieux = [], {}
        for bas, haut in ((60, MAXI), (40, 60), (30, 40), (24, 30), (20, 24), (17, 20), (15, 17), (14, 15), (13, 14), (12, 13)):
            for b in tranche(qid, bas, haut, rates):
                q = b["item"]["value"].rsplit("/", 1)[-1]
                l = lieux.setdefault(q, {"q": q, "langues": int(b["langues"]["value"]), "coord": b["coord"]["value"], "types": [],
                                         "image": "", "fr": b.get("fr", {}).get("value", ""), "en": b.get("en", {}).get("value", "")})
                if b.get("type"):
                    t = b["type"]["value"].rsplit("/", 1)[-1]
                    if t not in l["types"]: l["types"].append(t)
                if b.get("image") and not l["image"]:
                    l["image"] = urllib.parse.unquote(b["image"]["value"].rsplit("/", 1)[-1])
            print("      %3d langues et plus : %d lieux" % (bas, len(lieux)))
        # le nom des types (château, cathédrale, commune…), pour le tri
        types, noms = sorted({t for l in lieux.values() for t in l["types"]}), {}
        for i in range(0, len(types), 150):
            try:
                for b in sparql(TYPES % " ".join("wd:" + t for t in types[i:i + 150])):
                    noms[b["t"]["value"].rsplit("/", 1)[-1]] = b.get("fr", {}).get("value") or b.get("en", {}).get("value") or ""
                time.sleep(1)
            except Exception as ex:
                print("      ! noms de types : %s" % str(ex)[:80])
        with open(cible + ".partiel", "w", encoding="utf-8") as fh:
            json.dump({"pays": nom, "qid": qid, "tranches_ratees": rates, "types": noms, "lieux": list(lieux.values())}, fh, ensure_ascii=False)
        if rates:
            print("   ! tranches non obtenues (nombre de langues) : %s — le fichier est gardé sous %s.partiel, relance plus tard" % (rates, nom + ".json"))
        else:
            os.replace(cible + ".partiel", cible)
            print("   %d lieux, %.1f Mo" % (len(lieux), os.path.getsize(cible) / 1e6))
    faits = [n for n, _ in PAYS if os.path.exists(os.path.join(BRUT, n + ".json"))]
    print("\nFini : %d pays sur %d dans _donnees/monuments-s4/brut/. Dis-le à Claude." % (len(faits), len(PAYS)))


if __name__ == "__main__":
    main()
