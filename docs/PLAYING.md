# Playing h2nx

## Start the game

1. **Hold R while opening any game** on your Switch, and keep holding until the Homebrew Menu opens. Don't open it from the Album: that doesn't give the game enough memory.
2. Start **h2nx**.

### The first start

With this fork's installer, or a build made with `--on-switch`, the card only needs `h2nx.nro` and your disc image, both in `switch/h2nx`. The first start asks how to play:

| Choice | What it does |
| --- | --- |
| Play from the disc image | Right away. The image stays on the card |
| Install to the card | Unpacks the game (about 4.5 GB, once). The image can then be deleted |
| Processor speed | 1020 MHz as usual, 1224 or 1785. Faster can smooth big fights, with more heat and less battery |
| Multiplayer | System Link and the server's address: see [Multiplayer](#multiplayer) |

This menu doesn't come back. To change the speed later, edit `cpu_mhz` in `switch/h2nx/h2nx start.txt` (0, 1224 or 1785), or delete that file to be asked again. The Multiplayer page is always there: **hold −** as h2nx starts.

### Its graphics

**The first start takes seconds**, because the game's graphics were prepared on your computer while it was made.

If the build said it couldn't prepare them, or was made on a Mac, you'll see a "Preparing graphics" screen the very first time instead, while your Switch gets them ready. This can take 15 to 25 minutes. Plug the Switch in, leave it running, and don't close the game. It happens once. After that, the game starts straight away and plays without shader stutter.

## Controls

