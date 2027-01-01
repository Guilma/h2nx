# Halo 2 for the Nintendo Switch

> [!CAUTION]
> **BETA branch: multiplayer, never tested on a Switch.** The real game played it, but only on a computer and without a picture.
> On the console it may be slow, crash, or not connect at all. To play, take the
> [main version](https://github.com/Guilma/h2nx) instead.

Halo 2 (original Xbox) running natively on a modded Nintendo Switch, built from your own disc on **Windows, a Mac or Linux**
with an installer that opens in your browser. This branch adds **multiplayer between consoles**, and a server to play with
friends in other homes.

This is a fork of [dukeflywalker/h2nx](https://github.com/dukeflywalker/h2nx) 1.1.0, which did the port itself: the game's
own code is translated to C, and frames are drawn by a native Vulkan renderer. It is not an emulator. This fork adds the
installer, playing straight from the disc image, building on a Mac, System Link and its server: see
[what it changes](#what-this-fork-changes) and [what is still wrong](#known-bugs).

<p align="center"><img src="docs/images/installer-choose.jpg" width="560" alt="The installer's page: the disc image, two options and the Build button"></p>

> [!NOTE]
> You need your own copy of the game. This repository contains no game data and no game code, and the file you build
> contains code from your copy: keep it to yourself.

| | State |
| --- | --- |
| Campaign | **Played on a console**, at 30 frames per second and with saves, past The Arbiter so far |
| Split screen | **Played on a console** |
| Multiplayer between consoles | **Never tested on a Switch.** On a computer, real copies of the game play whole matches together, without a picture |
| The server for Windows, Mac and Linux | **Never tested with a Switch.** On Linux, up to four copies of the game played through it. Not run on a real Windows PC or Mac |
| Xbox Live, Map Packs, co-op between consoles | Not there |

If you try the multiplayer, tell us in the [issues](https://github.com/Guilma/h2nx/issues) how it went, also when it works.

**Also from this fork:** [Halo 3 for the Switch](https://github.com/Guilma/halo3-nx), with the same kind of installer.

## What you need

| | |
| --- | --- |
| The game | An image (`.iso` or `.xiso`) of the Halo 2 disc for the original Xbox, USA/Europe version. The build checks its files and tells you if it is another one |
| The console | A Switch that runs homebrew (custom firmware), with room on its SD card for the image |
| The computer | 20 GB free and an Internet connection. More memory makes the build faster |
| Time | From 30 minutes to over an hour for the first build. The next ones only redo what changed |
| To play between consoles | Wi-Fi. With friends in other homes, one of you also needs a computer that stays on during the game |

| System | Version |
| --- | --- |
| Windows | 10 or 11, 64-bit. The build runs in the Windows Subsystem for Linux (WSL), a part of Windows that the installer sets up |
| macOS | 13 or newer, Apple silicon or Intel |
| Linux | Any x86-64 distribution with Podman or Docker. The installer offers to add Podman |

## How to use it

### 1. Download this project

Check that the button at the top left of this page says `beta-multiplayer-untested`. Click **Code**, then **Download ZIP**, and
extract the whole archive. Or:

```sh
git clone -b beta-multiplayer-untested https://github.com/Guilma/h2nx.git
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
   | Multiplayer | Opens the page described [below](#5-play-with-others) |

3. After a build made on a Mac, the console then prepares its graphics for 15 to 25 minutes, once: keep it plugged in. Builds
   from Windows and Linux bring them ready-made.
4. In the game, **Settings**, then **h2nx Settings** changes the frame rate, the resolution, the buttons, the language, System
   Link and the CRT looks.

[Playing](docs/PLAYING.md) has the controls, every setting, and fixes for common problems.

### 5. Play with others

<img src="docs/images/multiplayer-page.jpg" width="560" alt="The Multiplayer page: System Link, Server and Play">

<sub>Drawn on a computer by the code that draws it on the console, with another font.</sub>

1. Open h2nx and **hold −** straight away, until this page is there.
2. Turn **System Link** on. It is off until you do.
3. Only if a friend runs a server: choose **Server** and type its address.
4. Choose **Play**. In the game's main menu, choose **System Link**. **One player creates a game, on a Switch too**, and the others
   find it in their list.

| Who you can play with | What to do |
| --- | --- |
| Other Switches with h2nx, on the same network | Nothing: their games are in the list |
| PCs, Steam Decks and Android phones with [halo2-recomp](https://github.com/dalves408/halo2-recomp), on the same network | Nothing either |
| Friends in other homes | One of you runs the server below. The others type its address |
| A halo2-recomp dedicated server | Type its address |
| [XLink Kai](https://www.teamxlink.co.uk) players who use h2nx or halo2-recomp | See [Playing](docs/PLAYING.md#xlink-kai) |

> [!WARNING]
> Nintendo can ban a modded console that goes online. h2nx only talks to your own network and to the addresses you type, but the
> console itself may contact Nintendo as soon as it has Wi-Fi. Use what you normally use against that.

### 6. Run a server

Only for friends in other homes, and one computer is enough. Start the file for your system:

| System | File |
| --- | --- |
| Windows | Double-click **`h2nx server for Windows.bat`** |
| Mac | In Terminal: `bash`, a space, then drag **`h2nx server for Mac.command`** onto the window |
| Linux | `bash "h2nx server for Linux.sh"` |

It asks for one of two ways to play:

1. **Meeting point**: the players create the games, on a Switch too. It needs nothing else.
2. **Always open**: the computer hosts a game all day, with bots. It needs Docker or Podman, and your `.iso`.

Then send **UDP port 30740** to that computer on your router, and give your friends your Internet address.
[Multiplayer server](docs/SERVER.md) explains every step, the options and what to do when it doesn't work.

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
([every change, line by line](https://github.com/dukeflywalker/h2nx/compare/main...Guilma:h2nx:beta-multiplayer-untested)).

"Played" means that it was in a build played on a console. "Not seen yet" means that it was only checked on a computer. "Real
games on a computer" means that copies of Halo 2 played together on a PC, without a picture: see
[What was tested](#what-was-tested).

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

### Multiplayer between consoles

In h2nx 1.1.0 the Xbox's network chip was switched off. The network code comes from
[halo2-recomp](https://github.com/dalves408/halo2-recomp), which made System Link work on PC. **None of this has been seen on a
Switch yet.**

| Change | Effect | Checked |
| --- | --- | --- |
| The Xbox's network chip works with the Switch's memory, and its traffic goes over Wi-Fi | System Link with other Switches, PCs and servers | Real games on a computer, and tests against halo2-recomp's own code |
| The Xbox's packet encryption (DES) done in software | 1.1.0 left packets as they were on the Switch: no other machine could have read them | Real games on a computer, and published values |
| A faster key exchange when a player joins | 2 ms instead of 54 on the same computer. Not timed on a console | Tests on a computer, compared with exact results |
| Hosting Assault with a player on another machine | Froze the lobby. The fix is halo2-recomp's | In the build, not tried |
| The link opens again after sleep or a change of network | System Link works again without closing h2nx | Tests on a computer |
| A network identity for each console, made at random | Two Switches can meet | Real games on a computer |
| **System Link** in h2nx Settings, off at first | System Link sends nothing until you turn it on | Real games on a computer |
| The Multiplayer page (hold − as h2nx starts) | The server's address is typed on the console, without taking the card out | Its files and its drawing, on a computer |

### The server

h2nx 1.1.0 has none.

| Change | Effect | Checked |
| --- | --- | --- |
| A meeting point for Windows, Mac and Linux | Switches in different homes play together, and one of them creates the game | Real games on a Linux computer, also over a slow connection that loses packets. Not run on a real Windows PC or Mac |
| A newcomer has to answer before it is sent anything | Nobody can use the server to flood somebody else | Tests on a computer |
| halo2-recomp's dedicated server, started by ours | A game that is always open, with bots | Its command only, with a stand-in for Docker |

## Known bugs

| Bug | State |
| --- | --- |
| **Multiplayer has never been tested on a Switch** | It works on a computer. On the console, its speed, its Wi-Fi and the Multiplayer page are unknown |
| **The server's Windows and Mac files** have not run on real machines | It works on Linux |
| **When the console that created the game goes away**, the match stands still for about 35 seconds | Then the game hands it over and it goes on, or ends if only one player is left |
| **On a bad connection, a game can leave the list for a second** | The game drops a host it has not heard for 2 seconds. If **A** brings you to a lobby of your own, press **B** and choose again |
| **The server has no password** | Anyone who knows its address can join. Give it only to people you trust |
| **halo2-recomp's public server (USA West Slayer) is not in h2nx** | Its author keeps its address private, and it plays the Map Pack maps, which h2nx does not install yet |
| **Map Packs** are not installed | Not done. Only the disc's 12 multiplayer maps |
| **Xbox Live** (through Insignia) does not work | Not done. It needs the identity of a real Xbox |
| **Real Xbox consoles and xemu** can't join | They use Microsoft's System Link key, which is not in h2nx |
| **Co-op between consoles** | Not done. halo2-recomp has it on PC, as an experiment |
| **Built on a Mac, the first start is long**: the console prepares its graphics for 15 to 25 minutes, once | The computer version of the graphics driver only runs on Linux. Building on Windows or Linux avoids it |
| **Built on a Mac, reverb and radio voices can be missing**: the page says so when it happens | Open. Building on Windows or Linux avoids it |
| **The first start's question** is only asked once | To change the speed later, edit `cpu_mhz` in `/switch/h2nx/h2nx start.txt` (0, 1224 or 1785). Delete that file to be asked again |
| **60 frames per second** (experimental) dips in big fights | From the original |
| **Some sounds** are slightly off | From the original |
| **Later levels** have not all been tried | Played past The Arbiter so far |

To report a bug, open an [issue](https://github.com/Guilma/h2nx/issues) and attach `/switch/h2nx/h2nx.log` from the card, or
`build/page.log` from this folder for the installer. Say what your Switch is, handheld or docked, and which level. For
multiplayer, say who created the game and what each player used, and add what the server's window says. Never attach the `.iso`,
the `.nro` or files of the game.

## What was tested

| | |
| --- | --- |
| Playing | The campaign past The Arbiter, from the disc image, on one modded Switch, with builds made on a Mac |
| Mac | Builds made on a Mac with an earlier version of this installer. This version ran against simulated macOS commands, with Apple's own bash 3.2 |
| Linux | The launcher, the page, Stop and the copy, with the long steps simulated. The container that compiles is the original project's. A complete build was made from nothing on Ubuntu 26.04, with the launcher in a terminal and the computer's own tools: 28 minutes on a 4-core PC. **A complete build in the container has not been done yet** |
| Windows | The launcher and the page with real Windows programs under Wine, and every step with a stand-in for WSL. **A complete build on a real Windows PC has not been done yet** |
| Multiplayer | **Never on a Switch.** Real copies of the game on one Linux computer, without a picture: see below. All of it is also in a complete build for the Switch, which has not run yet |
| Server | Real games went through it on Linux. Its Windows and Mac files have not been run, and its command for Docker was given to a stand-in. **The always open server has not been started for real yet** |

If you try the builds on Linux or Windows, tell us in the [issues](https://github.com/Guilma/h2nx/issues), also when it works. Meanwhile, the
original project's [setup for Windows](https://github.com/dukeflywalker/h2nx/releases/latest) is a proven way to play, without
this fork's changes.

### The multiplayer on a computer

[`nx/tests/players_meet.py`](nx/tests/players_meet.py) starts several copies of the game on a PC, without a picture or sound, and
plays them with made-up controllers, from the title screen on. One creates a game in System Link, the others find it in their
list and join, and the match starts. They walk, then run and shoot at random, and at the end all copies must agree on where
everybody is. Then the one that created the game is switched off.

| Copies of the game | Connection | Passed |
| --- | --- | --- |
| 2 | One network | 6 of 6 |
| 2, a whole 8-minute match, back to the lobby, then a second match | One network | 1 of 1 |
| 3, and the match goes on after the first one is switched off | One network | 4 of 4 |
| 2 | The server, 40 ms away, losing 2 packets in 100 | 4 of 4 |
| 4, with the Switch's network code. The match goes on after the first one is switched off | The server, 40 ms away, losing 1 packet in 100 | 4 of 4 |
| 2, with the Switch's network code | One network, then the server | 1 of 1 each |

Earlier rounds failed because of the test itself, which pressed buttons at the wrong moment: nothing in h2nx had to be changed.

The copies use the Switch's memory layout and its encryption. "The Switch's network code" is the part written for the Switch's
sockets, here on those of the PC. What this can't show: the speed on a console, Wi-Fi, the Switch's own system calls, and the
Multiplayer page.

The other tests need no game files. The multiplayer's send nothing to the network:

| Tests | What they check |
| --- | --- |
| [`tests/setup`](tests/setup) | The installer. `test_page.sh` and `test_page_windows.py` are for the launchers |
| `bash nx/tests/run-net-tests.sh`, on Linux | System Link: encryption, the network chip, the settings and the list of servers, then a Switch with a PC, and two Switches through the server |
| `python3 tests/server/test_server.py` | The server: who receives what, players who come and go, misuse, and the command given to Docker |

## In this repository

| Folder | Contents |
| --- | --- |
| `installer/page/` | This fork's installer: the page and what runs behind it |
| `installer/windows/` | The original project's setup program for Windows |
| `scripts/` | The build, step by step |
| `nx/` | The Switch side: start, disc image, settings, System Link, sound, Vulkan renderer |
| `server/` | The multiplayer server for Windows, Mac and Linux |
| `halo2-native-tu15/` | What is specific to Halo 2: fixes, smooth movement at 60, the 1.5 update's checks |
| `xboxrecomp-toolkit/` | The translator, and the Xbox system that the game runs on, its network chip included |
| `third_party/` | The CRT looks and the text renderer, with their licences |
| `docs/` | [Playing](docs/PLAYING.md), [multiplayer server](docs/SERVER.md), [on a Mac](docs/MACOS.md), [building with commands](docs/BUILDING.md), and the original's [setup for Windows](docs/WINDOWS.md) |
| `tests/` | The installer's and the server's tests |

## Credits

- **[dukeflywalker](https://github.com/dukeflywalker/h2nx)**: h2nx, the port this fork starts from.
- **[dalves408](https://github.com/dalves408/halo2-recomp)**: halo2-recomp, the PC port h2nx is based on, its System Link
  and its dedicated server.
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
