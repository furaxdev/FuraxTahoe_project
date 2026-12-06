<div align="center">
  <img src="assets/logo_256.png" width="120" alt="FuraxTahoe logo">

  # FuraxTahoe

  macOS Tahoe 26 on a ThinkPad L540, dual-boot, no USB drive.

  [![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
  [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
  [![Status](https://img.shields.io/badge/status-work%20in%20progress-orange)](#roadmap)
  [![Platform](https://img.shields.io/badge/platform-Linux-lightgrey)](#installation)
  ![Last commit](https://img.shields.io/github/last-commit/furaxdev/FuraxTahoe_project)
  ![Repo size](https://img.shields.io/github/repo-size/furaxdev/FuraxTahoe_project)
  ![Stars](https://img.shields.io/github/stars/furaxdev/FuraxTahoe_project?style=social)

  [Features](#features) •
  [Installation](#installation) •
  [Usage](#usage) •
  [Structure](#project-structure) •
  [Roadmap](#roadmap) •
  [Contributing](#contributing)
</div>

---

## About

**FuraxTahoe** is a desktop application that automates preparing a **macOS Tahoe 26** dual-boot on a **ThinkPad L540** (Intel Haswell CPU, HD 4600 iGPU), without ever needing a bootable USB drive.

The app guides disk partitioning, downloads the macOS BaseSystem directly from Apple's servers, generates a pre-patched OpenCore EFI for this specific hardware, and publishes personalized installation instructions on a web page accessible from a phone (via QR code), handy while the laptop's screen is busy with the installer.

> [!WARNING]
> The ThinkPad L540 uses an Intel Haswell iGPU (HD 4600) which **no longer has official graphics support starting with macOS 13+**. Running Tahoe on it is **experimental**: there's no community confirmation that graphics acceleration works fully. This project is pursued with that fully understood. The primary goal is a working Swift/Xcode environment.

## Features

| Feature | Status |
|---|---|
| Disk/partition detection (read-only) | ✅ |
| Visual partitioning screen (CustomTkinter) | ✅ |
| Assisted partition resizing | 🚧 |
| Tahoe BaseSystem download (`macrecovery.py`) | 🚧 |
| Writing the installer to an internal partition (no USB) | 🚧 |
| Patched EFI/OpenCore generation (Haswell + Tahoe) | 🚧 |
| Personalized instructions page + QR code (Vercel) | 🚧 |

## Tech stack

- **UI**: [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter), clean and rounded interface, no macOS dependency
- **Partitioning**: `lsblk` (read), `parted` / `gdisk` (write)
- **EFI download**: `macrecovery.py`, the official [Acidanthera/OpenCorePkg](https://github.com/acidanthera/OpenCorePkg) tool
- **Bootloader**: [OpenCore](https://github.com/acidanthera/OpenCorePkg) 1.0.8+

## Installation

### Requirements

- Python 3.10 or later
- Linux (disk detection currently relies on `lsblk`/`parted`; no macOS needed to prepare the installer)

### Steps

```bash
git clone https://github.com/furaxdev/FuraxTahoe_project.git
cd FuraxTahoe_project

python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
```

## Usage

```bash
./.venv/bin/python app/main.py
```

The application opens on a welcome screen, then guides you step by step: target partition selection, system download, EFI generation, and publishing the final instructions.

## Project structure

```
FuraxTahoe_project/
├── app/
│   ├── main.py              # Application entry point
│   ├── core/                # Business logic (disk, download, EFI)
│   │   ├── disk.py
│   │   └── downloader.py
│   └── ui/                  # CustomTkinter screens
│       ├── theme.py
│       └── partition_screen.py
├── assets/                  # Logo and graphic resources
├── vercel-site/             # Published instructions page
└── requirements.txt
```

## Roadmap

- [ ] Partition resizing module
- [ ] Full BaseSystem download integration
- [ ] Automatic EFI generation with Haswell/Tahoe patches
- [ ] Instructions page generation and publishing (Vercel)
- [ ] Testing on real hardware (ThinkPad L540)
- [ ] Windows support for disk detection (currently Linux-only, relies on `lsblk`)

## Contributing

Contributions are welcome, especially real-world feedback on how the Haswell iGPU actually behaves under Tahoe. Open an issue or a pull request.

## Disclaimer

Partitioning directly touches the disk's partition table. **Back up your data before use.** No guarantee of functionality is given, particularly regarding Haswell graphics acceleration under macOS Tahoe.

## License

Distributed under the [MIT](LICENSE) license.
