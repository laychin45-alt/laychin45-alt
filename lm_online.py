import argparse
import hashlib
import hmac
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from pathlib import Path, PurePosixPath

from lm_pm import install, _open_package_root, _write_package_file

BASE = "https://raw.githubusercontent.com/laychin45-alt/LAY-MYO/main/"
INDEX_URL = BASE + "registry/index.json"
MAX_SIZE = 1024 * 1024
MAX_PACKAGE_SIZE = 5 * 1024 * 1024
TIMEOUT = 20


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_DOWNLOAD_OPENER = urllib.request.build_opener(_NoRedirectHandler)


def trusted_url(url):
    parsed = urlsplit(url)
    base = urlsplit(BASE)

    return (
        parsed.scheme == "https"
        and parsed.hostname == base.hostname
        and parsed.port is None
        and parsed.username is None
        and parsed.password is None
        and parsed.path.startswith(base.path)
        and not parsed.query
        and not parsed.fragment
    )


def fetch(url, limit=MAX_SIZE):
    if not trusted_url(url):
        raise ValueError("Untrusted download URL")

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "LM-LANGUAGE-Package-Manager/1.0"}
    )

    try:
        response_context = _DOWNLOAD_OPENER.open(
            request,
            timeout=TIMEOUT
        )
    except urllib.error.HTTPError as error:
        if 300 <= error.code < 400:
            raise ValueError("Download redirects are not allowed") from None
        raise

    with response_context as response:
        if not trusted_url(response.geturl()):
            raise ValueError("Unexpected download destination")

        if response.status != 200:
            raise ValueError("Download failed")

        data = response.read(limit + 1)

    if len(data) > limit:
        raise ValueError("Download exceeds size limit")

    return data


def load_registry():
    data = json.loads(fetch(INDEX_URL).decode("utf-8"))

    if not isinstance(data, dict):
        raise ValueError("Invalid registry")

    if data.get("registry") != "LAY MYO TECHNOLOGY":
        raise ValueError("Untrusted registry")

    if not isinstance(data.get("packages"), dict):
        raise ValueError("Invalid package list")

    return data


def safe_file(name):
    if not isinstance(name, str) or not name or len(name) > 200:
        return False

    path = PurePosixPath(name)

    if path.is_absolute() or path.suffix != ".tk":
        return False

    if any(part in ("", ".", "..") for part in name.split("/")):
        return False

    if any(
        not re.fullmatch(r"[A-Za-z0-9_.-]+", part)
        for part in path.parts
    ):
        return False

    return True


def search():
    registry = load_registry()
    packages = registry["packages"]

    if not packages:
        print("No online packages found.")
        return

    print("LM Online Packages")

    for name, item in sorted(packages.items()):
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,49}", name):
            continue

        print(f"{name}  {item.get('latest', 'unknown')}")
        print(" ", item.get("description", ""))


def install_online(name):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,49}", name):
        raise ValueError("Invalid package name")

    registry = load_registry()
    package = registry["packages"].get(name)

    if not isinstance(package, dict):
        raise ValueError("Package not found")

    version = package.get("latest")

    if not isinstance(version, str) or not re.fullmatch(
        r"[0-9]+\.[0-9]+\.[0-9]+", version
    ):
        raise ValueError("Invalid package version")

    version_data = package.get("versions", {}).get(version)

    if not isinstance(version_data, dict):
        raise ValueError("Invalid package version data")

    expected_path = f"packages/{name}/{version}"

    if version_data.get("path") != expected_path:
        raise ValueError("Unsafe registry package path")

    hashes = version_data.get("files")

    if not isinstance(hashes, dict):
        raise ValueError("Invalid file hash list")

    manifest_url = BASE + "registry/" + expected_path + "/lm-package.json"
    manifest_bytes = fetch(manifest_url)

    expected_manifest_hash = hashes.get("lm-package.json")

    if not isinstance(expected_manifest_hash, str):
        raise ValueError("Manifest hash missing")

    actual_hash = hashlib.sha256(manifest_bytes).hexdigest()

    if not hmac.compare_digest(actual_hash, expected_manifest_hash):
        raise ValueError("Manifest SHA-256 verification failed")

    manifest = json.loads(manifest_bytes.decode("utf-8"))

    if not isinstance(manifest, dict):
        raise ValueError("Invalid package manifest")

    if manifest.get("name") != name or manifest.get("version") != version:
        raise ValueError("Package identity mismatch")

    files = manifest.get("files")

    if not isinstance(files, list) or not files:
        raise ValueError("Invalid package file list")

    if len(files) > 100:
        raise ValueError("Too many package files")

    if not all(safe_file(filename) for filename in files):
        raise ValueError("Unsafe package file path")

    if len(set(files)) != len(files):
        raise ValueError("Duplicate package file entry")

    if set(hashes) != set(files) | {"lm-package.json"}:
        raise ValueError("Registry file list mismatch")

    total_size = len(manifest_bytes)

    if total_size > MAX_PACKAGE_SIZE:
        raise ValueError("Package exceeds total size limit")

    with tempfile.TemporaryDirectory(prefix="lm_online_") as temp:
        folder = Path(temp)
        root_fd = _open_package_root(folder)
        try:
            _write_package_file(
                root_fd, PurePosixPath("lm-package.json"), manifest_bytes
            )

            for filename in files:
                expected_hash = hashes.get(filename)
                if not isinstance(expected_hash, str) or not re.fullmatch(
                    r"[0-9a-f]{64}", expected_hash
                ):
                    raise ValueError("Invalid file hash")

                url = BASE + "registry/" + expected_path + "/" + filename
                content = fetch(url)
                total_size += len(content)
                if total_size > MAX_PACKAGE_SIZE:
                    raise ValueError("Package exceeds total size limit")

                actual_hash = hashlib.sha256(content).hexdigest()
                if not hmac.compare_digest(actual_hash, expected_hash):
                    raise ValueError(f"SHA-256 verification failed: {filename}")

                _write_package_file(
                    root_fd, PurePosixPath(filename), content
                )
        finally:
            os.close(root_fd)

        install(folder)


def main():
    parser = argparse.ArgumentParser(
        description="LM LANGUAGE Online Package Manager"
    )

    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("search")

    online_install = commands.add_parser("install-online")
    online_install.add_argument("name")

    args = parser.parse_args()

    try:
        if args.command == "search":
            search()
        elif args.command == "install-online":
            install_online(args.name)

    except Exception as error:
        print("LM Online Error:", error, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
