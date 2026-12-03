# patch582 : la dernière semaine de la saison 3, les longs sièges vont 20 % plus vite dans une zone soufflée (serveur : s3-104).
# Le jeu lit déjà la durée auprès du serveur ; ici, seulement les textes.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:80]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')
rep('index.html', '<span data-s3="siege">fait +15 % de dégâts</span>. Ton nom est donné à l\'impact',
    '<span data-s3="siege">fait +15 % de dégâts</span>. <b>Dernière semaine de la saison 3</b> (à partir du dimanche 6 décembre, 10 h) : les longs sièges y vont aussi <b>20 % plus vite</b> (une légendaire en 12 h au lieu de 15). Ton nom est donné à l\'impact')
rep('app.js', "Zone bombardée +15 %, ta Forteresse à côté +10 %", "Zone bombardée +15 % (et, à partir du 6 décembre, long siège 20 % plus rapide), ta Forteresse à côté +10 %")
