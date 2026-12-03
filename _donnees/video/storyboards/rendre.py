import asyncio, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1260, 'height': 1000})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8610/_story.html')
        await pg.wait_for_function('window.PRET > 0', timeout=120000)
        print('communes', await pg.evaluate('window.PRET'), errs)
        for i in ('v1', 'v2', 'v5'):
            await (await pg.query_selector('#' + i)).screenshot(path=f'/home/claude/video-promo/storyboard-{i}.png')
        await b.close()
asyncio.run(main())
