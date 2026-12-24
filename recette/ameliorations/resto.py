import asyncio, json
from playwright.async_api import async_playwright
P=[('Poulet braisé',5000,'Plats',1,0),('Poisson braisé',6000,'Plats',1,0),('Garba',1000,'Plats',1,0),('Attiéké',500,'Accompagnements',1,0),('Alloco',500,'Accompagnements',1,0),('Flag 65 cl',1000,'Boissons',0,48),('Coca 33 cl',500,'Boissons',0,24),('Eau minérale',300,'Boissons',0,30)]
R=[]
def rec(n,ok,x=''): R.append(ok); print(('✓' if ok else '✗'),n,'→',x)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
        m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Maquis Tantie Rose'); await m.fill('#s_owner','Rose'); await m.evaluate("document.getElementById('s_pin').value='246810';const d=document.getElementById('s_demo');if(d)d.checked=false;doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("closeModal&&closeModal();me={id:'owner',role:'owner'};db.products.forEach(p=>p.active=false);save()")
        for n,pr,cat,svc,st in P:
            await m.evaluate("([n,pr,cat,svc,st])=>{const p=newProduct({name:n,price:pr,cost:Math.round(pr*.5),cat,min:svc?0:6});if(svc)p.svc=true;db.products.push(p);if(st){p.stock=st;move(p.id,st,'entrée','Stock initial')};save()}",[n,pr,cat,svc,st])
        await m.evaluate("setFeat('resto',true);1"); await m.wait_for_timeout(300)
        await m.evaluate("go('home')"); await m.wait_for_timeout(300)
        nav=await m.evaluate("[...document.querySelectorAll('nav.bot button')].map(b=>b.innerText.trim())"); rec('Onglet Tables dans la barre', 'Tables' in nav, nav)
        await m.evaluate("go('tables')"); await m.wait_for_timeout(300); await m.screenshot(path='r1_tables_vides.png')
        rec('8 tables par défaut', await m.evaluate("document.querySelectorAll('.tgrid .tb').length")==8)
        await m.evaluate("document.querySelector('.tb[data-t=\"Table 3\"]').click()"); await m.wait_for_timeout(300)
        rec('Ajout : écran caisse avec bandeau table', await m.evaluate("view==='vendre'&&!!document.querySelector('.tabban')&&cart.addTo==='Table 3'"))
        pid=lambda n: f"db.products.find(p=>p.name==='{n}').id"
        for n,q in [('Poulet braisé',2),('Attiéké',2),('Flag 65 cl',3)]:
            for _ in range(q): await m.evaluate(f"tapProduct({pid(n)})")
        await m.wait_for_timeout(300); await m.screenshot(path='r2_ajout.png')
        bar=await m.evaluate("document.querySelector('.cartbar')?.innerText||''"); rec('Barre : Envoyer à Table 3', 'Envoyer' in bar and 'Table 3' in bar, bar.replace('\n',' | '))
        await m.evaluate("openCart()"); await m.wait_for_timeout(400)
        st=await m.evaluate("(()=>{const t=tabOf('Table 3');return {v:view,left:tabLeft(t),n:t.items.length}})()"); rec('Addition Table 3 créée', st['v']=='table' and st['left']==14000, st)
        await m.screenshot(path='r3_addition.png')
        # 2e table
        await m.evaluate("tabAddStart('Table 5')"); await m.evaluate(f"tapProduct({pid('Garba')});tapProduct({pid('Coca 33 cl')});tapProduct({pid('Coca 33 cl')});openCart()"); await m.wait_for_timeout(300)
        # encore à table 3
        await m.evaluate("tabShow(tabOf('Table 3').id)"); await m.evaluate("tabAddStart('Table 3')"); await m.evaluate(f"tapProduct({pid('Flag 65 cl')});openCart()"); await m.wait_for_timeout(300)
        rec('Ajout en cours de repas', await m.evaluate("tabLeft(tabOf('Table 3'))")==15000)
        await m.evaluate("go('tables')"); await m.wait_for_timeout(300); await m.screenshot(path='r4_tables.png')
        rec('Plan : 2 tables occupées', await m.evaluate("document.querySelectorAll('.tb.on').length")==2)
        flag0=await m.evaluate(f"prod({pid('Flag 65 cl')}).stock"); poul0=await m.evaluate(f"prod({pid('Poulet braisé')}).stock")
        rec('Stock pas touché avant paiement', flag0==48, flag0)
        # payer une partie : 1 poulet + 1 attiéké + 1 flag
        await m.evaluate("tabShow(tabOf('Table 3').id)"); await m.evaluate("tabPart(tabOf('Table 3').id)"); await m.wait_for_timeout(200)
        await m.evaluate("const G=tabGroups(tabOf('Table 3'));G.forEach(g=>TP[g.k]=1);tabPartDraw(tabOf('Table 3').id)"); await m.wait_for_timeout(200); await m.screenshot(path='r5_partie.png')
        await m.evaluate("tabPartGo(tabOf('Table 3').id)"); await m.wait_for_timeout(400)
        rec('Encaisser une partie : 6 500', await m.evaluate("cartTotal().total")==6500)
        await m.evaluate("checkout()"); await m.wait_for_timeout(500); await m.evaluate("closeModal&&closeModal();1")
        s1=await m.evaluate("({no:db.sales[0].no,tot:db.sales[0].total,table:db.sales[0].table,left:tabLeft(tabOf('Table 3'))})"); rec('Vente liée à la table, reste 8 500', s1['table']=='Table 3' and s1['left']==8500, s1)
        rec('Stock boisson baissé au paiement, plat sans stock', await m.evaluate(f"prod({pid('Flag 65 cl')}).stock")==47 and await m.evaluate(f"prod({pid('Poulet braisé')}).stock")==poul0)
        await m.evaluate("VIEWS.table()"); await m.wait_for_timeout(200); await m.screenshot(path='r6_apres_partie.png')
        # diviser, montrer addition, changer de table
        await m.evaluate("tabSplit(tabOf('Table 3').id,3)"); await m.wait_for_timeout(200); await m.screenshot(path='r7_diviser.png')
        rec('Diviser par 3', '2 835' in (await m.inner_text('#ov')) or '2 835' in (await m.inner_text('body')), '')
        await m.evaluate("closeModal();tabBill(tabOf('Table 3').id)"); await m.wait_for_timeout(200); await m.screenshot(path='r8_addition_client.png')
        await m.evaluate("closeModal();tabMoveGo(tabOf('Table 3').id,'Table 7')"); rec('Changer de table', await m.evaluate("!!tabOf('Table 7')&&!tabOf('Table 3')"))
        # retirer 1 flag (patron)
        await m.evaluate("const t=tabOf('Table 7'),g=tabGroups(t).find(g=>g.name==='Flag 65 cl');tabLess(t.id,g.k,1);1"); await m.wait_for_timeout(300)
        rec('Retirer 1 Flag', await m.evaluate("tabLeft(tabOf('Table 7'))")==7500)
        rec('Retrait noté au journal', await m.evaluate("db.log.some(l=>/Retiré de l'addition/.test(l.action||l.a||JSON.stringify(l)))"))
        # tout encaisser
        await m.evaluate("tabPay(tabOf('Table 7').id)"); await m.wait_for_timeout(300); await m.screenshot(path='r9_encaisser.png')
        await m.evaluate("checkout()"); await m.wait_for_timeout(500); await m.evaluate("closeModal&&closeModal();1")
        st=await m.evaluate("(()=>{const t=TABS().find(t=>t.t==='Table 7');return {st:t.st,n:t.sales.length,v:view}})()"); rec('Table réglée en 2 paiements', st['st']=='paid' and st['n']==2, st)
        await m.evaluate("VIEWS.table()"); await m.wait_for_timeout(200); await m.screenshot(path='r10_reglee.png')
        rec('Total ventes 14 000', await m.evaluate("db.sales.filter(s=>s.table==='Table 7'||s.table==='Table 3').reduce((a,s)=>a+s.total,0)")==14000)
        # annuler table 5 (patron, raison)
        await m.evaluate("tabVoid(tabOf('Table 5').id);1"); await m.wait_for_timeout(300); await m.fill('#dlg input','Client parti'); await m.click('#dlgOk'); await m.wait_for_timeout(400)
        rec('Addition annulée avec raison', await m.evaluate("(t=>t.st==='void'&&t.why==='Client parti')(TABS().find(t=>t.t==='Table 5'))"))
        # alertes : pas de rupture pour les plats
        rec('Pas d\'alerte rupture sur les plats', await m.evaluate("!computeAlerts0().some(a=>/Poulet|Garba|Attiéké/.test(a.title))"))
        # comptoir
        await m.evaluate("go('tables')"); await m.evaluate("[...document.querySelectorAll('button')].find(b=>/comptoir/.test(b.innerText)).click()"); await m.wait_for_timeout(300)
        rec('Vente au comptoir : caisse normale', await m.evaluate("view==='vendre'&&!cart.addTo&&/Vente au comptoir/.test(document.querySelector('.tabban')?.innerText||'')"))
        await m.evaluate(f"tapProduct({pid('Eau minérale')})"); await m.wait_for_timeout(200)
        rec('Comptoir : bouton Encaisser', 'Encaisser' in (await m.evaluate("document.querySelector('.cartbar')?.innerText||''")))
        await m.evaluate("openCart()"); await m.wait_for_timeout(200); rec('Comptoir : écran d\'encaissement', await m.evaluate("!!document.getElementById('paySeg')")); await m.evaluate("checkout()"); await m.wait_for_timeout(300); await m.evaluate("closeModal&&closeModal();1")
        # fusion de deux téléphones
        mg=await m.evaluate("""(()=>{const a={id:'x',t:'Table 1',st:'open',open:now(),items:[{id:'l1',qty:1,price:1000,at:'1',u:'1',paid:0}],sales:[],_u:'2026-12-24T10:00'};const b=JSON.parse(JSON.stringify(a));a.items.push({id:'l2',qty:2,price:500,at:'2',u:'2',paid:0});b.items.push({id:'l3',qty:1,price:300,at:'3',u:'3',paid:0});b.items[0].paid=1;b._u='2026-12-24T10:01';const o=tabMerge(a,b);return {n:o.items.length,left:tabLeft(o)}})()""")
        rec('Deux serveuses en même temps : rien ne se perd', mg['n']==3 and mg['left']==1300, mg)
        # serveuse : retrait immédiat sans code
        await m.evaluate("db.settings.features.shifts=false;db.employees.push({id:'e1',name:'Fatou',role:'vendeur',active:true});me={id:'e1',role:'vendeur'};save();go('tables')"); await m.wait_for_timeout(300)
        rec('Serveuse : plan des tables', await m.evaluate("view==='tables'&&!!document.querySelector('.tgrid')"), await m.evaluate("view"))
        await m.evaluate(f"tabAddStart('Table 2');tapProduct({pid('Garba')});tapProduct({pid('Garba')});openCart()"); await m.wait_for_timeout(200)
        await m.evaluate("const t=tabOf('Table 2'),g=tabGroups(t)[0];tabLess(t.id,g.k,1);1"); await m.wait_for_timeout(400)
        rec('Serveuse : correction immédiate sans code', await m.evaluate("tabLeft(tabOf('Table 2'))")==1000 and not await m.evaluate("!!document.getElementById('auth')"))
        await m.screenshot(path='r11_serveuse.png')
        await m.evaluate("me={id:'owner',role:'owner'};go('home')"); await m.wait_for_timeout(400); await m.screenshot(path='r12_accueil.png')
        rec('Accueil patron : tables en cours', 'table' in (await m.inner_text('#main')).lower() and 'en cours' in (await m.inner_text('#main')))
        rec('Aucune erreur JS', not E, E)
        print('TOTAL',len(R),'OK',sum(R),'KO',len(R)-sum(R)); await b.close()
asyncio.run(main())
