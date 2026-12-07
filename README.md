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
| Tahoe BaseSystem download (`macrecovery.py`) | ✅ |
| Patched EFI/OpenCore generation (Haswell + Tahoe) | ✅ |
| QEMU/OVMF boot test harness | ✅ |
| Local instructions page generation | ✅ |
| Full app flow wired up (welcome → partition → download → EFI → instructions) | ✅ |
| Assisted partition resizing | 🚧 |
| Writing the installer to an internal partition (no USB) | 🚧 |
| QR code + publishing the instructions page (Vercel) | 🚧 |

## Tech stack

- **UI**: [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter), clean and rounded interface, no macOS dependency
- **Partitioning**: `lsblk` (read), `parted` / `gdisk` (write)
- **EFI download**: `macrecovery.py`, the official [Acidanthera/OpenCorePkg](https://github.com/acidanthera/OpenCorePkg) tool
- **Kexts/OpenCore**: fetched live from GitHub releases (Lilu, VirtualSMC, WhateverGreen, AppleALC, VoodooPS2, IntelMausi) - nothing vendored in the repo
- **Bootloader**: [OpenCore](https://github.com/acidanthera/OpenCorePkg) 1.0.8+
- **Testing**: QEMU/OVMF VM harness (`vm-test/`) boots the generated EFI exactly as a real machine would, before anyone touches real hardware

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
│   ├── main.py              # Application entry point, wires all screens together
│   ├── core/                # Business logic
│   │   ├── disk.py          # Read-only disk/partition detection
│   │   ├── downloader.py    # BaseSystem download (wraps macrecovery.py)
│   │   ├── kext_fetcher.py  # Downloads OpenCore + kexts from GitHub releases
│   │   ├── efi_patches.py   # Every config.plist patch, as data
│   │   ├── efi_builder.py   # Assembles the patched EFI tree
│   │   └── instructions.py  # Renders the local instructions HTML page
│   ├── ui/                  # CustomTkinter screens
│   │   ├── theme.py
│   │   ├── partition_screen.py
│   │   ├── download_screen.py
│   │   ├── efi_build_screen.py
│   │   └── instructions_screen.py
│   └── vendor/              # macrecovery.py + this ThinkPad's own SSDT files
├── assets/                  # Logo and graphic resources
├── vercel-site/             # Instructions page template assets (logo)
├── vm-test/                 # QEMU/OVMF boot test harness
└── requirements.txt
```

## Roadmap

- [ ] Partition resizing module
- [ ] Writing the installer to an internal partition (no USB)
- [ ] QR code generation + publishing the instructions page (Vercel)
- [ ] Testing on real hardware (ThinkPad L540)
- [ ] Windows support for disk detection (currently Linux-only, relies on `lsblk`)

### Known findings from VM testing

A QEMU/OVMF boot test (see `vm-test/`) of the generated EFI uncovered and fixed several real bugs before they could ever reach real hardware:
- OpenCore's own `Sample.plist` references a stale driver name (`HfsPlus.efi`, actually `OpenHfsPlus.efi` in current releases)
- QEMU's folder-mounted FAT drive (`file=fat:rw:`) doesn't expose a real "whole disk" handle to OpenCore's partition scanner - a real GPT disk image is required instead
- `ScanPolicy`'s filesystem bits are at positions 8-14 (APFS/HFS/ESP/NTFS/etc.), not 0-3 as an earlier pass mistakenly assumed

With these fixed, OpenCore's boot menu correctly lists both the EFI partition and the Tahoe BaseSystem installer. Actually selecting and completing the install in the VM remains to be verified (no interactive VNC/keyboard access was available during testing; also no guarantee that macOS Tahoe can even load this far on the HD 4600 - QEMU's emulated GPU is a different beast than the real Haswell iGPU this project ultimately targets).

## Contributing

Contributions are welcome, especially real-world feedback on how the Haswell iGPU actually behaves under Tahoe. Open an issue or a pull request.

## Disclaimer

Partitioning directly touches the disk's partition table. **Back up your data before use.** No guarantee of functionality is given, particularly regarding Haswell graphics acceleration under macOS Tahoe.

## License

Distributed under the [MIT](LICENSE) license.
