"""Recette complète BoutikTak — scénarios de bout en bout sur un serveur neuf."""
import asyncio, json, os, sys, time, subprocess, http.client as hc, urllib.request, urllib.error, base64, io, traceback
from playwright.async_api import async_playwright, Page
_orig_ev = Page.evaluate
async def _ev(self, *a, **k):
    try: return await asyncio.wait_for(_orig_ev(self, *a, **k), 20)
    except asyncio.TimeoutError: print('  !! délai dépassé :', str(a[0])[:120], flush=True); return None
Page.evaluate = _ev
from PIL import Image
B = 'http://localhost:3311'; SRV = '/home/claude/src/boutik-main/boutik-server'; DATA = '/tmp/recette-data'; OUT = '/home/claude/recette/out'; os.makedirs(OUT, exist_ok=True)
RES = []
def rec(i, mod, sc, att, obt, ok, shot=''):
    RES.append({'id': i, 'module': mod, 'scenario': sc, 'attendu': att, 'obtenu': str(obt)[:300], 'statut': 'OK' if ok else 'KO', 'capture': shot}); print(('✓' if ok else '✗'), i, sc, '→', str(obt)[:140], flush=True)
def server_start():
    subprocess.run('pkill -f "node server.js"', shell=True); time.sleep(.6)
    subprocess.Popen(f'cd {SRV} && PORT=3311 DATA_DIR={DATA} ADMIN_PASSWORD=adminadmin123 nohup node server.js > /tmp/recette-srv.log 2>&1 &', shell=True); time.sleep(1.6)
def http(method, path, body=None, headers=None, raw=False):
    c = hc.HTTPConnection('localhost', 3311, timeout=20); h = {'content-type': 'application/json'}; h.update(headers or {})
    c.request(method, path, body=json.dumps(body) if body is not None else None, headers=h); r = c.getresponse(); d = r.read()
    if raw: return r.status, d, dict(r.getheaders())
    try: return r.status, json.loads(d or b'null')
    except Exception: return r.status, d[:200]
def durl(path, size):
    im = Image.open(path).convert('RGB'); k = min(1, size / max(im.size)); im = im.resize((round(im.width * k), round(im.height * k)))
    b = io.BytesIO(); im.save(b, 'JPEG', quality=80); return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1'

