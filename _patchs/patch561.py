# patch561 : les échanges du Front pour les joueurs sans clan (s3-92, idée de Panours)
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

# 1. la fiche d'une commune sur la carte : « Proposer un échange · 1 par jour sans clan »
rep('app.js', """  if(allie && enFrontClan()){}   // la suite des notes, comme avant""",
"""  let echSolo = '';   // patch561 : échange sans clan (s3-92, idée de Panours)
  if(!allie && !mienne && c.joueurId && !echInter && enFrontClan() && CLANS){
    const e = clanEch.etat, so = e && e.solo;
    if(so && so.ouvert && (e.clan === false || !clansCarte.get(c.joueurId))){
      const raison = so.raison || '';
      echSolo = `<button class="pc-action pc-ech-inter" data-pc="ech-solo"${raison ? ` disabled title="${echapperHtml(raison)}"` : ''}><span aria-hidden="true">🤝</span>Proposer un échange <small>· 1 par jour sans clan</small></button>${raison ? `<p class="pc-note">${echapperHtml(raison)}</p>` : ''}`;
    }
  }
  if(allie && enFrontClan()){}   // la suite des notes, comme avant""")
rep('app.js', "}</div>` : ''}${echInter}${btActions}", "}</div>` : ''}${echInter}${echSolo}${btActions}")
rep('app.js', """  if(quoi === 'ech-inter'){ const o = othersMap.get(code); if(o && o.joueurId) eccDemarrer(o, code, true); return; }   // patch398""",
"""  if(quoi === 'ech-inter'){ const o = othersMap.get(code); if(o && o.joueurId) eccDemarrer(o, code, true); return; }   // patch398
  if(quoi === 'ech-solo'){ const o = othersMap.get(code); if(o && o.joueurId) eccDemarrer(o, code, 'solo'); return; }   // patch561""")

# 2. le bandeau de la carte et l'envoi
rep('app.js', "recoit: code, nom: o.nom, tier: eccTier(o), inter: !!inter, avant:", "recoit: code, nom: o.nom, tier: eccTier(o), inter: !!inter, solo: inter === 'solo', avant:")
rep('app.js', "${echCarte.inter ? 'Échange entre clans' : 'Échange'} avec", "${echCarte.solo ? 'Échange sans clan' : echCarte.inter ? 'Échange entre clans' : 'Échange'} avec")
rep('app.js', "const { data, error } = await sb.rpc(echCarte.inter ? 'clan_ech_inter_proposer' : 'clan_ech_proposer', { p_cible:",
              "const { data, error } = await sb.rpc(echCarte.solo ? 'clan_ech_solo_proposer' : echCarte.inter ? 'clan_ech_inter_proposer' : 'clan_ech_proposer', { p_cible:")

# 3. l'étiquette des propositions, et le bloc de l'onglet Clan pour les joueurs sans clan
rep('app.js', "${x.inter ? ' · <span class=\"ce-inter\">entre clans</span>' : ''} · ${ceDans(x.expire_le)}</div>",
              "${x.solo ? ' · <span class=\"ce-inter\">sans clan</span>' : x.inter ? ' · <span class=\"ce-inter\">entre clans</span>' : ''} · ${ceDans(x.expire_le)}</div>")
