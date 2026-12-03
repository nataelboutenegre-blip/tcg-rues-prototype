#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TerraFront — les données des vidéos de promotion (« Qui possède ta ville ? », « La carte vivante »).

  Lit dans la base, en lecture seule :
    — qui possède quelle commune aujourd'hui, et depuis quand ;
    — les prises de la saison 3 (commune, date), pour rejouer la saison en accéléré ;
    — la couleur de chaque joueur et le nom de son clan.
  AUCUN pseudo, aucun e-mail, aucun identifiant de compte ne sort : les joueurs sont numérotés 0, 1, 2…
  N'écrit rien dans la base. Sortie : _donnees/video/brut/carte-video.json (ignoré par git).

CLÉ SUPABASE (tu la poses toi-même, tu ne l'envoies à personne) — les mêmes variables que pour les photos :
    export SUPABASE_URL='https://yzcgroprydxhbwaufkdu.supabase.co'
    export SUPABASE_SERVICE_KEY='ey...'

  Lancement : python3 _donnees/video/telecharger-video.py      (1 à 2 minutes)
"""
import calendar, json, os, re, sys, time, urllib.parse, urllib.request

ICI = os.path.dirname(os.path.abspath(__file__))
DEBUT_SAISON = "2026-11-22T00:00:00Z"


def lire(base, cle, table, select, filtre=""):
    """Toutes les lignes d'une table, par pages de 1000."""
    lignes, debut = [], 0
    while True:
        url = "%s/rest/v1/%s?select=%s%s" % (base, table, urllib.parse.quote(select, safe=",()"), filtre)
        req = urllib.request.Request(url, headers={"apikey": cle, "Authorization": "Bearer " + cle,
                                                   "Range-Unit": "items", "Range": "%d-%d" % (debut, debut + 999)})
        for essai in range(4):
            try:
                page = json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8"))
                break
            except Exception as ex:
                if essai == 3: raise
                time.sleep(3)
        lignes += page
        if len(page) < 1000: return lignes
        debut += 1000


def secondes(t):
    """Date de la base (UTC, « 2026-11-23T18:01:39.85846+00:00 ») → secondes. Lu à la main : les vieux Python refusent ces fractions."""
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)[T ](\d\d):(\d\d):(\d\d)", t or "")
    return calendar.timegm(tuple(int(x) for x in m.groups())) if m else None


def main():
    base = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
    cle = os.environ.get("SUPABASE_SERVICE_KEY") or ""
    if not base or not cle:
        sys.exit("Il manque SUPABASE_URL ou SUPABASE_SERVICE_KEY (voir l'en-tête du fichier).")
    print("Possessions…")
    pos = lire(base, cle, "possessions", "commune_code,joueur_id,acquired_at,conquise_le", "&order=commune_code")
    print("   %d communes" % len(pos))
    print("Prises de la saison…")
    prises = lire(base, cle, "front_sieges", "commune_code,attaquant,defenseur,fini_le",
                  "&resultat=eq.conquise&fini_le=gte.%s&order=fini_le" % DEBUT_SAISON)
    print("   %d prises" % len(prises))
    print("Joueurs et clans…")
    joueurs = lire(base, cle, "joueurs", "id,couleur")
    membres = lire(base, cle, "clan_membres", "joueur_id,clan_id")
    clans = lire(base, cle, "clans", "id,nom,tag,couleur")
    # numérotation anonyme : 0 = le joueur qui a le plus de communes
    compte = {}
    for p in pos: compte[p["joueur_id"]] = compte.get(p["joueur_id"], 0) + 1
    for s in prises:
        for k in ("attaquant", "defenseur"):
            if s.get(k): compte.setdefault(s[k], 0)
    ordre = sorted(compte, key=lambda j: (-compte[j], j))
    num = {j: i for i, j in enumerate(ordre)}
    coul = {j["id"]: j.get("couleur") for j in joueurs}
    clan_de = {m["joueur_id"]: m["clan_id"] for m in membres}
    clan = {c["id"]: i for i, c in enumerate(clans)}
    sortie = {
        "le": int(time.time()), "debut_saison": DEBUT_SAISON,
        "joueurs": [{"couleur": coul.get(j), "clan": clan.get(clan_de.get(j)), "communes": compte[j]} for j in ordre],
        "clans": [{"nom": c["nom"], "tag": c["tag"], "couleur": c.get("couleur")} for c in clans],
        "possessions": [[p["commune_code"], num[p["joueur_id"]], secondes(p.get("acquired_at")), secondes(p.get("conquise_le"))] for p in pos],
        "prises": [[s["commune_code"], num.get(s.get("attaquant")), num.get(s.get("defenseur")), secondes(s.get("fini_le"))] for s in prises],
    }
    os.makedirs(os.path.join(ICI, "brut"), exist_ok=True)
    cible = os.path.join(ICI, "brut", "carte-video.json")
    with open(cible, "w", encoding="utf-8") as fh:
        json.dump(sortie, fh, ensure_ascii=False, separators=(",", ":"))
    print("\nFini : _donnees/video/brut/carte-video.json (%.1f Mo, %d joueurs numérotés, aucun pseudo). Dis-le à Claude." % (os.path.getsize(cible) / 1e6, len(ordre)))


if __name__ == "__main__":
    main()
