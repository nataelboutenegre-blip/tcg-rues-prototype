# patch608 : trois suggestions des joueurs (14/12, « ok vas-y pour 3, 1 et 4 »). Serveur : _sql/s4-16-suggestions.sql.
#  1. Roue du Front : la case « Paquet Front » (5 tirages à ouvrir dans Tirage), à la place du « Paquet Terra » (Bonjean)
#  3. Quêtes Terra : réclamées toutes seules quand le jeu les lit (elles ne donnent que des TP, sans plafond) (H34VEN)
#  4. Coffre du clan : les intérêts de la nuit affichés, et dans le journal (Arkhannou)
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

# 1. la roue
rep('app.js', """  terra:   { c1: '#4BE09A', c2: '#178553', puce: '#2FBF78', ic: 't', muet: true, fort: true },""",
    """  terra:   { c1: '#4BE09A', c2: '#178553', puce: '#2FBF78', ic: 't', muet: true, fort: true },
  paquet:  { c1: '#3B5C9C', c2: '#0F1F42', puce: '#F0B429', ic: 'f', muet: true, fort: true },   // patch608 : le paquet du Front""")
rep('app.js', """  if(ic === 't') return `<g transform="scale(${s})">""",
    """  if(ic === 'f') return `<g transform="scale(${s})"><rect x="-6.5" y="-9" width="13" height="18" rx="2.5" fill="#FFF6DC" stroke="#7a4f0e" stroke-width="1.4"/><rect x="-4" y="-6.5" width="8" height="7" rx="1" fill="#F0B429"/><path d="M-3.6 3.2 H3.6 M0 3.2 V7" stroke="#7a4f0e" stroke-width="1.5" stroke-linecap="round"/></g>`;   // patch608
  if(ic === 't') return `<g transform="scale(${s})">""")
rep('app.js', """    ic: e && l ? 'el' : e ? 'e' : l ? 'l' : Number(k.terra) > 0 ? 't' : Number(k.tp) > 0 ? 'tp' : Number(k.relance) ? 'r' : 's' };   // patch351""",
    """    ic: e && l ? 'el' : e ? 'e' : l ? 'l' : Number(k.paquet) > 0 ? 'f' : Number(k.terra) > 0 ? 't' : Number(k.tp) > 0 ? 'tp' : Number(k.relance) ? 'r' : 's' };   // patch351, patch608""")
rep('app.js', """  const e = Number(k.energie) || 0, l = Number(k.lingots) || 0, t = Number(k.terra) || 0, tp = Number(k.tp) || 0;
  if(Number(k.relance))""", """  const e = Number(k.energie) || 0, l = Number(k.lingots) || 0, t = Number(k.terra) || 0, tp = Number(k.tp) || 0, pf = Number(k.paquet) || 0;   // patch608
  if(Number(k.relance))""")
rep('app.js', """t ? `${t} paquet${t > 1 ? 's' : ''} Terra` : '',
          tp ? `+${tp} TP` : '']""", """t ? `${t} paquet${t > 1 ? 's' : ''} Terra` : '', pf ? `${pf} paquet${pf > 1 ? 's' : ''} Front` : '',
          tp ? `+${tp} TP` : '']""")
rep('app.js', """  if(t) parts.push(`+${t} paquet${t > 1 ? 's' : ''} Terra`);
  let note;""", """  if(t) parts.push(`+${t} paquet${t > 1 ? 's' : ''} Terra`);
  const pf = Number(d.paquet) || 0;   // patch608
  if(pf) parts.push(`+${pf} paquet${pf > 1 ? 's' : ''} Front`);
  let note;""")
rep('app.js', """  else note = 'À ouvrir dans Terra';
  const g = document.getElementById('rdfGain'), el = document.getElementById('roueFront');""",
    """  else if(pf) note = '5 cartes à tirer dans Tirage';   // patch608
  else note = 'À ouvrir dans Terra';
  const g = document.getElementById('rdfGain'), el = document.getElementById('roueFront');""")
rep('app.js', """${t ? '<button type="button" class="rdf-gain-go" data-rdf="terra">Aller dans Terra</button>' : ''}`;""",
    """${t ? '<button type="button" class="rdf-gain-go" data-rdf="terra">Aller dans Terra</button>' : pf ? '<button type="button" class="rdf-gain-go" data-rdf="paquet">Ouvrir le paquet</button>' : ''}`;""")
