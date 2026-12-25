import io
import subprocess
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from game import terminal
from game.core import create_world


class WindowsTerminalTests(unittest.TestCase):
    def test_terminal_imports_when_curses_is_unavailable(self):
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys; sys.modules['curses'] = None; import game.terminal",
            ],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_windows_fallback_handles_quit_key(self):
        world = create_world("campaign")
        fake_msvcrt = types.ModuleType("msvcrt")
        fake_msvcrt.getch = lambda: b"x"

        with patch.dict(sys.modules, {"msvcrt": fake_msvcrt}):
            with patch("sys.stdout", new=io.StringIO()):
                terminal.run_windows(world)

    def test_windows_arrow_keys_are_normalized(self):
        fake_msvcrt = types.ModuleType("msvcrt")
        keys = iter((b"\xe0", b"H"))
        fake_msvcrt.getch = lambda: next(keys)

        with patch.dict(sys.modules, {"msvcrt": fake_msvcrt}):
            self.assertEqual(terminal.read_windows_key(), "up")


if __name__ == "__main__":
    unittest.main()
