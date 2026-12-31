"""A stand-in for wsl.exe (test_page_windows.py): FOLDER holds its state, and what is "inside" runs on this computer.

    fake_wsl.py FOLDER ARGUMENTS OF wsl.exe...
"""
import os
import sys
from pathlib import Path

state, args = Path(sys.argv[1]), sys.argv[2:]
with open(state / "calls", "a") as f:
    f.write(" ".join(args)[:200].replace("\n", " ") + "\n")


def say(text, code=0):
    sys.stdout.buffer.write(text.encode("utf-16-le"))       # as wsl.exe does
    sys.exit(code)


if args == ["--status"]:
    if (state / "restart").exists():
        say("Restart. 0x80070bc2\r\n", 1)
    say("Default Version: 2\r\n" if (state / "installed").exists() else "usage\r\n", 0 if (state / "installed").exists() else 50)
elif args[:1] == ["--install"]:
    (state / "installed").touch()
elif args == ["-l", "-q"]:
    say("Ubuntu\r\n" + ("h2nx-page\r\n" if (state / "distro").exists() else ""))
elif args[:2] == ["--import", "h2nx-page"]:
    if args[-1] == "2" and (state / "old").exists():
        say("0x80370102\r\n", 1)
    assert Path(args[3]).read_bytes()[:3] == b"tar", "not the Debian file"
    (state / "distro").write_text(args[-1])
elif args[0] == "--terminate":
    if (state / "pid").exists():
        try:
            os.killpg(int((state / "pid").read_text()), 9)
        except ProcessLookupError:
            pass
elif args[:5] == ["-d", "h2nx-page", "-u", "root", "-e"] and (state / "distro").exists():
    pid = os.fork()         # the Linux side outlives a wsl.exe that is stopped
    if not pid:
        os.setpgid(0, 0)
        (state / "pid").write_text(str(os.getpid()))
        os.execvp(args[5], args[5:])
    sys.exit(min(255, os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) & 0xFF))
else:
    say("unknown: %s\r\n" % args, 1)
