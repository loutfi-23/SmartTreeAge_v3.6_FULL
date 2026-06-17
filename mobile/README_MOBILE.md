# 📱 TreeAge AI — Application Mobile Android
## Guide d'installation et de connexion

---

## 🚀 Méthode 1 — Via le Serveur Flask (Recommandée)

Placez le dossier `mobile/` dans votre projet Flask :

```
treeage_final/
├── app.py
├── mobile/          ← copier ici
│   ├── index.html
│   ├── manifest.json
│   └── sw.js
```

L'app sera accessible à :
```
http://[IP_SERVEUR]:5001/mobile
```

---

## 📲 Méthode 2 — Ouvrir directement sur téléphone

1. **Copiez** `index.html`, `manifest.json`, `sw.js` vers le téléphone  
   (Google Drive, USB, email)
2. **Ouvrez** `index.html` dans **Chrome** sur Android
3. Menu Chrome → **"Ajouter à l'écran d'accueil"**
4. L'app s'installe comme une app native ✅

---

## 🔌 Configuration de la Connexion

### Sur le même WiFi (Local)

```
PC + Téléphone sur le même réseau WiFi
```

1. Sur le PC, lancez : `python app.py`
2. Notez l'IP affichée, ex: `http://192.168.1.15:5001`
3. Sur l'app mobile, appuyez ⚙️ → entrez cette URL
4. Appuyez **"Tester"** → doit afficher ✅ Connecté

### Via Internet (IP Publique)

```bash
# 1. Connaître votre IP publique
curl ifconfig.me   # Linux/Mac
# Ou chercher "mon IP" sur Google

# 2. Configurer votre box/routeur
# Redirection de port : 5001 → IP_PC:5001

# 3. Lancer Flask accessible depuis internet
python app.py
# Puis dans app.py, s'assurer que host="0.0.0.0"
```

URL à entrer sur le mobile : `http://[IP_PUBLIQUE]:5001`

### Trouver votre IP locale

| Système | Commande |
|---------|----------|
| Windows | `ipconfig` → Adresse IPv4 |
| Linux   | `ip addr show` ou `hostname -I` |
| Mac     | `ifconfig en0` |

---

## 📱 Fonctionnalités de l'App Mobile

| Onglet | Fonction |
|--------|---------|
| 🔬 **Analyser** | Photo caméra + GPS + envoi au serveur IA |
| 📊 **Résultat** | Âge estimé + espèce + Google Maps de l'arbre |
| 📜 **Historique** | Toutes les analyses avec GPS |
| ❓ **Aide** | Guide complet + formule allométrique |
| 👤 **À Propos** | Profil créateur (synchronisé avec le PC) |

---

## 🌿 Utilisation

1. **⚙️ Configurer** l'adresse du serveur
2. **📸 Prendre une photo** du tronc d'arbre
3. **📍 Activer le GPS** automatique (ou entrer manuellement)
4. **🔬 Analyser** → résultat en quelques secondes
5. **🗺️ Voir sur Google Maps** l'emplacement exact de l'arbre

---

## ⚠️ Mode Hors-ligne

Si le serveur est inaccessible, l'app effectue une **estimation locale** basée sur les règles allométriques sans le pipeline IA serveur. La précision est réduite (~60%).

---

## 🛠️ Débogage

```bash
# L'app mobile ne se connecte pas ?

# 1. Vérifier que Flask tourne sur host="0.0.0.0"
python app.py  # doit afficher "Running on http://0.0.0.0:5001"

# 2. Vérifier le pare-feu Windows
# Panneau de configuration → Pare-feu → Autoriser le port 5001

# 3. Tester depuis le téléphone (navigateur)
# Ouvrir http://192.168.x.x:5001/health
# Doit afficher {"status":"ok"}

# 4. Même WiFi ?
# PC et téléphone doivent être sur le même réseau
```
