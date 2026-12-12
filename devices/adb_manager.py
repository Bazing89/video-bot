"""Synchronous ADB subprocess wrapper with retries and device health checks."""
from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass
from enum import Enum
from typing import Sequence


MAX_OPERATION_TIMEOUT = 30.0


class ADBCommandError(RuntimeError):
    """Raised when an ADB command fails or exceeds its timeout."""


class DeviceState(str, Enum):
    DEVICE = "device"
    OFFLINE = "offline"
    BOOTLOADER = "bootloader"
    UNAUTHORIZED = "unauthorized"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class DeviceInfo:
    serial: str
    state: DeviceState
    details: str = ""

    @property
    def serial_number(self) -> str:
        return self.serial


class ADBManager:
    """Manage ADB devices without shell-string parsing or platform assumptions."""

    def __init__(
        self,
        adb_path: str = "adb",
        *,
        timeout: float = MAX_OPERATION_TIMEOUT,
        max_retries: int = 3,
        backoff_factor: float = 0.5,
        dry_run: bool = True,
    ) -> None:
        self.adb_path = adb_path
        self.timeout = min(float(timeout), MAX_OPERATION_TIMEOUT)
        self.max_retries = max(1, int(max_retries))
        self.backoff_factor = max(0.0, float(backoff_factor))
        self.dry_run = dry_run

    def _run_adb(self, *args: str) -> str:
        """Run one ADB command; Windows-safe argument passing is intentional."""
        try:
            result = subprocess.run(
                [self.adb_path, *args],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
            )
        except (subprocess.TimeoutExpired, TimeoutError) as exc:
            raise ADBCommandError(f"ADB command timed out after {self.timeout:g}s") from exc
        except OSError as exc:
            raise ADBCommandError(f"Unable to execute ADB: {exc}") from exc
        if isinstance(result, (subprocess.TimeoutExpired, TimeoutError)):
            raise ADBCommandError(f"ADB command timed out after {self.timeout:g}s") from result
        output = (result.stdout or "").strip()
        if result.returncode != 0:
            detail = (result.stderr or output or "unknown ADB error").strip()
            raise ADBCommandError(f"adb {' '.join(args)} failed: {detail}")
        return output

    def run(self, *args: str) -> str:
        """Run an ADB operation with exponential-backoff retries."""
        last_error: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                return self._run_adb(*args)
            except ADBCommandError as exc:
                last_error = exc
                if "timed out" in str(exc).lower():
                    raise
                if attempt + 1 < self.max_retries and self.backoff_factor:
                    time.sleep(self.backoff_factor * (2**attempt))
        assert last_error is not None
        raise last_error

    def discover_devices(self) -> list[DeviceInfo]:
        output = self.run("devices", "-l")
        devices: list[DeviceInfo] = []
        for line in output.splitlines():
            line = line.strip()
            if not line or line.lower().startswith("list of devices"):
                continue
            fields = line.split()
            if len(fields) < 2:
                continue
            raw_state = fields[1].lower()
            state = DeviceState(raw_state) if raw_state in DeviceState._value2member_map_ else DeviceState.UNKNOWN
            devices.append(DeviceInfo(fields[0], state, " ".join(fields[2:])))
        return devices

    def connect_device(self, serial: str) -> bool:
        if not serial:
            raise ValueError("serial must not be empty")
        if self.dry_run:
            return True
        self.run("-s", serial, "wait-for-device")
        return self.health_check(serial)

    def disconnect_device(self, serial: str) -> bool:
        if not serial:
            return False
        if self.dry_run:
            return True
        try:
            self.run("disconnect", serial)
            return True
        except ADBCommandError:
            return False

    def health_check(self, serial: str) -> bool:
        if not serial:
            return False
        try:
            state = self.run("-s", serial, "get-state").strip().lower()
        except ADBCommandError:
            return False
        return state == DeviceState.DEVICE.value

    def shell(self, serial: str, *command: str) -> str:
        if not serial or not command:
            raise ValueError("serial and command are required")
        return self.run("-s", serial, "shell", *command)
