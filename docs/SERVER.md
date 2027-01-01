# Multiplayer server

A program for a Windows PC, a Mac or a Linux machine. It lets Switches in different homes play together, and you create the
games on the Switch itself.

> [!IMPORTANT]
> **Never tested with a Switch.** On a Linux computer, up to four real copies of the game played matches through it, without a
> picture. The Windows and Mac files have not been run on a real Windows PC or Mac, and the always open server has not been
> started for real. If you try it, please [tell us](../../../issues/new/choose) how it went.

You don't need it when everyone is on the same network: the consoles find each other's games by themselves.

## Two ways to use it

| | Meeting point | Always open server |
| --- | --- | --- |
| What it does | Passes the players' traffic along | The same, and the computer hosts a game all day, with its own maps and bots |
| Who creates the games | Any player, on a Switch too | The server. Players can still create their own |
| What it needs | Nothing else | Docker or Podman, your Halo 2 `.iso`, 6 GB free |
| Made by | This fork | [halo2-recomp](https://github.com/dalves408/halo2-recomp)'s dedicated server, used as its author publishes it |

Start with the meeting point.

## 1. Start it

Download this repository (green **Code** button, **Download ZIP**) and extract it. Then:

| System | How |
| --- | --- |
| Windows | Double-click **`h2nx server for Windows.bat`**. If Python is missing, it is installed with Windows' own `winget` |
| Mac | Open **Terminal**, type `bash` and a space, drag **`h2nx server for Mac.command`** onto the window, press Enter. If Apple's developer tools are missing, macOS offers them |
| Linux | In a terminal, from the extracted folder: `bash "h2nx server for Linux.sh"` |

It asks for 1 (meeting point) or 2 (always open). If the system's firewall asks, **allow** it. Then it shows the addresses to use.
Keep the window open.

To stop it, press **Ctrl+C**. With the always open server, do that rather than closing the window, or the server may stay on in
Docker. If that happens: `docker stop h2nx-server`.

## 2. Let the other homes in

Only the person who runs the server does this. On your router's page, send **UDP port 30740** to the computer's address on your
network, which the program shows. Your router may call it port forwarding, NAT or virtual server.

Then give your friends your Internet address. Give it only to people you trust: it shows who your provider is and roughly where
you live.

Some providers share one Internet address between several homes (CGNAT). Opening a port has no effect there: ask for your own
address, or use a rented machine.

## 3. On each Switch

1. Open h2nx, and **hold −** straight away, until the **Multiplayer** page is there.

   <img src="images/multiplayer-page.jpg" width="460" alt="The Multiplayer page: System Link, Server and Play">

2. Choose **Server** and type the address. At home, on the server's own network, leave it empty.
3. Check that **System Link** is **On**, then choose **Play**.
4. In the game's main menu, choose **System Link**. **One player creates a game, the others find it in the list.**

The console that creates the game is its host: keep it on and connected for the whole game.

> [!WARNING]
> Nintendo can ban a modded console that goes online. h2nx only talks to your own network and to the address you type, but the
> console itself may contact Nintendo as soon as it has Wi-Fi. Use what you normally use against that.

PCs with halo2-recomp can join too. On the computer that runs the server, start the server first and the game after it.

## The always open server

It needs [Docker Desktop](https://www.docker.com/products/docker-desktop/) on Windows and Mac, and your distribution's `docker.io`
or `podman` on Linux.

1. Start the program, choose **2**, and give it your Halo 2 `.iso`. The first time, it downloads halo2-recomp's server and copies
   the game to the folder `server-data`. The next times, the image isn't needed.
2. Its page, `http://localhost:8080`, shows the players, and sets the bots and the list of maps and game types.

Use the disc's own maps. h2nx doesn't install the Map Packs yet, so a Switch can't join a game on one of their maps.

`server-data` contains files of your game: never share it.

## Options

The same on the three systems, after the file's name:

| Option | Effect |
| --- | --- |
| `--relay` | The meeting point at once, without asking: for a rented machine |
| `--dedicated` | The always open server at once |
| `--disc "Halo 2.iso"` | The disc image, for the always open server's first start |
| `--maps "Map Pack.iso"` | The Multiplayer Map Pack's image. Switches can't play its maps yet |
| `--name "My server"` | The always open server's name in the list, at its first start |
| `--port 30741` | Another UDP port. Players then type it after the address: `203.0.113.7:30741` |
| `--players 16` | Machines at once (32 if not set) |
| `--folder`, `--web-port` | Where the always open server keeps its files, and its page's port |

On a rented Linux machine, only UDP port 30740 has to be open:

```sh
bash "h2nx server for Linux.sh" --relay
```

## If it doesn't work

| What you see | What to do |
| --- | --- |
| "UDP port 30740 is taken" | A PC copy of the game or another server is running there. Close it, start the server, then the game |
| The server never says that a player is here | The address, the router's port or the firewall. Try first from the same network, with the address that the server shows |
| The players are here, but the list is empty | Someone has to create a game first. Everyone needs h2nx or halo2-recomp: real Xbox consoles and xemu use another key |
| A delay in the game | The server shows each player's delay in milliseconds when they arrive. The console with the best connection should create the game |

The server passes on what players send, so anyone who knows its address can join. It has no password.

## How it works

The game on each machine puts every packet of the Xbox's network in one UDP packet. The server is the switch in the middle: what is
for everyone goes to everyone, what is for one machine goes to that machine. It doesn't look inside, and keeps nothing. A newcomer
gets nothing until it has answered a question, so the server can't be used to flood somebody else.

It needs Python 3.9 and nothing more. The rules are in [`server/relay.py`](../server/relay.py), the program in
[`server/h2nx_server.py`](../server/h2nx_server.py), and the tests are `python3 tests/server/test_server.py`.

The always open server is [halo2-recomp](https://github.com/dalves408/halo2-recomp)'s image for Docker, version 1.2.9 and no other,
downloaded as its author publishes it. Ours starts it, connects it to the meeting point and stops it.
