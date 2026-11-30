# -*- coding: utf-8 -*-
"""
TerraFront — blasons des départements (France), cantons (Suisse), provinces (Belgique)
et cantons (Luxembourg), pour l'affichage d'un département complété à 100 % en Terra.

  cd ~/Code/tcg-rues-prototype && python3 _donnees/blasons/telecharger-blasons.py
  … --manquants : seulement les territoires qui n'ont pas encore de blasons/<code>.webp
                  (30/11 : Redange, les 52 provinces espagnoles, l'Andorre et Monaco)

1. Wikidata : l'image de blason (P94) de chaque territoire, retrouvé par son code ISO 3166-2 (P300).
2. Commons : auteur et licence de chaque fichier, puis une vignette PNG de 256 px.
Écrit :
  blasons/<code jeu>.png           les images servies par le jeu
  _donnees/blasons/blasons.json     code -> fichier Commons, auteur, licence (pour les crédits)
  _donnees/blasons/a-verifier.txt   ce qui manque, et les licences à regarder à la main
Rien n'est envoyé nulle part : tu me renvoies a-verifier.txt et blasons.json.
"""
import json, os, re, sys, time, urllib.parse

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
from commun import sparql, http_json, telecharger, COMMONS   # noqa: E402

RACINE = os.path.dirname(os.path.dirname(ICI))
SORTIE = os.path.join(RACINE, "blasons")
os.makedirs(SORTIE, exist_ok=True)

# codes du jeu -> code ISO 3166-2
FR = ["%02d" % i for i in range(1, 96) if i != 20] + ["2A", "2B", "971", "972", "973", "974", "976"]
CH = "AG AI AR BE BL BS FR GE GL GR JU LU NE NW OW SG SH SO SZ TG TI UR VD VS ZG ZH".split()
BE = "VAN VBR WBR VWV VOV WHT WLG VLI WLX WNA BRU".split()
LU = {"LCA": "CA", "LCL": "CL", "LDI": "DI", "LEC": "EC", "LES": "ES", "LGR": "GR", "LLU": "LU",
      "LME": "ME", "LRE": "RD", "LRM": "RM", "LVI": "VD", "LWI": "WI"}
# 30/11 : les provinces espagnoles (code INE du jeu -> ISO 3166-2:ES), l'Andorre et Monaco
ES = {"E01": "VI", "E02": "AB", "E03": "A", "E04": "AL", "E05": "AV", "E06": "BA", "E07": "PM", "E08": "B", "E09": "BU",
      "E10": "CC", "E11": "CA", "E12": "CS", "E13": "CR", "E14": "CO", "E15": "C", "E16": "CU", "E17": "GI", "E18": "GR",
      "E19": "GU", "E20": "SS", "E21": "H", "E22": "HU", "E23": "J", "E24": "LE", "E25": "L", "E26": "LO", "E27": "LU",
      "E28": "M", "E29": "MA", "E30": "MU", "E31": "NA", "E32": "OR", "E33": "O", "E34": "P", "E35": "GC", "E36": "PO",
      "E37": "SA", "E38": "TF", "E39": "S", "E40": "SG", "E41": "SE", "E42": "SO", "E43": "T", "E44": "TE", "E45": "TO",
      "E46": "V", "E47": "VA", "E48": "BI", "E49": "ZA", "E50": "Z", "E51": "CE", "E52": "ML"}
ISO = {**{c: "FR-" + c for c in FR}, **{c: "CH-" + c for c in CH}, **{c: "BE-" + c for c in BE},
       **{c: "LU-" + v for c, v in LU.items()}, **{c: "ES-" + v for c, v in ES.items()},
       "AND": "AD", "MCO": "MC"}   # pays entiers : pas de code ISO 3166-2, des fichiers Commons à essayer (CANDIDATS)
JEU = {v: k for k, v in ISO.items()}
# 2e code ISO à essayer : les provinces seules dans leur communauté (le blason est sur la communauté), la Martinique
ISO_SECOURS = {"ES-IB": "E07", "ES-RI": "E26", "ES-NC": "E31", "ES-AS": "E33", "ES-CB": "E39", "FR-MQ": "972"}
JEU.update(ISO_SECOURS)
JEU["FR-75C"] = "75"   # Paris a changé de code ISO en 2023

