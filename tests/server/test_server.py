#!/usr/bin/env python3
"""The multiplayer server's tests (server/): python3 tests/server/test_server.py

The relay's rules with a pretend clock, then the real program on this computer alone (127.0.0.1), and the always open
server with a stand-in for Docker. No game files; nothing leaves the computer. A few seconds."""
import contextlib
import io
import os
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "server"))
import h2nx_server  # noqa: E402
import relay  # noqa: E402

ALL = b"\xff" * 6


def mac(i):
    return bytes.fromhex("0050f2") + bytes([0, i >> 8, i & 255])


def frame(to, src, body=b"x" * 50):
    return b"XBL1" + to + src + b"\x08\x00" + body


class Rules(unittest.TestCase):
    def setUp(self):
        self.out, self.said, self.now = [], [], 100.0
        self.relay = relay.Relay(lambda d, a: self.out.append((d, a)), limit=4, say=self.said.append)

    def heard(self, data, addr):
        self.out.clear()
        self.relay.heard(data, addr, self.now)
        return list(self.out)

    def join(self, i, addr=None):
        addr = addr or ("10.0.0.%d" % i, 30740)
        asked = self.heard(b"XBLH" + mac(i), addr)
        self.assertEqual(len(asked), 1)
        self.assertEqual((asked[0][0][:4], asked[0][1], len(asked[0][0])), (b"XBLP", addr, 18))
        self.heard(b"XBLQ" + mac(i) + asked[0][0][10:], addr)
        return addr

    def test_everyone_or_one(self):
        a, b, c = self.join(1), self.join(2), self.join(3)
        f = frame(ALL, mac(1))
        self.assertEqual(sorted(self.heard(f, a)), sorted([(f, b), (f, c)]))
        f = frame(mac(3), mac(1))
        self.assertEqual(self.heard(f, a), [(f, c)])
        self.assertEqual(self.heard(frame(mac(9), mac(1)), a), [])      # nobody has that address
        self.assertEqual(self.heard(frame(mac(1), mac(1)), a), [])

    def test_nothing_before_the_answer(self):
        a = self.join(1)
        victim = ("198.51.100.9", 30740)
        got = self.heard(frame(ALL, mac(7)), victim)            # a datagram with somebody else's address on it
        self.assertEqual([d[:4] for d, _ in got], [b"XBLP"])
        self.assertEqual(self.heard(frame(ALL, mac(7)), victim), [])            # one question a second at most
        self.heard(b"XBLQ" + mac(7) + b"guessing", victim)
        self.assertEqual(self.heard(frame(ALL, mac(1)), a), [])
        self.assertNotIn(victim, self.relay.players)
        self.out.clear()
        for _ in range(40):                                     # asked again a few times, then left alone
            self.now += .5
            self.relay.tick(self.now)
        self.assertLessEqual(len([1 for _, to in self.out if to == victim]), 3)
        self.assertNotIn(victim, self.relay.waiting)

    def test_an_answer_lost(self):
        addr = ("10.0.0.1", 30740)
        self.heard(b"XBLH" + mac(1), addr)                      # the question, or its answer, never arrives
        self.out.clear()
        self.now += 1.1
        self.relay.tick(self.now)
        self.heard(b"XBLQ" + mac(1) + self.out[0][0][10:], addr)
        self.assertIn(addr, self.relay.players)

    def test_rubbish(self):
        a, b = self.join(1), self.join(2)
        for d in (b"", b"XBL1", b"XBL1" + b"x" * 13, b"XBLH", b"XBLH" + mac(1) + b"!", b"GET / HTTP/1.1\r\n\r\n", os.urandom(300),
                  b"XBL1" + b"\0" * 1601, b"XBLS" + b"x" * 40, b"XBLP" + mac(2) + b"12345678", frame(ALL, ALL),
                  frame(ALL, relay.MY_MAC), b"XBLQ" + mac(1)):
            self.assertEqual(self.heard(d, a), [], d[:8])
        self.assertEqual(len(self.relay.players), 2)

    def test_full(self):
        for i in range(1, 5):
            self.join(i)
        self.assertEqual(self.heard(b"XBLH" + mac(5), ("10.0.0.5", 1)), [])
        for i in range(2000):                                   # a flood of newcomers takes no memory
            self.heard(b"XBLH" + mac(6), ("10.1.%d.%d" % (i >> 8, i & 255), 2))
        self.assertLessEqual(len(self.relay.waiting), relay.WAITING)

    def test_leaves(self):
        a, b = self.join(1), self.join(2)
        for _ in range(relay.QUIET + 2):
            self.now += 1
            self.heard(b"XBLH" + mac(1), a)
            self.relay.tick(self.now)
        self.assertEqual(list(self.relay.players), [a])
        self.assertIn("left", self.said[-1])
        self.assertEqual(self.heard(frame(mac(2), mac(1)), a), [])
        self.join(2, b)
        self.assertEqual(len(self.relay.players), 2)

    def test_ping(self):
        a = self.join(1)
        self.now += 6
        self.out.clear()
        self.relay.tick(self.now)
        self.assertEqual(self.out[0][0][:4], b"XBLP")
        self.now += .05
        self.relay.heard(b"XBLQ" + mac(1) + self.out[0][0][10:], a, self.now)
        self.assertAlmostEqual(self.relay.players[a].ms, 12.5, places=1)

    def test_two_ways_to_one_machine(self):
        a, b = self.join(1), self.join(2)
        other = ("127.0.0.1", 30741)                            # the same copy, from inside this computer
        asked = self.heard(frame(ALL, mac(1)), other)
        self.heard(b"XBLQ" + mac(1) + asked[0][0][10:], other)
        self.assertEqual(len(self.relay.players), 2)
        for i in range(200):
            self.now += .05
            f = frame(ALL, mac(1), b"%d" % i)
            first, second = (a, other) if i % 2 else (other, a)
            got = self.heard(f, first) + self.heard(f, second)
            self.assertEqual([x for x in got if x[0][:4] != b"XBLP"], [(f, b)])
        self.assertFalse([s for s in self.said if "same address" in s])

    def test_two_consoles_with_one_address(self):
        a, b = self.join(1), self.join(2)
        other = ("10.0.0.99", 30740)
        asked = self.heard(frame(ALL, mac(1)), other)
        self.heard(b"XBLQ" + mac(1) + asked[0][0][10:], other)
        for i in range(60):
            self.now += .02
            self.heard(frame(ALL, mac(1), b"a%d" % i), a)
            self.assertEqual(self.heard(frame(ALL, mac(1), b"b%d" % i), other), [])
        self.assertEqual(len([s for s in self.said if "same address" in s]), 1)

    def test_moves(self):
        """A router that changes the player's port in the middle: the same player, somewhere else."""
        a, b = self.join(1), self.join(2)
        self.now += relay.FRESH + 1
        new = self.join(1, ("10.0.0.1", 41000))
        self.assertEqual(set(self.relay.players), {b, new})
        f = frame(mac(1), mac(2))
        self.assertEqual(self.heard(f, b), [(f, new)])
        self.assertEqual(len([s for s in self.said if s.startswith("+")]), 2)

    def test_too_much(self):
        a, b = self.join(1), self.join(2)
        sent = sum(len(self.heard(frame(mac(2), mac(1)), a)) for _ in range(relay.RATE * 2))
        self.assertLessEqual(sent, relay.RATE)
        self.now += 1
        self.assertEqual(len(self.heard(frame(mac(2), mac(1)), a)), 1)


