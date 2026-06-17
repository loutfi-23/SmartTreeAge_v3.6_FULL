# 📱 TreeAge AI — Guide Compilation APK Android

## ⚡ Méthode Rapide — Android Studio (10 minutes)

### 1. Installer Android Studio
Télécharger gratuitement : https://developer.android.com/studio

### 2. Ouvrir le projet
```
File → Open → Choisir le dossier TreeAgeAI_Android/
```
Android Studio télécharge automatiquement les outils nécessaires (~500MB).

### 3. Générer l'APK
```
Menu Build → Build Bundle(s)/APK(s) → Build APK(s)
```
L'APK sera dans :
```
TreeAgeAI_Android/app/build/outputs/apk/debug/app-debug.apk
```

### 4. Installer sur le téléphone
```bash
# Via USB (activer Débogage USB sur le téléphone)
adb install app-debug.apk

# Ou copier l'APK sur le téléphone et ouvrir
# (activer "Sources inconnues" dans Paramètres → Sécurité)
```

---

## 🔧 Méthode Ligne de Commande (Gradle)

Nécessite : Android SDK + Java 17+

```bash
# 1. Définir le SDK Android
echo "sdk.dir=/home/$USER/Android/Sdk" >> local.properties

# 2. Compiler
./gradlew assembleDebug

# 3. APK généré dans :
# app/build/outputs/apk/debug/app-debug.apk
```

---

## 📲 Méthode Online — PWABuilder (Sans Android Studio)

1. Placer `mobile/` sur un serveur HTTPS ou GitHub Pages
2. Aller sur https://www.pwabuilder.com
3. Entrer l'URL de l'app
4. Cliquer **"Package for Stores"** → **Android** → Télécharger APK

---

## 🔌 Configuration dans l'app

Après installation, ouvrez l'app et appuyez ⚙️ :

| Réseau | URL à entrer |
|--------|-------------|
| WiFi local | `http://192.168.1.XXX:5001` |
| Internet | `http://VOTRE_IP_PUBLIQUE:5001` |

### Trouver l'IP du serveur Flask (PC) :
```bash
# Linux/Mac
ip addr show | grep "inet " | grep -v 127.0.0.1

# Windows (CMD)
ipconfig | findstr "IPv4"
```

### Autoriser le pare-feu Windows :
```
Panneau de configuration → Pare-feu Windows → 
Autoriser une application → Ajouter Python/Flask → Port 5001
```

---

## 📋 Permissions requises

| Permission | Usage |
|-----------|-------|
| CAMERA | Photos des arbres |
| ACCESS_FINE_LOCATION | GPS précis |
| READ_EXTERNAL_STORAGE | Galerie photos |
| INTERNET | Connexion Flask |

---

## 🎯 Fonctionnalités Android natives

- **Caméra** : Photo directe depuis l'app
- **GPS** : Localisation automatique précise
- **Galerie** : Parcourir photos existantes
- **Google Maps** : Ouvre l'app Maps native
- **Partage** : Partager résultat via d'autres apps
- **Hors-ligne** : Estimation locale si serveur inaccessible
- **Persistance** : URL serveur sauvegardée entre sessions

---

## 🐛 Problèmes fréquents

**L'app ne se connecte pas au serveur :**
1. PC et téléphone sur le même WiFi ?
2. Flask lancé avec `python app.py` ?
3. Tester `http://[IP]:5001/health` dans Chrome mobile

**Erreur "Installation bloquée" :**
- Paramètres → Sécurité → Autoriser les sources inconnues

**GPS ne fonctionne pas :**
- Paramètres → Localisation → Activer
- Accorder la permission à TreeAge AI

**La galerie ne charge pas :**
- Vérifier connexion au serveur (⚙️ → Tester)
- Le serveur doit tourner sur le PC
