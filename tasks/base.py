"""
Abstract job base class for async task processing.
All view generation and data collection jobs should inherit from this.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from datetime import datetime


class JobStatus:
    """Job status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"


class BaseJob(ABC):
    """
    Abstract base class for all async jobs.
    
    Subclasses should implement:
    - get_priority(): Higher number = higher priority
    - can_retry(): Whether this job type supports retries
    - max_retries(): Maximum retry attempts
    
    And override run() with actual job logic.
    """
    
    def __init__(self, job_id: int, video_url: str):
        self.job_id = job_id
        self.video_url = video_url
        self.status = JobStatus.PENDING
        self.progress = 0.0
        self.error_message: Optional[str] = None
        self.created_at = datetime.utcnow()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.retry_count = 0
        self.device_id: Optional[int] = None
    
    @abstractmethod
    def get_priority(self) -> int:
        """Return job priority (higher = more important)."""
        pass
    
    @abstractmethod
    def can_retry(self) -> bool:
        """Whether this job type supports retries."""
        pass
    
    @abstractmethod
    def max_retries(self) -> int:
        """Maximum retry attempts before giving up."""
        pass
    
    async def start(self):
        """Mark job as running and record start time."""
        self.status = JobStatus.RUNNING
        self.started_at = datetime.utcnow()
    
    async def complete(self, result: Any = None):
        """Mark job as completed."""
        self.status = JobStatus.COMPLETED
        self.completed_at = datetime.utcnow()
        if result is not None:
            self.result = result
    
    async def fail(self, error: str):
        """Mark job as failed with optional retry logic."""
        self.error_message = error
        
        if self.can_retry() and self.retry_count < self.max_retries():
            self.status = JobStatus.RETRYING
            self.retry_count += 1
        else:
            self.status = JobStatus.FAILED
    
    @abstractmethod
    async def run(self) -> Any:
        """Execute the job logic. Override in subclasses."""
        pass
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert job to dictionary for serialization/storage."""
        return {
            "job_id": self.job_id,
            "video_url": self.video_url,
            "status": self.status,
            "progress": self.progress,
            "priority": self.get_priority(),
            "device_id": self.device_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error_message": self.error_message,
            "retry_count": self.retry_count,
        }


# Priority classes for different job types
class ViewGenerationJob(BaseJob):
    """Job to generate views on YouTube videos."""
    
    def get_priority(self) -> int:
        return 10
    
    def can_retry(self) -> bool:
        return True
    
    def max_retries(self) -> int:
        return 3
    
    @abstractmethod
    async def run(self) -> Any:
        """
        Override to implement view generation logic.
        
        This typically involves:
        1. Launching browser/ADB session on assigned device
        2. Navigating to video URL
        3. Playing video and letting it buffer
        4. Simulating engagement (scroll, interactions if needed)
        5. Capturing screenshot for diagnostics
        6. Closing device context
        
        Return dict with view_generated boolean and metadata.
        """
        pass


class DataCollectionJob(BaseJob):
    """Job to collect public YouTube data via API."""
    
    def get_priority(self) -> int:
        return 20  # Higher priority than view generation
    
    def can_retry(self) -> bool:
        return False  # API failures are permanent quota drain
    
    def max_retries(self) -> int:
        return 0
    
    @abstractmethod
    async def run(self) -> Any:
        """
        Override to implement data collection via YouTube API.
        
        Example calls:
        - GET /videos/{videoId}/statistics for view counts
        - GET /videos/{videoId}/snippet for title, description
        
        Return dict with collected metrics.
        """
        pass


class HealthCheckJob(BaseJob):
    """Job to check device health and availability."""
    
    def get_priority(self) -> int:
        return 100  # Highest priority
    
    def can_retry(self) -> bool:
        return True
    
    def max_retries(self) -> int:
        return 5
    
    @abstractmethod
    async def run(self) -> Any:
        """
        Override to perform device health checks:
        - Battery level
        - Storage space
        - ADB connection quality
        - Screen state
        
        Return health status dict.
        """
        pass
