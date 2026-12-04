import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import lm_publish


class TestLMPublishSecurity(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.registry = self.base / "registry"
        self.registry.mkdir()
        self.index = self.registry / "index.json"
        self.index.write_text(json.dumps({
            "registry": "LAY MYO TECHNOLOGY",
            "packages": {}
        }), encoding="utf-8")
        self.source = self.base / "source"
        self.source.mkdir()
        self.manifest = {
            "name": "sample",
            "version": "1.0.0",
            "description": "Security test",
            "files": ["hello.tk"]
        }
        (self.source / "hello.tk").write_text(
            'print("hello")\n', encoding="utf-8"
        )
        (self.source / "lm-package.json").write_text(
            json.dumps(self.manifest), encoding="utf-8"
        )
        self.patches = [
            patch.object(lm_publish, "ROOT", self.base),
            patch.object(lm_publish, "REGISTRY", self.registry),
            patch.object(lm_publish, "INDEX", self.index),
        ]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    def test_valid_package_publishes(self):
        lm_publish.publish(self.source)
        result = json.loads(self.index.read_text(encoding="utf-8"))
        self.assertIn("sample", result["packages"])
        self.assertTrue(
            (self.registry / "packages/sample/1.0.0/hello.tk").is_file()
        )

    def test_manifest_symlink_rejected(self):
        manifest = self.source / "lm-package.json"
        manifest.unlink()
        outside = self.base / "outside.json"
        outside.write_text(json.dumps(self.manifest), encoding="utf-8")
        manifest.symlink_to(outside)

        with self.assertRaises(ValueError):
            lm_publish.publish(self.source)

    def test_package_file_symlink_rejected(self):
        target = self.source / "hello.tk"
        target.unlink()
        outside = self.base / "outside.tk"
        outside.write_text('print("outside")\n', encoding="utf-8")
        target.symlink_to(outside)

        with self.assertRaises(ValueError):
            lm_publish.publish(self.source)

    def test_registry_index_symlink_rejected(self):
        self.index.unlink()
        outside = self.base / "outside-index.json"
        outside.write_text(json.dumps({
            "registry": "LAY MYO TECHNOLOGY",
            "packages": {}
        }), encoding="utf-8")
        self.index.symlink_to(outside)

        with self.assertRaises((ValueError, OSError)):
            lm_publish.publish(self.source)

    def test_broken_destination_symlink_rejected(self):
        destination = self.registry / "packages/sample/1.0.0"
        destination.parent.mkdir(parents=True)
        destination.symlink_to(self.base / "missing-target")

        with self.assertRaises((ValueError, OSError)):
            lm_publish.publish(self.source)


    def test_nested_directory_symlink_rejected(self):
        outside = self.base / "outside-dir"
        outside.mkdir()
        (outside / "extra.tk").write_text(
            'print("outside")\\n', encoding="utf-8"
        )
        (self.source / "linked-dir").symlink_to(
            outside, target_is_directory=True
        )

        with self.assertRaises(ValueError):
            lm_publish.publish(self.source)

    def test_fifo_source_file_rejected(self):
        import os

        target = self.source / "hello.tk"
        target.unlink()
        os.mkfifo(target)

        with self.assertRaises((ValueError, OSError)):
            lm_publish.publish(self.source)

    def test_index_update_failure_rolls_back_package(self):
        original_index = self.index.read_bytes()

        with patch.object(
            lm_publish.os,
            "rename",
            side_effect=OSError("simulated index update failure"),
        ):
            with self.assertRaisesRegex(
                OSError, "simulated index update failure"
            ):
                lm_publish.publish(self.source)

        destination = self.registry / "packages/sample/1.0.0"
        self.assertFalse(destination.exists())
        self.assertEqual(self.index.read_bytes(), original_index)

    def test_index_update_failure_removes_temporary_index(self):
        with patch.object(
            lm_publish.os,
            "rename",
            side_effect=OSError("simulated index update failure"),
        ):
            with self.assertRaises(OSError):
                lm_publish.publish(self.source)

        temporary_files = list(self.registry.glob(".index-*.tmp"))
        self.assertEqual(temporary_files, [])


    def test_registry_lock_symlink_rejected(self):
        outside = self.base / "outside-lock"
        outside.write_text("do not modify", encoding="utf-8")
        (self.registry / ".publish.lock").symlink_to(outside)

        with self.assertRaises(OSError):
            lm_publish.publish(self.source)

        self.assertEqual(outside.read_text(encoding="utf-8"), "do not modify")

    def test_directory_sync_failure_keeps_published_package(self):
        original_fsync = lm_publish.os.fsync
        calls = 0

        def controlled_fsync(fd):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("simulated registry directory sync failure")
            return original_fsync(fd)

        with patch.object(lm_publish.os, "fsync", side_effect=controlled_fsync):
            lm_publish.publish(self.source)

        destination = self.registry / "packages/sample/1.0.0/hello.tk"
        self.assertTrue(destination.is_file())
        result = json.loads(self.index.read_text(encoding="utf-8"))
        self.assertIn("1.0.0", result["packages"]["sample"]["versions"])


    def test_non_package_special_file_rejected(self):
        import os

        os.mkfifo(self.source / "unexpected.bin")

        with self.assertRaises(ValueError):
            lm_publish.publish(self.source)


if __name__ == "__main__":
    unittest.main()
