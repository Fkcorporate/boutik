import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.add_init_script("window.__said=[];Object.defineProperty(window,'speechSynthesis',{value:{cancel(){},speak(u){window.__said.push(u.text)},getVoices(){return []}},configurable:true});window.SpeechSynthesisUtterance=function(t){this.text=t}")
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Maison Awa'); await m.fill('#s_owner','Konan'); await m.evaluate("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("closeModal&&closeModal();me={id:'owner',role:'owner'};db.settings.essentiel=true;db.settings.ownerUi='';save();go('home')"); await m.wait_for_timeout(400)
        btn="(document.querySelector('.voxb')? (document.querySelector('.voxb').classList.contains('on')?'ON':'OFF'):'absent')"
        res=[]
        for v in ['home','vendre','stock','plus','ventes']:
            await m.evaluate(f"go('{v}')"); await m.wait_for_timeout(150); res.append(v+':'+await m.evaluate(btn))
        print('Essentiel', res)
        await m.evaluate("window.__said=[];document.querySelector('.voxb').click()"); await m.wait_for_timeout(600); print('après clic', await m.evaluate(btn), await m.evaluate("window.__said"))
        await m.evaluate("window.__said=[];go('vendre');addToCart(db.products[0].id,1,'manuel','u');openCart()"); await m.wait_for_timeout(400); print('total annoncé', await m.evaluate("window.__said"))
        await m.evaluate("closeModal();cart=newCart();window.__said=[];document.querySelector('.voxb').click()"); await m.wait_for_timeout(500); print('coupée', await m.evaluate(btn))
        await m.evaluate("window.__said=[];addToCart(db.products[0].id,1,'manuel','u');openCart()"); await m.wait_for_timeout(400); print('total silencieux', await m.evaluate("window.__said"))
        await m.evaluate("closeModal();cart=newCart();db.settings.ownerUi='ultra';save();go('vendre')"); await m.wait_for_timeout(400)
        print('ultra', await m.evaluate(btn)); await m.evaluate("window.__said=[];document.querySelector('.ub-ic').click()"); await m.wait_for_timeout(200); print('bouton écouter ultra (voix coupée)', await m.evaluate("window.__said"))
        await m.reload(); await m.wait_for_timeout(1200); await m.evaluate("me={id:'owner',role:'owner'};render()"); await m.wait_for_timeout(300); print('après rechargement', await m.evaluate(btn))
        await m.evaluate("go('mode')"); await m.wait_for_timeout(300); print('interrupteur page mode', await m.evaluate("[...document.querySelectorAll('.voxsw')].map(x=>x.checked)"))
        print('ERR',E); await b.close()
asyncio.run(main())
