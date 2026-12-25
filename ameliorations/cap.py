import asyncio
from playwright.async_api import async_playwright
U='http://localhost:3311/v/maison-awa'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); E=[]
        c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=3,is_mobile=True,has_touch=True); v=await c.new_page(); v.on('pageerror',lambda e:E.append(str(e)))
        await v.goto(U); await v.wait_for_timeout(3500); await v.screenshot(path='m1.png')
        await v.evaluate("scrollTo(0, document.querySelector('.rail')?document.querySelector('.rail').getBoundingClientRect().top+scrollY-90:900)"); await v.wait_for_timeout(1500); await v.screenshot(path='m2.png')
        await v.evaluate("scrollTo(0, document.getElementById('grid')?document.getElementById('grid').getBoundingClientRect().top+scrollY-170:1600)"); await v.wait_for_timeout(1500); await v.screenshot(path='m3.png')
        g=await v.evaluate("D.items[0].id"); await v.evaluate(f"openProd('{g}')"); await v.wait_for_timeout(1500); await v.screenshot(path='m4.png')
        await v.evaluate("closeSheet()"); await v.wait_for_timeout(400)
        await v.evaluate("quickAdd(D.items[0].id);quickAdd(D.items[4].id);quickAdd(D.items[6].id)"); await v.wait_for_timeout(600); await v.evaluate("openCart()"); await v.wait_for_timeout(1200); await v.screenshot(path='m5.png')
        d=await (await b.new_context(viewport={'width':1440,'height':900},device_scale_factor=1.5)).new_page(); d.on('pageerror',lambda e:E.append(str(e)))
        await d.goto(U); await d.wait_for_timeout(3500); await d.screenshot(path='d1.png')
        await d.evaluate("scrollTo(0, document.querySelector('.rail')?document.querySelector('.rail').getBoundingClientRect().top+scrollY-80:800)"); await d.wait_for_timeout(1500); await d.screenshot(path='d2.png')
        await d.evaluate(f"openProd('{g}')"); await d.wait_for_timeout(1500); await d.screenshot(path='d3.png')
        print('ERR',E); await b.close()
asyncio.run(main())
