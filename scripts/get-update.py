#!/usr/bin/env python3
"""get-update.py DEST: Halo 2's title update 1.5, from halo2-recomp's release 1.2.5.

Downloads that release's ZIP (github.com/dalves408/halo2-recomp) into DEST,
checks it against the SHA-256 below, and prints its path. build.sh --update
takes that ZIP; title-update.py then checks each patched file against
tu15-manifest.json. A ZIP already in DEST that matches is used again, without
the network.

Always 1.2.5: it is the last release with the update's patches as files. From
1.2.6 on they are inside halo2_import.exe, and the newest ZIP is of no use here.

Exit codes: 0 done, 3 the download is damaged, 4 GitHub can't be reached.
Standard library only.
"""
import hashlib
from http.client import HTTPException
import os
import sys
import time
import urllib.error
import urllib.request

REPO = "https://github.com/dalves408/halo2-recomp"
TAG = "v1.2.5"
SHA256 = "19c77278c829ffa404c2a22ed74de12dba19b36acb22fb2e58c1864141a0e673"
NAME = "Halo2-Recomp-%s-Windows-x64.zip" % TAG
URL = "%s/releases/download/%s/%s" % (REPO, TAG, NAME)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "h2nx-setup"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


WAITS = (2, 5, 15)   # seconds between tries: home connections drop now and then


def retry(work, sleep):
    """work(), tried up to four times on network errors (not on 404 and the like)."""
    for i in range(len(WAITS) + 1):
        try:
            return work()
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == len(WAITS):
                raise
        except (OSError, HTTPException):
            if i == len(WAITS):
                raise
        sleep(WAITS[i])


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv, get=fetch, sleep=time.sleep, want=SHA256):
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[0], file=sys.stderr)
        return 2
    path = os.path.join(argv[1], NAME)
    try:
        os.makedirs(argv[1], exist_ok=True)
        if os.path.isfile(path) and file_sha256(path) == want:
            print("Update 1.5: using %s, already downloaded" % NAME, file=sys.stderr)
            print(path)
            return 0
        print("Update 1.5: downloading %s from %s" % (NAME, REPO), file=sys.stderr)
        for attempt in range(len(WAITS) + 1):   # a cut-off download fails the check: try again
            data = retry(lambda: get(URL), sleep)
            if hashlib.sha256(data).hexdigest() == want:
                break
            if attempt < len(WAITS):
                sleep(WAITS[attempt])
        else:
            print("The update download is damaged (its checksum doesn't match). "
                  "Try again; if it keeps happening, the release may have changed.", file=sys.stderr)
            return 3
        with open(path + ".part", "wb") as f:
            f.write(data)
        os.replace(path + ".part", path)
    except (urllib.error.URLError, OSError, HTTPException) as e:
        print("Couldn't reach GitHub to get update 1.5 (are you online?): %s" % e, file=sys.stderr)
        return 4
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
