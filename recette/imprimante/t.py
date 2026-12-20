import asyncio, json, subprocess, time
from playwright.async_api import async_playwright
B='http://localhost:3312'
async def main():
    subprocess.run('rm -rf /tmp/pd; mkdir /tmp/pd; cd /home/claude/src/boutik-main/boutik-server && (PORT=3312 DATA_DIR=/tmp/pd nohup node server.js >/tmp/pd.log 2>&1 &)', shell=True); time.sleep(1.5)
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,timezone_id='Africa/Abidjan',locale='fr-FR'); m=await c.new_page(); err=[]; m.on('pageerror',lambda e:err.append(str(e)))
        await m.goto(B+'/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','Alimentation Chez Awa'); await m.fill('#s_owner','Konan'); await m.evaluate("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(500)
        await m.evaluate("me={id:'owner',role:'owner'};db.settings.features=Object.assign({},db.settings.features,{printer:true});db.settings.contact='Cocody Angré · 07 08 12 34 56';save();window.OUT=[];PRN.dev={name:'MPT-II'};PRN.ch={properties:{writeWithoutResponse:true},writeValueWithoutResponse:async p=>{OUT.push(...p)}};go('reglages')")
        await m.wait_for_timeout(500)
        await m.set_input_files('input[onchange^="rcptLogoPick"]','/home/claude/print/logo.png'); await m.wait_for_timeout(800)
        el=await m.query_selector('#pw'); await el.scroll_into_view_if_needed(); await m.evaluate("window.scrollBy(0,120)"); await m.wait_for_timeout(300); await m.screenshot(path='reglage.png')
        for w in (58,80):
            await m.evaluate(f"db.settings.printerW={w};OUT=[];const P=db.products.filter(p=>p.active).slice(0,3);P.forEach((p,k)=>addToCart(p.id,k+1,'scan','u'));openCart()"); await m.wait_for_timeout(300)
            await m.evaluate("giveAdd(10000)"); await m.evaluate("checkout()"); await m.wait_for_timeout(700); await m.evaluate("closeModal()")
            await m.evaluate("printReceipt(db.sales[0])"); await m.wait_for_timeout(1500)
            o=await m.evaluate("OUT"); json.dump(o,open(f'r{w}.json','w')); txt=bytes(o).decode('latin1')
            print(w, len(o), 'FCFA' in txt, ('-'*(48 if w==80 else 32)) in txt, '\x1dv0' in txt)
        # euro
        await m.evaluate("db.settings.curCode='EUR';db.settings.currency='€';db.settings.printerW=58;OUT=[];printReceipt(Object.assign({},db.sales[0],{total:4.05,given:5,items:[{name:'Baguette',qty:3,price:1.35}]}))"); await m.wait_for_timeout(1200)
        print('EUR' in bytes(await m.evaluate('OUT')).decode('latin1'))
        print('errors',err)
        await b.close()
asyncio.run(main())
