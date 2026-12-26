"""Generate immutable build data and check the final flash image, not just the ELF."""
from pathlib import Path
import json
import sys

Import("env")
root = Path(env.subst("$PROJECT_DIR")).resolve().parent
sys.path.insert(0, str(root))
from build_support.binary_identity import identity, wrapped, verify, extract

target = env.subst("$PIOENV")
record = identity(root, "firmware", target)
directory = Path(env.subst("$BUILD_DIR")) / "identity"
directory.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(root / "firmware/scripts"))
from embed_service_web import generate, assets
generate(root / "firmware/include/service_web23_assets", directory, record)
header = directory / "identity_generated.h"
content = "#pragma once\n#define ELENA_BUILD_IDENTITY " + json.dumps(wrapped(record)) + "\n"
if not header.exists() or header.read_text(encoding="utf-8") != content:
    header.write_text(content, encoding="utf-8")
env.Append(CPPPATH=[str(directory)], LINKFLAGS=["-Wl,--undefined=elena_build_identity"])


def finished_image(source, target, env):
    image = Path(env.subst("$BUILD_DIR/${PROGNAME}.bin"))
    result = verify(root, "firmware", image, env.subst("$PIOENV"))
    if env.subst("$PIOENV") == "zentrale_43b":
        final = image.read_bytes()
        import gzip
        for path, mime, data in assets(root / "firmware/include/service_web23_assets", record):
            if data not in final:
                raise ValueError("Final ESP image is missing service UI asset: " + path)
            if path in {"/", "/app.js"} and extract(gzip.decompress(data)) != [record]:
                raise ValueError("Final embedded HTML/JavaScript has no matching build identity: " + path)
    image.with_name("build-identity.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("Verified identity in finished ESP image: " + result["identity"]["build"])


env.AddPostAction("$BUILD_DIR/${PROGNAME}.bin", finished_image)
