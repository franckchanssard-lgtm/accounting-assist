# Assistant Comptable Immobilier

Outil en ligne de commande qui analyse vos emails pour en extraire automatiquement les documents liés à votre activité immobilière et générer des rapports structurés pour votre comptable.

## Fonctionnalités

- **Scan des emails** via IMAP ou Gmail API
- **Détection automatique** des documents immobiliers (loyers, factures, assurances, taxes, charges de copropriété, etc.)
- **Classification** par catégorie comptable (revenus, charges déductibles, documents juridiques)
- **Extraction** des montants et adresses de biens
- **Sauvegarde organisée** des pièces jointes par catégorie
- **Rapports** en texte, CSV (importable dans Excel) et JSON

## Catégories de documents détectés

| Catégorie | Type |
|---|---|
| Loyers / Quittances | Revenu |
| Factures travaux / entretien | Charge déductible |
| Assurance PNO | Charge déductible |
| Taxe foncière | Charge déductible |
| Charges de copropriété | Charge déductible |
| Intérêts d'emprunt | Charge déductible |
| Frais de gestion | Charge déductible |
| Baux, états des lieux, actes | Document juridique |
| Diagnostics | Document technique |

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

1. Copiez le fichier d'exemple :
```bash
cp .env.example .env
```

2. Éditez `.env` avec vos paramètres :

### Option IMAP (Gmail, Outlook, etc.)
```
EMAIL_PROVIDER=imap
IMAP_SERVER=imap.gmail.com
IMAP_PORT=993
EMAIL_ADDRESS=votre.email@gmail.com
EMAIL_PASSWORD=votre_mot_de_passe_application
```

> Pour Gmail, utilisez un [mot de passe d'application](https://myaccount.google.com/apppasswords).

### Option Gmail API
```
EMAIL_PROVIDER=gmail_api
GMAIL_CREDENTIALS_FILE=config/credentials.json
```

> Nécessite de créer un projet dans la [Google Cloud Console](https://console.cloud.google.com/) et d'activer l'API Gmail.

## Utilisation

```bash
# Analyse des 90 derniers jours (défaut)
python -m src

# Analyse des 30 derniers jours
python -m src --days 30

# Générer uniquement le rapport CSV
python -m src --format csv

# Spécifier un répertoire de sortie
python -m src --output mon_dossier/
```

## Structure des sorties

```
output/
├── documents/           # Pièces jointes classées
│   ├── loyer/
│   ├── facture_travaux/
│   ├── assurance/
│   ├── taxe_fonciere/
│   └── ...
└── reports/             # Rapports générés
    ├── rapport_XXXXXXXX_XXXXXXXX.txt
    ├── rapport_XXXXXXXX_XXXXXXXX.csv
    └── export.json
```

Le rapport CSV utilise le séparateur `;` et est encodé en UTF-8 BOM pour une ouverture directe dans Excel.
