import asyncio, json
from playwright.async_api import async_playwright
R=[]
def rec(n,ok,x=''): R.append(ok); print(('✓' if ok else '✗'),n,'→',x)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,timezone_id='Africa/Abidjan',locale='fr-FR')
        m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Beauté Mariam'); await m.fill('#s_owner','Mariam'); await m.evaluate("document.getElementById('s_pin').value='246810';const d=document.getElementById('s_demo');if(d)d.checked=false;doSetup()"); await m.wait_for_timeout(1200)
        # 420 jours de ventes simulées, déterministes
        await m.evaluate("""(()=>{closeModal&&closeModal();me={id:'owner',role:'owner'};db.products.forEach(p=>p.active=false);
          const P=[['Karité',3500,1800,'Soins'],['Savon noir',1500,700,'Soins'],['Parfum Ambre',15000,8000,'Parfums'],['Mèches',12000,7000,'Cheveux']].map(([n,pr,co,cat])=>{const p=newProduct({name:n,price:pr,cost:co,cat});p.stock=9999;db.products.push(p);return p});
          db.employees.push({id:'e1',name:'Fatou',role:'vendeur',active:true});
          let seed=7;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;const now=new Date();
          for(let d=420;d>=0;d--){const day=new Date(now);day.setDate(day.getDate()-d);const n=3+Math.floor(rnd()*6);
            for(let k=0;k<n;k++){const t=new Date(day);t.setHours(8+Math.floor(rnd()*11),Math.floor(rnd()*60),0,0);if(t>now)continue;const pr=P[Math.floor(rnd()*4)],q=1+Math.floor(rnd()*3);
              db.sales.push({id:uid(),no:db.sales.length+1,date:t.toISOString(),user:rnd()<.5?'owner':'e1',items:[{pid:pr.id,name:pr.name,qty:q,price:pr.price,basePrice:pr.price,cost:pr.cost,mode:'u',mult:1}],total:q*pr.price,pay:rnd()<.6?'cash':'momo',op:'Wave'});}
            if(d%7===0){const t=new Date(day);t.setHours(12,0,0,0);if(t<=now)db.expenses.push({id:uid(),date:t.toISOString(),amount:5000,label:'Transport',cat:'Transport'});}}
          db.sales.sort((a,b)=>b.date.localeCompare(a.date));save();})()""")
        n=await m.evaluate("db.sales.length"); print('ventes simulées',n)
        js=lambda a,b: m.evaluate(f"(()=>{{const A=new Date({a}),B=new Date({b});return db.sales.filter(s=>!s.cancelled&&new Date(s.date)>=A&&new Date(s.date)<B).reduce((x,s)=>x+s.total,0)}})()")
        # semaine en cours
        await m.evaluate("go('home')"); await m.wait_for_timeout(500); await m.screenshot(path='c0_accueil.png')
        await m.evaluate("[...document.querySelectorAll('.ecard')][0].click()"); await m.wait_for_timeout(500)
        rec('Accueil → Chiffre d\'affaires (semaine)', await m.evaluate("view==='ca'&&ui.caP==='semaine'"))
        await m.screenshot(path='c1_semaine.png')
        ok=await m.evaluate("(()=>{const [a,b]=caRange('semaine',0);return a.getDay()===1&&(b-a)===7*864e5})()"); rec('Semaine = lundi → dimanche', ok)
        v=await m.evaluate("caNums(...caRange('semaine',0)).ca"); w=await js("(()=>{const d=new Date();d.setHours(0,0,0,0);d.setDate(d.getDate()-((d.getDay()+6)%7));return d})()","(()=>{const d=new Date();d.setHours(0,0,0,0);d.setDate(d.getDate()-((d.getDay()+6)%7)+7);return d})()")
        rec('CA semaine exact', v==w, [v,w]); rec('Montant affiché', (await m.inner_text('.hero .big')).replace('\u202f',' ').replace('\xa0',' ').startswith(f"{v:,}".replace(',',' ')[:3]), await m.inner_text('.hero .big'))
        rec('Comparaison affichée', '%' in await m.inner_text('.hero') or 'Rien vendu' in await m.inner_text('.hero'), await m.inner_text('.cadif'))
        # semaine précédente via flèche
        await m.click('.canav .ib >> nth=0'); await m.wait_for_timeout(300); rec('Flèche : semaine dernière', 'Semaine dernière' in await m.inner_text('.canav'), await m.inner_text('.canav'))
        cmp=await m.evaluate("(()=>{const N=caNums(...caRange('semaine',-1)),P=caNums(...caRange('semaine',-2));return [N.ca,P.ca,Math.round((N.ca-P.ca)/P.ca*100)]})()"); t=await m.inner_text('.cadif')
        rec('Semaine passée comparée à la semaine entière d\'avant', f"{abs(cmp[2])} %" in t, [cmp,t]); await m.screenshot(path='c2_semaine_derniere.png')
        rec('Flèche suivante active puis bloquée au présent', await m.evaluate("!document.querySelectorAll('.canav .ib')[1].disabled"))
        await m.click('.canav .ib >> nth=1'); await m.wait_for_timeout(200); rec('Retour au présent : flèche → grisée', await m.evaluate("document.querySelectorAll('.canav .ib')[1].disabled"))
        # mois
        await m.click('.seg button:has-text("Mois")'); await m.wait_for_timeout(300); await m.screenshot(path='c3_mois.png')
        nb=await m.evaluate("document.querySelectorAll('.cabars .b').length"); dim=await m.evaluate("new Date(new Date().getFullYear(),new Date().getMonth()+1,0).getDate()"); rec('Mois : une barre par jour', nb==dim, [nb,dim])
        v=await m.evaluate("caNums(...caRange('mois',0)).ca"); w=await js("new Date(new Date().getFullYear(),new Date().getMonth(),1)","new Date(new Date().getFullYear(),new Date().getMonth()+1,1)"); rec('CA mois exact', v==w, [v,w])
        rec('Comparaison au même moment du mois d\'avant', 'au même moment' in await m.inner_text('.cadif'), await m.inner_text('.cadif'))
        s=await m.evaluate("(()=>{const B=caBuckets('mois',...caRange('mois',0),caNums(...caRange('mois',0)).S);return B.reduce((a,x)=>a+x.v,0)})()"); rec('Somme des barres = total', s==v, [s,v])
        # mois de l'an dernier
        for _ in range(12): await m.click('.canav .ib >> nth=0'); await m.wait_for_timeout(80)
        lab=await m.inner_text('.canav b'); rec('12 mois en arrière', str(2025) in lab, lab)
        # année
        await m.click('.seg button:has-text("Année")'); await m.wait_for_timeout(300); await m.screenshot(path='c4_annee.png')
        rec('Année : 12 barres', await m.evaluate("document.querySelectorAll('.cabars .b').length")==12)
        v=await m.evaluate("caNums(...caRange('annee',0)).ca"); w=await js("new Date(new Date().getFullYear(),0,1)","new Date(new Date().getFullYear()+1,0,1)"); rec('CA année exact', v==w, [v,w])
        best=await m.inner_text('.card .mut'); rec('Meilleur mois indiqué', 'Meilleur mois' in best, best)
        # jour par heure
        await m.click('.seg button:has-text("Jour")'); await m.wait_for_timeout(300); await m.screenshot(path='c5_jour.png'); rec('Jour : barres par heure', await m.evaluate("document.querySelectorAll('.cabars .b').length")==18)
        await m.click('.canav .ib >> nth=0'); await m.wait_for_timeout(200); rec('Jour → Hier', 'Hier' in await m.inner_text('.canav'))
        # dates au choix
        await m.click('.seg button:has-text("Dates")'); await m.wait_for_timeout(300)
        await m.evaluate("ui.caFrom='2026-11-01';ui.caTo='2026-11-30';VIEWS.ca()"); await m.wait_for_timeout(300); await m.screenshot(path='c6_dates.png')
        v=await m.evaluate("caNums(...caRange('perso',0)).ca"); w=await js("new Date('2026-11-01T00:00:00')","new Date('2026-12-01T00:00:00')"); rec('Dates au choix (novembre) exact', v==w, [v,w])
        await m.evaluate("ui.caFrom='2026-01-01';ui.caTo='2026-12-24';VIEWS.ca()"); await m.wait_for_timeout(300); rec('Longue période : barres par mois', await m.evaluate("document.querySelectorAll('.cabars .b').length")==12)
        # détails
        t=await m.inner_text('#main'); print([k for k in ['Paiements','Meilleurs produits','Par vendeur','Par rayon'] if k.lower() not in t.lower()]); rec('Paiements, meilleurs produits, vendeurs, rayons', all(k.lower() in t.lower() for k in ['Paiements','Meilleurs produits','Par vendeur','Par rayon']))
        net=await m.evaluate("(N=>N.ca-N.cost-N.dep===N.net&&N.dep>0)(caNums(...caRange('perso',0)))"); rec('Bénéfice net = CA − achats − dépenses', net)
        await m.evaluate("window.scrollTo(0,99999)"); await m.wait_for_timeout(200); await m.screenshot(path='c7_details.png')
        async with m.expect_download() as dl: await m.click('button:has-text("Excel")')
        d=await dl.value; rec('Export Excel', d.suggested_filename.startswith('chiffre-affaires-2026-01-01'), d.suggested_filename)
        href=await m.get_attribute('a.btn.ok','href'); rec('Bilan WhatsApp de la période', 'Chiffre' in __import__('urllib.parse').parse.unquote(href))
        # Plus menu et accueil complet
        await m.evaluate("go('plus')"); await m.wait_for_timeout(300); rec('Dans Plus › Argent', 'Chiffre d\'affaires' in await m.inner_text('#main'))
        await m.evaluate("go('home')"); await m.wait_for_timeout(300); await m.click('button:has-text("Voir tous les chiffres")'); await m.wait_for_timeout(300); t=await m.inner_text('#main'); print('HOME',t[:300].replace('\n',' | ')); rec('Accueil complet : bouton', 'par semaine, mois, année' in t.lower())
        await m.evaluate("setTheme('nuit');ui.caP='mois';ui.caOff=0;go('ca')"); await m.wait_for_timeout(400); await m.screenshot(path='c8_nuit.png'); await m.evaluate("setTheme('clair')")
        # ordinateur
        await m.set_viewport_size({'width':1280,'height':860}); await m.evaluate("ui.caP='semaine';VIEWS.ca()"); await m.wait_for_timeout(400); await m.screenshot(path='c9_ordi.png')
        rec('Aucune erreur JS', not E, E)
        print('TOTAL',len(R),'OK',sum(R),'KO',len(R)-sum(R)); await b.close()
asyncio.run(main())
