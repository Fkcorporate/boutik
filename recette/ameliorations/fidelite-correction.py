import asyncio, subprocess, time, http.client, json
from playwright.async_api import async_playwright
B='http://localhost:3311'
def api(method, path, body=None, h=None):
    c=http.client.HTTPConnection('localhost',3311); c.request(method,path,body=json.dumps(body) if body is not None else None,headers={'content-type':'application/json',**(h or {})}); r=c.getresponse(); d=r.read()
    try: return r.status, json.loads(d or b'{}')
    except Exception: return r.status, d
async def main():
    subprocess.run('pkill -f "node serv[e]r.js"',shell=True); time.sleep(.5)
    subprocess.Popen('rm -rf /tmp/al && mkdir /tmp/al && cd /home/claude/src/boutik-main/boutik-server && ADMIN_PASSWORD=TestAdmin12345 ALERT_CHECK_MS=2000 PORT=3311 DATA_DIR=/tmp/al nohup node server.js > /tmp/al.log 2>&1 &', shell=True); time.sleep(1.5)
    R={}
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,timezone_id='Africa/Abidjan'); m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.add_init_script("window.__opened=[];window.open=(u)=>{window.__opened.push(u);return null}")
        await m.goto(B+'/app/'); await m.wait_for_timeout(800); await m.fill('#s_shop','Maison Awa'); await m.fill('#s_owner','Konan'); await m.evaluate("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(1200)
        R['pin_hash']=await m.evaluate("db.settings.ownerPin.slice(0,5)+' '+pinOk(db.settings.ownerPin,'246810')+' '+pinOk(db.settings.ownerPin,'246811')+' len'+pinLen('owner')")
        R['awa']=await m.evaluate("(db.employees[0]||{}).pin ? pinOk(db.employees[0].pin,'1111')+' '+db.employees[0].pin.startsWith('h1$') : 'pas de vendeuse'")
        # migration : anciens codes en clair
        await m.evaluate("db.settings.ownerPin='135790';if(db.employees[0])db.employees[0].pin='2222';saveLocal?saveLocal():save()")
        await m.reload(); await m.wait_for_timeout(1200)
        R['migre']=await m.evaluate("db.settings.ownerPin.startsWith('h1$')+' '+pinOk(db.settings.ownerPin,'135790')+' '+(db.employees[0]?pinOk(db.employees[0].pin,'2222'):'-')")
        # connexion au clavier
        async def pin(id, code):
            await m.evaluate("closeModal&&closeModal();me=null;renderLogin();1"); await m.wait_for_timeout(200)
            await m.evaluate(f"askPin('{id}');1"); await m.wait_for_timeout(1200)
            for k in code: await m.evaluate(f"document.getElementById('pindots')&&pinKey('{k}');1")
            await m.wait_for_timeout(500); return await m.evaluate("(me&&me.id)||'non connecté'")
        R['login_faux']=await pin('owner','111111'); R['login_bon']=await pin('owner','135790')
        await m.evaluate("me={id:'owner',role:'owner'};db.settings.essentiel=false;db.settings.features=Object.assign(db.settings.features||{},{fidelite:true,remise:true,livraison:true});save();go('home')"); await m.wait_for_timeout(300)
        await m.evaluate("""(()=>{ const p=newProduct({name:'Savon Lux',price:500,cost:300,min:5}); const q=newProduct({name:'Huile 1L',price:1500,cost:1100,min:4}); db.products.push(p,q); move(p.id,8,'entrée','x'); move(q.id,3,'entrée','x'); recomputeStock(); const s={id:uid(),name:'Grossiste Adjamé',phone:'0707070707'}; db.suppliers.push(s); db.supplies.unshift({id:uid(),date:now(),supplier:s.id,amount:0,paid:0,lines:[{pid:q.id,qty:3}]}); save(); })()""")
        # fidélité : cadeau au 3e achat, 500 FCFA
        await m.evaluate("db.settings.loyalty={on:true,every:3,min:0,type:'amt',value:500};db.settings.promos=[{code:'TEST10',type:'pct',value:10,min:0,until:'',max:2,vit:true,active:true}];save()")
        async def sale(tel=None, code=None, qty=2, gift=True):
            await m.evaluate(f"cart=newCart();addToCart(db.products.find(p=>p.name==='Savon Lux').id,{qty},'manuel','u');openCart();setPay('cash')"); await m.wait_for_timeout(250)
            if tel or code:
                await m.evaluate("cliSheet()"); await m.wait_for_timeout(250)
                if tel: await m.fill('#lyTel',tel); await m.evaluate("cliLook()"); await m.wait_for_timeout(150)
                if code: await m.fill('#lyCode',code)
                info=await m.evaluate("(document.getElementById('lyCard')||{}).innerText||''")
                if not gift: await m.evaluate("const g=document.getElementById('lyGift');if(g)g.checked=false")
                await m.evaluate("cliSave()"); await m.wait_for_timeout(250)
            else: info=''
            if tel=='0711223344' and code is None: await m.evaluate("document.querySelectorAll('.toast').forEach(t=>t.remove());document.querySelector('.moreopt')&&(document.querySelector('.moreopt').open=true)"); await m.evaluate("document.querySelector('.sheet .moreopt')&&document.querySelector('.sheet .moreopt').scrollIntoView()"); await m.screenshot(path='P1_panier.png')
            btn=await m.evaluate("[...document.querySelectorAll('.sheet button')].map(b=>b.innerText).find(t=>/fidèle|code|cadeau|07/.test(t))||''")
            await m.evaluate("checkout()"); await m.wait_for_timeout(300)
            s=await m.evaluate("(s=>({no:s.no,total:s.total,disc:s.discount,disc0:s.disc0,promo:s.promo,loyal:s.loyal,cli:s.cli}))(db.sales[0])")
            rc=await m.evaluate("receiptText(db.sales[0]).split('\\n').filter(l=>/Code|Cadeau|Remise|TOTAL/.test(l)).join(' | ')")
            await m.evaluate("closeModal()"); return s, info.replace('\n',' ')[:140], btn, rc
        R['v1']=await sale('07 11 22 33 44'); R['v2']=await sale('0711223344'); R['v3_cadeau']=await sale('0711223344')
        R['v4_apres']=await sale('0711223344')
        await m.evaluate("cart=newCart();addToCart(db.products.find(p=>p.name==='Savon Lux').id,1,'manuel','u');openCart();cliSheet()"); await m.wait_for_timeout(200); await m.fill('#lyTel','0711223344'); await m.evaluate('cliLook()'); await m.wait_for_timeout(200); await m.screenshot(path='P2_client.png'); await m.evaluate('closeModal();cart=newCart()')
        R['promo1']=await sale(None,'TEST10'); R['promo2']=await sale(None,'test10'); 
        await m.evaluate("cart=newCart();addToCart(db.products.find(p=>p.name==='Savon Lux').id,1,'manuel','u');openCart();cliSheet()"); await m.wait_for_timeout(200); await m.fill('#lyCode','TEST10'); await m.evaluate("cliCode()"); R['promo_max']=await m.evaluate("document.getElementById('lyCodeMsg').innerText"); await m.evaluate("closeModal();cart=newCart()")
        R['flags']=await m.evaluate("saleFlags(db.sales.find(s=>s.loyal)).map(x=>x[1]).join(',')")
        await m.evaluate("go('fidelite')"); await m.wait_for_timeout(300); await m.screenshot(path='F1_fidelite.png', full_page=True)
        # correction d'une vente
        await m.evaluate("cart=newCart();addToCart(db.products.find(p=>p.name==='Huile 1L').id,2,'manuel','u');openCart();setPay('cash');checkout()"); await m.wait_for_timeout(300)
        await m.screenshot(path='C1_recu.png')
        st0=await m.evaluate("db.products.find(p=>p.name==='Huile 1L').stock"); sid=await m.evaluate("db.sales[0].id")
        await m.evaluate(f"correctSale('{sid}')"); await m.wait_for_timeout(500); await m.screenshot(path='C2_correction.png')
        await m.evaluate("cartQty(0,-1)"); await m.wait_for_timeout(200); await m.evaluate("checkout()"); await m.wait_for_timeout(300)
        R['correction']=await m.evaluate(f"(o=>({{orig:[o.cancelled,o.cancelReason,o.corrBy],neu:[db.sales[0].corrOf,db.sales[0].total,db.sales[0].items[0].qty],stock:db.products.find(p=>p.name==='Huile 1L').stock,log:db.log[0].action+' : '+db.log[0].detail}}))(db.sales.find(x=>x.id==='{sid}'))")
        R['stock_avant']=st0; await m.evaluate("closeModal()")
        # commande fournisseur
        await m.evaluate("ui.stockFilter='bas';go('stock')"); await m.wait_for_timeout(300); R['btn_fourn']=await m.evaluate("!![...document.querySelectorAll('button')].find(b=>/Commander au fournisseur/.test(b.innerText))")
        await m.evaluate("document.querySelectorAll('.toast').forEach(t=>t.remove());supOrder()"); await m.wait_for_timeout(300); await m.screenshot(path='S1_fournisseur.png')
        await m.evaluate("supOrderSend(document.getElementById('soS').value)"); R['wa_fourn']=await m.evaluate("decodeURIComponent(window.__opened.slice(-1)[0]||'')")
        # bilan
        await m.evaluate("go('bilan')"); await m.wait_for_timeout(300); await m.screenshot(path='B1_bilan.png', full_page=True); R['bilan']=await m.evaluate("document.querySelector('pre').innerText.slice(0,160)")
        # alertes : réglage du bilan du soir
        await m.evaluate("go('alertes')"); await m.wait_for_timeout(300); R['reglage_soir']=await m.evaluate("document.body.innerText.includes('Bilan du soir')")
        # en ligne + vitrine
        await m.evaluate("vitQuick()"); await m.wait_for_timeout(6000); await m.evaluate("closeModal&&closeModal();1"); await m.evaluate("syncNow()"); await m.wait_for_timeout(1500)
        slug=await m.evaluate("SYNC.cfg.vslug"); R['slug']=slug
        st,d=api('GET','/api/v/'+slug); R['vit_promo_flag']=d.get('promo'); gid=[x for x in d['items'] if x['name'].startswith('Savon')][0]['id'] if d.get('items') else None
        R['promo_api']=api('POST',f'/api/v/{slug}/promo',{'code':'test10','total':2000})
        # stats articles
        v=await (await b.new_context(viewport={'width':390,'height':844},is_mobile=True)).new_page(); v.on('pageerror',lambda e:E.append('vit '+str(e)))
        await v.goto(B+'/v/'+slug); await v.wait_for_timeout(1500)
        if gid:
            await v.evaluate(f"openProd('{gid}')"); await v.wait_for_timeout(500); await v.evaluate(f"addCart(D.items.find(g=>g.id==='{gid}').vars[0].id,2)"); await v.wait_for_timeout(400)
            await v.evaluate("openCart()"); await v.wait_for_timeout(400); await v.evaluate("document.querySelector('.pcode').open=true"); await v.fill('#fpc','TEST10'); await v.evaluate("promoTry(document.querySelector('.pcode .btn'))"); await v.wait_for_timeout(800)
            await v.screenshot(path='V1_code_vitrine.png', full_page=True)
            await v.fill('#fn','Aïcha'); await v.fill('#ft','0708123456'); await v.fill('#fa','Cocody'); await v.evaluate("send()"); await v.wait_for_timeout(1200)
        await m.evaluate("syncNow()"); await m.wait_for_timeout(1500)
        R['vstats_prods']=await m.evaluate("JSON.stringify((SYNC.vstats||{}).prods||null)")
        R['vorder']=await m.evaluate("JSON.stringify((vitOrders()[0]||{}).promo||null)+' total '+(vitOrders()[0]||{}).total")
        await m.evaluate("go('vitrine')"); await m.wait_for_timeout(400); await m.screenshot(path='V2_stats.png', full_page=True)
        # bilan du soir côté serveur (heure 00:00 pour déclencher)
        await m.evaluate("db.settings.alerts=Object.assign(alertCfg(),{soir:true,heureSoir:'00:00'});save();syncNow()"); await m.wait_for_timeout(1500)
        print('ERR',E); await b.close()
    for k,v in R.items(): print(k,'=>',v)
asyncio.run(main())
