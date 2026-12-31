#!/usr/bin/env python3
r"""From your Halo 2 disc image to h2nx.nro, on Windows.

The build needs Linux: it runs in the Windows Subsystem for Linux (WSL), a part of Windows, in a small Debian named
"h2nx-page" that is only for this. The page (installer\page\app.py) runs this program; it can also be used alone:

    "h2nx for Windows.bat" --terminal [options]

Run it again after a stop: what is done is not done twice. To remove what it installed: wsl --unregister h2nx-page
"""
import argparse
import ctypes
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = ROOT / "out" / "switch" / "h2nx"
LAST = ROOT / "build" / "last-disc.txt"
DISTRO = "h2nx-page"
INSIDE = os.environ.get("H2NX_INSIDE", "/root/h2nx")   # the project, on that Debian's own disk
GUI = bool(os.environ.get("H2NX_GUI"))
FAKE = os.environ.get("H2NX_FAKE_WSL")      # the tests: a program in place of wsl.exe
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(ROOT / "tools")]


class Stop(Exception):
    pass


def say(text=""):
    print(text, flush=True)


def title(text):
    say("\n== " + text)


def step(name):
    if GUI:
        say("@@step " + name)


def detail(text):
    say("@@detail " + text if GUI else "  " + text)


def home():
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "h2nx-page"


# ---- WSL --------------------------------------------------------------------
def wsl_command(*args):
    if FAKE:
        return json.loads(FAKE) + list(args)
    return [os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "wsl.exe")] + list(args)


def hidden():
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}


def decode(data):
    """wsl.exe writes UTF-16, except with WSL_UTF8=1 on newer ones."""
    if data[:2] == b"\xff\xfe":
        return data[2:].decode("utf-16-le", "replace")
    if data and data[1::2].count(0) * 2 > len(data) // 2:
        return data.decode("utf-16-le", "replace")
    return data.decode("utf-8", "replace")


def wsl(*args):
    """Runs wsl.exe; its exit code (-1: there is none) and what it said."""
    try:
        r = subprocess.run(wsl_command(*args), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           env=dict(os.environ, WSL_UTF8="1"), **hidden())
    except OSError:
        return -1, ""
    return r.returncode, decode(r.stdout)


def inside(*args):
    """The command line of a program run in the Debian, as root, without a shell: spaces and accents arrive as they are."""
    return ["-d", DISTRO, "-u", "root", "-e"] + list(args)


def wsl_state(code, text):
    """From `wsl --status`, in any language: the error codes first, then the English words."""
    t = text.lower()
    if code == 3010 or "0x80070bc2" in t or "reboot" in t or "restart" in t:
        return "restart"
    if "0x80370102" in t or "enablevirtualization" in t or "virtualization is enabled" in t:
        return "no virtualization"
    return "ready" if code == 0 else "missing"


def linux_path(path):
    r"""C:\A B\h.iso -> /mnt/c/A B/h.iso"""
    if FAKE and os.name != "nt":
        return str(path)
    p = str(path).replace("/", "\\")
    if p.startswith("\\\\?\\") and p[5:6] == ":":
        p = p[4:]
    if not re.match(r"^[A-Za-z]:\\", p):
        raise Stop("this file is on a network share, which the build can't read: copy it to a drive of this PC first (%s)" % p)
    return "/mnt/" + p[0].lower() + p[2:].replace("\\", "/")


def install_wsl():
    title("Windows Subsystem for Linux")
    detail("Installing the Windows Subsystem for Linux: Windows asks for permission")
    if FAKE:
        wsl("--install", "--no-distribution")
        return
    exe = wsl_command()[0]
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "try { $p = Start-Process -FilePath '%s' -ArgumentList '--install','--no-distribution' -Verb RunAs -Wait -PassThru; "
                        "exit 0 } catch { exit 5 }" % exe], stdin=subprocess.DEVNULL, **hidden())
    if r.returncode:
        raise Stop("the Windows Subsystem for Linux wasn't installed: Windows asked for permission and didn't get it")


def prepare_wsl():
    """Returns the version to use: 2, or 1 where the PC's virtualization is off."""
    state = wsl_state(*wsl("--status"))
    if state == "missing":
        install_wsl()
        state = wsl_state(*wsl("--status"))
        if state == "missing":
            state = "restart"
    if state == "restart":
        raise Stop("Windows needs to restart to finish setting up its Subsystem for Linux. Restart the PC, then start "
                   "\"h2nx for Windows.bat\" and click Build again: it carries on from there")
    return 1 if state == "no virtualization" else 2


