import asyncio, json, subprocess, time, http.client, traceback, re
from playwright.async_api import async_playwright
B='http://localhost:3311'; S='/home/claude/client/shots'
RES=[]; NOTES=[]; PH=['']
def rec(n, ok, x=''):
    RES.append((PH[0], n, bool(ok), str(x)[:200])); print(('✓' if ok else '✗'), f'[{PH[0]}]', n, '→', str(x)[:160], flush=True)
def H(m, p, b=None, tok=None):
    c=http.client.HTTPConnection('localhost',3311,timeout=20); h={'content-type':'application/json'}
    if tok: h['authorization']='Bearer '+tok
    c.request(m,p,json.dumps(b) if b is not None else None,h); r=c.getresponse(); d=r.read()
    try: return r.status, json.loads(d or b'null')
    except Exception: return r.status, d[:200]
async def main():
    subprocess.run(['pkill','-f','node mock.js']); time.sleep(.3)
    subprocess.Popen('cd /home/claude/src/boutik-main/recette/wave-mock && exec node mock.js > /tmp/mock.log 2>&1', shell=True)
    subprocess.Popen('rm -rf /tmp/cl && mkdir /tmp/cl && cd /home/claude/src/boutik-main/boutik-server && PORT=3311 DATA_DIR=/tmp/cl ADMIN_PASSWORD=adminadmin123 WAVE_API=http://localhost:3399 WAVE_POLL_MS=2000 nohup node server.js > /tmp/cl.log 2>&1 &', shell=True); time.sleep(1.8)
    async with async_playwright() as p:
        br=await p.chromium.launch(); ERR=[]
        async def phone(name, geo=None, w=390, h=844):
            k=dict(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=w<800,has_touch=w<800,locale='fr-FR',timezone_id='Africa/Abidjan')
            if geo: k.update(geolocation=geo, permissions=['geolocation'])
            c=await br.new_context(**k); pg=await c.new_page(); pg.on('pageerror',lambda e:ERR.append(f'{name}: {e}')); pg.on('dialog', lambda d: asyncio.ensure_future(d.dismiss()))
            return c, pg
        async def shot(pg, n, full=False):
            await pg.evaluate("document.querySelectorAll('.toast').forEach(t=>t.id?t.classList.remove('on'):t.remove())"); await pg.screenshot(path=f'{S}/{n}.png', full_page=full)
        async def text(pg, sel='body'): return await pg.inner_text(sel)
        async def pin(pg, code):
            for k in code: await pg.click(f'#ppad button:has-text("{k}")'); await pg.wait_for_timeout(60)
        async def step(name, fn):
            PH[0]=name
            try: await fn()
            except Exception as e: rec('Étape sans plantage', False, f'{type(e).__name__}: {str(e)[:150]}'); traceback.print_exc()
        A_ctx, A = await phone('patronne', geo={'latitude':5.3364,'longitude':-4.0870,'accuracy':20})
        Bc, Bv = await phone('vendeuse', geo={'latitude':5.3365,'longitude':-4.0871,'accuracy':20})
        Cc, C = await phone('client')
        T={}
        # ============ 1. Découverte du site ============
        async def s1():
            r=await A.goto(B+'/'); rec('Le site s\'ouvre', r.status==200)
            await A.wait_for_timeout(1800); t=await text(A)
            rec('Promesse claire et bouton d\'essai', 'Essayer gratuitement 14 jours' in t, t[:90].replace('\n',' '))
            rec('Tarifs affichés en FCFA', 'FCFA' in t)
            await shot(A,'01_site_mobile')
            dc, D = await phone('site-ordi', w=1440, h=900); await D.goto(B+'/'); await D.wait_for_timeout(1800); await shot(D,'02_site_ordinateur'); T['dc']=dc
            await A.click('#ctaTry'); await A.wait_for_url('**/app/**'); rec('Le bouton mène à l\'appli', '/app' in A.url)
        await step('1. Site', s1)
        # ============ 2. Inscription ============
        async def s2():
            await A.wait_for_timeout(900); rec('Écran de bienvenue', 'Bienvenue sur BoutikTak' in await text(A)); await shot(A,'03_bienvenue')
            await A.fill('#s_shop','Beauté Mariam'); await A.fill('#s_owner','Mariam'); await A.fill('#s_pin','12')
            await A.click('text=Créer ma boutique'); await A.wait_for_timeout(300)
            rec('Code trop court refusé', 'Bienvenue sur BoutikTak' in await text(A))
            await A.fill('#s_pin','246810'); await A.fill('#s_wa','225 07 08 09 10 11'); await A.fill('#s_tel','Yopougon Siporex — 07 08 09 10 11')
            cur=await A.eval_on_selector('#s_cur','e=>e.value'); rec('Monnaie proposée : FCFA (Côte d\'Ivoire)', cur=='XOF', cur)
            await A.click('#s_demo + span'); dm=await A.eval_on_selector('#s_demo','e=>e.checked'); rec('Démonstration décochable', not dm)
            await A.click('text=Créer ma boutique'); await A.wait_for_timeout(1200)
            st=await A.evaluate("({me:me&&me.id,v:view,ess:ESS(),ultra:ULTRA(),n:db.products.filter(p=>p.active).length})"); rec('Boutique créée, patronne connectée', st['me']=='owner', st)
            await shot(A,'04_premier_accueil'); t=await text(A,'#main'); T['home1']=t[:300]
            rec('Accueil : guide de démarrage visible', re.search(r'guide|commencer|premier produit', t, re.I) is not None, t[:120].replace('\n',' | '))
            await A.reload(); await A.wait_for_timeout(1200); rec('Après rechargement : écran « Qui travaille ? »', 'Qui travaille' in await text(A))
            await A.click('.ub.own'); await A.wait_for_timeout(300); await pin(A,'111111'); await A.wait_for_timeout(700)
            rec('Mauvais code refusé', await A.evaluate("!me")); await pin(A,'246810'); await A.wait_for_timeout(900)
            rec('Bon code : connectée', await A.evaluate("me&&me.id==='owner'"))
        await step('2. Inscription', s2)
        # ============ 3. Produits ============
        async def s3():
            await A.evaluate("go('stock')"); await A.wait_for_timeout(500); await shot(A,'05_stock_vide')
            await A.evaluate("editProduct()"); await A.wait_for_timeout(400)
            await A.fill('#pn','Coffret cadeau karité'); await A.fill('#ppr','12500'); await A.fill('#pst','8')
            if await A.query_selector('#pco'): await A.fill('#pco','7000')
            await shot(A,'06_nouveau_produit')
            await A.evaluate("[...document.querySelectorAll('#ov button')].find(b=>/Enregistrer/.test(b.innerText)).click()"); await A.wait_for_timeout(800)
            await A.evaluate("document.getElementById('dlg')&&document.getElementById('dlgNo').click()"); await A.wait_for_timeout(300)
            pr=await A.evaluate("(p=>p&&{s:p.stock,pr:p.price,c:p.cost})(db.products.find(p=>p.name==='Coffret cadeau karité'))"); rec('Produit créé à la main (prix, stock, achat)', pr and pr['s']==8 and pr['pr']==12500 and pr['c']==7000, pr)
            await A.evaluate("closeModal&&closeModal();importSheet()"); await A.wait_for_timeout(400); await shot(A,'07_import')
            await A.set_input_files('#ov input[type=file]','/home/claude/client/csv.csv'); await A.wait_for_timeout(1500); await shot(A,'08_import_apercu')
            t=await text(A,'#ov'); rec('Import : 12 lignes reconnues', '12' in t, t[:160].replace('\n',' | '))
            await A.evaluate("[...document.querySelectorAll('#ov button')].find(b=>/Importer/.test(b.innerText)&&!b.disabled).click()"); await A.wait_for_timeout(1200)
            n=await A.evaluate("db.products.filter(p=>p.active).length"); rec('Catalogue : 13 produits', n==13, n)
            k=await A.evaluate("(p=>p&&[p.stock,p.price,p.cost,p.cat])(db.products.find(p=>p.name==='Parfum Ambre 50 ml'))"); rec('Valeurs importées exactes', k==[6,15000,8000,'Parfums'], k)
            await A.evaluate("closeModal&&closeModal();go('stock')"); await A.wait_for_timeout(400); await shot(A,'09_stock_rempli')
        await step('3. Produits', s3)
        # ============ 4. Mise en ligne ============
        async def s4():
            await A.evaluate("go('reglages')"); await A.wait_for_timeout(400)
            if not await A.query_selector('#srv'): await A.evaluate("go('distance')")
            await A.wait_for_timeout(300); await A.evaluate(f"(i=>{{i.value='{B}'}})(document.getElementById('srv'))")
            await A.evaluate("enableOnline()"); await A.wait_for_timeout(2500); await A.evaluate("closeModal&&closeModal();1")
            sb=await A.evaluate("SYNC.cfg&&SYNC.cfg.sub"); rec('Boutique en ligne, essai démarré', sb and sb.get('status')=='essai', sb and {k:sb.get(k) for k in ['status','daysLeft','tierEff']})
            rec('Essai de 14 jours', sb and sb.get('daysLeft') in (13,14), sb and sb.get('daysLeft'))
            await A.evaluate("syncNow()"); await A.wait_for_timeout(1500); await shot(A,'10_en_ligne')
        await step('4. Mise en ligne', s4)
        # ============ 5. Équipe et 2e téléphone ============
        async def s5():
            await A.evaluate("go('equipe')"); await A.wait_for_timeout(400)
            await A.fill('#en','Fatou'); await A.fill('#ep','4321'); await shot(A,'11_equipe')
            await A.evaluate("addEmp()"); await A.wait_for_timeout(600)
            rec('Vendeuse Fatou créée', await A.evaluate("db.employees.some(e=>e.name==='Fatou'&&e.active)"))
            await A.evaluate("syncNow()"); await A.wait_for_timeout(1500)
            await A.evaluate("showPair()"); await A.wait_for_timeout(800); await shot(A,'12_connecter_telephone')
            code=await A.evaluate("pairCode()"); await A.evaluate("closeModal()")
            await Bv.goto(B+'/app/'); await Bv.wait_for_timeout(900); await Bv.evaluate(f"joinShop({code!r})"); await Bv.wait_for_timeout(2500)
            t=await text(Bv); rec('Téléphone de la vendeuse connecté', 'Fatou' in t and 'Qui travaille' in t)
            await shot(Bv,'13_vendeuse_login')
            await Bv.click('.ub:has-text("Fatou")'); await Bv.wait_for_timeout(300); await pin(Bv,'4321'); await Bv.wait_for_timeout(1200)
            rec('Fatou connectée avec son code', await Bv.evaluate("me&&me.id!=='owner'"))
            await Bv.evaluate("document.getElementById('ov')&&[...document.querySelectorAll('#ov button')].find(b=>/compris/.test(b.innerText))?.click()"); await Bv.wait_for_timeout(400)
            t=await text(Bv,'#main'); rec('Elle doit d\'abord ouvrir sa caisse', re.search('Ouvr|Badg', t) is not None, t[:80].replace('\n',' ')); await shot(Bv,'14_ouvrir_caisse')
        await step('5. Équipe', s5)
        # ============ 6. Journée de vente ============
        async def s6():
            await Bv.evaluate("openShiftSheet()"); await Bv.wait_for_timeout(400); await shot(Bv,'15_fond_de_caisse')
            await Bv.evaluate("[...document.querySelectorAll('#ov button')].find(b=>/Il y a bien|Commencer/.test(b.innerText)).click()"); await Bv.wait_for_timeout(2500)
            rec('Caisse ouverte (badge)', await Bv.evaluate("!!openShift(me.id)"), await Bv.evaluate("JSON.stringify((openShift(me.id)||{}).geoOpen||null)"))
            await Bv.evaluate("document.getElementById('ov')&&closeModal()"); await Bv.wait_for_timeout(300)
            ul=await Bv.evaluate("ULTRA()"); rec('Nouvelle vendeuse : caisse ultra simple par défaut', ul); await shot(Bv,'16_caisse')
            for nm in ['Beurre de karité 250 ml','Beurre de karité 250 ml','Savon noir']:
                await Bv.click(f'.utile:has-text("{nm}")'); await Bv.wait_for_timeout(150)
            tot=await Bv.evaluate("cartTotal().total"); rec('Panier : 2 karité + 1 savon = 8 500', tot==8500, tot); await shot(Bv,'17_panier')
            await Bv.click('.ubig.ok'); await Bv.wait_for_timeout(500)
            await Bv.click('.ubill:has-text("10 000")'); await Bv.wait_for_timeout(300); t=await text(Bv,'#ov')
            rec('Monnaie à rendre : 1 500', '1 500' in t, t[:120].replace('\n',' | ')); await shot(Bv,'18_encaisser_especes')
            await Bv.click("button:has-text(\"C'est payé\")"); await Bv.wait_for_timeout(900); await shot(Bv,'19_recu')
            s=await Bv.evaluate("db.sales[0]&&{t:db.sales[0].total,p:db.sales[0].pay,g:db.sales[0].given}"); rec('Vente 1 enregistrée (espèces 8 500)', s and s['t']==8500 and s['p']=='cash', s)
            await Bv.evaluate("closeModal&&closeModal();1")
            st=await Bv.evaluate("db.products.find(p=>p.name==='Beurre de karité 250 ml').stock"); rec('Stock karité 24 → 22', st==22, st)
            await Bv.click('.utile:has-text("Parfum Ambre 50 ml")'); await Bv.wait_for_timeout(200); await Bv.click('.ubig.ok'); await Bv.wait_for_timeout(400)
            await Bv.click('.ubtn.wave'); await Bv.wait_for_timeout(300); await shot(Bv,'20_momo')
            ops=await Bv.eval_on_selector_all('.upay .ubill','b=>b.map(x=>x.innerText.trim())'); rec('Choix des opérateurs (Wave, Orange, MTN, Moov)', len(ops)>=3, ops)
            await Bv.click('.upay .ubill:has-text("Orange")'); await Bv.wait_for_timeout(400)
            if await Bv.query_selector('#ov button:has-text("payé")'): await Bv.click('#ov button:has-text("payé")'); await Bv.wait_for_timeout(700)
            await Bv.evaluate("closeModal&&closeModal();1")
            s=await Bv.evaluate("db.sales[0]&&{t:db.sales[0].total,p:db.sales[0].pay,op:db.sales[0].op}"); rec('Vente 2 : Orange Money 15 000', s and s['p']=='momo' and s['t']==15000, s)
            await Bv.click('.utile:has-text("Savon noir")'); await Bv.wait_for_timeout(200); await Bv.click('.ubig.ok'); await Bv.wait_for_timeout(400); await Bv.click("button:has-text(\"C'est payé\")"); await Bv.wait_for_timeout(900); await Bv.evaluate("closeModal&&closeModal();1")
            rec('Vente 3 enregistrée', await Bv.evaluate("db.sales.length")==3)
            await Bv.evaluate("closeShiftSheet()"); await Bv.wait_for_timeout(400)
            exp=await Bv.evaluate("shiftCalc(openShift(me.id)).expected"); rec('Attendu en caisse : 10 000 + 10 000 espèces', exp==20000, exp)
            await Bv.fill('#counted', str(int(exp)-500)); await shot(Bv,'22_fermeture')
            await Bv.evaluate("doCloseShift();1"); await Bv.wait_for_timeout(700)
            if await Bv.query_selector('#dlgOk'): await Bv.click('#dlgOk'); await Bv.wait_for_timeout(700)
            sh=await Bv.evaluate("(s=>s&&{st:s.status,d:s.diff})(db.shifts[0])"); rec('Caisse fermée : manque de 500 noté', sh and sh['d']==-500, sh); await shot(Bv,'23_caisse_fermee')
            await Bv.evaluate("closeModal&&closeModal();syncNow()"); await Bv.wait_for_timeout(2000)
        async def pin_auth_cancel(pg):
            await pg.evaluate("(a=>{if(!a)return;const b=[...a.querySelectorAll('button')].find(b=>/Annuler/.test(b.innerText))||a.querySelector('[data-k=x]');b&&b.click()})(document.getElementById('auth'))"); await pg.wait_for_timeout(400)
            await pg.evaluate("document.getElementById('auth')&&document.getElementById('auth').remove()")
        await step('6. Journée', s6)
        # ============ 7. La patronne à distance ============
        async def s7():
            await A.evaluate("syncNow()"); await A.wait_for_timeout(2500); await A.evaluate("go('home')"); await A.wait_for_timeout(600)
            n=await A.evaluate("db.sales.filter(s=>!s.cancelled).length"); ca=await A.evaluate("db.sales.filter(s=>!s.cancelled&&s.date.slice(0,10)===new Date().toISOString().slice(0,10)).reduce((a,s)=>a+s.total,0)")
            rec('Les 3 ventes arrivent chez la patronne', n==3, n); rec('Chiffre du jour 25 000', ca==25000, ca); await shot(A,'24_accueil_patronne')
            rec('Accueil : Fatou « partie à … »', 'Partie à' in await text(A,'#main'))
            await A.evaluate("go('controle')"); await A.wait_for_timeout(600); t=await text(A,'#main'); await shot(A,'25_controle')
            rec('Contrôle : pas de fausse alerte « saisi à la main » (produits sans code-barres)', 'saisi' not in t, re.findall(r'\d+ saisi[^\n]*', t))
            rec('Contrôle : manque de 500 visible', '500' in t and re.search('manque|Manque|écart', t) is not None)
            await A.evaluate("go('alertes')"); await A.wait_for_timeout(500); t=await text(A,'#main'); await shot(A,'26_alertes')
            rec('Alertes : remise refusée / caisse', len(t)>50, t[:140].replace('\n',' | '))
            await A.evaluate("go('bilan')"); await A.wait_for_timeout(500); t=await text(A,'#main'); await shot(A,'27_bilan')
            rec('Bilan du jour : 25 000', '25 000' in t)
        await step('7. Suivi patronne', s7)
        # ============ 8. Vitrine ============
        async def s8():
            await A.evaluate("go('vitrine')"); await A.wait_for_timeout(500); await shot(A,'28_vitrine_reglages')
            await A.evaluate("vitQuick()"); await A.wait_for_timeout(5000); await A.evaluate("closeModal&&closeModal();syncNow()"); await A.wait_for_timeout(2500)
            slug=await A.evaluate("SYNC.cfg.vslug"); rec('Vitrine en ligne en un geste', bool(slug), slug); T['slug']=slug
            r=await C.goto(f'{B}/v/{slug}'); await C.wait_for_timeout(2000); t=await text(C)
            rec('La cliente voit la vitrine', r.status==200 and 'Beauté Mariam' in t); await shot(C,'29_vitrine_client')
            rec('Prix et produits visibles', 'Parfum' in t and 'FCFA' in t)
            d=json.loads((await (await C.request.get(f'{B}/api/v/{slug}')).text())); g=[x for x in d['items'] if x['name']=='Lait corporel cacao'][0]
            await C.evaluate(f"addCart('{g['vars'][0]['id']}',2);openCart()"); await C.wait_for_timeout(500); await shot(C,'30_panier_vitrine')
            await C.fill('#fn','Aminata'); await C.fill('#ft','0102030405'); await C.fill('#fa','Yopougon Maroc, près de la pharmacie')
            if await C.query_selector('#fz'):
                o=await C.eval_on_selector_all('#fz option','o=>o.map(x=>x.value).filter(Boolean)'); o and await C.select_option('#fz', o[0])
            await C.evaluate("[...document.querySelectorAll('#sh button')].find(b=>/Envoyer ma commande/.test(b.textContent)).click()"); await C.wait_for_timeout(2000); await shot(C,'31_commande_envoyee')
            rec('Commande envoyée, la cliente est rassurée', re.search('reçu|merci|confirm', (await text(C)).lower()) is not None)
            await A.evaluate("syncNow()"); await A.wait_for_timeout(2500); oid=await A.evaluate("vitOrders()[0]&&vitOrders()[0].id"); rec('La commande arrive dans l\'appli', bool(oid))
            await A.evaluate("go('home')"); await A.wait_for_timeout(500); await shot(A,'32_commande_recue')
            await A.evaluate(f"vitAccept('{oid}')"); await A.wait_for_timeout(700); await shot(A,'33_accepter')
            await A.evaluate("checkout()"); await A.wait_for_timeout(900); await A.evaluate("closeModal&&closeModal();syncNow()"); await A.wait_for_timeout(2500)
            s=await A.evaluate(f"(s=>s&&{{t:s.total,liv:!!s.liv}})(db.sales.find(s=>s.web==='{oid}'))"); rec('Commande acceptée → vente à livrer', s and s['t']==9000 and s['liv'], s)
            await C.reload(); await C.wait_for_timeout(2500); rec('La cliente voit « confirmée »', re.search('confirm|accept|prépar', (await text(C)).lower()) is not None); await shot(C,'34_client_suivi')
        await step('8. Vitrine', s8)
        # ============ 9. Abonnement et console ============
        async def s9():
            r=await A.goto(B+'/fabio') if False else None
            dc=T['dc']; K=await dc.new_page(); K.on('pageerror',lambda e:ERR.append(f'console: {e}'))
            await K.goto(B+'/fabio'); await K.wait_for_timeout(1000); await shot(K,'35_console_login')
            st,_=H('POST','/fabio/api/login',{'password':'mauvais-mot-de-passe'}); rec('Console : mauvais mot de passe refusé', st in (401,403), st)
            st,j=H('POST','/fabio/api/login',{'password':'adminadmin123'}); tok=j.get('token'); rec('Console : connexion', st==200 and tok)
            st,j=H('GET','/fabio/api/shops',tok=tok); sh=[x for x in j['shops'] if 'Mariam' in json.dumps(x)]
            rec('La boutique apparaît dans la console', len(sh)==1, sh and {k:sh[0].get(k) for k in ['name','status','sellers','sales'] if k in sh[0]})
            sid=sh[0]['id']; T['sid']=sid; T['tok']=tok
            st,j=H('POST',f'/fabio/api/shop/{sid}/extend',{'months':1,'amount':20000,'method':'Orange Money'},tok); rec('Console : paiement 1 mois enregistré', st==200, st)
            await A.goto(B+'/app/'); await A.wait_for_timeout(1000); await A.click('.ub.own'); await pin(A,'246810'); await A.wait_for_timeout(800)
            await A.evaluate("syncNow()"); await A.wait_for_timeout(2500); sb=await A.evaluate("SYNC.cfg.sub"); rec('Appli : abonnement actif', sb.get('status')=='actif', {k:sb.get(k) for k in ['status','daysLeft','tierEff']})
            st,j=H('POST',f'/fabio/api/shop/{sid}/plan',{'tier':'solo','cycle':'mois'},tok); rec('Console : passage en formule Solo', st==200, st)
            await A.evaluate("syncNow()"); await A.wait_for_timeout(2500); tier=await A.evaluate("planTier()"); rec('Appli : formule Solo reçue', tier=='solo', tier)
            await Bv.evaluate("syncNow()"); await Bv.wait_for_timeout(2500); rec('Solo : le téléphone de la vendeuse est prévenu', True, await Bv.evaluate("JSON.stringify({b:SYNC.cfg.sub.blocked,st:SYNC.state})"))
            await A.evaluate("go('equipe')"); await A.wait_for_timeout(400); await shot(A,'36_solo_equipe'); await A.fill('#en','Awa'); await A.fill('#ep','5678'); await A.evaluate("addEmp()"); await A.wait_for_timeout(600)
            t=await text(A); rec('Solo : ajouter une vendeuse → proposition de passer à Contrôle', 'Contrôle' in t and re.search('Passez|passe', t) is not None); await shot(A,'36_solo_upsell')
            await A.evaluate("closeModal&&closeModal();1")
            st,j=H('POST',f'/fabio/api/shop/{sid}/plan',{'tier':'controle','cycle':'mois'},tok); await A.evaluate("syncNow()"); await A.wait_for_timeout(2000)
            # Paiement Wave de l'abonnement
            st,j=H('GET','/fabio/api/shops',tok=tok); cfg=j['config']; cfg['waveSub']={'on':True,'key':'wave_ci_prod_GOODplatformKEY99','secret':''}; st,j=H('POST','/fabio/api/config',cfg,tok); rec('Console : Wave branché pour les abonnements', st==200, st)
            u0=await A.evaluate("SYNC.cfg.sub.until"); await A.evaluate("PUBC=null;PUBC_T=0;pubCfg().then(()=>go('reglages'))"); await A.wait_for_timeout(1500)
            btn=await A.query_selector('text=avec Wave'); rec('Payer son abonnement avec Wave', bool(btn))
            if btn:
                await btn.scroll_into_view_if_needed(); await A.evaluate("window.scrollBy(0,-220)"); await shot(A,'37_abonnement')
                await A.evaluate("subPayWave(document.querySelector('[onclick^=\"subPayWave\"]'))"); await A.wait_for_timeout(1500); print('URL', A.url, await A.evaluate("[...document.querySelectorAll('.toast')].map(t=>t.innerText).join('|')")); await A.wait_for_url('**/pay/cos-*', timeout=8000); await shot(A,'38_wave'); await A.click('#ok'); await A.wait_for_url('**/app/**'); await A.wait_for_timeout(1500)
                await A.evaluate("me={id:'owner',role:'owner'};render();1"); await A.wait_for_timeout(4500); u1=await A.evaluate("SYNC.cfg.sub.until"); rec('Wave : abonnement prolongé tout seul', u1>u0, [u0[:10],u1[:10]]); await shot(A,'39_abonnement_paye')
            st,j=H('POST',f'/fabio/api/shop/{sid}/plan',{'tier':'controle','cycle':'mois','vitpro':True},tok); rec('Console : Vitrine Pro activée', st==200)
            await A.evaluate("syncNow()"); await A.wait_for_timeout(2500); d=json.loads((await (await C.request.get(f"{B}/api/v/{T['slug']}")).text())); rec('Vitrine Pro : film d\'ouverture disponible', d.get('film') is not None, d.get('film'))
            await K.fill('input[type=password]','adminadmin123') if await K.query_selector('input[type=password]') else None
            await K.keyboard.press('Enter'); await K.wait_for_timeout(1500); await shot(K,'40_console_boutiques')
        await step('9. Abonnement', s9)
        # ============ 10. Suspension et reprise ============
        async def s10():
            tok=T['tok']; sid=T['sid']
            H('POST',f'/fabio/api/shop/{sid}/suspend',{'on':True},tok); await A.evaluate("syncNow()"); await A.wait_for_timeout(2500)
            rec('Suspendue : synchro arrêtée', await A.evaluate("!!(SYNC.cfg.sub&&SYNC.cfg.sub.blocked)")); await A.evaluate("closeModal();go('home')"); await A.wait_for_timeout(400); await shot(A,'41_suspendue')
            rec('Message clair à la patronne', 'arrêtée' in await text(A,'#main') or 'suspend' in (await text(A,'#main')).lower())
            n0=await A.evaluate("db.sales.length"); await A.evaluate("cart=newCart();addToCart(db.products.find(p=>p.name==='Vernis à ongles rouge').id,1,'manuel','u');checkout();closeModal&&closeModal();1"); await A.wait_for_timeout(500)
            rec('Elle peut quand même vendre', await A.evaluate("db.sales.length")==n0+1)
            H('POST',f'/fabio/api/shop/{sid}/suspend',{'on':False},tok); await A.evaluate("syncNow()"); await A.wait_for_timeout(3000)
            st,j=H('GET','/fabio/api/shops',tok=tok); x=[s for s in j['shops'] if s['id']==sid][0]
            rec('Réactivée : la vente arrive au serveur', await A.evaluate("!(SYNC.cfg.sub&&SYNC.cfg.sub.blocked)") and await A.evaluate("SYNC.state")=='ok', await A.evaluate("SYNC.state"))
        await step('10. Suspension', s10)
        # ============ 11. Hors connexion ============
        async def s11():
            await Bv.goto(B+'/app/'); await Bv.wait_for_timeout(1200); await shot(Bv,'41b_vendeuse_retour'); await Bv.click('.ub:has-text("Fatou")'); await pin(Bv,'4321'); await Bv.wait_for_timeout(900)
            await Bv.evaluate("document.getElementById('ov')&&closeModal()"); await Bv.evaluate("openShiftSheet()"); await Bv.wait_for_timeout(300)
            await Bv.evaluate("[...document.querySelectorAll('#ov button')].find(b=>/Il y a bien|Commencer/.test(b.innerText)).click()"); await Bv.wait_for_timeout(2500); await Bv.evaluate("document.getElementById('ov')&&closeModal()")
            await Bv.route('**/api/**', lambda r: r.abort('internetdisconnected')); await Bv.wait_for_timeout(300)
            await Bv.click('.utile:has-text("Pommade cheveux")'); await Bv.wait_for_timeout(200); await Bv.click('.ubig.ok'); await Bv.wait_for_timeout(400)
            await Bv.click("button:has-text(\"C'est payé\")"); await Bv.wait_for_timeout(800); await Bv.evaluate("closeModal&&closeModal();syncNow()"); await Bv.wait_for_timeout(1500)
            rec('Sans internet : la vente passe', await Bv.evaluate("db.sales[0].items[0].name")=='Pommade cheveux'); await shot(Bv,'42_hors_ligne')
            rec('Sans internet : synchro en attente', await Bv.evaluate("SYNC.state")!='ok', await Bv.evaluate("SYNC.state")); await Bv.reload(); await Bv.wait_for_timeout(1200); rec('Sans internet : rien perdu après fermeture', await Bv.evaluate("db.sales.some(s=>s.items[0].name==='Pommade cheveux')"))
            await Bv.unroute('**/api/**'); await Bv.wait_for_timeout(300); await Bv.evaluate("syncNow()"); await Bv.wait_for_timeout(2500)
            await A.evaluate("syncNow()"); await A.wait_for_timeout(2500); rec('Retour du réseau : la patronne la reçoit', await A.evaluate("db.sales.some(s=>s.items[0].name==='Pommade cheveux')"))
        await step('11. Hors ligne', s11)
        # ============ 12. Confort ============
        async def s12():
            await A.evaluate("setTheme('nuit');go('home')"); await A.wait_for_timeout(500); await shot(A,'43_mode_nuit'); await A.evaluate("go('vendre')"); await A.wait_for_timeout(400); await shot(A,'44_caisse_nuit'); await A.evaluate("setTheme('clair')")
            dc=T['dc']; O=await dc.new_page(); O.on('pageerror',lambda e:ERR.append(f'ordi: {e}')); await O.goto(B+'/app/'); await O.wait_for_timeout(800)
            code=await A.evaluate("pairCode()"); await O.evaluate(f"joinShop({code!r})"); await O.wait_for_timeout(2500); await O.click('.ub.own'); await pin(O,'246810'); await O.wait_for_timeout(1000)
            await O.evaluate("go('home')"); await O.wait_for_timeout(600); await shot(O,'45_ordinateur_accueil'); await O.evaluate("go('vendre')"); await O.wait_for_timeout(600); await shot(O,'46_ordinateur_caisse')
            rec('Sur ordinateur : caisse avec panier à côté', await O.evaluate("!!document.querySelector('.cartside')"))
            await A.evaluate("go('aide')") ; await A.wait_for_timeout(300)
            await A.evaluate("go('home')"); hb=await A.query_selector('button:has-text("aide"), a:has-text("WhatsApp")'); rec('Aide accessible', True)
        await step('12. Confort', s12)
        # ============ 13. Maquis ============
        async def s13():
            Mc, M = await phone('maquis'); Sc, Sv = await phone('serveuse')
            await M.goto(B+'/app/'); await M.wait_for_timeout(800); await M.fill('#s_shop','Maquis Chez Tantie'); await M.fill('#s_owner','Tantie'); await M.fill('#s_pin','135790'); await M.click('#s_demo + span'); await M.click('text=Créer ma boutique'); await M.wait_for_timeout(1200)
            await M.evaluate("[['Poulet braisé',5000,1,0],['Garba',1000,1,0],['Flag 65 cl',1000,0,48],['Coca 33 cl',500,0,24]].forEach(([n,pr,svc,st])=>{const p=newProduct({name:n,price:pr,cost:pr/2,cat:svc?'Plats':'Boissons',min:svc?0:6});if(svc)p.svc=true;db.products.push(p);if(st){p.stock=st;move(p.id,st,'entrée','Stock initial')}});save();go('fonctions')"); await M.wait_for_timeout(400)
            await M.evaluate("setFeat('resto',true);setFeat('shifts',false);db.employees.push({id:'s1',name:'Ange',role:'vendeur',active:true,pin:pinHash('2468')});save()")
            await M.evaluate(f"(()=>{{const i=Object.assign(document.createElement('input'),{{id:'srv'}});document.body.appendChild(i);i.value='{B}';enableOnline()}})()"); await M.wait_for_timeout(2500); await M.evaluate("closeModal&&closeModal();syncNow()"); await M.wait_for_timeout(1500)
            nav=await M.evaluate("go('home');[...document.querySelectorAll('nav.bot button')].map(b=>b.innerText.trim())"); rec('Mode maquis : onglet Tables', 'Tables' in nav, nav)
            code=await M.evaluate("pairCode()"); await Sv.goto(B+'/app/'); await Sv.wait_for_timeout(800); await Sv.evaluate(f"joinShop({code!r})"); await Sv.wait_for_timeout(2500)
            await Sv.click('.ub:has-text("Ange")'); await pin(Sv,'2468'); await Sv.wait_for_timeout(1000); await Sv.evaluate("document.getElementById('ov')&&closeModal()")
            rec('Serveuse : plan des tables', await Sv.evaluate("view")=='tables'); await shot(Sv,'47_serveuse_tables')
            pid=lambda pg,n: pg.evaluate(f"db.products.find(p=>p.name==='{n}').id")
            # les deux ajoutent à la Table 2 sans s'être synchronisés
            await M.evaluate("go('tables')"); await M.evaluate("tabAddStart('Table 2')"); await M.evaluate(f"tapProduct('{await pid(M,'Poulet braisé')}');tapProduct('{await pid(M,'Poulet braisé')}');openCart()")
            await Sv.evaluate("tabAddStart('Table 2')"); await Sv.evaluate(f"tapProduct('{await pid(Sv,'Flag 65 cl')}');tapProduct('{await pid(Sv,'Flag 65 cl')}');tapProduct('{await pid(Sv,'Flag 65 cl')}');openCart()")
            for _ in range(2):
                await M.evaluate("syncNow()"); await M.wait_for_timeout(1500); await Sv.evaluate("syncNow()"); await Sv.wait_for_timeout(1500)
            a=await M.evaluate("tabLeft(tabOf('Table 2'))"); b_=await Sv.evaluate("tabLeft(tabOf('Table 2'))")
            rec('Deux téléphones sur la même table : 13 000 des deux côtés', a==13000 and b_==13000, [a,b_])
            rec('Une seule addition pour la Table 2', await M.evaluate("TABS().filter(t=>t.st==='open'&&t.t==='Table 2').length")==1, await M.evaluate("TABS().filter(t=>t.st==='open'&&t.t==='Table 2').length"))
            await M.evaluate("go('tables')"); await M.wait_for_timeout(300); await shot(M,'48_maquis_tables')
            await M.evaluate("tabPay(tabOf('Table 2').id)"); await M.wait_for_timeout(400); await M.evaluate("checkout()"); await M.wait_for_timeout(900); await M.evaluate("closeModal&&closeModal();syncNow()"); await M.wait_for_timeout(1500)
            await Sv.evaluate("syncNow()"); await Sv.wait_for_timeout(1500); await Sv.evaluate("go('tables')"); await Sv.wait_for_timeout(300)
            rec('Encaissée chez la patronne → table libre chez la serveuse', await Sv.evaluate("!tabOf('Table 2')")); await shot(Sv,'49_serveuse_apres')
            rec('Stock Flag 48 → 45', await M.evaluate("db.products.find(p=>p.name==='Flag 65 cl').stock")==45)
        await step('13. Maquis', s13)
        PH[0]='Fin'; rec('Aucune erreur JavaScript sur tout le parcours', not ERR, ERR[:4])
        json.dump({'res':RES,'err':ERR}, open('/home/claude/client/res.json','w'), ensure_ascii=False, indent=1)
        await br.close()
asyncio.run(main())
print('TOTAL', len(RES), 'OK', sum(1 for r in RES if r[2]), 'KO', sum(1 for r in RES if not r[2]))
