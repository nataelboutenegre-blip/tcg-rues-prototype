# Banc de « Pouce » : le vrai jeu (dépôt servi en local) devant un faux serveur Supabase, captures 390 × 844 à l'échelle 2.
# python3 banc-pouce.py <port> accueil|jeu
import asyncio, sys, json, base64, time, re, os, unicodedata, datetime
from urllib.parse import urlparse, parse_qsl, unquote
from playwright.async_api import async_playwright
PORT, QUOI = sys.argv[1], sys.argv[2]
W, H = 390, 844
def dates(x):
    if isinstance(x, dict): return {k: dates(v) for k, v in x.items()}
    if isinstance(x, list): return [dates(v) for v in x]
    if isinstance(x, str):
        m = re.match(r'^@now([+-]\d+)m$', x)
        if m: return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=int(m.group(1)))).isoformat()
    return x
F = dates(json.load(open('faux-pouce.json')))
PHASE = {'n': '1'}
def val(sorte, nom, defaut):
    for ph in sorted(F.get('phases', {}), reverse=True):
        if ph <= PHASE['n'] and nom in F['phases'][ph].get(sorte, {}): return F['phases'][ph][sorte][nom]
    return F.get(sorte, {}).get(nom, defaut)
UID = F['uid']
def b64(d): return base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip('=')
exp = int(time.time()) + 86400 * 30
jwt = b64({'alg':'HS256','typ':'JWT'}) + '.' + b64({'sub': UID, 'exp': exp, 'role': 'authenticated', 'aud': 'authenticated'}) + '.x'
user = {'id': UID, 'aud': 'authenticated', 'role': 'authenticated', 'email': 'demo@exemple.fr', 'app_metadata': {}, 'user_metadata': {}, 'created_at': '2026-10-01T10:00:00Z'}
session = {'access_token': jwt, 'refresh_token': 'r', 'expires_in': 86400*30, 'expires_at': exp, 'token_type': 'bearer', 'user': user}
def norm(s): return ''.join(ch for ch in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(ch) != 'Mn')
vus = {}
async def route(r):
    u = r.request.url
    if 'supabase.co' not in u:
        if 'localhost' in u: return await r.continue_()
        return await r.abort()
    J = lambda b: r.fulfill(status=200, content_type='application/json', body=json.dumps(b))
    if '/auth/v1/user' in u: return await J(user)
    if '/auth/v1/' in u: return await J(session)
    if '/rest/v1/rpc/' in u:
        nom = u.split('/rest/v1/rpc/')[1].split('?')[0]; vus[nom] = vus.get(nom, 0) + 1
        if nom == 'communes_publiques_chercher':
            q = norm((json.loads(r.request.post_data or '{}').get('p_texte') or '').strip())
            return await J([x[1] for x in F['chercher'] if x[0].startswith(q)][:8])
        return await J(val('rpc', nom, None))
    if '/rest/v1/' in u:
        t = u.split('/rest/v1/')[1].split('?')[0]; rep = val('tables', t, [])
        total = len(rep); rg = r.request.headers.get('range'); q = re.search(r'offset=(\d+)', u); l = re.search(r'limit=(\d+)', u)
        if rep and 'commune_code' in rep[0]:
            rep = sorted(rep, key=lambda x: x['commune_code'])
            for k, v in parse_qsl(urlparse(u).query):
                if k != 'commune_code': continue
                op, x = v.split('.', 1); x = unquote(x)
                if op == 'gte': rep = [y for y in rep if y['commune_code'] >= x]
                if op == 'gt': rep = [y for y in rep if y['commune_code'] > x]
                if op == 'lt': rep = [y for y in rep if y['commune_code'] < x]
            total = len(rep)
        if rg and '-' in rg: a0, a1 = rg.split('-'); rep = rep[int(a0):int(a1) + 1]
        elif q or l: o = int(q.group(1)) if q else 0; rep = rep[o:o + (int(l.group(1)) if l else 100000)]
        return await r.fulfill(status=200, content_type='application/json', body=json.dumps(rep), headers={'content-range': '*/%d' % total})
    if '/storage/' in u:
        m = re.search(r'/communes/([A-Za-z0-9]+)\.jpg', u)
        if m and os.path.exists(m.group(1) + '.jpg'): return await r.fulfill(status=200, content_type='image/jpeg', body=open(m.group(1) + '.jpg', 'rb').read())
        return await r.abort()
    return await J(None)