rep('app.js', """  g.className = 'rdf-gain' + (parts.length > 1 || t ? ' long' : '');""",
    """  g.className = 'rdf-gain' + (parts.length > 1 || t || pf ? ' long' : '');""")
rep('app.js', """  if(e.target.closest('[data-rdf="terra"]')){ roueGainCacher(); ncAller('terra', 'tirage'); return; }""",
    """  if(e.target.closest('[data-rdf="terra"]')){ roueGainCacher(); ncAller('terra', 'tirage'); return; }
  if(e.target.closest('[data-rdf="paquet"]')){ roueGainCacher(); ncAller('front', 'tirage'); setTimeout(() => { if(typeof verifierTiragesEnAttente === 'function') verifierTiragesEnAttente(); }, 400); return; }   // patch608""")

# 3. les quêtes Terra réclamées toutes seules
rep('app.js', """  quetesTout = (data || []).map(q => nomsS3() && q.detail ? { ...q, detail: String(q.detail).replace('Dans le QG', 'Dans l’Arcade').replace('dans le QG', 'dans l’Arcade') } : q);   // patch455
  renderObjectifs();""", """  quetesTout = (data || []).map(q => nomsS3() && q.detail ? { ...q, detail: String(q.detail).replace('Dans le QG', 'Dans l’Arcade').replace('dans le QG', 'dans l’Arcade') } : q);   // patch455
  if(quetesAuto()) return;   // patch608 : les quêtes Terra finies se réclament seules, la liste est relue ensuite
  renderObjectifs();""")
rep('app.js', """async function loadQuetes(){""", """// patch608 : une quête Terra finie (que des TP, sans plafond) se réclame toute seule ; celles du Front (énergie plafonnée) restent à la main
var QAUTO = { vol: false, vus: new Set() };
function quetesAuto(){
  if(QAUTO.vol) return false;
  const l = (quetesTout || []).filter(q => q.mode === 'terra' && q.reclamable && !q.reclame && !(Number(q.energie) > 0) && q.id !== 'f_bonus'
                                     && !QAUTO.vus.has(q.id + '|' + q.categorie + '|' + (q.categorie === 'jour' ? new Date().toDateString() : '')));
  if(!l.length) return false;
  QAUTO.vol = true;
  (async () => {
    let tp = 0; const noms = [];
    for(const q of l){
      QAUTO.vus.add(q.id + '|' + q.categorie + '|' + (q.categorie === 'jour' ? new Date().toDateString() : ''));
      try{ const { data, error } = await sb.rpc('reclamer_quete', { p_id: q.id }); if(!error){ tp += Number(data && data[0] && data[0].points) || 0; noms.push(q.titre); } }catch(e){}
    }
    QAUTO.vol = false;
    if(noms.length) notifier({ type: 'succes', titre: noms.length > 1 ? `${noms.length} quêtes Terra accomplies` : 'Quête Terra accomplie', texte: (tp ? `+${tp.toLocaleString('fr-FR')} TP reçus. ` : '') + (noms.length > 1 ? '' : noms[0]) });
    await loadQuetes();
  })();
  return true;
}
async function loadQuetes(){""")

# 4. le coffre du clan
rep('app.js', """  const sens = { depot: 'a déposé', retrait: 'a retiré', blocage: 'a bloqué les retraits', deblocage: 'a rouvert les retraits' };""",
    """  const sens = { depot: 'a déposé', retrait: 'a retiré', blocage: 'a bloqué les retraits', deblocage: 'a rouvert les retraits', interets: 'de la nuit' };   // patch608""")
rep('app.js', """${J.map(x => `<li><b>${x.moi ? 'Toi' : echapperHtml(x.pseudo || '?')}</b>""",
    """${J.map(x => `<li><b>${x.sens === 'interets' ? '🌙 Intérêts' : x.moi ? 'Toi' : echapperHtml(x.pseudo || '?')}</b>""")
rep('app.js', """    <p class="clan-note">Tout le clan voit qui dépose et qui retire. Ce que tu déposes reste au clan si tu pars. Le coffre repart à zéro avec la saison.</p></div>`;""",
    """    <p class="clan-note">${Number(C.interet) > 0 ? `🌙 Chaque nuit, le coffre rapporte <b>${Math.round(Number(C.interet) * 100)} %</b> de ce qu’il contient (arrondi en dessous), jusqu’à ${C.max} ${ICONE_LINGOT}. ` : ''}Tout le clan voit qui dépose et qui retire. Ce que tu déposes reste au clan si tu pars. Le coffre repart à zéro avec la saison.</p></div>`;   // patch608""")
