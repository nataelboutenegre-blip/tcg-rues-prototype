#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TerraFront — saison 4 : la réserve des quatre pays (Italie, Allemagne, Pays-Bas, Portugal) et leurs photos.

  0. pose les 19 297 communes de <pays>/jeu/communes-<pays>.csv dans la RÉSERVE (saison4_communes_attente) :
     nom, « département », population, position, rareté, et le fichier Commons de la photo choisie ;
  1. pour chaque commune qui a une photo : télécharge la vignette (400 px) sur Wikimedia Commons ;
  2. l'envoie dans Supabase Storage (bucket « communes », ITxxxxxx.jpg…, cache de 30 jours comme la France) ;
  3. renseigne photo, photo_auteur, photo_licence, photo_source dans la RÉSERVE, pas dans communes.
     Aucun joueur ne voit rien : les communes entrent le jour du lancement de la saison 4.

AVANT : _sql/s4-1-pays-serveur.sql (Claude s'en charge, c'est fait le 01/12).

POURQUOI SUR TON MAC
  Le conteneur de Claude n'a pas accès à commons.wikimedia.org. Ton Terminal, si.

CLÉ SUPABASE (tu la poses toi-même, tu ne l'envoies à personne)
    export SUPABASE_URL='https://yzcgroprydxhbwaufkdu.supabase.co'
    export SUPABASE_SERVICE_KEY='ey...'

USAGE (depuis le dossier du jeu)
    python3 _donnees/photos-saison4.py --essai          # la réserve + 10 photos, pour voir
    python3 _donnees/photos-saison4.py                  # la réserve + toutes les photos (≈ 17 700, compte 3 à 5 h)
    python3 _donnees/photos-saison4.py --pays portugal  # un seul pays (italie, allemagne, pays-bas, portugal)
    python3 _donnees/photos-saison4.py --pays micro-etats  # Saint-Marin, Vatican, Liechtenstein, Malte (89 communes, 2 minutes)

  Reprenable : ce qui est fait est noté dans _donnees/photos-saison4-faits.txt,
  relancer la même commande repart de là.
"""

import argparse, csv, html, json, os, re, sys, time
import urllib.parse, urllib.request, urllib.error

ICI = os.path.dirname(os.path.abspath(__file__))
PAYS = ["pays-bas", "portugal", "italie", "allemagne", "micro-etats"]
# micro-etats : Saint-Marin, Vatican, Liechtenstein, Malte (89 communes, table communes-micro-etats-s4.csv)
TABLES = {"micro-etats": "communes-micro-etats-s4.csv"}
FAITS = os.path.join(ICI, "photos-saison4-faits.txt")
RATES = os.path.join(ICI, "photos-saison4-rates.csv")
RESERVE = "saison4_communes_attente"
UA = "TerraFront/1.0 (https://terrafront.fr) python-urllib"
LARGEUR = 400
CACHE = "2592000"


def http(url, donnees=None, entetes=None, methode=None, essais=4, brut=False):
    for n in range(1, essais + 1):
        try:
            req = urllib.request.Request(url, data=donnees, method=methode)
            req.add_header("User-Agent", UA)
            for k, v in (entetes or {}).items():
                req.add_header(k, v)
            with urllib.request.urlopen(req, timeout=120) as r:
                recu = r.read()
                return recu if brut else json.loads(recu.decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404) or n == essais:
                raise
            time.sleep(3 * n)
        except Exception:
            if n == essais:
                raise
            time.sleep(3 * n)


def credit_commons(fichier):
    """Auteur et licence d'un fichier de Wikimedia Commons (('', '') si Commons ne les donne pas)."""
    try:
        url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
            "action": "query", "titles": "File:" + fichier, "prop": "imageinfo", "iiprop": "extmetadata", "format": "json"})
        rep = json.loads(http(url, brut=True).decode("utf-8"))
        page = next(iter(rep["query"]["pages"].values()))
        meta = page["imageinfo"][0]["extmetadata"]
        auteur = re.sub(r"<[^>]+>", "", (meta.get("Artist") or {}).get("value") or "")
        auteur = re.sub(r"\s+", " ", html.unescape(auteur)).strip()[:120]
        return auteur, ((meta.get("LicenseShortName") or {}).get("value") or "").strip()
    except Exception:
        return "", ""