VISER = "const viser = (z) => { entrerPleinEcran(); const wrap = document.getElementById('mapWrap'); const p = project(45.0279, 3.0832), ech = echelleCarte(); mapZoom = Math.min(zoomMaxCarte(), z); mapPanX = wrap.clientWidth / 2 - p.x * MAP_W * ech * mapZoom; mapPanY = wrap.clientHeight * 0.42 - p.y * MAP_H * ech * mapZoom; applyMapTransform(); renderMapOverlay(); demanderDessin(); const w = wrap.getBoundingClientRect(); return { z: mapZoom, zmax: zoomMaxCarte(), wrap: [w.x, w.y, w.width, w.height], cible: [w.x + p.x * MAP_W * ech * mapZoom + mapPanX, w.y + p.y * MAP_H * ech * mapZoom + mapPanY] }; };"
PAUSE = lambda ms: 'new Promise(r => setTimeout(r, %d))' % ms
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=2, locale='fr-FR', timezone_id='Europe/Paris', is_mobile=True, has_touch=True)
        loc = dict(F.get('local', {}))
        if QUOI == 'jeu': loc.update({'sb-yzcgroprydxhbwaufkdu-auth-token': json.dumps(session), 'tf-deja-joue': '1'})
        else: loc = {}
        await ctx.add_init_script('(() => { const L = ' + json.dumps(loc) + '; for(const k in L) localStorage.setItem(k, L[k]); })()')
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.route('**/*', route)
        await pg.goto(f'http://localhost:{PORT}/' + F.get('url', ''), wait_until='domcontentloaded')
        async def photo(nom, **k): await pg.screenshot(path=f'cap/{nom}.png', **k)
        os.makedirs('cap', exist_ok=True)
        if QUOI == 'accueil':
            await pg.wait_for_timeout(4000)
            geo = await pg.evaluate('''(async () => { const s = document.getElementById('lpCp'); const y = s.getBoundingClientRect().top + scrollY - 70; window.scrollTo(0, y); await %s; return { y: scrollY, vis: !!document.getElementById('cpRecherche').offsetParent }; })()''' % PAUSE(600))
            print('accueil', geo)
            await photo('a0')
            await pg.click('#cpRecherche'); await pg.wait_for_timeout(300); await photo('a1')
            for i, ch in enumerate('Saint-Flou'):
                await pg.keyboard.type(ch); await pg.wait_for_timeout(650); await photo('t%02d' % (i + 1))
            print('résultats', await pg.evaluate("[...document.querySelectorAll('#cpResultats li')].map(l => l.textContent.trim())"))
            pos = await pg.evaluate("(() => { const b = document.querySelector('#cpResultats [data-cp-ref=\"saint-flour-15\"]'); const r = b.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; })()")
            print('bouton résultat', pos)
            await pg.click('#cpResultats [data-cp-ref="saint-flour-15"]'); await pg.wait_for_timeout(2500)
            await pg.evaluate('''(async () => { const f = document.getElementById('cpFiche'); window.scrollTo(0, f.getBoundingClientRect().top + scrollY - 118); document.activeElement && document.activeElement.blur(); await %s; })()''' % PAUSE(700))
            vp = await pg.evaluate('''(() => { const q = s => { const x = document.querySelector(s).getBoundingClientRect(); return [x.x, x.y, x.width, x.height]; }; return { viens: q('[data-cp-viens]'), qui: q('.cp-qui'), fiche: q('#cpFiche') }; })()''')
            print('fiche à l\'écran', vp); json.dump(vp, open('cap/fiche-ecran.json', 'w'))
            geo = await pg.evaluate('''(async () => { const f = document.getElementById('cpFiche'); const r = f.getBoundingClientRect(); const y0 = scrollY; const q = s => { const e = f.querySelector(s); if(!e) return null; const x = e.getBoundingClientRect(); return [x.x, x.y + scrollY, x.width, x.height]; };
                return { y0, fiche: [r.x, r.y + scrollY, r.width, r.height], viens: q('[data-cp-viens]'), qui: q('.cp-qui'), mini: q('#cpMini'), texte: f.innerText.slice(0, 400) }; })()''')
            print('fiche', json.dumps(geo, ensure_ascii=False))
            y0 = max(0, geo['fiche'][1] - 150); haut = min(geo['fiche'][3] + 170, 1500)
            await photo('f0'); await photo('fiche', full_page=True, clip={'x': 0, 'y': y0, 'width': W, 'height': haut})
            json.dump({'y0': y0, 'haut': haut, 'geo': geo, 'resultat': pos}, open('cap/accueil.json', 'w'))
        else:
            await pg.wait_for_timeout(F.get('attente', 7000))
            print('départ', await pg.evaluate('''(async () => { for(const b of document.querySelectorAll('button')){ if(/Plus tard/.test(b.textContent) && b.offsetParent) b.click(); }
                document.querySelectorAll('.voile-ba, .voile-accueil, #guideVoile, #guideBulle').forEach(e => { e.hidden = true; e.style.display = 'none'; });
                const t = document.querySelector('.tab[data-tab=territoire]'); if(t) t.click(); await %s;
                return { miens: collectionMap.size, autres: othersMap.size, siege: typeof SIEGE !== 'undefined' && SIEGE, s2: SAISON2 }; })()''' % PAUSE(2500)))
            await photo('m0')
            print('carte', await pg.evaluate('''(async () => { VISER viser(8); await %s; viser(44); await %s; window.__cible = viser(44); await %s; return window.__cible; })()'''.replace('VISER', VISER) % (PAUSE(2500), PAUSE(4500), PAUSE(1500))))
            await photo('m1')
            print('panneau', await pg.evaluate('''(async () => { ouvrirPanneau('15187', window.__cible.cible[0], window.__cible.cible[1]); await %s;
                const p = document.getElementById('mapPanneau'); const b = [...p.querySelectorAll('button')].find(x => /Assiéger/.test(x.textContent)); const r = b ? b.getBoundingClientRect() : null; const pr = p.getBoundingClientRect();
                return { texte: p.innerText.slice(0, 300), bouton: r ? [r.x, r.y, r.width, r.height] : null, panneau: [pr.x, pr.y, pr.width, pr.height] }; })()''' % PAUSE(1500)))
            await photo('m2')
            PHASE['n'] = '2'
            print('siège', await pg.evaluate('''(async () => { await majEnergie(); await ouvrirSiege('15187'); await %s; SG.n = Math.max(1, sgResteNet()); sgRendre(); await %s; const b = document.getElementById('sgBoite'); const go = b.querySelector('.pc-go'); const r = go.getBoundingClientRect();
                return { go: go.textContent.trim(), pos: [r.x, r.y, r.width, r.height], haut: b.scrollHeight, vis: b.clientHeight, texte: b.innerText.slice(0, 500) }; })()''' % (PAUSE(1500), PAUSE(1200))))
            await photo('s1')
            PHASE['n'] = '3'
            print('vague', await pg.evaluate('''(async () => { const b = document.getElementById('sgBoite'); b.querySelector('.pc-go').click(); await %s; return { texte: b.innerText.slice(0, 500), min: (b.querySelector('.sg-minuteur') || {}).innerText }; })()''' % PAUSE(3500)))
            await photo('s2')
            PHASE['n'] = '4'
            print('prise', await pg.evaluate('''(async () => { sgFermer(); fermerPanneau(); await sgChargerMes(); await Promise.all([loadMyCollection(), loadOthersPossessions()]); renderMapOverlay(); if(typeof demanderDessin === 'function') demanderDessin(); await %s;
                notifier({ type: 'succes', titre: 'Saint-Flour est à toi !', texte: 'Ton siège a rempli la jauge.' }); await %s;
                const n = document.querySelector('#notifs .notif'); const r = n ? n.getBoundingClientRect() : null;
                return { mienne: collectionMap.has('15187'), autres: othersMap.has('15187'), notif: r ? [n.className, r.x, r.y, r.width, r.height] : null }; })()''' % (PAUSE(2500), PAUSE(900))))
            await photo('c1')
        print('RPC:', ' '.join(f'{k}×{v}' for k, v in sorted(vus.items()))); print('ERR:', errs[:6])
        await b.close()
asyncio.run(main())
