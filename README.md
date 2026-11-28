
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


# FusionOS 8.0 Platinum --- Python Edition

A Windows-inspired desktop environment written in Python using PySide6 (Qt 6) and Tkinter.

## Features

-   Movable, resizable application windows and Start menu
-   Chromium-based browser with tabs
-   Fusion Store with WinGet downloads and installation
-   File Explorer and Notepad for real host files
-   Task Manager for Fusion application windows
-   Midnight, Graphite, Emerald and Pearl themes
-   Kali-inspired virtual terminal, calculator, Paint and virtual package manager

## 1. Install Python

Open Windows Command Prompt (CMD). Python 3.12 or 3.13 (64-bit) is recommended.

``` cmd
winget install --id Python.Python.3.13 -e
```

Alternatively, download Python from https://www.python.org/downloads/ and select **Add Python to PATH** in the installer. Include pip and Tcl/Tk (normally enabled by default).

Close CMD and open it again. Check Python:

``` cmd
py --version
py -m pip --version
```

If `py` is unavailable but `python` works, substitute `python` for `py` throughout this guide.

## 2. Install the required packages

``` cmd
py -m pip install --upgrade pip
py -m pip install PySide6
```

PySide6 installs the Qt components, including Qt WebEngine, through its dependencies. No separate Chromium installation is needed. Tkinter is part of the standard Python installation; do not install it using pip.

Verify the imports:

``` cmd
py -c "import tkinter; from PySide6.QtWebEngineWidgets import QWebEngineView; print('Dependencies OK')"
```

## 3. Check WinGet (optional, for the real app store)

``` cmd
winget --version
```

If it is missing, install or update **App Installer** by Microsoft from the Microsoft Store. The desktop can run without WinGet, but real Windows app downloads and installations require it. Internet access is needed for online browsing and downloads.

## 4. Start FusionOS

Save `fusion_platinum(2).py` in your Downloads folder. In CMD, run:

``` cmd
cd /d "%USERPROFILE%\Downloads"
py "fusion_platinum(2).py"
```

The quotation marks handle the parentheses in the filename. If you rename the file to `fusion_platinum.py`, use `py fusion_platinum.py` instead.

The Platinum desktop should open maximized. Leave CMD open to see any error messages.

## 5. Use the desktop

  ----------------------------------------------------------------------------------------
  Application                         Function
  ----------------------------------- ----------------------------------------------------
  Browser                             Open websites, search and create tabs

  Files                               Browse host files

  Store                               Get Windows apps or download installers

  Notepad                             Open and save text files

  Settings                            Change themes and toggle full screen

  Task Manager                        List open Fusion windows

  Virtual workspace                   Open the older MiniOS desktop and virtual terminal
  ----------------------------------------------------------------------------------------

The store uses real Windows Package Manager commands. Review installation prompts and obtain permission from the computer owner before installing software.

## 6. Virtual workspace and terminal

Click **Virtual workspace** or press `Ctrl+Alt+T`. You can also launch it directly from CMD:

``` cmd
py "fusion_platinum(2).py" --legacy
```

Inside the MiniOS terminal (not Windows CMD), try:

``` text
help
neofetch
ls -la
pwd
apt list
apt install clock
apt launch clock
```

These commands operate on the simulated filesystem and package catalog, not the real Linux kernel.

## 7. Troubleshooting

  -------------------------------------------------------------------------------------------------------------------------
  Problem                             Solution
  ----------------------------------- -------------------------------------------------------------------------------------
  `py` is not recognized              Reopen CMD after installing Python, or try `python`.

  `No module named PySide6`           Run `py -m pip install PySide6` using the same interpreter that starts the program.

  Tkinter missing                     Modify or reinstall Python with Tcl/Tk support enabled.

  File not found                      Check the folder and exact filename with `dir`.

  Browser fails to load               Check internet access and the Qt WebEngine import.

  Store reports WinGet is required    Install or update Microsoft App Installer.

  Download fails                      Check the store output, internet connection and WinGet version.
  -------------------------------------------------------------------------------------------------------------------------

## Saved data

-   `%USERPROFILE%\.fusion_platinum.json`: Platinum theme preferences.
-   `%USERPROFILE%\.minios2.json`: virtual files, directories and installed virtual packages.

The main Notepad saves real files to the location you select. Back up important files.

## Limitations

FusionOS Platinum is a desktop application, not a bootable operating system. It requires a host OS and Python. The virtual terminal, memory manager and kernel are simulations. Real Windows app installation is Windows-only. This guide is based on inspection of the supplied source code; GUI execution, live downloads and Windows compatibility were not tested for this README.
