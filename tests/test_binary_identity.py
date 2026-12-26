"""Finished-artifact checks: retained metadata, source binding and corruption cases."""
import base64
import io
import json
import shutil
import struct
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT))
from build_support import binary_identity as binary


def flash_image(segment):
    header = bytearray(24)
    header[0], header[1], header[23] = 0xE9, 1, 1
    result = bytes(header) + struct.pack("<II", 0x3C000000, len(segment)) + segment
    checksum = 0xEF
    for byte in segment:
        checksum ^= byte
    result += b"\x00" * (15 - len(result) % 16) + bytes([checksum])
    import hashlib
    return result + hashlib.sha256(result).digest()


def web_files(record):
    encoded = base64.b64encode(binary.canonical(record).encode()).decode()
    files = {
        "index.html": ('<html><head><meta name="elena-build" content="' + encoded
                       + '"/></head><body><script type="module" src="/assets/main.js"></script></body></html>').encode(),
        "assets/main.js": ("/*!" + binary.wrapped(record) + "*/\nconsole.log('fixture');").encode(),
    }
    return receipted(files, record)


def receipted(files, record):
    hashes = {name: binary.digest(data) for name, data in files.items() if name != "build-identity.json"}
    files["build-identity.json"] = json.dumps({"identity": record, "files": hashes}).encode()
    return files


def tar_bytes(files):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w") as archive:
        for name, data in files.items():
            item = tarfile.TarInfo(name)
            item.size = len(data)
            archive.addfile(item, io.BytesIO(data))
    return stream.getvalue()


class BinaryIdentityTests(unittest.TestCase):
    def setUp(self):
        self.record = {"schema": 1, "origin": "fixture", "component": "web", "component_id": "fixture-web",
                       "target": "web-production", "source": "a" * 64, "build": "b" * 64}
        directory = ROOT / "tmp/binary_identity_tests"
        directory.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(dir=directory)
        self.directory = Path(self.temporary.name)
        self.assertTrue(self.directory.resolve().is_relative_to(directory.resolve()))
        self.addCleanup(self.temporary.cleanup)

    def test_identity_survives_inside_loaded_flash_segment(self):
        data = flash_image(b"\x00" + binary.wrapped(self.record).encode() + b"\x00")
        self.assertEqual(binary.firmware_record(data), self.record)

    def test_appended_marker_is_not_a_firmware_identity(self):
        data = flash_image(b"application without metadata") + binary.wrapped(self.record).encode()
        with self.assertRaisesRegex(ValueError, "loaded ESP segments"):
            binary.firmware_record(data)

    def test_corrupt_firmware_sha_and_truncation_are_rejected(self):
        image = flash_image(binary.wrapped(self.record).encode())
        for data in [image[:-1], image[:-1] + bytes([image[-1] ^ 1]), image[:28]]:
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                binary.firmware_record(data)

    def test_firmware_for_another_target_is_rejected(self):
        path = self.directory / "firmware.bin"
        path.write_bytes(flash_image(binary.wrapped(self.record).encode()))
        with mock.patch.object(binary, "identity", return_value={**self.record, "target": "other"}):
            with self.assertRaisesRegex(ValueError, "does not match"):
                binary.verify(self.directory, "firmware", path, "other")

    def test_pico_final_bin_must_match_complete_uf2(self):
        record = {**self.record, "component": "firmware", "target": "pico2_w"}
        data = b"\x00" + binary.wrapped(record).encode() + b"\x00"
        path = self.directory/'pico.bin'
        path.write_bytes(data)
        blocks = []
        count = (len(data)+255)//256
        for i in range(count):
            block = bytearray(512)
            struct.pack_into('<8I',block,0,0x0a324655,0x9e5d5157,0x2000,0x10000000+i*256,256,i,count,0xe48bff59)
            block[32:288] = data[i*256:(i+1)*256].ljust(256,b'\x00')
            struct.pack_into('<I',block,508,0x0ab16f30)
            blocks.append(bytes(block))
        uf2 = path.with_suffix('.uf2');uf2.write_bytes(b''.join(blocks))
        with mock.patch.object(binary,'identity',return_value=record):
            self.assertEqual(binary.verify(self.directory,'firmware',path,'pico2_w')['identity'],record)
            path.write_bytes(data[:-1]+b'x')
            with self.assertRaisesRegex(ValueError,'reconstruct'):
                binary.verify(self.directory,'firmware',path,'pico2_w')
            path.write_bytes(data);uf2.write_bytes(b''.join(blocks[:-1]))
            with self.assertRaisesRegex(ValueError,'Incomplete'):
                binary.verify(self.directory,'firmware',path,'pico2_w')

    def test_source_hash_ignores_crlf_but_detects_code_changes(self):
        for name in binary.COMMON:
            target = self.directory / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, target)
        for name in ['tools/build_firmware_v11.py', 'tools/provenance_gate.py', 'tools/verify_build_artifacts.py', 'simulator_rp2040/CMakeLists.txt', 'simulator_rp2040/dependencies.lock.json', 'simulator_rp2040/tools/build_pico2w.py', 'simulator_rp2040/tools/build_branding.py']:
            target = self.directory / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT/name, target)
        (self.directory / "firmware/src").mkdir(parents=True)
        (self.directory / "firmware/platformio.ini").write_text("[env]\n", encoding="utf-8")
        (self.directory / "firmware/partitions.csv").write_text("fixture\n", encoding="utf-8")
        source = self.directory / "firmware/src/main.cpp"
        source.write_bytes(b"int a=1;\n")
        first = binary.identity(self.directory, "firmware", "target")
        source.write_bytes(b"int a=1;\r\n")
        self.assertEqual(first, binary.identity(self.directory, "firmware", "target"))
        source.write_bytes(b"int a=2;\n")
        self.assertNotEqual(first["build"], binary.identity(self.directory, "firmware", "target")["build"])

    def test_finished_web_requires_html_and_javascript_identities(self):
        files = web_files(self.record)
        self.assertEqual(binary.verify_web_files(files, self.record)["entries"], ["assets/main.js"])
        files["assets/main.js"] = b"console.log('fixture');"
        receipted(files, self.record)
        with self.assertRaisesRegex(ValueError, "JavaScript"):
            binary.verify_web_files(files, self.record)

    def test_modified_web_file_is_rejected_even_with_retained_marker(self):
        files = web_files(self.record)
        files["assets/main.js"] += b"\nconsole.log('modified');"
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            binary.verify_web_files(files, self.record)

    def test_stale_web_build_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "does not match"):
            binary.verify_web_files(web_files(self.record), {**self.record, "source": "c" * 64})

    def test_docker_archive_checks_selected_image_and_layer_whiteouts(self):
        files = web_files(self.record)
        layer = {"srv/" + name: data for name, data in files.items()}
        # A late whiteout must not erase newly added files in this layer.
        layer["srv/.wh..wh..opq"] = b""
        manifest = [{"RepoTags": ["fixture:web"], "Layers": ["base.tar", "app.tar"]}]
        archive = self.directory / "images.tar.gz"
        archive.write_bytes(tar_bytes({"manifest.json": json.dumps(manifest).encode(),
                                       "base.tar": tar_bytes({"srv/old.txt": b"obsolete"}), "app.tar": tar_bytes(layer)}))
        with mock.patch.object(binary, "identity", return_value=self.record):
            result = binary.verify_web_image(self.directory, archive, "fixture:web")
            self.assertNotIn("old.txt", result["files"])
            with self.assertRaisesRegex(ValueError, "explicitly named"):
                binary.verify_web_image(self.directory, archive, "fixture:wrong")


if __name__ == "__main__":
    unittest.main()
