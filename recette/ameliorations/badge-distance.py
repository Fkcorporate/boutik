import asyncio
from playwright.async_api import async_playwright
R=[]
def rec(n,ok,x=''): R.append(ok); print(('✓' if ok else '✗'),n,'→',x)
B='http://localhost:3311'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); E=[]
        mk=lambda g: b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,geolocation=g,permissions=['geolocation'])
        co=await mk({'latitude':5.3599,'longitude':-3.9811,'accuracy':20}); cv=await mk({'latitude':5.3870,'longitude':-3.9811,'accuracy':20})
        m=await co.new_page(); m.on('pageerror',lambda e:E.append('P:'+str(e)))
        await m.goto(B+'/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Boutique Cocody'); await m.fill('#s_owner','Awa'); await m.evaluate("document.getElementById('s_pin').value='246810';const d=document.getElementById('s_demo');if(d)d.checked=false;doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("closeModal&&closeModal();me={id:'owner',role:'owner'};setFeat('geo',true);setFeat('shifts',true);db.employees.push({id:'e1',name:'Fatou',role:'vendeur',active:true,geoAck:now()});save();geoSetShop();1"); await m.wait_for_timeout(1500)
        await m.evaluate("db.settings.shopGeo.strict=true;save()")
        await m.evaluate(f"document.getElementById('srv')||go('reglages');1"); await m.wait_for_timeout(300)
        await m.evaluate(f"(()=>{{const i=document.getElementById('srv')||Object.assign(document.createElement('input'),{{id:'srv'}});if(!i.isConnected)document.body.appendChild(i);i.value='{B}';enableOnline()}})()"); await m.wait_for_timeout(2500); await m.evaluate("closeModal&&closeModal();syncNow()"); await m.wait_for_timeout(2000)
        code=await m.evaluate("pairCode()"); rec('Boutique en ligne', code.startswith('BOUTIK1'))
        await m.evaluate("go('home')")
        v=await cv.new_page(); v.on('pageerror',lambda e:E.append('V:'+str(e)))
        await v.goto(B+'/app/'); await v.wait_for_timeout(800); await v.evaluate(f"joinShop({code!r})"); await v.wait_for_timeout(2500)
        rec('Téléphone vendeuse connecté', await v.evaluate("!!SYNC.cfg&&db.employees.some(e=>e.id==='e1')"))
        await v.evaluate("me={id:'e1',role:'vendeur'};view='vendre';render();openShiftSheet()"); await v.wait_for_timeout(300)
        await v.evaluate("doOpenShift();1"); await v.wait_for_timeout(2500)
        rec('Choix proposé : à distance ou code', await v.evaluate("!!document.getElementById('bhR')&&!!document.getElementById('bhC')"))
        await v.screenshot(path='d1_choix.png')
        await v.click('#bhR'); await v.wait_for_timeout(2500); await v.screenshot(path='d2_attente.png')
        rec('Vendeuse : en attente', await v.evaluate("!!document.querySelector('.brspin')"))
        # patron
        await m.evaluate("syncNow()"); await m.wait_for_timeout(5000)
        rec('Patron : la demande s\'ouvre seule', await m.evaluate("/veut ouvrir sa caisse/.test(document.getElementById('ov')?.innerText||'')"))
        await m.screenshot(path='d3_patron.png')
        await m.evaluate("[...document.querySelectorAll('#ov button')].find(b=>/Accepter/.test(b.innerText)).click()"); await m.wait_for_timeout(1500)
        await v.wait_for_function("typeof openShift==='function'&&!!openShift('e1')", timeout=20000)
        sh=await v.evaluate("openShift('e1').geoForced"); rec('Vendeuse : caisse ouverte après accord', 'distance' in sh, sh)
        await v.wait_for_timeout(600); await v.screenshot(path='d4_ouvert.png')
        # second : refus
        await v.evaluate("db.shifts.forEach(s=>{if(s.user==='e1'){s.status='fermé';s.end=now()}});save();syncNow()"); await v.wait_for_timeout(11500)
        await v.evaluate("closeModal&&closeModal();view='vendre';render();openShiftSheet()"); await v.wait_for_timeout(300); await v.evaluate("doOpenShift();1"); await v.wait_for_timeout(2500); await v.click('#bhR'); await v.wait_for_timeout(2500)
        await m.evaluate("closeModal&&closeModal();syncNow()"); await m.wait_for_timeout(5000)
        await m.evaluate("[...document.querySelectorAll('#ov button')].find(b=>/Refuser/.test(b.innerText)).click()"); await m.wait_for_timeout(1500)
        await v.wait_for_function("/Le patron a refusé/.test(document.getElementById('ov')?.innerText||'')", timeout=20000)
        rec('Refus : message à la vendeuse, caisse fermée', await v.evaluate("!openShift('e1')")); await v.screenshot(path='d5_refus.png')
        await m.evaluate("syncNow()"); await m.wait_for_timeout(2500); await m.evaluate("go('controle')"); await m.wait_for_timeout(500)
        rec('Contrôle patron : validé à distance', 'validé à distance' in await m.inner_text('#main'))
        rec('Aucune erreur JS', not E, E)
        print('TOTAL',len(R),'OK',sum(R),'KO',len(R)-sum(R)); await b.close()
asyncio.run(main())
