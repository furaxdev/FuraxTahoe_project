<div align="center">
  <img src="assets/logo_256.png" width="120" alt="FuraxTahoe logo">

  # FuraxTahoe

  macOS Tahoe 26 sur ThinkPad L540 — dual-boot, sans clé USB.

  ![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python&logoColor=white)
  ![License](https://img.shields.io/badge/license-MIT-green)
  ![Status](https://img.shields.io/badge/status-work%20in%20progress-orange)
</div>

---

Une app de bureau (Python / CustomTkinter) pour préparer un dual-boot **macOS Tahoe 26** sur un **ThinkPad L540** (Intel Haswell, iGPU HD 4600) : partitionnement guidé, téléchargement du BaseSystem, génération d'un EFI OpenCore patché, et instructions d'installation livrées sur une page web scannable au téléphone.

## ⚠️ Contexte

Le ThinkPad L540 utilise un CPU Haswell dont l'iGPU (HD 4600) **n'a officiellement plus de support graphique à partir de macOS 13+**. Faire tourner Tahoe dessus est **expérimental** — aucune confirmation communautaire que l'accélération graphique fonctionne. Projet fait en connaissance de cause.

## Fonctionnalités

- [x] Détection disque/partitions (lecture seule)
- [x] Écran de partitionnement visuel
- [ ] Redimensionnement de partition
- [ ] Téléchargement du BaseSystem Tahoe
- [ ] Écriture de l'installeur sans USB
- [ ] EFI/OpenCore patché Haswell + Tahoe
- [ ] Page d'instructions + QR code

## Installation

```bash
git clone https://github.com/furaxdev/FuraxTahoe_project.git
cd FuraxTahoe_project
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
./.venv/bin/python app/main.py
```

## Avertissement

Le partitionnement touche directement ta table de partitions — **sauvegarde tes données avant utilisation**. Aucune garantie de fonctionnement sur l'accélération graphique Haswell sous Tahoe.

## Licence

MIT
