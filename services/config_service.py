"""Practice configuration loader and service."""
import json
import os
from typing import Dict, Optional


class PracticeConfig:
    """Manages practice configuration."""

    def __init__(self, config_path: str = 'config/practice_config.json'):
        self.config_path = config_path
        self._config = None
        self.reload()

    def reload(self):
        """Reload configuration from file."""
        with open(self.config_path, 'r') as f:
            self._config = json.load(f)

    @property
    def name(self) -> str:
        return self._config.get('name', 'Medical Practice')

    @property
    def address(self) -> str:
        return self._config.get('address', '')

    @property
    def phone(self) -> str:
        return self._config.get('phone', '')

    @property
    def emergency_note(self) -> str:
        return self._config.get('emergency_note', '')

    @property
    def timezone(self) -> str:
        return self._config.get('timezone', 'America/New_York')

    @property
    def hours(self) -> Dict:
        return self._config.get('hours', {})

    @property
    def rules(self) -> Dict:
        return self._config.get('rules', {})

    @property
    def services(self) -> Dict:
        return self._config.get('rules', {}).get('services', {})

    @property
    def messages(self) -> Dict:
        return self._config.get('messages', {})

    @property
    def calendar_id(self) -> str:
        return self._config.get('calendar_id', 'primary')

    def get_message(self, key: str, default: str = '') -> str:
        """Get a message template by key."""
        return self._config.get('messages', {}).get(key, default)

    def get_service_info(self, service_type: str) -> Optional[Dict]:
        """Get service configuration by type."""
        return self._config.get('rules', {}).get('services', {}).get(service_type)

    def get_hours_for_day(self, day: str) -> Optional[Dict]:
        """Get hours for a specific day (e.g., 'monday')."""
        return self._config.get('hours', {}).get(day.lower())


# Global practice config instance
practice_config = PracticeConfig()
