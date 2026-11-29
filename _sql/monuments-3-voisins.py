#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TerraFront — Grands chantiers de Belgique, Suisse et Luxembourg (idée d'Arkhannou, 29/11/2026).

CE QUE FAIT CE SCRIPT
  Pour 39 monuments choisis a la main (tous anciens : pas de droit d'architecte
  en cours), il retrouve sur Wikipedia/Wikidata leur identifiant, leur notoriete
  (nombre de langues, comme pour la France) et leur image, puis il ajoute :
    - une ligne dans la table monuments (l'album de Terra) ;
    - une ligne dans chantiers_monuments (le chantier), avec le dessin du jeu
      qui correspond au type, et la taille selon la notoriete :
      grand a partir de 45 langues, moyen a partir de 30, petit en dessous.
  Les photos viennent ensuite avec le script deja connu : monuments-2-images.py.

POURQUOI IL TOURNE CHEZ TOI
  Le conteneur de Claude ne peut pas joindre Wikidata, et l'ecriture demande la
  cle service de Supabase, qui ne sort pas de ton Mac.

USAGE (dans le dossier du depot, sur le Mac)
    export SUPABASE_URL='https://yzcgroprydxhbwaufkdu.supabase.co'
    export SUPABASE_SERVICE_KEY='ey...'
    python3 _sql/monuments-3-voisins.py --montrer   # affiche tout, n'ecrit rien
    python3 _sql/monuments-3-voisins.py             # ecrit monuments + chantiers
    python3 _sql/monuments-2-images.py              # les photos (reprenable)

  --montrer ne demande pas la cle.
"""

import argparse, json, os, sys, time
import urllib.parse, urllib.request, urllib.error

UA = "TerraFront/1.0 (https://terrafront.fr) python-urllib"

# commune, titre de l'article sur fr.wikipedia, nom affiche, type, dessin du jeu
LISTE = [
    # Belgique
    ("BE21004", "Grand-Place de Bruxelles", "Grand-Place de Bruxelles", "place", "palais"),
    ("BE11002", "Cathédrale Notre-Dame d'Anvers", "cathédrale Notre-Dame d'Anvers", "cathédrale", "cathedrale"),
    ("BE31005", "Beffroi de Bruges", "beffroi de Bruges", "beffroi", "cathedrale"),
    ("BE44021", "Château des Comtes de Gand", "château des Comtes de Gand", "château fort", "fort"),
    ("BE92094", "Citadelle de Namur", "citadelle de Namur", "citadelle", "fort"),
    ("BE84010", "Château de Bouillon", "château de Bouillon", "château fort", "fort"),
    ("BE85011", "Abbaye d'Orval", "abbaye d'Orval", "abbaye", "abbaye"),
    ("BE57081", "Cathédrale Notre-Dame de Tournai", "cathédrale Notre-Dame de Tournai", "cathédrale", "cathedrale"),
    ("BE53053", "Collégiale Sainte-Waudru de Mons", "collégiale Sainte-Waudru", "collégiale", "cathedrale"),
    ("BE25107", "Abbaye de Villers", "abbaye de Villers", "abbaye", "abbaye"),
    ("BE51008", "Château de Belœil", "château de Belœil", "château", "chateau"),
    ("BE12025", "Cathédrale Saint-Rombaut de Malines", "cathédrale Saint-Rombaut", "cathédrale", "cathedrale"),
    ("BE24062", "Hôtel de ville de Louvain", "hôtel de ville de Louvain", "hôtel de ville", "palais"),
    ("BE62063", "Palais des Princes-Évêques de Liège", "palais des Princes-Évêques", "palais", "palais"),
    ("BE91034", "Collégiale Notre-Dame de Dinant", "collégiale Notre-Dame de Dinant", "collégiale", "cathedrale"),
    ("BE23104", "Château de Gaasbeek", "château de Gaasbeek", "château fort", "fort"),
    # Suisse
    ("CH5891", "Château de Chillon", "château de Chillon", "château fort", "fort"),
    ("CH5586", "Cathédrale Notre-Dame de Lausanne", "cathédrale de Lausanne", "cathédrale", "cathedrale"),
    ("CH3203", "Abbaye de Saint-Gall", "abbaye de Saint-Gall", "abbaye", "abbaye"),
    ("CH351", "Palais fédéral", "Palais fédéral", "parlement", "dome"),
    ("CH261", "Grossmünster", "Grossmünster", "église", "abbaye"),
    ("CH6621", "Cathédrale Saint-Pierre de Genève", "cathédrale Saint-Pierre de Genève", "cathédrale", "cathedrale"),
    ("CH2135", "Château de Gruyères", "château de Gruyères", "château", "chateau"),
    ("CH5002", "Châteaux de Bellinzone", "châteaux de Bellinzone", "château fort", "fort"),
    ("CH2939", "Munot", "Munot", "forteresse", "fort"),
    ("CH2701", "Cathédrale de Bâle", "cathédrale de Bâle", "cathédrale", "cathedrale"),
    ("CH1301", "Abbaye d'Einsiedeln", "abbaye d'Einsiedeln", "abbaye", "abbaye"),
    ("CH942", "Château de Thoune", "château de Thoune", "château fort", "fort"),
    ("CH5401", "Château d'Aigle", "château d'Aigle", "château", "chateau"),
    ("CH2196", "Cathédrale Saint-Nicolas de Fribourg", "cathédrale Saint-Nicolas de Fribourg", "cathédrale", "cathedrale"),
    ("CH6266", "Basilique de Valère", "basilique de Valère", "église fortifiée", "fort"),
    ("CH3847", "Couvent Saint-Jean-des-Sœurs de Müstair", "couvent Saint-Jean de Müstair", "monastère", "abbaye"),
    ("CH5561", "Château de Grandson", "château de Grandson", "château fort", "fort"),
    # Luxembourg
    ("LU0304", "Palais grand-ducal", "palais grand-ducal", "palais", "palais"),
    ("LU0903", "Château de Vianden", "château de Vianden", "château fort", "fort"),
    ("LU1005", "Abbaye d'Echternach", "abbaye d'Echternach", "abbaye", "abbaye"),
    ("LU0602", "Château de Bourscheid", "château de Bourscheid", "château fort", "fort"),
    ("LU1001", "Château de Beaufort (Luxembourg)", "château de Beaufort", "château fort", "fort"),
    ("LU0501", "Château de Clervaux", "château de Clervaux", "château", "chateau"),
]


def http(url, donnees=None, entetes=None, methode=None, essais=4):
    for n in range(1, essais + 1):
        try:
            req = urllib.request.Request(url, data=donnees, method=methode)
            req.add_header("User-Agent", UA)
            for k, v in (entetes or {}).items():
                req.add_header(k, v)
            with urllib.request.urlopen(req, timeout=120) as r:
                d = r.read()
                return json.loads(d.decode("utf-8")) if d else None
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404, 409) or n == essais:
                raise
            time.sleep(3 * n)
        except Exception:
            if n == essais:
                raise
            time.sleep(3 * n)


def taille(langues):
    return "grand" if langues >= 45 else "moyen" if langues >= 30 else "petit"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--montrer", action="store_true", help="affiche ce qui serait ecrit, n'ecrit rien")
    args = ap.parse_args()

    # 1. titre -> identifiant Wikidata (en suivant les redirections)
    titres = [l[1] for l in LISTE]
    qid, trouve = {}, {}
    for i in range(0, len(titres), 40):
        corps = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "pageprops",
                                        "ppprop": "wikibase_item", "redirects": "1",
                                        "titles": "|".join(titres[i:i + 40])}).encode("utf-8")
        d = http("https://fr.wikipedia.org/w/api.php", donnees=corps)
        q = d.get("query", {})
        vers = {}
        for x in (q.get("normalized") or []) + (q.get("redirects") or []):
            vers[x["from"]] = x["to"]
        par_titre = {p.get("title"): (p.get("pageprops") or {}).get("wikibase_item")
                     for p in (q.get("pages") or {}).values()}
        for t in titres[i:i + 40]:
            u = t
            for _ in range(3):
                u = vers.get(u, u)
            qid[t] = par_titre.get(u)
            trouve[t] = u
        time.sleep(0.5)

    # 1 bis. titre introuvable : la recherche de fr.wikipedia donne le premier article (a verifier dans --montrer)
    for t in [t for t in titres if not qid.get(t)]:
        corps = urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search",
                                        "gsrsearch": t, "gsrlimit": "1", "prop": "pageprops",
                                        "ppprop": "wikibase_item"}).encode("utf-8")
        d = http("https://fr.wikipedia.org/w/api.php", donnees=corps)
        for pg in ((d.get("query") or {}).get("pages") or {}).values():
            qid[t] = (pg.get("pageprops") or {}).get("wikibase_item")
            trouve[t] = pg.get("title")
        time.sleep(0.5)

    # 2. notoriete et image
    ids = sorted({v for v in qid.values() if v})
    ent = {}
    for i in range(0, len(ids), 40):
        corps = urllib.parse.urlencode({"action": "wbgetentities", "format": "json",
                                        "props": "sitelinks|claims", "ids": "|".join(ids[i:i + 40])}).encode("utf-8")
        d = http("https://www.wikidata.org/w/api.php", donnees=corps)
        for k, e in (d.get("entities") or {}).items():
            img = None
            for c in (e.get("claims") or {}).get("P18") or []:
                v = ((c.get("mainsnak") or {}).get("datavalue") or {}).get("value")
                if v:
                    img = v
                    break
            ent[k] = (len(e.get("sitelinks") or {}), img)
        time.sleep(0.5)

    lignes, manques = [], []
    for code, titre, nom, typ, dessin in LISTE:
        q = qid.get(titre)
        if not q or q not in ent:
            manques.append("%s  %s  (article introuvable sur fr.wikipedia)" % (code, titre))
            continue
        langues, img = ent[q]
        lignes.append({"commune_code": code, "nom": nom, "type": typ, "langues": langues,
                       "image": img, "wikidata": q, "dessin": dessin, "taille": taille(langues)})
        if trouve.get(titre) and trouve[titre] != titre:
            print("  %s : « %s » -> article « %s »" % (code, titre, trouve[titre]))

    print("\n%-8s %-38s %4s  %-6s %-10s %s" % ("commune", "monument", "lang", "taille", "dessin", "image"))
    for l in sorted(lignes, key=lambda x: -x["langues"]):
        print("%-8s %-38s %4d  %-6s %-10s %s" % (l["commune_code"], l["nom"][:38], l["langues"],
                                                l["taille"], l["dessin"], (l["image"] or "AUCUNE")[:40]))
    print("\n%d trouves, %d grands, %d moyens, %d petits." % (
        len(lignes), sum(l["taille"] == "grand" for l in lignes),
        sum(l["taille"] == "moyen" for l in lignes), sum(l["taille"] == "petit" for l in lignes)))
    if manques:
        print("\nINTROUVABLES (a corriger dans LISTE, copie ce bloc a Claude) :")
        for m in manques:
            print("  " + m)

    if args.montrer:
        print("\nRien n'a ete ecrit. Relance sans --montrer pour ajouter les monuments.")
        return

    base = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
    cle = os.environ.get("SUPABASE_SERVICE_KEY") or ""
    if not base or not cle:
        sys.exit("Il manque SUPABASE_URL ou SUPABASE_SERVICE_KEY dans l'environnement.")
    auth = {"apikey": cle, "Authorization": "Bearer " + cle, "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates,return=minimal"}

    mon = [{k: l[k] for k in ("commune_code", "nom", "type", "langues", "image", "wikidata")} for l in lignes]
    http("%s/rest/v1/monuments?on_conflict=commune_code" % base, donnees=json.dumps(mon).encode("utf-8"),
         entetes=auth, methode="POST")
    print("\n%d monuments ajoutes a l'album." % len(mon))
    ch = [{"commune_code": l["commune_code"], "dessin": l["dessin"], "taille": l["taille"]} for l in lignes]
    http("%s/rest/v1/chantiers_monuments?on_conflict=commune_code" % base, donnees=json.dumps(ch).encode("utf-8"),
         entetes=auth, methode="POST")
    print("%d chantiers ajoutes." % len(ch))
    print("\nEtape suivante, pour les photos :  python3 _sql/monuments-2-images.py")


if __name__ == "__main__":
    main()
