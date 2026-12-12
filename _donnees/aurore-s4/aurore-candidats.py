#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TerraFront — saison 4 : les candidates Aurore des pays qui n'en ont pas encore
(décision de Nataël, 12/12/2026) : Italie, Allemagne, Espagne, Pays-Bas, Portugal,
Luxembourg, Andorre, Monaco, Saint-Marin, Vatican, Liechtenstein, Malte.

Même méthode que la Belgique (_donnees/belgique/aurore-belgique.py) : une Aurore
est une photo pleine carte, donc EN HAUTEUR. Pour chaque ville choisie, le script
cherche sur Wikimedia Commons :
  1. les photos marquées « représente <la ville> » (données structurées) ;
  2. les « Quality images » dont le titre contient le nom de la ville ;
  3. les grandes photos dont le titre contient le nom de la ville.
Il garde au plus 3 photos par légendaire ou épique et 2 par rare (les meilleures
d'abord), avec un auteur et une licence, et télécharge une version de 600 px.

Villes cherchées, par pays : les plus grandes légendaires et épiques, et des
lieux connus s'ils sont rares ou plus (Assise, Rothenburg, Tolède, Sintra…).
Environ 260 villes : compter 30 à 45 minutes.

Il n'écrit rien en base et ne touche pas au jeu. Il dépose les images dans
_prochain-patch/aurore-s4/ avec candidats.csv. Claude en fait une page de tri.

USAGE (depuis le dossier du jeu, aucune clé nécessaire)
    cd ~/Code/tcg-rues-prototype && python3 _donnees/aurore-s4/aurore-candidats.py
  Rejouable : une image déjà là n'est pas retéléchargée. Pour un seul pays :
    python3 _donnees/aurore-s4/aurore-candidats.py italie
"""

import csv, json, os, re, sys, time
import urllib.parse, urllib.request, urllib.error

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
SORTIE = os.path.join(RACINE, "_prochain-patch", "aurore-s4")
COMMONS = "https://commons.wikimedia.org/w/api.php"
UA = "TerraFront/1.0 (https://terrafront.fr; contact@terrafront.fr) python-urllib"
LARGEUR = 600
PAR_GRANDE = 3            # légendaire, épique
PAR_RARE = 2
RAPPORT_MIN = 1.15        # hauteur / largeur
LARGEUR_MIN = 1000        # px de l'original

# pays : (fichier des communes, légendaires gardées, épiques gardées, rares gardées, lieux connus)
PAYS = {
    "italie": ("italie/jeu/communes-italie.csv", 32, 18, 0,
               ["Venezia", "Firenze", "Siena", "Pisa", "Lucca", "Assisi", "San Gimignano", "Matera", "Orvieto", "Ravenna",
                "Urbino", "Verona", "Bergamo", "Como", "Bellagio", "Taormina", "Cefalù", "Amalfi", "Positano", "Sorrento",
                "Alberobello", "Montepulciano", "Cortina d'Ampezzo", "Sirmione", "Portofino", "Vernazza", "Merano", "Bolzano",
                "Trento", "Aosta", "Lecce", "Ostuni", "Spoleto", "Gubbio", "Tivoli", "Ragusa", "Noto", "Siracusa"]),
    "allemagne": ("allemagne/jeu/communes-allemagne.csv", 32, 18, 0,
                  ["Rothenburg ob der Tauber", "Heidelberg", "Bamberg", "Lübeck", "Quedlinburg", "Goslar", "Füssen",
                   "Garmisch-Partenkirchen", "Trier", "Würzburg", "Regensburg", "Weimar", "Meißen", "Görlitz", "Cochem",
                   "Bacharach", "Rüdesheim am Rhein", "Wernigerode", "Stralsund", "Wismar", "Dinkelsbühl", "Lindau (Bodensee)",
                   "Berchtesgaden", "Baden-Baden", "Freiburg im Breisgau", "Konstanz", "Potsdam", "Eisenach", "Aachen"]),
    "espagne": ("espagne/jeu/communes-espagne.csv", 30, 18, 0,
                ["Toledo", "Segovia", "Ronda", "Cuenca", "Santiago de Compostela", "Salamanca", "Granada", "Córdoba", "Cádiz",
                 "Girona", "Cáceres", "Teruel", "Ávila", "Mérida", "Sitges", "Cadaqués", "Albarracín", "Nerja", "Frigiliana",
                 "Tarragona", "Zaragoza", "Bilbao", "Donostia/San Sebastián", "Oviedo", "León", "Burgos", "Úbeda", "Baeza",
                 "Jerez de la Frontera", "Marbella", "Palma", "Ibiza", "Valldemossa"]),
    "pays-bas": ("pays-bas/jeu/communes-pays-bas.csv", 3, 10, 6,
                 ["Delft", "Leiden", "Haarlem", "Maastricht", "Utrecht", "Steenwijkerland", "Edam-Volendam", "Molenlanden",
                  "Zaanstad", "Gouda", "Alkmaar", "Middelburg", "Deventer", "Zwolle"]),
    "portugal": ("portugal/jeu/communes-portugal.csv", 3, 9, 6,
                 ["Sintra", "Óbidos", "Évora", "Coimbra", "Guimarães", "Lagos", "Tomar", "Funchal", "Braga", "Aveiro",
                  "Cascais", "Nazaré", "Ponta Delgada", "Angra do Heroísmo", "Viana do Castelo", "Batalha", "Alcobaça"]),
    "luxembourg": ("luxembourg/jeu/communes-luxembourg.csv", 1, 3, 10, ["Vianden", "Clervaux", "Echternach"]),
    "micro-etats": ("micro-etats/jeu/communes-micro-etats-s4.csv", 2, 8, 4,
                    ["La Valette", "Valletta", "Mdina", "Città di San Marino", "Vaduz", "Victoria (Gozo)", "Marsaxlokk", "Birgu"]),
    "andorre-monaco": ("micro-etats/jeu/communes-andorre-monaco.csv", 1, 5, 2, []),
}


def http(url, donnees=None, brut=False, essais=4):
    for n in range(1, essais + 1):
        try:
            req = urllib.request.Request(url, data=donnees)
            req.add_header("User-Agent", UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                recu = r.read()
                return recu if brut else json.loads(recu.decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (400, 403, 404) or n == essais:
                raise
            time.sleep(3 * n)
        except Exception:
            if n == essais:
                raise
            time.sleep(3 * n)


def chercher(requete):
    """Fichiers trouvés par la recherche Commons, avec taille, vignette, auteur, licence."""
    corps = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
        "gsrsearch": requete, "gsrlimit": 50, "prop": "imageinfo",
        "iiprop": "size|url|extmetadata", "iiurlwidth": LARGEUR,
        "iiextmetadatafilter": "Artist|LicenseShortName|LicenseUrl",
    }).encode("utf-8")
    try:
        data = http(COMMONS, donnees=corps)
    except Exception as e:
        print("      recherche refusée (%s) : %s" % (e, requete))
        return []
    out = []
    for page in (data.get("query", {}).get("pages", {}) or {}).values():
        ii = (page.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata") or {}
        lire = lambda k: (meta.get(k) or {}).get("value", "") or ""
        out.append({
            "fichier": page.get("title", "")[len("File:"):],
            "l": ii.get("width") or 0, "h": ii.get("height") or 0,
            "vignette": ii.get("thumburl") or "", "page": ii.get("descriptionurl") or "",
            "auteur": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", lire("Artist"))).strip(),
            "licence": lire("LicenseShortName"), "licence_url": lire("LicenseUrl"),
        })
    return out


def bonne(x):
    lic = x["licence"].lower()
    return (x["l"] >= LARGEUR_MIN and x["h"] / max(x["l"], 1) >= RAPPORT_MIN and x["vignette"]
            and x["auteur"] and lic and "fair use" not in lic and "non-free" not in lic
            and re.search(r"\.(jpe?g|png|tiff?)$", x["fichier"], re.I))


def pop(c):
    try:
        return int(float(c.get("population") or 0))
    except ValueError:
        return 0


def villes_du_pays(cle):
    fichier, n_leg, n_epi, n_rare, connues = PAYS[cle]
    toutes = list(csv.DictReader(open(os.path.join(RACINE, "_donnees", fichier), encoding="utf-8")))
    par = lambda t: sorted([c for c in toutes if c["tier"] == t], key=lambda c: -pop(c))
    noms = lambda c: {v for k, v in c.items() if (k == "nom" or k.startswith("nom_")) and v}
    connues_l = [c for c in toutes if noms(c) & set(connues)]
    villes, vues = [], set()
    for c in par("legendaire")[:n_leg] + par("epique")[:n_epi] + connues_l + par("rare")[:n_rare]:
        if c["code"] not in vues and c["tier"] in ("legendaire", "epique", "rare"):   # une Aurore : rare ou plus
            vues.add(c["code"]); villes.append(c)
    return villes


def main():
    choisis = [a for a in sys.argv[1:] if a in PAYS] or list(PAYS)
    os.makedirs(SORTIE, exist_ok=True)
    chemin_csv = os.path.join(SORTIE, "candidats.csv")
    lignes = []
    if os.path.exists(chemin_csv):   # on garde ce qui a déjà été trouvé (relance, ou un pays à la fois)
        lignes = [l for l in csv.reader(open(chemin_csv, encoding="utf-8"))][1:]
    faits = {l[1] for l in lignes}
    deja = {l[8] for l in lignes}
    rates = 0
    for cle in choisis:
        villes = villes_du_pays(cle)
        print("\n%s : %d villes à chercher." % (cle, len(villes)))
        for n, c in enumerate(villes, 1):
            if c["code"] in faits:
                continue
            noms = [x for x in dict.fromkeys([c.get("nom_officiel"), c.get("nom_fr"), c.get("nom")]) if x]
            sources = [("représente", "haswbstatement:P180=%s filetype:bitmap" % c["wikidata"]) if c.get("wikidata") else None]
            for nom_court in noms:
                sources += [("quality", 'intitle:"%s" incategory:Quality_images filetype:bitmap' % nom_court),
                            ("titre", 'intitle:"%s" filetype:bitmap fileh:>2000' % nom_court)]
            trouves = {}
            for rang, s in enumerate(x for x in sources if x):
                for x in chercher(s[1]):
                    if bonne(x) and x["fichier"] not in deja and x["fichier"] not in trouves:
                        x["source"], x["rang"] = s[0], rang
                        trouves[x["fichier"]] = x
                time.sleep(0.4)
            garde = PAR_GRANDE if c["tier"] in ("legendaire", "epique") else PAR_RARE
            choix = sorted(trouves.values(), key=lambda x: (x["rang"], -x["l"] * x["h"]))[:garde]
            print("%3d/%d  %-26s %d en hauteur, %d gardées" % (n, len(villes), c["nom"][:26], len(trouves), len(choix)))
            for k, x in enumerate(choix, 1):
                dest = os.path.join(SORTIE, "%s-%d.jpg" % (c["code"], k))
                try:
                    if not (os.path.exists(dest) and os.path.getsize(dest) > 15000):
                        image = http(x["vignette"], brut=True)
                        if len(image) < 15000:
                            raise ValueError("image trop petite (%d octets)" % len(image))
                        open(dest, "wb").write(image)
                        time.sleep(0.25)
                    deja.add(x["fichier"])
                    lignes.append([cle, c["code"], c["nom"], c["departement"], c["tier"], c["population"], k, x["source"],
                                   x["fichier"], x["l"], x["h"], x["auteur"], x["licence"], x["licence_url"], x["page"]])
                except Exception as e:
                    rates += 1
                    print("      %s : ÉCHEC %s" % (x["fichier"][:50], e))
            with open(chemin_csv, "w", newline="", encoding="utf-8") as fh:   # écrit au fur et à mesure : on peut couper
                w = csv.writer(fh)
                w.writerow(["pays", "code", "nom", "departement", "tier", "population", "n", "source", "fichier", "largeur", "hauteur",
                            "auteur", "licence", "licence_url", "page"])
                w.writerows(lignes)
    print("\nFini : %d photos dans _prochain-patch/aurore-s4/ (%d échecs)." % (len(lignes), rates))
    print("Dis à Claude que c'est prêt (il lira le dossier par le Mac).")


if __name__ == "__main__":
    main()
