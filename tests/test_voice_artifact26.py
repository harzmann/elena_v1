"""Copyright (c) 2026 Jörg Harzmann. Final API transfer integrity regression cases."""
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
import pytest

sys.path.insert(0, str(Path(__file__).absolute().parents[1] / "tools"))
from voice_artifact26 import verify_api_archive, read_save_configurations, verify_loaded_configuration


def archive(tmp_path, layers, tags=None, config=b"{}"):
    output = tmp_path / "images.tar"
    with tarfile.open(output, "w") as outer:
        names = []
        for index, entries in enumerate(layers):
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w") as layer:
                for name, data in entries.items():
                    entry = tarfile.TarInfo(name)
                    if data is None:
                        entry.type = tarfile.SYMTYPE
                        entry.linkname = "/outside"
                        layer.addfile(entry)
                    else:
                        entry.size = len(data)
                        layer.addfile(entry, io.BytesIO(data))
            name = f"layer{index}.tar"
            payload = buf.getvalue()
            entry = tarfile.TarInfo(name)
            entry.size = len(payload)
            outer.addfile(entry, io.BytesIO(payload))
            names.append(name)
        metadata = {"config.json": config, "manifest.json": json.dumps([
            {"Config": "config.json", "RepoTags": tags or ["api:test"], "Layers": names}
        ]).encode()}
        for name, data in metadata.items():
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            outer.addfile(entry, io.BytesIO(data))
    return output


def test_current_source_requires_actual_layer_bytes_and_applies_whiteouts(tmp_path):
    output = archive(tmp_path, [
        {"app/elena/old.py": b"old", "app/elena/api.py": b"stale", "app/cache/a": b"old"},
        {"app/elena/.wh.old.py": b"", "app/elena/api.py": b"current",
         "app/cache/.wh..wh..opq": b"", "app/cache/b": b"new"},
    ])
    proof = verify_api_archive(output, "api:test", {"elena/api.py": hashlib.sha256(b"current").hexdigest()})
    assert set(proof["files"]) == {"elena/api.py", "cache/b"}
    assert proof["archive_sha256"] == hashlib.sha256(output.read_bytes()).hexdigest()
    assert proof["image_id"] == "sha256:" + hashlib.sha256(b"{}").hexdigest()
    with pytest.raises(ValueError, match="differs from current source"):
        verify_api_archive(output, "api:test", {"elena/api.py": hashlib.sha256(b"stale").hexdigest()})


@pytest.mark.parametrize("name,data", [
    ("app/elena/api.py", None), ("app/../escape", b"x"), ("/app/elena/api.py", b"x"),
])
def test_unsafe_paths_cannot_be_accepted_as_delivery(tmp_path, name, data):
    with pytest.raises(ValueError):
        verify_api_archive(archive(tmp_path, [{name: data}]), "api:test", {})


def test_wrong_or_duplicated_image_tag_is_rejected(tmp_path):
    output = archive(tmp_path, [{"app/elena/api.py": b"x"}])
    with pytest.raises(ValueError, match="explicitly selected"):
        verify_api_archive(output, "api:other", {})
    output = archive(tmp_path, [], tags=["api:test", "api:test"])
    with pytest.raises(ValueError, match="Duplicate image tag"):
        verify_api_archive(output, "api:test", {})


def test_streamed_export_preserves_exact_config_and_layer_digests(tmp_path):
    config = json.dumps({"architecture": "amd64", "os": "linux", "rootfs": {"diff_ids": ["sha256:layer"]}}).encode()
    output = archive(tmp_path, [], tags=["docker.io/library/api:test"], config=config)
    with output.open("rb") as stream:
        result = read_save_configurations(stream)["api:test"]
    assert result == {"digest": "sha256:" + hashlib.sha256(config).hexdigest(),
                      "layers": ["sha256:layer"], "architecture": "amd64", "os": "linux"}


def test_containerd_manifest_id_requires_unchanged_config_and_all_layers():
    config = "sha256:" + "a" * 64
    manifest = "sha256:" + "b" * 64
    export = {"digest": config, "layers": ["sha256:layer"], "architecture": "amd64", "os": "linux"}
    image = {"Id": config, "RootFS": {"Layers": ["sha256:layer"]}, "Architecture": "amd64", "Os": "linux"}
    assert verify_loaded_configuration(config, export, image) == config
    image = dict(image, Id=manifest, Descriptor={"digest": manifest, "mediaType": "application/vnd.oci.image.manifest.v1+json"})
    assert verify_loaded_configuration(config, export, image) == manifest
    with pytest.raises(ValueError, match="config bytes"):
        verify_loaded_configuration(config, dict(export, digest=manifest), image)
    with pytest.raises(ValueError, match="layer content"):
        verify_loaded_configuration(config, export, dict(image, RootFS={"Layers": ["changed"]}))
    with pytest.raises(ValueError, match="identifier kind"):
        verify_loaded_configuration(config, export, dict(image, Descriptor=None))
