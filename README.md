# h2nx

**Halo 2 (original Xbox) running natively on a Nintendo Switch.** It's an unofficial fan port, not an emulator: the game's own code is translated so the Switch can run it directly.

![The Scarab in Outskirts](docs/images/scarab.jpg)

**Version 1.1.0** is out: [download h2nx Setup for Windows](../../releases/latest).

**No Halo 2 files are included.** You make the port yourself on your computer, from your own copy of the game. On Windows, a setup program does all of it: pick your disc image and your Switch, and press Install.

## What this fork adds

This is a fork of [dukeflywalker/h2nx](https://github.com/dukeflywalker/h2nx), based on its version 1.1.0. All the credit for the port goes there.

The changes are on the branch **[play-from-disc-image-and-macos](https://github.com/Guilma/h2nx/tree/play-from-disc-image-and-macos)**, not on this one, so that they can be proposed to the original project. [See every change](https://github.com/dukeflywalker/h2nx/compare/main...Guilma:h2nx:play-from-disc-image-and-macos). The Windows setup on the original project's releases page doesn't have them.

**On the Switch**
- **Play straight from your disc image.** The SD card needs two files: `h2nx.nro` and your `.iso`. Nothing to unpack first.
- **Or install from the console.** The Switch unpacks the game to the card (about 4.5 GB, once), and can then delete the image.
- **FAT32 cards.** The image can be cut into parts, which h2nx reads as one disc.
- **A start menu**, in English and French. Hold **L** while h2nx starts to open it again.
- **Processor speed:** 1020 MHz as usual, 1224 or 1785. Faster can smooth big fights, with more heat and less battery.
- **Clear messages** when the game can't start: opened from the Album, no disc image, an image that wasn't copied whole, a full card.

**On the computer**
- **Build on a Mac**, macOS 13 or newer, without Docker. A page in the browser installs the tools, builds `h2nx.nro`, cuts the image and copies to the SD card or over Wi-Fi. The page is in French for now.
- **`build.sh --on-switch`** makes only `h2nx.nro`. Add `--with-disc` to prepare the image too.
- **Fixed:** version 1.1.0 skipped part of the graphics' preparation during the build, without saying so.
- **Safer:** the graphics driver's download is checked, and refused if it isn't the expected file.

**To try it on a Mac**
1. In Terminal: `git clone -b play-from-disc-image-and-macos https://github.com/Guilma/h2nx`
2. Type `bash ` (with the space), drag `h2nx pour Mac.command` onto the window, and press Enter.
3. In the page that opens, choose your disc image and click **Fabriquer** (Build). The first time takes from 30 minutes to over an hour.
4. Put `h2nx.nro` and your disc image in `switch/h2nx` on the SD card. For a FAT32 card, click **Découper l'ISO** (Split the ISO) and copy the parts instead.

More: [the Mac guide, in French](https://github.com/Guilma/h2nx/blob/play-from-disc-image-and-macos/docs/MACOS.md), [building](https://github.com/Guilma/h2nx/blob/play-from-disc-image-and-macos/docs/BUILDING.md), [playing](https://github.com/Guilma/h2nx/blob/play-from-disc-image-and-macos/docs/PLAYING.md).

**Tested** on a modded Switch, built on a Mac, past the level The Arbiter. A full build on Windows hasn't been tested with these changes.

These changes were made with the help of AI (Claude). They include no game files. `h2nx.nro` holds code from your own copy of the game: don't share it.

## What works

- **The campaign.** Armory, Cairo Station, Outskirts, Metropolis and part of The Arbiter have been played on a real Switch.
- **30 fps**, like the original, almost all the time in those levels.
- **60 fps docked in the campaign.** *(Experimental.)* The game still updates its world 30 times a second, and the port draws a smoothed frame in between. It holds close to 60 in most scenes and dips in busy fights.
- **A sharp picture.** Up to 1080p docked and 720p handheld. It lowers the resolution for a moment when a scene gets too busy.
- **Real 16:9 widescreen**, without a stretched HUD.
- **No shader stutter, and no long first start.** The game's graphics are prepared on your computer while it's made, so the Switch starts it in seconds, even the first time, and levels play smoothly from the start.
- **Split-screen multiplayer** with a second controller.
- **Settings inside the game.** Open **h2nx Settings** from the main menu or the pause menu to change the frame rate, resolution, button layout, language and more. No text files needed.
- **Five CRT looks**, if you miss your old tube TV. They're off unless you turn them on.
- **60 fps handheld in the campaign.** *(Experimental, off by default.)* Big fights still dip, and the battery runs down sooner.
- **The original sound effects**, like reverb and radio voices.
- **Saves and checkpoints.**

## What doesn't work yet

- **Online play and System Link.** That's next.
- **Levels after The Arbiter** haven't been tested on a Switch yet.
- Some sounds are slightly off.
- It has only been tested on one Switch.

## What you need

- **A Switch with custom firmware** that can open the Homebrew Menu.
- **Your own Halo 2 disc**, the USA/Europe version, copied to your computer as a disc image (a `.iso` file).
- **A computer** with Linux, or Windows 10 or 11.
- **About 20 GB free** on the computer and **5 GB free** on your Switch's SD card.

## How to get it

### The easy way (Windows)

1. Download **h2nx-setup.exe** from the [releases page](../../releases/latest) and open it.
2. Pick your Halo 2 disc image, and your Switch: its SD card, a USB cable, or Wi-Fi.
3. Press **Install**. It shows each step and how long is left. The first time usually takes 20 to 40 minutes.
4. Start **h2nx** from the Homebrew Menu.

There's nothing to type and nothing else to install. [Step by step, with fixes for common problems](docs/WINDOWS.md).

### On Linux, or if you'd rather type commands

**[Make it on your computer](docs/BUILDING.md).** You install two programs, download one file, run one command, and copy one folder to your SD card.

### Then play

[Playing](docs/PLAYING.md) has the controls, the settings and fixes for common problems.

Please don't ask for a ready-made `.nro`, and please don't share yours. A finished one contains code from the game.

## Stay safe

Custom firmware is at your own risk. Keep a backup of your Switch's storage. Taking a modded Switch online can get it banned by Nintendo. This project comes with no warranty.

## Help out

Found a bug? [Open an issue](../../issues/new/choose). [How to help](CONTRIBUTING.md) has the ground rules.

## Credits

h2nx stands on other people's work, most of all [halo2-recomp](https://github.com/dalves408/halo2-recomp) by dalves408 and [xboxrecomp](https://github.com/sp00nznet/xboxrecomp) by sp00nznet. [Everyone is listed here](THIRD_PARTY.md).

A lot of the work was done with AI (Claude).

## License and legal

h2nx's code is under the [GNU GPL v3](LICENSE).

Halo 2 © Microsoft Corporation. h2nx is not endorsed by or affiliated with Microsoft, Bungie or Nintendo. The screenshots were created under Microsoft's ["Game Content Usage Rules"](https://www.xbox.com/en-US/developers/rules) using assets from Halo 2, and aren't covered by the GPL. They're from a PC test build that uses the same renderer.
