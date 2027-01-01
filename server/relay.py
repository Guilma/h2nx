"""The meeting point of System Link games: what one player's game sends, the others receive.

The games (h2nx on the Switch, halo2-recomp on PC, Steam Deck and Android, its dedicated server) put each Ethernet
frame of the Xbox's network in one UDP datagram, as xboxrecomp-toolkit/src/kernel/nvnet_link.c does. This program is
the switch those cables would go to: a frame for everyone goes to everyone, a frame for one machine to that machine.
It never looks inside, keeps nothing and needs no file of the game. Whoever creates the game hosts it, a Switch too.

Datagrams: "XBL1" + a frame; "XBLH" + the sender's address in the game ("I'm here", every 10 s);
"XBLP" + address + 8 bytes (a ping), which every game answers with "XBLQ" + its own address + the same 8 bytes.

A newcomer gets nothing until it has answered a ping with a number only it was sent. Without that, anyone could write
somebody else's address on a datagram and have the games' traffic sent there.
"""
import collections
import os
import select
import socket
import time

PORT = 30740
FRAME, HELLO, PING, PONG = b"XBL1", b"XBLH", b"XBLP", b"XBLQ"
MAX_DATAGRAM = 4 + 1600
MY_MAC = bytes.fromhex("0248324e5801")      # a made-up address (locally administered), no game's
QUIET = 60          # seconds without a frame or an "I'm here": gone
PING_EVERY = 5
WAITING = 256       # newcomers at once
MACS = 4            # addresses in the game behind one network address
RATE = 3000         # datagrams a second from one player; a host of 16 sends under 1000
FRESH = 5           # seconds: a player heard at one address is not moved to another
TWINS = 30          # different frames under one address in the game, from two places: two consoles, not two paths


class Player:
    def __init__(self, addr, now):
        self.addr, self.since, self.last = addr, now, now
        self.macs = []
        self.ping = None                    # (number, when), not answered yet
        self.pinged = now
        self.ms = None
        self.room, self.room_at = float(RATE), now

    def name(self):
        """Two bytes of its address in the game; never its network address."""
        return self.macs[0][-2:].hex().upper() if self.macs else "?"


