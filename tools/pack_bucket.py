"""Makes a .bucket file from a plugin folder.

Usage: python3 tools/pack_bucket.py plugins/example-gain   (writes example.gain.bucket here)
"""

import argparse
import json
import pathlib
import sys
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from gateway.manifest import check_manifest


def pack(source, output_folder="."):
    source = pathlib.Path(source)
    manifest = json.loads((source / "manifest.json").read_text())
    check_manifest(manifest)
    if not (source / "plugin.py").is_file():
        raise SystemExit("plugin.py is necessary")
    output = pathlib.Path(output_folder) / f"{manifest['identifier']}.bucket"
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(source.rglob("*")):
            hidden = any(part.startswith(".") or part == "__pycache__" for part in path.relative_to(source).parts)
            if path.is_file() and not path.is_symlink() and not hidden:
                archive.write(path, path.relative_to(source).as_posix())
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Make a .bucket file from a plugin folder")
    parser.add_argument("folder", type=pathlib.Path)
    print(pack(parser.parse_args().folder))
