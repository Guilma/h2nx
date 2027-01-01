# Helping out

Bug reports are the most useful thing right now, especially from levels after The Arbiter, from different Switch models, and from **multiplayer**, which has never been tested on a Switch.

## Ground rules

- **Never post game files.** That means disc images, anything from your disc or the title update, `.nro` files, and anything else made from the game. This keeps the project safe.
- **Don't ask where to get the game.** You need your own copy.
- **The folder `server-data` is made of game files too.** The always open server keeps its copy of your disc there.
- **Logs are fine.** `h2nx.log` doesn't contain anything from the game.
- **Don't post a server's address** or your `h2nx servers.txt` without asking the person who runs it. The log never has those addresses, unless you wrote them in `h2nx env.txt`.

## Reporting a bug

[Open an issue](../../issues/new/choose) and fill in the form. A photo or video helps a lot with anything you can see.

For multiplayer, say who created the game, what each player used (Switch, PC, server), whether you were on the same network, and what the server's window said.

## Sending code

Pull requests are welcome. Say what you tested and on what hardware, and keep other people's credits and licenses in place.

Before you send a change, run the tests of what you touched. They take a few seconds, need no game files and send nothing to the network:

```sh
bash nx/tests/run-net-tests.sh          # System Link, the settings, the server (Linux, with gcc)
python3 tests/server/test_server.py     # the server
```

To see real copies of the game play together on your PC, see [Trying the multiplayer on a computer](docs/BUILDING.md#trying-the-multiplayer-on-a-computer). That one needs your game.

The installer's are in `tests/setup`. To see the start menu's pages without a console, `nx/tests/ui_shot.c` draws them as pictures. `docs/images/multiplayer-page.jpg` comes from it: make it again when the page changes.