def has_distro():
    _, text = wsl("-l", "-q")
    return DISTRO in [line.strip().strip("\0").lower() for line in text.splitlines()]


def download_debian(tar):
    """Debian trixie, slim: the one layer of Docker Hub's official image, checked against its SHA-256."""
    import oci_extract as oci
    if os.environ.get("H2NX_DEBIAN"):       # one that is there already, for the tests or a PC without Docker Hub
        shutil.copyfile(os.environ["H2NX_DEBIAN"], tar)
        return
    base, headers, doc, _ = oci._manifest("docker.io/library/debian:trixie-slim", oci.http_fetch, oci.time.sleep)
    if len(doc["layers"]) != 1:
        raise ValueError("debian:trixie-slim is no longer one layer")
    layer = doc["layers"][0]["digest"]

    def get():
        data = oci.http_fetch("%s/blobs/%s" % (base, layer), headers)
        oci._check(data, layer, "Debian")
        return data
    part = Path(str(tar) + ".part")
    part.write_bytes(gzip.decompress(oci._retry(get, oci.time.sleep)))
    os.replace(part, tar)


def prepare_distro(version):
    if has_distro():
        return
    folder = home()
    folder.mkdir(parents=True, exist_ok=True)
    detail("Downloading Debian for the build (about 30 MB, once)")
    tar = folder / "debian.tar"
    try:
        download_debian(tar)
    except Exception as e:      # the network, in all its forms
        say("%s: %s" % (e.__class__.__name__, e))
        raise Stop("Debian couldn't be downloaded from Docker Hub: check the Internet connection and try again")
    detail("Setting up the build's own Linux (once)")
    (folder / "wsl").mkdir(exist_ok=True)
    try:
        for v in ([2, 1] if version == 2 else [1]):
            code, text = wsl("--import", DISTRO, str(folder / "wsl"), str(tar), "--version", str(v))
            say(text.strip())
            if code == 0:
                return
    finally:
        tar.unlink()
    if wsl_state(code, text) == "no virtualization":
        raise Stop("the Subsystem for Linux can't start because virtualization is off. Turn it on in the PC's BIOS settings "
                   "(Intel VT-x, or AMD-V / SVM), then try again")
    raise Stop("Windows couldn't set up the build's Linux (the log has the details)")


# ---- the build --------------------------------------------------------------
def run_inside(args, env=()):
    """Runs a program in the Debian and shows what it says. Raises Stop with its own message if it gives one."""
    p = subprocess.Popen(wsl_command(*inside("env", *env, *args)), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         env=dict(os.environ, WSL_UTF8="1"), **hidden())
    explained = False
    for raw in p.stdout:
        line = decode(raw).rstrip("\r\n")
        explained = explained or line.startswith("@@error ")
        say(line)
    if p.wait():
        if explained:
            sys.exit(1)
        raise Stop("the build's Linux stopped (code %s): the log has the details" % p.returncode)


def free_gb(folder):
    while not folder.exists():
        folder = folder.parent
    return shutil.disk_usage(folder).free // (1 << 30)


def stay_awake():
    if os.name == "nt":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)


def build(a):
    disc = check_disc(a)
    built = (OUT / "h2nx.nro").is_file()
    need, free = (4 if built else 20), free_gb(home())
    if free < need:
        raise Stop("about %d GB must be free on this PC's drive; there are %d" % (need, free))
    stay_awake()
    step("tools")
    prepare_distro(prepare_wsl())
    detail("Copying h2nx's sources to the build's Linux")
    here = linux_path(ROOT)
    run_inside(["bash", here + "/scripts/wsl-sources.sh", here, INSIDE])
    args = ["bash", INSIDE + "/scripts/page-build.sh", "--disc", linux_path(disc)]
    if a.no_effects:
        args.append("--no-effects")
    if a.jobs:
        args += ["--jobs", str(a.jobs)]
    run_inside(args, ["H2NX_WSL=1"] + ["H2NX_GUI=1"] * GUI)
    run_inside(["bash", INSIDE + "/scripts/wsl-sources.sh", "--result", INSIDE + "/out/switch/h2nx", linux_path(OUT)])
    if a.with_disc:
        split(a)
    else:
        for p in OUT.glob("halo2.xiso.*"):
            p.unlink()


