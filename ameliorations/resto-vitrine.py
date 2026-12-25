import asyncio, json, urllib.request
from playwright.async_api import async_playwright
R=[]
def rec(n,ok,x=''): R.append(ok); print(('✓' if ok else '✗'),n,'→',x)
B='http://localhost:3311'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); E=[]
        c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
        m=await c.new_page(); m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto(B+'/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Maquis Tantie Rose'); await m.fill('#s_owner','Rose'); await m.evaluate("document.getElementById('s_pin').value='246810';const d=document.getElementById('s_demo');if(d)d.checked=false;doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("closeModal&&closeModal();me={id:'owner',role:'owner'};db.products.forEach(p=>p.active=false);[['Poulet braisé',5000,1,0],['Garba',1000,1,0],['Flag 65 cl',1000,0,48]].forEach(([n,pr,svc,st])=>{const p=newProduct({name:n,price:pr,cost:pr/2,cat:svc?'Plats':'Boissons',min:svc?0:6});if(svc)p.svc=true;db.products.push(p);if(st){p.stock=st;move(p.id,st,'entrée','Stock initial')}});setFeat('resto',true);setFeat('livraison',true);save()")
        await m.evaluate(f"(()=>{{const i=Object.assign(document.createElement('input'),{{id:'srv'}});document.body.appendChild(i);i.value='{B}';enableOnline()}})()"); await m.wait_for_timeout(2500); await m.evaluate("closeModal&&closeModal();syncNow()"); await m.wait_for_timeout(1500)
        await m.evaluate("vitQuick()"); await m.wait_for_timeout(5000); await m.evaluate("closeModal&&closeModal();syncNow()"); await m.wait_for_timeout(2500)
        slug=await m.evaluate("SYNC.cfg.vslug"); d=json.load(urllib.request.urlopen(f'{B}/api/v/{slug}'))
        it={g['name']:g['vars'][0] for g in d['items']}; rec('Vitrine : plats visibles et commandables', it.get('Garba',{}).get('q')==99 and it.get('Garba',{}).get('svc')==1, {k:(v['q'],v.get('svc')) for k,v in it.items()})
        v=await c.new_page(); v.on('pageerror',lambda e:E.append('V:'+str(e))); await v.goto(f'{B}/v/{slug}'); await v.wait_for_timeout(1500)
        gid=[g['id'] for g in d['items'] if g['name']=='Poulet braisé'][0]
        await v.evaluate(f"openProd('{gid}')"); await v.wait_for_timeout(500); await v.screenshot(path='v1_plat.png')
        rec('Fiche : « Préparé à la commande »', 'préparé à la commande' in (await v.inner_text('body')).lower())
        pid=it['Poulet braisé']['id']; fid=it['Flag 65 cl']['id']
        await v.evaluate(f"closeSheet&&closeSheet();addCart('{pid}',2);addCart('{fid}',2);openCart()"); await v.wait_for_timeout(400)
        await v.fill('#fn','Koffi'); await v.fill('#ft','0708091011'); await v.fill('#fa','Riviera 2')
        await v.evaluate("[...document.querySelectorAll('#sh button')].find(b=>/Envoyer ma commande/.test(b.textContent)).click()"); await v.wait_for_timeout(1800)
        rec('Commande envoyée', 'reçu' in (await v.inner_text('body')).lower() or 'merci' in (await v.inner_text('body')).lower())
        await m.evaluate("syncNow()"); await m.wait_for_timeout(2500)
        oid=await m.evaluate("vitOrders()[0]&&vitOrders()[0].id"); rec('Commande reçue dans l\'appli', bool(oid))
        await m.evaluate(f"vitAccept('{oid}')"); await m.wait_for_timeout(700); await m.screenshot(path='v2_accept.png')
        await m.evaluate("checkout()"); await m.wait_for_timeout(900); await m.evaluate("closeModal&&closeModal();1")
        s=await m.evaluate(f"(s=>s&&{{t:s.total,web:s.web}})(db.sales.find(s=>s.web==='{oid}'))"); rec('Vente créée (12 000)', s and s['t']==12000, s)
        rec('Stock : Flag -2, plat inchangé', await m.evaluate("db.products.find(p=>p.name==='Flag 65 cl').stock")==46 and await m.evaluate("db.products.find(p=>p.name==='Poulet braisé').stock")==0)
        rec('Aucune erreur JS', not E, E)
        print('TOTAL',len(R),'OK',sum(R),'KO',len(R)-sum(R)); await b.close()
asyncio.run(main())
