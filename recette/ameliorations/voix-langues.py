import asyncio
from playwright.async_api import async_playwright
INIT="""window.__said=[];const VS=[{lang:'fr-FR',name:'fr'},{lang:'en-GB',name:'en'},{lang:'ar-SA',name:'ar'}];
Object.defineProperty(window,'speechSynthesis',{value:{cancel(){},speak(u){window.__said.push((u.lang||'?')+' | '+u.text);u.onend&&setTimeout(u.onend,10)},getVoices(){return VS},addEventListener(){}},configurable:true});
window.SpeechSynthesisUtterance=function(t){this.text=t};
window.Audio=function(src){this.src=src;this.play=()=>{window.__said.push('ENREGISTREMENT');setTimeout(()=>this.onended&&this.onended(),10);return Promise.resolve()};this.pause=()=>{}};"""
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
        m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.add_init_script(INIT)
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Maison Awa'); await m.fill('#s_owner','Konan'); await m.evaluate("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("closeModal&&closeModal();me={id:'owner',role:'owner'};localStorage.setItem('boutik_voix','on');db.settings.essentiel=true;save();go('home')")
        async def t(label, js, wait=300):
            await m.evaluate("window.__said=[];"+js); await m.wait_for_timeout(wait); print(label, await m.evaluate("window.__said"))
        await t('fr total', "cart=newCart();addToCart(db.products[0].id,1,'manuel','u');openCart()")
        await m.evaluate("closeModal();cart=newCart();db.settings.lang='en';save()")
        await t('en total', "addToCart(db.products[0].id,1,'manuel','u');openCart()")
        await m.evaluate("closeModal();cart=newCart();db.settings.lang='ar';save()")
        await t('ar total', "addToCart(db.products[0].id,1,'manuel','u');openCart()")
        await m.evaluate("closeModal();cart=newCart();db.settings.lang='dyu';save()")
        await t('dioula sans enregistrement', "addToCart(db.products[0].id,1,'manuel','u');openCart()")
        await m.evaluate("closeModal();cart=newCart();db.settings.voxRec={dyu:{total:'data:audio/webm;base64,AAAA'}};save()")
        await t('dioula enregistré', "addToCart(db.products[0].id,1,'manuel','u');openCart()")
        await m.evaluate("closeModal();cart=newCart();db.settings.lang='fr';localStorage.setItem('boutik_voix_lang','en');save()")
        await t('choix téléphone anglais', "addToCart(db.products[0].id,2,'manuel','u');openCart()")
        await m.evaluate("closeModal();cart=newCart();db.settings.ownerUi='ultra';save();go('vendre')")
        await t('ultra écouter', "document.querySelector('.ub-ic').click()")
        await t('ultra payer', "tapProduct(db.products[0].id);ultraPay()")
        await t('ultra billets', "ultraGive(10000)")
        await m.evaluate("closeModal();cart=newCart();db.settings.ownerUi='';localStorage.setItem('boutik_voix_lang','auto');db.settings.lang='dyu';save();go('voix')"); await m.wait_for_timeout(400)
        await m.evaluate("document.querySelectorAll('.toast').forEach(t=>t.remove())"); await m.screenshot(path='L1_voix_dioula.png', full_page=True)
        await m.evaluate("db.settings.lang='fr';localStorage.setItem('boutik_voix_lang','en');go('voix')"); await m.wait_for_timeout(400); await m.evaluate("document.querySelectorAll('.toast').forEach(t=>t.remove())"); await m.screenshot(path='L2_voix_en.png', full_page=True)
        await m.evaluate("go('mode')"); await m.wait_for_timeout(300); print('ligne langue', await m.evaluate("[...document.querySelectorAll('.it')].map(x=>x.innerText).filter(x=>/Langue de la voix/.test(x))"))
        print('ERR',E); await b.close()
asyncio.run(main())
