#!/usr/bin/env python3
"""h2nx's multiplayer server, for Windows, macOS and Linux.

Two ways to play:

  meeting point   Players write this computer's address in their game, and anyone creates the game, in System Link, on
                  a Switch too. The others find it in their list. Nothing else is needed.
  always open     The same, and halo2-recomp's dedicated server plays host all day, with its own list of maps and
                  bots. It needs Docker (or Podman) and your Halo 2 disc image.

Python's standard library only (3.9 or newer).
"""
import argparse
import errno
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import relay  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "server-data"
# halo2-recomp 1.2.9's own image, for Intel, AMD and ARM processors: exactly this one
IMAGE = "ghcr.io/dalves408/halo2-server:1.2.9@sha256:2793f702d6b657cc456bbabdaed5e083d6d2d05a440d0df008dfa360deea7303"
NAME = "h2nx-server"
XBOX = b"MICROSOFT*XBOX*MEDIA"
LINUX = sys.platform.startswith("linux")


def say(text=""):
    print(text, flush=True)


def home_address():
    """This computer's address on its own network, or None. Nothing is sent: the system only picks the way out."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def is_disc(path):
    try:
        with open(path, "rb") as f:
            for base in (0, 0xFD90000, 0x18300000, 0x2080000):
                f.seek(base + 32 * 2048)
                if f.read(20) == XBOX:
                    return True
    except OSError:
        pass
    return False


class Trouble(Exception):
    pass


def engine():
    """Docker or Podman, if it answers."""
    found = [e for e in ("docker", "podman") if shutil.which(e)]
    for e in found:
        if subprocess.run([e, "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
            return e
    if found:
        raise Trouble("%s is installed but does not answer: start it%s, then try again." % (
            found[0].capitalize(), "" if LINUX else " (Docker Desktop)"))
    raise Trouble("The always open server needs Docker.\n" + (
        "Install your distribution's package docker.io or podman." if LINUX else
        "Install Docker Desktop from https://www.docker.com/products/docker-desktop/ and start it once."))


def container(eng, folder, port, disc=None, maps=None, name=None, web=8080):
    """The command that runs halo2-recomp's server, connected to our meeting point."""
    cmd = [eng, "run", "--rm", "--name", NAME, "--security-opt", "label=disable",
           "--mount", "type=bind,source=%s,target=/halo2" % folder]
    for image, target in ((disc, "halo2"), (maps, "mappack")):
        if image:
            if "," in str(image):
                raise Trouble("Docker takes no comma in a file's name. Rename it: %s" % image)
            cmd += ["--mount", "type=bind,source=%s,target=/setup/%s.iso,readonly" % (image, target)]
    if name:
        cmd += ["-e", "H2_SERVER_NAME=" + name]
    cmd += ["-e", "H2_WEB_PORT=%d" % web]
    if LINUX:
        # our port is taken, so it opens the next one and looks for the first one's owner: us
        cmd += ["--network", "host", "-e", "RECOMP_NET_PORT=%d" % port]
    else:
        # Docker's own network there: no broadcast gets in or out, but it can call us
        host = "host.docker.internal"
        if eng == "podman":
            host = "host.containers.internal"
        cmd += ["-p", "127.0.0.1:%d:%d" % (web, web), "-e", "RECOMP_NET_PEERS=%s:%d" % (host, port)]
    return cmd + [IMAGE]


