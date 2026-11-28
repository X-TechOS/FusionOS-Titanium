
# FusionOS Titanium

Native Boot Edition — experimental x86-64 Linux distribution.

[Download the FusionOS build kit](fusion_titanium_build.zip)

## Features

- Debian Linux, XFCE desktop and LightDM login.
- Firefox ESR, GNOME Software, APT and Flatpak.
- Native C and x86-64 assembly launcher, built with CMake.
- BIOS and UEFI boot targets, networking and common hardware firmware.

## Requirements

A Debian 13 amd64 virtual machine with internet access, 40 GB free disk space and 8 GB RAM recommended.

## Build the ISO

Extract the ZIP and open a terminal inside Debian. Install the dependencies:

```sh
sudo apt update
sudo apt install live-build xorriso isolinux syslinux-common grub-pc-bin grub-efi-amd64-bin cmake build-essential libx11-dev qemu-system-x86 ovmf
```

From the extracted folder:

```sh
cd fusion_titanium
sudo bash build.sh
```

If successful, the script prints the output directory containing `live-image-amd64.hybrid.iso`, its SHA-256 checksum and a boot report.

## Test the OS

Replace the example path with the actual ISO path. Test both modes in QEMU:

```sh
bash test-boot.sh /path/to/live-image-amd64.hybrid.iso bios
bash test-boot.sh /path/to/live-image-amd64.hybrid.iso uefi
```

Check the desktop, browser, store, networking and audio in the virtual machine.

## Limitations

This is a build kit, not a finished ISO. Full ISO generation, boot and physical hardware compatibility remain unverified. Secure Boot is unverified; ARM and proprietary NVIDIA drivers are not supported by this build. No permanent installer or persistence is included. Test in a VM first.

