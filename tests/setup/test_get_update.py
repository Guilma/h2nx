"""Tests for scripts/get-update.py: halo2-recomp's release ZIP, checked.

Run: python3 -m unittest discover -s tests/setup -v
"""
import contextlib
import hashlib
import importlib.util
import io
import os
import tempfile
import unittest
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "get_update", os.path.join(HERE, "..", "..", "scripts", "get-update.py"))
gu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gu)

ZIP = b"PK\x03\x04 pretend release zip"
NAME = "Halo2-Recomp-v1.2.5-Windows-x64.zip"


class Web:
    """Stands in for GitHub: what it was asked, and what it gives."""
    def __init__(self, data=ZIP, online=True, fail_first=0):
        self.data, self.online, self.fail_first = data, online, fail_first
        self.got = []

    def __call__(self, url):
        if not self.online:
            raise urllib.error.URLError("offline")
        self.got.append(url)
        if self.fail_first > 0:
            self.fail_first -= 1
            raise ConnectionResetError("connection reset by peer")
        return self.data


class GetUpdateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dest = self.tmp.name
        self.path = os.path.join(self.dest, NAME)

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self, web):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = gu.main(["get-update.py", self.dest], get=web, sleep=lambda s: None,
                           want=hashlib.sha256(ZIP).hexdigest())
        return code, out.getvalue().strip(), err.getvalue()

    def test_the_release_with_the_patches(self):
        """Not the newest: from 1.2.6 on the ZIP has no patches."""
        web = Web()
        self.run_main(web)
        self.assertEqual(web.got, ["https://github.com/dalves408/halo2-recomp/releases/download/v1.2.5/" + NAME])
        self.assertRegex(gu.SHA256, "^[0-9a-f]{64}$")

    def test_downloads_and_prints_path(self):
        code, out, _ = self.run_main(Web())
        self.assertEqual((code, out), (0, self.path))
        with open(self.path, "rb") as f:
            self.assertEqual(f.read(), ZIP)

    def test_bad_checksum_rejected(self):
        code, out, err = self.run_main(Web(data=b"something else"))
        self.assertEqual((code, out), (3, ""))
        self.assertEqual(os.listdir(self.dest), [])
        self.assertIn("damaged", err)

    def test_used_again_without_the_network(self):
        self.run_main(Web())
        code, out, _ = self.run_main(Web(online=False))
        self.assertEqual((code, out), (0, self.path))

    def test_a_damaged_file_is_replaced(self):
        with open(self.path, "wb") as f:
            f.write(b"half of it")
        code, out, _ = self.run_main(Web())
        self.assertEqual((code, out), (0, self.path))
        with open(self.path, "rb") as f:
            self.assertEqual(f.read(), ZIP)

    def test_retries_dropped_downloads(self):
        code, out, _ = self.run_main(Web(fail_first=2))
        self.assertEqual((code, out), (0, self.path))

    def test_offline_nothing_cached(self):
        code, _, err = self.run_main(Web(online=False))
        self.assertEqual(code, 4)
        self.assertIn("online", err)


if __name__ == "__main__":
    unittest.main()
