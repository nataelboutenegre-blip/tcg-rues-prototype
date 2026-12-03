# patch585 : saison 4, les capitales au classement des clans (serveur : s4-4, capitales_etat()).
# Rien ne s'affiche tant que clans_s3.capitale_points vaut 0 (il passe à 2 000 le jour J avec s4-2).
# Classement des clans : 👑 et le nom des capitales tenues ; un bloc « Capitales » (qui tient quoi) ; fiche d'une capitale :
# un bandeau ; règles : un paragraphe.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('app.js', "function clScoreServeur(c){   // patch466", r"""// patch585 : les capitales (s4-4). Rien tant que capitale_points vaut 0.
const S4_CAP_CODES = { ES28079: 'Madrid', CH351: 'Berne', BE21004: 'Bruxelles', LU0304: 'Luxembourg', IT058091: 'Rome', DE11000000: 'Berlin', NL0363: 'Amsterdam', PT1106: 'Lisbonne' };
const S4_CAP_ORDRE = ['Paris', 'Madrid', 'Rome', 'Berlin', 'Lisbonne', 'Amsterdam', 'Bruxelles', 'Berne', 'Luxembourg'];
let CAPS = null, capsLu = 0;
async function capsCharger(force){
  if(!CLANS || (!force && Date.now() - capsLu < 60e3)) return;
  capsLu = Date.now();
  try{
    const { data, error } = await sb.rpc('capitales_etat');
    if(error || !data) return;
    const avant = JSON.stringify(CAPS);
    CAPS = data;
    document.body.classList.toggle('capitales-on', capsOn());
    if(avant !== JSON.stringify(CAPS)){ try{ if(clanCache) renderClan(); }catch(e){} }
  }catch(e){}
}
function capsOn(){ return !!(CAPS && Number(CAPS.points) > 0); }
function capNomDe(code){ code = String(code); return S4_CAP_CODES[code] || (/^751\d\d$/.test(code) ? 'Paris' : null); }
function capsDe(clanId){ return capsOn() ? (CAPS.capitales || []).filter(k => k.clan_id === clanId).map(k => k.capitale) : []; }
function capsBadge(clanId){ const l = capsDe(clanId); return l.length ? `<small class="cl-cap">👑 ${l.map(echapperTexte).join(' · ')}</small>` : ''; }
function capsBloc(){
  if(!capsOn()) return '';
  return `<div class="cap-bloc"><h3>Capitales <small>+${nbClan(CAPS.points)} points chacune au clan qui la tient</small></h3><div class="cap-grille">${S4_CAP_ORDRE.map(n => {
      const k = (CAPS.capitales || []).find(x => x.capitale === n);
      return `<div class="cap-l${k ? ' prise' : ''}"><span>👑 ${n}</span><span>${k ? `${blasonHtml(k.tag, k.couleur, true)}${echapperTexte(k.tag)}` : '<em>libre</em>'}</span></div>`;
    }).join('')}</div><p class="clan-note">Une capitale compte pour un clan tant qu’un de ses membres la tient. Paris : il faut au moins ${CAPS.paris_min || 11} arrondissements sur 20.</p></div>`;
}
function capsFiche(code){
  const nom = capNomDe(code);
  if(!nom || !capsOn()) return '';
  const k = (CAPS.capitales || []).find(x => x.capitale === nom);
  const qui = k ? `tenue par le clan <b>${echapperHtml(k.clan || k.tag)}</b>` : nom === 'Paris' ? `aucun clan n’en tient ${CAPS.paris_min || 11} arrondissements` : 'aucun clan ne la tient';
  return `<p class="cap-bandeau"><span aria-hidden="true">👑</span><span><b>${nom === 'Paris' ? 'Paris, capitale' : 'Capitale'}</b> · +${nbClan(CAPS.points)} points au classement des clans${nom === 'Paris' ? ` pour le clan qui tient au moins ${CAPS.paris_min || 11} arrondissements sur 20` : ' pour le clan qui la tient'} · ${qui}</span></p>`;
}
function clScoreServeur(c){   // patch466""")
rep('app.js', "<span class=\"cl-nom\">${echapperTexte(x.nom)}${!c ? candEtiquette(x) : ''}</span><span class=\"cl-score\">${nbClan(x.moyenne)}",
    "<span class=\"cl-nom\">${echapperTexte(x.nom)}${typeof capsBadge === 'function' ? capsBadge(x.clan_id) : ''}${!c ? candEtiquette(x) : ''}</span><span class=\"cl-score\">${nbClan(x.moyenne)}")
rep('app.js', "  const blocClassement = `<div class=\"clan-carte\"><h2>Classement des clans</h2>${lignesClassement}",
    "  if(typeof capsCharger === 'function') capsCharger();   // patch585\n  const blocClassement = `<div class=\"clan-carte\"><h2>Classement des clans</h2>${lignesClassement}${typeof capsBloc === 'function' ? capsBloc() : ''}")
rep('app.js', "${alerte}${typeof s3OrdreFiche === 'function' ? s3OrdreFiche(code, c, !!mienne, !!allie) : ''}",
    "${alerte}${typeof capsFiche === 'function' ? capsFiche(code) : ''}${typeof s3OrdreFiche === 'function' ? s3OrdreFiche(code, c, !!mienne, !!allie) : ''}")
rep('app.js', "    if(typeof s3Charger === 'function') s3Charger();   // patch456",
    "    if(typeof s3Charger === 'function') s3Charger();   // patch456\n    if(typeof capsCharger === 'function') capsCharger();   // patch585")
rep('style.css', '#panel-regles [data-s3]{ display:none !important; }', """#panel-regles [data-s3]{ display:none !important; }
/* patch585 : les capitales */
body.capitales-on #panel-regles [data-s3="capitales"]{ display:revert !important; }
.cl-cap{ display:block; font-size:.7rem; color:#F0B429; font-weight:600; margin-top:1px; }
.cap-bloc{ margin-top:14px; }
.cap-bloc h3{ font-size:.95rem; margin:0 0 6px; }
.cap-bloc h3 small{ display:block; font-weight:400; font-size:.72rem; color:#AEB8C8; }
.cap-grille{ display:grid; grid-template-columns:1fr 1fr; gap:6px; }
.cap-l{ display:flex; justify-content:space-between; align-items:center; gap:6px; padding:7px 9px; border-radius:10px; background:rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.08); font-size:.8rem; }
.cap-l.prise{ border-color:rgba(240,180,41,.45); background:rgba(240,180,41,.08); }
.cap-l em{ color:#7F8BA0; font-style:normal; }
.cap-l span:last-child{ display:flex; align-items:center; gap:4px; font-weight:700; }
.cap-bandeau{ display:flex; gap:8px; align-items:flex-start; margin:8px 0; padding:8px 10px; border-radius:10px; background:rgba(240,180,41,.1); border:1px solid rgba(240,180,41,.4); font-size:.78rem; line-height:1.35; }""")
rep('index.html', '            <p data-s3="ordres">', """            <p data-s3="capitales"><b>Capitales</b> (Front) : Paris, Madrid, Rome, Berlin, Lisbonne, Amsterdam, Bruxelles, Berne et Luxembourg. Tant qu'un membre d'un clan tient une capitale, son clan gagne <b>2 000 points</b> au classement des clans. Paris compte pour le clan dont les membres tiennent au moins <b>11 arrondissements sur 20</b>. Le Vatican reste une légendaire comme les autres. Les capitales sont marquées d'une couronne sur la carte.</p>
            <p data-s3="ordres">""")
print('patch585 terminé')
