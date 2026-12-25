import asyncio, sys, base64
from playwright.async_api import async_playwright
OUT=sys.argv[1]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=3,is_mobile=True,has_touch=True)
        m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Maison Awa'); await m.fill('#s_owner','Konan'); await m.evaluate("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("closeModal&&closeModal();me={id:'owner',role:'owner'};db.settings.essentiel=true;db.settings.features=Object.assign(db.settings.features||{},{photos:true});save();go('home')")
        for i,f in enumerate(['huile','savon','riz','lait']):
            data='data:image/jpeg;base64,'+base64.b64encode(open(f+'.jpg','rb').read()).decode()
            await m.evaluate("""async ([i,data])=>{ const r=await fetch(data); const bl=await r.blob(); const f=new File([bl],'x.jpg',{type:'image/jpeg'}); const pic=await picFromFile(f); const id=uid(); PH.t[id]=pic.t; await phPut(id,pic); const p=db.products[i]; p.pics=[id]; save(); }""", [i,data])
        await m.wait_for_timeout(300)
        await m.evaluate("go('vendre')"); await m.wait_for_timeout(600); await m.screenshot(path=OUT+'_caisse.png')
        await m.evaluate("setTheme('nuit');go('vendre')"); await m.wait_for_timeout(500); await m.screenshot(path=OUT+'_caisse_nuit.png')
        await m.evaluate("setTheme('jour');db.settings.ownerUi='ultra';save();go('vendre')"); await m.wait_for_timeout(600); await m.screenshot(path=OUT+'_ultra.png')
        print('ERR',E); await b.close()
asyncio.run(main())
