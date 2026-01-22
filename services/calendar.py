"""Google Calendar API integration service."""
import os
import json
import pickle
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import pytz

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# SCOPES for Google Calendar API
SCOPES = ['https://www.googleapis.com/auth/calendar']


class CalendarService:
    """Handles Google Calendar API operations."""

    def __init__(self, credentials_path: str = 'credentials.json', token_path: str = 'token.json'):
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.service = None
        self.timezone = None

    def authenticate(self) -> bool:
        """Authenticate and create the Calendar service."""
        creds = None

        # Load existing token if available
        if os.path.exists(self.token_path):
            creds = Credentials.from_authorized_user_file(self.token_path, SCOPES)

        # If there are no (valid) credentials, let the user log in
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES
                )
                creds = flow.run_local_server(port=0)

            # Save credentials for next run
            with open(self.token_path, 'w') as token:
                token.write(creds.to_json())

        try:
            self.service = build('calendar', 'v3', credentials=creds)
            return True
        except Exception as e:
            print(f"Error creating Calendar service: {e}")
            return False

    def set_timezone(self, timezone: str):
        """Set the timezone for the calendar."""
        self.timezone = pytz.timezone(timezone)

    def create_event(
        self,
        summary: str,
        start_time: datetime,
        end_time: datetime,
        description: str = "",
        location: str = "",
        calendar_id: str = 'primary'
    ) -> Optional[str]:
        """Create a calendar event and return its ID."""
        if not self.service:
            return None

        # Convert to timezone-aware if needed
        if self.timezone and start_time.tzinfo is None:
            start_time = self.timezone.localize(start_time)
            end_time = self.timezone.localize(end_time)

        event = {
            'summary': summary,
            'location': location,
            'description': description,
            'start': {
                'dateTime': start_time.isoformat(),
            },
            'end': {
                'dateTime': end_time.isoformat(),
            },
        }

        try:
            event_result = self.service.events().insert(
                calendarId=calendar_id,
                body=event
            ).execute()
            return event_result.get('id')
        except HttpError as e:
            print(f"Error creating event: {e}")
            return None

    def update_event(
        self,
        event_id: str,
        summary: str = None,
        start_time: datetime = None,
        end_time: datetime = None,
        description: str = None,
        location: str = None,
        calendar_id: str = 'primary'
    ) -> bool:
        """Update an existing calendar event."""
        if not self.service:
            return False

        # Get existing event
        try:
            existing_event = self.service.events().get(
                calendarId=calendar_id,
                eventId=event_id
            ).execute()
        except HttpError:
            return False

        # Prepare update body
        event_body = {}
        if summary:
            event_body['summary'] = summary
        if description:
            event_body['description'] = description
        if location:
            event_body['location'] = location
        if start_time:
            if self.timezone and start_time.tzinfo is None:
                start_time = self.timezone.localize(start_time)
            event_body['start'] = {'dateTime': start_time.isoformat()}
        if end_time:
            if self.timezone and end_time.tzinfo is None:
                end_time = self.timezone.localize(end_time)
            event_body['end'] = {'dateTime': end_time.isoformat()}

        try:
            self.service.events().patch(
                calendarId=calendar_id,
                eventId=event_id,
                body=event_body
            ).execute()
            return True
        except HttpError as e:
            print(f"Error updating event: {e}")
            return False

    def delete_event(self, event_id: str, calendar_id: str = 'primary') -> bool:
        """Delete a calendar event."""
        if not self.service:
            return False

        try:
            self.service.events().delete(
                calendarId=calendar_id,
                eventId=event_id
            ).execute()
            return True
        except HttpError as e:
            print(f"Error deleting event: {e}")
            return False

    def get_events(
        self,
        start_min: datetime,
        start_max: datetime,
        calendar_id: str = 'primary'
    ) -> List[Dict]:
        """Get events within a time range."""
        if not self.service:
            return []

        if self.timezone and start_min.tzinfo is None:
            start_min = self.timezone.localize(start_min)
        if self.timezone and start_max.tzinfo is None:
            start_max = self.timezone.localize(start_max)

        try:
            events_result = self.service.events().list(
                calendarId=calendar_id,
                timeMin=start_min.isoformat(),
                timeMax=start_max.isoformat(),
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            return events_result.get('items', [])
        except HttpError as e:
            print(f"Error getting events: {e}")
            return []

    def get_upcoming_events(
        self,
        days: int = 7,
        calendar_id: str = 'primary'
    ) -> List[Dict]:
        """Get events starting within the next N days."""
        now = datetime.now(self.timezone) if self.timezone else datetime.now()
        end_date = now + timedelta(days=days)
        return self.get_events(now, end_date, calendar_id)

    def get_user_appointments(
        self,
        phone: str,
        start_min: datetime,
        start_max: datetime,
        calendar_id: str = 'primary'
    ) -> List[Dict]:
        """Get appointments for a specific user (by phone in description)."""
        events = self.get_events(start_min, start_max, calendar_id)
        return [
            e for e in events
            if phone in e.get('description', '')
        ]


# Global calendar service instance
calendar_service = CalendarService()
