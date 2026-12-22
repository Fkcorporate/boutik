import asyncio, subprocess, time, http.client, json
from playwright.async_api import async_playwright
B='http://localhost:3311'
def start(wipe):
    subprocess.run('pkill -f "node server.js"',shell=True); time.sleep(.6)
    subprocess.Popen(f'{"rm -rf /tmp/lo && mkdir /tmp/lo && " if wipe else ""}cd /home/claude/src/boutik-main/boutik-server && PORT=3311 DATA_DIR=/tmp/lo nohup node server.js > /tmp/lo.log 2>&1 &', shell=True); time.sleep(1.5)
def H(p):
    c=http.client.HTTPConnection('localhost',3311); c.request('GET',p); r=c.getresponse(); d=r.read(); return r.status, d
async def main():
    start(True)
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,timezone_id='Africa/Abidjan'); m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto(B+'/app/'); await m.wait_for_timeout(800); await m.fill('#s_shop','Chez Awa'); await m.fill('#s_owner','Konan'); await m.evaluate("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(700)
        await m.evaluate("me={id:'owner',role:'owner'};vitQuick()"); await m.wait_for_timeout(5000); await m.evaluate("closeModal&&closeModal();1")
        slug=await m.evaluate("SYNC.cfg.vslug"); print('vitrine avant', slug, H('/api/v/'+slug)[0])
        start(True)   # le serveur perd tout (redéploiement sans disque)
        print('après effacement', H('/api/v/'+slug)[0])
        await m.evaluate("syncNow();1"); await m.wait_for_timeout(6000)
        slug2=await m.evaluate("SYNC.cfg.vslug"); st,d=H('/api/v/'+slug2); print('vitrine après reconnexion', slug2, st, len(json.loads(d).get('items',[])) if st==200 else d[:80])
        print('modal', await m.evaluate("(document.querySelector('.sheet')||{}).innerText||''"))
        await m.screenshot(path='recover.png'); print('ERR',E); await b.close()
asyncio.run(main())
