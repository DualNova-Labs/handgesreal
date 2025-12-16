"""
Statistics and Dashboard Pydantic Schemas
Request and response validation schemas for dashboard and analytics endpoints
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class SystemServiceStatus(BaseModel):
    """Schema for individual system service status"""

    name: str = Field(..., description="Service name")
    status: str = Field(..., description="Service status (online, offline, warning)")
    lastCheck: str = Field(..., description="Time since last check")
    responseTime: Optional[float] = Field(
        None, description="Response time in milliseconds"
    )
    uptime: Optional[float] = Field(None, description="Uptime percentage")

    model_config = ConfigDict(from_attributes=True)


class SystemStatus(BaseModel):
    """Schema for overall system status"""

    overall_status: str = Field(
        ..., description="Overall system status (online, degraded, offline)"
    )
    services: list[SystemServiceStatus] = Field(
        ..., description="Status of individual services"
    )
    last_updated: datetime = Field(
        default_factory=datetime.utcnow, description="Last status update time"
    )
    uptime_percentage: float = Field(
        default=100.0, ge=0, le=100, description="System uptime percentage"
    )

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def create_default(cls) -> "SystemStatus":
        """Create default system status"""
        return cls(
            overall_status="online",
            services=[
                SystemServiceStatus(
                    name="Camera Detection",
                    status="online",
                    lastCheck="1 min ago",
                    responseTime=45.2,
                    uptime=99.9,
                ),
                SystemServiceStatus(
                    name="AI Model",
                    status="online",
                    lastCheck="30 sec ago",
                    responseTime=120.5,
                    uptime=99.8,
                ),
                SystemServiceStatus(
                    name="Speech Synthesis",
                    status="online",
                    lastCheck="2 min ago",
                    responseTime=85.0,
                    uptime=99.7,
                ),
                SystemServiceStatus(
                    name="Database",
                    status="online",
                    lastCheck="5 min ago",
                    responseTime=15.3,
                    uptime=99.99,
                ),
            ],
            uptime_percentage=99.9,
        )


class ModelPerformance(BaseModel):
    """Schema for model performance statistics"""

    accuracy: float = Field(..., ge=0, le=100, description="Current model accuracy")
    accuracy_trend: str = Field(
        default="stable", description="Accuracy trend (up, down, stable)"
    )
    accuracy_change: float = Field(
        default=0.0, description="Accuracy change percentage"
    )
    training_data_count: int = Field(..., description="Number of training samples")
    last_trained: Optional[str] = Field(None, description="Last training time")
    model_version: str = Field(default="1.0.0", description="Current model version")
    inference_time_avg: float = Field(
        default=0.0, description="Average inference time in ms"
    )
    supported_gestures: int = Field(
        default=26, description="Number of supported gestures"
    )

    model_config = ConfigDict(from_attributes=True)


class UsageStats(BaseModel):
    """Schema for usage statistics"""

    peak_hours: str = Field(..., description="Peak usage hours")
    most_used_gesture: str = Field(..., description="Most frequently used gesture")
    avg_session_duration: float = Field(
        ..., description="Average session duration in minutes"
    )
    success_rate: float = Field(
        ..., ge=0, le=100, description="Recognition success rate percentage"
    )
    total_users_today: int = Field(default=0, description="Total active users today")
    total_recognitions_today: int = Field(
        default=0, description="Total recognitions today"
    )
    growth_rate: float = Field(default=0.0, description="Usage growth rate percentage")

    model_config = ConfigDict(from_attributes=True)


class StatCard(BaseModel):
    """Schema for dashboard stat card (matching frontend expectations)"""

    title: str = Field(..., description="Stat card title")
    value: str = Field(..., description="Stat value")
    description: str = Field(..., description="Stat description")
    trend: str = Field(
        default="neutral", description="Trend direction (up, down, neutral)"
    )
    trendValue: str = Field(default="", description="Trend value text")
    color: str = Field(default="blue", description="Card accent color")

    model_config = ConfigDict(from_attributes=True)


class DashboardStats(BaseModel):
    """Schema for complete dashboard statistics"""

    # Main stat cards
    model_accuracy: StatCard = Field(..., description="Model accuracy stat")
    active_users: StatCard = Field(..., description="Active users stat")
    gestures_recognized: StatCard = Field(..., description="Gestures recognized stat")
    voice_synthesis: StatCard = Field(..., description="Voice synthesis stat")

    # System status
    system_status: SystemStatus = Field(..., description="System status information")

    # Model performance
    model_performance: ModelPerformance = Field(
        ..., description="Model performance metrics"
    )

    # Usage statistics
    usage_stats: UsageStats = Field(..., description="Usage statistics")

    # Timestamp
    generated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Stats generation timestamp"
    )

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def create_demo(cls) -> "DashboardStats":
        """Create demo dashboard stats"""
        return cls(
            model_accuracy=StatCard(
                title="Model Accuracy",
                value="94.2%",
                description="Current AI model performance",
                trend="up",
                trendValue="+2.1%",
                color="blue",
            ),
            active_users=StatCard(
                title="Active Users",
                value="1,247",
                description="Users this month",
                trend="up",
                trendValue="+12%",
                color="green",
            ),
            gestures_recognized=StatCard(
                title="Gestures Recognized",
                value="18,392",
                description="Total recognitions today",
                trend="up",
                trendValue="+156",
                color="purple",
            ),
            voice_synthesis=StatCard(
                title="Voice Synthesis",
                value="5,643",
                description="Text-to-speech conversions",
                trend="neutral",
                trendValue="stable",
                color="orange",
            ),
            system_status=SystemStatus.create_default(),
            model_performance=ModelPerformance(
                accuracy=94.2,
                accuracy_trend="up",
                accuracy_change=2.1,
                training_data_count=12450,
                last_trained="2 hours ago",
                model_version="1.2.0",
                inference_time_avg=45.5,
                supported_gestures=26,
            ),
            usage_stats=UsageStats(
                peak_hours="2-4 PM",
                most_used_gesture="Hello",
                avg_session_duration=3.2,
                success_rate=91.8,
                total_users_today=156,
                total_recognitions_today=18392,
                growth_rate=12.5,
            ),
        )


class RecentActivityItem(BaseModel):
    """Schema for recent activity item"""

    id: int = Field(..., description="Activity ID")
    type: str = Field(
        ..., description="Activity type (recognition, training, user, system)"
    )
    title: str = Field(..., description="Activity title")
    description: str = Field(..., description="Activity description")
    timestamp: datetime = Field(..., description="Activity timestamp")
    user_id: Optional[int] = Field(None, description="Related user ID")
    user_name: Optional[str] = Field(None, description="Related user name")
    icon: Optional[str] = Field(None, description="Activity icon")
    status: str = Field(default="success", description="Activity status")

    model_config = ConfigDict(from_attributes=True)


class RecentActivityResponse(BaseModel):
    """Schema for recent activity list response"""

    activities: list[RecentActivityItem] = Field(
        ..., description="List of recent activities"
    )
    total: int = Field(..., description="Total activities count")
    has_more: bool = Field(default=False, description="Whether more activities exist")

    model_config = ConfigDict(from_attributes=True)


class AnalyticsTimeRange(BaseModel):
    """Schema for analytics time range selection"""

    start_date: datetime = Field(..., description="Start date for analytics")
    end_date: datetime = Field(..., description="End date for analytics")
    granularity: str = Field(
        default="day", description="Data granularity (hour, day, week, month)"
    )

    model_config = ConfigDict(from_attributes=True)


class TimeSeriesDataPoint(BaseModel):
    """Schema for time series data point"""

    timestamp: datetime = Field(..., description="Data point timestamp")
    value: float = Field(..., description="Data point value")
    label: Optional[str] = Field(None, description="Optional label")

    model_config = ConfigDict(from_attributes=True)


class AnalyticsChartData(BaseModel):
    """Schema for analytics chart data"""

    chart_type: str = Field(..., description="Chart type (line, bar, pie, area, donut)")
    title: str = Field(..., description="Chart title")
    data: list[TimeSeriesDataPoint] = Field(..., description="Chart data points")
    labels: list[str] = Field(default=[], description="Chart labels")
    colors: list[str] = Field(default=[], description="Chart colors")
    total: Optional[float] = Field(None, description="Total value if applicable")

    model_config = ConfigDict(from_attributes=True)


class GestureDistribution(BaseModel):
    """Schema for gesture usage distribution"""

    gesture_name: str = Field(..., description="Gesture name")
    count: int = Field(..., description="Usage count")
    percentage: float = Field(..., ge=0, le=100, description="Usage percentage")
    category: Optional[str] = Field(None, description="Gesture category")

    model_config = ConfigDict(from_attributes=True)


class AnalyticsSummary(BaseModel):
    """Schema for analytics summary"""

    time_range: AnalyticsTimeRange = Field(..., description="Analytics time range")
    total_recognitions: int = Field(..., description="Total recognitions in period")
    total_sessions: int = Field(..., description="Total sessions in period")
    total_users: int = Field(..., description="Total unique users in period")
    avg_accuracy: float = Field(..., description="Average accuracy in period")
    avg_session_duration: float = Field(
        ..., description="Average session duration in minutes"
    )
    recognition_trend: list[TimeSeriesDataPoint] = Field(
        ..., description="Recognition trend over time"
    )
    accuracy_trend: list[TimeSeriesDataPoint] = Field(
        ..., description="Accuracy trend over time"
    )
    gesture_distribution: list[GestureDistribution] = Field(
        ..., description="Gesture usage distribution"
    )
    top_users: list[dict] = Field(default=[], description="Top users by usage")

    model_config = ConfigDict(from_attributes=True)


class UserAnalytics(BaseModel):
    """Schema for user-specific analytics"""

    user_id: int = Field(..., description="User ID")
    total_recognitions: int = Field(..., description="Total recognitions by user")
    total_sessions: int = Field(..., description="Total sessions by user")
    avg_accuracy: float = Field(..., description="Average accuracy for user")
    total_time_spent: float = Field(..., description="Total time spent in minutes")
    favorite_gestures: list[GestureDistribution] = Field(
        ..., description="User's most used gestures"
    )
    activity_by_day: list[TimeSeriesDataPoint] = Field(
        ..., description="User activity by day"
    )
    improvement_rate: float = Field(
        default=0.0, description="User improvement rate percentage"
    )
    streak_days: int = Field(default=0, description="Current usage streak in days")
    achievements: list[dict] = Field(default=[], description="User achievements")

    model_config = ConfigDict(from_attributes=True)


class HealthCheckResponse(BaseModel):
    """Schema for health check response"""

    status: str = Field(..., description="Health status (healthy, degraded, unhealthy)")
    version: str = Field(..., description="API version")
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Check timestamp"
    )
    database: str = Field(default="connected", description="Database connection status")
    model_loaded: bool = Field(default=True, description="ML model loaded status")
    services: dict[str, str] = Field(default={}, description="Services status map")
    uptime_seconds: float = Field(default=0.0, description="Server uptime in seconds")

    model_config = ConfigDict(from_attributes=True)
