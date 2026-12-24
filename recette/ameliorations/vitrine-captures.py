import asyncio, base64, sys
from playwright.async_api import async_playwright
OUT=sys.argv[1] if len(sys.argv)>1 else 'v'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
        m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Maison Awa'); await m.fill('#s_owner','Awa'); await m.evaluate("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("closeModal&&closeModal();me={id:'owner',role:'owner'};db.settings.features=Object.assign(db.settings.features||{},{photos:true});save()")
        for i,f in enumerate(['huile','savon','riz','lait']):
            data='data:image/jpeg;base64,'+base64.b64encode(open('/home/claude/photos/'+f+'.jpg','rb').read()).decode()
            await m.evaluate("async ([i,data])=>{ const bl=await (await fetch(data)).blob(); const pic=await picFromFile(new File([bl],'x.jpg',{type:'image/jpeg'})); const id=uid(); PH.t[id]=pic.t; await phPut(id,pic); const p=db.products[i]; p.pics=[id]; p.desc='Produit de qualité, livré rapidement dans tout Abidjan.'; save(); }", [i,data])
        await m.evaluate("vitQuick()"); await m.wait_for_timeout(6000); await m.evaluate("closeModal&&closeModal();syncNow()"); await m.wait_for_timeout(3000)
        slug=await m.evaluate("SYNC.cfg.vslug"); print('slug',slug)
        v=await c.new_page(); v.on('pageerror',lambda e:E.append('V '+str(e)))
        await v.goto('http://localhost:3311/v/'+slug); await v.wait_for_timeout(2500)
        await v.screenshot(path=OUT+'_m1.png')
        await v.evaluate("document.getElementById('cat')&&document.getElementById('cat').scrollIntoView()"); await v.wait_for_timeout(900); await v.screenshot(path=OUT+'_m3_grid.png')
        await v.evaluate("scrollBy(0,700)"); await v.wait_for_timeout(700); await v.screenshot(path=OUT+'_m4_grid2.png'); await v.evaluate("scrollTo(0,0)")
        g=await v.evaluate("D.items.find(x=>x.pics&&x.pics.length)?.id || D.items[0].id"); await v.evaluate(f"openProd('{g}')"); await v.wait_for_timeout(800); await v.screenshot(path=OUT+'_m2_prod.png')
        d=await (await b.new_context(viewport={'width':1440,'height':900})).new_page(); await d.goto('http://localhost:3311/v/'+slug); await d.wait_for_timeout(2500); await d.screenshot(path=OUT+'_d1.png')
        await d.evaluate("document.getElementById('cat').scrollIntoView()"); await d.wait_for_timeout(900); await d.screenshot(path=OUT+'_d2.png')
        await d.evaluate(f"openProd('{g}')"); await d.wait_for_timeout(900); await d.screenshot(path=OUT+'_d3.png')
        print('ERR',E); await b.close()
asyncio.run(main())
