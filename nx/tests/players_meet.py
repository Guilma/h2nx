#!/usr/bin/env python3
"""Real games on this PC, without a picture or sound, from the title screen to a System Link match.

    players_meet.py <the PC build: build/host/build/h2nx> <your game: halo2-native-tu15/game>
                    --profile <a Halo 2 player profile> [--players 2] [--server] [--rounds 1] [--fight 0]
                    [--whole] [--delay 0] [--loss 0] [--keep folder]

Each game has a folder of its own, with the same "h2nx settings.txt" and "h2nx servers.txt" as on the Switch, and is
played with a made-up controller. The first one creates a game in System Link, the others find it in their list and
join, and the first one starts it. Each player walks, and all games must agree on where everybody is. Then the first
game is stopped at once, as when a console is switched off.

Without --server, all are on one network and find each other. With it, each is alone on a network of its own, as in
different homes, and only knows the address of server/h2nx_server.py: --delay and --loss are that way's.

Nothing reaches the real network: all of it runs inside bwrap --unshare-net. See docs/BUILDING.md.
"""

import argparse
import hashlib
import heapq
import hmac
import itertools
import math
import os
import pathlib
import random
import re
import select
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time

HERE = pathlib.Path(__file__).resolve()
SERVER = HERE.parents[2] / "server" / "h2nx_server.py"
NAMES = ("One", "Two", "Three", "Four")
PORT = 30840                                    # the server's: not the games' own, 30740
ALONE = ["bwrap", "--dev-bind", "/", "/", "--unshare-net", "--unshare-pid", "--die-with-parent"]

# the menus' screens, by the numbers the game gives them (H2NX_SCREEN_LOG)
INTRO, TITLES, PROFILES, LIVE, MAIN, BOXES, GAMES, LOBBY, MATCH = 0, (5, 9), 10, 20, 6, 30, 13, 14, 231
# where the game keeps things (version 1.5)
SESSION, PLAYERS, OBJECTS, SEARCH = 0x535F34, 0x4F54F4, 0x4ECBD0, 0x4E5780
NOBODY = 0xFFFFFFFF


class Failed(Exception):
    pass


class Road(threading.Thread):
    """Datagrams between two sockets, both ways: each takes its time, a little more or less, or gets lost."""

    def __init__(self, udp, unix, other_end, delay_ms=0, loss=0, seed=0):
        super().__init__(daemon=True)
        self.udp, self.unix, self.other_end = udp, unix, str(other_end)
        self.delay, self.loss, self.chance = delay_ms / 1000, loss / 100, random.Random(seed)
        self.game, self.waiting, self.number = None, [], 0
        self.start()

    def run(self):
        while True:
            wait = max(0, self.waiting[0][0] - time.monotonic()) if self.waiting else 1
            for s in select.select([self.udp, self.unix], [], [], wait)[0]:
                try:
                    data, sender = s.recvfrom(2048)
                except OSError:
                    continue                    # nobody there yet
                if s is self.udp:
                    self.game = sender
                if self.chance.random() >= self.loss:
                    self.number += 1
                    at = time.monotonic() + self.delay * self.chance.uniform(0.8, 1.2)
                    heapq.heappush(self.waiting, (at, self.number, s is self.udp, data))
            while self.waiting and self.waiting[0][0] <= time.monotonic():
                _, _, away, data = heapq.heappop(self.waiting)
                try:
                    self.unix.sendto(data, self.other_end) if away else self.udp.sendto(data, self.game)
                except (OSError, TypeError):
                    pass


def named(path):
    path.unlink(missing_ok=True)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    s.bind(str(path))
    return s


def inside_game(folder, build):
    """A game alone on its network: what it says to 127.0.0.1:PORT comes out at the server's, and back."""
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.bind(("127.0.0.1", PORT))
    Road(udp, named(folder / "here"), folder / "there")
    return subprocess.call([build])


def inside_server(folders, delay, loss, seed):
    """The server alone on its network: each game is a port of its own there."""
    for i, folder in enumerate(folders):
        udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp.bind(("127.0.0.1", 0))
        road = Road(udp, named(folder / "there"), folder / "here", delay, loss, seed + i)
        road.game = ("127.0.0.1", PORT)
    return subprocess.call([sys.executable, SERVER, "--relay", "--port", str(PORT)], stdin=subprocess.DEVNULL)


