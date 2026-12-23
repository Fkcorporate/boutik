// Remettre une sauvegarde BoutikTak (fichier boutiktak-AAAA-MM-JJ-HH-MM.json.gz téléchargé depuis la console).
// Usage, serveur ARRÊTÉ :   node outils/restaurer.js chemin/vers/boutiktak-....json.gz  [dossier de données]
// Le dossier de données par défaut est DATA_DIR, sinon ./data. Les fichiers actuels sont d'abord copiés dans un dossier _avant-restauration-<date>.
const fs = require('fs'), path = require('path'), zlib = require('zlib');
const src = process.argv[2], DATA = path.resolve(process.argv[3] || process.env.DATA_DIR || path.join(__dirname, '..', 'data'));
if (!src || !fs.existsSync(src)) { console.error('Indiquez le fichier de sauvegarde : node outils/restaurer.js boutiktak-....json.gz'); process.exit(1); }
const bk = JSON.parse(zlib.gunzipSync(fs.readFileSync(src)).toString('utf8'));
if (!bk || bk.v !== 1 || !bk.files) { console.error('Ce fichier n\'est pas une sauvegarde BoutikTak.'); process.exit(1); }
fs.mkdirSync(DATA, { recursive: true });
const keep = path.join(DATA, '_avant-restauration-' + new Date().toISOString().slice(0, 16).replace(/[:T]/g, '-'));
let moved = 0;
for (const n of fs.readdirSync(DATA)) { if (n.startsWith('_sauvegardes') || n.startsWith('_avant-restauration')) continue; fs.mkdirSync(keep, { recursive: true }); fs.renameSync(path.join(DATA, n), path.join(keep, n)); moved++; }
let n = 0;
for (const [rel, b64] of Object.entries(bk.files)) {
  const f = path.join(DATA, rel); if (!f.startsWith(DATA + path.sep)) continue; // jamais en dehors du dossier
  fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, Buffer.from(b64, 'base64')); n++;
}
console.log(`Sauvegarde du ${bk.at} remise : ${n} fichiers dans ${DATA}.` + (moved ? ` Les anciens fichiers sont gardés dans ${keep}.` : ''));
