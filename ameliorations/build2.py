import asyncio, base64, json
from playwright.async_api import async_playwright
P=[('karite','Beurre de karité pur',8500,10000,'Soins corps','Beurre de karité brut, non raffiné, pressé à froid par une coopérative de femmes de Korhogo. Nourrit la peau et les cheveux secs.',{'contenance':'250 ml','origine':'Korhogo, Côte d\'Ivoire'},24),
   ('coco','Huile de coco vierge',6000,0,'Soins corps','Huile de coco vierge pressée à froid. Pour le corps, les cheveux et le démaquillage.',{'contenance':'200 ml'},30),
   ('savon','Savon noir africain',2500,0,'Soins corps','Savon noir traditionnel au beurre de karité et à la cendre de cacao. Purifie en douceur.',{'poids':'150 g'},50),
   ('lait','Lait corporel cacao',7500,0,'Soins corps','Lait hydratant au beurre de cacao, texture fondante, parfum gourmand.',{'contenance':'400 ml'},18),
   ('ambre','Eau de parfum Ambre',24000,28000,'Parfums','Notes d\'ambre, de vanille et de bois de santal. Tenue longue.',{'contenance':'50 ml'},6),
   ('argan','Huile d\'argan',12000,0,'Visage','Huile d\'argan 100 % pure pour le visage et les pointes des cheveux.',{'contenance':'50 ml'},3),
   ('baume','Crème mains hibiscus',4500,0,'Visage','Crème mains à l\'hibiscus et au karité, pénètre vite, sans effet gras.',{'contenance':'75 ml'},40),
   ('coffret','Coffret Rituel',32000,0,'Coffrets','Le rituel complet : karité, huile de coco, savon noir et crème mains, dans un coffret cadeau.',{'contenu':'4 soins'},9)]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
        m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Maison Awa'); await m.fill('#s_owner','Awa'); await m.evaluate("document.getElementById('s_pin').value='246810';const d=document.getElementById('s_demo');if(d)d.checked=false;doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("closeModal&&closeModal();me={id:'owner',role:'owner'};db.settings.features=Object.assign(db.settings.features||{},{photos:true});db.products.forEach(p=>p.active=false);save()")
        async def pic(f):
            data='data:image/jpeg;base64,'+base64.b64encode(open(f+'.jpg','rb').read()).decode()
            return await m.evaluate("async (data)=>{ const bl=await (await fetch(data)).blob(); const pic=await picFromFile(new File([bl],'x.jpg',{type:'image/jpeg'})); const id=uid(); PH.t[id]=pic.t; await phPut(id,pic); return id }", data)
        ids=[]
        for k,n,pr,was,cat,desc,attrs,st in P:
            pid=await pic(k)
            ids.append(await m.evaluate("([n,pr,was,cat,desc,attrs,st,pid])=>{ const p=newProduct({name:n,price:pr,cost:Math.round(pr*.55),cat,desc,attrs,min:2}); p.pics=[pid]; if(was) p.was=was; p.born='2026-11-01'; db.products.push(p); move(p.id,st,'entrée','Stock'); recomputeStock(); save(); return p.id }", [n,pr,was,cat,desc,attrs,st,pid]))
        await m.evaluate("db.products.filter(p=>p.name==='Coffret Rituel'||p.name==='Crème mains hibiscus').forEach(p=>p.born='2026-12-20');save()")
        logo=await pic('logo'); cover=await pic('cover')
        await m.evaluate("vitQuick()"); await m.wait_for_timeout(6000); await m.evaluate("closeModal&&closeModal();1")
        await m.evaluate("([logo,cover,ids])=>{ db.settings.vitrine=Object.assign(vitCfg(),{tagline:'Soins naturels au karité, faits à Abidjan',city:'Abidjan',delay:'Livré en 24 h',color:'#4a5a3a',logo,cover,about:'Maison Awa sélectionne des soins naturels fabriqués en Côte d\\'Ivoire, avec des coopératives de femmes.',zl:[{n:'Cocody',f:1000},{n:'Plateau',f:1500},{n:'Marcory',f:1500},{n:'Yopougon',f:2000}],free:30000,cols:[{id:'essentiels',name:'Les essentiels',items:[ids[0],ids[1],ids[2],ids[6]]}]}); save(); }", [logo,cover,ids])
        await m.evaluate("syncNow()"); await m.wait_for_timeout(4000); await m.evaluate("syncNow()"); await m.wait_for_timeout(3000)
        slug=await m.evaluate("SYNC.cfg.vslug"); print('slug',slug)
        await m.evaluate("go('vitrine')"); await m.wait_for_timeout(600)
        await m.evaluate("document.querySelectorAll('.toast').forEach(t=>t.remove());[...document.querySelectorAll('h3')].find(h=>/Film et vidéo/.test(h.innerText))?.scrollIntoView()"); await m.wait_for_timeout(300); await m.screenshot(path='app_film_card.png')
        await m.evaluate("vitVideo();1"); await m.wait_for_timeout(5000); await m.screenshot(path='app_video_rec.png')
        await m.wait_for_function("typeof VVID!==\"undefined\" && !!VVID", timeout=40000)
        info=await m.evaluate("({type:VVID.blob.type,size:VVID.blob.size,name:VVID.file.name})"); print('video', info)
        b64=await m.evaluate("new Promise(ok=>{const r=new FileReader();r.onload=()=>ok(r.result.split(',')[1]);r.readAsDataURL(VVID.blob)})")
        import base64 as B; open('video.'+('mp4' if 'mp4' in info['type'] else 'webm'),'wb').write(B.b64decode(b64))
        await m.screenshot(path='app_video_done.png')
        print('ERR',E); await b.close()
asyncio.run(main())
