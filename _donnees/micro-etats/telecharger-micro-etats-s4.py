#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TerraFront — saison 4 : Saint-Marin, le Vatican, le Liechtenstein et Malte.

  Comme Andorre et Monaco : les limites viennent d'OpenStreetMap (ODbL), relations « boundary=administrative »
  avec leur géométrie complète. On prend tous les niveaux administratifs de chaque pays (le tri se fait après) :
  9 castelli à Saint-Marin, 11 communes au Liechtenstein, 68 conseils locaux à Malte, le Vatican en un seul morceau.

  N'ÉCRIT RIEN dans la base et ne touche pas au jeu. Sortie : _donnees/micro-etats/brut/osm--micro-etats-s4.json
  Lancement : python3 _donnees/micro-etats/telecharger-micro-etats-s4.py   (1 à 3 minutes)
"""
import collections, json, os, sys, time, urllib.parse, urllib.request

ICI = os.path.dirname(os.path.abspath(__file__))
BRUT = os.path.join(ICI, "brut")
SERVEURS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
REQ = """[out:json][timeout:240];
( area["ISO3166-1"="SM"]["admin_level"="2"]; area["ISO3166-1"="LI"]["admin_level"="2"]; area["ISO3166-1"="MT"]["admin_level"="2"]; )->.pays;
( rel(area.pays)["boundary"="administrative"]["admin_level"~"^(3|4|5|6|7|8|9|10)$"];
  rel["boundary"="administrative"]["admin_level"="2"]["ISO3166-1"~"^(SM|LI|MT|VA)$"]; );
out geom;"""


def main():
    os.makedirs(BRUT, exist_ok=True)
    cible = os.path.join(BRUT, "osm--micro-etats-s4.json")
    corps = urllib.parse.urlencode({"data": REQ}).encode("utf-8")
    for essai in range(3):
        for url in SERVEURS:
            try:
                print("   %s …" % url.split("/")[2])
                req = urllib.request.Request(url, data=corps, headers={"User-Agent": "TerraFront/1.0 (contact@terrafront.fr)"})
                data = json.loads(urllib.request.urlopen(req, timeout=300).read().decode("utf-8"))
                rels = [e for e in data.get("elements", []) if e.get("type") == "relation"]
                niveaux = collections.Counter(e.get("tags", {}).get("admin_level", "?") for e in rels)
                pays = sorted(e.get("tags", {}).get("ISO3166-1", "?") for e in rels if e.get("tags", {}).get("admin_level") == "2")
                print("   %d limites reçues ; par niveau : %s ; pays : %s" % (len(rels), dict(sorted(niveaux.items())), ", ".join(pays)))
                if len(pays) < 4 or len(rels) < 60:
                    print("   ! réponse incomplète (4 pays et au moins 60 limites attendus) : on essaie un autre serveur")
                    continue
                with open(cible + ".partiel", "w", encoding="utf-8") as fh:
                    json.dump(data, fh)
                os.replace(cible + ".partiel", cible)
                print("\nFini : _donnees/micro-etats/brut/osm--micro-etats-s4.json (%.1f Mo). Dis-le à Claude." % (os.path.getsize(cible) / 1e6))
                return
            except Exception as ex:
                print("   ! %s" % ex)
        time.sleep(20)
    sys.exit("Aucun serveur n'a répondu : relance dans quelques minutes.")


if __name__ == "__main__":
    main()
