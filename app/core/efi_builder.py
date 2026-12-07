"""Assembles a patched OpenCore EFI for the ThinkPad L540 + Tahoe.

Takes OpenCore's Sample.plist as a base (not a config.plist copied
from elsewhere - Sample.plist is the vendor-documented starting point
for every key) and applies the patches defined in efi_patches.py.

OpenCore + all kexts are fetched fresh from their official GitHub
releases via kext_fetcher.py - nothing is vendored in this repo.

This module only WRITES into the output directory it's given - never
touches the system EFI partition directly. Writing the result to
/boot/efi (or an internal macOS partition) is a separate, explicit
step the caller must trigger on its own.
"""
from __future__ import annotations

import plistlib
import shutil
from collections.abc import Callable
from pathlib import Path

from core import efi_patches as patches
from core.kext_fetcher import fetch_all

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SSDT_SOURCE_DIR = PROJECT_ROOT.parent / "efi-build" / "SSDTTime" / "Results"

# Maps each KEXTS bundle name to the repo it comes from (as returned
# by kext_fetcher.fetch_all), and where inside that extraction the
# .kext actually lives - VirtualSMC nests its kexts one level deeper.
KEXT_SOURCE_REPO = {
    "Lilu.kext": ("Lilu", "Lilu.kext"),
    "VirtualSMC.kext": ("VirtualSMC", "Kexts/VirtualSMC.kext"),
    "SMCProcessor.kext": ("VirtualSMC", "Kexts/SMCProcessor.kext"),
    "SMCBatteryManager.kext": ("VirtualSMC", "Kexts/SMCBatteryManager.kext"),
    "WhateverGreen.kext": ("WhateverGreen", "WhateverGreen.kext"),
    "AppleALC.kext": ("AppleALC", "AppleALC.kext"),
    "IntelMausi.kext": ("IntelMausi", "IntelMausi.kext"),
    "VoodooPS2Controller.kext": ("VoodooPS2", "VoodooPS2Controller.kext"),
}

ProgressCallback = Callable[[str], None]


class EFIBuildError(RuntimeError):
    pass


def _require(path: Path, what: str) -> Path:
    if not path.exists():
        raise EFIBuildError(f"{what} not found at {path}")
    return path


def _apply_kernel_patches(config: dict) -> None:
    """Rebuilds Kernel > Add from scratch using efi_patches.KEXTS, in
    the exact declared order (load order matters: Lilu-derived
    plugins must come after Lilu).
    """
    new_add = []
    for bundle, executable, max_kernel in patches.KEXTS:
        entry = {
            "Arch": "x86_64",
            "BundlePath": bundle,
            "Comment": bundle.removesuffix(".kext"),
            "Enabled": True,
            "ExecutablePath": f"Contents/MacOS/{executable}" if executable else "",
            "MaxKernel": max_kernel or "",
            "MinKernel": "",
            "PlistPath": "Contents/Info.plist",
        }
        new_add.append(entry)

    for plugin_bundle, executable in patches.VOODOO_PS2_PLUGINS:
        new_add.append(
            {
                "Arch": "x86_64",
                "BundlePath": plugin_bundle,
                "Comment": executable,
                "Enabled": True,
                "ExecutablePath": f"Contents/MacOS/{executable}",
                "MaxKernel": "",
                "MinKernel": "",
                "PlistPath": "Contents/Info.plist",
            }
        )

    config["Kernel"]["Add"] = new_add
    config["Kernel"]["Quirks"].update(patches.KERNEL_QUIRKS)


def _apply_device_properties(config: dict) -> None:
    config["DeviceProperties"]["Add"][patches.IGPU_DEVICE_PATH] = dict(
        patches.IGPU_DEVICE_PROPERTIES
    )


def _apply_uefi_drivers(config: dict, drivers_dir: Path) -> None:
    """Prunes Sample.plist's UEFI > Drivers down to entries whose
    .efi file actually exists in the OpenCore release we downloaded,
    then makes sure the required ones are enabled.

    Sample.plist ships some stale/renamed entries (e.g. "HfsPlus.efi",
    which is actually named "OpenHfsPlus.efi" in current OpenCore
    releases) - leaving those Enabled=True makes OpenCore halt on a
    critical error at boot ("Driver X cannot be found!"), as found
    while testing this exact EFI in a QEMU/OVMF VM.
    """
    available_files = {p.name for p in drivers_dir.iterdir()} if drivers_dir.exists() else set()

    config["UEFI"]["Drivers"] = [
        d for d in config["UEFI"]["Drivers"]
        if not d["Enabled"] or d["Path"] in available_files
    ]

    existing_by_path = {d["Path"]: d for d in config["UEFI"]["Drivers"]}
    for driver_name in patches.REQUIRED_DRIVERS:
        if driver_name not in available_files:
            raise EFIBuildError(
                f"Required driver {driver_name} is missing from the downloaded "
                f"OpenCore release's Drivers/ directory."
            )
        if driver_name in existing_by_path:
            existing_by_path[driver_name]["Enabled"] = True
        else:
            config["UEFI"]["Drivers"].append(
                {
                    "Arguments": "",
                    "Comment": "",
                    "Enabled": True,
                    "HideVerbose": False,
                    "LoadEarly": driver_name == "OpenRuntime.efi",
                    "Path": driver_name,
                }
            )