def lire(p):
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--essai", action="store_true", help="10 photos, puis on s'arrête")
    ap.add_argument("--pays", choices=PAYS, help="un seul pays")
    args = ap.parse_args()
    base = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
    cle = os.environ.get("SUPABASE_SERVICE_KEY") or ""
    if not base or not cle:
        sys.exit("Il manque SUPABASE_URL ou SUPABASE_SERVICE_KEY (voir l'en-tête du fichier).")
    auth = {"apikey": cle, "Authorization": "Bearer " + cle}
    pays = [args.pays] if args.pays else PAYS

    # 0. la réserve (relançable : mise à jour si déjà là, photos gardées) ; auteur et licence de chaque fichier Commons
    lignes, credits = [], {}
    for p in pays:
        table = os.path.join(ICI, p, "jeu", TABLES.get(p, "communes-%s.csv" % p))
        inv = os.path.join(ICI, p, "brut", "photos-inventaire.csv")
        if not os.path.exists(table):
            sys.exit("Introuvable : %s (fais git pull)" % table)
        if os.path.exists(inv):
            for r in lire(inv):
                if r.get("fichier"):
                    credits.setdefault(r["fichier"], (r.get("auteur") or "", r.get("licence") or ""))
        for r in lire(table):
            lignes.append({"code": r["code"], "nom": r["nom"], "departement": r["departement"],
                           "population": int(r["population"]), "latitude": float(r["latitude"]),
                           "longitude": float(r["longitude"]), "tier": r["tier"],
                           "rang_pays": int(r["rang"]) if r.get("rang") else None,
                           "nom_officiel": r.get("nom_officiel") or r["nom"], "wikidata": r.get("wikidata") or None,
                           "photo_fichier": r.get("photo") or None})
    try:
        for i in range(0, len(lignes), 500):
            http("%s/rest/v1/%s?on_conflict=code" % (base, RESERVE),
                 donnees=json.dumps(lignes[i:i + 500]).encode("utf-8"), methode="POST", brut=True,
                 entetes=dict(auth, **{"Content-Type": "application/json",
                                       "Prefer": "resolution=merge-duplicates,return=minimal"}))
            if (i // 500) % 10 == 9:
                print("   réserve : %d / %d" % (i + 500, len(lignes)))
    except urllib.error.HTTPError as e:
        sys.exit("Écriture de la réserve refusée (%s). s4-1 est-il passé ? Clé service_role ?" % e.code)
    print("Réserve : %d communes posées (%s)." % (len(lignes), ", ".join(pays)))

    faits = set(open(FAITS, encoding="utf-8").read().split()) if os.path.exists(FAITS) else set()
    a_faire = [l for l in lignes if l["photo_fichier"] and l["code"] not in faits]
    print("%d sans photo sur Wikidata (elles resteront sans photo, comme en France)." % sum(1 for l in lignes if not l["photo_fichier"]))
    if args.essai:
        a_faire = a_faire[:10]
    print("\n%d photos à traiter.\n" % len(a_faire))

    ok, rates = 0, []
    with open(FAITS, "a", encoding="utf-8") as journal:
        for i, l in enumerate(a_faire, 1):
            code, nom, fichier = l["code"], l["nom"], l["photo_fichier"]
            auteur, licence = credits.get(fichier, ("", ""))
            if fichier not in credits:   # pas d'inventaire (micro-États) : auteur et licence demandés à Commons
                auteur, licence = credit_commons(fichier)
                if not auteur and licence not in ("Public domain", "CC0"):
                    rates.append((code, nom, fichier, "auteur inconnu : photo laissée de côté"))
                    print("%6d/%d  %-28s sans auteur connu : laissée de côté" % (i, len(a_faire), nom[:28]))
                    continue
            src = ("https://commons.wikimedia.org/wiki/Special:FilePath/"
                   + urllib.parse.quote(fichier.replace(" ", "_")) + "?width=%d" % LARGEUR)
            try:
                image = http(src, brut=True)
                if len(image) < 800:
                    raise ValueError("vignette vide (%d octets)" % len(image))
                http("%s/storage/v1/object/communes/%s.jpg" % (base, code), donnees=image, methode="POST", brut=True,
                     entetes=dict(auth, **{"Content-Type": "image/jpeg", "x-upsert": "true", "cache-control": "max-age=" + CACHE}))
                maj = json.dumps({
                    "photo": code + ".jpg",
                    "photo_auteur": auteur or ("Domaine public" if licence in ("Public domain", "CC0") else None),
                    "photo_licence": licence or None,
                    "photo_source": "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(fichier.replace(" ", "_")),
                }).encode("utf-8")
                http("%s/rest/v1/%s?code=eq.%s" % (base, RESERVE, code), donnees=maj, methode="PATCH", brut=True,
                     entetes=dict(auth, **{"Content-Type": "application/json", "Prefer": "return=minimal"}))
                journal.write(code + "\n"); journal.flush()
                ok += 1
                if i % 200 == 0 or args.essai:
                    print("%6d/%d  %-28s %6.1f Ko" % (i, len(a_faire), nom[:28], len(image) / 1024))
            except Exception as e:
                rates.append((code, nom, fichier, str(e)[:200]))
                print("%6d/%d  %-28s ÉCHEC : %s" % (i, len(a_faire), nom[:28], e))
            time.sleep(0.2)   # on reste poli avec Commons

    if rates:
        with open(RATES, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["code", "nom", "fichier", "erreur"])
            w.writerows(rates)
    print("\nFini : %d posées, %d en échec%s." % (ok, len(rates), " (liste : _donnees/photos-saison4-rates.csv)" if rates else ""))
    print("Relancer la même commande reprend là où ça s'est arrêté.")


if __name__ == "__main__":
    main()
