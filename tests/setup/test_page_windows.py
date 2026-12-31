"""The page as a Windows PC runs it, on Linux: the same Python programs, with a stand-in for wsl.exe (fake_wsl.py) whose
"Linux" is this computer. The tools' installation and the long steps are pretended. No game files.

    python3 tests/setup/test_page_windows.py
"""
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(REPO / "installer/page"), str(REPO / "tools")]
import oci_extract  # noqa: E402
import test_sd_image  # noqa: E402
import windows  # noqa: E402

T = Path(tempfile.mkdtemp())
R, STATE, CARD, DISC = T / "My folder é/h2nx", T / "wsl", T / "vol/SD", T / "My games/Halo 2.iso"
OUT, bad = R / "out/switch/h2nx", 0


def ok(what, true, more=""):
    global bad
    print(("ok    " if true else "FAIL  ") + what + ("" if true else "  %s" % (more,)), flush=True)
    bad += not true


# ---- its own small functions -------------------------------------------------
ok("wsl.exe's answers", [windows.wsl_state(*x) for x in ((0, "Default Version: 2"), (50, "usage"), (-1, ""), (1, "0x80070bc2"), (3010, ""),
                                                          (1, "Error 0x80370102"))]
   == ["ready", "missing", "missing", "restart", "restart", "no virtualization"])
ok("UTF-16 and UTF-8 read", windows.decode("h2nx-page\r\n".encode("utf-16-le")) == windows.decode(b"h2nx-page\r\n") == "h2nx-page\r\n")
paths = [r"C:\Users\Zoé\My games\Halo 2.iso", "D:/x.iso", "\\\\?\\E:\\x.iso"]
ok("Windows' paths, seen from Linux", [windows.linux_path(p) for p in paths] == ["/mnt/c/Users/Zoé/My games/Halo 2.iso", "/mnt/d/x.iso", "/mnt/e/x.iso"])
try:
    windows.linux_path(r"\\nas\games\Halo 2.iso")
    ok("a network share is refused", False)
except windows.Stop as e:
    ok("a network share is refused", "network share" in str(e))

layer = gzip.compress(b"tar of Debian")
digest = "sha256:" + hashlib.sha256(layer).hexdigest()
manifest = json.dumps({"layers": [{"digest": digest, "size": len(layer)}]}).encode()
index = json.dumps({"manifests": [{"digest": "sha256:0", "platform": {"os": "linux", "architecture": "arm64"}},
                                  {"digest": "sha256:" + hashlib.sha256(manifest).hexdigest(), "platform": {"os": "linux", "architecture": "amd64"}}]}).encode()
seen = []


def fetch(url, headers=None):
    seen.append(url)
    if "auth.docker.io" in url:
        return b'{"token": "t"}'
    assert headers["Authorization"] == "Bearer t"
    if "/blobs/" in url:
        return b"damaged" if sum("/blobs/" in u for u in seen) == 1 else layer
    return index if url.endswith("trixie-slim") else manifest


oci_extract.http_fetch, oci_extract.time = fetch, type("T", (), {"sleep": staticmethod(lambda s: None)})
windows.download_debian(T / "debian.tar")
ok("Debian: the PC's kind, a damaged download tried again", (T / "debian.tar").read_bytes() == b"tar of Debian" and len(seen) == 5, seen)

# ---- a copy of the project, its long steps pretended ---------------------------
R.mkdir(parents=True)
for name in ("build.sh", "scripts", "installer", "tools", "h2nx for Windows.bat"):
    (shutil.copytree if (REPO / name).is_dir() else shutil.copy2)(REPO / name, R / name)
for name in ("installer/tu15_install.py", "analysis/apply-gen-patches.py"):
    (R / "halo2-native-tu15" / name).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO / "halo2-native-tu15" / name, R / "halo2-native-tu15" / name)
STEPS = T / "steps"
(R / "scripts/setup-tools.sh").write_text("echo tools >> '%s'\n" % STEPS)
(R / "scripts/get-update.py").write_text("print('%s')\n" % (T / "update.zip"))
(T / "update.zip").touch()
(R / "build.sh").write_text('''#!/bin/bash
cd "$(dirname "$0")"
echo "build $*" >> '%s'
for s in disc lift effects switch; do echo "@@step $s"; done
echo "@@percent 40"
[ ! -e '%s/slow' ] || { sleep 61; }
[ ! -e '%s/fail' ] || { echo "it broke"; exit 1; }
mkdir -p out/switch/h2nx; echo nro > out/switch/h2nx/h2nx.nro; echo c > out/switch/h2nx/vk_pipeline.cache; echo i > out/switch/h2nx/vk_pipeline.cache.id
''' % (STEPS, T, T))
STATE.mkdir()
(CARD / "Nintendo").mkdir(parents=True)
DISC.parent.mkdir()
test_sd_image.make_disc(str(DISC), {"default.xbe": b"a" * 5000, "maps/mainmenu.map": b"b" * 100000}, 0xFD90000)
(T / "other.iso").write_bytes(b"x" * 99999)
env = dict(os.environ, H2NX_AS_WINDOWS="1", H2NX_FAKE_WSL=json.dumps([sys.executable, str(HERE / "fake_wsl.py"), str(STATE)]),
           H2NX_INSIDE=str(T / "root/h2nx"), H2NX_DEBIAN=str(T / "debian.tar"), H2NX_VOLUMES=str(T / "vol"), LOCALAPPDATA=str(T / "local"))
