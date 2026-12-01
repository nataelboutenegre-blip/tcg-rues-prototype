#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TerraFront — l'Italie : téléchargement des données brutes (saison 4).

  1. Contours des communes, provinces et régions : ISTAT, « Confini delle unità amministrative
     a fini statistici » au 1/1/2026, version généralisée (shapefile, WGS84 UTM32N).
  2. Wikidata (CC0) : noms français / italiens / allemands, position, article Wikipédia,
     population et photo ; Commons : auteur et licence de chaque photo.

  N'ÉCRIT RIEN dans la base et ne touche pas au jeu. Tout part dans _donnees/italie/brut/.
  Relançable : il reprend là où il s'est arrêté. Lancé par _donnees/telecharger-saison4.py.
"""
import os, sys, time

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
from commun import telecharger, wikidata_pays, fin

BRUT = os.path.join(ICI, "brut")
ISTAT = "https://www.istat.it/storage/cartografia/confini_amministrativi/generalizzati/%d/Limiti0101%d_g.zip"
PAGE = "https://www.istat.it/notizia/confini-delle-unita-amministrative-a-fini-statistici-al-1-gennaio-2018-2"

# Q747074 = commune d'Italie ; P635 = code ISTAT de la commune (6 chiffres : 3 de province + 3 de commune)
FILTRE = """
  ?c wdt:P635 ?code ;
     wdt:P31/wdt:P279* wd:Q747074 .
  FILTER NOT EXISTS { ?c wdt:P576 ?fin }
"""


def main():
    os.makedirs(BRUT, exist_ok=True)
    resume, manque = {}, []
    print("1/2  ISTAT : contours")
    for annee in (2026, 2025):
        url = ISTAT % (annee, annee)
        try:
            print("   %s" % url.rsplit("/", 1)[-1])
            telecharger(url, os.path.join(BRUT, url.rsplit("/", 1)[-1]))
            resume["istat"] = url
            break
        except Exception as e:
            print("   ! %s" % e)
    else:
        manque.append(("les « Confini amministrativi 2026 », version généralisée (zip)", PAGE))
    print("\n2/2  Wikidata et Commons (une tranche par province : compte 20 à 30 min)")
    tranches = ['FILTER(STRSTARTS(?code, "%03d"))' % p for p in range(1, 121)]
    resume["wikidata"] = wikidata_pays(BRUT, "IT", FILTRE, ("fr", "it", "de"), tranches=tranches)
    resume["wikidata"]["le"] = time.strftime("%Y-%m-%d %H:%M")
    fin(BRUT, resume, manque, "italie")


if __name__ == "__main__":
    main()
