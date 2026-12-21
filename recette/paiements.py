import asyncio, json, subprocess, time, http.client
from playwright.async_api import async_playwright
B = 'http://localhost:3311'; OUT = '/home/claude/paytest'
RES = []
def rec(n, ok, x=''): RES.append((n, ok)); print(('✓' if ok else '✗'), n, '→', str(x)[:160], flush=True)
def H(m, p, b=None, hd=None):
    c = http.client.HTTPConnection('localhost', 3311, timeout=20); h = {'content-type': 'application/json'}; h.update(hd or {})
    c.request(m, p, json.dumps(b) if b is not None else None, h); r = c.getresponse(); d = r.read()
    try: return r.status, json.loads(d or b'null')
    except Exception: return r.status, d[:100]
async def main():
    subprocess.Popen('cd /home/claude/src/boutik-main/recette/wave-mock && nohup node mock.js > /tmp/mock.log 2>&1 &', shell=True)
    subprocess.Popen('rm -rf /tmp/pt && mkdir /tmp/pt && cd /home/claude/src/boutik-main/boutik-server && PORT=3311 DATA_DIR=/tmp/pt ADMIN_PASSWORD=adminadmin123 WAVE_API=http://localhost:3399 WAVE_POLL_MS=2000 nohup node server.js > /tmp/pt.log 2>&1 &', shell=True); time.sleep(1.6)
    async with async_playwright() as p:
        b = await p.chromium.launch(); ERR = []
        mk = lambda **k: b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='fr-FR', timezone_id='Africa/Abidjan', **k)
        c1 = await mk(); m = await c1.new_page(); m.on('pageerror', lambda e: ERR.append('app:' + str(e)))
        E = lambda js: m.evaluate(js)
        async def shot(n, pg=None): pg = pg or m; await pg.evaluate("document.querySelectorAll('.toast').forEach(t=>t.id?t.classList.remove('on'):t.remove())"); await pg.screenshot(path=f'{OUT}/{n}.png')
        await m.goto(B + '/app/'); await m.wait_for_timeout(900)
        await m.fill('#s_shop', 'Alimentation Chez Awa'); await m.fill('#s_owner', 'Konan'); await E("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(600)
        await E("db.settings.essentiel=false;save();me={id:'owner',role:'owner'};go('reglages')"); await m.wait_for_timeout(300)
        await E(f"document.getElementById('srv').value='{B}';enableOnline()"); await m.wait_for_timeout(2500); await E("closeModal&&closeModal();1")
        sh = await E("SYNC.cfg.shop"); rec('En ligne', bool(sh), sh)
        # Numéros de paiement
        await E("go('reglages')"); await m.wait_for_timeout(300)
        await m.fill('#pn_om', '07 07 12 34 56'); await m.fill('#pn_mtn', '05 05 12 34 56'); await E("payNumsSave()"); await E("syncNow();1"); await m.wait_for_timeout(1500)
        el = await m.query_selector('#pn_om'); await el.scroll_into_view_if_needed(); await m.evaluate("window.scrollBy(0,-90)"); await shot('R1_reglages')
        # Lien depuis le panier
        P = await E("db.products.filter(p=>p.active&&p.stock>5).slice(0,2).map(p=>[p.id,p.stock,p.price,p.name])")
        await E(f"cart=newCart();addToCart('{P[0][0]}',2,'manuel','u');addToCart('{P[1][0]}',1,'manuel','u');go('vendre');openCart()"); await m.wait_for_timeout(400)
        has = await E("[...document.querySelectorAll('.sheet button')].some(b=>/lien de paiement/.test(b.textContent))"); rec('Bouton « lien de paiement » dans le panier', has)
        await shot('R2_panier')
        await E("closeModal();preqNew(1)"); await m.wait_for_timeout(300); await m.fill('#pq_cli', 'Aïcha Koné'); await m.fill('#pq_tel', '0708091011'); await m.fill('#pq_fee', '1000'); await shot('R3_nouveau_lien')
        await E("preqCreate(1,document.querySelector('.sheet .btn.acc'))"); await m.wait_for_timeout(1500)
        q = await E("preqs()[0]"); tot = P[0][2]*2 + P[1][2] + 1000
        rec('Lien créé (articles + livraison)', q and q['amount'] == tot, q and q['amount'])
        wa = await E("document.querySelector('.sheet a[href*=\"wa.me\"]').href"); rec('Message WhatsApp au bon numéro', 'wa.me/2250708091011' in wa and '%2Fp%2F' in wa, wa[:80]); await shot('R4_lien_pret')
        rec('Panier vidé, stock inchangé', (await E("cart.items.length")) == 0 and (await E(f"prod('{P[0][0]}').stock")) == P[0][1])
        await E("closeModal()")
        # Le client ouvre le lien, paie par Orange Money et déclare
        c2 = await mk(); cl = await c2.new_page(); cl.on('pageerror', lambda e: ERR.append('client:' + str(e)))
        await cl.goto(f"{B}/p/{q['id']}"); await cl.wait_for_timeout(1200); await shot('C1_lien_client', cl)
        txt = await cl.inner_text('body'); rec('Page client : montant et numéros', 'Orange Money' in txt and '07 07 12 34 56' in txt, txt[:80].replace('\n', ' '))
        await cl.click('.op[data-k="om"]'); await cl.fill('#dr', 'MP241220.1530.B98765'); await cl.click('#decl .btn'); await cl.wait_for_timeout(1000); await shot('C2_declare', cl)
        rec('Client : « en cours de vérification »', 'vérification' in (await cl.inner_text('body')))
        await E("syncNow();1"); await m.wait_for_timeout(1800); await E("go('home')"); await m.wait_for_timeout(500)
        rec('Accueil : paiement client à vérifier', '1 paiement client à vérifier' in (await E("document.body.innerText")))
        await E("go('liens')"); await m.wait_for_timeout(400); await shot('R5_liens_a_verifier')
        # SMS collé → validé automatiquement
        await E("go('momo')"); await m.wait_for_timeout(300)
        await E(f"document.getElementById('sms').value='Vous avez recu {tot} FCFA de 0708091011. Ref: MP241220.1530.B98765. Solde: 125 000 FCFA';matchSms()"); await m.wait_for_timeout(2500)
        q = await E(f"preqs().find(x=>x.id==='{q['id']}')"); s0 = await E("db.sales[0]")
        rec('SMS → lien validé, vente créée', q['st'] == 'done' and s0['link'] == q['id'] and s0['total'] == tot and s0['op'] == 'Orange Money', [q['st'], s0.get('op'), s0.get('ref')])
        rec('Stock baissé à la validation', (await E(f"prod('{P[0][0]}').stock")) == P[0][1] - 2)
        await cl.reload(); await cl.wait_for_timeout(1200); rec('Client : « Paiement reçu »', 'Paiement reçu' in (await cl.inner_text('body'))); await shot('C3_recu', cl)
        # Wave automatique : clé du commerçant
        await E("go('reglages');waveKeyForm()"); await m.wait_for_timeout(300); await m.fill('#wkey', 'wave_ci_prod_GOODmerchantKEY01'); await E("waveKeySave()"); await m.wait_for_timeout(1500)
        rec('Clé Wave enregistrée', await E("SYNC.cfg.wave.on===true && SYNC.cfg.wave.last4==='EY01'"))
        el = await m.query_selector('text=Wave automatique activé'); await el.scroll_into_view_if_needed(); await m.evaluate("window.scrollBy(0,-120)"); await shot('R6_wave_active')
        rec('Clé absente des données du téléphone', 'GOODmerchant' not in (await E("JSON.stringify(SYNC.cfg)+JSON.stringify(db)")))
        # Lien montant libre payé par Wave
        await E("go('liens')"); await m.wait_for_timeout(200); await E("preqNew(0)"); await m.wait_for_timeout(200); await m.fill('#pq_amt', '15000'); await m.fill('#pq_lab', 'Acompte robe de mariée'); await m.fill('#pq_cli', 'Mme Bamba')
        await E("preqCreate(0,document.querySelector('.sheet .btn.acc'))"); await m.wait_for_timeout(1500); q2 = await E("preqs()[0]"); await E("closeModal()")
        await cl.goto(f"{B}/p/{q2['id']}"); await cl.wait_for_timeout(1000); await shot('C4_lien_wave', cl)
        await cl.click('.btn.wave'); await cl.wait_for_url('**/pay/cos-*'); await cl.click('#ok'); await cl.wait_for_url(f"**/p/{q2['id']}**"); await cl.wait_for_timeout(3500)
        rec('Client : payé par Wave, confirmé', 'Paiement reçu' in (await cl.inner_text('body'))); await shot('C5_wave_ok', cl)
        await E("syncNow();1"); await m.wait_for_timeout(2500); q2 = await E(f"preqs().find(x=>x.id==='{q2['id']}')"); s1 = await E("db.sales[0]")
        rec('Vente créée toute seule (Wave)', q2['st'] == 'done' and s1['link'] == q2['id'] and s1['op'] == 'Wave' and s1.get('momoOk') is True, [q2['st'], s1.get('op'), s1.get('ref')])
        await E("go('liens')"); await m.wait_for_timeout(300); await shot('R7_liens_historique')
        # Vitrine : commande payée par Wave après confirmation
        await E("db.settings.features=Object.assign({},db.settings.features,{vitrine:true,livraison:true});db.settings.vitrine={on:true,tagline:'Tout pour la maison',city:'Abidjan',wa:'2250708123456',zl:[{n:'Cocody',f:1000}],other:true};save();syncNow();1"); await m.wait_for_timeout(2000)
        slug = await E("SYNC.cfg.vslug"); st_, d = H('GET', f'/api/v/{slug}'); rec('Vitrine : Wave en ligne proposé', d.get('waveAuto') is True)
        g = [x for x in d['items'] if x['vars'][0]['q'] >= 2][0]; vid = g['vars'][0]['id']
        vp = await c2.new_page(); await vp.goto(f'{B}/v/{slug}'); await vp.wait_for_timeout(1500)
        await vp.evaluate(f"addCart('{vid}',1);openCart()"); await vp.wait_for_timeout(300); await vp.fill('#fn', 'Aïcha'); await vp.fill('#ft', '0708091011'); await vp.fill('#fa', 'Angré 8e tranche'); await vp.select_option('#fz', 'Cocody')
        await vp.click('.pay[data-k="wave"]'); await vp.evaluate("[...document.querySelectorAll('#sh button')].find(b=>/Envoyer ma commande/.test(b.textContent)).click()"); await vp.wait_for_timeout(1500); await shot('V1_commande', vp)
        await E("syncNow();1"); await m.wait_for_timeout(1800); oid = await E("vitOrders()[0].id"); await E(f"vitAccept('{oid}')"); await m.wait_for_timeout(600); await E("checkout()"); await m.wait_for_timeout(900); await E("closeModal&&closeModal();syncNow();1"); await m.wait_for_timeout(2000)
        sale = await E(f"db.sales.find(s=>s.web==='{oid}')"); rec('Commande acceptée → vente à livrer', sale and sale['pay'] == 'livraison', sale and sale['no'])
        await vp.reload(); await vp.wait_for_timeout(1800); await shot('V2a_bandeau', vp); await vp.click('button.closed'); await vp.wait_for_timeout(600)
        ok_btn = await vp.query_selector('#wpay'); rec('Client : bouton « Payer avec Wave »', bool(ok_btn)); await shot('V2_payer', vp)
        await vp.click('#wpay'); await vp.wait_for_url('**/pay/cos-*'); await vp.click('#ok'); await vp.wait_for_url(f'**/v/{slug}**'); await vp.wait_for_timeout(4000)
        rec('Client : « Payé par Wave »', 'Payé par Wave' in (await vp.inner_text('body'))); await shot('V3_paye', vp)
        await E("syncNow();1"); await m.wait_for_timeout(2000)
        r = await E(f"(s=>[!!s.wavePaid, livDue(s)])(db.sales.find(s=>s.web==='{oid}'))"); rec('Appli : commande payée, rien à récupérer chez le livreur', r[0] and r[1] == 0, r)
        # Abonnement BoutikTak payé par Wave
        _, j = H('POST', '/fabio/api/login', {'password': 'adminadmin123'}); tok = j['token']
        _, j = H('GET', '/fabio/api/shops', hd={'authorization': 'Bearer ' + tok}); cfg = j['config']; cfg['waveSub'] = {'on': True, 'key': 'wave_ci_prod_GOODplatformKEY99', 'secret': ''}
        st_, j = H('POST', '/fabio/api/config', cfg, hd={'authorization': 'Bearer ' + tok}); rec('Console : clé Wave abonnements', st_ == 200 and j['config']['waveSub']['hasKey'])
        u0 = await E("SYNC.cfg.sub.until"); await E("PUBC=null;PUBC_T=0;pubCfg().then(()=>go('reglages'))"); await m.wait_for_timeout(1200)
        btn = await m.query_selector('text=avec Wave'); rec('Appli : bouton « Payer … avec Wave »', bool(btn))
        if btn: await btn.scroll_into_view_if_needed(); await m.evaluate("window.scrollBy(0,-200)"); await shot('R8_abonnement')
        await E("subPayWave(document.querySelector('[onclick^=\"subPayWave\"]'))"); await m.wait_for_url('**/pay/cos-*'); await m.click('#ok'); await m.wait_for_url('**/app/**'); await m.wait_for_timeout(1500)
        await E("me={id:'owner',role:'owner'};render();1"); await m.wait_for_timeout(4000)
        u1 = await E("SYNC.cfg.sub.until"); rec('Abonnement prolongé tout seul', u1 > u0, [u0, u1]); await shot('R9_abonnement_paye')
        rec('Aucune erreur JavaScript', not ERR, ERR[:3])
        await b.close()
asyncio.run(main())
print('TOTAL', len(RES), 'OK', sum(1 for _, o in RES if o))
