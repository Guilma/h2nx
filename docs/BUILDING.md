# Making h2nx on your computer, with commands

> [!TIP]
> The [installer's page](../README.md#how-to-use-it) does all of this for you, on Windows, a Mac or Linux.

This turns your own Halo 2 disc into a game your Switch can run. You install two programs, download one file, and run one command. Expect it to take 20 minutes to an hour, mostly waiting.

It has been tested on Linux. Windows should work the same way but hasn't been tested yet, so please [report](../../../issues/new/choose) anything that goes wrong.

## 1. Install two programs

You need **git**, which downloads h2nx, and **Podman**, which runs the build in a sealed box with all the Switch tools already inside.

### On Windows 10 or 11

1. Click Start, type **PowerShell**, right-click it and choose **Run as administrator**.
2. Type this and press Enter, then restart your computer when it asks:

   ```
   wsl --install
   ```

3. After the restart, an **Ubuntu** window opens. Pick a username and password when it asks. (You won't see the password as you type. That's normal.)
4. In that Ubuntu window, type this and press Enter:

   ```bash
   sudo apt update && sudo apt install -y git podman
   ```

Use this Ubuntu window for every step below. You can open it again any time from the Start menu.

### On Linux

Open a terminal and run the line for your system:

- **Ubuntu, Linux Mint, Debian, Pop!_OS:** `sudo apt install -y git podman`
- **Fedora:** `sudo dnf install -y git podman`
- **Arch, EndeavourOS, Manjaro:** `sudo pacman -S git podman`

## 2. Download h2nx

```bash
git clone -b beta-multiplayer-untested https://github.com/Guilma/h2nx.git
cd h2nx
```

## 3. Get your two game files ready

Put both of these in your **Downloads** folder.

- **Your Halo 2 disc image**, a `.iso` file made from your own disc. It must be the USA/Europe version. The build checks it and tells you if it's the wrong one.
- **Halo 2's last update (1.5).** Download [`Halo2-Recomp-v1.2.5-Windows-x64.zip`](https://github.com/dalves408/halo2-recomp/releases/download/v1.2.5/Halo2-Recomp-v1.2.5-Windows-x64.zip) from halo2-recomp, and leave it zipped. Take this version and not a newer one: from 1.2.6 on, the update isn't in the ZIP in a form this build can read. *(If you have an Xbox with the update, you can use its `default.xbe` and `downloader.xbe` in a folder instead.)*

## 4. Run the build

Type the command for your system. Change the two file names to match yours, and keep the quotes.

**Windows** (replace `YOURNAME` with your Windows user name):

```bash
./build.sh --disc "/mnt/c/Users/YOURNAME/Downloads/Halo 2.iso" --update "/mnt/c/Users/YOURNAME/Downloads/Halo2-Recomp-v1.2.5-Windows-x64.zip"
```

**Linux:**

```bash
./build.sh --disc "$HOME/Downloads/Halo 2.iso" --update "$HOME/Downloads/Halo2-Recomp-v1.2.5-Windows-x64.zip"
```

The first part downloads the Switch tools (about 1 GB). Then it copies your game, translates it, and builds it, saying what it's doing as it goes. If it stops partway, run the same command again. It carries on from where it stopped.

## 5. Copy it to your Switch

When it says **Done**, open the finished folder:

- **Windows:** type `explorer.exe out/switch` and press Enter.
- **Linux:** open `h2nx/out/switch` in your file manager.

Copy the **h2nx** folder you see there into the **switch** folder on your SD card, so you end up with `/switch/h2nx/h2nx.nro`.

Next: [playing](PLAYING.md), and [the server](SERVER.md) for multiplayer with friends in other homes. The server isn't part of the build: it starts as it is.

## Getting a newer version

Open the same window, then:

```bash
cd h2nx
git pull
```

Run the step 4 command again. It's usually quicker than the first time. Copy the new `h2nx.nro` from `out/switch/h2nx` over the old one on your SD card. Your saves, settings and servers stay where they are.

## If it goes wrong

- **"install Podman or Docker"**: step 1 didn't finish. Run it again.
- **"there is no …"**: the file name or folder in your command doesn't match the file. Check the spelling, and keep the quotes.
- **It gets killed, or your computer freezes**: it ran out of memory. Add `--jobs 2` to the end of the command and run it again.
- **The sound effects step fails**: add `--no-effects` to the end of the command to get going (you lose reverb and radio voices), and please [report it](../../../issues/new/choose).
- **Anything else**: [open an issue](../../../issues/new/choose) and paste the last 20 lines from the window.

## Extra options

Add these to the end of the build command.

| Option | What it does |
| --- | --- |
| `--jobs N` | How many files to build at once. Lower it if your computer runs out of memory |
| `--on-switch` | Make only `h2nx.nro`. Put your disc image beside it on the SD card: the Switch plays from it, or unpacks it if you prefer |
| `--with-disc` | With `--on-switch`: the disc image too, packed smaller and in parts that a FAT32 card takes |
| `--no-effects` | Skip the sound effects. Faster, but no reverb or radio voices |
| `--container`, `--no-container` | Always, or never, build in the Podman box. By default it's used unless devkitPro is installed |
| `--devkitpro DIR` | Where devkitPro is, if you installed it yourself somewhere other than `/opt/devkitpro` |
| `--nvk-sdk DIR` | Where the Switch's Vulkan driver files are. Without it, the build downloads them |

<details>
<summary>Building without Podman</summary>

If you already use devkitPro, the build uses it instead of the box. Install devkitPro by [its guide](https://devkitpro.org/wiki/Getting_Started), then `sudo dkp-pacman -S switch-dev switch-sdl2`, plus:

- Ubuntu, Debian or WSL2: `sudo apt install git python3 python3-venv cmake ninja-build gcc g++ xz-utils pkg-config glslc glslang-tools spirv-tools libsdl2-dev libssl-dev libepoxy-dev libvulkan-dev`
- Arch: `sudo pacman -S git python cmake ninja gcc xz shaderc spirv-tools sdl2-compat openssl libepoxy vulkan-headers vulkan-icd-loader`

`glslc` should be version 2025 or newer (`glslc --version`), which is what h2nx is tested with. Ubuntu 24.04 and Debian 12 ship older ones, so use Podman there.

</details>

## What the build does

1. Copies the game from your disc and adds the update. Every file is checked.
2. Translates the game's Xbox code to C.
3. Builds the game for your computer and starts it for a moment without a window, because the game unpacks its own sound effects as it starts.
4. Builds everything for the Switch.
5. Prepares the Switch's graphics on your computer, so the first start on the Switch takes seconds instead of 15 to 25 minutes. For this it downloads a copy of the Switch's graphics driver made to run on a PC (about 5 MB, from h2nx's releases page). If this step can't run, the build still finishes, and the Switch prepares the graphics itself the first time you start it.

Everything made from the game stays on your computer, and git ignores it.

## Trying the multiplayer on a computer

On Linux, after a build, real copies of the game can play together on the PC, without a picture or sound. It needs `cmake`, `ninja`, `gcc`, SDL2's and OpenSSL's development files, `bwrap` (the package is `bubblewrap`), 8 GB of memory and a core for two copies. From h2nx's folder:

```sh
cmake -S nx -B build/pc -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_FLAGS_RELEASE="-O1 -DNDEBUG" \
    -DH2NX_VULKAN=OFF -DXBOX_DSP_XLAT= -DH2NX_PAGEMAP=ON -DH2NX_SWITCH_LINK=ON
cmake --build build/pc
python3 nx/tests/players_meet.py build/pc/h2nx halo2-native-tu15/game --profile PROFILE --server --players 3 --fight 20
```

`PROFILE` is a Halo 2 player profile: the one in [halo2-recomp](https://github.com/dalves408/halo2-recomp), `halo2-native-tu15/linux-server/docker/profile-template/profile`, will do. `--help` lists the options. Everything happens inside a network of its own: nothing is sent to yours. `H2NX_PAGEMAP` and `H2NX_SWITCH_LINK` give the PC the Switch's memory layout and its side of the network code.
