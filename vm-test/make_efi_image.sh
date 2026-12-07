#!/usr/bin/env bash
# Builds a real GPT disk image with a FAT32 ESP partition containing
# the generated EFI tree, instead of relying on QEMU's `file=fat:rw:`
# folder-mount (which some firmware/OpenCore combinations appear to
# not expose a real "whole disk" BlockIo handle for, per source-level
# debugging of OcGetDiskPartitions()/InternalGetDiskHandle()).
#
# No sudo/root needed: builds the FAT32 filesystem directly as a file
# with mkfs.vfat, populates it with mtools (mcopy/mmd), then wraps it
# in a GPT image with sgdisk. No kernel loop devices involved.
set -euo pipefail
shopt -s nullglob

EFI_DIR="${1:?Usage: make_efi_image.sh <efi_dir> <output_img>}"
OUTPUT_IMG="${2:?Usage: make_efi_image.sh <efi_dir> <output_img>}"

ESP_MB=64
ESP_FILE="$(mktemp)"

truncate -s "${ESP_MB}M" "$ESP_FILE"
mkfs.vfat -F 32 -n EFIBOOT "$ESP_FILE" > /dev/null

copy_tree() {
    local src="$1" dest="$2"
    mmd -i "$ESP_FILE" -D s "$dest" 2>/dev/null || true
    for entry in "$src"/*; do
        name="$(basename "$entry")"
        if [ -d "$entry" ]; then
            copy_tree "$entry" "$dest/$name"
        else
            mcopy -i "$ESP_FILE" -o "$entry" "::$dest/$name"
        fi
    done
}

mmd -i "$ESP_FILE" ::EFI
copy_tree "$EFI_DIR/EFI" "/EFI"

# Wrap the FAT32 image in a GPT disk with a single ESP partition.
# Remove any previous image first: truncate on an existing file of
# the same size is a no-op, which left a stale GPT table behind and
# made sgdisk fail ("Could not create partition 1 from 2048 to 2047").
DISK_MB=$((ESP_MB + 4))
rm -f "$OUTPUT_IMG"
truncate -s "${DISK_MB}M" "$OUTPUT_IMG"
sgdisk --new=1:2048:0 --typecode=1:ef00 --change-name=1:"EFI System Partition" "$OUTPUT_IMG" > /dev/null

# Write the FAT32 image at the partition's start offset (sector 2048 * 512 bytes).
dd if="$ESP_FILE" of="$OUTPUT_IMG" bs=512 seek=2048 conv=notrunc status=none

rm -f "$ESP_FILE"
echo "Built $OUTPUT_IMG ($DISK_MB MiB, GPT + ESP)"
