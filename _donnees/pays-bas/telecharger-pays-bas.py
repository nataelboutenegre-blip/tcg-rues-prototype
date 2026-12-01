#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TerraFront — les Pays-Bas : téléchargement des données brutes (saison 4).

  1. Contours des communes (gemeenten), provinces et « landsdelen » : CBS, par PDOK
     (API OGC « CBS Gebiedsindelingen », CC BY 4.0).
  2. Population par commune : CBS « Wijken en Buurten » (collection gemeenten), par PDOK.
  3. Wikidata (CC0) : noms français / néerlandais / frisons, position, article, population, photo.

  N'ÉCRIT RIEN dans la base et ne touche pas au jeu. Tout part dans _donnees/pays-bas/brut/.
  Relançable. Lancé par _donnees/telecharger-saison4.py.
"""
import os, sys, time

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
from commun import ogc_collections, ogc_tout, wikidata_pays, fin

BRUT = os.path.join(ICI, "brut")
GEBIEDEN = "https://api.pdok.nl/cbs/gebiedsindelingen/ogc/v1"
WIJKEN = ["https://api.pdok.nl/cbs/wijken-en-buurten-2025/ogc/v1", "https://api.pdok.nl/cbs/wijken-en-buurten-2024/ogc/v1"]
VOULUES = ("gemeente_gegeneraliseerd", "provincie_gegeneraliseerd", "landsdeel_gegeneraliseerd")

# Q2039348 = commune des Pays-Bas ; P382 = code CBS de la commune (4 chiffres)
FILTRE = """
  ?c wdt:P382 ?code ;
     wdt:P31/wdt:P279* wd:Q2039348 .
  FILTER NOT EXISTS { ?c wdt:P576 ?fin }
"""


def main():
    os.makedirs(BRUT, exist_ok=True)
    resume, manque = {}, []
    print("1/3  PDOK : contours (CBS Gebiedsindelingen)")
    try:
        cols = ogc_collections(GEBIEDEN)
        resume["pdok_collections"] = cols
        ids = [i for i, _ in cols]
        for v in VOULUES:
            if v not in ids:
                print("   ! collection %s absente" % v)
                continue
            print("   collection %s" % v)
            resume.setdefault("pdok", {})[v] = ogc_tout(GEBIEDEN, v, os.path.join(BRUT, "cbs--%s.geojson" % v), par_page=500)
        if "gemeente_gegeneraliseerd" not in ids:
            manque.append(("les contours des gemeenten (CBS gebiedsindelingen)", "https://www.cbs.nl/nl-nl/dossier/nederland-regionaal/geografische-data"))
    except Exception as e:
        print("   ! %s" % e)
        manque.append(("les contours des gemeenten (CBS gebiedsindelingen, zip)", "https://www.cbs.nl/nl-nl/dossier/nederland-regionaal/geografische-data"))
    print("\n2/3  PDOK : population par commune (CBS Wijken en Buurten)")
    for base in WIJKEN:
        try:
            cols = ogc_collections(base)
            resume["wijken_collections"] = cols
            col = next((i for i, _ in cols if i.lower().startswith("gemeente")), None)
            if not col:
                print("   ! pas de collection gemeenten sur %s" % base)
                continue
            print("   %s › %s" % (base.split("/")[-3], col))
            resume["wijken"] = {"base": base, "collection": col,
                                "n": ogc_tout(base, col, os.path.join(BRUT, "cbs--wijkenbuurten-gemeenten.geojson"), par_page=100)}
            break
        except Exception as e:
            print("   ! %s (pas grave : Wikidata donne aussi la population)" % e)
    print("\n3/3  Wikidata et Commons")
    resume["wikidata"] = wikidata_pays(BRUT, "NL", FILTRE, ("fr", "nl", "fy"))
    resume["wikidata"]["le"] = time.strftime("%Y-%m-%d %H:%M")
    fin(BRUT, resume, manque, "pays-bas")


if __name__ == "__main__":
    main()
