import asyncio
from playwright.async_api import async_playwright
INIT="""window.__said=[];const VS=[{lang:'fr-FR',name:'eSpeak French',localService:true},{lang:'fr-FR',name:'Google français',localService:false},{lang:'fr-CA',name:'Microsoft Sylvie Online (Natural) - French (Canada)',localService:false},{lang:'fr-FR',name:'Microsoft Denise Online (Natural) - French (France)',localService:false},{lang:'en-GB',name:'Google UK English Female',localService:false}];
Object.defineProperty(window,'speechSynthesis',{value:{cancel(){},speak(u){window.__said.push((u.voice?u.voice.name:'-')+' | r'+u.rate+' | '+u.text);u.onend&&setTimeout(u.onend,10)},getVoices(){return VS},addEventListener(){}},configurable:true});
window.SpeechSynthesisUtterance=function(t){this.text=t};
window.Audio=function(src){this.play=()=>{window.__said.push('VOIX ENREGISTRÉE');setTimeout(()=>this.onended&&this.onended(),10);return Promise.resolve()};this.pause=()=>{}};"""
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
        print('ordre', await m.evaluate("voxList('fr').map(v=>v.name)"))
        await t('auto', "vox('total',18500,1)")
        await t('lente', "voxOptsSet({rate:.85});vox('total',18500,1)")
        await t('choix google', "voxOptsSet({rate:1});voxPick('fr','Google français')")
        await t('voix française enregistrée', "db.settings.voxRec={fr:{rendre:'data:audio/webm;base64,AAAA'}};vox('rendre',1500,1)")
        await t('monnaie tapée (attente)', "cart=newCart();addToCart(db.products[0].id,1,'manuel','u');openCart();document.getElementById('given').value='20000';updChange()", 900)
        await m.evaluate("closeModal();cart=newCart();go('voix')"); await m.wait_for_timeout(400); await m.evaluate("document.querySelectorAll('.toast').forEach(t=>t.remove())"); await m.screenshot(path='N1_voix.png', full_page=True)
        await m.evaluate("voxBetter()"); await m.wait_for_timeout(300); await m.screenshot(path='N2_conseil.png')
        print('ERR',E); await b.close()
asyncio.run(main())
