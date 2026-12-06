# FuraxTahoe

![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)
![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20Windows-lightgrey)
![Status](https://img.shields.io/badge/status-work%20in%20progress-orange)
![Target](https://img.shields.io/badge/target-macOS%20Tahoe%2026-9cf)
![Last commit](https://img.shields.io/github/last-commit/furaxdev/FuraxTahoe_project)
![Repo size](https://img.shields.io/github/repo-size/furaxdev/FuraxTahoe_project)
![Stars](https://img.shields.io/github/stars/furaxdev/FuraxTahoe_project?style=social)

Une app de bureau (Python / CustomTkinter) pour préparer un dual-boot **macOS Tahoe 26** sur un **ThinkPad L540** (Intel Haswell, iGPU HD 4600), sans passer par une clé USB bootable : partitionnement guidé, téléchargement du BaseSystem, génération d'un EFI OpenCore patché, et instructions d'installation personnalisées livrées sur une page web (scannable au téléphone).

## ⚠️ Contexte important

Le ThinkPad L540 utilise un CPU Haswell dont l'iGPU (HD 4600) **n'a officiellement plus de support graphique à partir de macOS 13+**. Faire tourner Tahoe dessus est **expérimental** : aucune confirmation communautaire que l'accélération graphique fonctionne. Ce projet est fait en connaissance de cause — l'objectif premier est un environnement Swift/Xcode fonctionnel, pas un bureau macOS parfaitement fluide.

## Fonctionnalités prévues

- [x] Détection disque/partitions en lecture seule
- [x] Écran de partitionnement visuel (CustomTkinter)
- [ ] Redimensionnement de partition assisté
- [ ] Téléchargement du BaseSystem Tahoe via `macrecovery.py`
- [ ] Écriture de l'installeur directement sur partition interne (sans USB)
- [ ] Génération d'un EFI/OpenCore patché pour Haswell + Tahoe
- [ ] Page d'instructions personnalisée + QR code (publiée sur Vercel)

## Pile technique

- **UI** : [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) — interface native claire/arrondie, tourne sur Linux/Windows sans macOS
- **Partitionnement** : `lsblk` (lecture), `parted`/`gdisk` (écriture, à venir)
- **Téléchargement EFI** : `macrecovery.py` (outil officiel [Acidanthera/OpenCorePkg](https://github.com/acidanthera/OpenCorePkg))
- **Bootloader** : [OpenCore](https://github.com/acidanthera/OpenCorePkg) 1.0.8+

## Installation (développement)

```bash
git clone https://github.com/furaxdev/FuraxTahoe_project.git
cd FuraxTahoe_project
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
./.venv/bin/python app/main.py
```

## Avertissement

Script destiné à un usage personnel/éducatif. Le partitionnement touche directement ta table de partitions — **sauvegarde tes données avant utilisation**. Aucune garantie de fonctionnement, en particulier sur l'accélération graphique Haswell sous Tahoe (voir section contexte ci-dessus).

## Licence

MIT
