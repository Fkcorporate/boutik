// Ajoute les autorisations nécessaires (caméra, micro, Bluetooth, biométrie, position) aux projets Android et iOS.
// À lancer une fois après « npx cap add android » / « npx cap add ios ».
import fs from 'node:fs';

const am = 'android/app/src/main/AndroidManifest.xml';
if (fs.existsSync(am)) {
  let x = fs.readFileSync(am, 'utf8');
  if (!x.includes('xmlns:tools')) x = x.replace('<manifest ', '<manifest xmlns:tools="http://schemas.android.com/tools" ');
  // Position des vendeurs : la localisation n'est plus limitée au Bluetooth des anciens Android
  x = x.replace('<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" android:maxSdkVersion="30" />', '<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />');
  const perms = [
    '<uses-permission android:name="android.permission.CAMERA" />',
    '<uses-feature android:name="android.hardware.camera" android:required="false" />',
    '<uses-permission android:name="android.permission.BLUETOOTH" android:maxSdkVersion="30" />',
    '<uses-permission android:name="android.permission.BLUETOOTH_ADMIN" android:maxSdkVersion="30" />',
    '<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />',
    '<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />',
    '<uses-permission android:name="android.permission.BLUETOOTH_SCAN" android:usesPermissionFlags="neverForLocation" tools:targetApi="s" />',
    '<uses-permission android:name="android.permission.BLUETOOTH_CONNECT" />',
    '<uses-permission android:name="android.permission.USE_BIOMETRIC" />',
    '<uses-permission android:name="android.permission.RECORD_AUDIO" />',
    '<uses-permission android:name="android.permission.MODIFY_AUDIO_SETTINGS" />'
  ].filter(p => !x.includes(p.split(' android:required')[0].split(' android:maxSdkVersion')[0].split(' android:usesPermissionFlags')[0]));
  if (perms.length) x = x.replace('<application', perms.map(p => '    ' + p).join('\n') + '\n\n    <application');
  fs.writeFileSync(am, x); console.log('✔ Android : autorisations ajoutées');
} else console.log('• Android absent (lancez « npx cap add android »)');

const pl = 'ios/App/App/Info.plist';
if (fs.existsSync(pl)) {
  let x = fs.readFileSync(pl, 'utf8');
  const keys = {
    NSCameraUsageDescription: 'BoutikTak utilise la caméra pour scanner les étiquettes et codes-barres, et pour photographier vos produits.',
    NSPhotoLibraryUsageDescription: 'BoutikTak vous permet de choisir dans vos photos l\'image d\'un produit.',
    NSBluetoothAlwaysUsageDescription: 'BoutikTak utilise le Bluetooth pour imprimer les reçus et les étiquettes.',
    NSMicrophoneUsageDescription: 'BoutikTak utilise le micro pour enregistrer les phrases de la voix dans votre langue.',
    NSFaceIDUsageDescription: 'BoutikTak utilise Face ID pour la connexion du propriétaire.',
    NSLocationWhenInUseUsageDescription: 'Si le propriétaire l\'a activé, BoutikTak enregistre la position du téléphone à l\'ouverture de caisse, à chaque vente et à la fermeture, pour vérifier qu\'elles ont lieu à la boutique. Jamais en dehors du poste.'
  };
  const add = Object.entries(keys).filter(([k]) => !x.includes('<key>' + k + '</key>')).map(([k, v]) => `\t<key>${k}</key>\n\t<string>${v}</string>`).join('\n');
  if (add) { const i = x.lastIndexOf('</dict>'); x = x.slice(0, i) + add + '\n' + x.slice(i); }
  fs.writeFileSync(pl, x); console.log('✔ iOS : descriptions d\'autorisations ajoutées');
} else console.log('• iOS absent (sur Mac : « npx cap add ios --packagemanager CocoaPods »)');

// Google ML Kit (scanner) demande iOS 15.5 minimum
const pod = 'ios/App/Podfile', pbx = 'ios/App/App.xcodeproj/project.pbxproj';
if (fs.existsSync(pod)) { let x = fs.readFileSync(pod, 'utf8'); const y = x.replace(/platform :ios, '1[0-5](\.[0-4])?'/, "platform :ios, '15.5'"); if (y !== x) { fs.writeFileSync(pod, y); console.log('✔ iOS : version minimale 15.5 (Podfile)'); } }
if (fs.existsSync(pbx)) { let x = fs.readFileSync(pbx, 'utf8'); const y = x.replace(/IPHONEOS_DEPLOYMENT_TARGET = 1[0-5](\.[0-4])?;/g, 'IPHONEOS_DEPLOYMENT_TARGET = 15.5;'); if (y !== x) { fs.writeFileSync(pbx, y); console.log('✔ iOS : version minimale 15.5 (projet Xcode)'); } }
