import asyncio, sys
from playwright.async_api import async_playwright
R=[]
def rec(n,ok,x=''): R.append(ok); print(('✓' if ok else '✗'),n,'→',x)
INIT="""
window.__said=[];
const V=[{name:'Google UK English Female',lang:'en-GB',voiceURI:'g-en',localService:false},{name:'Google français',lang:'fr-FR',voiceURI:'g-fr',localService:false},{name:'Google العربية',lang:'ar-SA',voiceURI:'g-ar',localService:false}];
window.SpeechSynthesisUtterance=function(t){this.text=t;};
Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>V,speak:u=>window.__said.push([u.lang,u.text]),cancel:()=>{},addEventListener:()=>{}}});
try{localStorage.setItem('boutik_voix_lang',LANG)}catch(e){}
"""
async def run(b,lang):
    c=await b.new_context(viewport={'width':390,'height':844},locale='fr-FR')
    await c.add_init_script(INIT.replace('LANG',repr(lang)))
    m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
    await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(700)
    await m.fill('#s_shop','Test'); await m.fill('#s_owner','Awa'); await m.fill('#s_pin','246810'); await m.click('text=Créer ma boutique'); await m.wait_for_timeout(1500)
    await m.evaluate("localStorage.setItem(VOX_PK||'x','on')") if False else None
    await m.evaluate("db.settings.features=db.settings.features||{};db.settings.features.voice=true;db.settings.features.facile=true;save()")
    out={}
    async def grab(name,js):
        await m.evaluate("window.__said=[]"); await m.evaluate(js); await m.wait_for_timeout(700)
        out[name]=await m.evaluate("window.__said.slice(-1)[0]||null")
    await grab('accueil',"ui._saidHome=0;go('home')")
    await grab('carte',"sayV(l=>easySpeech('a',l),1)")
    await grab('tiroir',"sayV(l => vs(l, 'drawer', { n: nSay(5000) }))")
    await grab('pret',"sayV(l => vs(l, 'ready'))")
    await grab('commande',"sayV(l => vs(l, 'web1', { a: 'Fatou', n: nSay(12500) }))")
    await grab('demarrage',"ui._demSaid=null;go('demarrage')")
    await grab('visite_ultra',"sayV(l => vf(l, 'Touchez la photo du produit.'))")
    await grab('caisse_total',"vox('total',18500,1)")
    await c.close(); return out,E
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for lang,code in [('en','en'),('ar','ar'),('fr','fr'),('bci','fr')]:
            out,E=await run(b,lang)
            for k,v in out.items():
                ok = v is not None and v[0].lower().startswith(code)
                if code=='fr' and v: ok = ok and not any(w in v[1] for w in ['Today','Hello','اليوم'])
                rec(f'[{lang}] {k}', ok, v)
            rec(f'[{lang}] aucune erreur JS', not E, E)
        print('TOTAL',len(R),'OK',sum(R)); await b.close()
asyncio.run(main())
