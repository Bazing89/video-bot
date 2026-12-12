"""Small UIAutomator facade implemented through ADB shell commands."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from .adb_manager import ADBManager


class UIAutomation:
    def __init__(self, serial: str, adb: ADBManager | None = None) -> None:
        self.serial = serial
        self.adb = adb or ADBManager()

    def screenshot(self, output_path: str | Path | None = None) -> bytes:
        """Capture a PNG using exec-out; optionally persist it locally."""
        # _run_adb is text-oriented, so use subprocess directly via a binary-safe helper.
        import subprocess
        try:
            result = subprocess.run(
                [self.adb.adb_path, "-s", self.serial, "exec-out", "screencap", "-p"],
                capture_output=True, timeout=self.adb.timeout, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError("screenshot timed out") from exc
        if result.returncode:
            raise RuntimeError((result.stderr or b"screenshot failed").decode(errors="replace"))
        data = bytes(result.stdout)
        if output_path is not None:
            Path(output_path).write_bytes(data)
        return data

    def tap(self, x: int, y: int) -> str:
        return self.adb.shell(self.serial, "input", "tap", str(x), str(y))

    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration_ms: int = 300) -> str:
        return self.adb.shell(self.serial, "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(duration_ms))

    def text(self, value: str) -> str:
        # ADB input text uses %s for spaces; avoid shell quoting because args are separated.
        encoded = value.replace("%", "%25").replace(" ", "%s")
        return self.adb.shell(self.serial, "input", "text", encoded)

    def back(self) -> str:
        return self.adb.shell(self.serial, "input", "keyevent", "KEYCODE_BACK")

    def press_home(self) -> str:
        return self.adb.shell(self.serial, "input", "keyevent", "KEYCODE_HOME")
