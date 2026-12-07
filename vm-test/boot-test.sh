#!/usr/bin/env bash
# QEMU/OVMF boot test for the FuraxTahoe-generated EFI.
#
# Packs the generated EFI directory into a real GPT disk image with a
# FAT32 ESP (via make_efi_image.sh), rather than using QEMU's
# `file=fat:rw:` folder-mount. The latter was found NOT to expose a
# proper "whole disk" BlockIo handle to OpenCore's own partition
# scanning code (OcGetDiskPartitions/InternalGetDiskHandle in
# OcFileLib) - every attached disk failed with "OCPI: Partition table
# not supported" regardless of OVMF build or AHCI/virtio bus choice,
# tracked down by reading OpenCorePkg's source directly. A real GPT
# image is the closer approximation to how OpenCore actually sees a
# physical disk on real hardware.
#
# CPU model follows OSX-KVM's own documented guidance: Skylake-Client
# for Sonoma/Sequoia/Tahoe (not the real Haswell model - this is a
# QEMU/OVMF emulation requirement, unrelated to what SMBIOS/physical
# CPU the config.plist itself targets).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
OSX_KVM_DIR="$HOME/hackintosh/OSX-KVM"

EFI_DIR="${1:-/tmp/furaxtahoe_efi_test}"
BASESYSTEM_IMG="${2:-$PROJECT_ROOT/downloads/BaseSystem.img}"
VM_RAM_MB="${FURAXTAHOE_VM_RAM:-2560}"

if [ ! -d "$EFI_DIR/EFI/OC" ]; then
    echo "ERROR: $EFI_DIR does not look like a built EFI (no EFI/OC found)." >&2
    echo "Run efi_builder.build_efi() first." >&2
    exit 1
fi

OVMF_CODE="${FURAXTAHOE_OVMF_CODE:-$OSX_KVM_DIR/OVMF_CODE_4M.fd}"
OVMF_VARS_SRC="${FURAXTAHOE_OVMF_VARS:-$OSX_KVM_DIR/OVMF_VARS-1920x1080.fd}"

if [ ! -f "$OVMF_CODE" ]; then
    echo "ERROR: OVMF firmware not found at $OVMF_CODE" >&2
    exit 1
fi

# Fresh OVMF_VARS copy each run: NVRAM state shouldn't persist between
# test attempts while we're iterating on config.plist.
VARS_COPY="$SCRIPT_DIR/OVMF_VARS-test.fd"
cp "$OVMF_VARS_SRC" "$VARS_COPY"

EFI_IMG="$SCRIPT_DIR/efi-disk-test.img"
bash "$SCRIPT_DIR/make_efi_image.sh" "$EFI_DIR" "$EFI_IMG"

echo "Booting EFI from: $EFI_DIR"
echo "RAM allocated: ${VM_RAM_MB} MiB"
echo "Monitor: type 'quit' + Enter in this terminal to stop the VM."
echo

args=(
  -enable-kvm -m "$VM_RAM_MB"
  -cpu Skylake-Client,-hle,-rtm,kvm=on,vendor=GenuineIntel,+invtsc,vmware-cpuid-freq=on,+ssse3,+sse4.2,+popcnt,+avx,+aes,+xsave,+xsaveopt,check
  -machine q35
  -smp 2,cores=2,sockets=1
  -device qemu-xhci,id=xhci
  -device usb-kbd,bus=xhci.0 -device usb-tablet,bus=xhci.0
  -device isa-applesmc,osk="ourhardworkbythesewordsguardedpleasedontsteal(c)AppleComputerInc"
  -drive if=pflash,format=raw,readonly=on,file="$OVMF_CODE"
  -drive if=pflash,format=raw,file="$VARS_COPY"
  -smbios type=2
  -device ich9-intel-hda -device hda-duplex
  -device ich9-ahci,id=sata
  -drive id=EFIBoot,if=none,format=raw,file="$EFI_IMG"
  -device ide-hd,bus=sata.2,drive=EFIBoot
  -netdev user,id=net0,hostfwd=tcp::2222-:22 -device virtio-net-pci,netdev=net0,id=net0,mac=52:54:00:c9:18:27
  -monitor unix:"$SCRIPT_DIR/qemu-monitor.sock",server,nowait
  -vnc :5
  -device vmware-svga
  -debugcon file:"$SCRIPT_DIR/debug.log"
  -global isa-debugcon.iobase=0x402
)

if [ -f "$BASESYSTEM_IMG" ]; then
    echo "Attaching BaseSystem: $BASESYSTEM_IMG"
    args+=(
      -drive id=InstallMedia,if=none,file="$BASESYSTEM_IMG",format=raw
      -device ide-hd,bus=sata.3,drive=InstallMedia
    )
else
    echo "No BaseSystem.img found at $BASESYSTEM_IMG - will only test OpenCore itself booting, no installer."
fi

qemu-system-x86_64 "${args[@]}"