# 2e passage : pour les codes sans blason sur Wikidata, des noms de fichiers Commons à essayer dans l'ordre
CANDIDATS = {
    "13": ["Blason département fr Bouches-du-Rhône.svg", "Blason departement Bouches-du-Rhone.svg"],
    "64": ["Blason département fr Pyrénées-Atlantiques.svg", "Blason des Pyrénées-Atlantiques.svg"],
    "74": ["Blason département fr Haute-Savoie.svg", "Haute Savoie blason.svg"],
    "93": ["Blason département fr Seine-Saint-Denis.svg"],
    "94": ["Blason département fr Val-de-Marne.svg"],
    "2A": ["Blason département fr Corse-du-Sud.svg", "Coat of Arms of Corsica.svg"],
    "2B": ["Blason département fr Haute-Corse.svg", "Coat of Arms of Corsica.svg"],
    # 30/11 : Redange (le libellé Wikidata de la commune n'est pas « Redange »), Andorre, Monaco
    "LRE": ["Coat of arms redange luxbrg.svg", "Coat of arms redange sur attert luxbrg.svg", "Wappen Redange.svg"],
    "AND": ["Coat of arms of Andorra.svg"],
    "MCO": ["Coat of arms of Monaco.svg"],
}
# les cantons luxembourgeois n'ont pas d'armoiries : on prend celles de la commune chef-lieu
CHEF_LIEU_LU = {"LCA": "Mamer", "LCL": "Clervaux", "LDI": "Diekirch", "LEC": "Echternach", "LES": "Esch-sur-Alzette",
                "LGR": "Grevenmacher", "LLU": "Luxembourg", "LME": "Mersch", "LRE": "Redange", "LRM": "Remich",
                "LVI": "Vianden", "LWI": "Wiltz"}

# licences libres qu'on accepte (le reste part dans a-verifier.txt, sans image)
LIBRES = re.compile(r"^(public domain|pd|cc0|cc[ -]by([ -]sa)?|gfdl|attribution|copyrighted free use)", re.I)


