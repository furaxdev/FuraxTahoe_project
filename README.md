<div align="center">
  <img src="assets/logo_256.png" width="120" alt="FuraxTahoe logo">

  # FuraxTahoe

  macOS Tahoe 26 sur ThinkPad L540 — dual-boot, sans clé USB.

  [![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
  [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
  [![Status](https://img.shields.io/badge/status-work%20in%20progress-orange)](#roadmap)
  [![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20Windows-lightgrey)](#installation)
  ![Last commit](https://img.shields.io/github/last-commit/furaxdev/FuraxTahoe_project)
  ![Repo size](https://img.shields.io/github/repo-size/furaxdev/FuraxTahoe_project)
  ![Stars](https://img.shields.io/github/stars/furaxdev/FuraxTahoe_project?style=social)

  [Fonctionnalités](#fonctionnalités) •
  [Installation](#installation) •
  [Utilisation](#utilisation) •
  [Structure](#structure-du-projet) •
  [Roadmap](#roadmap) •
  [Contribuer](#contribuer)
</div>

---

## À propos

**FuraxTahoe** est une application de bureau qui automatise la préparation d'un dual-boot **macOS Tahoe 26** sur un **ThinkPad L540** (CPU Intel Haswell, iGPU HD 4600), sans jamais passer par une clé USB bootable.

L'app guide le partitionnement du disque, télécharge le BaseSystem macOS directement depuis les serveurs Apple, génère un EFI OpenCore pré-patché pour ce matériel précis, et publie des instructions d'installation personnalisées sur une page web consultable depuis un téléphone (par QR code) — pratique pendant que l'écran du laptop est occupé par l'installeur.

> [!WARNING]
> Le ThinkPad L540 utilise un iGPU Intel Haswell (HD 4600) qui **n'a officiellement plus de support graphique à partir de macOS 13+**. Faire tourner Tahoe dessus est **expérimental** : aucune confirmation communautaire que l'accélération graphique fonctionne pleinement. Ce projet est mené en connaissance de cause — l'objectif prioritaire est un environnement Swift/Xcode fonctionnel.

## Fonctionnalités

| Fonctionnalité | Statut |
|---|---|
| Détection disque/partitions (lecture seule) | ✅ |
| Écran de partitionnement visuel (CustomTkinter) | ✅ |
| Redimensionnement de partition assisté | 🚧 |
| Téléchargement du BaseSystem Tahoe (`macrecovery.py`) | 🚧 |
| Écriture de l'installeur sur partition interne (sans USB) | 🚧 |
| Génération d'un EFI/OpenCore patché (Haswell + Tahoe) | 🚧 |
| Page d'instructions personnalisée + QR code (Vercel) | 🚧 |

## Pile technique

- **UI** — [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter), interface claire et arrondie, sans dépendance à macOS
- **Partitionnement** — `lsblk` (lecture), `parted` / `gdisk` (écriture)
- **Téléchargement EFI** — `macrecovery.py`, outil officiel [Acidanthera/OpenCorePkg](https://github.com/acidanthera/OpenCorePkg)
- **Bootloader** — [OpenCore](https://github.com/acidanthera/OpenCorePkg) 1.0.8+

## Installation

### Prérequis

- Python 3.10 ou supérieur
- Linux ou Windows (pas besoin de macOS pour préparer l'installeur)

### Étapes

```bash
git clone https://github.com/furaxdev/FuraxTahoe_project.git
cd FuraxTahoe_project

python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
```

## Utilisation

```bash
./.venv/bin/python app/main.py
```

L'application s'ouvre sur un écran d'accueil, puis guide étape par étape : sélection de la partition cible, téléchargement du système, génération de l'EFI, et publication des instructions finales.

## Structure du projet

```
FuraxTahoe_project/
├── app/
│   ├── main.py              # Point d'entrée de l'application
│   ├── core/                # Logique métier (disque, téléchargement, EFI)
│   │   ├── disk.py
│   │   └── downloader.py
│   └── ui/                  # Écrans CustomTkinter
│       ├── theme.py
│       └── partition_screen.py
├── assets/                  # Logo et ressources graphiques
├── vercel-site/             # Page d'instructions publiée
└── requirements.txt
```

## Roadmap

- [ ] Module de redimensionnement de partition
- [ ] Intégration complète du téléchargement BaseSystem
- [ ] Génération automatique de l'EFI avec patchs Haswell/Tahoe
- [ ] Génération et publication de la page d'instructions (Vercel)
- [ ] Tests sur matériel réel (ThinkPad L540)

## Contribuer

Les contributions sont bienvenues, en particulier des retours d'expérience sur le comportement réel de l'iGPU Haswell sous Tahoe. Ouvre une issue ou une pull request.

## Avertissement

Le partitionnement touche directement la table de partitions du disque — **sauvegarde tes données avant utilisation**. Aucune garantie de fonctionnement n'est donnée, en particulier concernant l'accélération graphique Haswell sous macOS Tahoe.

## Licence

Distribué sous licence [MIT](LICENSE).
