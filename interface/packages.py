"""A .bucket file: a zip with manifest.json and plugin.py at its top. Installs, lists and removes them."""

import io
import json
import pathlib
import shutil
import stat
import zipfile

from gateway.manifest import Refused, check_manifest, require

LARGEST_FILE = 10 * 1024 * 1024
LARGEST_CONTENT = 20 * 1024 * 1024


def install(content, folder):
    """Checks the .bucket bytes and unpacks them into folder/<identifier>. Runs nothing. Gives the manifest."""
    require(len(content) <= LARGEST_FILE, "the file is larger than 10 MB")
    try:
        archive = zipfile.ZipFile(io.BytesIO(content))
        entries = [entry for entry in archive.infolist() if not entry.is_dir()]
        require(sum(entry.file_size for entry in entries) <= LARGEST_CONTENT, "the content is larger than 20 MB")
        for entry in entries:
            parts = entry.filename.split("/")
            require(not ({"", ".", ".."} & set(parts)) and "\\" not in entry.filename and ":" not in entry.filename,
                    "a file name leaves the folder")
            require(not stat.S_ISLNK(entry.external_attr >> 16), "links are not permitted")
        require("plugin.py" in archive.namelist(), "plugin.py is necessary")
        manifest = json.loads(archive.read("manifest.json"))
        check_manifest(manifest)
        target = pathlib.Path(folder) / manifest["identifier"]
        require(not target.exists(), "this plugin is installed already: remove it first")
        try:
            archive.extractall(target)
        except (OSError, zipfile.BadZipFile):
            shutil.rmtree(target, ignore_errors=True)
            raise
    except (zipfile.BadZipFile, KeyError, json.JSONDecodeError, UnicodeDecodeError, OSError):
        raise Refused("this is not a good .bucket file")
    return manifest


def installed(folder):
    """Gives the manifests of the installed plugins."""
    return [json.loads(path.read_text()) for path in sorted(pathlib.Path(folder).glob("*/manifest.json"))]
