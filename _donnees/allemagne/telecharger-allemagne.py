#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TerraFront — l'Allemagne : téléchargement des données brutes (saison 4).

  1. Contours ET population des communes, arrondissements (Kreise) et Länder : BKG,
     « Verwaltungsgebiete 1:250 000 mit Einwohnerzahlen » (VG250-EW, état au 31/12).
     Licence « dl-de/by-2-0 » : à afficher « © BKG (année) dl-de/by-2-0 » dans le jeu.
  2. Wikidata (CC0) : noms français / allemands, position, article Wikipédia, photo ;
     Commons : auteur et licence de chaque photo.

  N'ÉCRIT RIEN dans la base et ne touche pas au jeu. Tout part dans _donnees/allemagne/brut/.
  Relançable. Lancé par _donnees/telecharger-saison4.py.
"""
import os, sys, time

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
from commun import telecharger, wikidata_pays, fin

BRUT = os.path.join(ICI, "brut")
BKG = "https://daten.gdz.bkg.bund.de/produkte/vg/vg250-ew_ebenen_1231/aktuell/"
FICHIERS = ["vg250-ew_12-31.utm32s.shape.ebenen.zip", "vg250-ew_12-31.gk3.shape.ebenen.zip",
            "vg250-ew_12-31.utm32s.gpkg.ebenen.zip"]

# Q262166 = commune d'Allemagne ; P439 = clé officielle de commune (AGS, 8 chiffres : 2 de Land, 1 de district…)
FILTRE = """
  ?c wdt:P439 ?code ;
     wdt:P31/wdt:P279* wd:Q262166 .
  FILTER NOT EXISTS { ?c wdt:P576 ?fin }
"""


def main():
    os.makedirs(BRUT, exist_ok=True)
    resume, manque = {}, []
    print("1/2  BKG : contours et population (VG250-EW)")
    for f in FICHIERS:
        try:
            print("   %s" % f)
            telecharger(BKG + f, os.path.join(BRUT, f))
            resume["bkg"] = BKG + f
            break
        except Exception as e:
            print("   ! %s" % e)
    else:
        manque.append(("le VG250-EW « Ebenen », format shape (zip)", BKG + "  (ou https://gdz.bkg.bund.de › Verwaltungsgebiete 1:250 000 mit Einwohnerzahlen)"))
    print("\n2/2  Wikidata et Commons (le plus long : environ 10 800 communes, compte 30 à 45 min)")
    # une tranche par Land + district (3 premiers chiffres de l'AGS) : beaucoup sont vides, elles passent vite
    tranches = ['FILTER(STRSTARTS(?code, "%02d%d"))' % (land, d) for land in range(1, 17) for d in range(10)]
    resume["wikidata"] = wikidata_pays(BRUT, "DE", FILTRE, ("fr", "de"), tranches=tranches)
    resume["wikidata"]["le"] = time.strftime("%Y-%m-%d %H:%M")
    fin(BRUT, resume, manque, "allemagne")


if __name__ == "__main__":
    main()