class Dedicated:
    """halo2-recomp's server in its container, for as long as we run."""

    def __init__(self, args):
        self.engine = engine()
        folder = Path(args.folder).expanduser().resolve()
        if "," in str(folder):
            raise Trouble("Docker takes no comma in a folder's name: choose another with --folder.")
        ready = (folder / "game_files" / "default.xbe").is_file()
        disc, maps = args.disc, args.maps
        for what, image in (("Halo 2", disc), ("Map Pack", maps)):
            if image and not is_disc(image):
                raise Trouble("This is not an Xbox disc image (%s): %s" % (what, image))
        if not ready and not disc:
            raise Trouble("The first time, it needs your Halo 2 disc image: drop it on this program's file, or add\n"
                          "  --disc \"Halo 2.iso\"")
        folder.mkdir(parents=True, exist_ok=True)
        if not ready and shutil.disk_usage(folder).free < 6 * 10**9:
            raise Trouble("It needs 6 GB free in %s." % folder)
        self.cmd = container(self.engine, folder, args.port, Path(disc).resolve() if disc else None,
                             Path(maps).resolve() if maps else None, args.name, args.web_port)
        self.first, self.web, self.stopping, self.child = not ready, args.web_port, False, None

    def start(self):
        subprocess.run([self.engine, "rm", "-f", NAME], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        say("Starting the always open server." + (" The first time, it copies the game from your disc image: a few "
                                                  "minutes." if self.first else ""))
        say("Its page (maps, bots, players): http://localhost:%d" % self.web)
        # its own group: Ctrl+C is for us, and we ask it to stop properly
        alone = {"start_new_session": True} if os.name != "nt" else {
            "creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)}
        self.child = subprocess.Popen(self.cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                      text=True, encoding="utf-8", errors="replace", **alone)
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        for line in self.child.stdout:
            say("  | " + line.rstrip())
        self.child.wait()
        if not self.stopping:
            say("! The always open server stopped (code %s). The meeting point goes on." % self.child.returncode)

    def stop(self):
        self.stopping = True
        if self.child and self.child.poll() is None:
            say("Stopping the always open server...")
            subprocess.run([self.engine, "stop", "-t", "15", NAME], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                self.child.wait(20)
            except subprocess.TimeoutExpired:
                self.child.kill()


def ask():
    """Started with a double click: which of the two."""
    say("What should this computer do?\n")
    say("  1  Meeting point: you create the games, on a Switch or any other player's machine")
    say("  2  Always open server: this computer hosts all day, with bots (needs Docker and your Halo 2 .iso)\n")
    while True:
        got = input("1 or 2, then Enter [1]: ").strip()
        if got in ("", "1"):
            return False, None
        if got == "2":
            if (DATA / "game_files" / "default.xbe").is_file():
                return True, None
            disc = input("Drop your Halo 2 .iso on this window, then press Enter: ").strip()
            if os.name != "nt":
                disc = disc.replace("\\", "")       # a Mac's Terminal writes "Halo\ 2.iso"
            return True, disc.strip("\"' ")


def main(argv=None):
    p = argparse.ArgumentParser(prog="h2nx server", description="h2nx's multiplayer server. With nothing after it, it asks.")
    p.add_argument("disc_image", nargs="?", help="your Halo 2 disc image: starts the always open server with it")
    p.add_argument("--relay", action="store_true", help="the meeting point, without asking")
    p.add_argument("--dedicated", action="store_true", help="the always open server too, with Docker or Podman")
    p.add_argument("--disc", metavar="ISO", help="your Halo 2 disc image, for the always open server's first start")
    p.add_argument("--maps", metavar="ISO", help="your Multiplayer Map Pack disc image, optional")
    p.add_argument("--name", help="the always open server's name in the list (first start only)")
    p.add_argument("--folder", default=str(DATA), help="where it keeps the game and its settings (default: server-data)")
    p.add_argument("--web-port", type=int, default=8080, help="its page's port (default 8080)")
    p.add_argument("--port", type=int, default=relay.PORT, help="the UDP port players use (default %d)" % relay.PORT)
    p.add_argument("--players", type=int, default=32, help="machines at once (default 32)")
    p.add_argument("--bind", default="0.0.0.0", help=argparse.SUPPRESS)
    args = p.parse_args(argv)
    args.disc = args.disc or args.disc_image
    dedicated = args.dedicated or bool(args.disc)
    if not (1 <= args.port <= 65000 and 1 <= args.web_port <= 65535 and 2 <= args.players <= 128):
        p.error("a number is out of range")
    say("h2nx server\n")
    try:
        if not dedicated and not args.relay and sys.stdin and sys.stdin.isatty():
            dedicated, args.disc = ask()
            say()
        server = Dedicated(args) if dedicated else None
        try:
            sock = relay.open_socket(args.bind, args.port)
        except OSError as e:
            if e.errno in (errno.EADDRINUSE, getattr(errno, "WSAEADDRINUSE", -1), errno.EACCES):
                raise Trouble("UDP port %d is taken: another server or a PC copy of the game is running here.\nClose it, "
                              "start this server, and then the game." % args.port)
            raise Trouble("The network can't be used: %s" % e)
    except Trouble as e:
        say(str(e))
        return 1
    except (KeyboardInterrupt, EOFError):
        return 1
    # a service being stopped, a Terminal window being closed: as Ctrl+C, so that the container stops too
    for name in ("SIGTERM", "SIGHUP"):
        number = getattr(signal, name, None)
        if number and threading.current_thread() is threading.main_thread() and signal.getsignal(number) != signal.SIG_IGN:
            signal.signal(number, signal.default_int_handler)
    here = home_address() or "this computer's address"
    other = "" if args.port == relay.PORT else ":%d" % args.port
    say("The server is running. Keep this window open; Ctrl+C stops it.\n")
    if args.port == relay.PORT:
        say("  On your own network   nothing to type, the games find it")
        say("                        (if they don't: %s)" % here)
    else:
        say("  On your own network   %s%s" % (here, other))
    say("  From somewhere else   your Internet address%s. On your router, send UDP port %d to %s" % (other, args.port, here))
    say("  On a Switch           hold - while h2nx starts to type the address\n")
    try:
        if server:
            server.start()
        relay.serve(sock, args.players, say)
    except KeyboardInterrupt:
        say()
    finally:
        if server:
            server.stop()
        sock.close()
    say("Stopped.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
