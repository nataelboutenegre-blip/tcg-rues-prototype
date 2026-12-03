#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TerraFront — saison 4 : Saint-Marin, Vatican, Liechtenstein, Malte — population, nom français, article et photo (Wikidata, CC0).

  Lit les identifiants Wikidata des 89 communes dans le fichier déjà téléchargé (osm--micro-etats-s4.json),
  puis demande leurs fiches à Wikidata, par paquets de 40.

  N'ÉCRIT RIEN dans la base et ne touche pas au jeu. Sortie : _donnees/micro-etats/brut/wikidata-micro-etats-s4.json
  Lancement : python3 _donnees/micro-etats/telecharger-micro-etats-s4-wikidata.py   (moins d'une minute)
"""
import json, os, sys, time, urllib.parse, urllib.request

ICI = os.path.dirname(os.path.abspath(__file__))
BRUT = os.path.join(ICI, "brut")


def main():
    osm = os.path.join(BRUT, "osm--micro-etats-s4.json")
    if not os.path.exists(osm):
        sys.exit("Il manque %s : lance d'abord telecharger-micro-etats-s4.py" % osm)
    qids = []
    for e in json.load(open(osm, encoding="utf-8"))["elements"]:
        t = e.get("tags", {})
        if e.get("type") != "relation" or not t.get("wikidata"): continue
        if t.get("admin_level") == "8" or (t.get("admin_level") == "2" and t.get("ISO3166-1") == "VA"):
            qids.append(t["wikidata"])
    print("   %d communes" % len(qids))
    fiches = {}
    for i in range(0, len(qids), 40):
        lot = qids[i:i + 40]
        url = "https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode({
            "action": "wbgetentities", "ids": "|".join(lot), "props": "labels|claims|sitelinks",
            "languages": "fr|en|it|de|mt", "sitefilter": "frwiki", "format": "json"})
        for essai in range(4):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "TerraFront/1.0 (contact@terrafront.fr)"})
                rep = json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8"))
                break
            except Exception as ex:
                print("   ! %s (nouvel essai)" % ex); time.sleep(5)
        else:
            sys.exit("Wikidata ne répond pas : relance dans quelques minutes.")
        for q, ent in rep.get("entities", {}).items():
            cl = ent.get("claims", {})
            garder = {p: cl[p] for p in ("P1082", "P18", "P625", "P300", "P131", "P17") if p in cl}
            fiches[q] = {"labels": ent.get("labels", {}), "sitelinks": ent.get("sitelinks", {}), "claims": garder}
        print("   %d / %d" % (len(fiches), len(qids)))
        time.sleep(1)
    cible = os.path.join(BRUT, "wikidata-micro-etats-s4.json")
    with open(cible + ".partiel", "w", encoding="utf-8") as fh:
        json.dump(fiches, fh, ensure_ascii=False)
    os.replace(cible + ".partiel", cible)
    sans = [q for q, f in fiches.items() if "P1082" not in f["claims"]]
    print("\nFini : _donnees/micro-etats/brut/wikidata-micro-etats-s4.json (%d fiches, %d sans population). Dis-le à Claude." % (len(fiches), len(sans)))


if __name__ == "__main__":
    main()
