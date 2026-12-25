import asyncio
from playwright.async_api import async_playwright
R=[]
def rec(n,ok,x=''): R.append(ok); print(('✓' if ok else '✗'),n,'→',x)
SHOP={'latitude':5.3599,'longitude':-3.9811}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,geolocation={**SHOP,'accuracy':20},permissions=['geolocation'])
        m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Boutique Cocody'); await m.fill('#s_owner','Awa'); await m.evaluate("document.getElementById('s_pin').value='246810';const d=document.getElementById('s_demo');if(d)d.checked=false;doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("closeModal&&closeModal();me={id:'owner',role:'owner'};setFeat('geo',true);setFeat('shifts',true);db.employees.push({id:'e1',name:'Fatou',role:'vendeur',active:true,geoAck:now()});save();geoSetShop();1"); await m.wait_for_timeout(1500)
        await m.evaluate("go(VIEWS.equipe?'equipe':'controle')"); await m.wait_for_timeout(400)
        await m.evaluate("[...document.querySelectorAll('h3')].find(h=>/Position des vendeurs/.test(h.innerText))?.scrollIntoView({block:'start'})"); 
        rec('Position boutique enregistrée', await m.evaluate("!!geoShop()"))
        has=await m.evaluate("/Refuser le badge hors de la boutique/.test(document.body.innerText)"); rec('Réglage visible', has)
        await m.evaluate("db.settings.shopGeo.strict=true;save();render();[...document.querySelectorAll('h3')].find(h=>/Position des vendeurs/.test(h.innerText))?.scrollIntoView({block:'start'})"); await m.wait_for_timeout(300); await m.screenshot(path='g1_reglage.png')
        # 1. vendeuse à la boutique
        await m.evaluate("me={id:'e1',role:'vendeur'};view='vendre';render();openShiftSheet()"); await m.wait_for_timeout(300)
        await m.evaluate("doOpenShift();1"); await m.wait_for_timeout(2000)
        rec('Sur place : caisse ouverte', await m.evaluate("!!openShift('e1')"), await m.evaluate("JSON.stringify(openShift('e1')&&openShift('e1').geoOpen)"))
        await m.evaluate("db.shifts.forEach(s=>{if(s.user==='e1'){s.status='fermé';s.end=now()}});save()")
        # 2. vendeuse à 3 km : refus
        await c.set_geolocation({'latitude':5.3870,'longitude':-3.9811,'accuracy':20}); await m.wait_for_timeout(11000)
        await m.evaluate("view='vendre';render();openShiftSheet()"); await m.wait_for_timeout(300)
        await m.evaluate("doOpenShift();1"); await m.wait_for_timeout(2500)
        rec('Loin : code du patron demandé', await m.evaluate("!!document.getElementById('auth')"), await m.evaluate("document.querySelector('#auth .mut')?.innerText"))
        await m.screenshot(path='g2_code.png')
        await m.evaluate("document.getElementById('auth').querySelector('[data-k=x]')?.click()"); await m.wait_for_timeout(200)
        await m.evaluate("const a=document.getElementById('auth');if(a){const btn=[...a.querySelectorAll('button')].find(b=>/Annuler/.test(b.innerText));btn&&btn.click()}"); await m.wait_for_timeout(500)
        st=await m.evaluate("({open:!!openShift('e1'),modal:document.getElementById('ov')?.innerText||'',log:db.log[0].action})"); rec('Sans code : badge refusé, message clair', not st['open'] and 'Badge impossible' in st['modal'] and st['log']=='Badge refusé hors boutique', st['log'])
        await m.screenshot(path='g3_refus.png')
        # 3. patron donne son code
        await m.evaluate("closeModal();openShiftSheet()"); await m.wait_for_timeout(200); await m.evaluate("doOpenShift();1"); await m.wait_for_timeout(2500)
        for k in '246810': await m.click(f'#auth [data-k="{k}"]'); await m.wait_for_timeout(60)
        await m.wait_for_timeout(1200)
        sh=await m.evaluate("(s=>s&&{f:s.geoForced,g:!!s.geoOpen})(openShift('e1'))"); rec('Avec le code du patron : ouvert et noté', bool(sh) and 'km' in (sh['f'] or ''), sh)
        await m.evaluate("me={id:'owner',role:'owner'};go('alertes')"); await m.wait_for_timeout(400)
        rec('Alerte patron : badge refusé', 'Badge refusé hors de la boutique' in await m.inner_text('#main'))
        await m.screenshot(path='g4_alerte.png')
        await m.evaluate("go('controle')"); await m.wait_for_timeout(400)
        rec('Contrôle : pastille « avec votre code »', 'Badgé hors boutique avec votre code' in await m.inner_text('#main'))
        await m.screenshot(path='g5_controle.png',full_page=False)
        # 4. option désactivée : on badge loin, signalé seulement
        await m.evaluate("db.settings.shopGeo.strict=false;db.shifts.forEach(s=>{if(s.user==='e1'){s.status='fermé';s.end=now()}});me={id:'e1',role:'vendeur'};save();openShiftSheet()"); await m.wait_for_timeout(200)
        await m.evaluate("doOpenShift();1"); await m.wait_for_timeout(800)
        rec('Option éteinte : badge permis (signalé)', await m.evaluate("!!openShift('e1')&&!document.getElementById('auth')"))
        rec('Aucune erreur JS', not E, E)
        print('TOTAL',len(R),'OK',sum(R),'KO',len(R)-sum(R)); await b.close()
asyncio.run(main())
