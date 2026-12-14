"""Verify every manifest entry without extracting or executing release content."""

import argparse
import hashlib
import json
import tarfile
from pathlib import PurePosixPath


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive")
    args = parser.parse_args()
    with tarfile.open(args.archive, "r:gz") as archive:
        hashes = {}
        manifest = None
        for member in archive:
            path = PurePosixPath(member.name)
            if (
                not member.isfile()
                or path.is_absolute()
                or ".." in path.parts
                or path.parts[0] != "elena-pilot"
            ):
                raise SystemExit("Unsafe archive member")
            name = path.relative_to("elena-pilot").as_posix()
            if name in hashes:
                raise SystemExit("Duplicate archive member")
            with archive.extractfile(member) as content:
                if name == "SHA256SUMS.json":
                    manifest = json.load(content)
                else:
                    hashes[name] = hashlib.file_digest(content, "sha256").hexdigest()
        if not manifest or manifest["files"] != hashes:
            raise SystemExit("Manifest mismatch")
        if not manifest["contains_private_configuration"] and any(
            name.startswith("runtime/") or name == ".env" for name in hashes
        ):
            raise SystemExit("Unexpected private deployment material")
        print(
            json.dumps(
                {
                    "verified": True,
                    "files": len(hashes),
                    "private": manifest["contains_private_configuration"],
                }
            )
        )


if __name__ == "__main__":
    main()
