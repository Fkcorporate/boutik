import asyncio, json, http.client, subprocess, time
from playwright.async_api import async_playwright
B='http://localhost:3311'; R=[]
def rec(n,ok,x=''): R.append(ok); print(('✓' if ok else '✗'),n,'→',str(x)[:180], flush=True)
def H(m,p,b=None,tok=None):
    c=http.client.HTTPConnection('localhost',3311,timeout=20); h={'content-type':'application/json'}
    if tok: h['authorization']='Bearer '+tok
    c.request(m,p,json.dumps(b) if b is not None else None,h); r=c.getresponse(); d=r.read()
    try: return r.status, json.loads(d or b'null')
    except Exception: return r.status, d[:200]
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch(); E=[]
        async def phone():
            c=await br.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,locale='fr-FR'); pg=await c.new_page(); pg.on('pageerror',lambda e:E.append(str(e))); return pg
        async def create(pg, shop, owner, pin, url='/app/'):
            await pg.goto(B+url); await pg.wait_for_timeout(900); await pg.fill('#s_shop',shop); await pg.fill('#s_owner',owner); await pg.fill('#s_pin',pin); await pg.click('#s_demo + span'); await pg.click('text=Créer ma boutique'); await pg.wait_for_timeout(1000)
        async def online(pg):
            await pg.evaluate("go('reglages')"); await pg.wait_for_timeout(400)
            if not await pg.query_selector('#srv'): await pg.evaluate("go('distance')"); await pg.wait_for_timeout(300)
            await pg.evaluate(f"document.getElementById('srv').value='{B}'"); await pg.evaluate("enableOnline()"); await pg.wait_for_timeout(2500); await pg.evaluate("closeModal&&closeModal();syncNow()"); await pg.wait_for_timeout(1500)
        st,j=H('POST','/fabio/api/login',{'password':'adminadmin123'}); tok=j['token']
        A=await phone(); await create(A,'Beauté Mariam','Mariam','246810'); await online(A)
        ra=await A.evaluate("refInfo()"); rec('Boutique A : code de parrainage reçu', ra and len(ra['code'])==6, ra)
        await A.evaluate("go('parrain')"); await A.wait_for_timeout(400); await A.screenshot(path='r1_parrain_A.png')
        href=await A.get_attribute('a.btn.ok','href'); import urllib.parse as U; msg=U.unquote(href); rec('Message WhatsApp avec code et lien', ra['code'] in msg and '/?ref='+ra['code'] in msg, msg[:140])
        st,j=H('GET','/api/ref?code=ZZZZZZ'); rec('Code inconnu refusé', j=={'ok':False}, j)
        st,j=H('GET','/api/ref?code='+ra['code'].lower()); rec('Code reconnu (minuscules acceptées)', j.get('ok') and j['name']=='Beauté Mariam' and j['days']==30, j)
        # agent
        st,j=H('POST','/fabio/api/agents',{'name':'Ibrahim Koné','phone':'225 07 11 22 33 44','pct':30,'months':3},tok); ag=j['agents'][0]; rec('Console : agent créé', ag['code'].startswith('AG') and ag['pct']==30, ag['code'])
        # boutique B via lien du site
        Bp=await phone(); await Bp.goto(B+'/?ref='+ra['code']); await Bp.wait_for_timeout(2600)
        ban=await Bp.evaluate("(document.getElementById('refBan')||{}).textContent||''"); rec('Site : bandeau « Invitée par Beauté Mariam »', 'Beauté Mariam' in ban, ban); await Bp.screenshot(path='r2_site_invitation.png')
        h=await Bp.get_attribute('#ctaTry','href'); rec('Bouton d\'essai garde le code', h=='/app/?ref='+ra['code'], h)
        await Bp.click('#ctaTry'); await Bp.wait_for_timeout(1000)
        v=await Bp.eval_on_selector('#s_ref','e=>e.value'); rec('Inscription : code déjà rempli', v==ra['code'], v)
        await Bp.fill('#s_ref', ra['code']); await Bp.wait_for_timeout(900); hint=await Bp.inner_text('#s_refH'); rec('Code vérifié en direct', 'Beauté Mariam' in hint, hint); await Bp.screenshot(path='r3_inscription_code.png')
        await Bp.fill('#s_shop','Chez Awa Pagnes'); await Bp.fill('#s_owner','Awa'); await Bp.fill('#s_pin','135790'); await Bp.click('#s_demo + span'); await Bp.click('text=Créer ma boutique'); await Bp.wait_for_timeout(1000)
        await online(Bp); rb=await Bp.evaluate("refInfo()"); rec('B rattachée à A', rb['by'] and rb['by']['name']=='Beauté Mariam' and not rb['by']['done'], rb['by'])
        await Bp.evaluate("go('parrain')"); await Bp.wait_for_timeout(300); await Bp.screenshot(path='r4_parrain_B.png')
        await A.evaluate("syncNow()"); await A.wait_for_timeout(1500); r=await A.evaluate("refInfo()"); rec('A : 1 inscrite, 0 jour gagné', r['n']==1 and r['won']==0, r)
        # boutique C avec le code de l'agent, saisi dans « Mettre en ligne »
        C=await phone(); await create(C,'Quincaillerie Bamba','Bamba','112233'); await C.evaluate("go('reglages')"); await C.wait_for_timeout(300)
        if not await C.query_selector('#srv'): await C.evaluate("go('distance')"); await C.wait_for_timeout(300)
        await C.evaluate(f"document.getElementById('srv').value='{B}'"); await C.fill('#srvRef', ag['code']); await C.wait_for_timeout(900); rec('Code agent vérifié', 'Agent' in await C.inner_text('#srvRefH'), await C.inner_text('#srvRefH'))
        await C.evaluate("enableOnline()"); await C.wait_for_timeout(2500); await C.evaluate("closeModal&&closeModal();1")
        st,j=H('GET','/fabio/api/shops',tok=tok); S={x['stats']['shopName']:x for x in j['shops']}
        rec('C rattachée à l\'agent', (S['Quincaillerie Bamba'].get('by') or {}).get('k')=='agent', S['Quincaillerie Bamba'].get('by'))
        a0=S['Beauté Mariam']['plan']['until']; b0=S['Chez Awa Pagnes']['plan']['until']; bid=S['Chez Awa Pagnes']['id']; cid=S['Quincaillerie Bamba']['id']; aid=S['Beauté Mariam']['id']
        # 1er paiement de B → 30 jours pour les deux
        st,j=H('POST',f'/fabio/api/shop/{bid}/extend',{'months':1,'amount':20000,'method':'Orange Money'},tok); rec('Paiement de B enregistré', st==200, st)
        st,j=H('GET','/fabio/api/shops',tok=tok); S={x['stats']['shopName']:x for x in j['shops']}
        from datetime import datetime as D
        dd=lambda a,b: round((D.fromisoformat(b.replace('Z','+00:00'))-D.fromisoformat(a.replace('Z','+00:00'))).days)
        da=dd(a0,S['Beauté Mariam']['plan']['until']); db_=dd(b0,S['Chez Awa Pagnes']['plan']['until'])
        rec('A gagne 30 jours', da==30, da); rec('B : 1 mois payé + 30 jours offerts', 58<=db_<=62, db_)
        rec('Ligne « Parrainage » dans les paiements', any(x['method']=='Parrainage' for x in S['Beauté Mariam']['pays']))
        st,j=H('POST',f'/fabio/api/shop/{bid}/extend',{'months':1,'amount':20000,'method':'Orange Money'},tok); st,j=H('GET','/fabio/api/shops',tok=tok); S2={x['stats']['shopName']:x for x in j['shops']}
        rec('2e paiement : pas de nouveau cadeau', S2['Beauté Mariam']['plan']['until']==S['Beauté Mariam']['plan']['until'])
        await A.evaluate("syncNow()"); await A.wait_for_timeout(1500); await A.evaluate("VIEWS.parrain()"); await A.wait_for_timeout(300); r=await A.evaluate("refInfo()")
        rec('A voit « 30 jours gagnés »', r['won']==1 and '30' in await A.inner_text('#main'), r); await A.screenshot(path='r5_parrain_A_gagne.png')
        await Bp.evaluate("syncNow()"); await Bp.wait_for_timeout(1500); await Bp.evaluate("VIEWS.parrain()"); rec('B voit ses jours ajoutés', 'ont été ajoutés' in await Bp.inner_text('#main'))
        # agent : commission
        st,j=H('POST',f'/fabio/api/shop/{cid}/extend',{'months':3,'amount':54000,'method':'Wave'},tok)
        st,j=H('GET','/fabio/api/agents',tok=tok); a=j['agents'][0]; rec('Agent : 1 boutique payante, commission 30 % = 16 200', a['shops']==1 and a['payingShops']==1 and a['earned']==16200 and a['due']==16200, {k:a[k] for k in ['shops','payingShops','earned','due']})
        st,j=H('POST','/fabio/api/agents/pay',{'agent':a['id'],'amount':16200},tok); a=j['agents'][0]; rec('Commission versée → reste 0', a['due']==0 and a['out']==16200)
        rec('Agent : pas de jours offerts à C (ce n\'est pas un parrainage)', not any(x['method']=='Parrainage' for x in [s for s in H('GET','/fabio/api/shops',tok=tok)[1]['shops'] if s['id']==cid][0]['pays']))
        # rattachement manuel + refus de soi-même
        D_=await phone(); await create(D_,'Boutique Kouassi','Kouassi','445566'); await online(D_)
        st,j=H('GET','/fabio/api/shops',tok=tok); did=[x for x in j['shops'] if x['stats']['shopName']=='Boutique Kouassi'][0]['id']
        st,j=H('POST',f'/fabio/api/shop/{did}/by',{'code':ag['code']},tok); rec('Console : rattacher une boutique à la main', st==200 and j['shop']['by']['k']=='agent', st)
        me_ref=j['shop']['ref']; st,j=H('POST',f'/fabio/api/shop/{did}/by',{'code':me_ref},tok); rec('Une boutique ne peut pas se parrainer', st==400, st)
        st,j=H('POST','/fabio/api/agents',{'referral':{'on':False,'days':30}},tok); st,j=H('GET','/api/ref?code='+ra['code']); rec('Parrainage arrêté : plus de jours annoncés', j.get('days')==0, j)
        H('POST','/fabio/api/agents',{'referral':{'on':True,'days':30}},tok)
        # console UI
        K=await (await br.new_context(viewport={'width':1280,'height':900})).new_page(); K.on('pageerror',lambda e:E.append('console: '+str(e)))
        await K.goto(B+'/fabio'); await K.wait_for_timeout(800); await K.fill('input[type=password]','adminadmin123'); await K.keyboard.press('Enter'); await K.wait_for_timeout(1500)
        await K.evaluate("BK.agents()"); await K.wait_for_timeout(1000); await K.screenshot(path='r6_console_agents.png', full_page=True)
        rec('Console : écran agents', 'Ibrahim Koné' in await K.inner_text('#ov') and '16 200' in await K.inner_text('#ov'))
        await K.evaluate("BK.close&&BK.close()"); await K.evaluate(f"open('{bid}')"); await K.wait_for_timeout(800); t=await K.inner_text('#ov'); rec('Fiche boutique : « Apportée par Beauté Mariam »', 'Apportée par' in t and 'Beauté Mariam' in t)
        await K.evaluate("[...document.querySelectorAll('#ov h3')].find(h=>/Apportée/.test(h.innerText)).scrollIntoView()"); await K.wait_for_timeout(300); await K.screenshot(path='r7_console_fiche.png')
        # persistance après redémarrage
        subprocess.run("pkill -f 'node serv[e]r.js'", shell=True); time.sleep(.8)
        subprocess.Popen('cd /home/claude/src/boutik-main/boutik-server && PORT=3311 DATA_DIR=/tmp/rf ADMIN_PASSWORD=adminadmin123 exec node server.js > /tmp/rf2.log 2>&1', shell=True); time.sleep(1.5)
        st,j=H('GET','/api/ref?code='+ra['code']); rec('Après redémarrage : les codes marchent toujours', j.get('ok'), j)
        rec('Aucune erreur JS', not E, E)
        print('TOTAL',len(R),'OK',sum(R),'KO',len(R)-sum(R)); await br.close()
asyncio.run(main())
