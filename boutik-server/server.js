// BoutikTak — serveur de synchronisation + console super-admin (Node 18+, aucune dépendance)
// Démarrage : node server.js
// Variables : PORT, DATA_DIR, ADMIN_PASSWORD (obligatoire pour la console, 10 caractères min.), ADMIN_PATH (adresse de la console, défaut /fabio),
//             TRIAL_DAYS (essai gratuit, défaut 14), GRACE_DAYS (délai après expiration, défaut 7),
//             SUPPORT_CONTACT (affiché aux commerçants, ex. "Egalyx — WhatsApp +225 07 00 00 00")
const http = require('http'), fs = require('fs'), path = require('path'), crypto = require('crypto'), zlib = require('zlib');
const PORT = process.env.PORT || 3000;
const DATA = process.env.DATA_DIR || path.join(__dirname, 'data');
const PUB = path.join(__dirname, 'public');
const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || '';
// Adresse de la console : jamais /admin (testée par tous les robots). Réglable sur le serveur avec ADMIN_PATH.
const ADMIN_PATH = '/' + (String(process.env.ADMIN_PATH || 'fabio').replace(/[^a-zA-Z0-9_-]/g, '') || 'fabio');
const TRIAL_DAYS = +process.env.TRIAL_DAYS || 14;
const GRACE_DAYS = process.env.GRACE_DAYS !== undefined ? +process.env.GRACE_DAYS : 7;
// Réglables dans la console (priorité sur les variables d'environnement)
const trialDays = () => CFG.trialDays > 0 ? CFG.trialDays : TRIAL_DAYS;
const graceDays = () => CFG.graceDays >= 0 && CFG.graceDays !== null && CFG.graceDays !== undefined ? CFG.graceDays : GRACE_DAYS;
const billingOn = () => CFG.billing !== false;
const SUPPORT = process.env.SUPPORT_CONTACT || '';
// Assistant IA en ligne (facultatif) : sans clé, l'assistant de l'appli fonctionne seul, hors ligne.
const AI_KEY = process.env.ANTHROPIC_API_KEY || '';
const AI_MODEL = process.env.AI_MODEL || 'claude-haiku-5-5';
const AI_URL = process.env.AI_URL || 'https://api.anthropic.com/v1/messages';
const AI_DAILY = +process.env.AI_DAILY_LIMIT || 60;
const AI_SYSTEM = r => `Tu es l'assistant de BoutikTak, une application de caisse et de stock pour petits commerces en Afrique. Tu parles à ${r === 'vendeur' ? 'un vendeur de la boutique' : 'le propriétaire de la boutique'}.
Règles : réponds en français simple, en phrases courtes (6 lignes au plus), avec les montants dans la monnaie indiquée. Utilise uniquement les données fournies ; si l'information n'y est pas, dis-le simplement. N'invente aucun chiffre.
${r === 'vendeur' ? "Ne parle jamais de marges, de prix d'achat, de bénéfice, de l'argent attendu dans la caisse ni des autres vendeurs." : 'Tu peux donner des conseils de gestion concrets et prudents (stock, prix, crédit, contrôle des vendeurs). Pas de conseil juridique ou fiscal définitif.'}
Pour une question sur l'utilisation de l'appli, appuie-toi sur le champ aide_mode_emploi (le mode d'emploi officiel) : donne le chemin exact des écrans, n'invente aucun bouton ni aucune fonction.
Pour une question sans rapport avec la boutique ou l'appli, réponds poliment que tu aides seulement pour la boutique.`;
fs.mkdirSync(DATA, { recursive: true });

const COLS = new Set(['products', 'employees', 'sales', 'expenses', 'moves', 'payments', 'shifts', 'counts', 'log', 'settings', 'suppliers', 'supplies', 'supPays', 'tabs', 'reqs']);
const shops = new Map(), dirty = new Set();
const DAY = 864e5, nowIso = () => new Date().toISOString();

/* ---------- stockage ---------- */
function shopFile(id) { return path.join(DATA, id + '.json'); }
function getShop(id) {
  if (!/^[a-f0-9]{16}$/.test(id)) return null;
  if (shops.has(id)) return shops.get(id);
  const f = shopFile(id); if (!fs.existsSync(f)) return null;
  const s = JSON.parse(fs.readFileSync(f, 'utf8')); upgrade(s); shops.set(id, s); if (s._newRef) { delete s._newRef; dirty.add(id); } if (s.ref) REFS.set(s.ref, id); return s;
}
function upgrade(s) {
  if (!s.plan) s.plan = { until: new Date(new Date(s.created || Date.now()).getTime() + trialDays() * DAY).toISOString(), status: 'essai', suspended: false };
  s.devices = s.devices || {}; s.pays = s.pays || []; s.info = s.info || {}; s.lastSeen = s.lastSeen || s.created;
  if (!s.ref) { s.ref = newRefCode(); s._newRef = 1; } s.refs = s.refs || [];
}
/* ---------- Parrainage et agents commerciaux ----------
   Chaque boutique a un code (6 caractères). Une nouvelle boutique qui donne ce code à sa création est sa « filleule » :
   à son PREMIER paiement, les deux gagnent un mois offert. Un agent a aussi un code (AG…) : il touche une commission
   sur les paiements des boutiques qu'il apporte, pendant leurs premiers mois. */
const REF_ABC = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
const REFS = new Map(); // code → id de boutique (reconstruit au démarrage)
function newRefCode() { let c; do { c = Array.from(crypto.randomBytes(6), x => REF_ABC[x % REF_ABC.length]).join(''); } while (REFS.has(c) || /^AG/.test(c)); return c; }
const refCfg = () => Object.assign({ on: true, days: 30 }, CFG.referral || {});
const agentList = () => CFG.agents || [];
function refFind(code) {
  const c = String(code || '').trim().toUpperCase().replace(/[^A-Z0-9]/g, ''); if (!c) return null;
  const a = agentList().find(x => x.code === c && x.active !== false); if (a) return { k: 'agent', id: a.id, code: c, name: a.name };
  const id = REFS.get(c); if (id) { const r = getShop(id); if (r) return { k: 'shop', id, code: c, name: stats(r).shopName || r.name }; }
  return null;
}
function addDays(s, days, note) { const base = Math.max(Date.now(), new Date(s.plan.until).getTime()), d = new Date(base); d.setDate(d.getDate() + days); s.plan.until = d.toISOString(); if (s.plan.status !== 'essai') s.plan.status = 'actif';
  s.pays.unshift({ id: crypto.randomBytes(4).toString('hex'), date: nowIso(), amount: 0, months: 0, days, cycle: s.plan.cycle || 'mois', tier: TIERS.includes(s.plan.tier) ? s.plan.tier : 'controle', pack: '', promo: '', method: 'Parrainage', note }); }
// Premier vrai paiement d'une filleule : un mois offert pour elle et pour la boutique qui l'a parrainée
function refReward(id, s) {
  const rc = refCfg(); if (!rc.on || !s.by || s.by.k !== 'shop' || s.refDone) return;
  if (!s.pays.some(x => (+x.amount || 0) > 0 && x.method !== 'Parrainage')) return;
  const r = getShop(s.by.id); s.refDone = nowIso(); const nm = stats(s).shopName || s.name;
  addDays(s, rc.days, 'Bienvenue : parrainée par ' + (s.by.name || s.by.code));
  if (r) { addDays(r, rc.days, 'Merci : ' + nm + ' a rejoint BoutikTak'); r.refs = r.refs || []; const x = r.refs.find(z => z.id === id); if (x) x.paid = s.refDone; else r.refs.unshift({ id, name: nm, date: s.created, paid: s.refDone }); dirty.add(s.by.id); notifyShopSafe(s.by.id, r, 'Parrainage : 1 mois offert', `${nm} a payé son abonnement. Vous gagnez ${rc.days} jours offerts.`); }
  dirty.add(id); persist();
}
function notifyShopSafe(id, s, title, body) { try { notifyShop(id, s, { title, body, tag: 'ref-' + Date.now() }).catch(() => {}); } catch (e) {} }
// Commissions d'un agent : un pourcentage des paiements des boutiques apportées, pendant leurs N premiers mois
function agentReport(a) {
  const L = [], ms = Math.max(1, +a.months || 3), pct = Math.max(0, Math.min(100, +a.pct || 0));
  for (const id of allShopIds()) { const s = getShop(id); if (!s || !s.by || s.by.k !== 'agent' || s.by.id !== a.id) continue;
    const end = new Date(s.created); end.setMonth(end.getMonth() + ms); const E = end.toISOString();
    const paid = s.pays.filter(x => x.method !== 'Parrainage' && (+x.amount || 0) > 0).reduce((t, x) => t + (x.date <= E ? +x.amount : 0), 0), all = s.pays.filter(x => x.method !== 'Parrainage').reduce((t, x) => t + (+x.amount || 0), 0);
    const st = subState(s); L.push({ id, name: stats(s).shopName || s.name, created: s.created, status: st.status, paid, all, com: Math.round(paid * pct / 100), until: E }); }
  const earned = L.reduce((t, x) => t + x.com, 0), out = (CFG.agentPays || []).filter(x => x.agent === a.id).reduce((t, x) => t + (+x.amount || 0), 0);
  return Object.assign({}, a, { shops: L.length, payingShops: L.filter(x => x.all > 0).length, earned, out, due: earned - out, list: L.sort((x, y) => y.created.localeCompare(x.created)), pays: (CFG.agentPays || []).filter(x => x.agent === a.id) });
}
// Suppression définitive d'une boutique (compte) et de toutes ses données sur le serveur
const PAIRS = new Map();
const DEL_F = path.join(DATA, '_deletions.json');
let DELS = fs.existsSync(DEL_F) ? JSON.parse(fs.readFileSync(DEL_F, 'utf8')) : [];
const saveDels = () => fs.writeFileSync(DEL_F, JSON.stringify(DELS));
function deleteShop(id, why) {
  const s = getShop(id); if (!s) return false;
  shops.delete(id); dirty.delete(id); try { fs.unlinkSync(shopFile(id)); } catch (e) {}
  if (s.vslug && VIT[s.vslug] === id) { delete VIT[s.vslug]; saveVit(); }
  for (const k in DOMS) if (DOMS[k] === id) { delete DOMS[k]; saveDoms(); }
  try { fs.rmSync(path.join(DATA, 'photos', id.replace(/[^a-f0-9]/g, '')), { recursive: true, force: true }); } catch (e) {}
  DELS.unshift({ id: crypto.randomBytes(4).toString('hex'), date: nowIso(), shop: id, name: s.name || '', how: why, done: true }); DELS = DELS.slice(0, 500); saveDels();
  return true;
}
function allShopIds() { return fs.readdirSync(DATA).filter(f => /^[a-f0-9]{16}\.json$/.test(f)).map(f => f.slice(0, 16)); }
function persist() {
  for (const id of dirty) { const f = shopFile(id); fs.writeFileSync(f + '.tmp', JSON.stringify(shops.get(id))); fs.renameSync(f + '.tmp', f); }
  dirty.clear();
}
const CFG_F = path.join(DATA, '_config.json');
const CFG_DEF = { payTo: { wave: '', om: '', mtn: '', moov: '', bank: '' }, priceList: 25000, price: 20000, priceYear: 200000, currency: 'FCFA', playUrl: '', appStoreUrl: '', whatsapp: '', email: '', editor: '',
  promos: [{ code: 'BIENVENUE', off: 5000, per: 'mois', active: true, until: '', max: 0, uses: 0, note: 'Remise de lancement' }],
  hardware: [
    { id: 'h1', name: 'Imprimante d\'étiquettes Bluetooth 58 mm', price: 0, desc: 'Imprime les étiquettes QR et les reçus depuis le téléphone. Sans encre (thermique).', active: true },
    { id: 'h2', name: 'Rouleaux d\'étiquettes autocollantes 40 × 30 mm', price: 0, desc: 'Lot de rouleaux adhésifs pour coller les QR sur les articles.', active: true },
    { id: 'h3', name: 'Rouleaux de tickets 58 mm', price: 0, desc: 'Pour imprimer les reçus clients.', active: true }] };
let CFG = Object.assign({}, CFG_DEF, fs.existsSync(CFG_F) ? JSON.parse(fs.readFileSync(CFG_F, 'utf8')) : {});
if (!CFG.priceYear) CFG.priceYear = CFG.price * 10;
/* Formules : Solo (le patron seul), Contrôle (patron + vendeurs, le cœur de l'offre), Boutique supplémentaire (Multi-boutiques).
   Chaque formule se paie à la semaine, au mois ou à l'année. Les anciens réglages (price, priceList, priceYear) restent ceux de Contrôle. */
const TIERS = ['solo', 'controle', 'extra'];
const PLAN_DEF = {
  solo: { name: 'Solo', desc: 'Le patron qui vend seul : caisse, stock, étiquettes QR, Mobile Money, bilan WhatsApp, mode facile.', week: 3000, month: 10000, year: 100000, list: 10000, users: 0 },
  controle: { name: 'Contrôle', desc: 'Patron + vendeurs : contrôle des caisses, badge d\'entrée et de sortie, position, objectifs, suivi à distance, notifications.', week: 5500, month: 20000, year: 200000, list: 25000, users: -1 },
  extra: { name: 'Boutique supplémentaire', desc: 'Formule Multi-boutiques : chaque boutique en plus, avec toutes les fonctions de Contrôle.', week: 4000, month: 15000, year: 150000, list: 15000, users: -1 } };
if (!CFG.plans) CFG.plans = { controle: { month: CFG.price, list: CFG.priceList || CFG.price, year: CFG.priceYear } };
if (!CFG.packs) CFG.packs = [{ id: 'p1', name: 'Pack Démarrage', desc: 'Imprimante d\'étiquettes Bluetooth + rouleaux + 3 mois de formule Contrôle', price: 0, tier: 'controle', months: 3, active: false }];
/* Options : Vitrine Pro (articles illimités, photos embellies, sans mention BoutikTak, adresse nom.domaine) et domaine personnel. */
const ADDON_DEF = { vitpro: { name: 'Vitrine Pro', desc: 'Articles illimités, photos embellies, sans mention BoutikTak, adresse à votre nom (nom.boutiktak.com).', week: 1000, month: 3000, year: 30000 },
  domaine: { name: 'Domaine personnel', desc: 'La vitrine sur votre propre adresse (ex. maboutique.com). Nécessite Vitrine Pro.', setup: 15000, year: 15000 } };
function addons() { const o = {}; for (const k in ADDON_DEF) o[k] = Object.assign({}, ADDON_DEF[k], (CFG.addons || {})[k] || {}); return o; }
/* Contenu des formules : ce que comprend chaque formule (et l'option Vitrine Pro), réglable dans la console.
   [clé, libellé, groupe, {solo, controle, extra, vitpro}] — les clés qui sont aussi des fonctions de l'appli s'y cachent ou s'y verrouillent. */
const CONTENT_DEF = [
  ['vendeurs', 'Comptes vendeurs', 'Équipe', { solo: 0, controle: 1, extra: 1, vitpro: 0 }],
  ['shifts', 'Ouverture et fermeture de caisse', 'Équipe', { solo: 1, controle: 1, extra: 1, vitpro: 0 }],
  ['badge', 'Badge d\'entrée et de sortie', 'Équipe', { solo: 0, controle: 1, extra: 1, vitpro: 0 }],
  ['geo', 'Position des vendeurs', 'Équipe', { solo: 0, controle: 1, extra: 1, vitpro: 0 }],
  ['inventaire', 'Compte Inventaire (comptage à l\'aveugle)', 'Équipe', { solo: 0, controle: 1, extra: 1, vitpro: 0 }],
  ['objectifs', 'Objectifs et primes', 'Équipe', { solo: 0, controle: 1, extra: 1, vitpro: 0 }],
  ['blind', 'Comptage à l\'aveugle', 'Équipe', { solo: 0, controle: 1, extra: 1, vitpro: 0 }],
  ['credit', 'Vente à crédit', 'Vente', { solo: 1, controle: 1, extra: 1, vitpro: 0 }],
  ['livraison', 'Ventes à livrer', 'Vente', { solo: 1, controle: 1, extra: 1, vitpro: 0 }],
  ['waveQR', 'Paiement Wave par QR', 'Vente', { solo: 1, controle: 1, extra: 1, vitpro: 0 }],
  ['momoCheck', 'Vérification Mobile Money', 'Vente', { solo: 1, controle: 1, extra: 1, vitpro: 0 }],
  ['facile', 'Mode facile (images, voix)', 'Vente', { solo: 1, controle: 1, extra: 1, vitpro: 0 }],
  ['fournisseurs', 'Fournisseurs et dettes', 'Gestion', { solo: 1, controle: 1, extra: 1, vitpro: 0 }],
  ['assistant', 'Assistant', 'Gestion', { solo: 1, controle: 1, extra: 1, vitpro: 0 }],
  ['multi', 'Plusieurs boutiques sur un téléphone', 'Gestion', { solo: 0, controle: 0, extra: 1, vitpro: 0 }],
  ['vitrine', 'Vitrine en ligne', 'En ligne', { solo: 1, controle: 1, extra: 1, vitpro: 1 }],
  ['vitZones', 'Vitrine : frais de livraison par quartier', 'En ligne', { solo: 1, controle: 1, extra: 1, vitpro: 1 }],
  ['vitStats', 'Vitrine : compteur de visites', 'En ligne', { solo: 1, controle: 1, extra: 1, vitpro: 1 }],
  ['payLinks', 'Liens de paiement à distance (WhatsApp)', 'En ligne', { solo: 1, controle: 1, extra: 1, vitpro: 0 }],
  ['waveAuto', 'Paiement Wave automatique (clé du commerçant)', 'En ligne', { solo: 1, controle: 1, extra: 1, vitpro: 1 }],
  ['vitIllimite', 'Vitrine : articles illimités', 'En ligne', { solo: 0, controle: 0, extra: 0, vitpro: 1 }],
  ['vitStyle', 'Vitrine : couleur, logo et photo de couverture', 'En ligne', { solo: 0, controle: 0, extra: 0, vitpro: 1 }],
  ['vitPromo', 'Vitrine : promos (prix barré) et étiquette Nouveau', 'En ligne', { solo: 0, controle: 0, extra: 0, vitpro: 1 }],
  ['vitCols', 'Vitrine : collections', 'En ligne', { solo: 0, controle: 0, extra: 0, vitpro: 1 }],
  ['vitGal', 'Vitrine : plusieurs photos par article', 'En ligne', { solo: 0, controle: 0, extra: 0, vitpro: 1 }],
  ['vitOg', 'Vitrine : aperçu WhatsApp personnalisé', 'En ligne', { solo: 0, controle: 0, extra: 0, vitpro: 1 }],
  ['vitFilm', 'Vitrine : film d\'ouverture animé et vidéo pour les statuts', 'En ligne', { solo: 0, controle: 0, extra: 0, vitpro: 1 }],
  ['photoPro', 'Photos embellies', 'En ligne', { solo: 0, controle: 0, extra: 0, vitpro: 1 }],
  ['sansMention', 'Vitrine sans mention BoutikTak', 'En ligne', { solo: 0, controle: 0, extra: 0, vitpro: 1 }],
  ['adresse', 'Adresse à son nom (nom.domaine, domaine perso)', 'En ligne', { solo: 0, controle: 0, extra: 0, vitpro: 1 }]];
const COLS_T = ['solo', 'controle', 'extra', 'vitpro'];
function content() {
  const inc = {}, C = CFG.content || {};
  CONTENT_DEF.forEach(([k, , , d]) => { inc[k] = Object.assign({}, d, (C.inc || {})[k] || {}); });
  const lim = Object.assign({ solo: 0, controle: -1, extra: -1 }, C.sellers || {});
  return { def: CONTENT_DEF.map(([k, l, g]) => ({ k, l, g })), inc, sellers: lim, vitFree: C.vitFree >= 0 && C.vitFree !== null && C.vitFree !== undefined ? +C.vitFree : 20 };
}
// Droits d'une boutique : formule + Vitrine Pro + exceptions ; tout est ouvert pendant l'essai ou si l'abonnement est offert
function rights(s, open, tier) {
  const C = content(), ov = (s.plan && s.plan.ov) || {}, ent = [];
  for (const k in C.inc) { let on = open || !!C.inc[k][tier] || (!!s.plan.vitpro && !!C.inc[k].vitpro); if (ov[k] === 'on') on = true; if (ov[k] === 'off') on = false; if (on) ent.push(k); }
  const sel = !ent.includes('vendeurs') ? 0 : open || ov.vendeurs === 'on' ? -1 : +C.sellers[tier];
  return { ent, gated: Object.keys(C.inc), lim: { sellers: isNaN(sel) ? -1 : sel, vitItems: ent.includes('vitIllimite') ? -1 : C.vitFree } };
}
const can2 = (s, k) => subState(s).ent.includes(k);
const VIT_FREE_MAX = 20;
function plans() { const o = {}; TIERS.forEach(k => { o[k] = Object.assign({}, PLAN_DEF[k], (CFG.plans || {})[k] || {}); }); return o; }
const saveCfg = () => fs.writeFileSync(CFG_F, JSON.stringify(CFG));
setInterval(persist, 2000);
/* ---------- notifications sur le téléphone du patron ----------
   Web Push (version web installée, Android et iPhone) : clés VAPID créées au premier démarrage, chiffrement RFC 8291.
   Application des stores : Firebase Cloud Messaging si FCM_SERVICE_ACCOUNT est défini (JSON du compte de service). */
const b64u = b => Buffer.from(b).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const unb64u = s => Buffer.from(String(s).replace(/-/g, '+').replace(/_/g, '/'), 'base64');
const VAPID_F = path.join(DATA, '_vapid.json');
const VAPID = fs.existsSync(VAPID_F) ? JSON.parse(fs.readFileSync(VAPID_F, 'utf8')) : (() => { const e = crypto.createECDH('prime256v1'); e.generateKeys(); const v = { pub: b64u(e.getPublicKey()), priv: b64u(e.getPrivateKey()) }; fs.writeFileSync(VAPID_F, JSON.stringify(v)); return v; })();
const VAPID_KEY = (() => { const p = unb64u(VAPID.pub); return crypto.createPrivateKey({ format: 'jwk', key: { kty: 'EC', crv: 'P-256', d: VAPID.priv, x: b64u(p.subarray(1, 33)), y: b64u(p.subarray(33, 65)) } }); })();
function vapidAuth(endpoint) {
  const aud = new URL(endpoint).origin, h = b64u(JSON.stringify({ typ: 'JWT', alg: 'ES256' })), c = b64u(JSON.stringify({ aud, exp: Math.floor(Date.now() / 1000) + 12 * 3600, sub: 'mailto:' + (CFG.email || 'contact@boutik.app') }));
  const sig = crypto.sign('sha256', Buffer.from(h + '.' + c), { key: VAPID_KEY, dsaEncoding: 'ieee-p1363' });
  return `vapid t=${h}.${c}.${b64u(sig)}, k=${VAPID.pub}`;
}
function encryptPush(sub, payload, fixed) { // RFC 8291, aes128gcm
  const ua = unb64u(sub.keys.p256dh), auth = unb64u(sub.keys.auth);
  const as = crypto.createECDH('prime256v1'); if (fixed) as.setPrivateKey(fixed.priv); else as.generateKeys();
  const asPub = as.getPublicKey(), secret = as.computeSecret(ua), salt = fixed ? fixed.salt : crypto.randomBytes(16);
  const ikm = Buffer.from(crypto.hkdfSync('sha256', secret, auth, Buffer.concat([Buffer.from('WebPush: info\0'), ua, asPub]), 32));
  const cek = Buffer.from(crypto.hkdfSync('sha256', ikm, salt, Buffer.from('Content-Encoding: aes128gcm\0'), 16));
  const nonce = Buffer.from(crypto.hkdfSync('sha256', ikm, salt, Buffer.from('Content-Encoding: nonce\0'), 12));
  const ci = crypto.createCipheriv('aes-128-gcm', cek, nonce), ct = Buffer.concat([ci.update(Buffer.concat([Buffer.from(payload), Buffer.from([2])])), ci.final(), ci.getAuthTag()]);
  const head = Buffer.alloc(21); salt.copy(head, 0); head.writeUInt32BE(4096, 16); head[20] = asPub.length;
  return Buffer.concat([head, asPub, ct]);
}
let FCM = null; try { if (process.env.FCM_SERVICE_ACCOUNT) FCM = { sa: JSON.parse(process.env.FCM_SERVICE_ACCOUNT), tok: null, exp: 0 }; } catch (e) { console.error('FCM_SERVICE_ACCOUNT illisible'); }
async function fcmToken() {
  if (FCM.tok && Date.now() < FCM.exp) return FCM.tok;
  const t = Math.floor(Date.now() / 1000), h = b64u(JSON.stringify({ alg: 'RS256', typ: 'JWT' })), c = b64u(JSON.stringify({ iss: FCM.sa.client_email, scope: 'https://www.googleapis.com/auth/firebase.messaging', aud: 'https://oauth2.googleapis.com/token', iat: t, exp: t + 3600 }));
  const jwt = h + '.' + c + '.' + b64u(crypto.sign('sha256', Buffer.from(h + '.' + c), FCM.sa.private_key));
  const r = await fetch('https://oauth2.googleapis.com/token', { method: 'POST', headers: { 'content-type': 'application/x-www-form-urlencoded' }, body: 'grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Ajwt-bearer&assertion=' + jwt });
  const j = await r.json(); if (!j.access_token) throw new Error('FCM auth'); FCM.tok = j.access_token; FCM.exp = Date.now() + 50 * 6e4; return FCM.tok;
}
async function sendOne(sub, msg) { // renvoie false si l'abonnement est mort
  try {
    if (sub.kind === 'fcm') {
      if (!FCM) return true;
      const r = await fetch(`https://fcm.googleapis.com/v1/projects/${FCM.sa.project_id}/messages:send`, { method: 'POST', headers: { 'content-type': 'application/json', authorization: 'Bearer ' + await fcmToken() },
        body: JSON.stringify({ message: { token: sub.token, notification: { title: msg.title, body: msg.body }, data: { url: msg.url || '/app/#alertes', tag: msg.tag || '', badge: String(msg.badge || '') }, android: { priority: 'high', notification: { tag: msg.tag || undefined, notification_count: msg.badge || undefined, sound: 'default', ...(/^vo-/.test(msg.tag || '') ? { default_vibrate_timings: true, notification_priority: 'PRIORITY_MAX' } : {}) } }, apns: { headers: { 'apns-priority': '10' }, payload: { aps: { sound: 'default', ...(/^vo-/.test(msg.tag || '') ? { 'interruption-level': 'time-sensitive' } : {}), ...(msg.badge ? { badge: msg.badge } : {}) } } } } }) });
      return !(r.status === 404 || r.status === 400 && /UNREGISTERED|INVALID_ARGUMENT/.test(await r.text()));
    }
    const r = await fetch(sub.endpoint, { method: 'POST', headers: { Authorization: vapidAuth(sub.endpoint), TTL: '86400', Urgency: 'high', 'Content-Encoding': 'aes128gcm', 'Content-Type': 'application/octet-stream' }, body: encryptPush(sub, JSON.stringify(msg)) });
    return !(r.status === 404 || r.status === 410);
  } catch (e) { return true; }
}
/* Qui reçoit quoi : les alertes du patron vont seulement sur les téléphones du patron ;
   les commandes de la vitrine (aud 'vit') vont aussi aux vendeuses à qui le patron les a attribuées. */