def main():
    if "--manquants" in sys.argv:   # seulement ce qui n'a pas encore d'image dans le jeu
        for code in list(ISO):
            if os.path.exists(os.path.join(SORTIE, code + ".webp")):
                del ISO[code]
        for code in list(CANDIDATS):
            if code not in ISO:
                del CANDIDATS[code]
        JEU.clear(); JEU.update({v: k for k, v in ISO.items()})
        JEU.update({iso: c for iso, c in ISO_SECOURS.items() if c in ISO})
        print("--manquants : %d territoires (%s)" % (len(ISO), " ".join(ISO)))
    print("1/3 Wikidata : blasons (P94) par code ISO…")
    valeurs = " ".join('"%s"' % v for v in JEU)
    lignes = sparql("""
      SELECT ?iso ?item ?nom ?img WHERE {
        VALUES ?iso { %s }
        ?item wdt:P300 ?iso .
        OPTIONAL { ?item wdt:P94 ?img }
        OPTIONAL { ?item rdfs:label ?nom FILTER(lang(?nom) = "fr") }
      }""" % valeurs)
    par_code = {}
    for l in lignes:
        code = JEU.get(l["iso"])
        if not code or not l["img"]:
            par_code.setdefault(code, None)
            continue
        fichier = urllib.parse.unquote(l["img"].rsplit("/", 1)[-1]).replace("_", " ")
        # plusieurs blasons : on garde le premier en ordre alphabétique, pour que ce soit stable
        if not par_code.get(code) or fichier < par_code[code]["fichier"]:
            par_code[code] = {"fichier": fichier, "nom": l["nom"], "wikidata": l["item"].rsplit("/", 1)[-1]}
    print("   %d codes, %d avec un blason" % (len(ISO), sum(1 for v in par_code.values() if v)))

    # cantons luxembourgeois : armoiries de la commune chef-lieu (Wikidata, communes du Luxembourg Q2919801)
    noms = " ".join('"%s"@fr' % n for c, n in CHEF_LIEU_LU.items() if c in ISO) or '"-"@fr'
    for l in sparql("""
      SELECT ?nom ?item ?img WHERE {
        VALUES ?nom { %s }
        ?item wdt:P31 wd:Q2919801 ; rdfs:label ?nom ; wdt:P94 ?img .
      }""" % noms):
        for code, n in CHEF_LIEU_LU.items():
            if n == l["nom"] and code != "LRM" and code in ISO:   # Remich a ses propres armoiries de canton
                fichier = urllib.parse.unquote(l["img"].rsplit("/", 1)[-1]).replace("_", " ")
                par_code[code] = {"fichier": fichier, "nom": "Canton de " + n + " (armoiries de " + n + ")",
                                  "wikidata": l["item"].rsplit("/", 1)[-1]}
    # Redange : la commune s'appelle « Redange-sur-Attert » ou autrement selon la langue
    if "LRE" in ISO and not par_code.get("LRE"):
        for l in sparql("""
          SELECT ?item ?img WHERE {
            ?item wdt:P31 wd:Q2919801 ; wdt:P94 ?img ; rdfs:label ?l .
            FILTER(CONTAINS(LCASE(STR(?l)), "redange"))
          } LIMIT 1"""):
            fichier = urllib.parse.unquote(l["img"].rsplit("/", 1)[-1]).replace("_", " ")
            par_code["LRE"] = {"fichier": fichier, "nom": "Canton de Redange (armoiries de Redange)",
                               "wikidata": l["item"].rsplit("/", 1)[-1]}
    # départements sans P94 : on essaie des noms de fichiers connus
    for code, liste in CANDIDATS.items():
        if not par_code.get(code):
            par_code[code] = {"candidats": liste, "nom": code, "wikidata": ""}

    print("2/3 Commons : auteurs, licences, vignettes…")
    fichiers = sorted({v["fichier"] for v in par_code.values() if v and "fichier" in v}
                      | {f for v in par_code.values() if v and "candidats" in v for f in v["candidats"]})
    infos = {}
    for i in range(0, len(fichiers), 40):
        paquet = fichiers[i:i + 40]
        corps = urllib.parse.urlencode({
            "action": "query", "format": "json", "prop": "imageinfo",
            "iiprop": "url|extmetadata", "iiurlwidth": "256",
            "iiextmetadatafilter": "Artist|LicenseShortName|LicenseUrl|AttributionRequired",
            "titles": "|".join("File:" + f for f in paquet)}).encode("utf-8")
        data = http_json(COMMONS, donnees=corps)
        normal = {x["to"]: x["from"] for x in (data.get("query", {}).get("normalized") or [])}
        for page in (data.get("query", {}).get("pages", {}) or {}).values():
            titre = normal.get(page.get("title", ""), page.get("title", ""))[len("File:"):]
            ii = (page.get("imageinfo") or [{}])[0]
            meta = ii.get("extmetadata") or {}
            lire = lambda c: (meta.get(c) or {}).get("value", "") or ""
            infos[titre] = {
                "auteur": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", lire("Artist"))).strip(),
                "licence": lire("LicenseShortName"), "licence_url": lire("LicenseUrl"),
                "vignette": ii.get("thumburl", ""), "page": ii.get("descriptionurl", "")}
        time.sleep(0.5)

    print("3/3 Vignettes…")
    resultat, verifier = {}, []
    for code in ISO:
        v = par_code.get(code)
        if not v:
            verifier.append("%-4s %s : pas de blason sur Wikidata" % (code, ISO[code]))
            continue
        if "candidats" in v:   # le premier candidat qui existe sur Commons
            v["fichier"] = next((f for f in v["candidats"] if (infos.get(f) or {}).get("vignette")), v["candidats"][0])
        inf = infos.get(v["fichier"]) or {}
        if not inf.get("vignette"):
            verifier.append("%-4s %s : fichier introuvable sur Commons (%s)" % (code, ISO[code], v["fichier"]))
            continue
        if not LIBRES.match(inf["licence"] or ""):
            verifier.append("%-4s %s : licence « %s » à regarder (%s)" % (code, ISO[code], inf["licence"] or "?", inf["page"]))
            continue
        chemin = os.path.join(SORTIE, code + ".png")
        if not os.path.exists(chemin):
            telecharger(inf["vignette"], chemin)
            time.sleep(0.3)
        resultat[code] = {"nom": v["nom"], "fichier": v["fichier"], "auteur": inf["auteur"],
                          "licence": inf["licence"], "licence_url": inf["licence_url"], "page": inf["page"],
                          "wikidata": v["wikidata"]}

    nom_json = "blasons-manquants.json" if "--manquants" in sys.argv else "blasons.json"
    json.dump(resultat, open(os.path.join(ICI, nom_json), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(ICI, "a-verifier.txt"), "w", encoding="utf-8").write("\n".join(verifier) + "\n")
    lic = {}
    for r in resultat.values():
        lic[r["licence"]] = lic.get(r["licence"], 0) + 1
    print("\nFini : %d blasons téléchargés sur %d, %d à vérifier." % (len(resultat), len(ISO), len(verifier)))
    print("Licences :", ", ".join("%s %d" % kv for kv in sorted(lic.items(), key=lambda kv: -kv[1])))
    print("Détail : _donnees/blasons/a-verifier.txt")


if __name__ == "__main__":
    main()
