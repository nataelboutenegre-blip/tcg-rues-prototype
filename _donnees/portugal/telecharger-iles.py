#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TerraFront — Portugal : les Açores et Madère (saison 4).

  La CAOP servie par l'API de la DGT ne couvre que le continent. Les 30 municípios des îles
  (19 aux Açores, 11 à Madère) viennent d'OpenStreetMap (ODbL), comme Andorre et Monaco :
  relations « boundary=administrative », admin_level=7, avec leurs chemins (géométrie complète).

  N'ÉCRIT RIEN dans la base et ne touche pas au jeu. Sortie : _donnees/portugal/brut/osm--iles.json
  Lancement : python3 _donnees/portugal/telecharger-iles.py   (1 à 2 minutes)
"""
import json, os, sys, time, urllib.parse, urllib.request

ICI = os.path.dirname(os.path.abspath(__file__))
BRUT = os.path.join(ICI, "brut")
SERVEURS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
REQ = """[out:json][timeout:180];
( area["ISO3166-2"="PT-20"]; area["ISO3166-2"="PT-30"]; )->.iles;
rel(area.iles)["boundary"="administrative"]["admin_level"="7"];
out geom;"""


def main():
    os.makedirs(BRUT, exist_ok=True)
    cible = os.path.join(BRUT, "osm--iles.json")
    corps = urllib.parse.urlencode({"data": REQ}).encode("utf-8")
    for essai in range(3):
        for url in SERVEURS:
            try:
                print("   %s …" % url.split("/")[2])
                req = urllib.request.Request(url, data=corps, headers={"User-Agent": "TerraFront/1.0 (contact@terrafront.fr)"})
                data = json.loads(urllib.request.urlopen(req, timeout=240).read().decode("utf-8"))
                rels = [e for e in data.get("elements", []) if e.get("type") == "relation"]
                print("   %d municípios reçus" % len(rels))
                for e in sorted(rels, key=lambda e: e.get("tags", {}).get("name", "")):
                    t = e.get("tags", {})
                    print("      %-28s dicofre=%s" % (t.get("name", "?"), t.get("dicofre", t.get("ref", "?"))))
                if len(rels) < 30:
                    print("   ! il en manque (30 attendus) : on essaie un autre serveur")
                    continue
                with open(cible + ".partiel", "w", encoding="utf-8") as fh:
                    json.dump(data, fh)
                os.replace(cible + ".partiel", cible)
                print("\nFini : _donnees/portugal/brut/osm--iles.json (%.1f Mo). Envoie ce fichier à Claude." % (os.path.getsize(cible) / 1e6))
                return
            except Exception as ex:
                print("   ! %s" % ex)
        time.sleep(20)
    sys.exit("Aucun serveur n'a répondu : relance dans quelques minutes.")


if __name__ == "__main__":
    main()