function vitTeam(s) {
  const E = s.recs.employees || {}, open = new Set(Object.values(s.recs.shifts || {}).map(x => x.r).filter(r => r && r.status === 'ouvert').map(r => r.user));
  return new Set(Object.keys(E).filter(k => { const e = E[k].r || {}; return e.vit && e.active !== false && (!e.vitShift || open.has(k)); }));
}
function pushTargets(s, aud) {
  const team = aud === 'vit' ? vitTeam(s) : null;
  return (s.push || []).filter(x => !x.user || x.user === 'owner' || (team && team.has(x.user)));
}
async function notifyShop(id, s, msg, exceptDevice) {
  const subs = pushTargets(s, msg.aud).filter(x => x.device !== exceptDevice || !exceptDevice); if (!subs.length) return 0;
  (s.notifs = s.notifs || []).unshift({ date: nowIso(), title: msg.title, body: msg.body }); s.notifs = s.notifs.slice(0, 50); dirty.add(id);
  const dead = []; await Promise.all(subs.map(async x => { x.unread = Math.min(99, (x.unread || 0) + 1); if (!(await sendOne(x, Object.assign({}, msg, { badge: x.unread })))) dead.push(x.id); }));
  if (dead.length) { s.push = s.push.filter(x => !dead.includes(x.id)); dirty.add(id); }
  return subs.length - dead.length;
}
/* Règles d'alerte : réglées par le patron dans l'appli (settings.alerts), lues ici dans la copie synchronisée */
const ALERT_DEF = { livraison: true, stockBas: true, surstock: true, perte: true, remise: true, remiseSeuil: 2000, ecart: true, ecartSeuil: 500, annulation: true, retour: true, horaires: false, de: '07:00', a: '21:00', fermeture: false, heureFermeture: '21:30', matin: true, soir: true, heureSoir: '20:30', badge: false, heureOuverture: '08:00', heureFin: '20:00', retardMin: 15, fermes: [0], badgeInfo: true };
function shopPrefs(s) { const st = s.recs.settings && s.recs.settings.main && s.recs.settings.main.r || {}; return { cfg: Object.assign({}, ALERT_DEF, st.alerts || {}), st }; }
const CUR_DEC = { EUR: 2, GHS: 2, MAD: 2 }, CUR_OLD = { FCFA: 'XOF', CFA: 'XOF', '€': 'EUR', EURO: 'EUR', FC: 'CDF' };
const curOf = st => { const c = String((st && (st.curCode || st.currency)) || 'XOF').trim().toUpperCase(), k = CUR_OLD[c] || c; return { code: k, dec: CUR_DEC[k] || 0 }; };
const rmD = (n, dec) => { const f = 10 ** (dec || 0); return Math.round((+n || 0) * f) / f; };
const fmtM = (n, cur, dec) => { if (dec === undefined) dec = ['€', 'DH', 'GH₵'].includes(cur) ? 2 : 0; const x = rmD(n, dec); return x.toLocaleString('fr-FR', dec && x % 1 ? { minimumFractionDigits: dec, maximumFractionDigits: dec } : { maximumFractionDigits: 0 }).replace(/[\u202f\u00a0]/g, ' ') + ' ' + (cur || 'FCFA'); };
function localHM(st, d = new Date()) { const m = (d.getUTCHours() * 60 + d.getUTCMinutes() + (+st.tz || 0) + 1440) % 1440; return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0'); }
function localDay(st, d = new Date()) { return new Date(d.getTime() + (+st.tz || 0) * 6e4).toISOString().slice(0, 10); }
// Badge d'arrivée : heures en minutes, jour de la semaine local (0 = dimanche)
const hmMin = hm => { const [h, m] = String(hm || '00:00').split(':').map(Number); return (h || 0) * 60 + (m || 0); };
const minHm = n => String(Math.floor(((n % 1440) + 1440) % 1440 / 60)).padStart(2, '0') + ':' + String(((n % 60) + 60) % 60).padStart(2, '0');
const localWeekday = (st, d = new Date()) => new Date(localDay(st, d) + 'T12:00:00Z').getUTCDay();
function eventsFor(s, c, r, ex) {
  const { cfg, st } = shopPrefs(s), cur = st.currency, out = [], who = u => u === 'owner' ? (st.ownerName || 'Le patron') : ((s.recs.employees || {})[u] || { r: {} }).r.name || 'Un vendeur';
  if (c === 'counts' && r.by === 'inv' && r.status === 'attente' && !(ex && ex.r.status === 'attente')) out.push({ title: `Inventaire terminé par ${who(r.user)}`, body: `${(r.lines || []).length} produit(s) compté(s)${r.scope ? ' · ' + r.scope : ''}. Ouvrez BoutikTak pour voir les écarts et valider.`, tag: 'stock-inv-' + r.id, url: '/app/#inventaires' });
  if (c === 'shifts' && !ex && r.status === 'ouvert' && cfg.badge && cfg.badgeInfo && can2(s, 'badge') && r.user !== 'owner') { const hm = localHM(st, new Date(r.start)); out.push({ title: `${who(r.user)} a badgé à ${hm}`, body: r.late ? `En retard de ${r.late} min (ouverture prévue à ${cfg.heureOuverture}).` : `À l'heure. Caisse ouverte avec ${fmtM(r.fund, cur)}.`, tag: 'badge-' + r.id, url: '/app/#presences' }); }
  if (c === 'shifts' && r.status === 'fermé' && !(ex && ex.r.status === 'fermé') && cfg.badge && cfg.badgeInfo && can2(s, 'badge') && r.user !== 'owner' && r.end) { const hm = localHM(st, new Date(r.end)); out.push({ title: `${who(r.user)} a badgé sa sortie à ${hm}`, body: (r.early ? `Partie ${r.early} min avant l'heure (fin prévue à ${cfg.heureFin}). ` : '') + `Caisse : ${r.diff < 0 ? 'manque ' + fmtM(-r.diff, cur) : r.diff > 0 ? 'surplus ' + fmtM(r.diff, cur) : 'juste'}.`, tag: 'sortie-' + r.id, url: '/app/#presences' }); }
  if (c === 'shifts' && r.status === 'fermé' && !(ex && ex.r.status === 'fermé') && cfg.ecart && r.diff < 0 && -r.diff >= (+cfg.ecartSeuil || 0)) out.push({ title: `Caisse de ${who(r.user)} : manque ${fmtM(-r.diff, cur)}`, body: `Attendu ${fmtM(r.expected, cur)}, compté ${fmtM(r.counted, cur)}.`, tag: 'caisse-' + r.id });
  if (c === 'sales' && !ex && !r.cancelled) {
    const lose = (r.items || []).filter(i => i.qty > 0 && i.cost > 0 && i.price < i.cost);
    if (cfg.perte && lose.length) out.push({ title: `Vente à perte n°${r.no} (${who(r.user)})`, body: lose.map(i => `${i.name} vendu ${fmtM(i.price, cur)}, acheté ${fmtM(i.cost, cur)}`).join(' · ').slice(0, 180), tag: 'perte-' + r.id });
    const dm = r.disc0 != null ? r.disc0 : r.discount; if (cfg.remise && dm && dm >= (+cfg.remiseSeuil || 0)) out.push({ title: `Remise de ${fmtM(dm, cur)}`, body: `Vente n°${r.no} par ${who(r.user)} : ${fmtM(r.total, cur)}.`, tag: 'remise-' + r.id });
    if (cfg.retour && r.retOf) out.push({ title: `Retour / échange sur la vente n°${r.retOf}`, body: `${who(r.user)} · ${r.total < 0 ? 'remboursé ' + fmtM(-r.total, cur) : 'différence payée ' + fmtM(r.total, cur)}`, tag: 'retour-' + r.id });
    const mo = r.pay === 'momo' ? [{ op: r.op, amount: r.total }] : r.pay === 'mixte' ? (r.parts || []).filter(x => x.pay === 'momo') : [];
    if (cfg.momo !== false && mo.length && r.user !== 'owner' && can2(s, 'momoCheck') && !r.momoOk) out.push({ title: `${mo.map(x => x.op || 'Mobile Money').join(' + ')} à vérifier : ${fmtM(mo.reduce((a, x) => a + (+x.amount || 0), 0), cur)}`, body: `Vente n°${r.no} par ${who(r.user)} · ${r.ref ? 'réf. ' + String(r.ref).slice(0, 30) : 'sans référence'}. Comparez avec votre SMS.`, tag: 'momo-' + r.id, url: '/app/#momo' });
    if (cfg.horaires && r.date) { const hm = localHM(st, new Date(r.date)); if (hm < cfg.de || hm > cfg.a) out.push({ title: `Vente hors horaires à ${hm}`, body: `Vente n°${r.no} par ${who(r.user)} : ${fmtM(r.total, cur)}.`, tag: 'horaire-' + r.id }); }
  }
  if (c === 'sales' && cfg.livraison && r.liv && r.liv.st === 'echec' && !(ex && ex.r.liv && ex.r.liv.st === 'echec')) { const h = (r.liv.hist || []).slice(-1)[0] || {}; if (h.user !== 'owner') out.push({ title: `Colis revenu (commande n°${r.no})`, body: `${who(h.user)} · ${r.liv.client || ''} · ${String(r.cancelReason || '').slice(0, 120)}`, tag: 'liv-' + r.id }); }
  if (c === 'sales' && cfg.annulation && r.cancelReq && !(ex && ex.r.cancelReq)) out.push({ title: `Demande d'annulation (vente n°${r.no})`, body: `${who(r.cancelReq.by)} : ${String(r.cancelReq.reason || '').slice(0, 120)} · ${fmtM(r.total, cur)}`, tag: 'annul-' + r.id });
  if (c === 'reqs' && r.type === 'badge' && r.st === 'wait' && !ex) out.push({ title: `${who(r.user)} demande à badger hors de la boutique`, body: `${String(r.why || '').slice(0, 120)} · ouvrez BoutikTak pour accepter ou refuser`, tag: 'req-' + r.id });
  if (c === 'products' && ex && r.active !== false) {
    const a = +ex.r.stock, b = +r.stock;
    if (cfg.stockBas && b <= 0 && a > 0) out.push({ title: `Rupture : ${r.name}`, body: 'Plus aucun article en stock.', tag: 'stock-' + r.id });
    else if (cfg.stockBas && r.min > 0 && a > r.min && b <= r.min) out.push({ title: `Stock bas : ${r.name}`, body: `Il en reste ${b}.`, tag: 'stock-' + r.id });
    if (cfg.surstock && r.max > 0 && a <= r.max && b > r.max) out.push({ title: `Surstock : ${r.name}`, body: `${b} en stock pour un maximum de ${r.max}.`, tag: 'sur-' + r.id });
  }
  return out;
}
// Vérifications programmées : caisse pas fermée à l'heure, et résumé du matin (ruptures, péremptions)
// Crédits clients en retard (même règle que l'appli : les paiements règlent les échéances les plus anciennes)
function creditLate(s, day) {
  const sales = Object.values(s.recs.sales || {}).map(x => x.r).filter(x => x.pay === 'credit' && !x.cancelled), pays = Object.values(s.recs.payments || {}).map(x => x.r);
  const add30 = d => { const x = new Date(String(d).slice(0, 10) + 'T12:00:00Z'); x.setUTCDate(x.getUTCDate() + 30); return x.toISOString().slice(0, 10); };
  const by = {}; sales.forEach(x => (by[x.client] = by[x.client] || []).push(...((x.plan && x.plan.length) ? x.plan : [{ d: add30(x.date), a: x.total - (x.acompte || 0) }])));
  let n = 0, amt = 0;
  for (const c in by) { let pool = pays.filter(p => p.client === c && !p.acompte).reduce((a, p) => a + (+p.amount || 0), 0), late = 0; by[c].sort((a, b) => a.d < b.d ? -1 : 1).forEach(e => { const paid = Math.min(pool, e.a); pool -= paid; if (paid < e.a && e.d < day) late += e.a - paid; }); if (late > 0) { n++; amt += late; } }
  return { n, amt };
}
function eveningRecap(s, st, day) {
  const { code } = curOf(st), cur = st.currency || 'FCFA', dec = (CUR_DEC[code] || 0);
  const all = Object.values(s.recs.sales || {}).map(x => x.r).filter(x => x.date && localDay(st, new Date(x.date)) === day), ss = all.filter(x => !x.cancelled);
  const ca = ss.reduce((a, x) => a + (+x.total || 0), 0), cost = ss.reduce((a, x) => a + (x.items || []).reduce((b, i) => b + (+i.qty || 0) * (+i.cost || 0), 0), 0);
  const dep = Object.values(s.recs.expenses || {}).map(x => x.r).filter(x => !x.deleted && x.date && localDay(st, new Date(x.date)) === day).reduce((a, x) => a + (+x.amount || 0), 0);
  const top = {}; ss.forEach(x => (x.items || []).forEach(i => { top[i.name] = (top[i.name] || 0) + (+i.qty || 0); })); const best = Object.entries(top).sort((a, b) => b[1] - a[1])[0];
  const gaps = Object.values(s.recs.shifts || {}).map(x => x.r).filter(x => x.end && localDay(st, new Date(x.end)) === day && x.diff < 0);
  const low = Object.values(s.recs.products || {}).map(x => x.r).filter(p => p.active !== false && p.min > 0 && p.stock <= p.min).length;
  const parts = [`${ss.length} vente${ss.length > 1 ? 's' : ''}`, cost ? `bénéfice ${fmtM(ca - cost - dep, cur, dec)}` : '', best ? `top : ${best[0]} (${best[1]})` : '', gaps.length ? `manque en caisse : ${fmtM(-gaps.reduce((a, x) => a + x.diff, 0), cur, dec)}` : '', all.filter(x => x.cancelled && !x.corrBy).length ? `${all.filter(x => x.cancelled && !x.corrBy).length} annulée(s)` : '', low ? `${low} à racheter` : ''].filter(Boolean);
  return { ca: fmtM(ca, cur, dec), n: ss.length, body: (ss.length ? parts.join(' · ') : 'Aucune vente aujourd\u2019hui.') + ' Touchez pour l\u2019envoyer sur WhatsApp.' };
}
function monthRecap(s, st, ym) {
  const { code } = curOf(st), cur = st.currency || 'FCFA', dec = (CUR_DEC[code] || 0), inM = d => d && localDay(st, new Date(d)).slice(0, 7) === ym;
  const ss = Object.values(s.recs.sales || {}).map(x => x.r).filter(x => !x.cancelled && inM(x.date)), ca = ss.reduce((a, x) => a + (+x.total || 0), 0);
  const cost = ss.reduce((a, x) => a + (x.items || []).reduce((b, i) => b + (+i.qty || 0) * (+i.cost || 0), 0), 0), dep = Object.values(s.recs.expenses || {}).map(x => x.r).filter(x => !x.deleted && inM(x.date)).reduce((a, x) => a + (+x.amount || 0), 0);
  return { ca, n: ss.length, net: ca - cost - dep, txt: fmtM(ca, cur, dec), netTxt: fmtM(ca - cost - dep, cur, dec) };
}
const MOIS_FR = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
async function timedChecks() {
  for (const id of allShopIds()) {
    const s = getShop(id); if (!s || !(s.push || []).length || subState(s).blocked) continue;
    const { cfg, st } = shopPrefs(s), hm = localHM(st), day = localDay(st), ps = s.pushState || (s.pushState = {});
    if (cfg.fermeture && hm >= cfg.heureFermeture && ps.ferm !== day) {
      const open = Object.values(s.recs.shifts || {}).map(x => x.r).filter(x => x.status === 'ouvert');
      if (open.length) { ps.ferm = day; dirty.add(id); const names = open.map(x => x.user === 'owner' ? (st.ownerName || 'patron') : ((s.recs.employees || {})[x.user] || { r: {} }).r.name || 'vendeur');
        await notifyShop(id, s, { title: `Caisse pas fermée à ${cfg.heureFermeture}`, body: `Encore ouverte : ${names.join(', ')}.`, tag: 'ferm-' + day }); }
    }
    if (cfg.badge && can2(s, 'badge') && (st.features || {}).shifts !== false && !(cfg.fermes || []).includes(localWeekday(st))) {
      const now = hmMin(hm), t0 = hmMin(cfg.heureOuverture), lim = t0 + (+cfg.retardMin || 0);
      const badged = Object.values(s.recs.shifts || {}).map(x => x.r).some(x => x.status === 'ouvert' || (x.start && localDay(st, new Date(x.start)) === day));
      if (!badged && now >= t0 && now < t0 + 120 && ps.rappel !== day) { ps.rappel = day; dirty.add(id);
        await notifyShop(id, s, { title: `Il est ${cfg.heureOuverture} : badgez votre arrivée`, body: `Ouvrez la caisse de ${st.shopName || 'la boutique'} pour commencer la journée.`, tag: 'rappel-' + day, url: '/app/' }); }
      if (!badged && now >= lim && now < lim + 240 && ps.retard !== day) { ps.retard = day; dirty.add(id);
        await notifyShop(id, s, { title: `${minHm(lim)} : personne n'a badgé`, body: `La caisse de ${st.shopName || 'la boutique'} n'est pas encore ouverte (ouverture prévue à ${cfg.heureOuverture}).`, tag: 'retard-' + day, url: '/app/#presences' }); }
    }
    if (cfg.matin && hm >= '08:00' && hm < '12:00' && ps.matin !== day) {
      ps.matin = day; dirty.add(id);
      const prods = Object.values(s.recs.products || {}).map(x => x.r).filter(p => p.active !== false);
      const out = prods.filter(p => p.stock <= 0).length, low = prods.filter(p => p.stock > 0 && p.min > 0 && p.stock <= p.min).length;
      const t0 = new Date(day + 'T00:00:00Z').getTime(), exp = (st.features || {}).peremption ? prods.filter(p => p.exp && p.stock > 0 && (new Date(p.exp + 'T00:00:00Z').getTime() - t0) / 864e5 <= 30).length : 0;
      const cred = (cfg.credits !== false && (st.features || {}).credit !== false) ? creditLate(s, day) : { n: 0, amt: 0 };
      const parts = [out && `${out} en rupture`, low && `${low} en stock bas`, exp && `${exp} à vendre vite (péremption)`, cred.n && `${cred.n} client(s) en retard de paiement (${cred.amt.toLocaleString('fr-FR')})`].filter(Boolean);
      if (parts.length) await notifyShop(id, s, { title: `Bonjour ${st.ownerName || ''} : point du matin`.replace(' :', ' :').trim(), body: parts.join(' · ') + '.', tag: 'matin-' + day });
    }
    // Bilan du mois : le 1er à 9 h, le mois qui vient de finir ; la notification ouvre le bilan complet dans l'appli
    const ym = day.slice(0, 7), prevYm = (() => { const d = new Date(day.slice(0, 7) + '-01T12:00:00Z'); d.setUTCMonth(d.getUTCMonth() - 1); return d.toISOString().slice(0, 7); })();
    if (cfg.mois !== false && day.slice(8) === '01' && hm >= '09:00' && hm < '20:00' && ps.mois !== ym) {
      ps.mois = ym; dirty.add(id); const r = monthRecap(s, st, prevYm);
      if (r.n) await notifyShop(id, s, { title: `Votre bilan de ${MOIS_FR[+prevYm.slice(5) - 1]} : ${r.txt}`, body: `${r.n} ventes · bénéfice ${r.netTxt}. Touchez pour voir le détail et l'envoyer sur WhatsApp.`, tag: 'mois-' + prevYm, url: '/app/#mois' });
    }
    // Bilan du soir : à l'heure choisie, le résumé de la journée ; la notification ouvre le bilan prêt à envoyer sur WhatsApp
    if (cfg.soir && hm >= (cfg.heureSoir || '20:30') && hm < '23:59' && ps.soir !== day) {
      ps.soir = day; dirty.add(id); const r = eveningRecap(s, st, day);
      await notifyShop(id, s, { title: `Bilan du jour : ${r.ca}`, body: r.body, tag: 'soir-' + day, url: '/app/#bilan' });
    }
  }
}
setInterval(() => timedChecks().catch(e => console.error('alertes', e.message)), +process.env.ALERT_CHECK_MS || 5 * 6e4);
/* Commandes de la vitrine restées sans réponse : rappel à l'équipe, puis alerte au patron */
const VPEND = new Set();
function vitEscalate() {
  for (const id of [...VPEND]) {
    const s = getShop(id); if (!s) { VPEND.delete(id); continue; }
    const L = (s.vorders || []).filter(o => o.st === 'new'); if (!L.length) { VPEND.delete(id); continue; }
    const { st } = shopPrefs(s), vc = st.vitrine || {}, lim = Math.max(1, Math.min(60, +vc.escMin || 5));
    for (const o of L) {
      const age = (Date.now() - Date.parse(o.date)) / 6e4;
      if (!o.claim && age >= 2 && !o.rem) { o.rem = 1; dirty.add(id); notifyShop(id, s, { aud: 'vit', url: '/app/#commandes', tag: 'vo-' + o.id, title: `Commande ${o.no} en attente`, body: `${o.name || 'Un client'} attend depuis 2 min. Touchez pour la prendre.` }).catch(() => {}); }
      if (!o.claim && age >= lim && !o.esc) { o.esc = 1; dirty.add(id); notifyShop(id, s, { url: '/app/#commandes', tag: 'vo-' + o.id, title: `Commande ${o.no} sans réponse depuis ${lim} min`, body: `Personne ne l'a prise en charge. ${o.name || 'Le client'} attend.` }).catch(() => {}); }
    }
  }
}
setInterval(vitEscalate, 30e3);
setTimeout(() => { try { for (const id of allShopIds()) { const s = getShop(id); if (s && (s.vorders || []).some(o => o.st === 'new')) VPEND.add(id); } } catch (e) {} }, 5000);

['SIGTERM', 'SIGINT'].forEach(sig => process.on(sig, () => { persist(); try { saveCat(); } catch (e) {} process.exit(0); }));

/* ---------- abonnement ---------- */
function subState(s) {
  const until = new Date(s.plan.until).getTime(), left = Math.ceil((until - Date.now()) / DAY);
  const free = !!s.plan.free || !billingOn();
  const blocked = !!s.plan.suspended || (!free && Date.now() > until + graceDays() * DAY);
  const status = s.plan.suspended ? 'suspendu' : free ? 'offert' : left < 0 ? (blocked ? 'expiré' : 'délai de grâce') : s.plan.status;
  const tier = TIERS.includes(s.plan.tier) ? s.plan.tier : 'controle';
  const rc = refCfg(); const refInfo = { code: s.ref, on: rc.on, days: rc.days, n: (s.refs || []).length, won: (s.refs || []).filter(x => x.paid).length, by: s.by ? { name: s.by.name, k: s.by.k, done: !!s.refDone } : null };
  return { ref: refInfo, until: s.plan.until, daysLeft: free ? 9999 : left, blocked, status, free, support: SUPPORT, tarif: free ? null : tariff(s), tier, tierEff: free || s.plan.status === 'essai' ? 'controle' : tier, vitpro: !!s.plan.vitpro, vitproEff: !blocked && (free || s.plan.status === 'essai' || !!s.plan.vitpro), domain: s.plan.domain || '', ...rights(s, free || s.plan.status === 'essai', tier) };
}
/* ---------- tarifs et codes promo ---------- */
function promoValid(code) {
  const c = String(code || '').trim().toUpperCase(); if (!c) return null;
  const x = (CFG.promos || []).find(p => p.code === c);
  if (!x || !x.active || (x.until && Date.now() > new Date(x.until).getTime() + DAY) || (x.max > 0 && x.uses >= x.max)) return null;
  return x;
}
// Prix d'une période pour une boutique : mensuel ou annuel, remise du code promo comprise.
function tariff(s) {
  const P = plans(), tier = TIERS.includes(s.plan.tier) ? s.plan.tier : 'controle', pl = P[tier];
  const cycle = ['semaine', 'an'].includes(s.plan.cycle) ? s.plan.cycle : 'mois', months = cycle === 'an' ? 12 : cycle === 'semaine' ? 0.25 : 1;
  const base = cycle === 'an' ? pl.year : cycle === 'semaine' ? pl.week : pl.month, list = cycle === 'semaine' ? base : Math.max(base, (pl.list || pl.month) * months);
  const p = promoValid(s.plan.promo), off = p ? Math.round(p.per === 'once' ? p.off : p.off * months) : 0;
  const A = addons().vitpro, vp = s.plan.vitpro ? (cycle === 'an' ? A.year : cycle === 'semaine' ? A.week : A.month) : 0;
  return { tier, tierName: pl.name, cycle, months, list: list + vp, base: base + vp, vitpro: vp, promo: p ? p.code : '', off: Math.min(off, base), due: Math.max(0, base + vp - off), currency: CFG.currency };
}
// Monnaies affichées sur le site : valeur de 1 000 FCFA dans chaque monnaie (réglable dans la console)
const SITECUR_DEF = { XOF: 1000, XAF: 1000, EUR: 1.52449, GNF: 14500, CDF: 4600, RWF: 2300, BIF: 4700, DJF: 300, KMF: 750 };
const siteCur = () => { const c = CFG.siteCur || {}, on = Array.isArray(c.on) ? c.on.filter(k => SITECUR_DEF[k]) : Object.keys(SITECUR_DEF), r = {}; Object.keys(SITECUR_DEF).forEach(k => r[k] = +(c.rates || {})[k] > 0 ? +(c.rates || {})[k] : SITECUR_DEF[k]); r.XOF = 1000; return { on: on.includes('XOF') ? on : ['XOF', ...on], rates: r }; };
const stylesCfg = () => { const s = CFG.styles || {}, c = s.classique !== false, p = s.prestige !== false || !c; return { classique: c, prestige: p, def: s.def === 'prestige' && p ? 'prestige' : c ? 'classique' : 'prestige' }; };
const publicCfg = () => ({ invVerif: invReq(), styles: stylesCfg(), siteCur: siteCur(), plans: plans(), addons: addons(), content: content(), vitFree: content().vitFree, vitDomain: CFG.vitDomain || '', packs: (CFG.packs || []).filter(x => x.active && x.price > 0).map(({ id, name, desc, price, tier, months }) => ({ id, name, desc, price, tier, months })), payTo: CFG.payTo || {}, langs: CFG.langs || {}, vapid: VAPID.pub, fcm: !!FCM, priceList: CFG.priceList, price: CFG.price, priceYear: CFG.priceYear, currency: CFG.currency, trialDays: trialDays(), playUrl: CFG.playUrl, appStoreUrl: CFG.appStoreUrl, whatsapp: CFG.whatsapp, supportWa: CFG.supportWa || '', email: CFG.email, editor: CFG.editor, support: SUPPORT, ai: !!AI_KEY,
  promo: (CFG.promos || []).some(p => promoValid(p.code)), waveSub: waveSubOn(), hardware: (CFG.hardware || []).filter(h => h.active).map(({ id, name, price, desc, img }) => ({ id, name, price, desc, img })) });




/* ================= RELEVÉ PILOTE =================
   Compteurs anonymes envoyés par chaque téléphone (durée des ventes, écrans ouverts, jours où le patron regarde, erreurs).
   Les 8 indicateurs du pilote sont calculés ici pour la console. */
function pilotStore(s, dev, P) {
  const D = {}, src = P.d && typeof P.d === 'object' ? P.d : {};
  Object.keys(src).filter(k => /^\d{4}-\d\d-\d\d$/.test(k)).sort().slice(-35).forEach(k => { const x = src[k] || {};
    D[k] = { ms: (Array.isArray(x.ms) ? x.ms : []).slice(0, 400).filter(a => Array.isArray(a) && a[0] > 0 && a[0] < 600).map(a => [+a[0], Math.min(99, +a[1] || 1)]),
      v: Object.fromEntries(Object.entries(x.v || {}).slice(0, 80).filter(([k2, n]) => /^[\w-]{1,24}$/.test(k2) && n > 0).map(([k2, n]) => [k2, Math.min(9999, +n)])),
      own: x.own ? 1 : 0, err: (Array.isArray(x.err) ? x.err : []).slice(0, 20).map(e => (Array.isArray(e) ? e : []).slice(0, 4).map(t => String(t).slice(0, 160))) }; });
  s.pilot = s.pilot || {}; s.pilot[dev] = { at: nowIso(), d: D, menu: (Array.isArray(P.menu) ? P.menu : []).slice(0, 60).map(x => String(x).slice(0, 24)), build: String(P.build || '').slice(0, 90) };
  const ks = Object.keys(s.pilot); if (ks.length > 30) ks.sort((a, b) => (s.pilot[a].at < s.pilot[b].at ? -1 : 1)).slice(0, ks.length - 30).forEach(k => delete s.pilot[k]);
}
const median = a => { if (!a.length) return null; const b = a.slice().sort((x, y) => x - y), m = b.length >> 1; return b.length % 2 ? b[m] : (b[m - 1] + b[m]) / 2; };
function pilotReport(id, s) {
  const st = (s.recs.settings && s.recs.settings.main && s.recs.settings.main.r) || {}, today = localDay(st), days = [];
  for (let i = 27; i >= 0; i--) days.push(localDay(st, new Date(Date.now() - i * DAY)));
  const D28 = new Set(days), D7 = new Set(days.slice(-7)), sales = Object.values(s.recs.sales || {}).map(x => x.r).filter(r => r && r.date && D28.has(localDay(st, new Date(r.date))));
  const ok = sales.filter(r => !r.cancelled), bad = sales.filter(r => r.cancelled).length; // une correction = 1 vente annulée, remplacée
  const sold = new Set(ok.map(r => localDay(st, new Date(r.date)))), first = sales.length ? sales.reduce((a, r) => r.date < a ? r.date : a, sales[0].date) : null;
  const span = first ? days.filter(d => d >= localDay(st, new Date(first))) : [];
  const closed = new Set((st.alerts && st.alerts.fermes) || [0]), open = span.filter(d => !closed.has(new Date(d + 'T12:00:00Z').getUTCDay()));
  const ms = [], ms3 = [], views = {}, own = new Set(), errs = [], menu = new Set(); let build = '';
  Object.values(s.pilot || {}).forEach(dv => { (dv.menu || []).forEach(m => menu.add(m)); if (dv.build) build = dv.build;
    Object.entries(dv.d || {}).forEach(([d, x]) => { if (!D28.has(d)) return; x.ms.forEach(([sec, n]) => { ms.push(sec); if (n <= 3) ms3.push(sec); }); Object.entries(x.v).forEach(([k, n]) => views[k] = (views[k] || 0) + n); if (x.own) own.add(d); x.err.forEach(e => errs.push([d, ...e])); }); });
  const never = [...menu].filter(m => !views[m]);
  return { id, name: st.shopName || id, build, sales: ok.length, perDay: sold.size ? Math.round(ok.length / sold.size) : 0,
    saleSec: median(ms), sale3Sec: median(ms3), nTimed: ms.length, badPct: ok.length ? Math.round(bad / ok.length * 1000) / 10 : null,
    usedPct: open.length ? Math.round(open.filter(d => sold.has(d)).length / open.length * 100) : null, ownerDays7: [...own].filter(d => D7.has(d)).length,
    never, errors: errs.length, lastErrors: errs.sort((a, b) => (a[0] + a[1] < b[0] + b[1] ? 1 : -1)).slice(0, 8), top: Object.entries(views).sort((a, b) => b[1] - a[1]).slice(0, 8) };
}

/* ================= SAUVEGARDES DE NUIT ================= */
// Chaque nuit, tout le dossier de données (boutiques, vitrines, console, photos) est compressé dans _sauvegardes/ ; on garde les 14 dernières.
// La console permet de télécharger la dernière pour la garder ailleurs (ordinateur, Google Drive…).
const BK_DIR = path.join(DATA, '_sauvegardes');
function backupNow() {
  try { fs.mkdirSync(BK_DIR, { recursive: true }); persist(); } catch (e) {}
  const files = {}, walk = (dir, rel) => { for (const n of fs.readdirSync(dir)) { if (n === '_sauvegardes' || n === '_invdocs' || n.startsWith('.')) continue; /* pièces d'identité : jamais dans les sauvegardes */ const f = path.join(dir, n), r = rel ? rel + '/' + n : n, st = fs.statSync(f); if (st.isDirectory()) walk(f, r); else if (st.size < 50e6) files[r] = fs.readFileSync(f).toString('base64'); } };
  walk(DATA, '');
  const name = 'boutiktak-' + new Date().toISOString().slice(0, 16).replace(/[:T]/g, '-') + '.json.gz', out = path.join(BK_DIR, name);
  fs.writeFileSync(out + '.tmp', zlib.gzipSync(JSON.stringify({ v: 1, at: nowIso(), files }))); fs.renameSync(out + '.tmp', out);
  const L = fs.readdirSync(BK_DIR).filter(x => x.endsWith('.json.gz')).sort(); L.slice(0, Math.max(0, L.length - 14)).forEach(x => { try { fs.unlinkSync(path.join(BK_DIR, x)); } catch (e) {} });
  return { name, size: fs.statSync(out).size, files: Object.keys(files).length };
}
const backupList = () => { try { return fs.readdirSync(BK_DIR).filter(x => x.endsWith('.json.gz')).sort().reverse().map(n => ({ name: n, size: fs.statSync(path.join(BK_DIR, n)).size })); } catch (e) { return []; } };
setInterval(() => { const L = backupList(), last = L[0] ? L[0].name.slice(10, 20) : ''; if (last !== new Date().toISOString().slice(0, 10) && new Date().getUTCHours() >= 2) { try { const r = backupNow(); console.log('Sauvegarde', r.name, Math.round(r.size / 1024) + ' Ko'); } catch (e) { console.error('Sauvegarde impossible', e.message); } } }, 30 * 6e4);

/* ================= DOUBLE VÉRIFICATION DE LA CONSOLE (codes à 6 chiffres type Google Authenticator) ================= */
const TFA_F = path.join(DATA, '_2fa.json'); let TFA = {}; try { TFA = JSON.parse(fs.readFileSync(TFA_F, 'utf8')); } catch (e) {}
const saveTfa = () => fs.writeFileSync(TFA_F, JSON.stringify(TFA));
const B32 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
const b32enc = buf => { let bits = '', out = ''; for (const x of buf) bits += x.toString(2).padStart(8, '0'); for (let i = 0; i + 5 <= bits.length; i += 5) out += B32[parseInt(bits.slice(i, i + 5), 2)]; return out; };
const b32dec = str => { let bits = ''; for (const c of String(str).replace(/=+$/, '').toUpperCase()) { const v = B32.indexOf(c); if (v < 0) continue; bits += v.toString(2).padStart(5, '0'); } const o = []; for (let i = 0; i + 8 <= bits.length; i += 8) o.push(parseInt(bits.slice(i, i + 8), 2)); return Buffer.from(o); };
function totp(secret, step) { const b = Buffer.alloc(8); b.writeUInt32BE(Math.floor(step / 4294967296), 0); b.writeUInt32BE(step >>> 0, 4); const h = crypto.createHmac('sha1', b32dec(secret)).update(b).digest(), o = h[h.length - 1] & 15; return String(((h.readUInt32BE(o) & 0x7fffffff) % 1e6)).padStart(6, '0'); }
function totpOk(secret, code, login) { code = String(code || '').replace(/\D/g, ''); if (code.length !== 6) return false; const t = Math.floor(Date.now() / 30000); for (const d of [-1, 0, 1]) if (same(totp(secret, t + d), code)) { const k = login + ':' + (t + d); if (TOTP_USED.has(k)) return false; TOTP_USED.add(k); setTimeout(() => TOTP_USED.delete(k), 120000); return true; } return false; }
const TOTP_USED = new Set();
const tfaOn = login => !!(TFA[login] && TFA[login].on && TFA[login].s);

/* ================= PAIEMENTS EN LIGNE : Wave Checkout (option) + liens de paiement =================
   - Abonnements BoutikTak : clé Wave du fournisseur réglée dans la console ; l'abonnement s'active seul.
   - Vitrine et liens de paiement : clé Wave Business du commerçant ; l'argent va directement sur SON compte Wave.
   - Sans clé : lien de paiement avec les numéros du commerçant, le client déclare son paiement, le patron valide.
   Un paiement n'est jamais cru sur parole : le serveur relit la session chez Wave (montant + statut) avant de valider. */
const WAVE_API = (process.env.WAVE_API || 'https://api.wave.com').replace(/\/$/, '');
const SEC_F = path.join(DATA, '_secret.key');
const SEC = (() => { try { if (fs.existsSync(SEC_F)) return Buffer.from(fs.readFileSync(SEC_F, 'utf8').trim(), 'hex'); } catch (e) {} const k = crypto.randomBytes(32); fs.writeFileSync(SEC_F, k.toString('hex'), { mode: 0o600 }); return k; })();
function seal(txt) { if (!txt) return ''; const iv = crypto.randomBytes(12), c = crypto.createCipheriv('aes-256-gcm', SEC, iv), e = Buffer.concat([c.update(String(txt), 'utf8'), c.final()]); return [iv, c.getAuthTag(), e].map(x => x.toString('base64')).join('.'); }
function unseal(x) { try { const [iv, tg, e] = String(x || '').split('.').map(y => Buffer.from(y, 'base64')); const d = crypto.createDecipheriv('aes-256-gcm', SEC, iv); d.setAuthTag(tg); return Buffer.concat([d.update(e), d.final()]).toString('utf8'); } catch (e) { return ''; } }
const last4 = k => String(k || '').slice(-4);
async function waveCall(apiKey, method, p, body) {
  const ctl = new AbortController(), t = setTimeout(() => ctl.abort(), 15000);
  try {
    const r = await fetch(WAVE_API + p, { method, signal: ctl.signal, headers: { Authorization: 'Bearer ' + apiKey, 'Content-Type': 'application/json', ...(body ? { 'Idempotency-Key': crypto.randomBytes(12).toString('hex') } : {}) }, body: body ? JSON.stringify(body) : undefined });
    let j = null; try { j = await r.json(); } catch (e) {} return { status: r.status, j: j || {} };
  } catch (e) { return { status: 0, j: { message: 'Wave injoignable' } }; } finally { clearTimeout(t); }
}
const waveOk = j => j && j.payment_status === 'succeeded';
async function waveCreate(apiKey, amount, ref, okUrl, koUrl) {
  const r = await waveCall(apiKey, 'POST', '/v1/checkout/sessions', { amount: String(Math.round(amount)), currency: 'XOF', client_reference: ref, success_url: okUrl, error_url: koUrl });
  if (r.status >= 200 && r.status < 300 && r.j.wave_launch_url && r.j.id) return { id: r.j.id, url: r.j.wave_launch_url };
  return { error: r.status === 401 || r.status === 403 ? 'Clé Wave refusée : vérifiez-la dans les réglages.' : (r.j.message || r.j.code || 'Wave ne répond pas, réessayez.') };
}
// Abonnements : réglages dans la console
const waveSubKey = () => unseal((CFG.waveSub || {}).key), waveSubOn = () => !!((CFG.waveSub || {}).on && waveSubKey());
const waveSubView = () => { const w = CFG.waveSub || {}; return { on: !!w.on, hasKey: !!w.key, last4: w.last4 || '', hasSecret: !!w.secret }; };
const cfgOut = x => Object.assign(x, { waveSub: waveSubView() });
// Clé du commerçant (jamais renvoyée aux téléphones)
const shopWaveKey = s => unseal((s.wave || {}).key);
const shopCur = s => { try { return curOf(s.recs.settings.main.r).code || 'XOF'; } catch (e) { return 'XOF'; } };
const shopWaveOn = s => !!(s.wave && s.wave.key) && ['XOF'].includes(shopCur(s)) && can2(s, 'waveAuto') && !subState(s).blocked;
// Prolonger un abonnement (même règle que la console)
function extendShop(s, months, days, amount, method, note) {
  const base = Math.max(Date.now(), new Date(s.plan.until).getTime()), d = new Date(base);
  if (months) d.setMonth(d.getMonth() + months); if (days) d.setDate(d.getDate() + days);
  s.plan.until = d.toISOString(); s.plan.status = 'actif'; s.plan.suspended = false;
  const pr = promoValid(s.plan.promo); if (pr) { pr.uses = (pr.uses || 0) + 1; saveCfg(); if (pr.per === 'once') s.plan.promo = ''; }
  s.pays.unshift({ id: crypto.randomBytes(4).toString('hex'), date: nowIso(), amount, months, days, cycle: s.plan.cycle || 'mois', tier: TIERS.includes(s.plan.tier) ? s.plan.tier : 'controle', pack: '', promo: pr ? pr.code : '', method, note });
  const sid = [...shops].find(([, v]) => v === s); if (sid && amount > 0) refReward(sid[0], s);
}
// Sessions en attente : index session → boutique (reconstruit au démarrage)
const WSES = new Map();
function wsIndex(id, s) { for (const sid in (s.wpay || {})) if (s.wpay[sid].st === 'pending') WSES.set(sid, id); }
// Liens de paiement : index id → boutique
const PREQ = new Map();
try { for (const id of allShopIds()) { const s = getShop(id); if (!s) continue; wsIndex(id, s); for (const k in (s.preq || {})) PREQ.set(k, id); if (s.ref) REFS.set(s.ref, id); } } catch (e) {}
async function waveVerify(shopId, sid) {
  const s = getShop(shopId), w = s && (s.wpay || {})[sid]; if (!w) return null; if (w.st !== 'pending') return w;
  const key = w.kind === 'sub' ? waveSubKey() : shopWaveKey(s); if (!key) return w;
  const r = await waveCall(key, 'GET', '/v1/checkout/sessions/' + encodeURIComponent(sid));
  if (r.status !== 200) return w;
  if (r.j.checkout_status === 'expired' || r.j.payment_status === 'cancelled') { w.st = 'expired'; WSES.delete(sid); dirty.add(shopId); return w; }
  if (!waveOk(r.j)) return w;
  const paid = +r.j.amount; if (!(Math.abs(paid - w.amount) < 0.5)) { w.st = 'mismatch'; w.got = paid; WSES.delete(sid); dirty.add(shopId); console.error('Wave : montant différent', shopId, sid, paid, w.amount); return w; }
  w.st = 'paid'; w.at = nowIso(); w.tx = String(r.j.transaction_id || '').slice(0, 60); WSES.delete(sid); dirty.add(shopId);
  if (w.kind === 'sub') { extendShop(s, w.months, w.days, w.amount, 'Wave (automatique)', 'Session ' + sid); notifyShop(shopId, s, { title: 'Abonnement BoutikTak renouvelé', body: `Paiement Wave de ${fmtM(w.amount, CFG.currency)} reçu. Merci !`, tag: 'sub-' + sid }).catch(() => {}); }
  if (w.kind === 'vo') { const o = (s.vorders || []).find(x => x.id === w.ref); if (o) { o.paid = { amount: w.amount, at: w.at, tx: w.tx, by: 'wave' }; notifyShop(shopId, s, { aud: 'vit', url: '/app/#commandes', title: `Commande ${o.no} payée par Wave`, body: `${fmtM(w.amount, '')} · ${o.name}`, url: '/app/#livraisons', tag: 'vpay-' + o.id }).catch(() => {}); } }
  if (w.kind === 'pr') { const q = (s.preq || {})[w.ref]; if (q && !['done', 'cancel'].includes(q.st)) { q.st = 'paid'; q.paid = { amount: w.amount, at: w.at, tx: w.tx, by: 'wave' }; notifyShop(shopId, s, { title: `Paiement reçu · ${q.label || 'lien n°' + q.no}`, body: `${fmtM(w.amount, '')} par Wave${q.client ? ' · ' + q.client : ''}`, url: '/app/#liens', tag: 'preq-' + q.id }).catch(() => {}); } }
  return w;
}
async function waveStart(req, shopId, s, kind, ref, amount, extra, back) {
  const key = kind === 'sub' ? waveSubKey() : shopWaveKey(s); if (!key) return { error: 'Paiement Wave non activé' };
  for (const sid in (s.wpay || {})) { const x = s.wpay[sid]; if (x.kind === kind && x.ref === ref && x.st === 'pending' && x.amount === amount && Date.now() - Date.parse(x.created) < 20 * 6e4 && x.url) return { url: x.url, id: sid }; }
  const o = origin(req), [bp, bh] = back.split('#'), sep = bp.includes('?') ? '&' : '?', U = x => o + bp + sep + 'wave=' + x + (bh ? '#' + bh : '');
  const r = await waveCreate(key, amount, kind + '-' + ref, U('ok'), U('ko')); if (r.error) return r;
  s.wpay = s.wpay || {}; s.wpay[r.id] = Object.assign({ kind, ref, amount, st: 'pending', created: nowIso(), url: r.url }, extra || {});
  const ks = Object.keys(s.wpay); if (ks.length > 400) ks.sort((a, b) => Date.parse(s.wpay[a].created) - Date.parse(s.wpay[b].created)).slice(0, ks.length - 400).forEach(k => { if (s.wpay[k].st !== 'pending') delete s.wpay[k]; });
  WSES.set(r.id, shopId); dirty.add(shopId); return { url: r.url, id: r.id };
}
// Relecture régulière des sessions en attente : ça marche même sans webhook
setInterval(async () => { const now = Date.now(); for (const [sid, id] of [...WSES]) { const s = getShop(id), w = s && (s.wpay || {})[sid]; if (!w || w.st !== 'pending') { WSES.delete(sid); continue; } const age = now - Date.parse(w.created); if (age > 2 * 36e5) { w.st = 'expired'; WSES.delete(sid); dirty.add(id); continue; } try { await waveVerify(id, sid); } catch (e) {} } }, +process.env.WAVE_POLL_MS || 45000);
function waveSigOk(raw, header, secret) {
  if (!secret) return false; const parts = String(header || '').split(','), t = (parts.find(x => x.startsWith('t=')) || '').slice(2), v = parts.filter(x => x.startsWith('v1=')).map(x => x.slice(3));
  if (!t || !v.length || Math.abs(Date.now() / 1000 - +t) > 600) return false;
  const h = crypto.createHmac('sha256', secret).update(t + raw).digest('hex'); return v.some(x => same(x, h));
}
function readRaw(req, limit) { return new Promise((ok, ko) => { let n = 0; const ch = []; req.on('data', d => { n += d.length; if (n > limit) { ko(new Error('trop gros')); req.destroy(); } else ch.push(d); }); req.on('end', () => ok(Buffer.concat(ch).toString('utf8'))); req.on('error', ko); }); }
// Lien de paiement : vue publique (sans données internes)
function preqPublic(s, q) {
  const st = (s.recs.settings || {}).main ? s.recs.settings.main.r : {}, c = curOf(st), nums = Object.assign({}, st.payNums || {}); if (!nums.wave && /^https:\/\/pay\.wave\.com\//.test((st.wave || {}).code || '')) nums.wave = st.wave.code;
  return { id: q.id, no: q.no, shop: st.shopName || s.name || 'Boutique', logo: '', contact: st.contact || '', wa: String(st.vitrine && st.vitrine.wa || st.whatsapp || '').replace(/\D/g, ''), label: q.label, client: q.client, items: q.items.map(i => ({ name: i.name, qty: i.qty, price: i.price })), amount: q.amount, st: q.st === 'new' && q.until && q.until < new Date().toISOString().slice(0, 10) ? 'expired' : q.st, cur: st.currency || 'FCFA', curCode: c.code, dec: c.dec, date: q.date, until: q.until,
    wave: shopWaveOn(s), nums: { wave: /^https:\/\//.test(nums.wave || '') ? nums.wave : '', om: String(nums.om || '').slice(0, 30), mtn: String(nums.mtn || '').slice(0, 30), moov: String(nums.moov || '').slice(0, 30), autre: String(nums.autre || '').slice(0, 120) }, decl: q.decl ? { op: q.decl.op, at: q.decl.at } : null, paid: q.paid ? { at: q.paid.at, by: q.paid.by } : null };
}

/* ---------- utilitaires HTTP ---------- */
const same = (a, b) => { const x = Buffer.from(String(a)), y = Buffer.from(String(b)); return x.length === y.length && crypto.timingSafeEqual(x, y); };
function readBody(req, limit) {
  return new Promise((ok, ko) => {
    let n = 0; const ch = [];
    req.on('data', c => { n += c.length; if (n > limit) { ko(new Error('trop gros')); req.destroy(); } else ch.push(c); });
    req.on('end', () => { try { ok(JSON.parse(Buffer.concat(ch).toString() || '{}')); } catch (e) { ko(e); } });
    req.on('error', ko);
  });
}
// Application mobile (Capacitor) : origines autorisées pour l'API des téléphones
const APP_ORIGINS = new Set(['capacitor://localhost', 'https://localhost', 'http://localhost', 'ionic://localhost']);
let CORS = null;
function json(res, code, obj) { const h = { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' }; if (CORS) Object.assign(h, CORS); res.writeHead(code, h); res.end(JSON.stringify(obj)); }
const ipOf = req => (req.headers['x-forwarded-for'] || req.socket.remoteAddress || '').split(',')[0].trim();
const hits = new Map();
function limited(key, max, windowMs) {
  const k = key + ':' + Math.floor(Date.now() / windowMs), n = (hits.get(k) || 0) + 1; hits.set(k, n);
  if (hits.size > 20000) hits.clear(); return n > max;
}
function origin(req) { const proto = (req.headers['x-forwarded-proto'] || 'http').split(',')[0]; return proto + '://' + req.headers.host; }

/* ---------- comptes de la console et sessions ----------
   Compte principal « admin » : mot de passe ADMIN_PASSWORD (Render). Autres comptes créés dans la console, chacun avec un rôle. */
const sessions = new Map();
const ADM_F = path.join(DATA, '_admins.json'), AUD_F = path.join(DATA, '_audit.json');
let ADMINS = fs.existsSync(ADM_F) ? JSON.parse(fs.readFileSync(ADM_F, 'utf8')) : [];
let AUDIT = fs.existsSync(AUD_F) ? JSON.parse(fs.readFileSync(AUD_F, 'utf8')) : [];
const saveAdmins = () => fs.writeFileSync(ADM_F, JSON.stringify(ADMINS));
const ROLES = {
  super: { label: 'Super admin', can: ['*'] },
  commercial: { label: 'Commercial', can: ['shops', 'money', 'extend', 'plan', 'info'] },
  support: { label: 'Support', can: ['shops', 'rekey', 'info', 'deletions'] },
  lecture: { label: 'Lecture seule', can: ['shops', 'money'] },
};
const can = (who, perm) => !!who && (ROLES[who.role] || { can: [] }).can.some(c => c === '*' || c === perm);
const hashPw = (pw, salt) => crypto.scryptSync(String(pw), salt, 32).toString('hex');
function audit(who, action, target, detail) {
  AUDIT.unshift({ date: nowIso(), who: who ? who.name : '—', login: who ? who.login : '', role: who ? who.role : '', action, target: target || '', detail: String(detail || '').slice(0, 300) });
  AUDIT = AUDIT.slice(0, 3000); try { fs.writeFileSync(AUD_F, JSON.stringify(AUDIT)); } catch (e) {}
}
function adminWho(req) {
  const t = (req.headers.authorization || '').replace(/^Bearer /, '');
  const s = t && sessions.get(t); if (!s || s.exp < Date.now()) { if (t) sessions.delete(t); return null; }
  if (s.uid !== 'root') { const a = ADMINS.find(x => x.id === s.uid); if (!a || !a.active) { sessions.delete(t); return null; } s.role = a.role; s.name = a.name; }
  return s;
}
const publicUser = a => ({ id: a.id, login: a.login, name: a.name, role: a.role, active: a.active, created: a.created, last: a.last || '' });

/* ---------- statistiques d'une boutique ---------- */
function stats(s) {
  const r = s.recs || {}, vals = c => Object.values(r[c] || {}).map(e => e.r);
  const sales = vals('sales').filter(x => !x.cancelled), from30 = new Date(Date.now() - 30 * DAY).toISOString(), from7 = new Date(Date.now() - 7 * DAY).toISOString();
  const st = (r.settings && r.settings.main && r.settings.main.r) || {};
  const s30 = sales.filter(x => x.date >= from30);
  return {
    shopName: st.shopName || s.name || '—', owner: st.ownerName || '', ownerPhone: st.ownerPhone || '', contact: st.contact || '', currency: st.currency || 'FCFA',
    products: vals('products').filter(p => p.active !== false).length, employees: vals('employees').filter(e => e.active !== false).length,
    sales30: s30.length, ca30: s30.reduce((a, x) => a + (+x.total || 0), 0), sales7: sales.filter(x => x.date >= from7).length,
    lastSale: sales.reduce((m, x) => x.date > m ? x.date : m, ''), devices: Object.keys(s.devices).length,
    size: Object.values(r).reduce((a, c) => a + Object.keys(c).length, 0)
  };
}
function shopSummary(id, s) { return { id, vurl: s.vslug ? vitUrl({ headers: {} }, s).replace(/^http:\/\/(undefined)?\//, '/') : '', created: s.created, lastSeen: s.lastSeen, plan: s.plan, sub: subState(s), info: s.info, pays: s.pays, devicesList: s.devices, stats: stats(s), ref: s.ref, by: s.by || null, refs: s.refs || [] }; }

/* ---------- Vitrine en ligne : un lien public par boutique ----------
   Le patron active la vitrine dans l'appli (settings.vitrine). Le serveur publie les produits actifs, en stock et non masqués,
   reçoit les commandes des clients et prévient le patron. Rien n'est payé en ligne : à la livraison ou par le lien Wave du commerçant. */
const VIT_F = path.join(DATA, '_vitrines.json');
let VIT = fs.existsSync(VIT_F) ? JSON.parse(fs.readFileSync(VIT_F, 'utf8')) : {}; // slug -> id de boutique
const saveVit = () => fs.writeFileSync(VIT_F, JSON.stringify(VIT));
/* ---------- Catalogue partagé des codes-barres ----------
   Quand une boutique enregistre un produit avec le code-barres du fabricant, son nom et son rayon sont proposés
   aux autres boutiques qui scannent le même code (jamais les prix, ni le nom de la boutique). Une voix par boutique. */
const CAT_F = path.join(DATA, '_catalogue.json');
let CATL = {}; try { CATL = fs.existsSync(CAT_F) ? JSON.parse(fs.readFileSync(CAT_F, 'utf8')) : {}; } catch (e) { CATL = {}; }
let catDirty = false; const saveCat = () => { if (!catDirty) return; catDirty = false; try { fs.writeFileSync(CAT_F + '.tmp', JSON.stringify(CATL)); fs.renameSync(CAT_F + '.tmp', CAT_F); } catch (e) { console.error('catalogue', e.message); } };
setInterval(saveCat, 6e4).unref();
const catClean = x => String(x || '').replace(/[\u0000-\u001f<>]/g, ' ').replace(/\s+/g, ' ').trim();
function catBest(code) {
  const e = CATL[code]; if (!e) return null; const N = {}, C = {}; let n = 0;
  for (const k in e.v) { const [nm, ct, un] = e.v[k]; n++; const kn = nm.toLowerCase(); (N[kn] = N[kn] || { nm, c: 0 }).c++; if (ct) C[ct] = (C[ct] || 0) + 1; if (un) (N[kn].un = un); }
  const b = Object.values(N).sort((a, b) => b.c - a.c)[0]; if (!b) return null;
  return { code, name: b.nm, cat: Object.entries(C).sort((a, b) => b[1] - a[1])[0]?.[0] || '', unit: b.un || '', n };
}
/* ---------- Annuaire des vitrines par quartier (inscription volontaire depuis la vitrine) ---------- */
const DIR_TYPES = ['Alimentation', 'Beauté', 'Mode', 'Maquis et restaurant', 'Téléphonie', 'Quincaillerie', 'Maison', 'Enfants', 'Autre'];
const dirSlug = x => String(x || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
let DIRC = { t: 0, L: [] };
function dirList() {
  if (Date.now() - DIRC.t < 3e5) return DIRC.L; const L = [];
  for (const slug in VIT) { try { const c = vitShop(slug); if (!c) continue; const d = c.v.dir || {}; if (!d.on) continue; const sub = subState(c.s); if (sub.blocked || c.v.pause) continue;
    const it = vitItems(c.s, c.v); if (!it.length) continue; const pd = vitPublic(c);
    L.push({ slug, name: pd.name, tagline: pd.tagline, ville: catClean(d.ville || 'Abidjan').slice(0, 40), quartier: catClean(d.quartier).slice(0, 40), type: DIR_TYPES.includes(d.type) ? d.type : 'Autre', logo: pd.logo, cover: pd.cover, color: pd.color, n: it.length, kw: it.slice(0, 80).map(g => g.name).join(' ').slice(0, 1500), pics: it.filter(g => g.pic).slice(0, 3).map(g => g.pic), wa: !!pd.wa, deliv: !!(pd.zl.length || pd.zones) }); } catch (e) {} }
  L.sort((a, b) => b.n - a.n); DIRC = { t: Date.now(), L }; return L;
}
const slugify = x => String(x || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40);
const RESERVED = new Set(['app', 'admin', 'api', 'v', 'fonts', 'boutiktak', 'egalyx', 'aide', 'support']);
function vitCfg(s) { const st = s.recs.settings && s.recs.settings.main && s.recs.settings.main.r || {}; const f = st.features || {}; return { st, v: st.vitrine || {}, on: !!(f.vitrine && st.vitrine && st.vitrine.on) && can2(s, 'vitrine') }; }
function vitSlug(id, s) { // le serveur décide : le nom demandé s'il est libre, sinon nom-2, nom-3…
  const { st, v, on } = vitCfg(s);
  if (!on) { if (s.vslug && VIT[s.vslug] === id) { delete VIT[s.vslug]; saveVit(); } s.vslug = ''; return ''; }
  let want = slugify(v.slug || st.shopName) || 'boutique'; if (want.length < 3 || RESERVED.has(want)) want = 'boutique-' + want;
  if (s.vslug === want && VIT[want] === id) return want;
  let x = want, n = 2; while (VIT[x] && VIT[x] !== id) x = want + '-' + n++;
  if (s.vslug && VIT[s.vslug] === id) delete VIT[s.vslug];
  VIT[x] = id; s.vslug = x; saveVit(); return x;
}
function vitShop(slug) { const id = VIT[String(slug || '').toLowerCase()]; const s = id && getShop(id); if (!s || s.vslug !== slug) return null; const c = vitCfg(s); return c.on ? { id, s, ...c } : null; }
const ATTR_L = { marque: 'Marque', modele: 'Modèle', taille: 'Taille', pointure: 'Pointure', couleur: 'Couleur', matiere: 'Matière', genre: 'Pour', longueur: 'Longueur', texture: 'Texture', cheveux: 'Cheveux', memoire: 'Mémoire', contenance: 'Contenance', usage: 'Pour', origine: 'Origine', details: 'Détails', etat: 'État', garantie: 'Garantie', poids: 'Poids' };
// Description et infos de base d'un article pour la vitrine (texte seul, borné)
function vitInfo(p, skip) { const T = (x, n) => String(x == null ? '' : x).replace(/[\u0000-\u0009\u000b-\u001f]/g, ' ').replace(/\n{3,}/g, '\n\n').trim().slice(0, n), info = [];
  for (const [k, val] of Object.entries(p.attrs || {})) { if (k === 'serie' || skip.includes(k) || !T(val, 1)) continue; info.push([ATTR_L[k] || T(k.charAt(0).toUpperCase() + k.slice(1), 30), T(val, 80)]); if (info.length >= 8) break; }
  if (p.sub) info.unshift(['Rayon', T(p.sub, 40)]); return { desc: T(p.desc, 600), info: info.slice(0, 8) }; }
// Choix proposés pour un plat (mode restaurant) : une ligne par question, « Accompagnement* : Attiéké, Alloco +500, Riz » (* = obligatoire)
function optsParse(t) {
  return String(t || '').split('\n').map(l => l.trim()).filter(Boolean).slice(0, 6).map(l => { const m = l.match(/^([^:]{1,40}):(.*)$/); if (!m) return null; let n = m[1].trim(); const req = /\*$/.test(n); n = n.replace(/\*$/, '').trim();
    const ch = m[2].split(',').map(x => x.trim()).filter(Boolean).slice(0, 10).map(x => { const k = x.match(/^(.*?)\s*\+\s*(\d+)\s*(f|fcfa|francs)?\s*$/i); return k ? { n: k[1].trim().slice(0, 30), p: Math.min(1e6, +k[2]) } : { n: x.slice(0, 30), p: 0 }; }).filter(c => c.n);
    return n && ch.length ? { n: n.slice(0, 40), req, ch } : null; }).filter(Boolean);
}
const minsNow = st => { const d = new Date(Date.now() + (+st.tz || 0) * 6e4); return d.getUTCHours() * 60 + d.getUTCMinutes(); };
const hm = x => { const m = String(x || '').match(/^(\d{1,2}):(\d{2})$/); return m && +m[1] < 24 && +m[2] < 60 ? +m[1] * 60 + +m[2] : null; };
function restoOpen(st, v) { const o = hm((v.hours || {}).o), c = hm((v.hours || {}).c); if (o === null || c === null || o === c) return true; const n = minsNow(st); return o < c ? n >= o && n < c : n >= o || n < c; }
function vitItems(s, v) { // produits publiés, regroupés par modèle (tailles et couleurs)
  const R = s.recs, stock = {}, born = {}; for (const k in R.moves || {}) { const m = R.moves[k].r; stock[m.pid] = (stock[m.pid] || 0) + (+m.qty || 0); const d = String(m.date || '').slice(0, 10); if (d && (!born[m.pid] || d < born[m.pid])) born[m.pid] = d; }
  const DEC = curOf(R.settings.main.r).dec, hide = new Set(v.hide || []), vf = ((R.settings.main.r.features || {}).variantes) !== false, day = new Date().toISOString().slice(0, 10), d14 = new Date(Date.now() - 14 * DAY).toISOString().slice(0, 10);
  const P = Object.values(R.products || {}).map(e => e.r).filter(p => p && p.active !== false && !p.ing && !hide.has(p.id) && (+p.price > 0));
  const out = [], byM = {}, okPic = x => /^[a-z0-9]{4,40}$/i.test(String(x || ''));
  for (const p of P) {
    const rst = (R.settings.main.r.features || {}).resto === true, svc = !!p.svc && rst, outD = rst && p.outDay && p.outDay === localDay(R.settings.main.r), q = outD ? 0 : svc ? 99 : Math.max(0, Math.floor(stock[p.id] || 0)), pics = (p.pics || []).filter(okPic).slice(0, 3), was = +p.was > +p.price && (!p.promoEnd || String(p.promoEnd) >= day) ? rmD(+p.was, DEC) : 0;
    const it = { id: p.id, price: rmD(+p.price, DEC), q: Math.min(q, 99), pic: pics[0] || '', pics, color: p.color || '', size: p.size || '' }; if (was) it.was = was; if (svc) it.svc = 1; if (outD) it.out = 1;
    const nb = String(p.born || born[p.id] || '').slice(0, 10), isNew = !!nb && nb >= d14;
    if (vf && p.model) { const g = byM[p.model] || (byM[p.model] = Object.assign({ id: 'm' + p.model, name: p.mName || p.name, cat: p.cat || 'Divers', vars: [], nw: 0 }, vitInfo(p, ['taille', 'pointure', 'couleur']))); g.vars.push(it); if (isNew) g.nw = 1; continue; }
    out.push(Object.assign({ id: p.id, name: p.name, cat: p.cat || 'Divers', unit: p.unit && p.unit !== 'pièce' ? p.unit : '', vars: [it], nw: isNew ? 1 : 0 }, vitInfo(p, []), rst && p.opts ? { opts: optsParse(p.opts) } : {}));
  }
  Object.values(byM).forEach(g => out.push(g));
  const L = out.filter(g => g.vars.some(x => x.q > 0 || x.out) || v.showOut).map(g => { g.pic = (g.vars.find(x => x.pic && x.q > 0) || g.vars.find(x => x.pic) || {}).pic || ''; g.from = Math.min(...g.vars.map(x => x.price)); g.at = (R.products[g.vars[0].id] || {}).r._u || '';
    const pv = g.vars.filter(x => x.was); if (pv.length) { g.off = Math.max(...pv.map(x => Math.round((1 - x.price / x.was) * 100))); g.was = Math.max(...pv.filter(x => x.price === g.from).map(x => x.was).concat([0])); }
    return g; });
  const nNew = L.filter(g => g.nw).length; L.forEach(g => { if (g.nw && nNew <= Math.max(3, L.length / 2)) g.isNew = 1; delete g.nw; }); // boutique toute neuve : pas d'étiquette « Nouveau » partout
  return L.sort((a, b) => (b.pic ? 1 : 0) - (a.pic ? 1 : 0) || String(b.at).localeCompare(String(a.at)));
}
// Codes promo de la boutique valables sur la vitrine (Vitrine Pro)
function vitPromo(c, code, total) {
  const { s, st } = c; if (!subState(s).ent.includes('vitPromo')) return { error: 'Code inconnu' };
  const C = String(code || '').trim().toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 16), p = (Array.isArray(st.promos) ? st.promos : []).find(x => x && x.code === C && x.vit);
  if (!C || !p) return { error: 'Code inconnu' }; if (p.active === false) return { error: 'Ce code n\'est plus valable' };
  if (p.until && p.until < localDay(st)) return { error: 'Ce code a expiré' };
  const used = Object.values(s.recs.sales || {}).filter(x => x.r && !x.r.cancelled && x.r.promo && x.r.promo.code === C).length + (s.vorders || []).filter(o => o.st === 'new' && o.promo && o.promo.code === C).length;
  if (p.max && used >= p.max) return { error: 'Ce code a déjà été utilisé le nombre de fois prévu' };
  if (p.min && total < p.min) return { error: `Achat minimum pour ce code : ${fmtM(p.min, st.currency || 'FCFA')}` };
  const dec = curOf(st).dec, off = rmD(p.type === 'pct' ? total * Math.min(90, +p.value || 0) / 100 : Math.min(total, +p.value || 0), dec);
  return { code: C, off, type: p.type === 'pct' ? 'pct' : 'amt', value: +p.value || 0, min: +p.min || 0, label: p.type === 'pct' ? `-${p.value} %` : `-${fmtM(p.value, st.currency || 'FCFA')}` };
}

// ===== Coursiers Yango Delivery (API B2B). Inactif tant que YANGO_TOKEN n'est pas renseigné dans Render. =====
const YANGO_TOKEN = process.env.YANGO_TOKEN || '', YANGO_HOST = (process.env.YANGO_HOST || 'https://b2b.delivery.yango.tech').replace(/\/$/, ''), YANGO_CLASS = process.env.YANGO_CLASS || 'courier';
const yangoOn = () => !!YANGO_TOKEN;
async function yangoApi(p, body, q) {
  const u = YANGO_HOST + '/b2b/cargo/integration/v2/' + p + (q ? '?' + new URLSearchParams(q) : ''), ctl = new AbortController(), t = setTimeout(() => ctl.abort(), 15000);
  try {
    const r = await fetch(u, { method: 'POST', signal: ctl.signal, headers: { Authorization: 'Bearer ' + YANGO_TOKEN, 'Content-Type': 'application/json', 'Accept-Language': 'fr' }, body: JSON.stringify(body || {}) });
    const j = await r.json().catch(() => ({})); if (!r.ok) { const e = new Error(j.message || ('Yango ' + r.status)); e.status = r.status; e.code = j.code; throw e; } return j;
  } finally { clearTimeout(t); }
}
const ygPt = x => { const lat = +((x || {}).lat), lon = +((x || {}).lon); return isFinite(lat) && isFinite(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && (lat || lon) ? [Math.round(lon * 1e6) / 1e6, Math.round(lat * 1e6) / 1e6] : null; };
const YG_ST = { new: 'Demande envoyée', estimating: 'Calcul du prix', estimating_failed: 'Prix impossible à calculer', ready_for_approval: 'Prix prêt', accepted: 'Confirmée', performer_lookup: 'Recherche d\'un coursier', performer_draft: 'Recherche d\'un coursier', performer_found: 'Coursier trouvé', performer_not_found: 'Aucun coursier disponible', pickup_arrived: 'Coursier à la boutique', ready_for_pickup_confirmation: 'Coursier à la boutique', pickuped: 'Colis récupéré, en route', delivery_arrived: 'Coursier chez le client', ready_for_delivery_confirmation: 'Coursier chez le client', pay_waiting: 'Paiement en attente', delivered: 'Livrée', delivered_finish: 'Livrée', returning: 'Retour à la boutique', returned: 'Revenu à la boutique', returned_finish: 'Revenu à la boutique', failed: 'Échec', cancelled: 'Annulée', cancelled_with_payment: 'Annulée (payante)', cancelled_by_taxi: 'Annulée par le coursier', cancelled_with_items_on_hands: 'Annulée, colis chez le coursier' };
function ygInfoOut(j) { const pi = j.performer_info || {}, pr = j.pricing || {}; return { claim: j.id, st: j.status, label: YG_ST[j.status] || j.status, version: j.version, price: pr.final_price || (pr.offer && pr.offer.price) || null, courier: pi.courier_name ? { name: pi.courier_name, car: [pi.car_model, pi.car_color].filter(Boolean).join(' '), plate: pi.car_number || '' } : null }; }

// Page d'accueil personnalisée de la vitrine (photos du commerçant ou visuels de la bibliothèque « lib:motif:n »)
function vitHome(v, okPic, gOf) {
  const h = (v.home && typeof v.home === 'object') ? v.home : {}; if (h.on === false) return null; // activée par défaut, avec visuel standard
  const T = (x, n) => String(x || '').trim().slice(0, n), P = x => /^lib:[a-z]{2,8}:\d{1,2}$/.test(String(x || '')) ? String(x) : okPic(x), L = (a, n) => (Array.isArray(a) ? a : []).map(P).filter(Boolean).slice(0, n);
  const o = x => (x && typeof x === 'object') ? x : {}, he = o(h.hero), pk = o(h.picks), st = o(h.story), ga = o(h.gallery), inf = o(h.info), so = o(h.social), cp = {};
  Object.entries(o(h.catPics)).slice(0, 30).forEach(([k, x]) => { const q = P(x); if (q) cp[T(k, 60)] = q; });
  return { on: 1, look: ['atelier', 'galerie', 'nuit'].includes(h.look) ? h.look : 'prestige', hero: { pics: L(he.pics, 5), kick: T(he.kick, 60), title: T(he.title, 60), sub: T(he.sub, 200), btn: T(he.btn, 40) }, univ: h.univ !== false, catPics: cp,
    picks: { kick: T(pk.kick, 50), title: T(pk.title, 60), ids: [...new Set((Array.isArray(pk.ids) ? pk.ids : []).map(x => gOf[x] || x).filter(x => Object.values(gOf).includes(x)))].slice(0, 10) },
    story: { pic: P(st.pic) || '', kick: T(st.kick, 50), title: T(st.title, 90), text: T(st.text, 900), sign: T(st.sign, 60) },
    gallery: { kick: T(ga.kick, 50), title: T(ga.title, 70), pics: L(ga.pics, 6) },
    info: { addr: T(inf.addr, 200), map: T(inf.map, 300), hours: T(inf.hours, 300), phone: T(inf.phone, 30) },
    social: { ig: T(so.ig, 60).replace(/^https?:\/\/(www\.)?instagram\.com\//, '').replace(/[^\w.@]/g, ''), tt: T(so.tt, 60).replace(/^https?:\/\/(www\.)?tiktok\.com\/@?/, '').replace(/[^\w.@]/g, ''), fb: T(so.fb, 120) } };
}
const homePics = h => h ? [...h.hero.pics, ...h.gallery.pics, h.story.pic, ...Object.values(h.catPics)].filter(x => x && !String(x).startsWith('lib:')) : [];
function vitPublic(c) {
  const { s, st, v } = c, resto = (st.features || {}).resto === true, sub = subState(s), w = st.wave || {}, okPic = x => /^[a-z0-9]{4,40}$/i.test(String(x || '')) ? String(x) : '', sty = sub.ent.includes('vitStyle');
  const E = k => sub.ent.includes(k), items = sub.blocked ? [] : vitItems(s, v).slice(0, sub.lim.vitItems < 0 ? 5000 : sub.lim.vitItems), gOf = {}; items.forEach(g => g.vars.forEach(x => gOf[x.id] = g.id));
  items.forEach(g => { if (!E('vitPromo')) { delete g.off; delete g.was; delete g.isNew; g.vars.forEach(x => delete x.was); } if (!E('vitGal')) g.vars.forEach(x => x.pics = x.pics.slice(0, 1)); }); // options de Vitrine Pro
  const cols = !E('vitCols') ? [] : (Array.isArray(v.cols) ? v.cols : []).slice(0, 12).map(k => ({ id: String(k.id || '').replace(/[^a-z0-9]/gi, '').slice(0, 20), name: String(k.name || '').trim().slice(0, 40), items: [...new Set((Array.isArray(k.items) ? k.items : []).map(x => gOf[x]).filter(Boolean))] })).filter(k => k.id && k.name && k.items.length);
  return { slug: s.vslug, name: st.shopName || s.name || 'Boutique', tagline: String(v.tagline || '').slice(0, 140), about: String(v.about || '').slice(0, 600), city: String(v.city || '').slice(0, 80),
    wa: String(v.wa || '').replace(/[^\d+]/g, '').slice(0, 20), zones: String(v.zones || '').slice(0, 300), delay: String(v.delay || '').slice(0, 80), minOrder: Math.max(0, +v.minOrder || 0),
    wave: /^https:\/\/pay\.wave\.com\//.test(w.code || '') ? w.code : '', currency: st.currency || 'FCFA', dec: curOf(st).dec, curCode: curOf(st).code, closed: !!sub.blocked || !!v.pause,
    zl: E('vitZones') ? vitZones(v) : [], free: E('vitZones') ? Math.max(0, +v.free || 0) : 0, other: v.other !== false,
    theme: resto ? 'menu' : sty && v.theme === 'arche' ? 'arche' : '', skin: ['classic', 'nuit'].includes(v.skin) ? v.skin : 'prestige', quote: String(v.quote || '').slice(0, 220), home: vitHome(v, okPic, gOf), quoteBy: String(v.quoteBy || '').slice(0, 60), color: sty && /^#[0-9a-f]{6}$/i.test(v.color || '') ? v.color : '', logo: sty ? okPic(v.logo) : '', cover: sty ? okPic(v.cover) : '', og: E('vitOg') ? okPic(v.og) : '',
    pro: sub.ent.includes('vitIllimite'), brand: !sub.ent.includes('sansMention'), waveAuto: shopWaveOn(s), film: E('vitFilm') && v.film !== false, promo: E('vitPromo') && (Array.isArray(st.promos) ? st.promos : []).some(p => p && p.vit && p.active !== false && (!p.until || p.until >= localDay(st))), cols, items, ...(resto ? vitResto(st, v, items) : {}) };
}
const restoTablesOf = st => Array.isArray(st.tables) && st.tables.length ? st.tables.map(x => String(x).slice(0, 24)) : Array.from({ length: 8 }, (_, i) => 'Table ' + (i + 1));
function vitResto(st, v, items) {
  const M = v.modes || {}, h = v.hours || {};
  return { resto: 1, mdark: ['light', 'auto', 'dark'].includes(v.mdark) ? v.mdark : v.skin === 'classic' ? 'dark' : 'light', tz: +st.tz || 0, hours: hm(h.o) !== null && hm(h.c) !== null ? { o: h.o, c: h.c } : null, open: restoOpen(st, v),
    modes: { liv: M.liv !== false, emp: M.emp !== false, place: M.place === true }, pdj: items.some(g => g.id === v.pdj) ? v.pdj : '', tables: restoTablesOf(st) };
}
const vitZones = v => (Array.isArray(v.zl) ? v.zl : []).slice(0, 60).map(z => ({ n: String(z && z.n || '').trim().slice(0, 40), f: Math.max(0, Math.min(1e6, Math.round((+(z && z.f) || 0) * 100) / 100)) })).filter(z => z.n);
/* Compteur de visites de la vitrine : visiteurs uniques par jour (empreinte anonyme), pages vues et provenance */
const BOT_UA = /bot|crawl|spider|slurp|facebookexternalhit|facebot|whatsapp|telegram|twitter|slack|discord|preview|curl|wget|python|headless|lighthouse|monitor|embedly|vkshare|pinterest/i;
function vitSrc(req, u) {
  const q = String(u.searchParams.get('s') || '').toLowerCase(); if (['wa', 'qr', 'fb', 'ig', 'tt'].includes(q)) return q;
  const r = String(req.headers.referer || '').toLowerCase();
  return /whatsapp|wa\.me/.test(r) ? 'wa' : /facebook|fb\.com|messenger/.test(r) ? 'fb' : /instagram/.test(r) ? 'ig' : /tiktok/.test(r) ? 'tt' : /google|bing|yahoo|duckduckgo/.test(r) ? 'web' : 'direct';
}
function vitHit(c, req, u, ip) {
  const ua = String(req.headers['user-agent'] || ''); if (!ua || BOT_UA.test(ua)) return;
  const s = c.s, day = new Date().toISOString().slice(0, 10), h = crypto.createHash('sha256').update(ip + '|' + ua + '|' + day + '|' + c.id).digest('hex').slice(0, 12);
  if (!s.vst || s.vst.d !== day) s.vst = { d: day, u: [] };
  const D = s.vdays || (s.vdays = {}), x = D[day] || (D[day] = { v: 0, p: 0, src: {} }); x.p++;
  if (!s.vst.u.includes(h)) { if (s.vst.u.length < 5000) s.vst.u.push(h); x.v++; const k = vitSrc(req, u); x.src = x.src || {}; x.src[k] = (x.src[k] || 0) + 1; }
  const ks = Object.keys(D); if (ks.length > 120) ks.sort().slice(0, ks.length - 120).forEach(k => delete D[k]);
  dirty.add(c.id);
}
function vitStats(s) {
  const D = s.vdays || {}, days = [], src = {};
  for (let i = 29; i >= 0; i--) { const d = new Date(Date.now() - i * DAY).toISOString().slice(0, 10), x = D[d] || {}; days.push({ d, v: x.v || 0, p: x.p || 0, o: (s.vorders || []).filter(o => String(o.date).slice(0, 10) === d).length }); if (i < 7) for (const k in x.src || {}) src[k] = (src[k] || 0) + x.src[k]; }
  const P = {}; for (let i = 6; i >= 0; i--) { const x = D[new Date(Date.now() - i * DAY).toISOString().slice(0, 10)] || {}; for (const g in x.pv || {}) { const a = x.pv[g], t = P[g] || (P[g] = { id: g, n: a[2] || '', v: 0, a: 0 }); t.v += a[0] || 0; t.a += a[1] || 0; if (a[2]) t.n = a[2]; } }
  return { days, src, prods: Object.values(P).sort((a, b) => b.v - a.v).slice(0, 10) };
}
const vitPicOk = (c, pic) => { const d = vitPublic(c); return [d.logo, d.cover, d.og, ...homePics(d.home)].includes(pic) || d.items.some(g => g.vars.some(x => (x.pics || []).includes(pic))); };
// Domaines personnels (maboutique.com -> boutique) et adresses nom.domaine-des-vitrines
const DOM_F = path.join(DATA, '_domains.json');
let DOMS = fs.existsSync(DOM_F) ? JSON.parse(fs.readFileSync(DOM_F, 'utf8')) : {};
const saveDoms = () => fs.writeFileSync(DOM_F, JSON.stringify(DOMS));
const cleanHost = h => String(h || '').toLowerCase().trim().replace(/^https?:\/\//, '').replace(/\/.*$/, '').replace(/:\d+$/, '').replace(/^www\./, '');
function setDomain(id, s, dom) {
  dom = cleanHost(dom); if (dom && !/^([a-z0-9-]+\.)+[a-z]{2,}$/.test(dom)) return 'Domaine invalide';
  if (dom && DOMS[dom] && DOMS[dom] !== id) return 'Ce domaine est déjà utilisé par une autre boutique';
  const vd = cleanHost(CFG.vitDomain); if (dom && vd && (dom === vd || dom.endsWith('.' + vd))) return 'Utilisez un domaine différent du domaine des vitrines';
  for (const k in DOMS) if (DOMS[k] === id) delete DOMS[k];
  if (dom) DOMS[dom] = id; s.plan.domain = dom; saveDoms(); return '';
}
function hostSlug(req) { // la vitrine à afficher selon l'adresse demandée, ou ''
  const h = cleanHost(req.headers.host), vd = cleanHost(CFG.vitDomain);
  let id = DOMS[h], slug = '';
  if (id) { const s = getShop(id); slug = s && s.vslug || ''; }
  else if (vd && h.endsWith('.' + vd)) slug = h.slice(0, -vd.length - 1);
  if (!slug || slug.includes('.')) return '';
  const c = vitShop(slug); return c && can2(c.s, 'adresse') ? slug : '';
}
function vitUrl(req, s) {
  if (!s.vslug) return ''; const pro = can2(s, 'adresse'), vd = cleanHost(CFG.vitDomain);
  if (pro && s.plan.domain) return 'https://' + s.plan.domain;
  if (pro && vd) return 'https://' + s.vslug + '.' + vd;
  return origin(req) + '/v/' + s.vslug;
}

// Compression gzip des pages et scripts (3 fois moins de données sur les forfaits mobiles)
const GZ = new Map(), wantsGz = req => /\bgzip\b/.test(req.headers['accept-encoding'] || '');
function gzFile(f) { const m = fs.statSync(f).mtimeMs, c = GZ.get(f); if (c && c.m === m) return c.b; const b = zlib.gzipSync(fs.readFileSync(f), { level: 9 }); GZ.set(f, { m, b }); return b; }
const STATIC = {
  '/': ['site.html', 'text/html; charset=utf-8'], '/confidentialite': ['confidentialite.html', 'text/html; charset=utf-8'], '/inventoriste': ['inventoriste.html', 'text/html; charset=utf-8'], '/suppression-compte': ['suppression.html', 'text/html; charset=utf-8'],
  '/app': ['index.html', 'text/html; charset=utf-8'], '/app/': ['index.html', 'text/html; charset=utf-8'], '/index.html': ['index.html', 'text/html; charset=utf-8'],
  '/manifest.webmanifest': ['manifest.webmanifest', 'application/manifest+json'], '/sw.js': ['sw.js', 'text/javascript; charset=utf-8'],
  '/icon.svg': ['icon.svg', 'image/svg+xml'], '/icon-192.png': ['icon-192.png', 'image/png'], '/icon-512.png': ['icon-512.png', 'image/png'], '/boutik.mp4': ['boutik.mp4', 'video/mp4'], '/boutik-poster.jpg': ['boutik-poster.jpg', 'image/jpeg']
};
// Vidéos et images du site (dossier public/media) : servies avec cache et lecture partielle
try { const MT = { '.mp4': 'video/mp4', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.png': 'image/png' };
  fs.readdirSync(path.join(PUB, 'media')).forEach(n => { const t = MT[path.extname(n).toLowerCase()]; if (t && /^[a-z0-9._-]+$/i.test(n)) STATIC['/media/' + n] = ['media/' + n, t]; }); } catch (e) {}
// Polices intégrées (l'appli reste belle sans internet)
['manrope-latin-wght-normal.woff2', 'manrope-latin-ext-wght-normal.woff2', 'instrument-serif-latin-400-normal.woff2', 'instrument-serif-latin-ext-400-normal.woff2'].forEach(f => { STATIC['/fonts/' + f] = STATIC['/app/fonts/' + f] = ['fonts/' + f, 'font/woff2']; });

/* ===== Inventoristes vérifiés (annuaire + missions) =====
   Les inventoristes s'inscrivent sur /inventoriste. L'équipe BoutikTak vérifie chaque profil dans la console
   (aucune pièce d'identité n'est stockée : seulement « vérifié, par qui, quand, comment »).
   Une boutique en ligne voit l'annuaire de sa ville, demande une mission ; l'inventoriste accepte depuis son espace ;
   l'appli de la boutique crée alors un accès Inventaire valable le jour de la mission. Après la mission : avis. */
const INV_F = path.join(DATA, '_inventoristes.json');
let INV = (() => { try { return JSON.parse(fs.readFileSync(INV_F, 'utf8')); } catch (e) { return { list: [], missions: [] }; } })();
INV.list = INV.list || []; INV.missions = INV.missions || [];
const INV_DOCS = path.join(DATA, '_invdocs'); try { fs.mkdirSync(INV_DOCS, { recursive: true }); } catch (e) {}
const invReq = () => { const c = CFG.invVerif || {}; return { id: c.id === true, video: c.video === true, keep: [0, 3, 6, 12].includes(+c.keep) ? +c.keep : 0 }; }; /* désactivé par défaut ; keep = mois de conservation après décision (0 = suppression immédiate) */
const INV_CH = new Map(); // codes à dire dans la vidéo : id → { code, exp }
const INV_MIME = { front: 'image/jpeg', back: 'image/jpeg' };
function invDocPut(id, k, buf) { const iv = crypto.randomBytes(12), c = crypto.createCipheriv('aes-256-gcm', SEC, iv), e = Buffer.concat([c.update(buf), c.final()]); fs.writeFileSync(path.join(INV_DOCS, id + '.' + k), Buffer.concat([iv, c.getAuthTag(), e])); }
function invDocGet(id, k) { try { const b = fs.readFileSync(path.join(INV_DOCS, id + '.' + k)), d = crypto.createDecipheriv('aes-256-gcm', SEC, b.subarray(0, 12)); d.setAuthTag(b.subarray(12, 28)); return Buffer.concat([d.update(b.subarray(28)), d.final()]); } catch (e) { return null; } }
function invDocsDel(x, why) { ['front', 'back', 'video'].forEach(k => { try { const f = path.join(INV_DOCS, x.id + '.' + k); if (fs.existsSync(f)) { const n = fs.statSync(f).size; fs.writeFileSync(f, crypto.randomBytes(Math.min(n, 1 << 20))); fs.unlinkSync(f); } } catch (e) {} }); if (x.docs) { x.docsDeleted = nowIso(); x.docsWhy = why; delete x.docs; } }
const invData = (u, re, max) => { const m = /^data:([a-z]+\/[a-z0-9.+-]+)(;[^,]*)?;base64,([A-Za-z0-9+/=]+)$/.exec(String(u || '')); if (!m || !re.test(m[1])) return null; const b = Buffer.from(m[3], 'base64'); return b.length > 1000 && b.length <= max ? { mime: m[1], buf: b } : null; };
// Sans décision sous 30 jours : pièce et vidéo effacées quand même
function invPurge() { const K = invReq().keep, now = Date.now(); let ch = false; INV.list.forEach(x => { if (!x.docs) return; const dec = x.docs.decided ? new Date(x.docs.decided).getTime() : 0, old = dec ? now - dec > K * 30.5 * 864e5 : now - new Date(x.docs.at).getTime() > Math.max(30, K * 30.5) * 864e5; if (old) { invDocsDel(x, dec ? `conservation de ${K} mois écoulée` : 'aucune décision sous 30 jours'); ch = true; } }); if (ch) invSave(); }
setTimeout(invPurge, 20000); setInterval(invPurge, 6 * 36e5);
const invSave = () => { try { fs.writeFileSync(INV_F + '.tmp', JSON.stringify(INV)); fs.renameSync(INV_F + '.tmp', INV_F); } catch (e) {} };
const invTok = t => crypto.createHash('sha256').update('inv:' + String(t || '')).digest('hex');
const invId = () => crypto.randomBytes(6).toString('hex');
const invTxt = (x, n) => String(x == null ? '' : x).replace(/[<>]/g, '').trim().slice(0, n);
const invDigits = x => String(x || '').replace(/\D/g, '').slice(0, 15);
const invNorm = x => String(x || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
const invByTok = t => t && INV.list.find(x => x.tok === invTok(t));
const invStars = x => { const r = x.reviews || []; return r.length ? Math.round(r.reduce((a, y) => a + y.stars, 0) / r.length * 10) / 10 : 0; };
const invDone = x => INV.missions.filter(m => m.inv === x.id && m.status === 'terminée').length;
const invShort = n => { const p = String(n || '').trim().split(/\s+/); return p[0] + (p[1] ? ' ' + p[1][0].toUpperCase() + '.' : ''); };
const invToday = () => { const d = new Date(Date.now() + 0); return d.toISOString().slice(0, 10); };
function invCard(x) { return { id: x.id, name: invShort(x.name), ville: x.ville, quartier: x.quartier, photo: x.photo || '', bio: x.bio || '', exp: x.exp || '', since: (x.verifiedAt || x.created || '').slice(0, 10), missions: invDone(x), stars: invStars(x), nrev: (x.reviews || []).length, reviews: (x.reviews || []).slice(-3).reverse().map(r => ({ stars: r.stars, text: r.text, at: (r.at || '').slice(0, 10) })) }; }
function invShopOf(b) { const s = getShop(String(b.shop || '')); return s && same(s.key, b.key) ? s : null; }
function invShopName(s) { try { return (stats(s).shopName || s.name || 'Boutique'); } catch (e) { return s.name || 'Boutique'; } }
function invMissionOut(m, forShop) {
  const x = INV.list.find(y => y.id === m.inv) || {}, o = { id: m.id, date: m.date, heure: m.heure, msg: m.msg, status: m.status, at: m.at, answeredAt: m.answeredAt, doneAt: m.doneAt, reviewed: !!m.review };
  if (forShop) Object.assign(o, { inv: m.inv, invName: invShort(x.name), invPhoto: x.photo || '', invPhone: x.phone || '', hasCode: !!m.code, stars: invStars(x) });
  return o;
}
async function invRoute(req, res, p) {
  const ip = ipOf(req);
  if (req.method === 'POST' && p === '/api/inv/challenge') {
    if (limited('invch:' + ip, 30, 36e5)) return json(res, 429, { error: 'Trop d\'essais, réessayez plus tard' });
    const id = crypto.randomBytes(8).toString('hex'), code = String(crypto.randomInt(100, 1000)).split('').join(' ');
    INV_CH.set(id, { code, exp: Date.now() + 20 * 6e4 }); for (const [k, v] of INV_CH) if (v.exp < Date.now()) INV_CH.delete(k);
    return json(res, 200, { id, code });
  }
  if (req.method === 'POST' && p === '/api/inv/register') {
    if (limited('invreg:' + ip, 5, 36e5)) return json(res, 429, { error: 'Trop d\'inscriptions depuis cette connexion. Réessayez dans une heure.' });
    let b; try { b = await readBody(req, 9e6); } catch (e) { return json(res, 413, { error: 'Fichiers trop lourds : reprenez les photos ou la vidéo' }); }
    const name = invTxt(b.name, 60), phone = invDigits(b.phone), momo = invDigits(b.momo), ville = invTxt(b.ville, 40), quartier = invTxt(b.quartier, 60);
    if (name.split(/\s+/).length < 2) return json(res, 400, { error: 'Indiquez votre prénom et votre nom' });
    if (phone.length < 8) return json(res, 400, { error: 'Numéro de téléphone invalide' });
    if (momo.length < 8) return json(res, 400, { error: 'Numéro Mobile Money invalide' });
    if (!ville || !quartier) return json(res, 400, { error: 'Ville et quartier ?' });
    if (!b.consent) return json(res, 400, { error: 'Vous devez accepter les conditions' });
    const photo = typeof b.photo === 'string' && /^data:image\/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$/.test(b.photo) && b.photo.length < 150000 ? b.photo : '';
    if (!photo) return json(res, 400, { error: 'Ajoutez une photo de votre visage' });
    if (INV.list.some(x => x.phone === phone && x.status !== 'refusé')) return json(res, 409, { error: 'Ce numéro a déjà un profil. Ouvrez votre espace avec le lien reçu à l\'inscription, ou contactez BoutikTak.' });
    const front = invData(b.idFront, /^image\/(jpeg|png|webp)$/, 2e6), back = invData(b.idBack, /^image\/(jpeg|png|webp)$/, 2e6), video = invData(b.video, /^video\/(webm|mp4|quicktime|3gpp)$/, 6e6);
    const RQ = invReq();
    if (RQ.id && (!front || !back)) return json(res, 400, { error: 'Ajoutez les photos du recto et du verso de votre pièce d\'identité' });
    if (RQ.video && !video) return json(res, 400, { error: 'Enregistrez la vidéo selfie' });
    const ch = video ? INV_CH.get(String(b.cid || '')) : null; if (video && (!ch || ch.exp < Date.now())) return json(res, 400, { error: 'Le code de la vidéo a expiré : refaites la vidéo' }); if (ch) INV_CH.delete(String(b.cid));
    const t = crypto.randomBytes(18).toString('hex');
    const x = { id: invId(), name, phone, momo, momoOp: invTxt(b.momoOp, 20), ville, quartier, bio: invTxt(b.bio, 300), exp: invTxt(b.exp, 40), photo, status: 'en attente', created: nowIso(), tok: invTok(t), reviews: [], ip };
    if (front || back || video) { if (front) invDocPut(x.id, 'front', front.buf); if (back) invDocPut(x.id, 'back', back.buf); if (video) invDocPut(x.id, 'video', video.buf);
      x.docs = { at: nowIso(), code: ch ? ch.code : '', idType: front ? invTxt(b.idType, 30) : '', front: front ? front.mime : '', back: back ? back.mime : '', video: video ? video.mime : '', size: [front, back, video].reduce((a, y) => a + (y ? y.buf.length : 0), 0) }; }
    INV.list.push(x); invSave(); return json(res, 200, { ok: true, token: t, id: x.id });
  }
  if (req.method === 'POST' && p === '/api/inv/me') {
    const b = await readBody(req, 1e4), x = invByTok(b.t); if (!x) return json(res, 404, { error: 'Espace introuvable' });
    const L = INV.missions.filter(m => m.inv === x.id).sort((a, c) => (c.at || '').localeCompare(a.at || '')).slice(0, 40).map(m => {
      const s = getShop(m.shop), st = s ? shopPrefs(s).st : {}, o = invMissionOut(m); o.shopName = m.shopName; o.shopPlace = m.shopPlace || '';
      if (m.status === 'acceptée') { o.shopPhone = invDigits(st.ownerPhone || ''); if (m.code && Math.abs(new Date(m.date) - new Date(invToday())) <= 864e5) o.code = unseal(m.code); }
      return o; });
    return json(res, 200, { me: { id: x.id, name: x.name, ville: x.ville, quartier: x.quartier, photo: x.photo, status: x.status, note: x.status === 'refusé' || x.status === 'suspendu' ? (x.pubNote || '') : '', stars: invStars(x), nrev: (x.reviews || []).length, missions: invDone(x) }, missions: L });
  }
  if (req.method === 'POST' && p === '/api/inv/answer') {
    const b = await readBody(req, 1e4), x = invByTok(b.t); if (!x) return json(res, 404, { error: 'Espace introuvable' });
    if (x.status !== 'vérifié') return json(res, 403, { error: 'Votre profil n\'est pas encore vérifié' });
    const m = INV.missions.find(y => y.id === String(b.id || '') && y.inv === x.id); if (!m || m.status !== 'demandée') return json(res, 400, { error: 'Cette demande n\'est plus en attente' });
    m.status = b.accept ? 'acceptée' : 'refusée'; m.answeredAt = nowIso(); invSave(); return json(res, 200, { ok: true });
  }
  // ---- côté boutique (clé de synchronisation)
  if (req.method === 'POST' && /^\/api\/inv\/(list|request|missions|code|done|review|cancel)$/.test(p)) {
    const b = await readBody(req, 2e4), s = invShopOf(b); if (!s) return json(res, 403, { error: 'Mettez d\'abord la boutique en ligne' });
    const sid = String(b.shop), act = p.split('/').pop();
    if (act === 'list') {
      const V = INV.list.filter(x => x.status === 'vérifié'), q = invNorm(b.ville), here = q ? V.filter(x => invNorm(x.ville).includes(q) || q.includes(invNorm(x.ville))) : V;
      const L = (here.length ? here : V).map(invCard).sort((a, c) => c.stars - a.stars || c.missions - a.missions);
      return json(res, 200, { list: L, local: !!here.length });
    }
    if (act === 'request') {
      if (limited('invreq:' + sid, 20, 864e5)) return json(res, 429, { error: 'Trop de demandes aujourd\'hui' });
      const x = INV.list.find(y => y.id === String(b.inv || '') && y.status === 'vérifié'); if (!x) return json(res, 404, { error: 'Inventoriste introuvable' });
      const date = /^\d{4}-\d{2}-\d{2}$/.test(b.date || '') ? b.date : ''; if (!date || date < invToday()) return json(res, 400, { error: 'Choisissez une date à venir' });
      if (INV.missions.filter(m => m.shop === sid && ['demandée', 'acceptée'].includes(m.status)).length >= 5) return json(res, 400, { error: 'Vous avez déjà 5 missions en cours' });
      const m = { id: invId(), inv: x.id, shop: sid, shopName: invTxt(b.shopName || invShopName(s), 60), shopPlace: invTxt(b.place, 80), date, heure: invTxt(b.heure, 10), msg: invTxt(b.msg, 300), status: 'demandée', at: nowIso() };
      INV.missions.push(m); invSave(); return json(res, 200, { ok: true, mission: invMissionOut(m, true) });
    }
    const m = INV.missions.find(y => y.id === String(b.id || '') && y.shop === sid);
    if (act === 'missions') return json(res, 200, { list: INV.missions.filter(y => y.shop === sid).sort((a, c) => (c.at || '').localeCompare(a.at || '')).slice(0, 30).map(y => invMissionOut(y, true)) });
    if (!m) return json(res, 404, { error: 'Mission introuvable' });
    if (act === 'code') { if (m.status !== 'acceptée') return json(res, 400, { error: 'Mission pas acceptée' }); const c = String(b.code || ''); if (!/^\d{6}$/.test(c)) return json(res, 400, { error: 'Code invalide' }); m.code = seal(c); invSave(); return json(res, 200, { ok: true }); }
    if (act === 'cancel') { if (!['demandée', 'acceptée'].includes(m.status)) return json(res, 400, { error: 'Impossible' }); m.status = 'annulée'; delete m.code; invSave(); return json(res, 200, { ok: true }); }
    if (act === 'done') { if (m.status !== 'acceptée') return json(res, 400, { error: 'Mission pas acceptée' }); m.status = 'terminée'; m.doneAt = nowIso(); delete m.code; invSave(); return json(res, 200, { ok: true }); }
    if (act === 'review') {
      if (m.status !== 'terminée') return json(res, 400, { error: 'Terminez d\'abord la mission' }); if (m.review) return json(res, 400, { error: 'Avis déjà donné' });
      const stars = Math.min(5, Math.max(1, Math.round(+b.stars || 0))); if (!stars) return json(res, 400, { error: 'Note ?' });
      const x = INV.list.find(y => y.id === m.inv); if (!x) return json(res, 404, { error: 'Inventoriste introuvable' });
      const r = { stars, text: invTxt(b.text, 300), at: nowIso(), mission: m.id, shop: sid, shopName: m.shopName }; (x.reviews = x.reviews || []).push(r); m.review = stars; invSave(); return json(res, 200, { ok: true });
    }
  }
  return null;
}
async function invAdmin(req, res, p, who, deny) {
  if (req.method === 'GET' && p === '/api/admin/inv') {
    if (!can(who, 'shops')) return deny();
    return json(res, 200, { list: INV.list.slice().sort((a, c) => (a.status === 'en attente' ? 0 : 1) - (c.status === 'en attente' ? 0 : 1) || (c.created || '').localeCompare(a.created || '')).map(x => ({ id: x.id, name: x.name, phone: x.phone, momo: x.momo, momoOp: x.momoOp, ville: x.ville, quartier: x.quartier, bio: x.bio, exp: x.exp, photo: x.photo, status: x.status, created: x.created, docs: x.docs ? { at: x.docs.at, code: x.docs.code, idType: x.docs.idType, front: !!x.docs.front, back: !!x.docs.back, video: !!x.docs.video, decided: x.docs.decided || '' } : null, docsDeleted: x.docsDeleted || '', docsWhy: x.docsWhy || '', check: x.check || '', pubNote: x.pubNote || '', verifiedBy: x.verifiedBy || '', verifiedAt: x.verifiedAt || '', stars: invStars(x), nrev: (x.reviews || []).length, reviews: (x.reviews || []).slice(-5).reverse(), missions: invDone(x), open: INV.missions.filter(m => m.inv === x.id && ['demandée', 'acceptée'].includes(m.status)).length })) });
  }
  if (req.method === 'GET' && p === '/api/admin/inv/doc') {
    if (!can(who, 'shops')) return deny();
    const u = new URL(req.url, 'http://x'), x = INV.list.find(y => y.id === u.searchParams.get('id')), k = u.searchParams.get('k');
    if (!x || !x.docs || !['front', 'back', 'video'].includes(k) || !x.docs[k]) return json(res, 404, { error: 'Document supprimé ou introuvable' });
    const buf = invDocGet(x.id, k); if (!buf) return json(res, 404, { error: 'Document illisible' });
    if (k === 'front') audit(who, 'Pièce d\'identité consultée', x.name, '');
    res.writeHead(200, { 'Content-Type': x.docs[k] || 'application/octet-stream', 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff', 'Content-Length': buf.length }); res.end(buf); return true;
  }
  if (req.method === 'POST' && p === '/api/admin/inv/set') {
    if (!can(who, 'shops')) return deny();
    const b = await readBody(req, 1e4), x = INV.list.find(y => y.id === String(b.id || '')); if (!x) return json(res, 404, { error: 'Profil introuvable' });
    const st = ['vérifié', 'refusé', 'suspendu', 'en attente'].includes(b.status) ? b.status : x.status;
    if (st === 'vérifié' && !invTxt(b.check, 200)) return json(res, 400, { error: 'Notez comment l\'identité a été vérifiée (ex : CNI vue en appel vidéo, 4 derniers chiffres)' });
    x.status = st; if (b.check !== undefined) x.check = invTxt(b.check, 200); if (b.pubNote !== undefined) x.pubNote = invTxt(b.pubNote, 200);
    if (st === 'vérifié') { x.verifiedBy = who.name || who.login; x.verifiedAt = nowIso(); }
    if (st === 'vérifié' || st === 'refusé') { if (invReq().keep && x.docs) x.docs.decided = nowIso(); else invDocsDel(x, 'décision : ' + st); }
    if (st !== 'vérifié') INV.missions.filter(m => m.inv === x.id && m.status === 'demandée').forEach(m => { m.status = 'annulée'; });
    invSave(); audit(who, 'Inventoriste : ' + st, x.name, x.check || ''); return json(res, 200, { ok: true });
  }
  return null;
}

http.createServer(async (req, res) => {
  try {
    const u = new URL(req.url, 'http://local'), ip = ipOf(req); let p = u.pathname;
    // Console : seulement à son adresse secrète ; /admin et /api/admin répondent « introuvable »
    if (p.startsWith('/api/admin') || p === '/admin.html') return json(res, 404, { error: 'introuvable' });
    // Page de santé pour la surveillance (UptimeRobot…) : 200 si le serveur écrit bien ses données, 503 sinon. Aucune donnée de boutique.
    if (p === '/healthz') { let w = false; try { const f = path.join(DATA, '.healthz'); fs.writeFileSync(f, String(Date.now())); w = true; } catch (e) {} const b = backupList()[0], age = b ? Math.round((Date.now() - fs.statSync(path.join(BK_DIR, b.name)).mtimeMs) / 36e5) : null;
      return json(res, w ? 200 : 503, { ok: w, up: Math.round(process.uptime()), shops: allShopIds().length, backupH: age, disk: !(process.env.RENDER && !process.env.DATA_DIR) }); }
    if (p.startsWith(ADMIN_PATH + '/api/')) p = '/api/admin/' + p.slice(ADMIN_PATH.length + 5);
    const og = req.headers.origin; CORS = null;
    if (og && APP_ORIGINS.has(og) && /^\/api\/(ping|register|sync|public|assistant|promo|count|delete|delete-request|push\/subscribe|push\/unsubscribe|push\/test|pair\/start|pair\/claim|vitrine\/ack|sub\/pay|sub\/pay\/check|wave\/merchant|preq|preq\/close|inv\/[a-z]+)$/.test(p)) CORS = { 'Access-Control-Allow-Origin': og, 'Access-Control-Allow-Methods': 'GET, POST, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type', 'Access-Control-Max-Age': '86400', 'Vary': 'Origin' };
    if (req.method === 'OPTIONS') { res.writeHead(CORS ? 204 : 403, CORS || {}); return res.end(); }
    if (p.startsWith('/api/inv/')) { const r = await invRoute(req, res, p); if (r !== null) return; }
    if (req.method === 'GET' && p === '/api/public') return json(res, 200, publicCfg());
    if (req.method === 'GET' && p === '/api/ping') return json(res, 200, { ok: true, app: 'boutik' });

    /* ===== API des téléphones ===== */
    if (req.method === 'GET' && p === '/api/ref') { if (limited('ref:' + ip, 60, 36e5)) return json(res, 429, { error: 'Trop d\'essais' }); const x = refFind(u.searchParams.get('code')); return json(res, 200, x ? { ok: true, name: x.name, k: x.k, days: refCfg().on && x.k === 'shop' ? refCfg().days : 0 } : { ok: false }); }
    if (req.method === 'POST' && p === '/api/register') {
      if (limited('reg:' + ip, 10, 36e5)) return json(res, 429, { error: 'Trop de créations, réessayez plus tard' });
      const b = await readBody(req, 1e4);
      const id = crypto.randomBytes(8).toString('hex'), key = crypto.randomBytes(16).toString('hex'), t = nowIso();
      const s = { key, name: String(b.name || '').slice(0, 80), created: t, lastSeen: t, seq: 0, recs: {} }; upgrade(s); delete s._newRef; REFS.set(s.ref, id);
      const by = refFind(b.ref); if (by) { s.by = Object.assign(by, { date: t }); if (by.k === 'shop') { const r = getShop(by.id); if (r) { r.refs = r.refs || []; r.refs.unshift({ id, name: s.name, date: t }); dirty.add(by.id); } } }
      shops.set(id, s); dirty.add(id); persist();
      return json(res, 200, { shop: id, key, sub: subState(s) });
    }
    if (req.method === 'POST' && p === '/api/sync') {
      const b = await readBody(req, 40e6);
      const id = String(b.shop || ''), s = getShop(id);
      if (!s) return json(res, 404, { error: 'Boutique inconnue du serveur', lost: true }); // ex. données du serveur effacées : l'appli de la patronne la recrée
      if (!same(s.key, b.key)) return json(res, 403, { error: 'Accès refusé' });
      const sub = subState(s);
      s.lastSeen = nowIso(); if (b.device && String(b.device).length < 40) s.devices[String(b.device)] = { seen: s.lastSeen, ua: String(req.headers['user-agent'] || '').slice(0, 120) };
      if (b.device) (s.push || []).forEach(x => { if (x.device === String(b.device) && x.unread) x.unread = 0; });
      if (b.device && b.pilot && typeof b.pilot === 'object') pilotStore(s, String(b.device).slice(0, 40), b.pilot); // appli ouverte : compteur de l'icône remis à zéro
      dirty.add(id);
      if (sub.blocked) return json(res, 402, { error: 'Abonnement', sub });
      const since = +b.since || 0, mine = new Set(), evts = [], selMax = sub.lim.sellers, rejected = [];
      const actEmp = () => Object.values(s.recs.employees || {}).filter(e => e.r.active !== false && e.r.role !== 'inv').length;
      for (const it of Array.isArray(b.push) ? b.push : []) {
        const c = it && it.c, r = it && it.r;
        if (!COLS.has(c) || !r || typeof r !== 'object' || Array.isArray(r)) continue;
        const rid = c === 'settings' ? 'main' : String(r.id || '');
        if (!rid || rid.length > 64) continue;
        const col = s.recs[c] || (s.recs[c] = {}), ex = col[rid];
        if (c === 'employees' && r.active !== false && !(ex && ex.r.active !== false && ex.r.role === r.role) && (r.role === 'inv' ? !sub.ent.includes('inventaire') : selMax >= 0 && actEmp() >= selMax)) { rejected.push(rid); continue; }
        if (!ex || String(r._u || '') >= String(ex.r._u || '')) { try { if ((s.push || []).length) evts.push(...eventsFor(s, c, r, ex)); } catch (e) {} col[rid] = { r, s: ++s.seq }; mine.add(c + ':' + rid); }
      }
      if (s.recs.settings && s.recs.settings.main) s.name = s.recs.settings.main.r.shopName || s.name;
      const pull = [];
      for (const c in s.recs) for (const rid in s.recs[c]) { const e = s.recs[c][rid]; if (e.s > since && !mine.has(c + ':' + rid)) pull.push({ c, r: e.r }); }
      if (evts.length) { const PR = ['caisse', 'annul', 'momo', 'perte', 'remise', 'stock', 'sur', 'retour', 'horaire'], pr = e => { const i = PR.indexOf(String(e.tag).split('-')[0]); return i < 0 ? 9 : i; }; evts.sort((x, y) => pr(x) - pr(y)); const dev = String(b.device || ''); (evts.length > 4 ? [{ title: `${evts.length} alertes dans « ${s.name || 'la boutique'} »`, body: evts.slice(0, 4).map(e => e.title).join(' · '), tag: 'lot-' + Date.now() }] : evts).forEach(e => notifyShop(id, s, e, dev).catch(() => {})); }
      const vslug = vitSlug(id, s), vorders = (s.vorders || []).filter(o => o.st === 'new');
      const ago = Date.now() - 14 * DAY, vpaid = (s.vorders || []).filter(o => o.paid && Date.parse(o.paid.at) > ago).map(o => ({ id: o.id, no: o.no, sale: o.sale || '', amount: o.paid.amount, tx: o.paid.tx || '', at: o.paid.at }));
      const preqs = Object.values(s.preq || {}).filter(q => Date.parse(q.date) > Date.now() - 60 * DAY).sort((a, b) => b.no - a.no).slice(0, 200);
      return json(res, 200, { seq: s.seq, pull, sub, vslug, vurl: vitUrl(req, s), vorders, vpaid, preqs, yango: yangoOn(), wave: { on: shopWaveOn(s), key: !!(s.wave && s.wave.key), last4: (s.wave || {}).last4 || '', hook: origin(req) + '/api/wave/hook/' + id, cur: shopCur(s) }, waveSub: waveSubOn(), vstats: vslug && can2(s, 'vitStats') ? vitStats(s) : null, rejected });
    }

    if (req.method === 'POST' && p === '/api/push/user') { // changement de personne connectée sur ce téléphone
      const b = await readBody(req, 2e3), id = String(b.shop || ''), s = getShop(id);
      if (!s || !same(s.key, b.key)) return json(res, 403, { error: 'Accès refusé' });
      const dev = String(b.device || '').slice(0, 40), u = String(b.user || '').slice(0, 40); let n = 0;
      (s.push || []).forEach(x => { if (x.device === dev && x.user !== u) { x.user = u; n++; } }); if (n) dirty.add(id);
      return json(res, 200, { ok: true });
    }
    if (req.method === 'POST' && /^\/api\/push\/(subscribe|unsubscribe|test)$/.test(p)) {
      const b = await readBody(req, 2e4), id = String(b.shop || ''), s = getShop(id);
      if (!s || !same(s.key, b.key)) return json(res, 403, { error: 'Accès refusé' });
      const dev = String(b.device || '').slice(0, 40); s.push = s.push || [];
      if (p.endsWith('/unsubscribe')) { s.push = s.push.filter(x => x.device !== dev); dirty.add(id); return json(res, 200, { ok: true }); }
      if (p.endsWith('/test')) { const mine = (s.push || []).filter(x => x.device === dev); const n = mine.length ? (await Promise.all(mine.map(x => sendOne(x, { title: 'BoutikTak : notifications activées', body: b.user && b.user !== 'owner' ? 'Vous recevrez ici les commandes de la vitrine.' : 'Vous recevrez ici les alertes de votre boutique.', tag: 'test' })))).length : 0; return json(res, 200, { ok: true, sent: n }); }
      let sub;
      if (b.fcm) sub = { kind: 'fcm', token: String(b.fcm).slice(0, 400) };
      else if (b.sub && /^https:\/\//.test(b.sub.endpoint || '') && b.sub.keys && b.sub.keys.p256dh && b.sub.keys.auth) sub = { kind: 'web', endpoint: String(b.sub.endpoint).slice(0, 800), keys: { p256dh: String(b.sub.keys.p256dh).slice(0, 200), auth: String(b.sub.keys.auth).slice(0, 100) } };
      else return json(res, 400, { error: 'Abonnement invalide' });
      s.push = s.push.filter(x => x.device !== dev).concat([{ id: crypto.randomBytes(4).toString('hex'), device: dev, user: String(b.user || 'owner').slice(0, 40), created: nowIso(), ...sub }]).slice(-20); dirty.add(id);
      return json(res, 200, { ok: true });
    }
    // Code de connexion à 6 chiffres, valable 10 minutes : plus simple que le long code pour connecter un téléphone ou un ordinateur
    if (req.method === 'POST' && p === '/api/pair/start') {
      const b = await readBody(req, 1e4), id = String(b.shop || ''), s = getShop(id);
      if (!s || !same(s.key, b.key)) return json(res, 403, { error: 'Accès refusé' });
      for (const [c, x] of PAIRS) if (x.shop === id || x.exp < Date.now()) PAIRS.delete(c);
      let c; do { c = String(crypto.randomInt(0, 1e6)).padStart(6, '0'); } while (PAIRS.has(c));
      PAIRS.set(c, { shop: id, exp: Date.now() + 10 * 6e4 }); return json(res, 200, { code: c, ttl: 600 });
    }
    if (req.method === 'POST' && p === '/api/pair/claim') {
      if (limited('pair:' + ip, 10, 10 * 6e4)) return json(res, 429, { error: 'Trop d\'essais, attendez 10 minutes' });
      const b = await readBody(req, 1e4), c = String(b.code || '').replace(/\D/g, ''), x = PAIRS.get(c);
      if (!x || x.exp < Date.now()) return json(res, 404, { error: 'Code incorrect ou expiré' });
      PAIRS.delete(c); const s = getShop(x.shop); if (!s) return json(res, 404, { error: 'Boutique introuvable' });
      return json(res, 200, { shop: x.shop, key: s.key, name: s.name || '' });
    }
    /* Photos des produits : rangées sur disque, à part des ventes (vignette .t.jpg et grande image .b.jpg) */
    if (req.method === 'POST' && (p === '/api/photo/put' || p === '/api/photo/get')) {
      const b = await readBody(req, p.endsWith('put') ? 2e6 : 1e4), id = String(b.shop || ''), s = getShop(id);
      if (!s || !same(s.key, b.key)) return json(res, 403, { error: 'Accès refusé' });
      const dir = path.join(DATA, 'photos', id.replace(/[^a-f0-9]/g, '')), okId = x => /^[a-z0-9]{4,40}$/i.test(String(x || ''));
      if (p.endsWith('put')) {
        if (!okId(b.id)) return json(res, 400, { error: 'Photo invalide' });
        const dec = (d, max) => { const m = /^data:image\/jpeg;base64,([A-Za-z0-9+/=]+)$/.exec(String(d || '')); if (!m) return null; const buf = Buffer.from(m[1], 'base64'); return buf.length && buf.length <= max && buf[0] === 0xff && buf[1] === 0xd8 ? buf : null; };
        const t = dec(b.t, 120e3), big = dec(b.b, 900e3) || t; if (!t) return json(res, 400, { error: 'Photo invalide' });
        fs.mkdirSync(dir, { recursive: true });
        if (fs.readdirSync(dir).length >= 20000) return json(res, 413, { error: 'Trop de photos' });
        fs.writeFileSync(path.join(dir, b.id + '.t.jpg'), t); fs.writeFileSync(path.join(dir, b.id + '.b.jpg'), big);
        return json(res, 200, { ok: true });
      }
      const out = {}, suf = b.big ? '.b.jpg' : '.t.jpg';
      for (const x of (Array.isArray(b.ids) ? b.ids : []).slice(0, b.big ? 1 : 60)) { if (!okId(x)) continue; try { out[x] = 'data:image/jpeg;base64,' + fs.readFileSync(path.join(dir, x + suf)).toString('base64'); } catch (e) {} }
      return json(res, 200, { photos: out });
    }
    if (req.method === 'POST' && p === '/api/delete') {
      if (limited('del:' + ip, 10, 36e5)) return json(res, 429, { error: 'Trop d\'essais, réessayez plus tard' });
      const b = await readBody(req, 1e4); let id = String(b.shop || ''), key = String(b.key || '');
      const m = /^BOUTIK1\|[^|]*\|([a-f0-9]{16})\|([a-f0-9]{32})$/.exec(String(b.code || '').trim()); if (m) { id = m[1]; key = m[2]; }
      const s = getShop(id); if (!s || !same(s.key, key)) return json(res, 403, { error: 'Code incorrect' });
      deleteShop(id, m ? 'page web (code de la boutique)' : 'appli'); return json(res, 200, { ok: true });
    }
    if (req.method === 'POST' && p === '/api/delete-request') {
      if (limited('delreq:' + ip, 5, 36e5)) return json(res, 429, { error: 'Trop de demandes, réessayez plus tard' });
      const b = await readBody(req, 1e4), name = String(b.name || '').trim().slice(0, 80), contact = String(b.contact || '').trim().slice(0, 80);
      if (!name || !contact) return json(res, 400, { error: 'Indiquez le nom de la boutique et un contact' });
      DELS.unshift({ id: crypto.randomBytes(4).toString('hex'), date: nowIso(), name, contact, note: String(b.note || '').slice(0, 500), done: false }); DELS = DELS.slice(0, 500); saveDels();
      return json(res, 200, { ok: true });
    }
    if (req.method === 'POST' && p === '/api/promo') {
      if (limited('promo:' + ip, 20, 36e5)) return json(res, 429, { error: 'Trop d\'essais, réessayez plus tard' });
      const b = await readBody(req, 1e4), x = promoValid(b.code);
      if (!x) return json(res, 404, { error: 'Code promo invalide ou expiré' });
      const id = String(b.shop || ''), s = id && getShop(id);
      if (s && same(s.key, b.key)) { s.plan.promo = x.code; dirty.add(id); return json(res, 200, { ok: true, code: x.code, off: x.off, per: x.per, sub: subState(s) }); }
      return json(res, 200, { ok: true, code: x.code, off: x.off, per: x.per });
    }
    if (req.method === 'POST' && p === '/api/count') {
      if (!AI_KEY) return json(res, 503, { error: 'Comptage par IA non activé' });
      const b = await readBody(req, 9e6);
      const id = String(b.shop || ''), s = getShop(id);
      if (!s || !same(s.key, b.key)) return json(res, 403, { error: 'Accès refusé' });
      if (subState(s).blocked) return json(res, 402, { error: 'Abonnement' });
      if (limited('ai:' + id, AI_DAILY, 864e5)) return json(res, 429, { error: 'Limite du jour atteinte' });
      const b64 = x => { x = String(x || '').replace(/^data:image\/jpeg;base64,/, ''); return x && !/[^A-Za-z0-9+/=]/.test(x) ? x : ''; };
      const img = String(b.image || '').replace(/^data:image\/jpeg;base64,/, '');
      if (!img || img.length > 5e6 || /[^A-Za-z0-9+/=]/.test(img)) return json(res, 400, { error: 'Photo invalide' });
      // Produits : { code, name } ; photos de référence facultatives (petites, 12 au plus)
      const prods = (Array.isArray(b.products) ? b.products : []).slice(0, 120).map(x => typeof x === 'string' ? { code: '', name: x.slice(0, 60) } : { code: String(x.code || '').slice(0, 12), name: String(x.name || '').slice(0, 60) });
      const refs = (Array.isArray(b.refs) ? b.refs : []).slice(0, 12).map(r => ({ code: String(r.code || '').slice(0, 12), name: String(r.name || '').slice(0, 60), data: b64(r.image) })).filter(r => r.data && r.data.length < 4e5);
      const refBlocks = refs.flatMap(r => [{ type: 'text', text: `Photo de référence du produit ${r.code} — ${r.name} :` }, { type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: r.data } }]);
      const list = prods.map(x => (x.code ? x.code + ' — ' : '') + x.name).join(' ; ');
      try {
        const r = await fetch(AI_URL, { method: 'POST', headers: { 'content-type': 'application/json', 'x-api-key': AI_KEY, 'anthropic-version': '2023-06-01' },
          body: JSON.stringify({ model: AI_MODEL, max_tokens: 900, system: 'Tu comptes des articles de magasin sur une photo. Réponds uniquement en JSON valide, sans texte autour : {"total": nombre, "items": [{"code": "code du produit de la liste ou vide", "name": "nom", "count": nombre}], "note": "remarque courte en français"}. Associe chaque article à un produit de la liste quand tu le reconnais (aide-toi des photos de référence), en recopiant son code. Attention aux variantes de taille ou de poids : en cas de doute, laisse le code vide et dis-le dans note. Si des articles sont cachés ou empilés, donne ton estimation et dis-le dans note.',
            messages: [{ role: 'user', content: [...refBlocks, { type: 'text', text: 'Photo à compter :' }, { type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: img } }, { type: 'text', text: 'Produits de la boutique : ' + (list || 'non précisés') + '. Combien d\'articles vois-tu, par produit ?' }] }] }) });
        const j = await r.json().catch(() => ({}));
        if (!r.ok) { console.error('IA comptage', r.status, JSON.stringify(j).slice(0, 300)); return json(res, 502, { error: 'Comptage indisponible' }); }
        const t = (j.content || []).filter(c => c.type === 'text').map(c => c.text).join('');
        let out; try { out = JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1)); } catch (e) { return json(res, 502, { error: 'Réponse illisible, réessayez' }); }
        const codes = new Set(prods.map(x => x.code).filter(Boolean));
        const items = (Array.isArray(out.items) ? out.items : []).slice(0, 80).map(x => ({ code: codes.has(String(x.code || '')) ? String(x.code) : '', name: String(x.name || '').slice(0, 60), count: Math.max(0, Math.round(+x.count || 0)) }));
        s.aiCount = (s.aiCount || 0) + 1; dirty.add(id);
        return json(res, 200, { total: Math.max(0, Math.round(+out.total || items.reduce((a, x) => a + x.count, 0))), items, note: String(out.note || '').slice(0, 300) });
      } catch (e) { return json(res, 502, { error: 'Comptage indisponible' }); }
    }
    const catM = req.method === 'GET' && p.match(/^\/api\/catalogue\/(\d{8,14})$/);
    if (catM) {
      if (limited('cat:' + ip, 300, 36e5)) return json(res, 429, { error: 'Trop de recherches' }); const b = catBest(catM[1]); return json(res, 200, b ? { ok: true, ...b } : { ok: false });
    }
    if (req.method === 'POST' && p === '/api/catalogue') {
      const b = await readBody(req, 2e5), id = String(b.shop || ''), s = getShop(id); if (!s || !same(s.key, b.key)) return json(res, 403, { error: 'Accès refusé' });
      if (limited('catw:' + id, 2000, 864e5)) return json(res, 429, { error: 'Trop d\'envois' });
      const voter = crypto.createHash('sha256').update('cat|' + id).digest('hex').slice(0, 10); let n = 0;
      for (const x of (Array.isArray(b.items) ? b.items : []).slice(0, 300)) { const code = String(x.code || '').replace(/\D/g, ''), name = catClean(x.name).slice(0, 70); if (!/^\d{8,14}$/.test(code) || name.length < 2) continue;
        const e = CATL[code] = CATL[code] || { v: {}, t: nowIso() }; if (Object.keys(e.v).length >= 50 && !e.v[voter]) continue; e.v[voter] = [name, catClean(x.cat).slice(0, 30), catClean(x.unit).slice(0, 10)]; n++; }
      if (n) catDirty = true; return json(res, 200, { ok: true, n });
    }
    // Facture fournisseur prise en photo : l'IA lit les lignes, l'appli les rapproche des produits et la patronne vérifie
    if (req.method === 'POST' && p === '/api/facture') {
      if (!AI_KEY) return json(res, 503, { error: 'Lecture des factures non activée sur ce serveur' });
      const b = await readBody(req, 9e6), id = String(b.shop || ''), s = getShop(id);
      if (!s || !same(s.key, b.key)) return json(res, 403, { error: 'Accès refusé' });
      if (subState(s).blocked) return json(res, 402, { error: 'Abonnement' });
      if (limited('ai:' + id, AI_DAILY, 864e5)) return json(res, 429, { error: 'Limite du jour atteinte' });
      const img = String(b.image || '').replace(/^data:image\/jpeg;base64,/, '');
      if (!img || img.length > 6e6 || /[^A-Za-z0-9+/=]/.test(img)) return json(res, 400, { error: 'Photo invalide' });
      const prods = (Array.isArray(b.products) ? b.products : []).slice(0, 400).map(x => ({ code: String(x.code || '').slice(0, 12), name: String(x.name || '').slice(0, 60) }));
      const sys = 'Tu lis des factures et bons de livraison de fournisseurs (grossistes, Afrique de l\'Ouest). Réponds uniquement en JSON valide, sans texte autour : {"supplier": "nom du fournisseur ou vide", "date": "AAAA-MM-JJ ou vide", "total": nombre ou 0, "lines": [{"name": "désignation telle qu\'écrite", "qty": nombre d\'unités livrées, "unit_price": prix d\'achat d\'une unité ou 0, "total": montant de la ligne ou 0, "code": "code du produit de la boutique s\'il correspond sans doute possible, sinon vide", "pack": "carton/paquet/sac si la quantité est en lots, sinon vide", "per_pack": nombre d\'unités par lot ou 0}], "note": "ce qui est illisible, ou vide"}. Les montants sont des nombres sans espaces ni devise. Ne devine jamais une ligne illisible : mets-la dans note.';
      try {
        const r = await fetch(AI_URL, { method: 'POST', headers: { 'content-type': 'application/json', 'x-api-key': AI_KEY, 'anthropic-version': '2023-06-01' },
          body: JSON.stringify({ model: AI_MODEL, max_tokens: 2500, system: sys, messages: [{ role: 'user', content: [{ type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: img } }, { type: 'text', text: 'Produits de la boutique (code — nom) : ' + (prods.map(x => x.code + ' — ' + x.name).join(' ; ') || 'aucun') }] }] }) });
        const j = await r.json().catch(() => ({}));
        if (!r.ok) { console.error('IA facture', r.status, JSON.stringify(j).slice(0, 300)); return json(res, 502, { error: 'Lecture indisponible' }); }
        const t = (j.content || []).filter(c => c.type === 'text').map(c => c.text).join('');
        let out; try { out = JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1)); } catch (e) { return json(res, 502, { error: 'Facture illisible, reprenez la photo bien à plat' }); }
        const codes = new Set(prods.map(x => x.code).filter(Boolean)), N = x => Math.max(0, Math.round((+String(x == null ? 0 : x).replace(/[^\d.,-]/g, '').replace(',', '.') || 0) * 100) / 100);
        const lines = (Array.isArray(out.lines) ? out.lines : []).slice(0, 120).map(x => ({ name: catClean(x.name).slice(0, 80), qty: N(x.qty), unit_price: N(x.unit_price), total: N(x.total), code: codes.has(String(x.code || '')) ? String(x.code) : '', pack: catClean(x.pack).slice(0, 20), per_pack: Math.round(N(x.per_pack)) })).filter(x => x.name && x.qty > 0);
        s.aiCount = (s.aiCount || 0) + 1; dirty.add(id);
        return json(res, 200, { supplier: catClean(out.supplier).slice(0, 60), date: /^\d{4}-\d{2}-\d{2}$/.test(out.date || '') ? out.date : '', total: N(out.total), lines, note: catClean(out.note).slice(0, 300) });
      } catch (e) { return json(res, 502, { error: 'Lecture indisponible' }); }
    }
    if (req.method === 'GET' && p === '/api/annuaire') { const L = dirList(); return json(res, 200, { list: L, types: DIR_TYPES }); }
    const dirM = (req.method === 'GET' || req.method === 'HEAD') && p.match(/^\/boutiques(?:\/([a-z0-9-]{2,40}))?(?:\/([a-z0-9-]{2,40}))?\/?$/);
    if (dirM) {
      const L = dirList(), ville = dirM[1] || '', qt = dirM[2] || '', ex = x => String(x).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
      const pick = L.filter(x => (!ville || dirSlug(x.ville) === ville) && (!qt || dirSlug(x.quartier) === qt)), lab = qt ? (pick[0] ? pick[0].quartier : qt) : ville ? (pick[0] ? pick[0].ville : ville) : '';
      const title = lab ? `Boutiques à ${lab} · BoutikTak` : 'Les boutiques BoutikTak près de chez vous', desc = `${pick.length} boutique${pick.length > 1 ? 's' : ''}${lab ? ' à ' + lab : ''} : voyez les produits et les prix, commandez sur WhatsApp, livraison dans votre quartier.`;
      const h = fs.readFileSync(path.join(PUB, 'annuaire.html'), 'utf8').replace(/__TITLE__/g, ex(title)).replace(/__DESC__/g, ex(desc)).replace('__DATA__', JSON.stringify({ list: L, ville, quartier: qt }).replace(/</g, '\\u003c'));
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'public, max-age=120', 'X-Content-Type-Options': 'nosniff' }); return res.end(req.method === 'HEAD' ? '' : h);
    }
    if (req.method === 'POST' && p === '/api/assistant') {
      if (!AI_KEY) return json(res, 503, { error: 'Assistant en ligne non activé' });
      const b = await readBody(req, 3e5);
      const id = String(b.shop || ''), s = getShop(id);
      if (!s || !same(s.key, b.key)) return json(res, 403, { error: 'Accès refusé' });
      if (subState(s).blocked) return json(res, 402, { error: 'Abonnement' });
      if (limited('ai:' + id, AI_DAILY, 864e5)) return json(res, 429, { error: 'Limite de questions du jour atteinte' });
      const role = b.role === 'vendeur' ? 'vendeur' : 'proprietaire';
      const q = String(b.question || '').slice(0, 500), ctx = JSON.stringify(b.context || {}).slice(0, 14000);
      if (!q.trim()) return json(res, 400, { error: 'Question vide' });
      try {
        const r = await fetch(AI_URL, { method: 'POST', headers: { 'content-type': 'application/json', 'x-api-key': AI_KEY, 'anthropic-version': '2023-06-01' },
          body: JSON.stringify({ model: AI_MODEL, max_tokens: 600, system: AI_SYSTEM(role), messages: [{ role: 'user', content: `Données de la boutique (JSON) :\n${ctx}\n\nQuestion : ${q}` }] }) });
        const j = await r.json().catch(() => ({}));
        if (!r.ok) { console.error('IA', r.status, JSON.stringify(j).slice(0, 300)); return json(res, 502, { error: 'Assistant indisponible' }); }
        const text = (j.content || []).filter(c => c.type === 'text').map(c => c.text).join('\n').slice(0, 4000);
        s.aiCount = (s.aiCount || 0) + 1; dirty.add(id);
        return json(res, 200, { text });
      } catch (e) { return json(res, 502, { error: 'Assistant indisponible' }); }
    }

    /* ===== API super-admin ===== */
    if (p.startsWith('/api/admin/')) {
      if (!ADMIN_PASSWORD || ADMIN_PASSWORD.length < 10) return json(res, 503, { error: 'Console désactivée : définissez ADMIN_PASSWORD (10 caractères minimum) sur le serveur.' });
      if (req.method === 'POST' && p === '/api/admin/login') {
        const b = await readBody(req, 1e4), login = String(b.login || '').trim().toLowerCase();
        // 6 essais par identifiant et 30 par adresse IP, sur 15 minutes : une équipe dans le même bureau peut se connecter
        if (limited('login:' + ip + ':' + (login || 'admin'), 6, 15 * 6e4) || limited('loginip:' + ip, 30, 15 * 6e4)) return json(res, 429, { error: 'Trop d\'essais. Attendez 15 minutes.' });
        let who = null;
        if ((!login || login === 'admin') && same(b.password || '', ADMIN_PASSWORD)) who = { uid: 'root', login: 'admin', name: 'Super admin', role: 'super' };
        else if (login) { const a = ADMINS.find(x => x.login === login && x.active); if (a && same(hashPw(b.password || '', a.salt), a.hash)) { who = { uid: a.id, login: a.login, name: a.name, role: a.role }; a.last = nowIso(); saveAdmins(); } }
        if (!who) { await new Promise(r => setTimeout(r, 600)); audit({ name: login || 'admin', login, role: '' }, 'Connexion refusée', '', 'IP ' + ip); return json(res, 401, { error: 'Identifiant ou mot de passe incorrect' }); }
        if (tfaOn(who.login)) { if (!b.otp) return json(res, 401, { error: 'Tapez le code à 6 chiffres de votre application d\'authentification', need2fa: true }); if (!totpOk(unseal(TFA[who.login].s), b.otp, who.login)) { audit(who, 'Connexion refusée', '', 'Code de double vérification faux · IP ' + ip); return json(res, 401, { error: 'Code de double vérification incorrect', need2fa: true }); } }
        const t = crypto.randomBytes(24).toString('hex'); sessions.set(t, Object.assign({ exp: Date.now() + 12 * 36e5 }, who));
        const tf = TFA[who.login] = TFA[who.login] || {}; tf.ips = tf.ips || []; const newIp = !tf.ips.includes(ip); if (newIp) { tf.ips = [ip, ...tf.ips].slice(0, 20); tf.alerts = [{ at: nowIso(), ip, ua: String(req.headers['user-agent'] || '').slice(0, 90) }, ...(tf.alerts || [])].slice(0, 10); saveTfa(); }
        audit(who, newIp ? 'Connexion depuis une nouvelle adresse' : 'Connexion', '', 'IP ' + ip);
        return json(res, 200, { token: t, me: { name: who.name, login: who.login, role: who.role, roleLabel: ROLES[who.role].label, can: ROLES[who.role].can } });
      }
      const who = adminWho(req);
      if (!who) return json(res, 401, { error: 'Session expirée' });
      const deny = () => json(res, 403, { error: 'Votre rôle ne permet pas cette action' });
      if (p.startsWith('/api/admin/inv')) { const r = await invAdmin(req, res, p, who, deny); if (r !== null) return; }
      if (req.method === 'POST' && p === '/api/admin/logout') { sessions.delete((req.headers.authorization || '').replace(/^Bearer /, '')); return json(res, 200, { ok: true }); }
      if (req.method === 'GET' && p === '/api/admin/me') return json(res, 200, { name: who.name, login: who.login, role: who.role, roleLabel: ROLES[who.role].label, can: ROLES[who.role].can });
      // Sécurité du compte : double vérification et connexions récentes
      if (req.method === 'GET' && p === '/api/admin/security') { const tf = TFA[who.login] || {}; return json(res, 200, { on: tfaOn(who.login), alerts: (tf.alerts || []).filter(a => Date.now() - Date.parse(a.at) < 14 * DAY), backups: can(who, 'config') ? backupList() : null }); }
      if (req.method === 'POST' && p === '/api/admin/2fa/setup') { const sec = b32enc(crypto.randomBytes(20)); TFA[who.login] = Object.assign(TFA[who.login] || {}, { pend: seal(sec) }); saveTfa(); return json(res, 200, { secret: sec, uri: `otpauth://totp/BoutikTak:${encodeURIComponent(who.login)}?secret=${sec}&issuer=BoutikTak&digits=6&period=30` }); }
      if (req.method === 'POST' && p === '/api/admin/2fa/enable') { const b = await readBody(req, 2e3), tf = TFA[who.login] || {}; if (!tf.pend || !totpOk(unseal(tf.pend), b.otp, who.login)) return json(res, 400, { error: 'Code incorrect : vérifiez l\'heure du téléphone et réessayez' }); tf.s = tf.pend; delete tf.pend; tf.on = true; saveTfa(); audit(who, 'Double vérification activée', ''); return json(res, 200, { on: true }); }
      if (req.method === 'POST' && p === '/api/admin/2fa/disable') { const b = await readBody(req, 2e3), tf = TFA[who.login] || {}; if (tfaOn(who.login) && !totpOk(unseal(tf.s), b.otp, who.login)) return json(res, 400, { error: 'Code incorrect' }); tf.on = false; delete tf.s; saveTfa(); audit(who, 'Double vérification désactivée', ''); return json(res, 200, { on: false }); }
      if (p === '/api/admin/backup' && (req.method === 'GET' || req.method === 'POST')) {
        if (!can(who, 'config')) return deny();
        let n = (u.searchParams.get('name') || '').replace(/[^\w.-]/g, ''); if (req.method === 'POST' || !n) { const r = backupNow(); n = r.name; audit(who, 'Sauvegarde téléchargée', n); }
        const f = path.join(BK_DIR, n); if (!fs.existsSync(f)) return json(res, 404, { error: 'Sauvegarde introuvable' });
        res.writeHead(200, { 'Content-Type': 'application/gzip', 'Content-Disposition': `attachment; filename="${n}"`, 'Cache-Control': 'no-store' }); return fs.createReadStream(f).pipe(res);
      }
      if (req.method === 'GET' && p === '/api/admin/pilot') { if (!can(who, 'shops')) return deny(); return json(res, 200, { list: allShopIds().map(id => { const s = getShop(id); return s ? pilotReport(id, s) : null; }).filter(Boolean).sort((a, b) => b.sales - a.sales) }); }
      if (req.method === 'GET' && p === '/api/admin/shops') {
        if (!can(who, 'shops')) return deny();
        const list = allShopIds().map(id => { const x = shopSummary(id, getShop(id)); if (!can(who, 'money')) { x.pays = []; } return x; });
        const conf = can(who, 'config') ? cfgOut(Object.assign({}, CFG, { siteCur: siteCur() })) : Object.assign({}, CFG, { promos: (CFG.promos || []).map(({ code, active, off, per, until }) => ({ code, active, off, per, until })) });
        conf.plans = plans(); conf.packs = CFG.packs || []; conf.addons = addons(); conf.content = content();
        return json(res, 200, { shops: list, config: conf, trialDays: trialDays(), graceDays: graceDays(), billing: billingOn(), support: SUPPORT, deletions: can(who, 'deletions') ? DELS.slice(0, 100) : [] });
      }
      // Équipe : comptes de la console (super admin seulement)
      if (p === '/api/admin/users' && req.method === 'GET') { if (!can(who, 'users')) return deny(); return json(res, 200, { users: ADMINS.map(publicUser), roles: Object.fromEntries(Object.entries(ROLES).map(([k, r]) => [k, r.label])) }); }
      if (p === '/api/admin/users' && req.method === 'POST') {
        if (!can(who, 'users')) return deny();
        const b = await readBody(req, 1e4), login = String(b.login || '').trim().toLowerCase().replace(/[^a-z0-9._-]/g, '').slice(0, 40), role = ROLES[b.role] ? b.role : 'lecture';
        let a = b.id && ADMINS.find(x => x.id === b.id);
        if (!a) {
          if (!login || login === 'admin') return json(res, 400, { error: 'Identifiant invalide (lettres, chiffres, point ou tiret ; « admin » est réservé)' });
          if (ADMINS.some(x => x.login === login)) return json(res, 400, { error: 'Cet identifiant existe déjà' });
          if (String(b.password || '').length < 10) return json(res, 400, { error: 'Mot de passe : 10 caractères minimum' });
          a = { id: crypto.randomBytes(6).toString('hex'), login, created: nowIso(), active: true }; ADMINS.push(a);
        }
        a.name = String(b.name || a.name || login).trim().slice(0, 60); a.role = role; if ('active' in b) a.active = !!b.active;
        if (b.password) { if (String(b.password).length < 10) return json(res, 400, { error: 'Mot de passe : 10 caractères minimum' }); a.salt = crypto.randomBytes(16).toString('hex'); a.hash = hashPw(b.password, a.salt); }
        if (!a.active || b.password) for (const [t, x] of sessions) if (x.uid === a.id) sessions.delete(t);
        saveAdmins(); audit(who, b.id ? (a.active ? 'Compte modifié' : 'Compte désactivé') : 'Compte créé', a.name, `${a.login} · ${ROLES[a.role].label}${b.password && b.id ? ' · nouveau mot de passe' : ''}`);
        return json(res, 200, { users: ADMINS.map(publicUser) });
      }
      if (p === '/api/admin/users/delete' && req.method === 'POST') {
        if (!can(who, 'users')) return deny();
        const b = await readBody(req, 1e4), a = ADMINS.find(x => x.id === b.id); if (!a) return json(res, 404, { error: 'Compte introuvable' });
        ADMINS = ADMINS.filter(x => x.id !== a.id); for (const [t, x] of sessions) if (x.uid === a.id) sessions.delete(t); saveAdmins(); audit(who, 'Compte supprimé', a.name, a.login);
        return json(res, 200, { users: ADMINS.map(publicUser) });
      }
      if (p === '/api/admin/password' && req.method === 'POST') {
        if (who.uid === 'root') return json(res, 400, { error: 'Le mot de passe principal se change dans Render (ADMIN_PASSWORD)' });
        const b = await readBody(req, 1e4), a = ADMINS.find(x => x.id === who.uid);
        if (!a || !same(hashPw(b.old || '', a.salt), a.hash)) return json(res, 400, { error: 'Mot de passe actuel incorrect' });
        if (String(b.password || '').length < 10) return json(res, 400, { error: 'Nouveau mot de passe : 10 caractères minimum' });
        a.salt = crypto.randomBytes(16).toString('hex'); a.hash = hashPw(b.password, a.salt); saveAdmins(); audit(who, 'Mot de passe changé', a.name, '');
        return json(res, 200, { ok: true });
      }
      if (p === '/api/admin/audit' && req.method === 'GET') { if (!can(who, 'audit')) return deny(); return json(res, 200, { audit: AUDIT.slice(0, 500) }); }
      if (req.method === 'POST' && p === '/api/admin/langs') {
        if (!can(who, 'config')) return deny();
        const b = await readBody(req, 1e5), l = String(b.lang || '').toLowerCase().replace(/[^a-z]/g, '').slice(0, 5); if (!l) return json(res, 400, { error: 'Langue manquante' });
        const t = {}; Object.entries(b.t || {}).slice(0, 300).forEach(([k, v]) => { k = String(k).slice(0, 120); v = String(v || '').trim().slice(0, 160); if (k && v) t[k] = v; });
        CFG.langs = Object.assign({}, CFG.langs || {}, { [l]: t }); saveCfg(); audit(who, 'Traductions modifiées', l, Object.keys(t).length + ' phrase(s)');
        return json(res, 200, { langs: CFG.langs });
      }
      if (req.method === 'POST' && p === '/api/admin/config') {
        if (!can(who, 'config')) return deny();
        const b = await readBody(req, 2e5); CFG.currency = String(b.currency || 'FCFA').slice(0, 8);
        if (b.plans && typeof b.plans === 'object') { const n = x => Math.max(0, Math.round(+x || 0)); CFG.plans = {}; TIERS.forEach(k => { const x = b.plans[k] || {}, d = PLAN_DEF[k]; CFG.plans[k] = { name: String(x.name || d.name).slice(0, 40), desc: String(x.desc || d.desc).slice(0, 300), week: n(x.week), month: n(x.month), year: n(x.year), list: Math.max(n(x.month), n(x.list)) }; });
          CFG.price = CFG.plans.controle.month; CFG.priceList = CFG.plans.controle.list; CFG.priceYear = CFG.plans.controle.year; }
        else { CFG.price = Math.max(0, +b.price || 0); CFG.priceList = Math.max(CFG.price, +b.priceList || 0); CFG.priceYear = Math.max(0, +b.priceYear || CFG.price * 10); CFG.plans = Object.assign({}, CFG.plans, { controle: Object.assign({}, (CFG.plans || {}).controle, { month: CFG.price, list: CFG.priceList, year: CFG.priceYear }) }); }
        if (Array.isArray(b.packs)) CFG.packs = b.packs.slice(0, 20).map((x, i) => ({ id: String(x.id || 'p' + i).replace(/[^\w-]/g, '').slice(0, 20) || 'p' + i, name: String(x.name || '').slice(0, 60), desc: String(x.desc || '').slice(0, 300), price: Math.max(0, +x.price || 0), tier: TIERS.includes(x.tier) ? x.tier : 'controle', months: Math.min(24, Math.max(0, Math.round(+x.months || 0))), active: !!x.active })).filter(x => x.name);
        if (Array.isArray(b.promos)) { const old = new Map((CFG.promos || []).map(x => [x.code, x])); const seen = new Set();
          CFG.promos = b.promos.slice(0, 100).map(x => ({ code: String(x.code || '').trim().toUpperCase().replace(/[^A-Z0-9_-]/g, '').slice(0, 24), off: Math.max(0, +x.off || 0), per: x.per === 'once' ? 'once' : 'mois', active: !!x.active, until: /^\d{4}-\d{2}-\d{2}$/.test(x.until || '') ? x.until : '', max: Math.max(0, +x.max || 0), uses: (old.get(String(x.code || '').trim().toUpperCase()) || {}).uses || 0, note: String(x.note || '').slice(0, 80) }))
            .filter(x => x.code && !seen.has(x.code) && seen.add(x.code)); }
        if (Array.isArray(b.hardware)) CFG.hardware = b.hardware.slice(0, 50).map((h, i) => ({ id: String(h.id || 'h' + i).replace(/[^\w-]/g, '').slice(0, 20) || 'h' + i, name: String(h.name || '').slice(0, 80), price: Math.max(0, +h.price || 0), desc: String(h.desc || '').slice(0, 300), img: /^https:\/\//.test(h.img || '') ? String(h.img).slice(0, 300) : '', active: h.active !== false })).filter(h => h.name);
        const url = x => { x = String(x || '').trim().slice(0, 300); return /^https:\/\//.test(x) ? x : ''; };
        if (b.payTo && typeof b.payTo === 'object') { const t = x => String(x || '').trim().slice(0, 200); CFG.payTo = { wave: url(b.payTo.wave), om: t(b.payTo.om), mtn: t(b.payTo.mtn), moov: t(b.payTo.moov), bank: t(b.payTo.bank) }; }
        if (b.content && typeof b.content === 'object') { const inc = {}; CONTENT_DEF.forEach(([k]) => { const x = (b.content.inc || {})[k] || {}; inc[k] = {}; COLS_T.forEach(t => inc[k][t] = !!x[t]); });
          const sel = {}; ['solo', 'controle', 'extra'].forEach(t => { const v = (b.content.sellers || {})[t]; sel[t] = v === '' || v === null || v === undefined || +v < 0 ? -1 : Math.min(500, Math.round(+v || 0)); });
          CFG.content = { inc, sellers: sel, vitFree: Math.min(5000, Math.max(0, Math.round(+b.content.vitFree || 0))) }; }
        if (b.addons && typeof b.addons === 'object') { const n = x => Math.max(0, Math.round(+x || 0)); CFG.addons = { vitpro: { week: n(b.addons.vitpro?.week), month: n(b.addons.vitpro?.month), year: n(b.addons.vitpro?.year) }, domaine: { setup: n(b.addons.domaine?.setup), year: n(b.addons.domaine?.year) } }; }
        if (b.vitDomain !== undefined) { const d = cleanHost(b.vitDomain); if (d && !/^([a-z0-9-]+\.)+[a-z]{2,}$/.test(d)) return json(res, 400, { error: 'Domaine des vitrines invalide' }); CFG.vitDomain = d; }
        if (b.waveSub && typeof b.waveSub === 'object') { const w = Object.assign({}, CFG.waveSub || {}); w.on = !!b.waveSub.on; const k = String(b.waveSub.key || '').trim(), sc = String(b.waveSub.secret || '').trim();
          if (k) { if (!/^wave_[a-z]{2}_(prod|test|dev)_[\w-]{8,}$/i.test(k) && !/^[\w-]{20,}$/.test(k)) return json(res, 400, { error: 'Clé Wave invalide (elle commence par wave_ci_prod_…)' }); w.key = seal(k); w.last4 = last4(k); }
          if (sc) w.secret = seal(sc); if (b.waveSub.clear) { delete w.key; delete w.secret; delete w.last4; w.on = false; } CFG.waveSub = w; }
        if (b.invVerif && typeof b.invVerif === 'object') CFG.invVerif = { id: !!b.invVerif.id, video: !!b.invVerif.video, keep: [0, 3, 6, 12].includes(+b.invVerif.keep) ? +b.invVerif.keep : 0 };
        if (b.styles && typeof b.styles === 'object') { let c = !!b.styles.classique; const p = !!b.styles.prestige; if (!c && !p) c = true; CFG.styles = { classique: c, prestige: p, def: b.styles.def === 'prestige' ? 'prestige' : 'classique' }; }
        if (b.billing !== undefined) CFG.billing = !!b.billing;
        if (b.trialDays !== undefined) CFG.trialDays = Math.min(365, Math.max(0, Math.round(+b.trialDays || 0)));
        if (b.graceDays !== undefined && b.graceDays !== '') CFG.graceDays = Math.min(90, Math.max(0, Math.round(+b.graceDays || 0)));
        CFG.playUrl = url(b.playUrl); CFG.appStoreUrl = url(b.appStoreUrl);
        if (b.siteCur && typeof b.siteCur === 'object') { const on = (Array.isArray(b.siteCur.on) ? b.siteCur.on : []).filter(k => SITECUR_DEF[k]), rates = {}; Object.keys(SITECUR_DEF).forEach(k => { const x = +String((b.siteCur.rates || {})[k] || '').replace(',', '.'); if (x > 0 && x < 1e9) rates[k] = x; }); CFG.siteCur = { on, rates }; } CFG.whatsapp = String(b.whatsapp || '').replace(/[^\d+]/g, '').slice(0, 20); if (b.supportWa !== undefined) CFG.supportWa = String(b.supportWa || '').replace(/[^\d+]/g, '').slice(0, 20); CFG.email = String(b.email || '').slice(0, 120); CFG.editor = String(b.editor || '').slice(0, 120); saveCfg();
        audit(who, 'Réglages modifiés', '', `prix ${CFG.price} / an ${CFG.priceYear} · ${(CFG.promos || []).length} codes promo · ${(CFG.hardware || []).length} articles`);
        return json(res, 200, { storageWarn: !!process.env.RENDER && !process.env.DATA_DIR, config: cfgOut(Object.assign({}, CFG, { plans: plans(), packs: CFG.packs || [], addons: addons(), content: content(), siteCur: siteCur() })), trialDays: trialDays(), graceDays: graceDays(), billing: billingOn() });
      }
      if (p === '/api/admin/agents' && req.method === 'GET') { if (!can(who, 'shops')) return deny(); return json(res, 200, { agents: agentList().map(agentReport), referral: refCfg() }); }
      if (p === '/api/admin/agents' && req.method === 'POST') {
        if (!can(who, 'config')) return deny(); const b = await readBody(req, 1e4); CFG.agents = CFG.agents || [];
        if (b.referral && typeof b.referral === 'object') { CFG.referral = { on: !!b.referral.on, days: Math.min(120, Math.max(0, Math.round(+b.referral.days || 0))) }; saveCfg(); audit(who, 'Parrainage modifié', '', `${CFG.referral.on ? 'actif' : 'arrêté'} · ${CFG.referral.days} j`); return json(res, 200, { agents: agentList().map(agentReport), referral: refCfg() }); }
        let a = b.id ? CFG.agents.find(x => x.id === b.id) : null; const name = String(b.name || '').trim().slice(0, 60); if (!a && !name) return json(res, 400, { error: 'Nom de l\'agent manquant' });
        if (!a) { let code; do { code = 'AG' + Array.from(crypto.randomBytes(4), x => REF_ABC[x % REF_ABC.length]).join(''); } while (agentList().some(x => x.code === code)); a = { id: crypto.randomBytes(4).toString('hex'), code, created: nowIso(), active: true }; CFG.agents.push(a); }
        if (name) a.name = name; if (b.phone !== undefined) a.phone = String(b.phone || '').slice(0, 30); if (b.pct !== undefined) a.pct = Math.max(0, Math.min(100, +b.pct || 0)); if (b.months !== undefined) a.months = Math.max(1, Math.min(36, Math.round(+b.months || 3))); if (b.active !== undefined) a.active = !!b.active;
        if (a.pct === undefined) a.pct = 30; if (!a.months) a.months = 3; saveCfg(); audit(who, b.id ? 'Agent modifié' : 'Agent ajouté', a.name, `${a.code} · ${a.pct} % pendant ${a.months} mois`);
        return json(res, 200, { agents: agentList().map(agentReport), referral: refCfg() });
      }
      if (p === '/api/admin/agents/pay' && req.method === 'POST') {
        if (!can(who, 'config')) return deny(); const b = await readBody(req, 1e4), a = agentList().find(x => x.id === b.agent); if (!a) return json(res, 404, { error: 'Agent introuvable' });
        if (b.undo) CFG.agentPays = (CFG.agentPays || []).filter(x => x.id !== b.undo); else { const amount = Math.max(0, Math.round(+b.amount || 0)); if (!amount) return json(res, 400, { error: 'Montant manquant' }); (CFG.agentPays = CFG.agentPays || []).unshift({ id: crypto.randomBytes(4).toString('hex'), agent: a.id, amount, date: nowIso(), note: String(b.note || '').slice(0, 120), by: who.name }); }
        saveCfg(); audit(who, b.undo ? 'Commission annulée' : 'Commission versée', a.name, b.undo ? '' : `${+b.amount} ${CFG.currency}`); return json(res, 200, { agents: agentList().map(agentReport), referral: refCfg() });
      }
      if (req.method === 'POST' && p === '/api/admin/deletion-done') { if (!can(who, 'deletions')) return deny(); const b = await readBody(req, 1e4); audit(who, 'Demande de suppression traitée', '', b.id); const x = DELS.find(d => d.id === b.id); if (x) { x.done = true; x.doneAt = nowIso(); saveDels(); } return json(res, 200, { deletions: DELS.slice(0, 100) }); }
      const dm = p.match(/^\/api\/admin\/shop\/([a-f0-9]{16})\/delete$/);
      if (req.method === 'POST' && dm) { if (!can(who, 'delete')) return deny(); const nm = (getShop(dm[1]) || {}).name || dm[1]; audit(who, 'Boutique supprimée', nm, dm[1]); const b = await readBody(req, 1e4); if (b.confirm !== 'SUPPRIMER') return json(res, 400, { error: 'Confirmation manquante' }); if (!deleteShop(dm[1], 'console fournisseur')) return json(res, 404, { error: 'Boutique introuvable' }); if (b.request) { const x = DELS.find(d => d.id === b.request); if (x) { x.done = true; x.doneAt = nowIso(); saveDels(); } } return json(res, 200, { ok: true, deletions: DELS.slice(0, 100) }); }
      const m = p.match(/^\/api\/admin\/shop\/([a-f0-9]{16})\/(extend|suspend|rekey|info|unpay|plan|free|by)$/);
      if (req.method === 'POST' && m) {
        const need = { extend: 'extend', plan: 'plan', info: 'info', rekey: 'rekey', suspend: 'suspend', unpay: 'unpay', free: 'extend' }[m[2]];
        if (!can(who, need)) return deny();
        const s = getShop(m[1]); if (!s) return json(res, 404, { error: 'Boutique introuvable' });
        const b = await readBody(req, 1e5), nm = stats(s).shopName;
        audit(who, { extend: b.trial ? 'Essai prolongé' : 'Paiement enregistré', plan: 'Formule modifiée', info: 'Fiche client modifiée', rekey: 'Nouveau code de connexion', suspend: b.on ? 'Boutique suspendue' : 'Boutique réactivée', free: b.on ? 'Abonnement offert' : 'Abonnement payant rétabli', unpay: 'Paiement supprimé' }[m[2]], nm,
          m[2] === 'extend' ? `${b.pack ? b.pack + ' · ' : ''}${b.months ? b.months + ' mois' : ''}${b.weeks ? b.weeks + ' sem.' : ''}${b.days ? b.days + ' j' : ''}${b.trial ? '' : ' · ' + (+b.amount || 0) + ' ' + CFG.currency + (b.method ? ' · ' + b.method : '')}` : m[2] === 'plan' ? `${(plans()[b.tier] || {}).name || ''} · ${b.cycle === 'an' ? 'annuel' : b.cycle === 'semaine' ? 'hebdomadaire' : 'mensuel'}${b.promo ? ' · ' + b.promo : ''}` : '');
        if (m[2] === 'extend') {
          const months = Math.min(36, Math.max(0, Math.floor(+b.months || 0))), days = Math.min(1100, Math.max(0, +b.days || 0) + Math.min(52, Math.max(0, +b.weeks || 0)) * 7);
          if (!months && !days) return json(res, 400, { error: 'Durée manquante' });
          const base = Math.max(Date.now(), new Date(s.plan.until).getTime()), d = new Date(base);
          if (months) d.setMonth(d.getMonth() + months); if (days) d.setDate(d.getDate() + days);
          s.plan.until = d.toISOString(); s.plan.status = b.trial ? 'essai' : 'actif'; s.plan.suspended = false;
          if (!b.trial) { const pr = promoValid(s.plan.promo); if (pr) { pr.uses = (pr.uses || 0) + 1; saveCfg(); if (pr.per === 'once') s.plan.promo = ''; }
            s.pays.unshift({ id: crypto.randomBytes(4).toString('hex'), date: nowIso(), amount: Math.max(0, +b.amount || 0), months, days, cycle: s.plan.cycle || 'mois', tier: TIERS.includes(s.plan.tier) ? s.plan.tier : 'controle', pack: String(b.pack || '').slice(0, 60), promo: pr ? pr.code : '', method: String(b.method || '').slice(0, 30), note: String(b.note || '').slice(0, 200) }); }
        }
        if (m[2] === 'extend' && !b.trial && (+b.amount || 0) > 0) refReward(m[1], s);
        if (m[2] === 'by') { const c = String(b.code || '').trim(); if (!c) { delete s.by; } else { const x = refFind(c); if (!x || x.id === m[1]) return json(res, 400, { error: 'Code inconnu' }); s.by = Object.assign(x, { date: nowIso(), manual: true }); if (x.k === 'shop') { const r = getShop(x.id); if (r) { r.refs = r.refs || []; if (!r.refs.some(z => z.id === m[1])) r.refs.unshift({ id: m[1], name: stats(s).shopName || s.name, date: s.created }); dirty.add(x.id); } } } }
        if (m[2] === 'plan' && b.vitpro !== undefined) s.plan.vitpro = !!b.vitpro;
        if (m[2] === 'plan' && b.ov && typeof b.ov === 'object') { const keys = new Set(CONTENT_DEF.map(x => x[0])); s.plan.ov = {}; for (const k in b.ov) if (keys.has(k) && ['on', 'off'].includes(b.ov[k])) s.plan.ov[k] = b.ov[k]; }
        if (m[2] === 'plan' && b.domain !== undefined) { const e = setDomain(m[1], s, b.domain); if (e) return json(res, 400, { error: e }); }
        if (m[2] === 'plan') { s.plan.cycle = ['an', 'semaine'].includes(b.cycle) ? b.cycle : 'mois'; if (TIERS.includes(b.tier)) s.plan.tier = b.tier; const c = String(b.promo || '').trim().toUpperCase(); if (c && !promoValid(c)) return json(res, 400, { error: 'Code promo invalide ou expiré' }); s.plan.promo = c; }
        if (m[2] === 'unpay') { s.pays = s.pays.filter(x => x.id !== b.id); }
        if (m[2] === 'suspend') s.plan.suspended = !!b.on;
        if (m[2] === 'free') { s.plan.free = !!b.on; if (!b.on && new Date(s.plan.until).getTime() < Date.now()) s.plan.until = new Date(Date.now() + graceDays() * DAY).toISOString(); }
        if (m[2] === 'info') s.info = { client: String(b.client || '').slice(0, 80), phone: String(b.phone || '').slice(0, 40), city: String(b.city || '').slice(0, 60), note: String(b.note || '').slice(0, 1000) };
        let code = null;
        if (m[2] === 'rekey') { s.key = crypto.randomBytes(16).toString('hex'); s.devices = {}; code = `BOUTIK1|${origin(req)}|${m[1]}|${s.key}`; }
        dirty.add(m[1]); persist();
        return json(res, 200, { shop: shopSummary(m[1], s), code });
      }
      return json(res, 404, { error: 'introuvable' });
    }


    /* ===== Vitrine en ligne (public) ===== */
    let vm;
    const hs = (req.method === 'GET' || req.method === 'HEAD') && (p === '/' || p === '/index.html') ? hostSlug(req) : '';
    if (hs || (req.method === 'GET' || req.method === 'HEAD') && (vm = p.match(/^\/v\/([a-z0-9-]{3,48})\/?$/))) {
      const c = vitShop(hs || vm[1]); let h = fs.readFileSync(path.join(PUB, 'vitrine.html'), 'utf8');
      if (c && req.method === 'GET') try { vitHit(c, req, u, ip); } catch (e) {}
      const d = c ? vitPublic(c) : null, ex = s => String(s).replace(/[&<>"]/g, x => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[x]));
      const it = d && (d.og ? { pic: d.og } : d.items.find(g => g.pic));
      h = h.replace(/__OG_TITLE__/g, ex(d ? d.name : 'Boutique introuvable')).replace(/__OG_DESC__/g, ex(d ? (d.tagline || `${d.items.length} produits · commande en ligne, livraison ${d.city ? 'à ' + d.city : 'rapide'}`) : 'Cette vitrine n\'existe pas ou n\'est plus en ligne.'))
        .replace(/__OG_IMG__/g, it ? `${origin(req)}/v/${d.slug}/p/${it.pic}.jpg?b=1` : `${origin(req)}/icon-512.png`).replace(/__SLUG__/g, d ? d.slug : '').replace(/__BRAND__/g, d && d.brand ? '1' : '');
      const hz = req.method !== 'HEAD' && wantsGz(req) ? zlib.gzipSync(h) : null; res.writeHead(c ? 200 : 404, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-cache', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'strict-origin-when-cross-origin', Vary: 'Accept-Encoding', ...(hz ? { 'Content-Encoding': 'gzip' } : {}) }); return res.end(req.method === 'HEAD' ? '' : (hz || h));
    }
    if ((req.method === 'GET' || req.method === 'HEAD') && (vm = p.match(/^\/p\/([a-f0-9]{10})\/?$/))) {
      const sid0 = PREQ.get(vm[1]), s0 = sid0 && getShop(sid0), q = s0 && (s0.preq || {})[vm[1]], d = q ? preqPublic(s0, q) : null, ex = x => String(x).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
      const h = fs.readFileSync(path.join(PUB, 'pay.html'), 'utf8').replace(/__OG_TITLE__/g, ex(d ? `${d.shop} · ${fmtM(d.amount, d.cur, d.dec)}` : 'Lien de paiement')).replace(/__OG_DESC__/g, ex(d ? (d.label || 'Demande de paiement') + ' · payez en un geste' : 'Ce lien n\'existe pas ou a expiré.')).replace(/__OG_IMG__/g, origin(req) + '/icon-512.png');
      res.writeHead(d ? 200 : 404, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-cache', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', 'X-Robots-Tag': 'noindex' }); return res.end(req.method === 'HEAD' ? '' : h);
    }
    if (req.method === 'GET' && (vm = p.match(/^\/v\/([a-z0-9-]{3,48})\/p\/([a-z0-9]{4,40})\.jpg$/i))) {
      const c = vitShop(vm[1]); if (!c || !vitPicOk(c, vm[2])) return json(res, 404, { error: 'introuvable' });
      const f = path.join(DATA, 'photos', c.id, vm[2] + (u.searchParams.get('b') ? '.b.jpg' : '.t.jpg'));
      if (!fs.existsSync(f)) return json(res, 404, { error: 'introuvable' });
      res.writeHead(200, { 'Content-Type': 'image/jpeg', 'Cache-Control': 'public, max-age=86400', 'X-Content-Type-Options': 'nosniff' }); return fs.createReadStream(f).pipe(res);
    }
    if (req.method === 'GET' && (vm = p.match(/^\/api\/v\/([a-z0-9-]{3,48})$/))) {
      const c = vitShop(vm[1]); if (!c) return json(res, 404, { error: 'Vitrine introuvable' });
      return json(res, 200, vitPublic(c));
    }
    if (req.method === 'GET' && (vm = p.match(/^\/api\/v\/([a-z0-9-]{3,48})\/order\/([a-f0-9]{12})$/))) {
      const c = vitShop(vm[1]), o = c && (c.s.vorders || []).find(x => x.id === vm[2]); if (!o) return json(res, 404, { error: 'Commande introuvable' });
      if (!o.paid) for (const sid in (c.s.wpay || {})) { const w = c.s.wpay[sid]; if (w.kind === 'vo' && w.ref === o.id && w.st === 'pending' && !limited('wv:' + sid, 20, 6e4)) await waveVerify(c.id, sid); }
      return json(res, 200, { id: o.id, no: o.no, st: o.st, date: o.date, total: o.total, promo: o.promo || null, zone: o.zone || '', fee: o.fee === undefined ? null : o.fee, items: o.items.map(i => ({ name: i.name, qty: i.qty, price: i.price })), why: o.why || '', pay: o.pay, paid: o.paid ? { at: o.paid.at, amount: o.paid.amount } : null, waveAuto: shopWaveOn(c.s), yango: o.yango || null });
    }
    if (req.method === 'POST' && (vm = p.match(/^\/api\/v\/([a-z0-9-]{3,48})\/order\/([a-f0-9]{12})\/pay$/))) {
      if (limited('vpay:' + ip, 20, 36e5)) return json(res, 429, { error: 'Trop d\'essais. Réessayez dans un moment.' });
      const c = vitShop(vm[1]), o = c && (c.s.vorders || []).find(x => x.id === vm[2]); if (!o) return json(res, 404, { error: 'Commande introuvable' });
      if (o.paid) return json(res, 409, { error: 'Cette commande est déjà payée.' });
      if (!shopWaveOn(c.s)) return json(res, 409, { error: 'La boutique n\'accepte pas encore le paiement Wave en ligne.' });
      if (!['ok', 'liv'].includes(o.st)) return json(res, 409, { error: 'Attendez que la boutique confirme votre commande.' });
      if (o.zone && (o.fee === null || o.fee === undefined)) return json(res, 409, { error: 'La boutique doit d\'abord confirmer les frais de livraison.' });
      const r = await waveStart(req, c.id, c.s, 'vo', o.id, rmD(o.total + (o.fee || 0), 0), {}, '/v/' + vm[1] + '?o=' + o.id);
      return r.error ? json(res, 502, r) : json(res, 200, { url: r.url });
    }
    // Statistiques par article de la vitrine : fiches ouvertes et ajouts au panier (anonymes, 1 par visiteur et par article grâce au navigateur)
    if (req.method === 'POST' && (vm = p.match(/^\/api\/v\/([a-z0-9-]{3,48})\/ev$/))) {
      const ua = String(req.headers['user-agent'] || ''); if (!ua || BOT_UA.test(ua) || limited('vev:' + ip, 120, 36e5)) return (res.writeHead(204), res.end());
      const c = vitShop(vm[1]); if (!c || !can2(c.s, 'vitStats')) return (res.writeHead(204), res.end()); const b = await readBody(req, 1e3).catch(() => ({})), gid = String(b.g || '').slice(0, 40), k = b.k === 'a' ? 1 : 0;
      const g = gid && vitItems(c.s, c.v).find(x => x.id === gid); if (!g) return (res.writeHead(204), res.end());
      const day = new Date().toISOString().slice(0, 10), D = c.s.vdays || (c.s.vdays = {}), x = D[day] || (D[day] = { v: 0, p: 0, src: {} }), pv = x.pv || (x.pv = {});
      if (!pv[gid] && Object.keys(pv).length >= 400) return (res.writeHead(204), res.end()); const a = pv[gid] || (pv[gid] = [0, 0, '']); a[k]++; a[2] = String(g.name || '').slice(0, 60); dirty.add(c.id);
      return (res.writeHead(204), res.end());
    }
    if (req.method === 'POST' && (vm = p.match(/^\/api\/v\/([a-z0-9-]{3,48})\/promo$/))) {
      if (limited('vpromo:' + ip, 30, 36e5)) return json(res, 429, { error: 'Trop d\'essais. Réessayez plus tard.' });
      const c = vitShop(vm[1]); if (!c) return json(res, 404, { error: 'Vitrine introuvable' }); const b = await readBody(req, 2e3), r = vitPromo(c, b.code, Math.max(0, +b.total || 0));
      return json(res, r.error ? 400 : 200, r);
    }
    if (req.method === 'POST' && (vm = p.match(/^\/api\/v\/([a-z0-9-]{3,48})\/order$/))) {
      if (limited('vord:' + ip, 8, 36e5)) return json(res, 429, { error: 'Trop de commandes envoyées. Réessayez dans un moment ou écrivez à la boutique sur WhatsApp.' });
      const c = vitShop(vm[1]); if (!c) return json(res, 404, { error: 'Vitrine introuvable' });
      const d = vitPublic(c); if (d.closed) return json(res, 409, { error: 'La boutique ne prend pas de commandes en ce moment.' });
      if (limited('vshop:' + c.id, 200, DAY)) return json(res, 429, { error: 'La boutique a reçu beaucoup de commandes aujourd\'hui. Écrivez-lui sur WhatsApp.' });
      const b = await readBody(req, 2e4), T = x => String(x || '').trim(); let name = T(b.name).slice(0, 60), tel = T(b.tel).slice(0, 25), adr = T(b.adr).slice(0, 160); const note = T(b.note).slice(0, 300);
      // Restaurant : livraison, à emporter, sur place, ou depuis la table (QR posé sur la table)
      const mode = d.resto && ['emp', 'place', 'table'].includes(b.mode) ? b.mode : 'liv', table = mode === 'table' ? (d.tables || []).find(x => x === T(b.table)) : '';
      if (d.resto && !d.open) return json(res, 409, { error: `Le restaurant est fermé pour le moment${d.hours ? ` : il ouvre à ${(([h, m]) => +m ? `${+h} h ${m}` : `${+h} h`)(d.hours.o.split(':'))}` : ''}.` });
      if (d.resto && mode !== 'table' && !d.modes[mode]) return json(res, 400, { error: 'Ce mode de commande n\'est pas proposé.' });
      if (mode === 'table') { if (!table) return json(res, 400, { error: 'Table inconnue : scannez de nouveau le QR code posé sur la table.' }); if (limited('vtab:' + c.id + ':' + table, 30, 36e5)) return json(res, 429, { error: 'Beaucoup de commandes pour cette table : appelez la serveuse.' }); name = name || table; adr = table; }
      else if (mode !== 'liv') { adr = mode === 'emp' ? 'À emporter' : 'Sur place'; if (name.length < 2 || tel.replace(/\D/g, '').length < 8) return json(res, 400, { error: 'Indiquez votre nom et votre numéro.' }); }
      else if (name.length < 2 || tel.replace(/\D/g, '').length < 8 || (adr.length < 3 && !ygPt(b.geo))) return json(res, 400, { error: 'Indiquez votre nom, votre numéro et votre quartier (ou partagez votre position).' });
      if (adr.length < 3 && ygPt(b.geo)) adr = 'Position GPS partagée';
      const V = {}; d.items.forEach(g => g.vars.forEach(x => V[x.id] = { ...x, g }));
      const items = []; for (const l of (Array.isArray(b.items) ? b.items : []).slice(0, 40)) {
        const x = V[String(l && l.id || '')], q = Math.floor(+(l && l.qty) || 0); if (q < 1) continue;
        if (!x) return json(res, 409, { error: 'Un article de votre panier n\'est plus disponible. Le panier a été mis à jour.', refresh: true });
        if (q > 99) return json(res, 400, { error: 'Maximum 99 pièces par article : contactez la boutique pour une grosse quantité.' });
        if (q > x.q) return json(res, 409, { error: `Il ne reste que ${x.q} « ${x.g.name}${x.color || x.size ? ' · ' + [x.color, x.size].filter(Boolean).join(' · ') : ''} ».`, refresh: true });
        let extra = 0; const lab = [], O = x.g.opts || [], ch = Array.isArray(l.o) ? l.o : [];
        for (let gi = 0; gi < O.length; gi++) { const k = Number.isInteger(ch[gi]) ? O[gi].ch[ch[gi]] : null; if (!k) { if (O[gi].req) return json(res, 400, { error: `Choisissez « ${O[gi].n} » pour ${x.g.name}.` }); continue; } extra += k.p; lab.push(k.n); }
        const nt = T(l.nt).slice(0, 120);
        items.push({ pid: x.id, name: x.g.name + (x.color || x.size ? ' · ' + [x.color, x.size].filter(Boolean).join(' · ') : '') + (lab.length ? ' · ' + lab.join(', ') : '') + (nt ? ' · « ' + nt + ' »' : ''), price: rmD(x.price + extra, d.dec), qty: q, ...(lab.length || nt ? { opt: [lab.join(', '), nt].filter(Boolean).join(' · ') } : {}) });
      }
      if (!items.length) return json(res, 400, { error: 'Votre panier est vide.' });
      const total = rmD(items.reduce((a, i) => a + i.price * i.qty, 0), d.dec); if (mode !== 'liv') { b.zone = ''; }
      if (d.minOrder && total < d.minOrder) return json(res, 400, { error: `Commande minimum : ${fmtM(d.minOrder, d.currency)}.` });
      let zone = '', fee = null; if (d.zl.length && mode === 'liv') { const z = d.zl.find(x => x.n === T(b.zone)); if (z) { zone = z.n; fee = d.free && total >= d.free ? 0 : z.f; } else if (d.other && b.zone === '*autre') zone = 'Autre quartier'; else return json(res, 400, { error: 'Choisissez votre quartier.' }); }
      let promo = null; if (b.promo) { const r = vitPromo(c, b.promo, total); if (r.error) return json(res, 400, { error: r.error, promo: true }); promo = { code: r.code, off: r.off }; }
      const s = c.s; s.vorders = s.vorders || []; s.vno = (s.vno || 0) + 1;
      const geo = ygPt(b.geo), o = { ...(geo ? { geo: { lat: geo[1], lon: geo[0] } } : {}), id: crypto.randomBytes(6).toString('hex'), no: 'W' + s.vno, date: nowIso(), items, sub: total, total: rmD(total - (promo ? promo.off : 0), d.dec), promo, zone, fee, name, tel, adr, note, pay: mode !== 'table' && b.pay === 'wave' && (d.wave || d.waveAuto) ? 'wave' : 'livraison', st: 'new', ...(d.resto ? { mode } : {}), ...(table ? { table } : {}) };
      s.vorders.unshift(o); s.vorders = s.vorders.filter((x, i) => i < 300 && (x.st === 'new' || Date.now() - Date.parse(x.date) < 60 * DAY)); dirty.add(c.id);
      VPEND.add(c.id);
      notifyShop(c.id, s, { aud: 'vit', url: '/app/#commandes', tag: 'vo-' + o.id, title: table ? `${table} · nouvelle commande` : `Nouvelle commande en ligne · ${fmtM(total, d.currency)}`, body: table ? items.map(i => i.qty + ' × ' + i.name).join(', ').slice(0, 160) : `${name} · ${items.reduce((a, i) => a + i.qty, 0)} article(s) · ${mode === 'emp' ? 'À emporter' : mode === 'place' ? 'Sur place' : (zone ? zone + ' · ' : '') + adr}`, url: table ? '/app/#tables' : '/app/#livraisons', tag: 'vitrine-' + o.id }).catch(() => {});
      return json(res, 200, { id: o.id, no: o.no, total, zone, fee, st: o.st });
    }
    if (req.method === 'POST' && p === '/api/vitrine/claim') { // « Je m'en occupe » : une seule personne par commande
      const b = await readBody(req, 4e3), id = String(b.shop || ''), s = getShop(id);
      if (!s || !same(s.key, b.key)) return json(res, 403, { error: 'Accès refusé' });
      const o = (s.vorders || []).find(x => x.id === String(b.id || '')); if (!o) return json(res, 404, { error: 'Commande introuvable' });
      if (o.st !== 'new') return json(res, 409, { error: 'Commande déjà traitée', order: o });
      const u = String(b.user || '').slice(0, 40), nm = String(b.name || '').slice(0, 40);
      if (b.release) { if (o.claim && (o.claim.user === u || u === 'owner')) { delete o.claim; dirty.add(id); } return json(res, 200, { order: o }); }
      if (o.claim && o.claim.user !== u && !b.force) return json(res, 409, { error: `Déjà prise par ${o.claim.name}`, order: o });
      o.claim = { user: u, name: nm, at: nowIso() }; dirty.add(id);
      return json(res, 200, { order: o });
    }
    if (req.method === 'POST' && p === '/api/vitrine/pending') { // interrogé toutes les quelques secondes par les téléphones de l'équipe vitrine
      const b = await readBody(req, 2e3), id = String(b.shop || ''), s = getShop(id);
      if (!s || !same(s.key, b.key)) return json(res, 403, { error: 'Accès refusé' });
      return json(res, 200, { vorders: (s.vorders || []).filter(o => o.st === 'new') });
    }
    if (req.method === 'POST' && p === '/api/vitrine/ack') {
      const b = await readBody(req, 1e4), id = String(b.shop || ''), s = getShop(id);
      if (!s || !same(s.key, b.key)) return json(res, 403, { error: 'Accès refusé' });
      const o = (s.vorders || []).find(x => x.id === String(b.id || '')); if (!o) return json(res, 404, { error: 'Commande introuvable' });
      if (b.st === 'liv' && o.st === 'ok') { o.st = 'liv'; o.done = nowIso(); dirty.add(id); }
      else if (o.st === 'new') { if (b.st === 'ok' && (o.fee === null || o.fee === undefined) && o.zone && +b.fee >= 0 && b.fee !== '' && b.fee !== undefined && b.fee !== null) o.fee = Math.min(1e6, rmD(+b.fee, 2)); o.st = b.st === 'ok' ? 'ok' : 'no'; o.why = String(b.why || '').slice(0, 160); o.sale = String(b.sale || '').slice(0, 20); o.done = nowIso(); dirty.add(id); }
      return json(res, 200, { ok: true, st: o.st });
    }

    /* ===== Paiements en ligne ===== */
    const shopAuth = async (lim) => { const b = await readBody(req, lim || 2e4), id = String(b.shop || ''), s = getShop(id); return s && same(s.key, b.key) ? { b, id, s } : null; };
    // Coursiers Yango : prix, commande, suivi, annulation (la boutique règle son point de départ dans l'appli)
    if (req.method === 'POST' && p.startsWith('/api/yango/')) {
      const a = await shopAuth(); if (!a) return json(res, 403, { error: 'Accès refusé' });
      const { b, id, s } = a, act = p.slice(11);
      if (act === 'status') return json(res, 200, { on: yangoOn() });
      if (!yangoOn()) return json(res, 409, { error: 'Les coursiers Yango ne sont pas encore activés sur ce serveur.' });
      if (limited('yg:' + id, 40, 6e4)) return json(res, 429, { error: 'Trop de demandes, réessayez dans une minute' });
      const T = (x, n) => String(x || '').trim().slice(0, n);
      try {
        if (act === 'price' || act === 'order') {
          const from = ygPt(b.from), to = ygPt(b.to); if (!from) return json(res, 400, { error: 'Réglez d\'abord la position de la boutique (Réglages › Coursiers Yango).' }); if (!to) return json(res, 400, { error: 'Position du client manquante.' });
          if (act === 'price') { const j = await yangoApi('check-price', { items: [{ quantity: 1 }], route_points: [{ coordinates: from, fullname: T(b.from.addr, 200) || 'Boutique' }, { coordinates: to, fullname: T(b.to.addr, 200) || 'Client' }], requirements: { taxi_class: YANGO_CLASS }, skip_door_to_door: false });
            return json(res, 200, { price: j.price, cur: (j.currency_rules || {}).code || '', eta: j.eta || null, km: j.distance_meters ? Math.round(j.distance_meters / 100) / 10 : null }); }
          const rid = T(b.ref, 60) || crypto.randomBytes(8).toString('hex'), cur = T(b.cur, 6) || 'XOF', lines = (Array.isArray(b.items) ? b.items : []).slice(0, 30);
          const body = { items: (lines.length ? lines : [{ name: 'Commande', qty: 1, price: 0 }]).map(i => ({ title: T(i.name, 100) || 'Article', quantity: Math.max(1, Math.round(+i.qty || 1)), cost_value: String(Math.max(0, +i.price || 0)), cost_currency: cur, pickup_point: 1, dropoff_point: 2 })),
            route_points: [{ point_id: 1, visit_order: 1, type: 'source', address: { fullname: T(b.from.addr, 200) || 'Boutique', coordinates: from, comment: T(b.from.note, 300) }, contact: { name: T(b.from.name, 60) || 'Boutique', phone: T(b.from.phone, 25) } },
              { point_id: 2, visit_order: 2, type: 'destination', address: { fullname: T(b.to.addr, 200) || 'Client', coordinates: to, comment: T(b.to.note, 300) }, contact: { name: T(b.to.name, 60) || 'Client', phone: T(b.to.phone, 25) } }],
            client_requirements: { taxi_class: YANGO_CLASS }, comment: T(b.comment, 300) };
          const c = await yangoApi('claims/create', body, { request_id: rid });
          let info = c; for (let k = 0; k < 8 && info.status !== 'ready_for_approval' && !/failed|cancel/.test(info.status || ''); k++) { await new Promise(r => setTimeout(r, 1500)); info = await yangoApi('claims/info', {}, { claim_id: c.id }); }
          if (info.status !== 'ready_for_approval') return json(res, 409, { error: 'Yango n\'a pas pu estimer la course (' + (YG_ST[info.status] || info.status) + ').', ...ygInfoOut(info) });
          const acc = await yangoApi('claims/accept', { version: info.version || 1 }, { claim_id: c.id });
          s.yango = s.yango || {}; s.yango[c.id] = { sale: T(b.sale, 40), web: T(b.web, 20), at: nowIso() }; const ks = Object.keys(s.yango); if (ks.length > 300) delete s.yango[ks[0]];
          if (b.web) { const o = (s.vorders || []).find(x => x.id === String(b.web)); if (o) o.yango = { st: acc.status || 'accepted', label: YG_ST[acc.status] || 'Confirmée' }; } dirty.add(id);
          return json(res, 200, { ...ygInfoOut({ ...info, status: acc.status || 'accepted' }) });
        }
        const claim = T(b.claim, 64); if (!s.yango || !s.yango[claim]) return json(res, 404, { error: 'Course inconnue' });
        if (act === 'info') { const j = ygInfoOut(await yangoApi('claims/info', {}, { claim_id: claim })); const w = s.yango[claim].web, o = w && (s.vorders || []).find(x => x.id === w); if (o) { o.yango = { st: j.st, label: j.label, courier: j.courier ? j.courier.name : '' }; dirty.add(id); } return json(res, 200, j); }
        if (act === 'cancel') { const ci = await yangoApi('claims/cancel-info', {}, { claim_id: claim }); const info = await yangoApi('claims/info', {}, { claim_id: claim }); if (ci.cancel_state === 'paid' && !b.paid) return json(res, 409, { error: 'Annulation payante : le coursier est déjà en route. Confirmez pour annuler quand même.', paid: true });
          await yangoApi('claims/cancel', { cancel_state: ci.cancel_state || 'free', version: info.version || 1 }, { claim_id: claim }); return json(res, 200, { ok: true }); }
        return json(res, 404, { error: 'Action inconnue' });
      } catch (e) { return json(res, e.status === 401 || e.status === 403 ? 502 : 502, { error: 'Yango : ' + (e.message || 'erreur') }); }
    }
    if (req.method === 'POST' && p === '/api/sub/pay') {
      const a = await shopAuth(); if (!a) return json(res, 403, { error: 'Accès refusé' });
      if (!waveSubOn()) return json(res, 409, { error: 'Le paiement en ligne n\'est pas encore activé : payez comme indiqué.' });
      if (!['FCFA', 'XOF', 'CFA'].includes(String(CFG.currency).toUpperCase())) return json(res, 409, { error: 'Wave encaisse seulement en FCFA.' });
      if (limited('subpay:' + a.id, 10, 36e5)) return json(res, 429, { error: 'Trop d\'essais, réessayez plus tard.' });
      const t = tariff(a.s); if (!(t.due > 0)) return json(res, 409, { error: 'Rien à payer.' });
      const months = t.cycle === 'an' ? 12 : t.cycle === 'semaine' ? 0 : 1, days = t.cycle === 'semaine' ? 7 : 0;
      const r = await waveStart(req, a.id, a.s, 'sub', a.id + '-' + t.cycle, Math.round(t.due), { months, days }, '/app/#reglages');
      return r.error ? json(res, 502, r) : json(res, 200, { url: r.url, amount: Math.round(t.due) });
    }
    if (req.method === 'POST' && p === '/api/sub/pay/check') {
      const a = await shopAuth(); if (!a) return json(res, 403, { error: 'Accès refusé' });
      let paid = null; for (const sid in (a.s.wpay || {})) { const w = a.s.wpay[sid]; if (w.kind !== 'sub') continue; if (w.st === 'pending') await waveVerify(a.id, sid); if (w.st === 'paid' && Date.now() - Date.parse(w.at) < 36e5) paid = { amount: w.amount, at: w.at }; }
      return json(res, 200, { paid, sub: subState(a.s) });
    }
    if (req.method === 'POST' && p === '/api/wave/merchant') {
      const a = await shopAuth(); if (!a) return json(res, 403, { error: 'Accès refusé' });
      if (a.b.clear) { delete a.s.wave; dirty.add(a.id); return json(res, 200, { on: false, key: false }); }
      const k = String(a.b.apiKey || '').trim(), sc = String(a.b.secret || '').trim();
      if (k && !/^[\w-]{20,200}$/.test(k)) return json(res, 400, { error: 'Clé Wave invalide : copiez-la depuis business.wave.com (Développeurs).' });
      a.s.wave = Object.assign({}, a.s.wave || {}); if (k) { a.s.wave.key = seal(k); a.s.wave.last4 = last4(k); a.s.wave.at = nowIso(); } if (sc) a.s.wave.secret = seal(sc);
      if (!a.s.wave.key) return json(res, 400, { error: 'Collez la clé API Wave.' });
      dirty.add(a.id); return json(res, 200, { on: shopWaveOn(a.s), key: true, last4: a.s.wave.last4, cur: shopCur(a.s) });
    }
    if (req.method === 'POST' && (p === '/api/wave/hook' || /^\/api\/wave\/hook\/[a-f0-9]{16}$/.test(p))) {
      const raw = await readRaw(req, 1e5); let j = {}; try { j = JSON.parse(raw); } catch (e) { return json(res, 400, { error: 'JSON' }); }
      const sid = String((j.data && j.data.id) || '').slice(0, 80), shopId = p.length > 14 ? p.slice(15) : '';
      const owner = WSES.get(sid); if (!owner) return json(res, 200, { ok: true });
      const sh = getShop(owner), secret = shopId ? (shopId === owner ? unseal((sh.wave || {}).secret) : '') : unseal((CFG.waveSub || {}).secret);
      if (secret && !waveSigOk(raw, req.headers['wave-signature'], secret)) return json(res, 401, { error: 'signature' });
      if (!limited('hook:' + sid, 10, 6e4)) await waveVerify(owner, sid); // la session est toujours relue chez Wave
      return json(res, 200, { ok: true });
    }
    if (req.method === 'POST' && p === '/api/preq') {
      const a = await shopAuth(1e5); if (!a) return json(res, 403, { error: 'Accès refusé' });
      if (!can2(a.s, 'payLinks')) return json(res, 402, { error: 'Les liens de paiement ne sont pas inclus dans votre formule.' });
      if (subState(a.s).blocked) return json(res, 402, { error: 'Abonnement expiré' });
      if (limited('preq:' + a.id, 300, DAY)) return json(res, 429, { error: 'Trop de liens aujourd\'hui.' });
      const q0 = a.b.q || {}, dec = curOf(((a.s.recs.settings || {}).main || { r: {} }).r).dec, T = (x, n) => String(x || '').trim().slice(0, n);
      const items = (Array.isArray(q0.items) ? q0.items : []).slice(0, 60).map(i => ({ pid: T(i.pid, 64), name: T(i.name, 80), qty: Math.max(0.001, Math.min(1e5, +i.qty || 1)), price: Math.max(0, rmD(+i.price || 0, dec)) })).filter(i => i.name);
      let amount = items.length ? rmD(items.reduce((x, i) => x + i.qty * i.price, 0) - Math.max(0, +q0.discount || 0) + Math.max(0, +q0.fee || 0), dec) : rmD(+q0.amount || 0, dec);
      if (!(amount > 0) || amount > 1e9) return json(res, 400, { error: 'Montant invalide' });
      const id = crypto.randomBytes(5).toString('hex'); a.s.prno = (a.s.prno || 0) + 1; a.s.preq = a.s.preq || {};
      const days = Math.min(30, Math.max(1, Math.round(+q0.days || 3))), q = { id, no: a.s.prno, date: nowIso(), until: new Date(Date.now() + days * DAY).toISOString().slice(0, 10), label: T(q0.label, 80), client: T(q0.client, 60), tel: T(q0.tel, 25), note: T(q0.note, 200), items, discount: Math.max(0, +q0.discount || 0), fee: Math.max(0, +q0.fee || 0), amount, st: 'new', by: T(q0.by, 40), liv: q0.liv ? { adr: T(q0.liv.adr, 160) } : null };
      a.s.preq[id] = q; PREQ.set(id, a.id);
      const ks = Object.keys(a.s.preq); if (ks.length > 400) ks.map(k => a.s.preq[k]).filter(x => ['done', 'cancel'].includes(x.st)).sort((x, y) => x.no - y.no).slice(0, ks.length - 400).forEach(x => { delete a.s.preq[x.id]; PREQ.delete(x.id); });
      dirty.add(a.id); return json(res, 200, { q, url: origin(req) + '/p/' + id });
    }
    if (req.method === 'POST' && p === '/api/preq/close') {
      const a = await shopAuth(); if (!a) return json(res, 403, { error: 'Accès refusé' });
      const q = (a.s.preq || {})[String(a.b.id || '')]; if (!q) return json(res, 404, { error: 'Lien introuvable' });
      if (a.b.st === 'cancel') { if (q.st === 'done') return json(res, 409, { error: 'Déjà encaissé', q }); if (q.st === 'paid') return json(res, 409, { error: 'Déjà payé par Wave : remboursez le client depuis Wave avant d\'annuler.', q }); q.st = 'cancel'; q.done = nowIso(); }
      else if (a.b.st === 'done') { if (q.sale) return json(res, 409, { error: 'Déjà encaissé', q }); if (q.st === 'cancel') return json(res, 409, { error: 'Lien annulé', q }); q.sale = String(a.b.sale || '').slice(0, 40); q.saleNo = +a.b.saleNo || 0; q.st = 'done'; q.done = nowIso(); q.how = q.paid ? 'wave' : String(a.b.how || 'validé').slice(0, 30); }
      else if (a.b.st === 'reject') { if (q.st !== 'declared') return json(res, 409, { error: 'Rien à refuser', q }); q.st = 'new'; q.rejected = Object.assign({}, q.decl, { at2: nowIso() }); delete q.decl; }
      else return json(res, 400, { error: 'Action inconnue' });
      dirty.add(a.id); return json(res, 200, { q });
    }
    if ((vm = p.match(/^\/api\/p\/([a-f0-9]{10})(\/wave|\/declare)?$/))) {
      const sid0 = PREQ.get(vm[1]), s0 = sid0 && getShop(sid0), q = s0 && (s0.preq || {})[vm[1]]; if (!q) return json(res, 404, { error: 'Lien de paiement introuvable ou expiré' });
      if (req.method === 'GET' && !vm[2]) { if (q.st === 'new' || q.st === 'declared') for (const sid in (s0.wpay || {})) { const w = s0.wpay[sid]; if (w.kind === 'pr' && w.ref === q.id && w.st === 'pending' && !limited('wv:' + sid, 20, 6e4)) await waveVerify(sid0, sid); } return json(res, 200, preqPublic(s0, q)); }
      if (req.method === 'POST' && vm[2] === '/wave') {
        if (limited('ppay:' + ip, 20, 36e5)) return json(res, 429, { error: 'Trop d\'essais.' });
        const v0 = preqPublic(s0, q); if (!['new', 'declared'].includes(v0.st)) return json(res, 409, { error: v0.st === 'expired' ? 'Ce lien a expiré : demandez-en un nouveau à la boutique.' : 'Ce lien n\'attend plus de paiement.' });
        if (!shopWaveOn(s0)) return json(res, 409, { error: 'Paiement Wave en ligne non activé par la boutique.' });
        const r = await waveStart(req, sid0, s0, 'pr', q.id, rmD(q.amount, 0), {}, '/p/' + q.id); return r.error ? json(res, 502, r) : json(res, 200, { url: r.url });
      }
      if (req.method === 'POST' && vm[2] === '/declare') {
        if (limited('pdecl:' + ip, 10, 36e5)) return json(res, 429, { error: 'Trop d\'envois.' });
        const b = await readBody(req, 4e3), v0 = preqPublic(s0, q); if (!['new', 'declared'].includes(v0.st)) return json(res, 409, { error: 'Ce lien n\'attend plus de paiement.' });
        const op = String(b.op || '').slice(0, 30), ref = String(b.ref || '').trim().slice(0, 60), who = String(b.name || '').trim().slice(0, 60);
        if (!op) return json(res, 400, { error: 'Choisissez comment vous avez payé.' });
        q.decl = { op, ref, name: who, at: nowIso() }; q.st = 'declared'; dirty.add(sid0);
        notifyShop(sid0, s0, { title: `Paiement à vérifier · ${fmtM(q.amount, '')}`, body: `${who || q.client || 'Un client'} dit avoir payé par ${op}${ref ? ' (réf. ' + ref + ')' : ''}. Vérifiez puis validez.`, url: '/app/#liens', tag: 'preq-' + q.id }).catch(() => {});
        return json(res, 200, preqPublic(s0, q));
      }
      return json(res, 405, { error: 'Méthode' });
    }

    /* ===== fichiers ===== */
    const st = (req.method === 'GET' || req.method === 'HEAD') && (p === ADMIN_PATH || p === ADMIN_PATH + '/' ? ['admin.html', 'text/html; charset=utf-8'] : STATIC[p]);
    if (st) {
      const f = path.join(PUB, st[0]); if (!fs.existsSync(f)) return json(res, 404, { error: 'introuvable' });
      const headers = { 'Content-Type': st[1], 'Cache-Control': /html|sw\.js/.test(st[0]) ? 'no-cache' : 'public, max-age=86400', 'X-Content-Type-Options': 'nosniff' };
      if (st[0] === 'admin.html') Object.assign(headers, { 'X-Frame-Options': 'DENY', 'Referrer-Policy': 'no-referrer', 'Cache-Control': 'no-store' });
      // Vidéo : réponses partielles (Range), indispensables pour Safari / iPhone
      if (st[1] === 'video/mp4') {
        const size = fs.statSync(f).size, m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || '');
        headers['Accept-Ranges'] = 'bytes';
        if (m) {
          let a = m[1] === '' ? size - +m[2] : +m[1], b = m[1] !== '' && m[2] !== '' ? Math.min(+m[2], size - 1) : size - 1;
          if (isNaN(a) || a < 0 || a > b || a >= size) { res.writeHead(416, { 'Content-Range': `bytes */${size}` }); return res.end(); }
          res.writeHead(206, Object.assign(headers, { 'Content-Range': `bytes ${a}-${b}/${size}`, 'Content-Length': b - a + 1 }));
          return fs.createReadStream(f, { start: a, end: b }).pipe(res);
        }
        headers['Content-Length'] = size;
      }
      if (req.method === 'HEAD') { if (!headers['Content-Length']) headers['Content-Length'] = fs.statSync(f).size; res.writeHead(200, headers); return res.end(); }
      if (/^(text\/|application\/(javascript|json|manifest))|svg/.test(st[1]) && wantsGz(req)) { const z = gzFile(f); res.writeHead(200, Object.assign(headers, { 'Content-Encoding': 'gzip', 'Content-Length': z.length, Vary: 'Accept-Encoding' })); return res.end(z); }
      res.writeHead(200, headers); return fs.createReadStream(f).pipe(res);
    }
    json(res, 404, { error: 'introuvable' });
  } catch (e) { json(res, 400, { error: 'Requête invalide' }); }
}).listen(PORT, () => console.log('BoutikTak en ligne sur le port ' + PORT + (ADMIN_PASSWORD.length >= 10 ? ' · console ' + ADMIN_PATH + ' active' : ' · console désactivée (ADMIN_PASSWORD manquant)')));
