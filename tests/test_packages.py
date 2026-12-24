import io
import pathlib
import tempfile
import unittest
import zipfile

from gateway.manifest import Refused
from interface.packages import install, installed
from tools.pack_bucket import pack

EXAMPLE = pathlib.Path(__file__).resolve().parents[1] / "plugins/example-gain"


class PackageTest(unittest.TestCase):
    def test_pack_and_install(self):
        with tempfile.TemporaryDirectory() as folder:
            content = pack(EXAMPLE, folder).read_bytes()
            install(content, pathlib.Path(folder) / "installed")
            self.assertEqual(installed(pathlib.Path(folder) / "installed")[0]["identifier"], "example.gain")

    def test_file_that_leaves_the_folder_is_refused(self):
        archive_bytes = io.BytesIO()
        with zipfile.ZipFile(archive_bytes, "w") as archive:
            archive.writestr("../escape.py", "")
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(Refused):
            install(archive_bytes.getvalue(), folder)


if __name__ == "__main__":
    unittest.main()
