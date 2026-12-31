# Halo 2 for the Nintendo Switch (h2nx)

Halo 2 (original Xbox) running natively on a modded Nintendo Switch, built from your own disc on **Windows, a Mac or Linux**
with an installer that opens in your browser. The Switch then plays straight from your disc image.

This is a fork of [dukeflywalker/h2nx](https://github.com/dukeflywalker/h2nx), based on its version 1.1.0. The port itself is
that project's work: the game's own code is translated so that the Switch can run it directly. It is not an emulator. See
[what this fork changes](#what-this-fork-changes) and [what is still wrong](#known-bugs).

![The Scarab in Outskirts](docs/images/scarab.jpg)

<p align="center"><img src="docs/images/installer-choose.jpg" width="560" alt="The installer's page: the disc image, two options and the Build button"></p>

> [!NOTE]
> You need your own copy of the game. This repository contains no game data and no game code, and the file you build contains
> code from your copy: keep it to yourself, and please don't ask for a ready-made one.

**Also from this fork:** [Halo 3 for the Switch](https://github.com/Guilma/halo3-nx), with the same kind of installer.

## What you need

| | |
| --- | --- |
| The game | An image (`.iso` or `.xiso`) of the Halo 2 disc for the original Xbox, USA/Europe version |
| The console | A Switch that runs homebrew (custom firmware), with room on its SD card for the image |
| The computer | 20 GB free and an Internet connection |
| Time | 30 minutes to over an hour the first time. The next ones only redo what changed |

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
5. **Put your disc image on the card too**, in the same folder. The page copies it for you only if you split it:
   - **exFAT card**: copy your `.iso` as it is, whatever its name.
   - **FAT32 card**: click **Split the ISO**, then copy again.

You end up with this on the card. Never replace the whole `switch` folder: your other homebrew would be deleted.

```
/switch/h2nx/
    h2nx.nro
    vk_pipeline.cache, vk_pipeline.cache.id     (from Windows and Linux: the graphics, already prepared)
    Halo 2.iso                                  or halo2.xiso.00, halo2.xiso.01
```

For a new version, only `h2nx.nro` and the two graphics files change: the image and your saves stay where they are.

### 4. On the Switch

1. Hold **R** while you start an installed game: this opens the Homebrew Menu with all the console's memory. Then open **h2nx**.
   From the Album, there is not enough memory.
2. The first time, it asks how to play:
   - **Play from the disc image**: right away. Nothing is unpacked.
   - **Install to the card**: unpacks the game (about 4.5 GB), and can then delete the image.
   - **Processor speed**: 1020 MHz as usual, 1224 or 1785. Faster can smooth big fights, with more heat and less battery.
3. If you built on a Mac, the console then prepares the graphics for 15 to 25 minutes, once: keep it plugged in. Builds from
   Windows and Linux bring them ready-made.

[Playing](docs/PLAYING.md) has the controls, the settings inside the game and fixes for common problems.

### Without the page

Everything can be done from a terminal. `--terminal --help` lists the options:

```sh
bash "h2nx for Linux.sh" --terminal --disc "Halo 2.iso" --to 192.168.0.12:5000
bash "h2nx for Mac.command" --terminal --disc "Halo 2.iso" --to "/Volumes/SWITCH SD"
"h2nx for Windows.bat" --terminal --disc "Halo 2.iso" --to E:\
```

## What this fork changes

Compared with [dukeflywalker/h2nx](https://github.com/dukeflywalker/h2nx) version 1.1.0
([all the changes](https://github.com/dukeflywalker/h2nx/compare/main...Guilma:h2nx:main)). "Played" means on a console.

### On the Switch

| | Original | This fork | Checked |
| --- | --- | --- | --- |
| The game's files | The whole game folder, unpacked on the computer (4.5 GB) | `h2nx.nro` and your `.iso`: the game is read straight from the image | Played |
| Installing from the console | | The Switch unpacks the image to the card, and can then delete it | Tests on a computer |
| FAT32 cards | | The image in parts, read as one disc | Played |
| First start | | It asks once: play from the image or install, and the processor's speed | Played |
| When it can't start | | A clear message: opened from the Album, no disc image, an image that wasn't copied whole, a full card | The message for an incomplete image was seen on a console, the others on a computer |

### On the computer

| | Original | This fork | Checked |
| --- | --- | --- | --- |
| Installer | A Windows program, and commands on Linux | One page in the browser for Windows, Mac and Linux | See [below](#what-was-tested) |
| Mac | Not supported | Builds with its own tools, without Docker or a virtual machine | Played |
| `build.sh` | | `--on-switch` makes only `h2nx.nro`; `--with-disc` prepares the image too | Played |
| Preparing the graphics | Version 1.1.0 skipped part of them, without saying so | Fixed | Played |
| The graphics driver's download | Used as it comes | Checked, and refused if it isn't the expected file | Tests on a computer |
| Stopping a build | | Stop also stops the compilers inside the container | Tests on a computer |

## What works

From the original project, and kept here:

- **The campaign** at 30 frames per second, and an experimental 60, in the levels tried so far.
- **Up to 1080p docked and 720p handheld**, in real 16:9.
- **Split-screen multiplayer** with a second controller.
- **Settings inside the game**: frame rate, resolution, buttons, language, five CRT looks.
- **Saves and checkpoints.**

## Known bugs

| Bug | State |
| --- | --- |
| **Online play and System Link** don't work | Not done in the original either |
| **On a Mac, the graphics can't be prepared on the computer**: the first start on the Switch takes 15 to 25 minutes, once | The driver's PC copy only runs on Linux. Building on Linux or Windows avoids it |
| **On a Mac, the sound effects may not be read**: the game then plays without reverb or radio voices, and the page says so | Open. Building on Linux or Windows avoids it |
| **The first start's question** (image or install, processor's speed) is only asked once | To change the speed later, edit `cpu_mhz` in `switch/h2nx/h2nx start.txt` (0, 1224 or 1785). Delete that file to be asked again |
| **The experimental 60 frames per second** dips in busy fights, docked and handheld | From the original |
| **Some sounds** are slightly off | From the original |
| **Later levels** of the campaign have not all been tried | Played past The Arbiter so far |

To report a bug, open an [issue](https://github.com/Guilma/h2nx/issues) with `switch/h2nx/h2nx.log` from the card, or
`build/page.log` for the installer. Never attach the `.iso`, the `.nro` or files of the game. Bugs that also happen with the
original's own version belong [there](https://github.com/dukeflywalker/h2nx/issues).

## What was tested

| | |
| --- | --- |
| Playing | On one modded Switch, from the disc image, with builds made on a Mac, past the level The Arbiter |
| Mac | Complete builds with the page as it was before Windows and Linux were added. This version ran against simulated macOS commands, with Apple's own bash 3.2 |
| Linux | The launcher, the page, the container's command line, Stop and the copy, with the long steps pretended. **No complete build through this page yet**; the container itself is the original project's |
| Windows | The launcher and the page with a real Windows Python under Wine, and all of the installer's steps with a stand-in for WSL. **No complete build on a real Windows PC yet** |

If you try one of the last two, a word in the [issues](https://github.com/Guilma/h2nx/issues) helps, also when it works. The
original project's own [setup for Windows](https://github.com/dukeflywalker/h2nx/releases/latest) is a proven way to play, without
this fork's changes.

The tests need no game files: `bash tests/setup/test_page.sh Darwin`, the same with `Linux`, and
`python3 tests/setup/test_page_windows.py`.

## More

- [On a Mac](docs/MACOS.md), in more detail
- [Building with commands](docs/BUILDING.md), and what the build does
- [Playing](docs/PLAYING.md)

## Stay safe

Custom firmware is at your own risk. Keep a backup of your Switch's storage. Taking a modded Switch online can get it banned by Nintendo. This project comes with no warranty.

## Credits

h2nx stands on other people's work, most of all [halo2-recomp](https://github.com/dalves408/halo2-recomp) by dalves408 and [xboxrecomp](https://github.com/sp00nznet/xboxrecomp) by sp00nznet. [Everyone is listed here](THIRD_PARTY.md).

A lot of the work was done with AI (Claude).

## License and legal

h2nx's code is under the [GNU GPL v3](LICENSE).

Halo 2 © Microsoft Corporation. h2nx is not endorsed by or affiliated with Microsoft, Bungie or Nintendo. The screenshots were created under Microsoft's ["Game Content Usage Rules"](https://www.xbox.com/en-US/developers/rules) using assets from Halo 2, and aren't covered by the GPL. They're from a PC test build that uses the same renderer.
