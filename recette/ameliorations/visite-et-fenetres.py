import asyncio
from playwright.async_api import async_playwright
R=[]
def rec(n,ok,x=''): R.append(ok); print(('✓' if ok else '✗'),n,'→',x)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); E=[]
        c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,locale='fr-FR',geolocation={'latitude':5.33,'longitude':-4.08},permissions=['geolocation'])
        await c.add_init_script("try{localStorage.setItem('bt_tourtest','1')}catch(e){}")
        m=await c.new_page(); m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Test'); await m.fill('#s_owner','Awa'); await m.fill('#s_pin','246810'); await m.click('#s_demo + span'); await m.click('text=Créer ma boutique'); await m.wait_for_timeout(2200)
        rec('Patronne : visite affichée', await m.evaluate("!!document.getElementById('tour')&&document.getElementById('tour').style.display!=='none'"))
        await m.evaluate("modal('Un message','<p>Bonjour</p>')"); await m.wait_for_timeout(700)
        rec('Une fenêtre s\'ouvre : la visite se met en pause', await m.evaluate("document.getElementById('tour').style.display==='none'"))
        await m.screenshot(path='p1.png')
        await m.evaluate("closeModal()"); await m.wait_for_timeout(700)
        rec('Fenêtre fermée : la visite revient à la même étape', await m.evaluate("document.getElementById('tour').style.display===''&&/1 sur/i.test(document.querySelector('#tour .tbub').innerText)"))
        await m.click('#tour .tskip')
        # vendeuse avec avis de position au premier login
        await m.evaluate("setFeat('geo',true);db.employees.push({id:'e1',name:'Fatou',role:'vendeur',active:true,ui:'normal',pin:pinHash('4321')});save();logout&&logout()"); await m.wait_for_timeout(800)
        await m.click('.ub:has-text("Fatou")'); 
        for k in '4321': await m.click(f'#ppad button:has-text("{k}")'); await m.wait_for_timeout(60)
        await m.wait_for_timeout(2500)
        st=await m.evaluate("({ov:(document.getElementById('ov')||{}).innerText||'',tour:!!document.getElementById('tour')&&document.getElementById('tour').style.display!=='none'})")
        rec('Vendeuse : l\'avis de position s\'affiche seul, sans la visite par-dessus', 'Position du téléphone' in st['ov'] and not st['tour'], st['ov'][:40])
        await m.screenshot(path='p2.png')
        await m.click("#ov button:has-text(\"J'ai compris\")"); await m.wait_for_timeout(2500)
        t=await m.evaluate("(document.querySelector('#tour .tbub')||{}).innerText||''"); rec('Après « J\'ai compris » : la visite commence', 'Commencez ici' in t, t[:40]); await m.screenshot(path='p3.png')
        rec('Aucune erreur JS', not E, E)
        print('TOTAL',len(R),'OK',sum(R)); await b.close()
asyncio.run(main())
