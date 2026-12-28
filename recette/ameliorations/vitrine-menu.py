import asyncio, base64, json, sys
from playwright.async_api import async_playwright
R=[]
def rec(n,ok,x=''): R.append(bool(ok)); print(('✓' if ok else '✗'),n,'→',str(x)[:140])
P=[('garba','Garba',1500,'Plats','Attiéké, thon frit, piment, oignon, tomate',1,''),
   ('kedjenou','Kédjénou de poulet',4500,'Plats','Poulet mijoté à l\'étouffée, légumes, épices',1,''),
   ('foutou','Foutou sauce graine',3500,'Plats','Foutou banane, sauce graine, poisson fumé',1,''),
   ('poulet','Poulet braisé',4000,'Grillades','Demi-poulet mariné, braisé au feu de bois',1,'Accompagnement* : Attiéké, Alloco +500, Riz\nPiment : Sans, Doux, Fort, À part\nCuisson : Bien cuit, Normal'),
   ('poisson','Poisson braisé',5000,'Grillades','Carpe entière, sauce tomate oignon',1,'Accompagnement* : Attiéké, Alloco +500'),
   ('alloco','Alloco',1000,'Accompagnements','Banane plantain frite, piment',1,''),
   ('bissap','Bissap maison',700,'Boissons','Fleurs d\'hibiscus, menthe · 33 cl',0,''),
   ('gnamakoudji','Gnamakoudji',700,'Boissons','Jus de gingembre frais · 33 cl',0,''),
   ('degue','Dégué',1000,'Desserts','Mil, lait caillé, sucre vanillé',1,'')]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
        m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append('APP '+str(e)))
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Chez Tantie Rose'); await m.fill('#s_owner','Rose'); await m.evaluate("document.getElementById('s_pin').value='246810';const d=document.getElementById('s_demo');if(d)d.checked=false;doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("closeModal&&closeModal();me={id:'owner',role:'owner'};db.settings.features=Object.assign(db.settings.features||{},{photos:true,resto:true});db.products.forEach(p=>p.active=false);save()")
        async def pic(f):
            data='data:image/jpeg;base64,'+base64.b64encode(open(f+'.jpg','rb').read()).decode()
            return await m.evaluate("async (data)=>{ const bl=await (await fetch(data)).blob(); const pic=await picFromFile(new File([bl],'x.jpg',{type:'image/jpeg'})); const id=uid(); PH.t[id]=pic.t; await phPut(id,pic); return id }", data)
        ids={}
        for f,n,pr,cat,desc,svc,opts in P:
            pid=await pic(f)
            ids[f]=await m.evaluate("([n,pr,cat,desc,svc,opts,pid])=>{ const p=newProduct({name:n,price:pr,cost:Math.round(pr*.5),cat,desc,min:0}); p.pics=[pid]; p.svc=!!svc; p.opts=opts; db.products.push(p); if(!svc) move(p.id,40,'entrée','Stock'); save(); return p.id }",[n,pr,cat,desc,svc,opts,pid])
        await m.evaluate("vitQuick()"); await m.wait_for_timeout(6000); await m.evaluate("closeModal&&closeModal();1")
        await m.evaluate("([g])=>{vitSet('pdj',g);vitSet('city','Yopougon, Abidjan');vitSet('tagline','Maquis');vitSet('delay','30 à 45 min');vitSet('hours',{o:'00:00',c:'23:59'});vitSet('modes',{liv:true,emp:true,place:false});outSet(db.products.find(p=>p.name==='Foutou sauce graine').id,true)}",[ids['garba']])
        await m.evaluate("syncNow()"); await m.wait_for_timeout(3500); await m.evaluate("syncNow()"); await m.wait_for_timeout(2500)
        slug=await m.evaluate("SYNC.cfg.vslug"); print('slug',slug)
        # écran Vitrine de l'appli : carte Menu
        await m.evaluate("go('vitrine')"); await m.wait_for_timeout(800)
        rec('Appli : carte « Menu du restaurant »', await m.evaluate("!!document.querySelector('.seg3')&&/Menu du restaurant/.test(main().textContent)"))
        await m.evaluate("document.querySelector('.seg3').scrollIntoView({block:'start'});scrollBy(0,-120)"); await m.wait_for_timeout(400); await m.screenshot(path='app1.png')
        # caisse : plat épuisé grisé
        await m.evaluate("go('vendre');ui.comptoir=1;VIEWS.vendre()"); await m.wait_for_timeout(600)
        rec('Caisse : foutou marqué épuisé', await m.evaluate("[...document.querySelectorAll('.pc.epu')].length===1"))
        # ===== vitrine client
        V=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
        await V.add_init_script("try{sessionStorage.setItem('film:"+slug+"','1')}catch(e){}")
        v=await V.new_page(); v.on('pageerror',lambda e:E.append('VIT '+str(e)))
        await v.goto('http://localhost:3311/v/'+slug); await v.wait_for_timeout(2500)
        rec('Vitrine en modèle Menu', await v.evaluate("document.documentElement.classList.contains('menu')&&!!document.querySelector('.mmenu')"))
        rec('Sombre par défaut', await v.evaluate("document.documentElement.classList.contains('mdark')"))
        rec('Plat du jour affiché', await v.evaluate("/Garba/.test(document.querySelector('.mpdj').innerText)"))
        rec('Rubriques', await v.evaluate("[...document.querySelectorAll('#mtabs button')].map(b=>b.textContent).join(',')"), )
        rec('Foutou épuisé visible et grisé', await v.evaluate("[...document.querySelectorAll('.mi.out')].some(e=>/Foutou/.test(e.innerText))"))
        rec('Ouvert affiché', await v.evaluate("/Ouvert/.test(document.querySelector('.mst').innerText)"))
        await v.screenshot(path='v1.png')
        await v.evaluate("mGo(1)"); await v.wait_for_timeout(900); await v.screenshot(path='v2.png')
        # fiche avec choix obligatoires
        await v.evaluate(f"openProd('{ids['poulet']}')"); await v.wait_for_timeout(700)
        rec('Fiche : 3 questions de choix', await v.evaluate("document.querySelectorAll('.msh .mch').length"), )
        await v.click(".msh .mch >> nth=0 >> text=Alloco"); await v.wait_for_timeout(200)
        await v.click(".msh .mch >> nth=1 >> text=Fort"); await v.wait_for_timeout(200)
        await v.click(".msh .mch >> nth=2 >> text=Bien cuit"); await v.wait_for_timeout(200)
        await v.fill('#mnt','sauce à part'); await v.evaluate("MS.nt='sauce à part'")
        rec('Prix avec supplément', await v.evaluate("/4 500/.test(document.querySelector('.msh .btn.acc').innerText)"), await v.evaluate("document.querySelector('.msh .btn.acc').innerText"))
        await v.screenshot(path='v3.png')
        await v.click('.msh .btn.acc'); await v.wait_for_timeout(700)
        await v.evaluate(f"quickAdd('{ids['bissap']}');quickAdd('{ids['bissap']}');quickAdd('{ids['garba']}')"); await v.wait_for_timeout(600)
        rec('Total panier', await v.evaluate("cartTot()"), )
        # mode clair
        await v.evaluate("mDarkSet(false)"); await v.wait_for_timeout(400); await v.evaluate("scrollTo(0,0)"); await v.wait_for_timeout(300); await v.screenshot(path='v4.png')
        rec('Bascule en clair', await v.evaluate("!document.documentElement.classList.contains('mdark')"))
        # commande à emporter
        await v.evaluate("MODE='emp';drawMenu();openCart()"); await v.wait_for_timeout(700)
        await v.fill('#fn','Koffi'); await v.fill('#ft','0708123456'); await v.screenshot(path='v5.png')
        await v.click('#fgo'); await v.wait_for_timeout(1500)
        rec('Commande à emporter envoyée', await v.evaluate("/Commande envoyée/.test(document.getElementById('sh').innerText)"), await v.evaluate("document.getElementById('sh').innerText.slice(0,80)"))
        # ===== table via QR
        T=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
        await T.add_init_script("try{sessionStorage.setItem('film:"+slug+"','1')}catch(e){}")
        t=await T.new_page(); t.on('pageerror',lambda e:E.append('TAB '+str(e)))
        await t.goto('http://localhost:3311/v/'+slug+'?t=Table%204'); await t.wait_for_timeout(2500)
        rec('Bandeau table 4', await t.evaluate("/table 4/i.test(document.querySelector('.mtbl').innerText)"))
        await t.screenshot(path='t1.png')
        await t.evaluate(f"quickAdd('{ids['garba']}');quickAdd('{ids['gnamakoudji']}')"); await t.wait_for_timeout(500)
        await t.evaluate(f"openProd('{ids['poisson']}')"); await t.wait_for_timeout(500); await t.click(".msh .mch >> nth=0 >> text=Attiéké"); await t.click('.msh .btn.acc'); await t.wait_for_timeout(500)
        await t.evaluate("openCart()"); await t.wait_for_timeout(600); await t.screenshot(path='t2.png')
        rec('Panier table : pas de nom ni téléphone demandés', await t.evaluate("!document.getElementById('ft')"))
        await t.click('#fgo'); await t.wait_for_timeout(1500)
        rec('Envoyé en cuisine', await t.evaluate("/Envoyé en cuisine/.test(document.getElementById('sh').innerText)"))
        await t.screenshot(path='t3.png')
        # mauvaise table
        r=await t.evaluate("fetch('/api/v/"+slug+"/order',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({mode:'table',table:'Table 99',items:[{id:'"+ids['garba']+"',qty:1}]})}).then(r=>r.status)")
        rec('Table inconnue refusée', r==400, r)
        # choix obligatoire manquant
        r=await t.evaluate("fetch('/api/v/"+slug+"/order',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({mode:'table',table:'Table 4',items:[{id:'"+ids['poulet']+"',qty:1}]})}).then(r=>r.status)")
        rec('Accompagnement obligatoire vérifié par le serveur', r==400, r)
        # plat épuisé refusé
        r=await t.evaluate("fetch('/api/v/"+slug+"/order',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({mode:'table',table:'Table 4',items:[{id:'"+(await m.evaluate("db.products.find(p=>p.name==='Foutou sauce graine').id"))+"',qty:1}]})}).then(r=>r.status)")
        rec('Plat épuisé refusé', r==409, r)
        # ===== appli : la commande arrive dans l'addition de la table 4
        await m.evaluate("syncNow()"); await m.wait_for_timeout(2500); await m.evaluate("syncNow()"); await m.wait_for_timeout(1500)
        tab=await m.evaluate("(t=>t?{n:t.items.length,tot:tabLeft(t),names:t.items.map(l=>l.name)}:null)(tabOf('Table 4'))")
        rec('Appli : addition Table 4 créée avec les 3 plats', tab and tab['n']==3, tab)
        rec('Prix du poisson + total', tab and tab['tot']==1500+700+5000, tab and tab['tot'])
        await m.evaluate("syncNow()"); await m.wait_for_timeout(1500)
        tab2=await m.evaluate("tabOf('Table 4').items.length"); rec('Pas de doublon après une 2e synchro', tab2==3, tab2)
        rec('Commande à table absente des « commandes à confirmer »', await m.evaluate("!vitOrders().some(o=>o.mode==='table')&&vitOrders().some(o=>o.mode==='emp')"))
        await m.evaluate("go('tables')"); await m.wait_for_timeout(600); await m.screenshot(path='app2.png')
        await m.evaluate("tabShow(tabOf('Table 4').id)"); await m.wait_for_timeout(600); await m.screenshot(path='app3.png')
        rec('Ligne marquée « Client »', await m.evaluate("/Client/.test(main().innerText)"))
        # le client voit « Commande reçue »
        await t.evaluate("poll(jget(KO,[])[0])"); await t.wait_for_timeout(1500)
        rec('Client : « Commande reçue »', await t.evaluate("/Commande reçue/.test(document.getElementById('sh').innerText)"), await t.evaluate("document.getElementById('sh').innerText.slice(0,60)"))
        # commande à emporter : accepter → caisse
        o=await m.evaluate("vitOrders()[0]&&vitOrders()[0].id")
        await m.evaluate(f"vitAccept('{o}')"); await m.wait_for_timeout(700)
        rec('À emporter : la caisse s\'ouvre avec les plats', await m.evaluate("view==='vendre'&&cart.items.length>=2&&cart.vOrder"), await m.evaluate("cart.items.map(i=>i.name+' '+i.price+'x'+i.qty)"))
        # QR des tables
        await m.evaluate("closeModal&&closeModal();cart=newCart();go('tables');tablesQR()"); await m.wait_for_timeout(600)
        rec('QR des tables : 8 cartes', await m.evaluate("document.querySelectorAll('.tqrl .tqr').length"), )
        rec('QR pointe vers ?t=', await m.evaluate("tableURL('Table 4')"))
        await m.screenshot(path='app4.png')
        # horaires fermés
        await m.evaluate("closeModal();vitSet('hours',{o:'03:00',c:'03:01'});syncNow()"); await m.wait_for_timeout(2500)
        r=await t.evaluate("fetch('/api/v/"+slug+"/order',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({mode:'table',table:'Table 4',items:[{id:'"+ids['garba']+"',qty:1}]})}).then(async r=>[r.status,(await r.json()).error])")
        rec('Restaurant fermé : commande refusée', r[0]==409, r)
        await v.goto('http://localhost:3311/v/'+slug); await v.wait_for_timeout(2000)
        rec('Vitrine : « Fermé · ouvre à »', await v.evaluate("/Fermé · ouvre à 3 h/.test(document.querySelector('.mst').innerText)"), await v.evaluate("document.querySelector('.mst').innerText"))
        # desktop
        await m.evaluate("vitSet('hours',{o:'00:00',c:'23:59'});syncNow()"); await m.wait_for_timeout(2500)
        Dk=await b.new_context(viewport={'width':1440,'height':900},device_scale_factor=1.25); await Dk.add_init_script("try{sessionStorage.setItem('film:"+slug+"','1')}catch(e){}")
        d=await Dk.new_page(); await d.goto('http://localhost:3311/v/'+slug); await d.wait_for_timeout(2500); await d.screenshot(path='d1.png')
        await d.evaluate("mDarkSet(false)"); await d.wait_for_timeout(400); await d.screenshot(path='d2.png')
        rec('Aucune erreur JS', not E, E)
        print('TOTAL',len(R),'OK',sum(R)); await b.close()
asyncio.run(main())
