import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from stdlib import path_security as ps


class PathSecurityRaceTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ps.WORKSPACE_ROOT)
        self.base = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def relative(self, path):
        return path.relative_to(ps.WORKSPACE_ROOT).as_posix()

    def test_final_symlink_replacement_race(self):
        parent = self.base / "parent"
        parent.mkdir()

        target = parent / "target.txt"
        target.write_text("ORIGINAL", encoding="utf-8")

        victim = self.base / "victim.txt"
        victim.write_text("PROTECTED", encoding="utf-8")

        real_open_parent = ps._open_parent_fd

        def swap_final(path):
            parent_fd, name = real_open_parent(path)
            (parent / name).unlink()
            (parent / name).symlink_to(victim)
            return parent_fd, name

        with patch.object(ps, "_open_parent_fd", side_effect=swap_final):
            with self.assertRaises(PermissionError):
                ps.open_file(
                    self.relative(target),
                    os.O_WRONLY | os.O_TRUNC
                )

        self.assertEqual(
            victim.read_text(encoding="utf-8"),
            "PROTECTED"
        )

    def test_parent_directory_replacement_race(self):
        parent = self.base / "parent"
        parent.mkdir()

        moved = self.base / "moved"
        redirected = self.base / "redirected"
        redirected.mkdir()

        target = parent / "new.txt"
        real_open_parent = ps._open_parent_fd

        def swap_parent(path):
            parent_fd, name = real_open_parent(path)
            os.rename(parent, moved)
            os.symlink(redirected, parent)
            return parent_fd, name

        try:
            with patch.object(
                ps, "_open_parent_fd", side_effect=swap_parent
            ):
                fd = ps.open_file(
                    self.relative(target),
                    os.O_WRONLY | os.O_CREAT
                )
                try:
                    os.write(fd, b"SAFE")
                finally:
                    os.close(fd)

            self.assertEqual((moved / "new.txt").read_bytes(), b"SAFE")
            self.assertFalse((redirected / "new.txt").exists())

        finally:
            if parent.is_symlink():
                parent.unlink()
            if moved.exists():
                os.rename(moved, parent)

    def test_symlink_parent_directory_blocked(self):
        real_dir = self.base / "real"
        real_dir.mkdir()

        link_dir = self.base / "link"
        link_dir.symlink_to(real_dir, target_is_directory=True)

        target = link_dir / "blocked.txt"

        with self.assertRaises(PermissionError):
            ps.open_file(
                self.relative(target),
                os.O_WRONLY | os.O_CREAT
            )

        self.assertFalse((real_dir / "blocked.txt").exists())

    def test_fifo_special_file_blocked(self):
        fifo = self.base / "test_fifo"
        os.mkfifo(fifo)

        with self.assertRaises(PermissionError):
            ps.open_file(self.relative(fifo), os.O_RDONLY)


if __name__ == "__main__":
    unittest.main(verbosity=2)