class Console:
    """A game, as nvnet_link.c behaves towards a server."""

    def __init__(self, i, port):
        self.mac, self.to = mac(i), ("127.0.0.1", port)
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.bind(("127.0.0.1", 0))
        self.s.settimeout(.2)

    def send(self, to, body):
        self.s.sendto(frame(to, self.mac, body), self.to)

    def hello(self):
        self.s.sendto(b"XBLH" + self.mac, self.to)

    def recv(self, wait=2.0):
        end = time.monotonic() + wait
        while time.monotonic() < end:
            try:
                d, a = self.s.recvfrom(2048)
            except socket.timeout:
                continue
            if d[:4] == b"XBLP":
                self.s.sendto(b"XBLQ" + self.mac + d[10:], a)
            elif d[:4] == b"XBL1":
                return d[18:]
        return None


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Program(unittest.TestCase):
    """The program itself, as the launchers start it."""

    def start(self, *args, env=None):
        self.port = free_port()
        p = subprocess.Popen([sys.executable, "-I", str(ROOT / "server" / "h2nx_server.py"), "--bind", "127.0.0.1", "--port",
                              str(self.port), *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, env=env)
        self.lines = []
        self.reader = threading.Thread(target=lambda: self.lines.extend(iter(p.stdout.readline, "")), daemon=True)
        self.reader.start()
        self.addCleanup(lambda: (p.poll() is None and p.kill(), p.wait(), self.reader.join(2), p.stdout.close()))
        return p

    def until(self, text, wait=5):
        end = time.monotonic() + wait
        while time.monotonic() < end:
            if any(text in s for s in list(self.lines)):
                return True
            time.sleep(.02)
        return False

    def test_a_game_through_it(self):
        p = self.start("--relay")
        self.assertTrue(self.until("running"), self.lines)
        a, b = Console(1, self.port), Console(2, self.port)
        self.addCleanup(a.s.close)
        self.addCleanup(b.s.close)
        for c in (a, b):
            c.hello()
            c.recv(.3)
        self.assertTrue(self.until("Players here: 2"), self.lines)
        a.send(ALL, b"who has a game?")
        self.assertEqual(b.recv(), b"who has a game?")
        b.send(a.mac, b"I do")
        self.assertEqual(a.recv(), b"I do")
        for i in range(300):
            a.send(b.mac, b"%04d" % i + b"z" * 1400)
            self.assertEqual(b.recv()[:4], b"%04d" % i)
        p.send_signal(signal.SIGINT)
        self.assertEqual(p.wait(5), 0)
        self.assertTrue(self.until("Stopped."))
        self.assertFalse([s for s in self.lines if "127.0.0.1:" in s or "Traceback" in s], self.lines)

    def test_stopped_as_a_service(self):
        p = self.start("--relay")
        self.assertTrue(self.until("running"), self.lines)
        p.send_signal(signal.SIGTERM)
        self.assertEqual(p.wait(5), 0)
        self.assertTrue(self.until("Stopped."))

    def test_port_taken(self):
        port = free_port()
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.bind(("127.0.0.1", port))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(h2nx_server.main(["--relay", "--bind", "127.0.0.1", "--port", str(port)]), 1)
            self.assertIn("is taken", out.getvalue())

    def test_always_open(self):
        """A stand-in for docker that says what it was asked and stays until it is stopped."""
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "bin").mkdir()
            fake = t / "bin" / "docker"
            fake.write_text('#!/bin/sh\necho "$@" >> "%s/asked"\ncase "$1" in\n run) echo "lobby open"; echo $$ > "%s/pid"; '
                            'exec sleep 60;;\n stop) kill "$(cat "%s/pid")";;\nesac\n' % (t, t, t))
            fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
            disc = t / "Halo 2 (USA).iso"
            with open(disc, "wb") as f:
                f.seek(32 * 2048)
                f.write(h2nx_server.XBOX)
            env = dict(os.environ, PATH="%s:%s" % (t / "bin", os.environ["PATH"]))
            p = self.start(str(disc), "--folder", str(t / "data"), "--name", "Chez moi", env=env)
            self.assertTrue(self.until("| lobby open"), self.lines)
            p.send_signal(signal.SIGINT)
            self.assertEqual(p.wait(10), 0)
            self.assertFalse(self.until("The always open server stopped", .2))
            asked = (t / "asked").read_text()
            self.assertIn("source=%s,target=/setup/halo2.iso,readonly" % disc, asked)
            self.assertIn("H2_SERVER_NAME=Chez moi", asked)
            self.assertIn("stop -t 15 h2nx-server", asked)
            self.assertIn("@sha256:", asked)