app = subprocess.Popen([sys.executable, "-I", "-X", "utf8", str(R / "installer/page/app.py"), "--no-open", str(DISC)], stdout=subprocess.PIPE, text=True, env=env)
url = next(m[0] for line in app.stdout for m in [re.search(r"http://\S+", line)] if m)
base, key = url.split("/?k=")


def call(path, body=None):
    q = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(), headers={"X-Key": key})
    return json.load(urllib.request.urlopen(q))


def until(*phases):
    for _ in range(600):
        s = call("/state")
        if s["phase"] in phases:
            return s
        time.sleep(0.05)
    sys.exit("still %s: %s" % (s["phase"], s["log"][-9:]))


page = urllib.request.urlopen(url).read().decode()
ok("the page is in English", '<html lang="en">' in page and "Build your Halo 2" in page)
s = call("/state")
ok("an image dropped on the .bat is chosen", s["disc"] and s["disc"]["name"] == "Halo 2.iso" and s["windows"], s)
ok("a file that is no disc is refused", "isn't an Xbox disc image" in (call("/pick", {"path": str(T / "other.iso")})["problem"] or ""))

(STATE / "restart").touch()
call("/build", {"effects": True})
s = until("done", "failed")
ok("Windows has to restart: said", s["phase"] == "failed" and "restart" in s["error"], s)
(STATE / "restart").unlink()

(STATE / "old").touch()
call("/build", {"image": True, "effects": True})
s = until("done", "failed")
ok("WSL installed, Debian set up, built", s["phase"] == "done" and [x["state"] for x in s["steps"]] == ["done"] * 7, s)
ok("without virtualization, WSL 1", (STATE / "distro").read_text() == "1")
ok("the files are on the PC", [f["name"] for f in s["out"]] == ["h2nx.nro", "halo2.xiso.00", "vk_pipeline.cache", "vk_pipeline.cache.id"], s["out"])
ok("built in Linux, for the Switch alone", "build --no-container --on-switch --disc %s --update" % DISC in STEPS.read_text(), STEPS.read_text())
inside = T / "root/h2nx"
ok("the sources went in, without what is built", (inside / "scripts/page-build.sh").is_file() and not (inside / "out/switch/h2nx/halo2.xiso.00").exists())

before = {p: p.stat().st_mtime_ns for p in inside.rglob("*") if p.is_file() and "out" not in p.parts and "build" not in p.parts and p.name != ".from-windows"}
(R / "scripts/lift.sh").write_text("new\n")
(R / "scripts/crt_bake.py").unlink()
call("/build", {"effects": False})
s = until("done", "failed")
after = {p: p.stat().st_mtime_ns for p in before if p.exists()}
changed = sorted(p.name for p in before if after.get(p) != before[p])
ok("a new version: only what changed goes in, what is gone goes away", s["phase"] == "done" and changed == ["crt_bake.py", "lift.sh"], (changed, s["phase"], s["error"]))
ok("without the option, no image", not list(OUT.glob("halo2.xiso.*")) and "--no-effects" in STEPS.read_text())

call("/split", {})
s = until("cut", "failed")
ok("the image is split without Linux", s["phase"] == "cut" and s["parts"] == 1 and s["percent"] >= 99, s)
ok("the card is found", call("/state")["cards"] == [str(CARD)])
call("/copy", {"to": str(CARD)})
s = until("copied", "failed")
ok("copied to the card", s["phase"] == "copied" and sorted(p.name for p in (CARD / "switch/h2nx").iterdir()) == [
    ".h2nx-copied", "h2nx.nro", "halo2.xiso.00", "vk_pipeline.cache", "vk_pipeline.cache.id"], s)
call("/copy", {"to": "127.0.0.1:9"})
s = until("copied", "failed")
ok("a Switch that doesn't answer: said", "FTP screen" in s["error"], s)

(T / "fail").touch()
call("/build", {})
s = until("done", "failed")
ok("a build that fails: its own message", s["error"].startswith("The build stopped. The message is above"), s["error"])
(T / "fail").unlink()
(T / "slow").touch()
call("/build", {})
while call("/state")["percent"] != 40:
    time.sleep(0.05)
call("/stop", {})
s = until("stopped")
time.sleep(1)
ok("Stop reaches the build inside Linux", subprocess.run(["pgrep", "-fx", "sleep 61"], stdout=subprocess.DEVNULL).returncode == 1)
call("/quit", {})
app.wait(5)

r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(R / "installer/page/windows.py"), "--check"], env=env, stdout=subprocess.PIPE, text=True)
ok("--check", "Linux: installed" in r.stdout and "h2nx-page): installed" in r.stdout, r.stdout)
bat = (REPO / "h2nx for Windows.bat").read_bytes()
ok("the .bat: Windows' line ends, plain characters", bat.count(b"\r\n") == bat.count(b"\n") > 40 and max(bat) < 128)

shutil.rmtree(T, ignore_errors=True)
print("FAILED" if bad else "PASS")
sys.exit(bool(bad))
