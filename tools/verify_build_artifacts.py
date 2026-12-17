"""Check finished artifacts and update the mandatory external provenance ledger."""
import argparse
from pathlib import Path
from provenance_gate import require_artifact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", choices=["firmware", "windows", "web", "web-image", "headless", "pi-image"], required=True)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--target")
    parser.add_argument("--image")
    parser.add_argument("--phase", choices=["build", "deploy"], default="build")
    args = parser.parse_args()
    if args.kind == "pi-image":
        from pi_image_artifacts import verify_private_image
        verify_private_image(Path(__file__).resolve().parents[1], args.artifact, args.image, args.phase)
        return
    require_artifact(Path(__file__).resolve().parents[1], args.kind, args.artifact,
                     target=args.target, image=args.image, phase=args.phase)


if __name__ == "__main__":
    main()
