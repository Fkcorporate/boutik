import asyncio, base64, hmac, hashlib, struct, time, re
from playwright.async_api import async_playwright
def totp(sec):
    k=base64.b32decode(sec+'='*(-len(sec)%8)); t=int(time.time()//30)
    h=hmac.new(k, struct.pack('>Q',t), hashlib.sha1).digest(); o=h[-1]&15
    return '%06d'%((struct.unpack('>I',h[o:o+4])[0]&0x7fffffff)%1000000)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); m=await (await b.new_context(viewport={'width':1280,'height':900})).new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto('http://localhost:3311/fabio'); await m.wait_for_timeout(700)
        await m.fill('#pw','TestAdmin12345'); await m.click('#lf button'); await m.wait_for_timeout(1000)
        await m.evaluate("BK.sec()"); await m.wait_for_timeout(700); await m.evaluate("BK.tfaSetup()"); await m.wait_for_timeout(700)
        await m.screenshot(path='A1_securite.png')
        txt=await m.inner_text('#tfa'); sec=re.search(r'clé : ([A-Z2-7 ]+)',txt).group(1).replace(' ','').strip()
        await m.fill('#tfc', totp(sec)); await m.evaluate("BK.tfaOn()"); await m.wait_for_timeout(800)
        await m.evaluate("sessionStorage.clear()"); await m.goto('http://localhost:3311/fabio'); await m.wait_for_timeout(600)
        await m.fill('#pw','TestAdmin12345'); await m.click('#lf button'); await m.wait_for_timeout(1000)
        print('otp visible', await m.is_visible('#otp'), await m.inner_text('#lerr'))
        await m.screenshot(path='A2_login2fa.png')
        await asyncio.sleep(31); await m.fill('#otp', totp(sec)); await m.click('#lf button'); await m.wait_for_timeout(1200)
        print('connecté', not await m.is_visible('#lf'), 'ERR', E); await m.screenshot(path='A3_ok.png')
        await b.close()
asyncio.run(main())
