"""Data models for the Telegram scheduling bot."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from enum import Enum


class ServiceType(str, Enum):
    DENTIST = "dentist"
    GENERAL = "general"


class ConversationState(str, Enum):
    """Conversation flow states."""
    START = "start"
    SELECT_SERVICE = "select_service"
    SELECT_TIME = "select_time"
    CONFIRM_DETAILS = "confirm_details"
    COLLECT_NAME = "collect_name"
    COLLECT_PHONE = "collect_phone"
    COLLECT_FIRST_TIME = "collect_first_time"
    COLLECT_TIME_PREF = "collect_time_pref"
    COLLECT_INVOICE = "collect_invoice"
    COLLECT_TAX_ID = "collect_tax_id"
    COLLECT_EMAIL = "collect_email"
    REQUEST_LOCATION = "request_location"
    COMPLETE = "complete"


@dataclass
class AppointmentData:
    """Stores user appointment data during conversation."""
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    service_type: Optional[ServiceType] = None
    selected_time: Optional[datetime] = None
    is_new_patient: Optional[bool] = None
    time_preference: Optional[str] = None  # "morning" or "afternoon"
    needs_invoice: Optional[bool] = None
    tax_id: Optional[str] = None
    email: Optional[str] = None
    location: Optional[str] = None
    wants_reminder: Optional[bool] = None


@dataclass
class UserSession:
    """User session data."""
    user_id: int
    state: ConversationState
    data: AppointmentData = field(default_factory=AppointmentData)
    current_event_id: Optional[str] = None  # For rescheduling/canceling


@dataclass
class TimeSlot:
    """Represents an available time slot."""
    start: datetime
    end: datetime
    service: ServiceType
