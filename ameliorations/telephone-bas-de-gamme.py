import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':360,'height':740},is_mobile=True,has_touch=True)
        m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Grande Boutique'); await m.fill('#s_owner','Konan'); await m.evaluate("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("""closeModal&&closeModal();me={id:'owner',role:'owner'};
          const cats=['Alimentation','Hygiène','Boissons','Quincaillerie','Beauté'];
          for(let i=0;i<2000;i++){ const p=newProduct({name:'Produit '+i+' '+['riz','huile','savon','lait','sucre','pile','clou','crème'][i%8],price:100+(i%50)*100,cost:80+(i%50)*80,min:3,cat:cats[i%5]}); p.stock=50; db.products.push(p); }
          const P=db.products, t0=Date.now();
          for(let k=0;k<20000;k++){ const a=P[(k*7)%P.length], b2=P[(k*13)%P.length]; const d=new Date(t0-(k%60)*864e5-(k%600)*6e4).toISOString();
            db.sales.push({id:uid(),no:20000-k,date:d,user:'owner',pay:k%3?'cash':'momo',items:[{pid:a.id,name:a.name,qty:1,price:a.price,cost:a.cost,mult:1},{pid:b2.id,name:b2.name,qty:2,price:b2.price,cost:b2.cost,mult:1}],sub:a.price+2*b2.price,total:a.price+2*b2.price,discount:0}); }
          save(); 1""")
        size=await m.evaluate("Math.round(JSON.stringify(db).length/1024)")
        cdp=await c.new_cdp_session(m); await cdp.send('Emulation.setCPUThrottlingRate',{'rate':6})
        async def T(label, js, n=3):
            r=[]
            for i in range(n):
                v=await m.evaluate(f"(async()=>{{ const t=performance.now(); {js}; await new Promise(r=>requestAnimationFrame(()=>setTimeout(r,0))); return performance.now()-t; }})()"); r.append(v)
            r.sort(); print(f'{label:38s} {r[len(r)//2]:7.0f} ms')
        print('données', size, 'Ko')
        await T('Accueil (patron)', "go('home')")
        await T('Ouvrir la caisse (2000 produits)', "go('vendre')")
        await T('Recherche « savon »', "const i=document.querySelector('#q,input[type=search]'); if(i){i.value='savon';i.dispatchEvent(new Event('input'))}")
        await T('Ajouter 3 articles + panier', "cart=newCart();addToCart(db.products[5].id,1,'manuel','u');addToCart(db.products[9].id,1,'manuel','u');addToCart(db.products[11].id,1,'manuel','u');openCart()")
        await T('Encaisser', "cart=newCart();addToCart(db.products[5].id,1,'manuel','u');openCart();setPay('cash');checkout();closeModal()")
        await T('Stock', "go('stock')")
        await T('Toutes les ventes', "go('ventes')")
        await T('Alertes', "go('alertes')")
        await T('Sauvegarde locale', "saveLocal?saveLocal():save()")
        await T('Ultra simple : vendre', "db.settings.ownerUi='ultra';go('vendre')")
        await cdp.send('Emulation.setCPUThrottlingRate',{'rate':1})
        await m.evaluate("db.settings.ownerUi='';saveLocalNow()"); await m.wait_for_timeout(2500)
        ls=await m.evaluate("localStorage.getItem(kf(KEY)).length")
        await m.reload(); await m.wait_for_timeout(4000)
        print('après rechargement : ventes', await m.evaluate("db.sales.length"), '· localStorage', ls, 'caractères', '· hashes', await m.evaluate("Object.values(SYNC.hashes).slice(0,1)"))
        n1=await m.evaluate("me={id:'owner',role:'owner'};cart=newCart();addToCart(db.products[3].id,1,'manuel','u');openCart();setPay('cash');checkout();closeModal();db.sales.length")
        await m.reload(); await m.wait_for_timeout(4000)
        print('vente puis rechargement immédiat :', n1, '->', await m.evaluate("db.sales.length"), '· stock', await m.evaluate("db.products[3].stock"))
        n2=await m.evaluate("me={id:'owner',role:'owner'};for(let i=0;i<3;i++){cart=newCart();addToCart(db.products[3].id,1,'manuel','u');openCart();setPay('cash');checkout();closeModal()};db.sales.length")
        await m.wait_for_timeout(5000); await m.reload(); await m.wait_for_timeout(4000)
        print('3 ventes, attente 5 s, rechargement :', n2, '->', await m.evaluate("db.sales.length"), '· journal restant', await m.evaluate("!!localStorage.getItem(kf(KEY)+':wal')"))
        print('ERR', E[:3]); await b.close()
asyncio.run(main())
