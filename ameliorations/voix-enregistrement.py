import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream'])
        c=await b.new_context(viewport={'width':390,'height':844},permissions=['microphone']); m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Maison Awa'); await m.fill('#s_owner','Konan'); await m.evaluate("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("closeModal&&closeModal();me={id:'owner',role:'owner'};db.settings.lang='dyu';save();go('voix')"); await m.wait_for_timeout(300)
        await m.evaluate("voxRec('rendre')"); await m.wait_for_timeout(2500); await m.evaluate("voxRec('rendre')"); await m.wait_for_timeout(800)
        print(await m.evaluate("Object.entries((db.settings.voxRec||{}).dyu||{}).map(([k,v])=>k+' '+v.slice(0,25)+' '+v.length)"), await m.evaluate("db.log[0].action+' '+db.log[0].detail"), E)
        await b.close()
asyncio.run(main())
