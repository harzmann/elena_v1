"""Final source-package acceptance. Set ELENA_HEADLESS_PACKAGE; Linux + g++ required."""
import base64
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
import zipfile
import zlib


@unittest.skipUnless(os.environ.get("ELENA_HEADLESS_PACKAGE") and sys.platform == "linux", "explicit final Linux package required")
class PackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temporary.name)
        cls.package = cls.root / "package"
        with zipfile.ZipFile(os.environ["ELENA_HEADLESS_PACKAGE"]) as archive:
            archive.extractall(cls.package)
        subprocess.run([sys.executable, str(cls.package / "verify_release.py")], check=True)
        subprocess.run([sys.executable, str(cls.package / "build_native.py")], check=True)
        cls.library = cls.package / "build/libelena_lifts.so"
        cls.manifest = json.loads((cls.package / "release-manifest.json").read_text())
        cls.receipt = cls.package / "build/build-receipt.json"
        cls.receipt.write_text(json.dumps({"identity": cls.manifest["identity"], "native_sha256": hashlib.sha256(cls.library.read_bytes()).hexdigest()}))

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def test_installer_dry_verification(self):
        subprocess.run([sys.executable, str(self.package / "install.py")], check=True)

    def test_source_png_survives_packaging_and_remains_rebuildable(self):
        # Text newline normalization must never rewrite the PNG signature/chunks.
        import struct
        data = (self.package / 'frontend/src/assets/elena-logo.png').read_bytes()
        self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
        offset = 8
        while offset < len(data):
            size = struct.unpack_from('>I', data, offset)[0]
            end = offset + size + 8
            self.assertLessEqual(end + 4, len(data))
            self.assertEqual(zlib.crc32(data[offset+4:end]) & 0xffffffff,
                             struct.unpack_from('>I', data, end)[0])
            offset = end + 4
        self.assertEqual(offset, len(data))

    def test_modified_css_and_native_library_rejected(self):
        css = self.package / "web/style.css"
        original = css.read_bytes()
        try:
            css.write_bytes(original + b"/* changed */")
            result = subprocess.run([sys.executable, str(self.package / "verify_release.py")], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
        finally:
            css.write_bytes(original)
        original = self.library.read_bytes()
        try:
            self.library.write_bytes(original + b"changed")
            result = subprocess.run([sys.executable, str(self.package / "app.py")], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"gepr", result.stderr)
        finally:
            self.library.write_bytes(original)

    def test_full_entrypoint_sixteen_lifts_and_abrupt_restart(self):
        directory = self.root / "runtime"
        directory.mkdir()
        config = directory / "config.json"
        script = """
from pathlib import Path
from app import defaults,password_hash,atomic_config
import uuid,sys
c=defaults();c['web_password_hash']=password_hash('final-package-test-2026');c['trust_system_clock']=True
for l in c['lifts']:l.update(clock=1,device_id=str(uuid.uuid4()),token='offline-test-token')
atomic_config(Path(sys.argv[1]),c)
"""
        subprocess.run([sys.executable, "-c", script, str(config)], cwd=self.package, check=True)
        # Ask the OS for an unused test port, then close it before starting the service.
        import socket
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0)); port = sock.getsockname()[1]
        auth = "Basic " + base64.b64encode(b"admin:final-package-test-2026").decode()
        def request(path, data=None):
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
            headers = {"Authorization": auth}
            if data is not None: headers.update({"Content-Type": "application/json", "X-ELENA-UI": "1"})
            c.request("GET" if data is None else "POST", path, None if data is None else json.dumps(data), headers)
            r = c.getresponse(); status, body = r.status, r.read(); c.close()
            self.assertEqual(status, 200)
            return json.loads(body)
        def start():
            p = subprocess.Popen([sys.executable, str(self.package / "app.py"), "--config", str(config), "--data", str(directory), "--port", str(port)],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            for _ in range(100):
                if p.poll() is not None: self.fail(p.stderr.read().decode())
                try:
                    status = request("/api/status")
                    if status["buffer"]["pending"] >= 16: return p, status
                except (ConnectionError, http.client.HTTPException): pass
                time.sleep(.05)
            p.kill(); self.fail("No final-package status")
        p, before = start()
        try:
            self.assertEqual(len(before["lifts"]), 16)
            request("/api/command", {"lift": 0, "action": "pause"})
            paused = request("/api/status")["lifts"][0]["state"]["sim_ms"]
            time.sleep(1.1)
            after = request("/api/status")
            self.assertEqual(after["lifts"][0]["state"]["sim_ms"], paused)
            self.assertGreater(after["lifts"][1]["state"]["sim_ms"], paused)
            db = sqlite3.connect(directory / "journal.sqlite3")
            original_ids = {json.loads(zlib.decompress(v[4:]) if isinstance(v, bytes) and v.startswith(b'ELZ1') else v)["event_id"] for (v,) in db.execute("select payload from outbox")}
            db.close()
            self.assertTrue(original_ids)
            p.kill(); p.communicate(timeout=5)
            p, restarted = start()
            db = sqlite3.connect(directory / "journal.sqlite3")
            current_ids = {json.loads(zlib.decompress(v[4:]) if isinstance(v, bytes) and v.startswith(b'ELZ1') else v)["event_id"] for (v,) in db.execute("select payload from outbox")}
            db.close()
            self.assertTrue(original_ids.issubset(current_ids))
            self.assertEqual(len(restarted["lifts"]), 16)
        finally:
            if p.poll() is None: p.terminate()
            p.communicate(timeout=10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