class AlwaysOpen(unittest.TestCase):
    def test_command_by_system(self):
        with mock.patch.object(h2nx_server, "LINUX", True):
            c = h2nx_server.container("docker", "/d", 30740)
            self.assertIn("host", c)
            self.assertIn("RECOMP_NET_PORT=30740", c)
        with mock.patch.object(h2nx_server, "LINUX", False):
            c = h2nx_server.container("docker", "/d", 30741)
            self.assertIn("RECOMP_NET_PEERS=host.docker.internal:30741", c)
            self.assertIn("127.0.0.1:8080:8080", c)             # its page: this computer only
            self.assertNotIn("host", c)
            c = h2nx_server.container("podman", "/d", 30740)
            self.assertIn("RECOMP_NET_PEERS=host.containers.internal:30740", c)
        with self.assertRaises(h2nx_server.Trouble):
            h2nx_server.container("docker", "/d", 1, disc="/a,b.iso")

    def test_says_what_is_missing(self):
        for which, text in ((lambda e: None, "needs Docker"), (lambda e: "/x/" + e, "does not answer")):
            out = io.StringIO()
            with mock.patch.object(h2nx_server.shutil, "which", which), contextlib.redirect_stdout(out), \
                    mock.patch.object(h2nx_server.subprocess, "run", return_value=mock.Mock(returncode=1)):
                self.assertEqual(h2nx_server.main(["--dedicated"]), 1)
            self.assertIn(text, out.getvalue())
        with tempfile.TemporaryDirectory() as t, mock.patch.object(h2nx_server, "engine", return_value="docker"):
            for args, text in ((["--dedicated"], "needs your Halo 2 disc image"), (["--disc", __file__], "not an Xbox disc")):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(h2nx_server.main(args + ["--folder", t]), 1)
                self.assertIn(text, out.getvalue())


if __name__ == "__main__":
    unittest.main()
