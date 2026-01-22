"""Time slot generation service."""
import json
import os
from datetime import datetime, timedelta, time
from typing import List, Optional, Dict
import pytz

from models.schemas import TimeSlot, ServiceType


class SlotGenerator:
    """Generates available appointment time slots."""

    def __init__(self, config_path: str = 'config/practice_config.json'):
        self.config = self._load_config(config_path)
        self.timezone = pytz.timezone(self.config.get('timezone', 'America/New_York'))

    def _load_config(self, config_path: str) -> dict:
        """Load practice configuration."""
        with open(config_path, 'r') as f:
            return json.load(f)

    def get_service_duration(self, service: ServiceType) -> int:
        """Get duration in minutes for a service type."""
        return self.config['rules']['services'][service.value]['duration']

    def is_day_closed(self, date: datetime) -> bool:
        """Check if a date is a closed day."""
        date_str = date.strftime('%Y-%m-%d')
        return date_str in self.config['rules'].get('closed_days', [])

    def get_hours_for_day(self, date: datetime) -> Optional[Dict]:
        """Get hours configuration for a specific day."""
        day_name = date.strftime('%A').lower()
        return self.config['hours'].get(day_name)

    def is_same_day_cutoff_passed(self) -> bool:
        """Check if same-day cutoff time has passed."""
        cutoff_str = self.config['rules']['same_day_cutoff']
        cutoff_time = datetime.strptime(cutoff_str, '%H:%M').time()

        now = datetime.now(self.timezone)
        current_time = now.time()
        return current_time >= cutoff_time

    def generate_slots(
        self,
        service: ServiceType,
        num_slots: int = 6,
        days_ahead: int = 14,
        existing_events: List[Dict] = None,
        time_preference: Optional[str] = None
    ) -> List[TimeSlot]:
        """
        Generate available time slots for a service.

        Args:
            service: Type of service
            num_slots: Number of slots to return
            days_ahead: How many days to look ahead
            existing_events: List of existing calendar events to avoid conflicts
            time_preference: "morning", "afternoon", or None
        """
        slots = []
        duration = self.get_service_duration(service)
        existing_events = existing_events or []

        # Start from tomorrow or today based on cutoff
        now = datetime.now(self.timezone)
        if self.is_same_day_cutoff_passed():
            start_date = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        else:
            start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)

        current_date = start_date

        while len(slots) < num_slots and (current_date - start_date).days < days_ahead:
            # Skip weekends and closed days
            if self.is_day_closed(current_date):
                current_date += timedelta(days=1)
                continue

            hours = self.get_hours_for_day(current_date)
            if not hours:
                current_date += timedelta(days=1)
                continue

            # Generate slots for this day
            day_slots = self._generate_day_slots(
                current_date, hours, duration, existing_events, time_preference
            )
            slots.extend(day_slots)

            current_date += timedelta(days=1)

        return slots[:num_slots]

    def _generate_day_slots(
        self,
        date: datetime,
        hours: Dict,
        duration: int,
        existing_events: List[Dict],
        time_preference: Optional[str]
    ) -> List[TimeSlot]:
        """Generate slots for a specific day."""
        slots = []

        start_time = datetime.strptime(hours['start'], '%H:%M').time()
        end_time = datetime.strptime(hours['end'], '%H:%M').time()

        # Handle lunch break
        lunch_start = None
        lunch_end = None
        if 'lunch_start' in hours and 'lunch_end' in hours:
            lunch_start = datetime.strptime(hours['lunch_start'], '%H:%M').time()
            lunch_end = datetime.strptime(hours['lunch_end'], '%H:%M').time()

        # Handle last bookable time
        last_bookable_str = self.config['rules'].get('last_bookable')
        if last_bookable_str:
            last_bookable = datetime.strptime(last_bookable_str, '%H:%M').time()
        else:
            last_bookable = end_time

        # Create base datetime for the day
        date_base = date.replace(hour=0, minute=0, second=0, microsecond=0)

        # Generate candidate slots
        current_start = datetime.combine(date_base.date(), start_time)

        while True:
            # Calculate end time for this slot
            current_end = current_start + timedelta(minutes=duration)

            # Check if we're past the last bookable time
            slot_end_time = current_end.time()
            if slot_end_time > last_bookable:
                break

            # Check lunch break overlap
            if lunch_start and lunch_end:
                slot_start_time = current_start.time()
                if not (slot_end_time <= lunch_start or slot_start_time >= lunch_end):
                    # Skip lunch period
                    current_start = datetime.combine(date_base.date(), lunch_end)
                    continue

            # Check time preference
            if time_preference:
                hour = current_start.hour
                if time_preference == "morning" and hour >= 12:
                    break
                if time_preference == "afternoon" and hour < 12:
                    current_start = current_start.replace(hour=12, minute=0)
                    continue

            # Check for conflicts with existing events
            if not self._has_conflict(current_start, current_end, existing_events):
                slot = TimeSlot(
                    start=self.timezone.localize(current_start),
                    end=self.timezone.localize(current_end),
                    service=ServiceType.DENTIST  # Will be updated by caller
                )
                slots.append(slot)

            # Move to next slot (15-minute increments)
            current_start = current_start + timedelta(minutes=15)

        return slots

    def _has_conflict(
        self,
        start: datetime,
        end: datetime,
        existing_events: List[Dict]
    ) -> bool:
        """Check if a time slot conflicts with existing events."""
        for event in existing_events:
            event_start_str = event.get('start', {}).get('dateTime')
            event_end_str = event.get('end', {}).get('dateTime')

            if not event_start_str or not event_end_str:
                continue

            try:
                event_start = datetime.fromisoformat(event_start_str.replace('Z', '+00:00'))
                event_end = datetime.fromisoformat(event_end_str.replace('Z', '+00:00'))

                # Check for overlap
                if start < event_end and end > event_start:
                    return True
            except (ValueError, AttributeError):
                continue

        return False

    def format_slot(self, slot: TimeSlot, user_timezone: str = None) -> str:
        """Format a time slot for display."""
        tz = pytz.timezone(user_timezone) if user_timezone else self.timezone
        localized = slot.start.astimezone(tz)
        return localized.strftime('%A, %b %d at %I:%M %p')


# Global slot generator instance
slot_generator = SlotGenerator()
