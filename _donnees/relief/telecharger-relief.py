#!/usr/bin/env python3
# TerraFront — le relief : télécharge les dalles d'altitude nécessaires (906, de 100 à 150 Mo selon le relief) et les range dans un zip.
# Source : « Terrain Tiles » sur Amazon (données libres, sans clé). Rien à installer : Python seul suffit.
# Usage, depuis le dossier du jeu :
#   cd ~/Code/tcg-rues-prototype && python3 _donnees/relief/telecharger-relief.py
# Reprenable : ce qui est déjà téléchargé n'est pas refait. Résultat : _donnees/relief/relief-z9.zip
import json, os, sys, time, zipfile, urllib.request, urllib.error
ICI = os.path.dirname(os.path.abspath(__file__))
L = json.load(open(os.path.join(ICI, 'tuiles-z9.json')))
BRUT = os.path.join(ICI, 'brut'); os.makedirs(BRUT, exist_ok=True)
UA = 'TerraFront/1.0 (https://terrafront.fr) python-urllib'
z = L['zoom']; n = len(L['tuiles']); faites = 0; erreurs = []
for i, (x, y) in enumerate(L['tuiles'], 1):
    f = os.path.join(BRUT, f'{z}-{x}-{y}.png')
    if os.path.exists(f) and os.path.getsize(f) > 100: faites += 1; continue
    url = L['url'].format(z=z, x=x, y=y)
    for essai in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=60) as r: d = r.read()
            open(f, 'wb').write(d); faites += 1; break
        except urllib.error.HTTPError as e:
            if e.code == 404: erreurs.append((x, y, 404)); break
            time.sleep(2 * (essai + 1))
        except Exception as e:
            time.sleep(2 * (essai + 1))
            if essai == 3: erreurs.append((x, y, str(e)[:60]))
    if i % 50 == 0 or i == n: print(f'{i} / {n} dalles ({len(erreurs)} en erreur)', flush=True)
sortie = os.path.join(ICI, 'relief-z9.zip')
with zipfile.ZipFile(sortie, 'w', zipfile.ZIP_STORED) as zf:
    for x, y in L['tuiles']:
        f = os.path.join(BRUT, f'{z}-{x}-{y}.png')
        if os.path.exists(f): zf.write(f, f'{z}/{x}/{y}.png')
print(f'Fini : {faites} dalles sur {n}, {len(erreurs)} en erreur → {sortie} ({os.path.getsize(sortie) // 1_000_000} Mo)')
if erreurs: print('En erreur (relance le script pour réessayer) :', erreurs[:10])
