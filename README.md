# 🌳 TreeAge AI v3.1 — DZ Edition
## Estimation Non-Destructive de l'Âge des Arbres — Algérie

> Méthode allométrique : `Âge = (D/2) × anneaux/cm × facteur_climatique`  
> **Sans carottage, sans coupe — 100% non-destructif**

---

## 🚀 Installation rapide

```bash
# 1. Créer environnement virtuel
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# 2. Installer dépendances
pip install -r requirements.txt

# 3. Initialiser MongoDB
python init_db.py

# 4. Lancer l'application
python app.py
```

Ouvrir : **https://localhost:5001**

---

## 🔑 Identifiants par défaut

| Rôle   | Email                    | Mot de passe         |
|--------|--------------------------|----------------------|
| Admin  | admin@treepage.fr        | AdminPassword@2026   |
| Viewer | lotfi@email.com          | 123                  |

---

## 🌲 10 Espèces Algériennes supportées

| Espèce | Nom scientifique | Vitesse |
|--------|-----------------|---------|
| 🌲 Pin d'Alep | Pinus halepensis | Rapide |
| 🌲  Pin_Maritime | Pinus pinaster | fast |
| 🌳 Cèdre de l'Atlas | Cedrus atlantica | Lent |
| 🌳 Chêne vert | Quercus ilex | Lent |
| 🌳 Chêne-liège | Quercus suber | Moyen |
| 🌿 Eucalyptus | Eucalyptus globulus | Très rapide |
| 🌲 Genévrier thurifère | Juniperus thurifera | Très lent |
| 🌲 Thuya de Berbérie | Tetraclinis articulata | Lent |
| 🌳 Peuplier noir | Populus nigra | Rapide |

---

## 🗺️ Régions Algériennes — Couverture Géo-Climatique

- **Nord** : Tell côtier (Alger, Oran, Béjaïa, Annaba, Skikda)
- **Est**  : Constantine, Guelma, El Tarf, Souk Ahras, Tébessa
- **Ouest**: Tlemcen, Mascara, Ain Témouchent, Sidi Bel Abbès
- **Centre**: Kabylie, Médéa, Bouira, Blida, Tipaza
- **Hauts Plateaux**: Sétif, Batna, Djelfa, Tiaret, M'Sila
- **Atlas Saharien**: Laghouat, Naâma, El Bayadh
- **Sahara**: Ghardaïa, Ouargla, Tamanrasset, Adrar

---

## 🔬 Pipeline d'Estimation (Non-Destructif)

```
Image arbre
    │
    ├─ EXIF → GPS automatique (lat/lng)
    │         OU coordonnées manuelles
    │
    ├─ OpenCV → Estimation diamètre tronc
    │
    ├─ CNN/ML → Classification espèce (10 espèces DZ)
    │           Accuracy: ~92% (cross-validation 5-fold)
    │
    ├─ Open-Meteo → Données climatiques réelles
    │   + Pédologie → Type de sol (Algérie)
    │   → Zone Köppen + Facteur de croissance
    │
    └─ Formule allométrique:
       Age = (Diamètre/2) × (anneaux/cm) × facteur_climatique
       
       SANS MESURE DES ANNEAUX RÉELS
       SANS CAROTTAGE DE L'ARBRE
```

---

## 📁 Structure du Projet

```
treeage_final/
├── app.py                    # Application Flask principale
├── species_classifier.py     # Classificateur 10 espèces DZ
├── geo_climate_enricher.py   # Enrichissement géo-climatique Algérie
├── train_species_model.py    # Ré-entraîner le modèle
├── init_db.py                # Initialiser MongoDB
├── requirements.txt
├── models/
│   └── species_model.pkl     # Modèle pré-entraîné (GradientBoosting)
├── templates/
│   ├── login.html
│   ├── dashboard.html        # Admin + Viewer (unifié)
│   ├── admin.html
│   ├── admin_users.html
│   ├── add_user.html
│   ├── validations.html
│   ├── map_view.html
│   └── pricing.html
├── static/
│   └── manifest.json
└── uploads/                  # Images uploadées (auto-créé)
```

---

## 🛠️ Ré-entraîner le modèle

```bash
python train_species_model.py
# → Sauvegarde models/species_model.pkl
# → Accuracy attendue: ~92%
```

---

## ⚙️ Variables d'environnement

```bash
MONGODB_URI=mongodb://localhost:27017/   # URI MongoDB
SECRET_KEY=votre-clé-secrète             # Clé Flask sessions
PORT=5001                                # Port (défaut 5001)
FLASK_DEBUG=false                        # Mode debug
```

---

## 📊 Base de données MongoDB

Collection `estimations` — champs clés après chaque prédiction :
- `estimated_age` — âge estimé (ans)
- `diameter_cm` — diamètre tronc
- `species` / `species_common_fr` — espèce
- `location.lat` / `location.lng` — coordonnées GPS
- `algeria_region` — région algérienne identifiée
- `climate_zone` / `climate_growth_factor` — données climatiques
- `soil_type` / `soil_label_fr` — type de sol
- `is_validated` / `corrected_age` — validation admin