class Game:
    def __init__(self, arguments, folder, number):
        self.name = NAMES[number]
        self.folder = folder / self.name
        for sub in ("data", "tmp"):
            (self.folder / sub).mkdir(parents=True, exist_ok=True)
        self.pad, self.ask, self.answers = (self.folder / n for n in ("pad", "ask", "ask.out"))
        for file in (self.pad, self.ask, self.answers):
            file.write_text("")
        self.answered = 0
        (self.folder / "h2nx settings.txt").write_text("H2NX_NET=1\n")
        (self.folder / "h2nx servers.txt").write_text(f"127.0.0.1:{PORT}\n" if arguments.server else "")
        self.profile(arguments.profile.read_bytes(), number)
        environment = {k: v for k, v in os.environ.items() if not k.startswith(("RECOMP_", "H2NX_"))}
        environment.update(
            H2NX_GAME_DIR=str(arguments.game), H2NX_DATA_DIR=str(self.folder / "data"),
            RECOMP_SAVE_DIR=str(self.folder / "data"), TMPDIR=str(self.folder / "tmp"), RECOMP_HEADLESS="1", RECOMP_GPU="none",
            SDL_AUDIODRIVER="dummy", SDL_VIDEODRIVER="dummy", H2NX_SCREEN_LOG="1", RECOMP_PAD_LIVE=str(self.pad),
            H2NX_MEM_LIVE=str(self.ask))
        self.output = self.folder / "output"
        command = [arguments.build]
        if arguments.server:
            command = ALONE + [sys.executable, HERE, "inside-game", self.folder, arguments.build]
        self.process = subprocess.Popen(command, cwd=self.folder, env=environment, stdout=self.output.open("w"),
                                        stderr=subprocess.STDOUT)
        self.seen, self.since = None, time.monotonic()
        self.presses = []                                       # (when, the button)

    def profile(self, data, number):
        """A player profile with this name, signed as the game does."""
        name = self.name.encode("utf-16-le").ljust(32, b"\0")
        data = data[:8] + name + data[40:0x1E0]
        data += hmac.new(bytes(16), data, hashlib.sha1).digest()
        place = self.folder / "data" / "UDATA" / "4d530064" / f"00005E70000{number}"
        place.mkdir(parents=True, exist_ok=True)
        (place / "profile").write_bytes(data)
        (place / "SaveMeta.xbx").write_bytes(f"Name=Profile: {self.name}\r\n".encode("utf-16"))

    def alive(self):
        if self.process.poll() is not None:
            raise Failed(f"{self.name}: the game stopped, code {self.process.returncode}")

    def press(self, *buttons, apart=1.2):
        """One after another: the menus miss buttons that follow each other quickly."""
        at = max([time.monotonic()] + [when + apart for when, _ in self.presses[-1:]])
        self.presses += [(at + i * apart, b) for i, b in enumerate(buttons)]
        self.tick()

    def tick(self):
        while self.presses and self.presses[0][0] <= time.monotonic():
            with self.pad.open("a") as f:
                f.write(self.presses.pop(0)[1] + "\n")

    def words(self, address, count):
        """The game's own memory."""
        with self.ask.open("a") as f:
            f.write(f"r32 {address:X} {count}\n")
        end = time.monotonic() + 30
        while time.monotonic() < end:
            text = self.answers.read_text()
            if (stop := text.find("\n", self.answered)) >= 0:
                line = text[self.answered:stop]
                self.answered = stop + 1
                words = [int(w, 16) for w in line.partition(":")[2].split()]
                if len(words) != count:
                    raise Failed(f"{self.name}: no memory at {address:X}")
                return words
            self.alive()
            time.sleep(0.01)
        raise Failed(f"{self.name}: no answer")

    def word(self, address):
        return self.words(address, 1)[0]

    def screen(self):
        """The screen opened last, and for how long it has been there."""
        self.alive()
        found = re.findall(r"^\[SCREEN\] (\d+)$", self.output.read_text(errors="replace"), re.M)
        if len(found) != self.seen:
            self.seen, self.since = len(found), time.monotonic()
        return (int(found[-1]) if found else -1), time.monotonic() - self.since

    def listed(self):
        """Games in the System Link list."""
        on, = self.words(SEARCH, 1)
        count, first = self.words(SEARCH + 0x10, 2)
        if not on & 0xFF or not first or count > 256:
            return 0
        return sum(self.word(first + i * 0x784) & 0xFF != 0 for i in range(min(count, 16)))

    def lobby(self):
        """The names of those in the lobby or match."""
        session = self.word(SESSION)
        if not session or not self.word(session + 0x741C):
            return set()
        there = self.word(session + 0x111C)     # a bit for each place
        return {struct.pack("<8I", *self.words(session + 0x11C8 + i * 0x13C, 8)).decode("utf-16-le", "replace").split("\0")[0]
                for i in range(16) if there >> i & 1}

    def pool(self, at):
        p = self.word(at)
        if not p:
            return 0, 0, 0
        size, used, first = self.word(p + 0x24), self.word(p + 0x38), self.word(p + 0x44)
        return (size, used, first) if size and first and size <= 0x4000 and used <= 0x4000 else (0, 0, 0)

    def bodies(self):
        """Who is in the match, and where: {name: (x, y, z)}, or None without a body."""
        size, used, first = self.pool(PLAYERS)
        objects = self.pool(OBJECTS)
        found = {}
        for i in range(min(used, 16)):
            record = self.words(first + i * size, 0x60)
            if not record[0] & 0xFFFF:
                continue
            raw = struct.pack("<96I", *record)
            unit = record[0x2C // 4]
            name = next((n for n in NAMES if n.encode("utf-16-le") + b"\0\0" in raw), f"player {i}")
            found[name] = None
            if unit != NOBODY and (unit & 0xFFFF) < objects[1]:
                head = self.words(objects[2] + (unit & 0xFFFF) * objects[0], 3)
                if head[0] & 0xFFFF and head[2]:
                    found[name] = struct.unpack("<3f", struct.pack("<3I", *self.words(head[2] + 0x64, 3)))
        return found


def walk(games, wanted, seconds, steps):
    """Each goes on through the menus until it is at the wanted screen."""
    end = time.monotonic() + seconds
    again = {g: 0 for g in games}
    while True:
        on_the_way = []
        for g in games:
            g.tick()
            screen, on = g.screen()
            if screen == wanted:
                continue
            on_the_way.append((g.name, screen))
            wait, buttons, pause = steps(g, screen)
            if time.monotonic() >= again[g] and on >= wait:
                g.press(*buttons)
                again[g] = time.monotonic() + pause
        if not on_the_way:
            return
        if time.monotonic() > end:
            raise Failed(f"not at screen {wanted} in {seconds} s: {on_the_way}")
        time.sleep(0.1)


def to_system_link(game, screen):
    """How long the screen must have been there, what to press, and when to try again."""
    if screen in (-1, INTRO) or screen in TITLES:
        return 2, ["start"], 4
    if screen == PROFILES:                      # Create New Profile, then this game's only profile
        return 3, ["down", "a"], 8
    if screen == LIVE:                          # Don't Sign In
        return 2, ["a"], 5
    if screen == MAIN:                          # Campaign, Xbox Live, Split Screen, System Link
        return 6, ["down", "down", "down", "a"], 12
    if screen == BOXES:
        return 2, ["a"], 6
    return 20, ["b"], 20


def until(seconds, what, check, games):
    """Waits for check(), and gives back what it says."""
    end = time.monotonic() + seconds
    while True:
        for g in games:
            g.tick()
            g.alive()
        if said := check():
            return said
        if time.monotonic() > end:
            raise Failed(f"{what}: not in {seconds} s. Screens {[(g.name, g.screen()[0]) for g in games]}, "
                         f"lobbies {[(g.name, sorted(g.lobby())) for g in games]}")
        time.sleep(0.2)


def chosen(game, buttons, there, games):
    """Presses these in Available Games, and says whether the game goes there. If not, back to the list's first line."""
    game.press(*buttons)
    end = time.monotonic() + 15
    while time.monotonic() < end:
        for g in games:
            g.tick()
            g.alive()
        if game.screen()[0] == LOBBY and there <= game.lobby():
            return True
        time.sleep(0.2)
    game.press("b")
    time.sleep(3)
    walk([game], GAMES, 60, to_system_link)
    time.sleep(2)
    return False


def meet(games):
    """The first creates a game, the others find it and join. A press can come at a bad moment, as a player's: the list
    loses a game it has not heard for 2 seconds."""
    host, guests = games[0], games[1:]
    walk(games, GAMES, 150, to_system_link)
    time.sleep(2)
    if not any(chosen(host, ["a"], {host.name}, games) for _ in range(3)):      # Create New Game
        raise Failed(f"{host.name} cannot create a game")
    began = time.monotonic()
    for g in guests:
        until(60, f"{g.name} sees the game in the list", g.listed, games)
        found = time.monotonic() - began
        for tries in range(1, 6):
            steady = time.monotonic()
            while time.monotonic() - steady < 3:
                if not g.listed():
                    until(60, f"{g.name} sees the game in the list", g.listed, games)
                    steady = time.monotonic()
                time.sleep(0.1)
            if chosen(g, ["down", "a"], {host.name, g.name}, games):
                break
        else:
            raise Failed(f"{g.name} cannot join {host.name}")
        print(f"ok  {g.name} saw {host.name}'s game in the list after {found:.0f} s, and joined it"
              + (f" at try {tries}" if tries > 1 else ""), flush=True)
    everybody = {g.name for g in games}
    until(20, "all see all in the lobby", lambda: all(g.lobby() == everybody for g in games), games)


def near(a, b):
    return math.dist(a, b) < 0.25               # 75 cm; the game itself leaves a few


def agreed(games):
    """Where everybody is, once all games say the same. (Who has left is still on the score board, without a body.)"""
    seen = [g.bodies() for g in games]
    same = all(s.get(g.name) and near(s[g.name], seen[0][g.name]) for s in seen for g in games if seen[0].get(g.name))
    return seen[0] if same and all(seen[0].get(g.name) for g in games) else None


def stroll(games):
    for walker in games:
        end = time.monotonic() + 60
        for button in itertools.cycle(("lup:1200", "ldown:1200", "lleft:1200", "lright:1200", "lup+rleft:2000")):  # walls
            before = until(30, "all agree on where everybody is", lambda: agreed(games), games)
            walker.press(button)
            time.sleep(2.5)
            after = until(30, f"all agree after {walker.name} walked", lambda: agreed(games), games)
            if not near(before[walker.name], after[walker.name]):
                break
            if time.monotonic() > end:
                raise Failed(f"{walker.name} does not move: {after}")
        print(f"ok  {walker.name} walked {math.dist(before[walker.name], after[walker.name]) * 3.048:.1f} m, "
              "and all games say so", flush=True)


def fight(games, seconds, chance):
    """Everybody runs, turns, jumps, shoots and changes weapons at random; then they stop, and must agree."""
    for g in games:
        for _ in range(seconds):
            buttons = [chance.choice(["lup", "lup", "lup", "ldown", "lleft", "lright"]), chance.choice(["rleft", "rright", "rt"]),
                       chance.choice(["rt", "rt", "rt", "a", "b", "x", "y", "lt"])]
            g.press("+".join(dict.fromkeys(buttons)) + ":800", apart=0)
    until(seconds + 5, "the presses", lambda: not any(g.presses for g in games), games)
    time.sleep(seconds + 2)
    until(90, "all agree after the fight", lambda: agreed(games), games)     # some may be dead for a while
    print(f"ok  after {seconds} s of fighting, all agree on where everybody is", flush=True)


def to_the_end(games, chance):
    """The whole match, 8 minutes, then the results, the lobby again, and a second match."""
    host, began = games[0], time.monotonic()
    while host.screen()[0] == MATCH:
        for g in games:
            g.alive()
            g.press(chance.choice(["lup", "lup+rleft", "lup+rright", "rt+rleft", "a+lup", "x", "rt"]) + ":700", apart=0)
        time.sleep(1)
        if time.monotonic() - began > 12 * 60:
            raise Failed("the match does not end")
    print(f"ok  the match ended after {(time.monotonic() - began) / 60:.1f} more minutes", flush=True)
    everybody = {g.name for g in games}
    end = time.monotonic() + 120
    while not all(g.screen()[0] == LOBBY and g.lobby() == everybody for g in games):
        if time.monotonic() > end:
            raise Failed(f"not all are back in the lobby: {[(g.name, g.screen()[0], g.lobby()) for g in games]}")
        if host.screen()[0] != LOBBY and host.screen()[1] > 10:
            host.press("b")
            time.sleep(5)
        time.sleep(0.5)
    print("ok  all are back in the lobby together", flush=True)
    time.sleep(3)
    start(games)
    stroll(games)


def start(games):
    games[0].press("a")                         # Start Game
    until(60, "the match", lambda: all(g.screen()[0] == MATCH for g in games), games)
    print("ok  all are in the match", flush=True)


def switched_off(games):
    first, others = games[0], games[1:]
    first.process.send_signal(signal.SIGKILL)
    began = time.monotonic()
    left = {g.name for g in others}
    until(120, f"the others notice that {first.name} is gone", lambda: all(g.lobby() == left for g in others), others)
    print(f"ok  {first.name}'s console was switched off: the others noticed {time.monotonic() - began:.0f} s later", flush=True)
    if len(others) > 1:
        until(60, "the match goes on", lambda: all(g.screen()[0] == MATCH for g in others) and agreed(others), others)
        stroll(others)                          # the game takes some seconds to hand the match over: nobody moves then
        print("ok  the match goes on without the one who created it", flush=True)


def play(arguments, folder, number):
    games, server = [], None
    try:
        if arguments.server:
            folders = [folder / name for name in NAMES[:arguments.players]]
            for f in folders:
                f.mkdir(parents=True, exist_ok=True)
            server = subprocess.Popen(
                ALONE + [sys.executable, HERE, "inside-server", str(arguments.delay), str(arguments.loss),
                         str(arguments.seed + number), *folders],
                stdout=(folder / "server").open("w"), stderr=subprocess.STDOUT)
        for i in range(arguments.players):
            games.append(Game(arguments, folder, i))
        meet(games)
        start(games)
        stroll(games)
        if arguments.fight:
            fight(games, arguments.fight, random.Random(arguments.seed + number))
        if arguments.whole:
            to_the_end(games, random.Random(arguments.seed + number))
        switched_off(games)
    finally:
        for process in [g.process for g in games] + [server] * bool(server):
            if process.poll() is None:
                process.kill()
            process.wait()


def main():
    if sys.argv[1:2] == ["inside-game"]:
        return inside_game(pathlib.Path(sys.argv[2]), sys.argv[3])
    if sys.argv[1:2] == ["inside-server"]:
        return inside_server([pathlib.Path(f) for f in sys.argv[5:]], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]))
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("build", type=pathlib.Path)
    parser.add_argument("game", type=pathlib.Path)
    parser.add_argument("--profile", type=pathlib.Path, required=True,
                        help="halo2-recomp's halo2-native-tu15/linux-server/docker/profile-template/profile will do")
    parser.add_argument("--players", type=int, default=2, choices=(2, 3, 4))
    parser.add_argument("--server", action="store_true", help="each in another home: they meet through the server")
    parser.add_argument("--delay", type=float, default=0, help="milliseconds from a game to the server")
    parser.add_argument("--loss", type=float, default=0, help="of a hundred datagrams on that way, how many are lost")
    parser.add_argument("--rounds", type=int, default=1, help="how often, all from the title screen")
    parser.add_argument("--fight", type=int, default=0, help="seconds of running and shooting at random")
    parser.add_argument("--whole", action="store_true", help="play the match to its end, and a second one")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--keep", type=pathlib.Path, help="the folder for saves and logs, kept")
    arguments = parser.parse_args()
    if (arguments.delay or arguments.loss) and not arguments.server:
        parser.error("--delay and --loss go with --server")
    if not arguments.server and "PLAYERS_MEET_ALONE" not in os.environ:
        os.environ["PLAYERS_MEET_ALONE"] = "1"
        os.execvp(ALONE[0], ALONE + [sys.executable, str(HERE)] + sys.argv[1:])
    arguments.build, arguments.game = arguments.build.resolve(), arguments.game.resolve()
    good = 0
    with tempfile.TemporaryDirectory() as temporary:
        for number in range(arguments.rounds):
            folder = (arguments.keep or pathlib.Path(temporary)).resolve() / f"{number + 1}"
            folder.mkdir(parents=True, exist_ok=True)
            try:
                play(arguments, folder, number)
                good += 1
            except Failed as error:
                print(f"FAILED  {error}", flush=True)
            if arguments.rounds > 1:
                print(f"{good} of {number + 1} rounds passed", flush=True)
    print("everything passed" if good == arguments.rounds else "not everything passed")
    return good != arguments.rounds


if __name__ == "__main__":
    sys.exit(main())