| Xbox | Switch |
| --- | --- |
| Left and right trigger | ZL and ZR |
| Black | L |
| White | R |
| Start | + |
| Back | − (held as h2nx starts, it opens the [Multiplayer](#multiplayer) page) |

The face buttons go by position, as on an Xbox controller: the bottom button is A. To use the Switch's labels instead, so its A button is A, choose **Buttons: Switch positions** in h2nx Settings.

For split screen, connect a second controller. Two players play side by side.

## Settings

You don't need to change anything. If you want to, open **Settings** from the main menu and choose **h2nx Settings**, the item that shows a hologram handheld. In a campaign, press Start and choose **h2nx Settings**, just above Save and Quit. In a multiplayer game it's the last item of **Controller Settings** in the pause menu.

| Setting | Choices |
| --- | --- |
| Handheld frame rate | 30, as on the Xbox, or an experimental 60 in a one-player campaign. At 60 the graphics chip runs a bit faster (384 MHz instead of 307, a handheld speed Nintendo's own games use), so the battery runs down sooner. A clock tool that keeps putting its own speed back wins: after three tries h2nx leaves the speed to it, so give h2nx's handheld profile 384 MHz there or leave h2nx out of it |
| Handheld resolution | Sharp, using the screen's full width, or Original: the Xbox's narrower 4:3 width stretched to fill the screen, softer but faster |
| Docked frame rate | An experimental 60 in a one-player campaign, or 30 as on the Xbox |
| Docked resolution | Auto, as high as your TV allows while keeping the frame rate, or always 1080, 900 or 720 |
| Text language | Your Switch's language, or English, Japanese, German, French, Spanish, Italian, Korean or Chinese |
| Buttons | Xbox positions or Switch positions |
| System Link | Off, or On to play with other consoles and computers: see [Multiplayer](#multiplayer). Used the next time the game starts |
| CRT effect | Off, or On to make the picture look like an old tube TV |
| CRT style | Which tube TV look, from the list below. You can change it while CRT effect is On. Turning the effect off and on again keeps your choice |

### CRT styles

These are well-known filters from the RetroArch community, used as their authors made them. Each one takes part of the graphics chip's time every frame; the table gives how much, as timed on a Switch at its normal speeds. Newpixie is chosen first.

| Style | The look | Its time a frame | Frame rate |
| --- | --- | --- | --- |
| Geom | A curved monitor: thin, sharp scanlines, rounded glass and darker corners | about 11 ms | 30 handheld; docked at 60 it can dip |
| Newpixie | An over-the-top old TV: big glow, colour bleed, ghosting, a strong curve and dark corners | about 8 ms | 30 handheld, 60 docked |
| Nobody | A simple, clean tube look with soft scanlines | about 5 ms | 30 handheld; docked at 60 it can dip |
| zfast | A basic CRT with scanlines, a mask and a slight curve | about 2 ms | 30 handheld, 60 docked |
| Royale | The most detailed tube simulation: a strong mask, bloom and curved glass | about 21 ms | 30 docked; handheld it can dip below 30 in busy places |

With a style on, the game is drawn at the style's own resolution, and the automatic resolution steps pause.

Move up and down to pick a setting, and left or right to change it. The text under the list explains the one you're on. Your choices are saved straight away in `switch/h2nx/h2nx settings.txt` on your SD card. They take effect right away, except Text language and System Link, which are used the next time the game starts. A change of resolution makes the picture pause for a moment while it's rebuilt.

### Settings in a text file

Two more settings aren't on the page yet. To use them:

1. On your SD card, open the `switch/h2nx` folder.
2. Make a text file there called **`h2nx env.txt`**. (On Windows, check it isn't saved as `h2nx env.txt.txt`.)
3. Put one setting per line, from the table below. Save it, and start the game.

| Setting | What it does |
| --- | --- |
| `H2NX_HANDHELD_RES=480` | Always 480p in handheld, like the original. Saves a little battery |
| `RECOMP_VIDEO_WIDESCREEN=0` | 4:3 picture, like an old TV |

The page's settings can go in this file too, with the names you'll find in `h2nx settings.txt`. A line in `h2nx env.txt` wins: the page then shows "(env.txt)" beside that setting and can't change it. To undo a setting, delete its line.

## Multiplayer

**This has never been tested on a Switch.** Real copies of the game play together on a computer, without a picture. If you try it, please [tell us](../../../issues/new/choose) how it went, with your `h2nx.log`.

> **A modded Switch that is online can be banned by Nintendo.** h2nx itself only talks to your own network and to the addresses you type. But once the console has Wi-Fi, its system may contact Nintendo. Use what you normally use against that, or play on a network without Internet.

### Create or join a game

1. Open h2nx, and **hold −** straight away, until the **Multiplayer** page is there.
2. Turn **System Link** on, then choose **Play**.
3. In the main menu, choose **System Link**. Games on your network are in the list, or **create one yourself**: your Switch is then the host, so keep it on and connected.

On the page, **A** changes what is chosen, and **+** goes back to the Homebrew Menu. What you choose is kept for the next starts. System Link is in **h2nx Settings** too, where it's used the next time the game starts.

Everyone needs the game's 1.5 update, which h2nx always has. You have the 12 multiplayer maps of the disc. The game runs at the Xbox's 30 frames per second in multiplayer: the 60 in h2nx Settings is for the one-player campaign. Whether a Switch holds 30 with many players isn't known yet. If you have the choice, let the machine with the best connection create the game.

### Who you can play with

| Who | Where | What to do |
| --- | --- | --- |
| Other Switches with h2nx | On your network | Nothing |
| PCs, Steam Decks and Android phones with [halo2-recomp](https://github.com/dalves408/halo2-recomp) | On your network | Leave their System Link setting as it is at first: "Xbox and xemu" uses another key |
| Friends in other homes | Anywhere | One of you runs the [server](SERVER.md) on a Windows PC, a Mac or Linux. The others type its address |
| A halo2-recomp dedicated server | Anywhere | Type its address |
| XLink Kai players who use h2nx or halo2-recomp | Anywhere | [Below](#xlink-kai) |

### Type a server's address

On the **Multiplayer** page, choose **Server**. The console's keyboard opens: type the address, like `203.0.113.7` or `halo.example.net`, and choose OK. If the server doesn't use port 30740, add its port: `203.0.113.7:30741`. This also turns System Link on.

Erase the address to go back to your own network only.

For several servers, use the file **`h2nx servers.txt`** in `switch/h2nx` on your SD card, with one address a line. It's there after the first start with System Link on. The page shows and changes the first one, and leaves the others.

```
halo.example.net
203.0.113.7:30741
```

Whoever runs the server opens a port on their router. Whoever joins has nothing to open.

### XLink Kai

Kai has no Switch version: its engine runs on a computer on your network. In its settings, turn on **Allow Remote DDS Connections**. Then write the word `kai` and that computer's address in `h2nx servers.txt`:

```
kai 192.168.1.20
```

In Kai, enter a Halo 2 arena, then choose System Link in the game.

### What doesn't work

- **halo2-recomp's public server, USA West Slayer.** Its author keeps its address private, so that it isn't attacked, and it isn't in h2nx. It also plays the Map Pack maps, which h2nx doesn't install yet.
- **Xbox Live**, through Insignia.
- **Co-op campaign between consoles.** Split screen works.
- **Real Xbox consoles and xemu**, on your network or through XLink Kai. They use Microsoft's System Link key, which isn't in h2nx, so neither side sees the other.

## The files on your SD card

All in `switch/h2nx`. h2nx makes the text files itself when it needs them.

| File | What it is |
| --- | --- |
| `h2nx.nro` | The game, made from your disc: keep it to yourself |
| Your `.iso`, or `halo2.xiso.00`, `.01`… | Your disc image, whole or in parts for a FAT32 card |
| `game` | The unpacked game, if you chose to install it |
| `SaveData` | Your saves |
| `vk_pipeline.cache`, `vk_pipeline.cache.id` | The prepared graphics |
| `h2nx settings.txt` | What you chose in h2nx Settings, and System Link |
| `h2nx start.txt` | What you answered at the first start, and the processor's speed |
| `h2nx servers.txt` | The servers' addresses, and XLink Kai's |
| `h2nx mac.txt` | Your console's own address in the game. Don't copy it to another Switch: two consoles with the same one can't play together |
| `h2nx env.txt` | Settings that aren't on the page. Only there if you make it |
| `h2nx.log`, `h2nx.prev.log` | What happened in the last start, and in the one before |

## Your saves

They're in `switch/h2nx/SaveData` on your SD card. Copy that folder somewhere safe now and then.

## If something goes wrong

- **It says it can't start.** The screen says what is missing: opened from the Album (start it by holding R on a game), no game files, a disc image that wasn't copied whole, or a full SD card.
- **It's slow or choppy docked.** Docked campaign runs at an experimental 60 fps. In h2nx Settings, set Docked frame rate to 30. If it's still slow, try Docked resolution 720.
- **The "Preparing graphics" screen shows every time.** It should only show once. Please [report it](../../../issues/new/choose) with your `h2nx.log`.
- **System Link finds no network.** Hold − as h2nx starts and check that System Link is On. Check that the Switch has Wi-Fi.
- **The list of games is empty.** Someone has to create a game first. On one network, a router with "guest" Wi-Fi or "client isolation" keeps its machines apart: turn that off. With a server, its window says when a player arrives. If yours never does, the address, the router's port or the firewall is wrong: see [Multiplayer server](SERVER.md#if-it-doesnt-work).
- **The console says "This is not an address".** Type numbers like `192.168.1.20` or a name like `halo.example.net`, without `http://` and without spaces.
- **Anything else.** [Open an issue](../../../issues/new/choose) and attach `h2nx.log` from `switch/h2nx` on your SD card. If you've started the game again since the problem, attach `h2nx.prev.log` instead. The log never has your friends' or your server's addresses, unless you wrote them in `h2nx env.txt` yourself.