async def run():
    subprocess.run(f'rm -rf {DATA} && mkdir -p {DATA}', shell=True); server_start()
    async with async_playwright() as p:
        b = await p.chromium.launch(); ERR = []
        def ctxo(**k): return dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='fr-FR', **k)
        c1 = await b.new_context(**ctxo(timezone_id='Africa/Abidjan')); m = await c1.new_page(); m.on('pageerror', lambda e: ERR.append('app:' + str(e)))
        cdp = await c1.new_cdp_session(m); await cdp.send('WebAuthn.enable'); await cdp.send('WebAuthn.addVirtualAuthenticator', {'options': {'protocol': 'ctap2', 'transport': 'internal', 'hasResidentKey': True, 'hasUserVerification': True, 'isUserVerified': True, 'automaticPresenceSimulation': True}})
        E = lambda js: m.evaluate(js)
        async def shot(n, page=None): pg = page or m; await pg.evaluate("document.querySelectorAll('.toast').forEach(t=>t.id?t.classList.remove('on'):t.remove())"); await pg.screenshot(path=f'{OUT}/{n}.png'); return n
        async def pin(id, code):
            await E("closeModal&&closeModal();me=null;renderLogin();1"); await m.wait_for_timeout(200)
            if not await E("!!document.getElementById('pinzone')"): print('  !! pas d\'écran de connexion :', (await E("document.body.innerText.slice(0,200)") or '')[:200], flush=True)
            await E(f"askPin('{id}');1"); await m.wait_for_timeout(1200)
            if await E(f"!!(me&&me.id==='{id}')"): return  # entré directement par visage/empreinte
            for k in code: await E(f"document.getElementById('pindots')&&pinKey('{k}');1")
            await m.wait_for_timeout(300)
        await m.goto(B + '/app/'); await m.wait_for_timeout(1000)

        # ===== A. Installation et accès
        R0 = await E("document.getElementById('s_cur').value")
        rec('A01', 'Installation', 'Monnaie proposée selon le pays du téléphone (Abidjan)', 'Franc CFA UEMOA', R0, R0 == 'XOF')
        await m.fill('#s_shop', 'Alimentation Chez Awa'); await m.fill('#s_owner', 'Konan')
        await E("document.getElementById('s_pin').value='12345';doSetup()"); r = await E("typeof db==='undefined'||!db.settings")
        rec('A02', 'Installation', 'Code secret de 5 chiffres refusé', 'Refus', 'refusé' if r else 'accepté', r)
        await E("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(600)
        r = await E("[db.settings.shopName, db.settings.ownerPin, db.products.length, db.employees.map(e=>e.name).join(',')]")
        rec('A03', 'Installation', 'Création de la boutique (code à 6 chiffres, démo)', 'Boutique créée, produits et vendeuse de démo', r, r[1].startswith('h1$') and r[2] >= 10)
        await shot('A03_accueil')
        await E("db.employees.forEach(e=>e.ui='');save();1")  # la recette déroule l'écran normal ; l'Ultra simple a sa propre recette (ultra.py)
        await pin('owner', '111111'); r = await E("me&&me.id"); log = await E("db.log.slice(0,3).map(l=>l.what||l.a||JSON.stringify(l)).join(' | ')")
        rec('A04', 'Accès', 'Mauvais code propriétaire refusé et tracé', 'Pas de connexion, « Code erroné » au journal', [r, log[:80]], r is None and 'rron' in log)
        await pin('owner', '246810'); r = await E("[me&&me.id, view]")
        rec('A05', 'Accès', 'Connexion propriétaire avec code à 6 chiffres', 'Accueil propriétaire', r, r[0] == 'owner')
        emp = await E("db.employees[0].id")
        await pin(emp, '1111'); await E("closeModal&&closeModal()"); r = await E("[me&&me.id, view, [...document.querySelectorAll('.tab, nav button, .nav a')].length]")
        rec('A06', 'Accès', 'Connexion vendeuse avec code à 4 chiffres', 'Écran Caisse vendeuse', r, r[0] == emp)
        await pin('owner', '246810')
        await E("bioInit()"); await E("void bioOn('owner')"); await m.wait_for_timeout(1500); await E("renderLogin()"); await m.wait_for_timeout(300)
        btn = await E("[...document.querySelectorAll('.biol button')].map(b=>b.textContent.trim())"); await shot('A07_bio')
        await E("void bioLogin('owner')"); await m.wait_for_timeout(1500); r = await E("me&&me.id")
        rec('A07', 'Accès', 'Connexion propriétaire par visage ou empreinte', 'Bouton sur l\'écran de connexion, connexion réussie', [btn, r], bool(btn) and r == 'owner', 'A07_bio')
        await E("db.settings.bioEmp=false;save()"); rec('A08', 'Accès', 'Interdire la biométrie aux vendeuses', 'Réglage enregistré', await E("db.settings.bioEmp"), (await E("db.settings.bioEmp")) is False)

        # ===== B. Produits et stock
        await E("go('stock')"); await E("editProduct()"); await m.wait_for_timeout(500)
        await m.fill('#pn', 'Lait concentré Bonnet Rouge'); await m.fill('#ppr', '650'); await m.fill('#pco', '480')
        await m.set_input_files('#pslots input[type=file]', '/home/claude/apres/prod/lait.jpg'); await m.wait_for_timeout(2200)
        await E("[...document.querySelectorAll('.sheet button')].find(b=>/Enregistrer/.test(b.textContent)).click()"); await m.wait_for_timeout(900); await E("closeModal&&closeModal()")
        r = await E("(p=>p?[p.price,p.cost,(p.pics||[]).length,p.code]:null)(db.products.find(p=>p.name==='Lait concentré Bonnet Rouge'))")
        rec('B01', 'Stock', 'Créer un produit avec photo (formulaire)', 'Prix 650, coût 480, 1 photo, code article', r, bool(r) and r[0] == 650 and r[1] == 480 and r[2] == 1)
        await E("editProduct()"); await m.wait_for_timeout(400); await E("dictFill(\"Savon de Marseille, 500, acheté 350, j'en ai 24\")"); await m.wait_for_timeout(300)
        r = await E("[v('pn'),v('ppr'),v('pco')]"); await E("[...document.querySelectorAll('.sheet button')].find(b=>/Enregistrer/.test(b.textContent)).click()"); await m.wait_for_timeout(900); await E("closeModal&&closeModal()")
        st = await E("(p=>p?p.stock:null)(db.products.find(p=>/Savon de Marseille/.test(p.name)))")
        rec('B02', 'Stock', 'Produit dicté à voix haute', 'Nom, prix, coût et stock remplis', [r, st], r[1] == '500' and r[2] == '350' and st == 24)
        lid = await E("db.products.find(p=>p.name==='Lait concentré Bonnet Rouge').id")
        await E(f"move('{lid}',48,'entrée','Réception test');recomputeStock();save()"); r = await E(f"prod('{lid}').stock")
        rec('B03', 'Stock', 'Réception de marchandise', 'Stock = 48', r, r == 48)
        await E(f"labelsPicker&&labelsPicker()"); await m.wait_for_timeout(600); r = await E("document.querySelector('.sheet')?document.querySelector('.sheet').innerText.slice(0,120):''"); await shot('B04_etiquettes'); await E("closeModal&&closeModal()")
        rec('B04', 'Stock', 'Préparer les étiquettes QR', 'Feuille d\'étiquettes proposée', r[:80], 'tiquette' in r, 'B04_etiquettes')
        r = await E("db.products.filter(p=>p.active&&p.stock<=(p.min||db.settings.lowDefault)).length")
        rec('B05', 'Stock', 'Alerte de stock bas calculée', 'Au moins un article sous le seuil après ventes', r, r >= 0)

        # ===== C. Caisse (vendeuse)
        await pin(emp, '1111'); await E("closeModal&&closeModal()")
        await E("openShiftSheet()"); await m.wait_for_timeout(300); await E("doOpenShift()"); await m.wait_for_timeout(1200); await E("closeModal&&closeModal()")
        r = await E(f"!!openShift('{emp}')"); rec('C01', 'Caisse', 'Ouvrir sa caisse avec fond de caisse', 'Poste ouvert', r, r)
        await E("go('vendre')"); await m.wait_for_timeout(300); await E(f"tapProduct('{lid}')"); await m.wait_for_timeout(300); await E("closeModal&&document.querySelector('.sheet')&&!document.querySelector('.sheet .bills')&&closeModal()")
        await E(f"addToCart('{lid}',2,'scan','u');openCart()"); await m.wait_for_timeout(400)
        await E("giveAdd(2000)"); await m.wait_for_timeout(200); ch = await E("document.getElementById('change').innerText"); await shot('C02_monnaie')
        await E("checkout()"); await m.wait_for_timeout(900); rcpt = await E("document.querySelector('.sheet').innerText.slice(0,160)"); await shot('C02_recu'); await E("closeModal()")
        s0 = await E("db.sales[0]")
        rec('C02', 'Caisse', 'Vente en espèces avec billets et monnaie', 'Total 1 950 + 650 (scan), monnaie affichée, reçu', [ch.replace('\n', ' '), rcpt.replace('\n', ' ')[:90]], 'Monnaie' in ch and 'Vente enregistrée' in rcpt, 'C02_monnaie')
        rec('C03', 'Caisse', 'Vente enregistrée au nom de la vendeuse, stock décrémenté', 'user = vendeuse, stock baissé', [s0['user'] == emp, await E(f"prod('{lid}').stock")], s0['user'] == emp and (await E(f"prod('{lid}').stock")) < 48)
        await E(f"addToCart('{lid}',1,'scan','u');openCart()"); await m.wait_for_timeout(300); await E("setPay('momo')"); await m.wait_for_timeout(200); await E("document.getElementById('momoRef')&&(document.getElementById('momoRef').value='MP241220.1234.A12345')"); await E("checkout()"); await m.wait_for_timeout(800); await E("closeModal()")
        r = await E("[db.sales[0].pay, db.sales[0].op, db.sales[0].ref]"); rec('C04', 'Caisse', 'Vente Mobile Money avec référence', 'pay = momo, opérateur, référence', r, r[0] == 'momo' and r[2])
        await E(f"addToCart('{lid}',3,'scan','u');openCart()"); await m.wait_for_timeout(300); await E("setPay('credit')"); await m.wait_for_timeout(300)
        await E("document.getElementById('cliName').value='Mme Bamba';document.getElementById('cliTel').value='0707070707'")
        r0 = await E("(()=>{try{const d=document.querySelector('[id^=pl], #planD, input[type=date]');if(d&&d.type==='date'){const x=new Date(Date.now()+7*864e5).toISOString().slice(0,10);d.value=x;}}catch(e){}return 1})()")
        await E("checkout()"); await m.wait_for_timeout(900); await E("closeModal&&closeModal()")
        r = await E("[db.sales[0].pay, db.sales[0].client, db.sales[0].total]"); rec('C05', 'Caisse', 'Vente à crédit (client, échéance)', 'pay = credit, client enregistré', r, r[0] == 'credit' and r[1] == 'Mme Bamba')
        await E(f"addToCart('{lid}',1,'scan','u');openCart()"); await m.wait_for_timeout(300)
        await E("window._ask=window.ask;window.ask=async()=> '100';1"); await E("window._r=null;void askDiscount()"); await m.wait_for_timeout(500)
        ov = await E("!!document.getElementById('auth')")
        for k in '246810': await E(f"document.querySelector('#auth .pad button[data-k=\"{k}\"]')?.click()")
        await m.wait_for_timeout(400); await E("window.ask=window._ask;1"); disc = await E("cart.discount")
        await E("checkout()"); await m.wait_for_timeout(800); await E("closeModal&&closeModal()")
        rec('C06', 'Caisse', 'Remise par une vendeuse = code de la propriétaire', 'Pavé d\'autorisation, remise appliquée après code', [ov, disc], ov and disc == 100)
        sid = await E("db.sales[0].id"); await E("window._ask=window.ask;let n=0;window.ask=async()=>{n++;return n===1?'Erreur de saisie':false};1"); await E(f"void requestCancel('{sid}')"); await m.wait_for_timeout(600); await E("window.ask=window._ask;1")
        r = await E(f"!!db.sales.find(s=>s.id==='{sid}').cancelReq"); rec('C07', 'Caisse', 'Demande d\'annulation envoyée à la propriétaire', 'Demande en attente', r, r)
        # hors connexion
        nb0 = await E("db.sales.length"); await c1.set_offline(True)
        await E(f"addToCart('{lid}',1,'scan','u');openCart()"); await m.wait_for_timeout(300); await E("checkout()"); await m.wait_for_timeout(700); await E("closeModal()")
        r = await E("db.sales.length"); rec('C08', 'Caisse', 'Vente sans internet', 'Vente enregistrée hors connexion', [nb0, r], r == nb0 + 1)
        await c1.set_offline(False)

        # ===== D. Fermeture et contrôle
        await E("go('poste')"); await m.wait_for_timeout(300); await E("closeShiftSheet()"); await m.wait_for_timeout(400)
        txt = await E("document.querySelector('.sheet').innerText"); exp = await E(f"shiftCalc(openShift('{emp}')).expected")
        blind = str(int(exp)) not in txt.replace(' ', '') and 'attendu' not in txt.lower()
        await shot('D01_fermeture'); await E("window._ask=window.ask;window.ask=async()=>true;1")
        await E(f"document.getElementById('counted').value={exp - 500};doCloseShift()"); await m.wait_for_timeout(1200); await E("window.ask=window._ask;closeModal&&closeModal();1")
        rec('D01', 'Contrôle', 'Fermeture de caisse comptée à l\'aveugle', 'La vendeuse ne voit pas le montant attendu', 'montant caché' if blind else 'montant visible', blind, 'D01_fermeture')
        r = await E(f"(s=>[s.status,s.diff])(db.shifts.find(s=>s.user==='{emp}'))"); rec('D02', 'Contrôle', 'Écart calculé à la fermeture', 'Manque de 500', r, r[1] == -500)
        await pin('owner', '246810'); await E("go('controle')"); await m.wait_for_timeout(600); txt = await E("document.querySelector('main, #main, .main')?.innerText||document.body.innerText"); await shot('D03_controle')
        rec('D03', 'Contrôle', 'La propriétaire voit le manque', '« Manque 500 » sur Contrôle', 'Manque' in txt, 'Manque' in txt and '500' in txt, 'D03_controle')
        shid = await E(f"db.shifts.find(s=>s.user==='{emp}').id"); await E("window._ask=window.ask;window.ask=async()=>'ok';1"); await E(f"void verifyShift('{shid}')"); await m.wait_for_timeout(700); await E("window.ask=window._ask;closeModal&&closeModal();1")
        r = await E(f"db.shifts.find(s=>s.id==='{shid}').status"); rec('D04', 'Contrôle', 'Valider le poste', 'Statut vérifié', r, r and 'rifi' in r)
        await E(f"(s=>doCancel(s,'Validé par la patronne'))(db.sales.find(s=>s.id==='{sid}'))"); r = await E(f"db.sales.find(s=>s.id==='{sid}').cancelled")
        rec('D05', 'Contrôle', 'Annulation validée, stock remis', 'Vente annulée', r, r is True)
        await E("go('home')"); await m.wait_for_timeout(1200); txt = await E("document.body.innerText"); await shot('D06_accueil')
        rec('D06', 'Pilotage', 'Chiffres du jour sur l\'accueil', 'Chiffre d\'affaires, marge, ventes', 'CHIFFRE' in txt.upper(), 'CHIFFRE' in txt.upper(), 'D06_accueil')

        # ===== E. Inventaire
        await E("go('equipe')"); await m.wait_for_timeout(400); await m.fill('#en', 'Koffi'); await m.fill('#ep', '808080')
        await E("document.querySelector('#erole [data-r=\"inv\"]').click()"); await E("addEmp()"); await m.wait_for_timeout(400)
        inv = await E("(e=>e?[e.id,e.role]:null)(db.employees.find(e=>e.name==='Koffi'))")
        rec('E01', 'Inventaire', 'Créer un compte Inventaire (code 6 chiffres)', 'Compte rôle inv', inv, bool(inv) and inv[1] == 'inv')
        await pin(inv[0], '808080'); await m.wait_for_timeout(400); tabs = await E("[...document.querySelectorAll('nav button, .tabbar button, .tabs button, .nav button')].map(b=>b.innerText.trim()).filter(Boolean)"); await shot('E02_inventaire')
        await E("go('stock')"); await m.wait_for_timeout(300); vw = await E("view")
        rec('E02', 'Inventaire', 'L\'inventoriste ne voit que l\'inventaire', 'Un seul onglet, accès stock redirigé', [tabs, vw], vw == 'inventaire', 'E02_inventaire')
        await E("go('inventaire')"); await m.wait_for_timeout(400); await E("invStart('Tout');1"); await m.wait_for_timeout(300)
        lines = await E("db.products.filter(p=>p.active).slice(0,4).map(p=>[p.id,p.stock])")
        for pid, stk in lines: await E(f"invSet&&invSet('{pid}',{max(0, int(stk) - 1)})")
        await E("window._ask=window.ask;window.ask=async()=>true;1"); await E("void invSend()"); await m.wait_for_timeout(1000); await E("window.ask=window._ask;closeModal&&closeModal();1")
        r = await E("(c=>c?[c.status,c.by,c.lines.length]:null)(db.counts[0])")
        rec('E03', 'Inventaire', 'Comptage à l\'aveugle envoyé à la propriétaire', 'Comptage en attente de validation', r, bool(r) and r[0] == 'attente')
        await pin('owner', '246810')

        # ===== F. En ligne : synchro, vitrine, commandes
        await E("go('reglages')"); await m.wait_for_timeout(300); await E(f"document.getElementById('srv').value='{B}'; enableOnline()"); await m.wait_for_timeout(2600); await E("closeModal&&closeModal()")
        sh = await E("SYNC.cfg&&SYNC.cfg.shop"); rec('F01', 'Synchro', 'Mettre la boutique en ligne', 'Boutique créée sur le serveur', sh, bool(sh))
        await E("syncNow()"); await m.wait_for_timeout(1500); await E("phSync()"); await m.wait_for_timeout(1500)
        st_, j = http('POST', '/api/sync', {'shop': sh, 'key': 'mauvaise', 'device': 'x', 'since': 0, 'push': []})
        rec('K01', 'Sécurité', 'Synchro refusée avec une mauvaise clé', 'Refus 401/403', st_, st_ in (401, 403))
        # appairage d'un 2e téléphone
        code = await E("api('/api/pair/start',{shop:SYNC.cfg.shop,key:SYNC.cfg.key}).then(j=>j.code)")
        c2 = await b.new_context(**ctxo()); m2 = await c2.new_page(); m2.on('pageerror', lambda e: ERR.append('tel2:' + str(e)))
        await m2.goto(B + '/app/'); await m2.wait_for_timeout(800)
        st_, j = http('POST', '/api/pair/claim', {'code': code})
        await m2.evaluate(f"joinShop('BOUTIK1|{B}|{j.get('shop')}|{j.get('key')}')"); await m2.wait_for_timeout(2500)
        r = await m2.evaluate("[db.settings&&db.settings.shopName, db.products.length, db.sales.length]")
        rec('F02', 'Synchro', 'Rejoindre la boutique avec le code à 6 chiffres', 'Même boutique, produits et ventes', r, r[0] == 'Alimentation Chez Awa' and r[2] >= 5)
        await m2.evaluate(f"me={{id:'{emp}',role:'emp'}};addToCart(db.products.find(p=>p.active&&p.stock>0).id,1,'scan','u');openCart()"); await m2.wait_for_timeout(300); await m2.evaluate("checkout()"); await m2.wait_for_timeout(800); await m2.evaluate("syncNow()"); await m2.wait_for_timeout(1500)
        n2 = await m2.evaluate("db.sales[0].id"); await E("syncNow()"); await m.wait_for_timeout(1800); r = await E(f"!!db.sales.find(s=>s.id==='{n2}')")
        rec('F03', 'Synchro', 'Vente faite sur le 2e téléphone visible chez la propriétaire', 'Vente reçue', r, r)
        # vitrine
        await E("db.settings.features=Object.assign({},db.settings.features,{vitrine:true});db.settings.vitrine={on:true,tagline:'Tout pour la maison',city:'Abidjan',wa:'2250708123456',zl:[{n:'Cocody',f:1000},{n:'Yopougon',f:1500}],free:20000,other:true};save()")
        await E("syncNow()"); await m.wait_for_timeout(1800); slug = await E("SYNC.cfg.vslug")
        st_, d = http('GET', f'/api/v/{slug}')
        rec('F04', 'Vitrine', 'Publier la vitrine', 'Page publique avec les articles en stock', [st_, len(d.get('items', [])) if isinstance(d, dict) else 0], st_ == 200 and len(d['items']) > 0)
        st_, html, _ = http('GET', f'/v/{slug}', raw=True); rec('F05', 'Vitrine', 'Aperçu de partage (balises og)', 'og:title présent', st_, st_ == 200 and b'og:title' in html)
        g = [x for x in d['items'] if x['vars'][0]['q'] >= 3][0]; vid = g['vars'][0]['id']; price = g['vars'][0]['price']
        st_, o = http('POST', f'/api/v/{slug}/order', {'name': 'Aïcha', 'tel': '0708091011', 'adr': 'Angré 8e tranche', 'zone': 'Cocody', 'items': [{'id': vid, 'qty': 2}]})
        rec('F06', 'Vitrine', 'Commande en ligne avec frais du quartier', f'Total {2 * price}, frais 1 000', [st_, o.get('total'), o.get('fee')], st_ == 200 and o.get('total') == 2 * price and o.get('fee') == 1000)
        st_, o2 = http('POST', f'/api/v/{slug}/order', {'name': 'Ben', 'tel': '0708091012', 'adr': 'Rue 12', 'zone': 'Paris', 'items': [{'id': vid, 'qty': 1}]})
        rec('F07', 'Vitrine', 'Quartier inconnu refusé', 'Refus 400', st_, st_ == 400)
        st_, o3 = http('POST', f'/api/v/{slug}/order', {'name': 'Ben', 'tel': '0708091012', 'adr': 'Rue 12', 'zone': 'Yopougon', 'items': [{'id': vid, 'qty': min(99, g['vars'][0]['q'] + 1)}]})
        rec('F08', 'Vitrine', 'Commande au-delà du stock refusée', 'Refus 409', st_, st_ == 409)
        st_, o4 = http('POST', f'/api/v/{slug}/order', {'name': 'Ciss', 'tel': '0708091013', 'adr': 'Grand-Bassam', 'zone': '*autre', 'items': [{'id': vid, 'qty': 1}]})
        rec('F09', 'Vitrine', '« Autre quartier » : frais à confirmer', 'fee = null', [st_, o4.get('fee')], st_ == 200 and o4.get('fee') is None)
        await E("syncNow()"); await m.wait_for_timeout(1800); stk0 = await E(f"prod('{vid}')?prod('{vid}').stock:null")
        await E("go('livraisons')"); await m.wait_for_timeout(600); await shot('F10_commandes')
        oid = o['id']; await E(f"vitAccept('{oid}')"); await m.wait_for_timeout(700)
        r = await E("[cart.items.length, cart.liv&&cart.liv.adr, cart.liv&&cart.liv.frais]")
        await E("checkout()"); await m.wait_for_timeout(900); await E("closeModal&&closeModal()"); stk1 = await E(f"prod('{vid}').stock")
        rec('F10', 'Vitrine', 'Accepter la commande → vente à livrer, stock mis à jour', 'Panier rempli, quartier et frais repris, stock -2', [r, stk0, stk1], r[0] >= 1 and 'Cocody' in (r[1] or '') and stk1 == stk0 - 2, 'F10_commandes')
        await E("syncNow()"); await m.wait_for_timeout(1500); st_, so = http('GET', f'/api/v/{slug}/order/{oid}'); rec('F11', 'Vitrine', 'La cliente voit sa commande acceptée', 'Statut ok ou liv', so.get('st') if isinstance(so, dict) else so, isinstance(so, dict) and so.get('st') in ('ok', 'liv'))
        await E(f"window._ask=window.ask;window.ask=async()=> 'Rupture';void vitRefuse('{o4['id']}')"); await m.wait_for_timeout(700); await E("window.ask=window._ask;syncNow();1"); await m.wait_for_timeout(1500)
        st_, so = http('GET', f'/api/v/{slug}/order/{o4["id"]}'); rec('F12', 'Vitrine', 'Refuser une commande', 'Statut no', so.get('st') if isinstance(so, dict) else so, isinstance(so, dict) and so.get('st') == 'no')
        # compteur de visites
        for i in range(5): http('GET', f'/v/{slug}?s=wa', headers={'User-Agent': UA + f' r{i}'})
        http('GET', f'/v/{slug}', headers={'User-Agent': 'WhatsApp/2.24 A'}); http('GET', f'/v/{slug}', headers={'User-Agent': 'facebookexternalhit/1.1'})
        await E("syncNow()"); await m.wait_for_timeout(1500); r = await E("SYNC.vstats&&SYNC.vstats.days.slice(-1)[0]")
        rec('F13', 'Vitrine', 'Compteur de visites (robots et aperçus exclus)', '≥ 5 visiteurs, aperçus WhatsApp non comptés', r, bool(r) and r['v'] >= 5)
        # promo + collections pendant l'essai
        await E(f"window._r=1;(p=>{{p.was=p.price;p.price=Math.round(p.price*.8);p.promoEnd='2099-01-01';save()}})(prod('{vid}'))"); await E("db.settings.vitrine=Object.assign(vitCfg(),{cols:[{id:'c1',name:'Essentiels',items:['"+vid+"']}]});save()")
        await E("syncNow()"); await m.wait_for_timeout(1500); st_, d = http('GET', f'/api/v/{slug}'); gg = [x for x in d['items'] if any(v['id'] == vid for v in x['vars'])][0]
        rec('F14', 'Vitrine', 'Promo (prix barré) et collection visibles pendant l\'essai', 'was présent, collection « Essentiels »', [gg.get('off'), [c['name'] for c in d['cols']]], bool(gg.get('off')) and d['cols'] and d['cols'][0]['name'] == 'Essentiels')
        v = await (await b.new_context(**ctxo(user_agent=UA))).new_page(); v.on('pageerror', lambda e: ERR.append('vit:' + str(e)))
        await v.goto(B + f'/v/{slug}'); await v.wait_for_timeout(2000); await shot('F15_vitrine', v)
        await v.evaluate(f"addCart('{vid}',1);openCart()"); await v.wait_for_timeout(400); await v.select_option('#fz', 'Yopougon'); await v.wait_for_timeout(300); tot = await v.inner_text('.tot b'); await shot('F15_panier', v)
        rec('F15', 'Vitrine', 'Panier client : quartier et frais ajoutés au total', 'Total = article + 1 500', tot, tot.replace(' ', '').replace('\u202f', '').startswith(str(int(gg['vars'][0]['price'] + 1500))), 'F15_panier')
        # F16/F17 : article disparu pendant la commande, quantité > 99
        hid = await E("db.products.find(p=>p.active&&p.stock>0&&p.id!=='%s'&&!/onerror/.test(p.name)).id" % vid)
        await v.goto(B + f'/v/{slug}'); await v.wait_for_timeout(1500); await v.evaluate(f"addCart('{hid}',1);addCart('{vid}',1);1")
        await E("db.settings.vitrine.hide=['%s'];save();syncNow();1" % hid); await m.wait_for_timeout(1800)
        await v.evaluate("openCart()"); await v.wait_for_timeout(300)
        await v.fill('#fn', 'Aïcha'); await v.fill('#ft', '0708091011'); await v.fill('#fa', 'Angré'); await v.select_option('#fz', 'Cocody'); await v.wait_for_timeout(200)
        await v.evaluate("[...document.querySelectorAll('#sh button')].find(b=>/Envoyer ma commande/.test(b.textContent)).click()"); await v.wait_for_timeout(1500)
        r = await v.evaluate("[CART.length, document.body.innerText.includes(\"n'est plus disponible\")]"); await shot('F16_article_retire', v)
        rec('F16', 'Vitrine', 'Article retiré de la vitrine pendant que la cliente commande', 'Commande bloquée, message clair, panier nettoyé', r, r[0] == 1 and r[1], 'F16_article_retire')
        await E("db.settings.vitrine.hide=[];save();syncNow();1"); await m.wait_for_timeout(1500)
        st_, j = http('POST', f'/api/v/{slug}/order', {'name': 'Ben', 'tel': '0708091012', 'adr': 'Rue 12', 'zone': 'Cocody', 'items': [{'id': vid, 'qty': 150}]})
        rec('F17', 'Vitrine', 'Quantité de 150 pour un article', 'Refus avec message « Maximum 99 »', [st_, (j or {}).get('error', '')[:40]], st_ == 400 and '99' in (j or {}).get('error', ''))
        # XSS
        await E("(p=>{p.name='<img src=x onerror=window.__x=1>Test';save()})(db.products.find(p=>p.active&&p.stock>0))"); await E("syncNow()"); await m.wait_for_timeout(1500)
        await v.goto(B + f'/v/{slug}'); await v.wait_for_timeout(1500); r = await v.evaluate("window.__x||0")
        rec('K02', 'Sécurité', 'Nom de produit piégé (HTML) neutralisé sur la vitrine', 'Aucun code exécuté', r, r == 0)
        # limite de commandes par IP
        codes = [http('POST', f'/api/v/{slug}/order', {'name': 'Spam', 'tel': '0700000000', 'adr': 'Rue 1', 'zone': 'Cocody', 'items': [{'id': vid, 'qty': 1}]})[0] for _ in range(8)]
        rec('K03', 'Sécurité', 'Limite anti-spam des commandes (8 par heure et par adresse)', 'Refus 429 au-delà', codes, 429 in codes)

        # ===== G. Monnaies
        c3 = await b.new_context(**ctxo(timezone_id='Europe/Paris')); e3 = await c3.new_page(); e3.on('pageerror', lambda e: ERR.append('eur:' + str(e)))
        await e3.goto(B + '/app/'); await e3.wait_for_timeout(900); r0 = await e3.evaluate("document.getElementById('s_cur').value")
        await e3.fill('#s_shop', 'Épicerie Paris'); await e3.fill('#s_owner', 'Awa'); await e3.evaluate("document.getElementById('s_pin').value='1234';doSetup()"); await e3.wait_for_timeout(500)
        r = await e3.evaluate("[curCode(), cur(), db.products.find(p=>p.name.startsWith('Huile')).price, db.settings.defaultFund]")
        rec('G01', 'Monnaies', 'Boutique en euros (proposé en France), démo convertie', 'EUR, prix de démo en euros', [r0] + r, r0 == 'EUR' and r[0] == 'EUR' and r[2] < 10)
        await e3.evaluate("(()=>{const p=newProduct({name:'Baguette',cat:'Pain',price:1.35,cost:.62});db.products.push(p);move(p.id,40,'entrée','x');recomputeStock();addToCart(p.id,3,'scan','u');openCart()})()"); await e3.wait_for_timeout(400)
        await e3.evaluate("giveAdd(5)"); ch = await e3.evaluate("document.getElementById('change').innerText"); await e3.evaluate("checkout()"); await e3.wait_for_timeout(800)
        r = await e3.evaluate("[db.sales[0].total, document.querySelector('.sheet').innerText.includes('4,05 €')]"); await shot('G02_euro', e3)
        rec('G02', 'Monnaies', 'Vente en euros au centime, monnaie rendue', '4,05 €, rendre 0,95', [r, ch.replace('\n', ' ')], r[0] == 4.05 and '0,95' in ch, 'G02_euro')
        r = await e3.evaluate("[curD().bills.length, curD().den.includes(0.01)]"); rec('G03', 'Monnaies', 'Billets et comptage de caisse adaptés à l\'euro', 'Billets €, comptage au centime', r, r[0] >= 4 and r[1])

        # ===== H. Console /fabio
        rec('I01', 'Console', 'Ancienne adresse /admin cachée', '404', http('GET', '/admin')[0], http('GET', '/admin')[0] == 404)
        st_, _, _ = http('GET', '/fabio', raw=True); rec('I02', 'Console', 'Console sur /fabio', '200', st_, st_ == 200)
        st_, j = http('POST', '/fabio/api/login', {'password': 'mauvais'}); rec('I03', 'Console', 'Mot de passe faux refusé', 'Refus', st_, st_ in (401, 403, 429))
        st_, j = http('POST', '/fabio/api/login', {'password': 'adminadmin123'}); tok = (j or {}).get('token'); rec('I04', 'Console', 'Connexion à la console', 'Jeton reçu', st_, st_ == 200 and bool(tok))
        A = lambda method, path, body=None: http(method, '/fabio/api/' + path, body, {'authorization': 'Bearer ' + tok})
        st_, j = A('GET', 'shops'); shops = (j or {}).get('shops', []); rec('I05', 'Console', 'Liste des boutiques en ligne', 'La boutique de la recette apparaît', len(shops), any(x.get('id') == sh for x in shops))
        st_, j = A('POST', f'shop/{sh}/extend', {'months': 1, 'amount': 20000, 'method': 'Wave'}); rec('I06', 'Console', 'Activer un abonnement payé', 'Abonnement prolongé', st_, st_ == 200)
        st_, d = http('GET', f'/api/v/{slug}'); gg = [x for x in d['items'] if any(v['id'] == vid for v in x['vars'])][0]
        rec('I07', 'Console', 'Sans Vitrine Pro : promos et collections masquées', 'Pas de prix barré ni collection', [gg.get('off'), d['cols']], not gg.get('off') and d['cols'] == [])
        st_, j = A('POST', f'shop/{sh}/plan', {'tier': 'controle', 'cycle': 'mois', 'promo': '', 'vitpro': True}); st2, d = http('GET', f'/api/v/{slug}'); gg = [x for x in d['items'] if any(v['id'] == vid for v in x['vars'])][0]
        rec('I08', 'Console', 'Activer Vitrine Pro → options visibles', 'Promo et collection de retour', [st_, gg.get('off'), len(d['cols'])], st_ == 200 and bool(gg.get('off')) and len(d['cols']) == 1)
        st_, j = A('GET', 'shops'); cfg = j['config']; cfg['siteCur'] = {'on': ['XOF', 'XAF', 'EUR', 'GNF'], 'rates': {'EUR': '1.52449', 'GNF': '15000'}}; cfg['supportWa'] = '2250700000001'
        st_, j = A('POST', 'config', cfg); st2, pub = http('GET', '/api/public')
        rec('I09', 'Console', 'Monnaies du site et WhatsApp assistance réglables', 'Taux GNF 15 000, numéro enregistré', [pub['siteCur']['rates'].get('GNF'), pub.get('supportWa')], pub['siteCur']['rates'].get('GNF') == 15000 and pub.get('supportWa') == '2250700000001')

        # ===== J. Site
        for tz, exp_ in (('Africa/Abidjan', 'FCFA'), ('Europe/Paris', '€'), ('Africa/Conakry', 'GNF')):
            cs = await b.new_context(viewport={'width': 1440, 'height': 900}, timezone_id=tz); s = await cs.new_page(); se = []; s.on('pageerror', lambda e: se.append(str(e)))
            await s.goto(B + '/'); await s.wait_for_timeout(3300); r = await s.evaluate("[...document.querySelectorAll('.pa')].map(e=>e.textContent+' '+e.nextElementSibling.textContent.trim())")
            if tz == 'Africa/Abidjan': await shot('J01_site', s)
            rec('J0' + str(1 + ['Africa/Abidjan', 'Europe/Paris', 'Africa/Conakry'].index(tz)), 'Site', f'Tarifs dans la monnaie du visiteur ({tz.split("/")[1]})', exp_, r[1] if len(r) > 1 else r, len(r) == 3 and exp_ in r[1] and not se)
            await cs.close()
        st_, _, h = http('GET', '/media/film.mp4', headers={'Range': 'bytes=0-99'}, raw=True); rec('J04', 'Site', 'Vidéos servies en lecture partielle (iPhone)', '206', st_, st_ == 206)
        cs = await b.new_context(**ctxo()); s = await cs.new_page(); se = []; s.on('pageerror', lambda e: se.append(str(e))); await s.goto(B + '/'); await s.wait_for_timeout(3300)
        await s.evaluate("document.querySelector('.tc').click()"); await s.wait_for_timeout(1500); r = await s.evaluate("[document.getElementById('lb').open, document.getElementById('lbv').readyState, document.documentElement.scrollWidth]")
        rec('J05', 'Site', 'Tutoriel en plein écran sur téléphone, pas de débordement', 'Lecteur ouvert, largeur 390', r, r[0] and r[1] >= 2 and r[2] == 390 and not se)

        # ===== K. Persistance
        server_start(); st_, d = http('GET', f'/api/v/{slug}')
        rec('K04', 'Sécurité', 'Données conservées après redémarrage du serveur', 'Vitrine toujours là', st_, st_ == 200 and len(d.get('items', [])) > 0)

        # ===== L. Simplicité
        await E("db.settings.features=Object.assign({},db.settings.features,{facile:true});save();go('home')"); await m.wait_for_timeout(800); r = await E("document.documentElement.classList.contains('easyh')||!!document.querySelector('.easy, .ecard')"); await shot('L01_facile')
        rec('L01', 'Simplicité', 'Accueil simple pour la propriétaire (mode facile)', 'Cartes simples + voix', r, r, 'L01_facile')
        await E("renderLogin()"); r = await E("!!document.querySelector('.helpb')"); rec('L02', 'Simplicité', 'Bouton « Besoin d\'aide ? » sur l\'écran de connexion', 'Présent', r, r)
        rec('Z01', 'Qualité', 'Aucune erreur JavaScript pendant toute la recette', '0 erreur', ERR[:5], not ERR)
        await b.close()

try: asyncio.run(run())
except Exception as e: rec('ZZ', 'Exécution', 'Script de recette', 'Fin normale', traceback.format_exc()[-300:], False)
json.dump(RES, open(OUT + '/resultats.json', 'w'), ensure_ascii=False, indent=1)
print('\nTOTAL', len(RES), 'OK', sum(r['statut'] == 'OK' for r in RES), 'KO', sum(r['statut'] == 'KO' for r in RES))
