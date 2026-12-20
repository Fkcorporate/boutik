// Faux Wave pour tester sans argent réel : WAVE_API=http://localhost:3399 dans le serveur BoutikTak.
// Clés acceptées : toute clé contenant "GOOD". Page /pay/<id> : bouton Payer (succès) ou Annuler.
const http = require('http'), crypto = require('crypto'); const S = new Map(), PORT = +process.env.MOCK_PORT || 3399;
const HOOK = process.env.HOOK || '', HOOK_SECRET = process.env.HOOK_SECRET || '';
http.createServer((req, res) => {
  const u = new URL(req.url, 'http://x'), J = (c, o) => { res.writeHead(c, { 'Content-Type': 'application/json' }); res.end(JSON.stringify(o)); };
  let b = ''; req.on('data', d => b += d); req.on('end', async () => {
    const auth = String(req.headers.authorization || '');
    if (u.pathname.startsWith('/v1/') && !auth.includes('GOOD')) return J(401, { code: 'unauthorized', message: 'Invalid API key' });
    if (req.method === 'POST' && u.pathname === '/v1/checkout/sessions') { const x = JSON.parse(b || '{}'), id = 'cos-' + crypto.randomBytes(6).toString('hex');
      const s = { id, amount: x.amount, currency: x.currency, client_reference: x.client_reference, success_url: x.success_url, error_url: x.error_url, checkout_status: 'open', payment_status: 'processing', wave_launch_url: `http://localhost:${PORT}/pay/${id}` }; S.set(id, s); return J(200, s); }
    let m; if (req.method === 'GET' && (m = u.pathname.match(/^\/v1\/checkout\/sessions\/(.+)$/))) { const s = S.get(m[1]); return s ? J(200, s) : J(404, { code: 'not-found' }); }
    if ((m = u.pathname.match(/^\/pay\/(cos-[a-f0-9]+)$/))) { const s = S.get(m[1]); if (!s) return J(404, {});
      if (u.searchParams.has('ok') || u.searchParams.has('ko')) { const ok = u.searchParams.has('ok'); s.checkout_status = ok ? 'complete' : 'expired'; s.payment_status = ok ? 'succeeded' : 'cancelled'; if (ok) s.transaction_id = 'T_' + crypto.randomBytes(5).toString('hex').toUpperCase();
        if (ok && HOOK) { const body = JSON.stringify({ id: 'EV_' + Date.now(), type: 'checkout.session.completed', data: s }), t = Math.floor(Date.now() / 1000), sig = crypto.createHmac('sha256', HOOK_SECRET).update(t + body).digest('hex'); fetch(HOOK, { method: 'POST', headers: { 'Content-Type': 'application/json', 'Wave-Signature': `t=${t},v1=${sig}` }, body }).catch(() => {}); }
        res.writeHead(302, { Location: ok ? s.success_url : s.error_url }); return res.end(); }
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }); return res.end(`<!doctype html><meta name=viewport content="width=device-width"><body style="font:18px system-ui;background:#1dc8f2;color:#00263a;text-align:center;padding:60px 20px"><h1>Wave (test)</h1><p>Payer <b>${s.amount} F CFA</b></p><p><a id=ok href="?ok" style="display:block;background:#00263a;color:#fff;padding:16px;border-radius:14px;text-decoration:none">Payer</a></p><p><a id=ko href="?ko">Annuler</a></p>`); }
    // utilitaire de test : forcer un montant différent
    if ((m = u.pathname.match(/^\/_tamper\/(cos-[a-f0-9]+)$/))) { const s = S.get(m[1]); s.amount = u.searchParams.get('amount'); return J(200, s); }
    J(404, {});
  });
}).listen(PORT, () => console.log('faux Wave sur ' + PORT));