class Relay:
    """The rules, apart from the socket: send(data, addr) is given, and so is the time."""

    def __init__(self, send, limit=32, say=print):
        self.send, self.limit, self.say = send, limit, say
        self.players, self.waiting, self.where = {}, {}, {}     # by address; by address; by address in the game
        self.frames = self.dropped = 0
        self.recent = collections.deque(maxlen=512)             # frames just forwarded
        self.twins = {}                     # address in the game -> frames only the second place sent; None: said

    def heard(self, data, addr, now):
        kind, n = data[:4], len(data)
        if kind == PONG and n == 18:
            return self.pong(data, addr, now)
        if kind == HELLO and n == 10:
            mac = data[4:10]
        elif kind == FRAME and 4 + 14 <= n <= MAX_DATAGRAM:
            mac = data[10:16]
        else:
            self.dropped += 1
            return
        if mac[0] & 1 or mac == MY_MAC:     # a group's address sends nothing
            self.dropped += 1
            return
        player = self.players.get(addr)
        if player is None:
            return self.newcomer(addr, now, mac, data if kind == FRAME else None)
        player.room = min(RATE, player.room + (now - player.room_at) * RATE)
        player.room_at = now
        if player.room < 1:
            self.dropped += 1
            return
        player.room -= 1
        if not self.learn(mac, player, now):
            self.dropped += 1
            return
        player.last = now
        if kind == FRAME:
            self.forward(data, player)

    def newcomer(self, addr, now, mac=None, frame=None):
        asked = self.waiting.get(addr)
        if asked and asked[0] is None:      # a player we have, by another way
            if frame:
                self.twin(mac, frame)
            return
        if len(self.players) >= self.limit or asked and now - asked[1] < 1:
            return
        if asked is None and len(self.waiting) >= WAITING:
            old = [a for a, w in self.waiting.items() if now - w[2] > 10]
            for a in old:
                del self.waiting[a]
            if not old:
                return
        number = asked[0] if asked else os.urandom(8)
        self.waiting[addr] = (number, now, asked[2] if asked else now)
        self.send(PING + MY_MAC + number, addr)

    def pong(self, data, addr, now):
        number, asked, player = data[10:18], self.waiting.get(addr), self.players.get(addr)
        if player:
            if player.ping and player.ping[0] == number:
                ms = (now - player.ping[1]) * 1000
                player.ms = ms if player.ms is None else (player.ms * 3 + ms) / 4
                player.ping = None
        elif asked and asked[0] is not None and asked[0] == number and len(self.players) < self.limit:
            mac = data[4:10]
            known = self.where.get(mac)
            if known and now - known[1] < FRESH:
                # One machine heard twice: this computer's own game comes from inside and from the network, a PC by its
                # cable and its Wi-Fi. The first way stays; this one is asked again in 10 s.
                self.waiting[addr] = (None, now, now)
                return
            del self.waiting[addr]
            player = Player(addr, now)
            player.ms = (now - asked[1]) * 1000
            if not self.learn(mac, player, now):
                return
            self.players[addr] = player
            if known and not known[0].macs and self.players.pop(known[0].addr, None):
                return                      # the same player, now at another address
            self.say("+ player %s is here (%d ms). Players here: %d" % (player.name(), player.ms, len(self.players)))

    def twin(self, mac, frame):
        """A frame from a second place: a copy of the first one's, or another console with the same address."""
        alone = self.twins.setdefault(mac, {})
        if alone is None or hash(frame) in self.recent:
            return
        alone[hash(frame)] = True
        if len(alone) >= TWINS:
            self.twins[mac] = None
            self.say("! two consoles have the same address in the game (%s), so only the first one is heard. On a "
                     "Switch: delete \"h2nx mac.txt\" on one of them." % mac[-2:].hex().upper())

    def learn(self, mac, player, now):
        """Where that address in the game is. False: another player has it."""
        known = self.where.get(mac)
        if known and known[0] is not player and now - known[1] < FRESH:
            return False
        if mac[0] & 1 or mac not in player.macs and len(player.macs) >= MACS:
            return False
        if mac not in player.macs:
            player.macs.append(mac)
        if known and known[0] is not player and mac in known[0].macs:
            known[0].macs.remove(mac)
        self.where[mac] = (player, now)
        return True

    def forward(self, data, player):
        self.frames += 1
        self.recent.append(hash(data))
        alone = self.twins.get(data[10:16])
        if alone:
            alone.pop(hash(data), None)     # the other way was only faster
        if data[4] & 1:                     # for everyone: a search, its answer
            for other in self.players.values():
                if other is not player:
                    self.send(data, other.addr)
        else:
            to = self.where.get(data[4:10])
            if to and to[0] is not player:
                self.send(data, to[0].addr)

    def tick(self, now):
        for addr, player in list(self.players.items()):
            if now - player.last > QUIET:
                del self.players[addr]
                for mac in player.macs:
                    if self.where.get(mac, (None,))[0] is player:
                        del self.where[mac]
                self.say("- player %s left. Players here: %d" % (player.name(), len(self.players)))
            elif now - player.pinged >= PING_EVERY:
                player.pinged = now
                player.ping = (os.urandom(8), now)
                self.send(PING + MY_MAC + player.ping[0], addr)
        for addr, (number, asked, first) in list(self.waiting.items()):
            if now - first > 10:
                del self.waiting[addr]
            elif number and now - first < 3.5 and now - asked >= 1:     # the question or its answer was lost: a
                self.waiting[addr] = (number, now, first)               # console that waits says nothing for 10 s
                self.send(PING + MY_MAC + number, addr)
        for mac in [m for m in self.twins if m not in self.where]:
            del self.twins[mac]


def open_socket(bind, port):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):          # Windows: nobody takes the port from under us
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        for option in (socket.SO_RCVBUF, socket.SO_SNDBUF):
            try:
                s.setsockopt(socket.SOL_SOCKET, option, 1 << 20)
            except OSError:
                pass
        s.bind((bind, port))
        s.setblocking(False)
    except OSError:
        s.close()
        raise
    return s


def serve(sock, limit=32, say=print, stop=lambda: False):
    """Runs until stop() or Ctrl+C."""
    def send(data, addr):
        try:
            sock.sendto(data, addr)
        except OSError:
            pass                            # a full queue, a network that went: the game sends again
    relay = Relay(send, limit, say)
    ticked = 0.0
    while not stop():
        ready = select.select([sock], [], [], 0.25)[0]
        now = time.monotonic()
        for _ in range(512 if ready else 0):
            try:
                data, addr = sock.recvfrom(2048)
            except BlockingIOError:
                break
            except OSError:                 # Windows says here that a player's port has closed
                continue
            relay.heard(data, addr, now)
        if now - ticked >= 1:
            ticked = now
            relay.tick(now)
    return relay
