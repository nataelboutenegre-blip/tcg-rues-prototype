# patch604 : les offensives s'ouvrent à tous (« Tu peux ajouter au guide et mettre en ligne », Nataël, 13/12 à 20 h 24).
#  - OFFENSIVES_OUVERTES = true (le serveur : config_jeu › offensives › actif à 1, à faire en même temps)
#  - QG › Guide : un bloc « L'offensive »
#  - la cloche : une ligne dans les nouveautés du 13/12
import os, sys, json
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', "var OFFENSIVES_OUVERTES = false;   // l'ouverture à tous (le serveur : config_jeu › offensives › actif)",
    "var OFFENSIVES_OUVERTES = true;   // patch604 : ouvert à tous le 13/12/2026 (le serveur : config_jeu › offensives › actif)")

rep('index.html', """          <p class="gd-p">Un allié de ton clan peut aussi renforcer, jusqu'à 60 ⚡ par siège. Une <b>garnison</b> posée à l'avance protège sans que tu sois là.</p>
        </details>
""", """          <p class="gd-p">Un allié de ton clan peut aussi renforcer, jusqu'à 60 ⚡ par siège. Une <b>garnison</b> posée à l'avance protège sans que tu sois là.</p>
        </details>
        <details class="gd-b"><!-- patch604 -->
          <summary><span class="gd-i">🎯</span><span><b>L'offensive : plusieurs communes à la suite</b><small>Tu mises autant que tu vises</small></span></summary>
          <ol class="gd-etapes">
            <li><b>Ouvre-la</b> depuis la fiche de siège d'une commune ennemie : « Ouvrir une offensive ici ». Ajoute ses voisines du même joueur : <b>2 à 5 communes</b> qui se touchent (ni légendaire, ni capitale).</li>
            <li><b>Tu les prends l'une après l'autre</b>, avec les règles du siège. Quand une commune tombe, ton énergie en attente <b>passe à la suivante</b>, et chaque commune prise te donne <b>+5 % de dégâts</b> (jusqu'à +20 %).</li>
            <li><b>Tu mises autant que tu vises</b> : tes communes les plus proches de la première cible (à 20 km au plus) sont mises en jeu. Elles te sont montrées avant de lancer.</li>
            <li><b>Si le défenseur vide ta jauge</b>, ce qui dépasse de son renfort part en contre-offensive sur tes communes mises en jeu, l'une après l'autre. Ta vague le repousse d'abord ; ce qui dépasse repart à l'attaque.</li>
          </ol>
          <p class="gd-p">Ce qui est pris reste pris, des deux côtés. Une seule offensive à la fois. Tu ne peux la dissoudre que si personne ne pousse sur tes communes, et un bouclier ne protège pas une commune mise en jeu. Elle s'arrête quand l'un des deux a tout pris, ou si plus personne n'envoie d'énergie pendant 24 h.</p>
          <p class="gd-p">Le siège simple ne change pas. Ton offensive se suit dans <b>Mon front</b>, une offensive contre toi dans <b>Défendre</b>.</p>
        </details>
""")

p = os.path.join(R, 'data/nouveautes.json'); d = json.load(open(p, encoding='utf-8'))
L = "🎯 Nouveau : l'offensive. Sur la fiche de siège d'une commune ennemie, « Ouvrir une offensive ici » : 2 à 5 communes du même joueur qui se touchent, prises l'une après l'autre. Ton énergie passe à la suivante et chaque prise donne +5 % de dégâts. Mais tu mises autant de communes que tu en vises : si le défenseur vide ta jauge, il peut te les prendre. Le siège simple ne change pas. Tout est expliqué dans QG › Guide."
assert d[0]['date'] == '2026-12-13'
if L in d[0]['nouveautes']: print('nouveautes.json : déjà fait')
else:
    d[0]['nouveautes'].insert(0, L)
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('nouveautes.json : ok')
