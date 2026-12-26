import asyncio,base64
from playwright.async_api import async_playwright
R=[]
def rec(n,ok,x=''): R.append(ok); print(('✓' if ok else '✗'),n,'→',x)
JS="""(sel)=>{const q=document.querySelector(sel);if(!q)return 'absent';const r=q.getBoundingClientRect();const x=r.left+r.width/2,y=r.top+r.height/2;const e=document.elementFromPoint(x,y);return (e===q||q.contains(e))?'visible':'cache par '+(e&&e.className)}"""
async def main():
    src='data:image/jpeg;base64,'+base64.b64encode(open('p.jpg','rb').read()).decode()
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,locale='fr-FR')
        m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Test'); await m.fill('#s_owner','Awa'); await m.fill('#s_pin','246810'); await m.click('text=Créer ma boutique'); await m.wait_for_timeout(1500)
        pid=await m.evaluate("""(s)=>{const p=db.products.find(x=>x.active&&!x.model&&x.stock>0&&!isDec(x));p.pics=['phx1'];PH.t['phx1']=s;db.settings.features=db.settings.features||{};db.settings.features.photos=true;save();go('vendre');return p.id}""",src)
        await m.wait_for_timeout(600)
        for _ in range(2): await m.evaluate(f"tapProduct('{pid}')"); await m.wait_for_timeout(300)
        await m.evaluate("VIEWS.vendre()"); await m.wait_for_timeout(500)
        el=await m.query_selector('.pc.on'); await el.scroll_into_view_if_needed(); await m.wait_for_timeout(300)
        rec('Caisse : compteur visible sur la photo', (await m.evaluate(JS,'.pc.on .q'))=='visible', await m.evaluate(JS,'.pc.on .q'))
        await el.screenshot(path='normal.png')
        await m.evaluate("db.settings.main.r=db.settings.main.r||{};me&&(db.settings.ui='ultra');setUi&&setUi('ultra')") if False else None
        await m.evaluate("db.settings.ownerUi='ultra';save();go('vendre')"); await m.wait_for_timeout(800)
        ok=await m.evaluate("!!document.querySelector('.utile')")
        if not ok:
            await m.evaluate("(()=>{const k=Object.keys(window).filter(k=>/ultra/i.test(k));return k})()")
        el=await m.query_selector('.utile.on')
        if el:
            await el.scroll_into_view_if_needed(); await m.wait_for_timeout(300)
            rec('Ultra simple : compteur visible sur la photo',(await m.evaluate(JS,'.utile.on .uq'))=='visible',await m.evaluate(JS,'.utile.on .uq'))
            await el.screenshot(path='ultra.png')
        else: rec('Ultra simple : tuile trouvée',False)
        rec('Aucune erreur JS',not E,E); print('TOTAL',len(R),'OK',sum(R)); await b.close()
asyncio.run(main())
