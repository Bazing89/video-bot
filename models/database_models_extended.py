from sqlalchemy import Column, Integer, String, Boolean, Numeric, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime

Base = declarative_base()


class User(Base):
    """User account for the video bot system."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    jobs = relationship("Job", back_populates="user")


class Device(Base):
    """Connected Android device (Google Pixel via ADB)."""
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    serial_number = Column(String(50), unique=True, index=True, nullable=False)
    model = Column(String(100), nullable=True)  # e.g., "Pixel 7 Pro"
    android_version = Column(String(10), nullable=True)  # e.g., "13.0"
    
    # Connection state and authorization
    connection_state = Column(String(20), default="disconnected")
    auth_status = Column(String(20), default="authorized")
    
    # Device status metrics
    screen_on = Column(Boolean, default=False)
    battery_level = Column(Integer)  # -1 if unknown
    
    # Timestamps
    last_seen_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    jobs = relationship("Job", back_populates="device")


class Job(Base):
    """Job tracking view generation or data collection."""
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Job target
    video_url = Column(String(500), nullable=False)
    video_id = Column(String(20), nullable=True)  # Extracted from URL
    
    # Job execution status
    status = Column(String(20), default="pending")
    progress = Column(Numeric(5, 2), default=0.0)  # Percentage 0-100
    
    # Execution timestamps
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Error handling
    error_message = Column(Text, nullable=True)
    
    # Job metadata
    screenshot_path = Column(String(500), nullable=True)  # Optional completion capture
    
    # Retry logic
    retry_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    device = relationship("Device", back_populates="jobs")
    user = relationship("User", back_populates="jobs")


class Session(Base):
    """User session token tracking."""
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token_hash = Column(String(256), unique=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    is_valid = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class AnalyticsData(Base):
    """Aggregated analytics per device and period."""
    __tablename__ = "analytics_data"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id"), nullable=False)
    
    # Time range
    period_start = Column(DateTime, nullable=False, index=True)
    period_end = Column(DateTime, nullable=False, index=True)
    
    # Aggregated metrics
    views_generated = Column(Integer, default=0)
    api_quota_used = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    failure_count = Column(Integer, default=0)
    
    # Computed stats
    avg_duration_ms = Column(Integer, nullable=True)
    success_rate = Column(Numeric(5, 2), nullable=True)
    
    # Breakdowns stored as JSON
    platform_breakdown = Column(Text, nullable=True)  # JSON string

    # Ensure uniqueness of period ranges per device
    __table_args__ = (
        {'unique_constraint': [(device_id, period_start, period_end)]},
    )


class RateLimit(Base):
    """Rate limiting tracking for API endpoints."""
    __tablename__ = "rate_limits"

    id = Column(Integer, primary_key=True, index=True)
    endpoint = Column(String(100), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    max_requests = Column(Integer, nullable=False, default=100)
    window_seconds = Column(Integer, nullable=False, default=3600)  # 1 hour
    current_count = Column(Integer, default=0)
    reset_time = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
