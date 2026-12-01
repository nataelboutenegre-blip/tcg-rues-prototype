#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TerraFront — saison 4 : télécharge les données brutes des quatre pays, l'un après l'autre.

USAGE (depuis le dossier du jeu, sur ton Mac)
    git pull
    python3 _donnees/telecharger-saison4.py                 les quatre pays
    python3 _donnees/telecharger-saison4.py italie          un seul (italie, portugal, pays-bas, allemagne)

  Aucune dépendance. Compte 1 h à 1 h 30 en tout (Wikidata demande d'aller doucement).
  Relançable : chaque pays reprend là où il s'est arrêté. Rien n'est écrit dans la base ni dans le jeu.
  À la fin : _donnees/saison4-brut.zip, le fichier à envoyer à Claude.
"""
import os, subprocess, sys, zipfile

ICI = os.path.dirname(os.path.abspath(__file__))
PAYS = ["pays-bas", "portugal", "italie", "allemagne"]   # du plus rapide au plus long


def main():
    voulus = [p for p in sys.argv[1:] if p in PAYS] or PAYS
    rates = []
    for p in voulus:
        print("\n" + "=" * 70 + "\n" + p.upper() + "\n" + "=" * 70)
        r = subprocess.call([sys.executable, os.path.join(ICI, p, "telecharger-%s.py" % p)])
        if r != 0:
            rates.append(p)
            print("\n! %s s'est arrêté avant la fin : relance « python3 _donnees/telecharger-saison4.py %s »" % (p, p))
    cible = os.path.join(ICI, "saison4-brut.zip")
    n = 0
    with zipfile.ZipFile(cible + ".partiel", "w", zipfile.ZIP_DEFLATED) as z:
        for p in PAYS:
            brut = os.path.join(ICI, p, "brut")
            if not os.path.isdir(brut):
                continue
            for f in sorted(os.listdir(brut)):
                chemin = os.path.join(brut, f)
                if os.path.isfile(chemin) and not f.endswith(".partiel"):
                    z.write(chemin, "%s/%s" % (p, f), compress_type=zipfile.ZIP_STORED if f.endswith(".zip") else zipfile.ZIP_DEFLATED)
                    n += 1
    os.replace(cible + ".partiel", cible)
    print("\n" + "=" * 70)
    print("%d fichiers → _donnees/saison4-brut.zip (%.0f Mo)" % (n, os.path.getsize(cible) / 1e6))
    print("Pays à relancer : %s" % (", ".join(rates) if rates else "aucun"))


if __name__ == "__main__":
    main()
