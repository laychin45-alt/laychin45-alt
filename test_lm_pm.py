import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import lm_pm


class TestLMPackageManager(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.package_dir = self.root / "installed"

        self.patch_dir = patch.object(
            lm_pm, "PACKAGE_DIR", self.package_dir
        )
        self.patch_dir.start()
        self.addCleanup(self.patch_dir.stop)

        self.source = self.root / "hello-package"
        self.source.mkdir()

        manifest = {
            "name": "hello-world",
            "version": "1.0.0",
            "description": "Test package",
            "files": ["hello.tk"]
        }

        (self.source / "lm-package.json").write_text(
            json.dumps(manifest),
            encoding="utf-8"
        )

        (self.source / "hello.tk").write_text(
            'ပြပါ("Hello LM!")',
            encoding="utf-8"
        )

    def test_install_preserves_preexisting_temporary_directory(self):
        self.package_dir.mkdir(parents=True)
        temporary = self.package_dir / ".hello-world.installing"
        temporary.mkdir()
        marker = temporary / "owner.txt"
        marker.write_text("Do not delete")

        with self.assertRaises(ValueError):
            lm_pm.install(str(self.source))

        self.assertTrue(marker.is_file())
        self.assertEqual(marker.read_text(), "Do not delete")

    def test_atomic_rename_rejects_existing_destination(self):
        self.package_dir.mkdir(parents=True)
        staging = self.package_dir / ".staging"
        destination = self.package_dir / "hello-world"
        staging.mkdir()
        destination.mkdir()
        (staging / "source.txt").write_text("new")
        (destination / "existing.txt").write_text("original")

        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC
        package_fd = os.open(self.package_dir, flags)
        try:
            with self.assertRaises(FileExistsError):
                lm_pm._rename_noreplace(
                    ".staging", "hello-world", package_fd
                )
        finally:
            os.close(package_fd)

        self.assertTrue((staging / "source.txt").is_file())
        self.assertEqual(
            (destination / "existing.txt").read_text(), "original"
        )

    def test_install_package(self):
        with redirect_stdout(StringIO()):
            lm_pm.install(str(self.source))

        self.assertTrue(
            (self.package_dir / "hello-world" / "hello.tk").is_file()
        )

    def test_list_packages(self):
        with redirect_stdout(StringIO()):
            lm_pm.install(str(self.source))

        output = StringIO()
        with redirect_stdout(output):
            lm_pm.list_packages()

        self.assertIn("hello-world", output.getvalue())

    def test_package_info(self):
        with redirect_stdout(StringIO()):
            lm_pm.install(str(self.source))

        output = StringIO()
        with redirect_stdout(output):
            lm_pm.show_info("hello-world")

        self.assertIn("1.0.0", output.getvalue())
        self.assertIn("hello.tk", output.getvalue())

    def test_remove_package(self):
        with redirect_stdout(StringIO()):
            lm_pm.install(str(self.source))
            lm_pm.remove("hello-world")

        self.assertFalse(
            (self.package_dir / "hello-world").exists()
        )

    def test_duplicate_install_rejected(self):
        with redirect_stdout(StringIO()):
            lm_pm.install(str(self.source))

        with self.assertRaises(ValueError):
            lm_pm.install(str(self.source))

    def test_path_traversal_rejected(self):
        manifest = {
            "name": "unsafe-package",
            "version": "1.0.0",
            "description": "Unsafe test",
            "files": ["../outside.tk"]
        }

        (self.source / "lm-package.json").write_text(
            json.dumps(manifest),
            encoding="utf-8"
        )

        with self.assertRaises(ValueError):
            lm_pm.load_manifest(self.source)


    def test_manifest_symlink_rejected(self):
        outside = self.root / "outside-manifest.json"
        outside.write_text(
            json.dumps({
                "name": "outside-package",
                "version": "1.0.0",
                "description": "Outside manifest",
                "files": ["hello.tk"],
            }),
            encoding="utf-8",
        )

        manifest = self.source / "lm-package.json"
        manifest.unlink()
        manifest.symlink_to(outside)

        with self.assertRaises(ValueError):
            lm_pm.load_manifest(self.source)

    def test_source_file_symlink_rejected(self):
        outside = self.root / "outside.tk"
        outside.write_text('ပြပါ("OUTSIDE")', encoding="utf-8")

        source_file = self.source / "hello.tk"
        source_file.unlink()
        source_file.symlink_to(outside)

        with self.assertRaises(ValueError):
            lm_pm.load_manifest(self.source)


    def test_noncanonical_path_rejected(self):
        manifest = {
            "name": "unsafe-package",
            "version": "1.0.0",
            "description": "Unsafe path",
            "files": ["./hello.tk"],
        }
        (self.source / "lm-package.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )

        with self.assertRaises(ValueError):
            lm_pm.load_manifest(self.source)

    def test_duplicate_file_entry_rejected(self):
        manifest = {
            "name": "duplicate-package",
            "version": "1.0.0",
            "description": "Duplicate entry",
            "files": ["hello.tk", "hello.tk"],
        }
        (self.source / "lm-package.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )

        with self.assertRaises(ValueError):
            lm_pm.load_manifest(self.source)



    def test_package_parent_symlink_rejected(self):
        outside = self.root / "outside"
        outside.mkdir()

        lm_link = self.root / ".lm"
        lm_link.symlink_to(outside, target_is_directory=True)

        package_path = self.root / ".lm" / "packages"

        with patch.object(lm_pm.Path, "home", return_value=self.root):
            with self.assertRaises(OSError):
                lm_pm._open_directory_path(package_path, create=True)

        self.assertFalse((outside / "packages").exists())

if __name__ == "__main__":
    unittest.main()
