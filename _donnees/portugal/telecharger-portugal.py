#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TerraFront — le Portugal : téléchargement des données brutes (saison 4).

  1. Contours des municípios et des distritos (continent, Açores, Madère) : Direção-Geral do
     Território, Carta Administrativa Oficial de Portugal (CAOP), par son API OGC
     « ogcapi.dgterritorio.gov.pt ». Le script liste les collections et prend celles de la CAOP
     qui parlent de municípios / concelhos / distritos (pas les freguesias).
  2. Wikidata (CC0) : noms français / portugais, position, article, population, photo.

  N'ÉCRIT RIEN dans la base et ne touche pas au jeu. Tout part dans _donnees/portugal/brut/.
  Relançable. Lancé par _donnees/telecharger-saison4.py.
"""
import os, re, sys, time

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
from commun import ogc_collections, ogc_tout, wikidata_pays, fin

BRUT = os.path.join(ICI, "brut")
DGT = "https://ogcapi.dgterritorio.gov.pt"
PAGE = "https://www.dgterritorio.gov.pt/cartografia/cartografia-tematica/caop"
PAR_PAGE = int(os.environ.get("TF_PAR_PAGE", "50"))

# Q13217644 = municipalité du Portugal ; P6324 = code INE Portugal (quand il est renseigné : sinon l'identifiant Wikidata,
# et on rattache la commune à son contour par sa position)
FILTRE = """
  ?c wdt:P31 wd:Q13217644 .
  OPTIONAL { ?c wdt:P6324 ?ine }
  BIND(COALESCE(?ine, STRAFTER(STR(?c), "entity/")) AS ?code)
  FILTER NOT EXISTS { ?c wdt:P576 ?fin }
"""


def contours(resume, manque):
    try:
        cols = ogc_collections(DGT)
    except Exception as e:
        print("   ! %s" % e)
        manque.append(("la CAOP (municípios et distritos : continent, Açores, Madère)", PAGE))
        return
    resume["dgt_collections"] = cols
    veut = lambda i, t: re.search(r"municip|concelh|distrit", (i + " " + t).lower()) and not re.search(r"fregues|tro[cç]os|cos_|crus|ortos", (i + " " + t).lower())
    choisies = [(i, t) for i, t in cols if veut(i, t)]
    print("   %d collections ; retenues : %s" % (len(cols), ", ".join(i for i, _ in choisies) or "aucune"))
    if not choisies:
        print("   collections qui parlent de CAOP : %s" % ", ".join(i for i, t in cols if "caop" in (i + t).lower()))
        manque.append(("la CAOP (municípios et distritos)", PAGE))
        return
    for i, t in choisies:
        print("   collection %s (%s)" % (i, t))
        try:
            resume.setdefault("dgt", {})[i] = ogc_tout(DGT, i, os.path.join(BRUT, "dgt--%s.geojson" % i), par_page=PAR_PAGE, max_pages=400)
        except Exception as e:
            print("   ! %s" % e)
            manque.append(("la collection %s de la CAOP" % i, PAGE))


def main():
    os.makedirs(BRUT, exist_ok=True)
    resume, manque = {}, []
    print("1/2  Wikidata et Commons")
    resume["wikidata"] = wikidata_pays(BRUT, "PT", FILTRE, ("fr", "pt"))
    resume["wikidata"]["le"] = time.strftime("%Y-%m-%d %H:%M")
    print("\n2/2  DGT : contours (CAOP)")
    contours(resume, manque)
    fin(BRUT, resume, manque, "portugal")


if __name__ == "__main__":
    main()
