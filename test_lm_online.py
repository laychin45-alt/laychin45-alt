import hashlib
import json
import unittest
import urllib.error
from unittest.mock import patch

import lm_online


class TestLMOnlineSecurity(unittest.TestCase):

    def setUp(self):
        self.manifest = {
            "name": "testpkg",
            "version": "1.0.0",
            "description": "Security test",
            "files": ["hello.tk"]
        }

        self.manifest_bytes = json.dumps(
            self.manifest
        ).encode("utf-8")

        self.file_bytes = b'print("Hello")'

        self.hashes = {
            "lm-package.json": hashlib.sha256(
                self.manifest_bytes
            ).hexdigest(),
            "hello.tk": hashlib.sha256(
                self.file_bytes
            ).hexdigest()
        }

        self.registry = {
            "registry": "LAY MYO TECHNOLOGY",
            "registry_version": "1.0",
            "packages": {
                "testpkg": {
                    "description": "Security test",
                    "latest": "1.0.0",
                    "versions": {
                        "1.0.0": {
                            "path": "packages/testpkg/1.0.0",
                            "files": self.hashes
                        }
                    }
                }
            }
        }

    def fake_fetch(self, url, limit=lm_online.MAX_SIZE):
        if url == lm_online.INDEX_URL:
            return json.dumps(self.registry).encode("utf-8")

        if url.endswith("/lm-package.json"):
            return self.manifest_bytes

        if url.endswith("/hello.tk"):
            return self.file_bytes

        raise ValueError("Unexpected URL")

    def test_fetch_rejects_http_redirect(self):
        redirect = urllib.error.HTTPError(
            lm_online.BASE + "registry/index.json",
            302,
            "Found",
            {"Location": "https://example.com/evil.json"},
            None
        )

        with patch.object(
            lm_online._DOWNLOAD_OPENER,
            "open",
            side_effect=redirect
        ) as mocked_open:
            with self.assertRaisesRegex(ValueError, "redirects are not allowed"):
                lm_online.fetch(lm_online.INDEX_URL)

            mocked_open.assert_called_once()


    def test_safe_file_accepts_tk(self):
        self.assertTrue(lm_online.safe_file("hello.tk"))

    def test_safe_file_rejects_path_traversal(self):
        self.assertFalse(
            lm_online.safe_file("../hello.tk")
        )

    def test_manifest_hash_mismatch_rejected(self):
        self.registry["packages"]["testpkg"]["versions"][
            "1.0.0"
        ]["files"]["lm-package.json"] = "0" * 64

        with patch.object(
            lm_online, "fetch", side_effect=self.fake_fetch
        ), patch.object(lm_online, "install") as mocked_install:

            with self.assertRaises(ValueError):
                lm_online.install_online("testpkg")

            mocked_install.assert_not_called()

    def test_file_hash_mismatch_rejected(self):
        self.hashes["hello.tk"] = "0" * 64

        with patch.object(
            lm_online, "fetch", side_effect=self.fake_fetch
        ), patch.object(lm_online, "install") as mocked_install:

            with self.assertRaises(ValueError):
                lm_online.install_online("testpkg")

            mocked_install.assert_not_called()

    def test_path_traversal_package_rejected(self):
        self.manifest["files"] = ["../evil.tk"]
        self.manifest_bytes = json.dumps(
            self.manifest
        ).encode("utf-8")

        self.hashes.clear()
        self.hashes.update({
            "lm-package.json": hashlib.sha256(
                self.manifest_bytes
            ).hexdigest(),
            "../evil.tk": hashlib.sha256(
                b"evil"
            ).hexdigest()
        })

        with patch.object(
            lm_online, "fetch", side_effect=self.fake_fetch
        ), patch.object(lm_online, "install") as mocked_install:

            with self.assertRaises(ValueError):
                lm_online.install_online("testpkg")

            mocked_install.assert_not_called()

    def test_valid_package_passes_verification(self):
        with patch.object(
            lm_online, "fetch", side_effect=self.fake_fetch
        ), patch.object(lm_online, "install") as mocked_install:

            lm_online.install_online("testpkg")

            mocked_install.assert_called_once()


    def test_trusted_url_accepts_registry_url(self):
        url = lm_online.BASE + "registry/index.json"
        self.assertTrue(lm_online.trusted_url(url))

    def test_trusted_url_rejects_wrong_host(self):
        url = lm_online.BASE.replace(
            "raw.githubusercontent.com",
            "example.com"
        ) + "registry/index.json"
        self.assertFalse(lm_online.trusted_url(url))

    def test_trusted_url_rejects_http(self):
        url = lm_online.BASE.replace("https://", "http://")
        self.assertFalse(lm_online.trusted_url(url))

    def test_trusted_url_rejects_custom_port(self):
        url = lm_online.BASE.replace(
            "raw.githubusercontent.com",
            "raw.githubusercontent.com:8080"
        )
        self.assertFalse(lm_online.trusted_url(url))

    def test_trusted_url_rejects_credentials(self):
        url = lm_online.BASE.replace(
            "https://",
            "https://user:pass@"
        )
        self.assertFalse(lm_online.trusted_url(url))

    def test_trusted_url_rejects_query_and_fragment(self):
        self.assertFalse(
            lm_online.trusted_url(lm_online.BASE + "file.tk?x=1")
        )
        self.assertFalse(
            lm_online.trusted_url(lm_online.BASE + "file.tk#part")
        )

    def test_trusted_url_rejects_path_prefix_attack(self):
        url = lm_online.BASE.rstrip("/") + "EVIL/file.tk"
        self.assertFalse(lm_online.trusted_url(url))


    def test_package_total_size_limit_rejected(self):
        self.file_bytes = b"x" * (lm_online.MAX_PACKAGE_SIZE + 1)
        self.hashes["hello.tk"] = hashlib.sha256(
            self.file_bytes
        ).hexdigest()

        with patch.object(
            lm_online, "fetch", side_effect=self.fake_fetch
        ), patch.object(lm_online, "install") as mocked_install:

            with self.assertRaisesRegex(ValueError, "total size limit"):
                lm_online.install_online("testpkg")

            mocked_install.assert_not_called()

    def test_invalid_file_list_rejected(self):
        self.manifest["files"] = [["invalid.tk"]]
        self.manifest_bytes = json.dumps(
            self.manifest
        ).encode("utf-8")

        self.hashes["lm-package.json"] = hashlib.sha256(
            self.manifest_bytes
        ).hexdigest()

        with patch.object(
            lm_online, "fetch", side_effect=self.fake_fetch
        ), patch.object(lm_online, "install") as mocked_install:

            with self.assertRaises(ValueError):
                lm_online.install_online("testpkg")

            mocked_install.assert_not_called()


    def test_install_uses_descriptor_based_file_writes(self):
        with patch.object(
            lm_online, "fetch", side_effect=self.fake_fetch
        ), patch.object(
            lm_online, "install"
        ), patch.object(
            lm_online.Path, "write_bytes",
            side_effect=AssertionError("Path.write_bytes must not be used")
        ), patch.object(
            lm_online.Path, "mkdir",
            side_effect=AssertionError("Path.mkdir must not be used")
        ), patch.object(
            lm_online, "_write_package_file",
            wraps=lm_online._write_package_file
        ) as writer:
            lm_online.install_online("testpkg")

        self.assertEqual(writer.call_count, 2)
        written_paths = [
            call.args[1].as_posix()
            for call in writer.call_args_list
        ]
        self.assertEqual(
            written_paths,
            ["lm-package.json", "hello.tk"]
        )


if __name__ == "__main__":
    unittest.main()