# ---- the disc image and the copy: here, without Linux -------------------------
def check_disc(a):
    from app import is_xbox_image
    disc = Path(a.disc) if a.disc else Path(LAST.read_text(encoding="utf-8").strip()) if LAST.is_file() else None
    if not disc:
        raise Stop("say where your disc image is: --disc \"Halo 2.iso\"")
    disc = Path(os.path.abspath(disc))
    if not disc.is_file():
        raise Stop("this file doesn't exist: %s" % disc)
    if not is_xbox_image(disc):
        raise Stop("this isn't an Xbox disc image: %s" % disc)
    LAST.parent.mkdir(exist_ok=True)
    LAST.write_text(str(disc) + "\n", encoding="utf-8")
    return disc


def tool(name, *args):
    """One of the project's own Python programs; its exit code."""
    p = subprocess.Popen([sys.executable, "-X", "utf8", str(ROOT / "scripts" / name)] + list(args), env=dict(os.environ, H2NX_PROGRESS="1"),
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, encoding="utf-8", errors="replace")
    for line in p.stdout:
        if GUI or not line.startswith("@@"):
            say(line.rstrip("\n"))
        elif line.startswith("@@detail "):
            print("\r  %s        " % line[9:].rstrip("\n"), end="", flush=True)
    return p.wait()


def split(a):
    disc = check_disc(a)
    step("image")
    need = disc.stat().st_size // (1 << 30) + 1
    if not (OUT / "halo2.xiso.00").is_file() and free_gb(OUT) < need:
        raise Stop("the parts need about %d GB free on this disk" % need)
    OUT.mkdir(parents=True, exist_ok=True)
    if tool("make-sd-image.py", "--if-changed", str(disc), str(OUT)):
        raise Stop("the image couldn't be split (the log has the details)")


def copy(a):
    if not a.to or not (list(OUT.glob("h2nx.nro")) or list(OUT.glob("halo2.xiso.00"))):
        raise Stop("nothing to copy, or no --to")
    step("copy")
    if tool("to-switch.py", "--check", a.to) or tool("to-switch.py", str(OUT), a.to):
        raise Stop("the copy stopped. Check the card, or the Switch's FTP screen, and try again: only what is missing is copied")


def check():
    title("Checking the PC")
    state = wsl_state(*wsl("--status"))
    say("  Windows Subsystem for Linux: " + {"ready": "installed", "restart": "installed, Windows has to restart", "missing": "to install",
                                             "no virtualization": "installed, but virtualization is off: slower"}[state])
    say("  The build's own Debian (%s): %s" % (DISTRO, "installed" if state != "missing" and has_distro() else "to install"))
    say("  Free: %d GB (20 needed the first time)" % free_gb(home()))


def main():
    ap = argparse.ArgumentParser(description="From your Halo 2 disc image to h2nx.nro, on Windows")
    ap.add_argument("--disc", default="", help="the disc image (.iso or .xiso)")
    ap.add_argument("--to", default="", help=r"copy to the Switch too: the SD card's drive (E:\) or 192.168.0.12:5000 (Wi-Fi)")
    ap.add_argument("--with-disc", action="store_true", help="prepare the disc image too, split for a FAT32 card")
    ap.add_argument("--no-effects", action="store_true", help="without reverb or radio voices (quicker)")
    ap.add_argument("--jobs", type=int, default=0, help="files compiled at once, if the PC runs out of memory")
    ap.add_argument("--check", action="store_true", help="say what is installed and what is missing, and do nothing")
    ap.add_argument("--copy", action="store_true", help="only copy what is built already to --to")
    ap.add_argument("--split", action="store_true", help="only split the disc image for a FAT32 card")
    a = ap.parse_args()
    if os.name == "nt":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        if a.check:
            check()
        elif a.copy:
            copy(a)
        elif a.split:
            split(a)
        else:
            build(a)
            if a.to:
                copy(a)
            if not GUI:
                title("Ready")
                say("  %s" % OUT)
                say("  Copy these files to switch/h2nx on the SD card, with your .iso beside them. h2nx.nro holds code from your copy of "
                    "the game: keep it to yourself.")
    except Stop as e:
        text = str(e)
        say("\nStopped: " + text)
        if GUI:
            say("@@error " + text)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
