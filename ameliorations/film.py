import asyncio
from playwright.async_api import async_playwright
async def main():
    prev=0
    async with async_playwright() as p:
        b=await p.chromium.launch(); E=[]
        c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True); v=await c.new_page(); v.on('pageerror',lambda e:E.append(str(e)))
        await v.goto('http://localhost:3311/v/maison-awa')
        for t in [900,4300,9000,9250,9500,9900]:
            await v.wait_for_timeout(t - (0 if t==900 else prev)); prev=t
            await v.screenshot(path=f'f_{t}.png')
        await v.wait_for_timeout(1500); await v.screenshot(path='f_after.png')
        print('film retiré', await v.evaluate("!document.querySelector('.film')"))
        await v.reload(); await v.wait_for_timeout(1200); print('2e visite : film ?', await v.evaluate("!!document.querySelector('.film')"))
        print('ERR',E); await b.close()

asyncio.run(main())
