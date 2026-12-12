"""
Device health monitoring and automatic reconnect handling.
Checks battery, storage, ADB connectivity, and manages job queuing during issues.
"""
import asyncio
from typing import Dict, List, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import threading
import time


@dataclass
class HealthCheckResult:
    """Result of a device health check."""
    serial: str
    status: str  # "healthy", "warning", "critical"
    battery_level: int = -1
    screen_on: bool = False
    adb_connected: bool = True
    storage_available_mb: int = -1
    last_heartbeat: Optional[datetime] = None
    error_message: Optional[str] = None


class HealthMonitor:
    """
    Monitors health of connected Android devices.
    
    Responsibilities:
    - Periodic health checks (battery, storage, ADB)
    - Detect device disconnects and trigger reconnection
    - Queue jobs when devices become available again
    - Manage degraded device handling
    
    Usage pattern:
        monitor = HealthMonitor(adb_manager=adb_manager, check_interval=60)
        await monitor.start()  # Start background monitoring
        
        # Register job completion callbacks
        monitor.register_job_complete_callback(lambda dev: update_device_status(dev))
        
    """
    
    def __init__(
        self,
        check_interval_seconds: float = 30.0,
        reconnect_delay_seconds: float = 5.0,
        max_reconnect_attempts: int = 3
    ):
        self.check_interval = check_interval_seconds
        self.reconnect_delay = reconnect_delay_seconds
        self.max_reconnect_attempts = max_reconnect_attempts
        
        self._adb_manager = None  # Injected from ADBManager instance
        self._device_health: Dict[str, HealthCheckResult] = {}
        self._job_queues: Dict[str, List] = {}  # Queue of jobs per device
        self._callbacks: List[Callable[[str, HealthCheckResult], None]] = []
        
        self._monitoring_task: Optional[asyncio.Task] = None
        self._running = False
    
    def set_adb_manager(self, adb_manager):
        """Set ADB manager reference after initialization."""
        self._adb_manager = adb_manager
    
    def register_job_complete_callback(self, callback):
        """Register callback for when device becomes available again."""
        self._callbacks.append(callback)
    
    async def start(self):
        """Start background monitoring loop."""
        if self._monitoring_task and not self._monitoring_task.done():
            print("HealthMonitor already running")
            return
        
        self._running = True
        
        try:
            while self._running:
                # Run health checks on all devices
                await asyncio.sleep(self.check_interval)
                
                if not self._adb_manager:
                    continue
                
                # Check each device
                try:
                    devices = await self._adb_manager.discover_devices()
                    
                    for dev in devices:
                        result = await self._check_device_health(dev.serial_number)
                        
                        # Update stored health status
                        if dev.serial_number in self._device_health:
                            old_status = self._device_health[dev.serial_number]
                            
                            # Detect state changes
                            if (result.status == "critical" and 
                                old_status and 
                                old_status.status not in ["critical"]):
                                await self._handle_device_issue(dev.serial_number, result)
                            
                        self._device_health[dev.serial_number] = result
                    
                except Exception as e:
                    print(f"Health check error: {e}")
                
                # Check if any jobs should be retried for reconnected devices
                await self._process_reconnects()
        
        finally:
            self._running = False
    
    async def stop(self):
        """Stop monitoring."""
        self._running = False
        if self._monitoring_task and not self._monitoring_task.done():
            self._monitoring_task.cancel()
    
    async def _check_device_health(self, serial: str) -> Optional[HealthCheckResult]:
        """Check health of single device."""
        try:
            health_info = await self._adb_manager.check_device_health(serial)
            
            if "error" in health_info:
                return HealthCheckResult(
                    serial=serial,
                    status="critical",
                    error_message=health_info["error"]
                )
            
            battery = health_info.get("battery_level", -1)
            health_status = "healthy" if battery > 20 else ("warning" if battery > 5 else "critical")
            
            return HealthCheckResult(
                serial=serial,
                status=health_status,
                battery_level=battery,
                adb_connected=health_info.get("adb_connected", True)
            )
            
        except Exception as e:
            print(f"Health check failed for {serial}: {e}")
            return None
    
    async def _handle_device_issue(self, serial: str, result):
        """Handle device issue (disconnect, low battery, etc.)."""
        if result.status == "critical":
            # Handle reconnection attempt
            if await self._try_reconnect(serial):
                # Device reconnected, notify callbacks
                for callback in self._callbacks:
                    try:
                        callback(serial, result)
                    except Exception as e:
                        print(f"Callback error: {e}")
    
    async def _try_reconnect(self, serial: str) -> bool:
        """Try to reconnect to device."""
        if not self._adb_manager:
            return False
        
        attempts = 0
        while attempts < self.max_reconnect_attempts:
            try:
                devices = await self._adb_manager.discover_devices()
                
                for dev in devices:
                    if serial.lower() in (dev.serial_number.lower(), dev.model.lower()):
                        # Device is back, return True
                        return True
                
                # Device not found yet, wait before retrying
                if attempts < self.max_reconnect_attempts - 1:
                    await asyncio.sleep(self.reconnect_delay)
                    
            except Exception as e:
                print(f"Reconnect attempt {attempts + 1} failed: {e}")
                attempts += 1
        
        return False
    
    async def _process_reconnects(self):
        """Check for devices that reconnected and move queued jobs."""
        reconnected = []
        
        for serial, health in list(self._device_health.items()):
            if health.status == "healthy" and health.adb_connected:
                # Check if device was previously down
                old_status = self._device_health.get(serial)
                if old_status and old_status.status != "healthy":
                    reconnected.append(serial)
        
        for serial in reconnected:
            queued_jobs = self._job_queues.get(serial, [])
            if queued_jobs:
                print(f"Device {serial} reconnected, moving {len(queued_jobs)} jobs back to queue")

    def add_device_to_queue(self, serial: str, job) -> None:
        """Add job to device's pending queue."""
        if serial not in self._job_queues:
            self._job_queues[serial] = []
        
        self._job_queues[serial].append(job)
    
    async def submit_job(self, serial: str, job) -> bool:
        """Submit job for execution on specific device."""
        health = self._device_health.get(serial)
        
        if not health or health.status != "healthy":
            print(f"Cannot submit job to {serial}: status={health.status if health else 'unknown'}")
            return False
        
        # Check battery level threshold
        if health.battery_level < 15:
            print(f"Skipping job on {serial}: low battery ({health.battery_level}%)")
            return False
        
        await self.add_device_to_queue(serial, job)
        
        # Start executing if no other jobs running
        try:
            await self._execute_next_job(serial)
        except Exception as e:
            print(f"Job execution failed for {serial}: {e}")
        
        return True
    
    async def _execute_next_job(self, serial: str) -> None:
        """Execute next available job on device."""
        queued_jobs = self._job_queues.get(serial, [])
        
        if not queued_jobs:
            return
        
        # Pop first job from queue
        job = queued_jobs.pop(0)
        await job.start()
        
        try:
            # Execute job (implementation in job subclass's run() method)
            result = await job.run()
            await job.complete(result)
            
        except Exception as e:
            print(f"Job failed for {serial}: {e}")
            await job.fail(str(e))

    def get_available_devices(self, min_battery: int = 20) -> list:
        """List serial numbers of devices available for new jobs."""
        available = []
        
        for serial, health in self._device_health.items():
            if (health.status == "healthy" and 
                health.adb_connected and 
                health.battery_level >= min_battery):
                available.append(serial)
        
        return available


# Background monitoring example
async def run_health_monitoring(adb_manager, check_interval: float = 60.0):
    """
    Example usage of health monitor with device manager.
    """
    monitor = HealthMonitor(check_interval_seconds=check_interval)
    monitor.set_adb_manager(adb_manager)
    
    # Optional: register callbacks
    async def on_device_reconnected(serial, health):
        print(f"Device {serial} reconnected")
        # Trigger queued jobs
    
    monitor.register_job_complete_callback(on_device_reconnected)
    
    # Start monitoring (runs in background)
    await monitor.start()