rep('app.js', "function blocEchangesClan(){", """function blocEchangesSolo(){   // patch561 : les échanges sans clan (s3-92)
  const e = clanEch.etat, so = e && e.solo;
  if(!enFrontClan() || !e || e.clan !== false || !so || !so.ouvert) return '';
  const prop = (x, recu) => `<div class="ce-prop"><div>
      <div class="ce-qui">${recu ? `<b>${echapperTexte(x.pseudo)}</b> te propose` : `à <b>${echapperTexte(x.pseudo)}</b> · en attente`} · ${ceDans(x.expire_le)}</div>
      <div class="ce-troc">${ceCommune(recu ? x.recoit : x.donne, x.tier)}<span class="ce-fl" aria-hidden="true">⇄</span>${ceCommune(recu ? x.donne : x.recoit, x.tier)}</div>
      ${recu ? `<div class="ce-attente">Tu donnes ${echapperTexte(x.donne.nom)}, tu reçois ${echapperTexte(x.recoit.nom)}.</div>` : ''}</div>
    <div class="ce-actions">${recu ? `<button type="button" class="bq-btn" data-ce-accepter="${Number(x.id)}">Accepter</button><button type="button" class="bq-btn secondaire" data-ce-refuser="${Number(x.id)}">Refuser</button>`
                                  : `<button type="button" class="bq-btn secondaire" data-ce-annuler="${Number(x.id)}">Annuler</button>`}</div></div>`;
  const recus = e.recus || [], envoyes = e.envoyes || [];
  return `<div class="clan-carte ce-bloc ce-solo"><div class="ce-tete"><h2>Échanges sans clan</h2><span class="puce">${so.fait ? 'fait aujourd’hui' : '<b>1</b> par jour'}</span></div>
    ${recus.length ? `<h3 class="ce-h3">Reçus</h3>${recus.map(x => prop(x, true)).join('')}` : ''}
    <h3 class="ce-h3">Proposer un échange</h3>
    <p class="clan-note">${so.raison ? echapperTexte(so.raison) : 'Sur la carte du Front, touche une commune d’un autre joueur puis « Proposer un échange », et choisis une de tes communes de même rareté.'}</p>
    ${envoyes.length ? `<h3 class="ce-h3">Envoyés</h3>${envoyes.map(x => prop(x, false)).join('')}` : ''}
    <ul class="clan-regles"><li>Sans clan, tu peux échanger avec n’importe quel joueur : un autre joueur sans clan, ou un membre de clan. <b>Un échange par jour</b>, remis à zéro à minuit.</li><li>Une commune contre une commune <b>de même rareté</b>. Pas de commune en garnison, prise il y a moins de 24 h ou échangée il y a moins de 48 h.</li><li>L’autre joueur a 24 h pour répondre ; 2 propositions en attente au plus.</li></ul>
  </div>`;
}
function blocEchangesClan(){""")
rep('app.js', """      <p class="clan-note">Ou attends qu'un chef t'invite : son invitation apparaîtra ici.</p>
    </div>`;""", """      <p class="clan-note">Ou attends qu'un chef t'invite : son invitation apparaîtra ici.</p>
    </div>${blocEchangesSolo()}`;""")

# 4. la cloche : le libellé, et l'état des échanges repris pour la carte
rep('app.js', "te propose un échange ${x.inter ? 'entre clans' : 'de clan'}`,   // patch398", "te propose un échange ${x.solo ? 'sans clan' : x.inter ? 'entre clans' : 'de clan'}`,   // patch398, patch561")
rep('app.js', "  NC.d = { journal, sieges, ech, clanE, alertes,", "  if(clanE && typeof clanE === 'object') clanEch.etat = clanE;   // patch561 : la carte sait tout de suite si l'échange sans clan est possible\n  NC.d = { journal, sieges, ech, clanE, alertes,")

# 5. les Règles
rep('index.html', "un cran de rareté d'écart</b> (légendaire contre épique, épique contre rare…).</p><!-- patch341, patch398, patch425, patch542 -->",
"un cran de rareté d'écart</b> (légendaire contre épique, épique contre rare…). <b>Sans clan</b> : tu peux échanger avec n'importe quel joueur (sans clan, ou membre d'un clan depuis 48 h) en touchant sa commune sur la carte, puis « Proposer un échange » ; <b>un échange sans clan par jour</b>, remis à zéro à minuit, même rareté, compte de plus de 48 h, 2 propositions en attente au plus. Un membre de clan peut aussi proposer un échange à un joueur sans clan, un par jour.</p><!-- patch341, patch398, patch425, patch542, patch561 -->")

# 6. le bandeau : la bonne limite pour un échange sans clan
rep('app.js', "${echCarte.inter ? ' Un échange par jour avec chaque clan, remis à zéro à minuit.' : ''}</span></div>",
              "${echCarte.solo ? ' Un échange sans clan par jour, remis à zéro à minuit.' : echCarte.inter ? ' Un échange par jour avec chaque clan, remis à zéro à minuit.' : ''}</span></div>")