def _apply_acpi(config: dict) -> None:
    config["ACPI"]["Add"] = [
        {"Comment": comment, "Enabled": True, "Path": filename}
        for filename, comment in patches.SSDT_FILES
    ]
    config["ACPI"]["Patch"] = [dict(p) for p in patches.ACPI_PATCHES]


def _apply_misc_and_platform(config: dict) -> None:
    config["Misc"]["Security"].update(patches.MISC_SECURITY)
    config["Misc"]["Security"]["ScanPolicy"] = patches.SCAN_POLICY
    config["Booter"]["Quirks"].update(patches.BOOTER_QUIRKS)
    config["PlatformInfo"]["Generic"]["SystemProductName"] = patches.SMBIOS_MODEL


def build_config_plist(sample_plist_path: Path, drivers_dir: Path) -> dict:
    """Builds the patched config.plist in memory from a given
    Sample.plist path. Pure function otherwise: no filesystem writes.
    `drivers_dir` must point at the actual Drivers/ folder being
    shipped, so driver entries can be validated against real files.
    """
    config = plistlib.load(open(sample_plist_path, "rb"))
    _apply_kernel_patches(config)
    _apply_device_properties(config)
    _apply_uefi_drivers(config, drivers_dir)
    _apply_acpi(config)
    _apply_misc_and_platform(config)
    return config


def _copy_opencore_tree(opencore_dir: Path, outdir: Path) -> None:
    oc_source = _require(opencore_dir / "X64" / "EFI" / "OC", "OpenCore OC/ tree")
    oc_dest = outdir / "EFI" / "OC"
    if oc_dest.exists():
        shutil.rmtree(oc_dest)
    shutil.copytree(oc_source, oc_dest)

    boot_source = opencore_dir / "X64" / "EFI" / "BOOT"
    if boot_source.exists():
        boot_dest = outdir / "EFI" / "BOOT"
        if boot_dest.exists():
            shutil.rmtree(boot_dest)
        shutil.copytree(boot_source, boot_dest)


def _copy_kexts(extracted_repos: dict[str, Path], outdir: Path) -> None:
    kexts_dest = outdir / "EFI" / "OC" / "Kexts"
    kexts_dest.mkdir(parents=True, exist_ok=True)

    executables_by_bundle = {bundle: exe for bundle, exe, _max_kernel in patches.KEXTS}

    for bundle_name, (repo, relative_path) in KEXT_SOURCE_REPO.items():
        repo_dir = _require(extracted_repos.get(repo, Path("/nonexistent")), f"Extracted {repo}")
        src = _require(repo_dir / relative_path, f"{bundle_name} inside {repo}")
        dest = kexts_dest / bundle_name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(src, dest)

        # Same discipline as the UEFI drivers fix: don't trust that
        # the hardcoded executable name in efi_patches.KEXTS still
        # matches what the downloaded release actually ships - verify
        # against the kext's own Info.plist instead of assuming.
        expected_exe = executables_by_bundle.get(bundle_name)
        if expected_exe:
            info_path = dest / "Contents" / "Info.plist"
            info = _require(info_path, f"{bundle_name}'s Info.plist")
            actual_exe = plistlib.load(open(info, "rb")).get("CFBundleExecutable")
            if actual_exe != expected_exe:
                raise EFIBuildError(
                    f"{bundle_name}: expected executable '{expected_exe}' "
                    f"(from efi_patches.py) but the downloaded release's "
                    f"Info.plist declares CFBundleExecutable='{actual_exe}'. "
                    f"Update efi_patches.KEXTS to match."
                )


def _copy_ssdts(outdir: Path) -> None:
    acpi_dest = outdir / "EFI" / "OC" / "ACPI"
    acpi_dest.mkdir(parents=True, exist_ok=True)

    for filename, _comment in patches.SSDT_FILES:
        src = _require(SSDT_SOURCE_DIR / filename, f"SSDT file {filename}")
        shutil.copy2(src, acpi_dest / filename)


def build_efi(
    outdir: Path,
    cache_dir: Path,
    on_progress: ProgressCallback | None = None,
) -> Path:
    """Downloads everything needed and writes the full patched EFI
    tree (EFI/BOOT, EFI/OC/*) to `outdir`.
    """
    if on_progress:
        on_progress("Fetching OpenCore and kexts from GitHub…")
    extracted = fetch_all(cache_dir, on_progress=on_progress)

    opencore_dir = extracted["OpenCorePkg"]
    sample_plist_path = _require(
        opencore_dir / "Docs" / "Sample.plist", "OpenCore Sample.plist"
    )

    outdir.mkdir(parents=True, exist_ok=True)

    if on_progress:
        on_progress("Copying OpenCore tree…")
    _copy_opencore_tree(opencore_dir, outdir)

    if on_progress:
        on_progress("Copying kexts…")
    _copy_kexts(extracted, outdir)

    if on_progress:
        on_progress("Copying SSDTs…")
    _copy_ssdts(outdir)

    if on_progress:
        on_progress("Writing config.plist…")
    config = build_config_plist(sample_plist_path, drivers_dir=outdir / "EFI" / "OC" / "Drivers")
    config_path = outdir / "EFI" / "OC" / "config.plist"
    with open(config_path, "wb") as f:
        plistlib.dump(config, f)

    # Sanity check: re-read what we just wrote, same discipline as
    # every manual config.plist edit earlier in this project.
    with open(config_path, "rb") as f:
        plistlib.load(f)

    if on_progress:
        on_progress("EFI build complete.")

    return outdir
