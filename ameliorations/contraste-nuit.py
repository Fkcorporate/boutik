import asyncio
from playwright.async_api import async_playwright
A=open('audit.js').read()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        m=await c.new_page()
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Maison Awa'); await m.fill('#s_owner','Konan'); await m.evaluate("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("closeModal&&closeModal();me={id:'owner',role:'owner'};setTheme('nuit');db.settings.essentiel=true;db.settings.features=Object.assign(db.settings.features||{},{facile:true});db.settings.ownerUi='';save();go('home')")
        S=[('accueil',"go('home')"),('vendre',"go('vendre')"),('panier',"addToCart(db.products[0].id,2,'manuel','u');openCart()"),('plus',"cart=newCart();go('plus')"),('stock',"go('stock')"),('ventes',"go('ventes')"),
           ('u_accueil',"db.settings.ownerUi='ultra';save();go('home')"),('u_vendre',"go('vendre')"),('u_vendre2',"tapProduct(db.products[0].id);render()"),('u_payer',"ultraPay()"),('u_tel',"ultraPhone&&ultraPhone()"),('u_prod',"cart=newCart();ultraProd()"),('u_prod2',"UP.step=2;ultraProdDraw()"),('u_mode',"closeModal();go('mode')"),
           ('vendeuse_u',"closeModal();me={id:db.employees[0].id,role:'emp'};db.employees[0].ui='ultra';save();go('vendre')"),('vendeuse_poste',"go('poste')"),('vendeuse_ess',"db.employees[0].ui='';save();go('vendre')"),('vendeuse_ventes',"go('ventes')"),('vendeuse_poste2',"go('poste')")]
        for n,js in S:
            try: await m.evaluate(js)
            except Exception as e: print(n,'JS',str(e)[:80]); continue
            await m.wait_for_timeout(500)
            for pos in [0,1]:
                if pos: await m.evaluate("window.scrollTo(0,99999);document.querySelectorAll('.sheet,.modal .bd').forEach(x=>x.scrollTop=99999)"); await m.wait_for_timeout(250)
                r=await m.evaluate(A)
                for x in r: print(n, x)
        await b.close()
asyncio.run(main())
