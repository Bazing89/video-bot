"""Per-device async context manager."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .adb_manager import ADBManager, DeviceInfo
from .ui_automation import UIAutomation


class DeviceContextError(RuntimeError):
    pass


async def _adb_shell_execute(command: str) -> bool:
    parts = command.split()
    if len(parts) < 4:
        return False
    serial = parts[1]
    return ADBManager(dry_run=True).shell(serial, *parts[3:]) == ""


class DeviceContext:
    def __init__(self, serial: str, adb: ADBManager | None = None, manager: "DeviceContextManager" | None = None) -> None:
        self.serial = self.serial_number = serial
        self.adb = adb or ADBManager()
        self.manager = manager
        self.ui = UIAutomation(serial, self.adb)
        self.connected_at = datetime.now(timezone.utc)
        self.screen_on = False

    async def __aenter__(self) -> "DeviceContext":
        if not self.adb.connect_device(self.serial):
            raise DeviceContextError(f"Unable to connect to {self.serial}")
        return self

    async def __aexit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        await self.disconnect()

    async def ensure_screen_on(self) -> None:
        if not self.screen_on:
            if await _adb_shell_execute(f"-s {self.serial} shell input swipe 100 500 100 100"):
                self.screen_on = True

    async def launch_app(self, package: str, activity: str | None = None) -> bool:
        component = package if not activity else f"{package}/{activity}"
        return await _adb_shell_execute(f"-s {self.serial} shell am start -n {component}")

    async def disconnect(self) -> bool:
        contexts = self.manager._active_contexts if self.manager else {}
        if self.serial not in contexts and self.manager is not None:
            return False
        if self.manager is not None:
            contexts.pop(self.serial, None)
        self.adb.disconnect_device(self.serial)
        return True

    def close(self) -> None:
        if self.manager:
            self.manager._active_contexts.pop(self.serial, None)
        self.adb.disconnect_device(self.serial)

    def shell(self, *command: str) -> str:
        return self.adb.shell(self.serial, *command)


class DeviceContextManager:
    def __init__(self, adb_manager: ADBManager | None = None) -> None:
        self.adb = adb_manager or ADBManager()
        self._active_contexts: dict[str, DeviceContext] = {}
        self._contexts = self._active_contexts

    async def get_device_context(self, serial: str, timeout: float = 30.0) -> DeviceContext:
        if not serial:
            raise ValueError("serial must not be empty")
        context = DeviceContext(serial, self.adb, self)
        self._active_contexts[serial] = context
        return context

    async def discover_devices(self) -> list[DeviceInfo]:
        return self.adb.discover_devices()

    async def disconnect_device(self, serial: str) -> bool:
        context = self._active_contexts.pop(serial, None)
        if context is None:
            return False
        self.adb.disconnect_device(serial)
        return True

