# patch589 : le fil du Mess (idée d'ASMFCB, 6/12 : « comme avec la roue, un tableau qui dit qui a gagné quoi »).
# En bas de la fenêtre du Mess, sous les trois jeux : les 8 derniers gros lots de la semaine (triples de la machine,
# recensements parfaits, 421) et la journée du joueur. Données : mess_journal() (_sql/s3-107-mess-journal.sql).
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

# le bloc, après le corps de la machine (donc sous les trois jeux)
rep('app.js', """        <p class="mess-note">Chaque symbole a la même chance sur chaque rotor : un triple tombe 1 fois sur 216. Les tickets ne s’achètent pas et la machine n’en rend jamais. Pas de lingots ici.</p>
      </div>
""", """        <p class="mess-note">Chaque symbole a la même chance sur chaque rotor : un triple tombe 1 fois sur 216. Les tickets ne s’achètent pas et la machine n’en rend jamais. Pas de lingots ici.</p>
      </div>
      <div class="mess-fil" data-mess="fil" hidden></div>
""")
rep('app.js', """function messFenMaj(){
  const fen = messFen;
  if(!fen || !fen.isConnected || !MESS) return;""", """// patch589 : le fil du Mess
let messFil = null, messFilLu = 0;
async function messFilCharger(force){
  const age = Date.now() - messFilLu;
  if(age < (force ? 6000 : 60000)) { messFilRendre(); return; }
  messFilLu = Date.now();
  try{
    const { data, error } = await sb.rpc('mess_journal');
    if(error){ if(fonctionAbsente(error)) messFilLu = Date.now() + 3600000; return; }
    messFil = data || null;
  }catch(e){ return; }
  messFilRendre();
}
const MESS_FIL_JEU = { machine: 'Machine', rec: 'Recensé', des: '421' };
function messFilGain(g){
  g = g || {};
  return [g.terra ? `${g.terra} paquet${g.terra > 1 ? 's' : ''} Terra` : '', g.tp ? `+${g.tp} TP` : '', g.energie ? `+${g.energie} ⚡` : '',
          g.lingots ? `+${g.lingots} lingot${g.lingots > 1 ? 's' : ''}` : ''].filter(Boolean).join(' · ');
}
function messFilRendre(){
  const el = messFen && messFen.querySelector('[data-mess="fil"]');
  if(!el) return;
  const F = messFil;
  if(!F){ el.hidden = true; return; }
  const lots = Array.isArray(F.lots) ? F.lots : [], m = F.moi || {};
  const L = (MESS && MESS.machine && MESS.machine.lots) || {};
  const nom = (x) => x.jeu === 'machine' ? ((L[x.res] && L[x.res].nom) || 'Triple')
                   : x.jeu === 'rec' ? 'Recensement parfait'
                   : ({ '421sec': '421 du premier coup', as: 'Trois as', '421': '4 2 1' })[x.res] || x.res;
  const signe = (x) => x.jeu === 'machine' && MESS_SP[x.res] ? `<span class="mess-sy">${messSp(x.res) + messSp(x.res) + messSp(x.res)}</span>`
                     : `<span class="mess-fil-jeu">${MESS_FIL_JEU[x.jeu] || ''}</span>`;
  const ligne = (x) => `<div class="mess-fil-l">${signe(x)}<div class="mess-fil-qui"><div><b>${echapperTexte(x.pseudo || 'Un joueur')}</b> · ${echapperTexte(nom(x))}</div><div class="mess-fil-bas"><small>${roueIlya(x.le)}</small><em>${messFilGain(x.gain)}</em></div></div></div>`;
  const n = Number(m.parties) || 0;
  el.innerHTML = `<h3>Le fil du Mess</h3>
    ${lots.length ? lots.map(ligne).join('') : '<p class="mess-fil-vide">Aucun gros lot cette semaine. Le premier sera ici.</p>'}
    <div class="mess-fil-moi">Ta journée au Mess : <b>${n} partie${n > 1 ? 's' : ''}</b>${n ? ` · ${m.tickets} ticket${m.tickets > 1 ? 's' : ''} joué${m.tickets > 1 ? 's' : ''}${messFilGain(m) ? ' · ' + messFilGain(m) : ''}` : ''}</div>`;
  el.hidden = false;
}
function messFenMaj(){
  const fen = messFen;
  if(!fen || !fen.isConnected || !MESS) return;
  messFilCharger(true);   // patch589""")
rep('app.js', """async function messRecAction(fen, rpc){
  if(fen.classList.contains('tourne')) return;""", """async function messRecAction(fen, rpc){
  if(fen.classList.contains('tourne')) return;
  setTimeout(() => { if(messFen) messFilCharger(true); }, 3500);   // patch589 : après le dévoilement""")
rep('app.js', """async function messDesAction(fen, rpc, args){
  if(fen.classList.contains('tourne')) return;""", """async function messDesAction(fen, rpc, args){
  if(fen.classList.contains('tourne')) return;
  setTimeout(() => { if(messFen) messFilCharger(true); }, 3500);   // patch589""")

rep('style.css', ".mess-note{ font-size:11.5px; color:var(--brume); line-height:1.45; margin:0; }", """.mess-note{ font-size:11.5px; color:var(--brume); line-height:1.45; margin:0; }
/* patch589 : le fil du Mess */
.mess-fil{ margin:0 14px 14px; border-radius:12px; background:#121a28; border:1px solid rgba(169,188,212,.14); padding:10px 12px; }
.mess-fil[hidden]{ display:none; }
.mess-fil h3{ margin:0 0 6px; font:800 15px var(--titre); text-transform:uppercase; letter-spacing:.05em; color:var(--brume); }
.mess-fil-l{ display:flex; align-items:center; gap:8px; padding:6px 0; border-top:1px solid rgba(169,188,212,.08); font-size:13px; }
.mess-fil h3 + .mess-fil-l{ border-top:0; }
.mess-fil-l .mess-sy .mess-sp{ width:18px; height:18px; }
.mess-fil-jeu{ flex:none; width:62px; text-align:center; font:700 10.5px var(--texte); text-transform:uppercase; letter-spacing:.03em; color:var(--c-legendaire);
  background:rgba(240,180,41,.1); border:1px solid rgba(240,180,41,.3); border-radius:6px; padding:3px 2px; }
.mess-fil-qui{ flex:1; min-width:0; line-height:1.3; }
.mess-fil-bas{ display:flex; justify-content:space-between; align-items:baseline; gap:8px; flex-wrap:wrap; margin-top:1px; }
.mess-fil-bas small{ color:var(--brume); font-size:11px; }
.mess-fil-bas em{ font-style:normal; font-weight:600; color:var(--c-legendaire); font-size:12px; white-space:nowrap; }
.mess-fil-vide{ margin:4px 0; color:var(--brume); font-size:13px; }
.mess-fil-moi{ margin-top:6px; padding-top:8px; border-top:1px solid rgba(169,188,212,.14); font-size:12.5px; color:var(--brume); }
.mess-fil-moi b{ color:#fff; }""")
