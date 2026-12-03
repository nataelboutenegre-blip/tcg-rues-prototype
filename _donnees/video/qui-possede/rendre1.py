import asyncio, base64, sys, os, time
from playwright.async_api import async_playwright
ville = int(sys.argv[1]); mode = sys.argv[2]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1080, 'height': 1920})
        pg.on('pageerror', lambda e: print('ERR', e))
        await pg.goto(f'http://localhost:8612/ville.html?i={ville}')
        await pg.wait_for_function('window.PRET > 0', timeout=120000)
        t0 = time.time()
        if mode == 'cles':
            for f in [int(x) for x in sys.argv[3].split(',')]:
                d = await pg.evaluate(f'window.image({f})'); open(f'cle-{ville}-{f}.jpg', 'wb').write(base64.b64decode(d.split(',')[1]))
            print('clés', round(time.time() - t0, 1))
        else:
            a, z = int(sys.argv[3]), int(sys.argv[4]); os.makedirs(f'img{ville}', exist_ok=True)
            for f in range(a, z):
                d = await pg.evaluate(f'window.image({f})'); open(f'img{ville}/f_{f:04d}.jpg', 'wb').write(base64.b64decode(d.split(',')[1]))
            print(a, z, round(time.time() - t0, 1))
        await b.close()
asyncio.run(main())
