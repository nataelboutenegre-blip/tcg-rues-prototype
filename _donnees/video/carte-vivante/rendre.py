import asyncio, base64, sys, os, time
from playwright.async_api import async_playwright
frames = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 and sys.argv[1] == 'cles' else None
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1080, 'height': 1920})
        pg.on('pageerror', lambda e: print('ERR', e))
        await pg.goto('http://localhost:8611/film.html')
        await pg.wait_for_function('window.PRET > 0', timeout=120000)
        print('jours aux images', await pg.evaluate('window.jours()'))
        os.makedirs('img', exist_ok=True); t0 = time.time()
        if frames:
            for f in frames:
                d = await pg.evaluate(f'window.image({f})'); open(f'cle-{f}.jpg', 'wb').write(base64.b64decode(d.split(',')[1])); print(f, await pg.evaluate('window.etat()'), round(time.time() - t0, 1))
        else:
            a, z = int(sys.argv[1]), int(sys.argv[2])
            for f in range(a, z):
                d = await pg.evaluate(f'window.image({f})'); open(f'img/f_{f:04d}.jpg', 'wb').write(base64.b64decode(d.split(',')[1]))
                if f % 60 == 0: print(f, round(time.time() - t0, 1), flush=True)
        await b.close()
asyncio.run(main())
