# Halo 2 for the Nintendo Switch

Halo 2 (original Xbox) running natively on a modded Nintendo Switch, built from your own disc on **Windows, a Mac or Linux**
with an installer that opens in your browser.

This is a fork of [dukeflywalker/h2nx](https://github.com/dukeflywalker/h2nx) 1.1.0, which did the port itself: the game's
own code is translated to C, and frames are drawn by a native Vulkan renderer. It is not an emulator. This fork adds the
installer, playing straight from the disc image, and building on a Mac: see [what it changes](#what-this-fork-changes) and
[what is still wrong](#known-bugs).

<p align="center"><img src="docs/images/installer-choose.jpg" width="560" alt="The installer's page: the disc image, two options and the Build button"></p>

> [!NOTE]
> You need your own copy of the game. This repository contains no game data and no game code, and the file you build
> contains code from your copy: keep it to yourself.

> [!IMPORTANT]
> The campaign plays at 30 frames per second, with saves, in the levels tried so far (past The Arbiter). Split screen works.
> There is no online play.

**Also from this fork:** [Halo 3 for the Switch](https://github.com/Guilma/halo3-nx), with the same kind of installer.

## What you need

| | |
| --- | --- |
| The game | An image (`.iso` or `.xiso`) of the Halo 2 disc for the original Xbox, USA/Europe version. The build checks its files and tells you if it is another one |
| The console | A Switch that runs homebrew (custom firmware), with room on its SD card for the image |
| The computer | 20 GB free and an Internet connection. More memory makes the build faster |
| Time | From 30 minutes to over an hour for the first build. The next ones only redo what changed |

| System | Version |
| --- | --- |
| Windows | 10 or 11, 64-bit. The build runs in the Windows Subsystem for Linux (WSL), a part of Windows that the installer sets up |
| macOS | 13 or newer, Apple silicon or Intel |
| Linux | Any x86-64 distribution with Podman or Docker. The installer offers to add Podman |

## How to use it

### 1. Download this project

Click **Code**, then **Download ZIP** at the top of this page, and extract the whole archive. Or:

```sh
git clone https://github.com/Guilma/h2nx.git
```

There is nothing else to fetch: the installer downloads the tools and the game's 1.5 update itself.

### 2. Start the installer

#### Windows

1. Right-click the ZIP, **Extract All**. Do not start it from inside the archive. Keep the folder and your `.iso` on a drive of
   the PC, not on a network share.
2. In the extracted folder, double-click **`h2nx for Windows.bat`**. You can also drop your `.iso` on it.
3. If Windows shows a blue "Windows protected your PC" window, click **More info**, then **Run anyway**: the file is not signed.
4. A black window opens, then the page in your browser. Keep the black window open.

If Python is missing, it is installed with Windows' own `winget`. If WSL is missing, Windows asks for permission to install it
when you click **Build**, and may have to restart: start the same file again afterwards, it carries on. The build gets a small
Debian of its own, named `h2nx-page`, and leaves your other Linux systems alone. To remove it: `wsl --unregister h2nx-page`.

#### Mac

1. Open **Terminal** (in Applications, Utilities).
2. Type `bash` and a space, drag **`h2nx for Mac.command`** from the extracted folder onto the window, and press Enter. You can
   drag your `.iso` after it, on the same line.
3. The page opens in your browser. Keep Terminal open.

Go through Terminal rather than double-clicking: macOS blocks files that come from the Internet and are not signed. If Apple's
tools, Homebrew or devkitPro are missing, the installer adds them; macOS then asks for your password.

#### Linux

1. Open a terminal in the extracted folder.
2. Run:

   ```sh
   bash "h2nx for Linux.sh"
   ```

   You can put the path of your `.iso` after it.
3. If neither Podman nor Docker is there, it shows the command that installs Podman and asks before running it with `sudo`. Then
   the page opens in your browser. Keep the terminal open.

To choose the image in a window, `zenity` or `kdialog` is needed; without them, the page asks for its path.

### 3. On the page, the same on the three systems

The page is in English. It is served by the program on your computer, to your computer alone, and sends nothing to the Internet.

1. **Choose** your Halo 2 image.
2. Leave the options as they are, unless your SD card is FAT32:

   | Option | What it does |
   | --- | --- |
   | Prepare the image for the SD card too | Splits the image into parts that a FAT32 card accepts (it refuses files over 4 GB) |
   | Full sound effects | Reverb and radio voices. Untick it only if that step fails |

3. Click **Build**. You can stop at any time: the next build carries on from there.

   <img src="docs/images/installer-build.jpg" width="460" alt="The installer while it builds, with its steps and a progress bar">

4. When it is ready, **copy it to the Switch** from the page:
   - **SD card in the computer**: click **Copy to** followed by the card's name.
   - **Wi-Fi**: on the Switch, open the FTP screen of Sphaira or ftpd. Type the address it shows (like `192.168.0.12:5000`) and
     click **Copy over Wi-Fi**.

   The next times, only what changed is copied.

   <details><summary>The page when it is ready</summary><img src="docs/images/installer-copy.jpg" width="460" alt="The files that were built, splitting for FAT32, copying to the SD card or over Wi-Fi, and the next steps"></details>

5. **Your disc image has to be on the card too**, in the same folder. An exFAT card takes your `.iso` as it is, whatever its
   name: copy it there yourself. A FAT32 card refuses files over 4 GB: click **Split the ISO**, then copy from the page again,
   and the parts go with the rest.

### Copying by hand

Copy the files of the folder `out/switch/h2nx` to `/switch/h2nx` on the card (make that folder if it is not there), and put
your disc image with them:

- **exFAT card**: the `.iso` as it is.
- **FAT32 card**: it refuses files over 4 GB. Click **Split the ISO** on the page and copy all the parts together.

```
/switch/h2nx/
    h2nx.nro
    vk_pipeline.cache       made on Windows and Linux only: the graphics, already prepared
    vk_pipeline.cache.id
    Halo 2.iso              or its parts: halo2.xiso.00, halo2.xiso.01
```

For a new version, copy `h2nx.nro` and the two `vk_pipeline` files again. The image and your saves stay where they are. Never
replace the whole `switch` folder: your other homebrew would be deleted.

### 4. On the Switch

1. Hold **R** while you start an installed game: this opens the Homebrew Menu with all the console's memory. Then open
   **h2nx**. From the album, there is not enough memory.
2. The first time, it asks how to play:

   | Choice | What it does |
   | --- | --- |
   | Play from the disc image | Starts right away. Nothing is unpacked, and the image stays on the card |
   | Install to the card | Unpacks the game (about 4.5 GB), and can then delete the image |
   | Processor speed | 1020 MHz as usual, 1224 or 1785. Faster can smooth big fights, with more heat and less battery |

3. After a build made on a Mac, the console then prepares its graphics for 15 to 25 minutes, once: keep it plugged in. Builds
   from Windows and Linux bring them ready-made.
4. In the game, **Settings**, then **h2nx Settings** changes the frame rate, the resolution, the buttons, the language and the
   CRT looks.

[Playing](docs/PLAYING.md) has the controls, every setting, and fixes for common problems.

### Without the page

Everything can be done from a terminal. `--terminal --help` lists the options:

```sh
bash "h2nx for Linux.sh" --terminal --disc "Halo 2.iso" --to 192.168.0.12:5000
bash "h2nx for Mac.command" --terminal --disc "Halo 2.iso" --to "/Volumes/SWITCH SD"
"h2nx for Windows.bat" --terminal --disc "Halo 2.iso" --to E:\
```

Everything is made inside this folder: delete it to start afresh or to get the room back. On Windows the build is inside WSL, and
`wsl --unregister h2nx-page` removes it.

## What this fork changes

Compared with [dukeflywalker/h2nx](https://github.com/dukeflywalker/h2nx) 1.1.0
([every change, line by line](https://github.com/dukeflywalker/h2nx/compare/main...Guilma:h2nx:main)).

"Played" means that it was in a build played on a console. "Not seen yet" means that it was only checked on a computer.

### Installation

| | Original | This fork | Checked |
| --- | --- | --- | --- |
| Building | A setup program on Windows, commands on Linux | One file to start on Windows, a Mac or Linux, then the same page | See [What was tested](#what-was-tested) |
| Mac | Not supported | Builds with its own tools, without Docker or a virtual machine | Played |
| Files on the card | The whole game folder, unpacked on the computer | `h2nx.nro` and your `.iso` | Played |
| FAT32 cards | | The image is split, and the game reads the parts as one disc | Played |
| Stopping | | Stop also stops the compilers inside the container, and the next build carries on | Tests on a computer |
| The game's 1.5 update | Looked for in halo2-recomp's newest release, where it is no longer found since 1.2.6: the build stops | Taken from release 1.2.5, and refused if it is not the expected file | Downloaded, and used in a complete build on Linux |
| Graphics driver | Downloaded and used as it comes | Compared with the expected file, and refused if it is another one | Tests on a computer |
| Commands | | `build.sh --on-switch` makes only `h2nx.nro`; `--with-disc` prepares the image too | Played |

### In the game

| Change | Effect | Checked |
| --- | --- | --- |
| The game is read straight from the disc image | Nothing to unpack before playing | Played |
| The console can unpack the image itself, then delete it | The image does not have to stay on the card | Not seen yet |
| A question on the first start: image or install, and the processor's speed | No file to edit | Played |
| Clear messages when the game can't start: opened from the album, no image, an image that was not copied whole, a full card | You know what to do | The one about an incomplete image was seen on a console, the others not yet |
| The build prepares all of the game's graphics again: 1.1.0 left part of them out without saying so | Less work for the console while playing | Played |

## Known bugs

| Bug | State |
| --- | --- |
| **Online play and System Link** do not work | Not done, in the original either |
| **Built on a Mac, the first start is long**: the console prepares its graphics for 15 to 25 minutes, once | The computer version of the graphics driver only runs on Linux. Building on Windows or Linux avoids it |
| **Built on a Mac, reverb and radio voices can be missing**: the page says so when it happens | Open. Building on Windows or Linux avoids it |
| **The first start's question** is only asked once | To change the speed later, edit `cpu_mhz` in `/switch/h2nx/h2nx start.txt` (0, 1224 or 1785). Delete that file to be asked again |
| **60 frames per second** (experimental) dips in big fights | From the original |
| **Some sounds** are slightly off | From the original |
| **Later levels** have not all been tried | Played past The Arbiter so far |

To report a bug, open an [issue](https://github.com/Guilma/h2nx/issues) and attach `/switch/h2nx/h2nx.log` from the card, or
`build/page.log` from this folder for the installer. Say what your Switch is, handheld or docked, and which level. Never attach
the `.iso`, the `.nro` or files of the game.

## What was tested

| | |
| --- | --- |
| Playing | The campaign past The Arbiter, from the disc image, on one modded Switch, with builds made on a Mac |
| Mac | Builds made on a Mac with an earlier version of this installer. This version ran against simulated macOS commands, with Apple's own bash 3.2 |
| Linux | The launcher, the page, Stop and the copy, with the long steps simulated. The container that compiles is the original project's. A complete build was made from nothing on Ubuntu 26.04, with the launcher in a terminal and the computer's own tools: 28 minutes on a 4-core PC. **A complete build in the container has not been done yet** |
| Windows | The launcher and the page with real Windows programs under Wine, and every step with a stand-in for WSL. **A complete build on a real Windows PC has not been done yet** |

If you try one of the last two, tell us in the [issues](https://github.com/Guilma/h2nx/issues), also when it works. Meanwhile, the
original project's [setup for Windows](https://github.com/dukeflywalker/h2nx/releases/latest) is a proven way to play, without
this fork's changes.

Each launcher has its tests in [`tests/setup`](tests/setup) (`test_page.sh`, `test_page_windows.py`). They need no game files.

## In this repository

| Folder | Contents |
| --- | --- |
| `installer/page/` | This fork's installer: the page and what runs behind it |
| `installer/windows/` | The original project's setup program for Windows |
| `scripts/` | The build, step by step |
| `nx/` | The Switch side: start, disc image, settings, sound, Vulkan renderer |
| `halo2-native-tu15/` | What is specific to Halo 2: fixes, smooth movement at 60, the 1.5 update's checks |
| `xboxrecomp-toolkit/` | The translator, and the Xbox system that the game runs on |
| `third_party/` | The CRT looks and the text renderer, with their licences |
| `docs/` | [On a Mac](docs/MACOS.md), [building with commands](docs/BUILDING.md), [playing](docs/PLAYING.md) |

## Credits

- **[dukeflywalker](https://github.com/dukeflywalker/h2nx)**: h2nx, the port this fork starts from.
- **[dalves408](https://github.com/dalves408/halo2-recomp)**: halo2-recomp, the PC port h2nx is based on.
- **[sp00nznet](https://github.com/sp00nznet/xboxrecomp)**: xboxrecomp, the translator and the Xbox system.
- **[sBananz](https://github.com/sBananz/SSX3NX)** and **[DevCrashDay](https://github.com/DevCrashDay/OpenTrickyNX)**: SSX3NX and
  OpenTrickyNX, the Vulkan renderer and the Switch work it comes from.
- **[xemu](https://github.com/xemu-project/xemu)**: the Xbox's sound and graphics chips.
- **[haloce-nx](https://github.com/nx-mod/haloce-nx)**: the idea of unpacking the disc image on the Switch.
- **[devkitPro](https://devkitpro.org) and [switchbrew](https://github.com/switchbrew/libnx)**: devkitA64 and libnx.
- Everyone else, with every licence: [THIRD_PARTY.md](THIRD_PARTY.md).

A lot of the work, in the original and in this fork, was done with AI (Claude).

## Legal

Unofficial fan port with no affiliation to Microsoft, Bungie or Nintendo. "Halo" is a trademark of Microsoft. You provide your
own legally obtained copy of the game. Running homebrew requires custom firmware, which violates Nintendo's terms and can get a
console banned. There is no warranty: keep a backup of your console's storage.

Halo 2's 1.5 update is not in this repository. As in the original, the build downloads it from
[halo2-recomp](https://github.com/dalves408/halo2-recomp)'s release 1.2.5 and applies it to the files of your disc.

Source code is under the GPL-3.0 license (see [LICENSE](LICENSE)). Parts from other projects keep their own licences, listed in
[THIRD_PARTY.md](THIRD_PARTY.md).
