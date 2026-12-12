"""In-memory ADB-compatible device for tests and dry-run development."""
from __future__ import annotations

from dataclasses import dataclass, field

from .adb_manager import DeviceInfo, DeviceState


@dataclass
class MockDevice:
    serial: str = "MOCK-DEVICE-001"
    state: DeviceState = DeviceState.DEVICE
    commands: list[tuple[str, ...]] = field(default_factory=list)
    screenshot_bytes: bytes = b"mock-png"

    @property
    def info(self) -> DeviceInfo:
        return DeviceInfo(self.serial, self.state, "model:MockDevice")

    def discover_devices(self) -> list[DeviceInfo]:
        return [self.info]

    def connect(self, serial: str | None = None) -> bool:
        return (serial is None or serial == self.serial) and self.state == DeviceState.DEVICE

    def health_check(self) -> bool:
        return self.state == DeviceState.DEVICE

    def shell(self, *command: str) -> str:
        self.commands.append(command)
        return ""

    def screenshot(self) -> bytes:
        self.commands.append(("exec-out", "screencap", "-p"))
        return self.screenshot_bytes
