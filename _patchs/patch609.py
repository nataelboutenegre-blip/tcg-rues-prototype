# patch609 : les paquets du soir (idée de Bonjean, 16/12). Serveur : _sql/s4-17-paquets-du-soir.sql.
# Dans Tirage (Front), de 21 h à minuit : une carte « 15 paquets offerts » et un bouton pour les récupérer, une fois par soir.
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else '.'
def rep(f, a, b, n=1):
    p = os.path.join(R, f); t = open(p, encoding='utf-8').read()
    if t.count(a) != n:
        if b in t: print(f'{f} : déjà fait'); return
        raise SystemExit(f'{f} : {t.count(a)} occurrence(s) au lieu de {n} pour {a[:90]!r}')
    open(p, 'w', encoding='utf-8').write(t.replace(a, b)); print(f'{f} : ok')

rep('index.html', """      <div class="rdf" id="roueFront" hidden></div><!-- patch343 : la roue du Front -->""",
    """      <div class="ps que-front" id="paquetsSoir" hidden></div><!-- patch609 : les paquets du soir -->
      <div class="rdf" id="roueFront" hidden></div><!-- patch343 : la roue du Front -->""")

rep('app.js', """async function chargerRoue(){""", r"""// ---------- patch609 : les paquets du soir (de 21 h à minuit, une fois par soir) ----------
var PS = { etat: null, lu: 0, vol: false, minuteur: null };
async function psCharger(){
  if(typeof sb === 'undefined' || !SAISON2) return;
  try{ const { data, error } = await sb.rpc('paquets_soir_etat'); PS.etat = error ? null : data; PS.lu = Date.now(); }catch(e){ PS.etat = null; }
  psRendre();
}
function psRendre(){
  const el = document.getElementById('paquetsSoir');
  if(!el) return;
  const E = PS.etat;
  const voir = !!(E && E.actif && E.ouvert && !E.deja && E.possible && !(typeof enTerra === 'function' && enTerra()));
  el.hidden = !voir;
  if(!voir){ el.innerHTML = ''; return; }
  const n = Number(E.paquets) || 15, fin = E.ferme_le ? new Date(E.ferme_le).getTime() - Date.now() : 0;
  el.innerHTML = `<div class="ps-lune">🌙</div><div class="ps-t"><b>Les paquets du soir</b><span>${n} paquets offerts${fin > 0 ? ` · encore ${formatDuree(fin)}` : ''}</span></div>
    <button type="button" class="ps-go" data-ps="1"${PS.vol ? ' disabled' : ''}>${PS.vol ? 'Un instant…' : `Récupérer mes ${n} paquets`}</button>`;
}
document.addEventListener('click', async (e) => {
  const b = e.target.closest('[data-ps]');
  if(!b || b.disabled || PS.vol) return;
  PS.vol = true; psRendre();
  const { data, error } = await sb.rpc('paquets_soir_recuperer');
  PS.vol = false;
  if(error){ notifier({ type: 'erreur', titre: 'Paquets du soir', texte: messageLisible(error.message) }); await psCharger(); return; }
  if(PS.etat) PS.etat.deja = true;
  psRendre();
  const n = Number(data && data.paquets) || 15;
  notifier({ type: 'succes', titre: `${n} paquets du soir !`, texte: `${n * 5} cartes à tirer. Ouvre-les ici, un paquet après l'autre.` });
  if(typeof loadPackStatus === 'function') await loadPackStatus();
  if(typeof verifierTiragesEnAttente === 'function') verifierTiragesEnAttente();
});
setInterval(() => { if(document.visibilityState === 'visible' && Date.now() - PS.lu > 55000) psCharger(); }, 60000);
async function chargerRoue(){
  psCharger();   // patch609""")

p = os.path.join(R, 'style.css'); t = open(p, encoding='utf-8').read()
CSS = """
/* ---------- patch609 : les paquets du soir ---------- */
.ps{ display:flex; align-items:center; gap:12px; margin:0 0 14px; padding:12px 14px; border-radius:16px; border:1.5px solid rgba(240,180,41,.55);
  background:linear-gradient(135deg, rgba(41,56,110,.95), rgba(14,24,52,.95)); box-shadow:0 8px 24px rgba(0,0,0,.35); text-align:left; }
.ps[hidden]{ display:none; }
.ps-lune{ flex:none; width:42px; height:42px; border-radius:50%; background:rgba(240,180,41,.16); display:flex; align-items:center; justify-content:center; font-size:22px; }
.ps-t{ flex:1; min-width:0; display:flex; flex-direction:column; gap:2px; }
.ps-t b{ font:800 1.15rem/1.05 var(--titre); letter-spacing:.03em; text-transform:uppercase; color:#FFD98A; }
.ps-t span{ font-size:.8rem; color:#C9D6EA; }
.ps-go{ flex:none; min-height:44px; max-width:44%; border:0; border-radius:12px; background:#F0B429; color:#0A1428; font:800 .95rem/1.1 var(--titre); letter-spacing:.02em; padding:6px 12px; cursor:pointer; }
.ps-go:disabled{ opacity:.6; }
"""
if 'patch609 : les paquets du soir' in t: print('style.css : déjà fait')
else: open(p, 'w', encoding='utf-8').write(t.rstrip('\n') + '\n' + CSS); print('style.css : ok')
