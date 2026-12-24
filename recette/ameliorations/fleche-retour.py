import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
        m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Maison Awa'); await m.fill('#s_owner','Konan'); await m.evaluate("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("closeModal&&closeModal();me={id:'owner',role:'owner'};go('home')"); await m.wait_for_timeout(300)
        has=lambda: m.evaluate("!!document.querySelector('.backb')")
        print('accueil a une flèche ?', await has())
        await m.evaluate("go('plus')"); print('plus (onglet) ?', await has())
        await m.evaluate("go('voix')"); await m.wait_for_timeout(300); print('voix ?', await has()); await m.screenshot(path='b1.png')
        await m.evaluate("go('mode')"); await m.wait_for_timeout(200)
        await m.click('.backb'); await m.wait_for_timeout(200); print('retour ->', await m.evaluate("view"))
        await m.click('.backb'); await m.wait_for_timeout(200); print('retour ->', await m.evaluate("view"))
        await m.evaluate("NAV.length=0;view='bilan';render()"); await m.click('.backb'); await m.wait_for_timeout(200); print('sans historique ->', await m.evaluate("view"))
        await m.evaluate("setTheme('nuit');go('voix')"); await m.wait_for_timeout(400); await m.screenshot(path='b2.png')
        await m.evaluate("setTheme('jour');db.settings.ownerUi='ultra';save();go('mode')"); await m.wait_for_timeout(400); await m.screenshot(path='b3.png')
        print('ERR',E); await b.close()
asyncio.run(main())
