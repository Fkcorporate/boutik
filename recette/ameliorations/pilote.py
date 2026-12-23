import asyncio, json, urllib.request as U
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Maison Awa'); await m.fill('#s_owner','Konan'); await m.evaluate("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("closeModal&&closeModal();me={id:'owner',role:'owner'};go('home')")
        await m.evaluate("vitQuick()"); await m.wait_for_timeout(5000); await m.evaluate("closeModal&&closeModal();1")
        for k in range(4):
            await m.evaluate("cart=newCart();go('vendre');addToCart(db.products[0].id,1,'manuel','u');addToCart(db.products[1].id,1,'manuel','u');addToCart(db.products[2].id,1,'manuel','u')")
            await m.wait_for_timeout(900+300*k); await m.evaluate("openCart();setPay('cash');checkout();closeModal()")
        for v in ['stock','plus','ventes','alertes','plus']: await m.evaluate(f"go('{v}')"); await m.wait_for_timeout(150)
        await m.evaluate("setTimeout(()=>{ throw new Error('Essai erreur pilote') },0)"); await m.wait_for_timeout(300)
        await m.evaluate("const s=db.sales[0]; correctSale(s.id)"); await m.wait_for_timeout(500); await m.evaluate("checkout();closeModal()")
        await m.evaluate("syncNow()"); await m.wait_for_timeout(1800)
        print('local', await m.evaluate("JSON.stringify(pilDay()).slice(0,300)"))
        a=await (await b.new_context(viewport={'width':1280,'height':900})).new_page()
        await a.goto('http://localhost:3311/fabio'); await a.wait_for_timeout(600); await a.fill('#pw','TestAdmin12345'); await a.click('#lf button'); await a.wait_for_timeout(1000)
        await a.evaluate("BK.pilot()"); await a.wait_for_timeout(800); await a.screenshot(path='A_pilote.png')
        print('ERR', E); await b.close()
    print('healthz', U.urlopen('http://localhost:3311/healthz').read().decode())
asyncio.run(main())
