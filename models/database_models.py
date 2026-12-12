"""
SQLAlchemy Database Models for Video Bot
Defines user accounts, view records, and analytics tables
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class User(Base):
    """User account for view generation services"""
    
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    views = relationship("View", back_populates="user", cascade="all, delete-orphan")
    sessions = relationship("Session", back_populates="user", cascade="all, delete-orphan")
    
class View(Base):
    """Individual view generation record"""
    
    __tablename__ = "views"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Video information
    video_url = Column(String(500), nullable=False, index=True)
    video_id = Column(String(20), nullable=True)  # Extracted video ID (e.g., "dQw4w9WgXcQ")
    platform = Column(String(50), default="youtube")
    
    # View details
    view_count = Column(Integer, default=1)
    device_type = Column(String(20), nullable=True)  # mobile, desktop, tablet
    
    # Metadata
    ip_address = Column(String(45), nullable=True)  # IPv4/IPv6 string representation
    user_agent = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Status tracking
    status = Column(String(30), default="queued")  # queued, processing, playback_verified, failed
    error_message = Column(Text, nullable=True)
    playback_seconds = Column(Float, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="views")
    
class Session(Base):
    """Authentication session tracking"""
    
    __tablename__ = "sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token_hash = Column(String(255), unique=True, nullable=False)  # Hashed JWT
    
    # Session metadata
    expires_at = Column(DateTime(timezone=True), nullable=False)
    is_valid = Column(Boolean, default=True)
    
    # Relationships
    user = relationship("User", back_populates="sessions")
    
class AnalyticsData(Base):
    """Aggregated analytics data"""
    
    __tablename__ = "analytics_data"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Period boundaries
    period_start = Column(DateTime(timezone=True), nullable=False, index=True)
    period_end = Column(DateTime(timezone=True), nullable=False, index=True)
    
    # Aggregated metrics
    total_views = Column(Integer, default=0)
    unique_users = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    failure_count = Column(Integer, default=0)
    
    # Platform breakdown (JSONB for flexible schema)
    platform_breakdown = Column(JSONB, nullable=True)
    
    # Performance metrics
    avg_processing_time_ms = Column(Float, nullable=True)
    p95_processing_time_ms = Column(Float, nullable=True)
    p99_processing_time_ms = Column(Float, nullable=True)
    
class RateLimit(Base):
    """Rate limit tracking for API endpoints"""
    
    __tablename__ = "rate_limits"
    
    id = Column(Integer, primary_key=True, index=True)
    endpoint = Column(String(100), nullable=False, unique=True)  # e.g., "/api/v1/views/generate"
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Rate limit metadata
    max_requests = Column(Integer, default=100)
    window_seconds = Column(Integer, default=3600)
    current_count = Column(Integer, default=0)
    reset_time = Column(DateTime(timezone=True), nullable=False)
