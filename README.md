# Smart Secretary via Telegram - Scheduling MVP

A 100% automated scheduling system for dental and medical practices that integrates with Google Calendar. Patients can book appointments through interactive Telegram conversations with button-based confirmations.

## Features

### 📅 Auto-booking
- Interactive menu with Schedule, Reschedule, Cancel, Pricing, Location options
- Service selection (Dentist - 60min / General Consultation - 30min)
- Dynamic time slot generation (3-6 available options)
- Instant Google Calendar event creation

### ⏰ Reminders
- Automated reminders at T-24h and T-2h before appointments
- Confirm/Reschedule/Cancel options
- Immediate calendar updates on user action

### 📋 Administrative Intake
- Patient name and phone collection
- First-time vs. returning patient tracking
- Time preference selection (morning/afternoon)
- Invoice details (tax ID, email) when needed

## Tech Stack

- **Python 3.9+**
- **python-telegram-bot** - Telegram Bot API wrapper
- **Google Calendar API** - Appointment management
- **APScheduler** - Background reminder scheduling
- **pytz** - Timezone handling

## Project Structure

```
telegram_booking/
├── bot.py                          # Main entry point
├── config/
│   └── practice_config.json        # Practice settings
├── handlers/
│   ├── schedule.py                 # Scheduling flow handlers
│   ├── callbacks.py                # Button callbacks
│   ├── info.py                     # Info handlers (pricing, location)
│   └── reminders.py                # Reminder scheduler
├── services/
│   ├── calendar.py                 # Google Calendar API wrapper
│   ├── slots.py                    # Time slot generation
│   ├── state.py                    # Session management
│   └── config_service.py           # Configuration loader
└── models/
    └── schemas.py                  # Data models
```

## Setup

### Prerequisites

1. Create a Telegram bot via [@BotFather](https://t.me/botfather)
2. Set up Google Calendar API credentials:
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a project and enable Calendar API
   - Create OAuth 2.0 credentials (Desktop app)
   - Download `credentials.json`

### Installation

```bash
# Clone the repository
git clone git@github.com:ObedRamirez/telegram_bookin_mvp.git
cd telegram_bookin_mvp

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install python-telegram-bot google-api-python-client google-auth-httplib2 google-auth-oauthlib apscheduler python-dotenv pytz
```

### Configuration

1. Copy `.env.example` to `.env` and add your Telegram bot token:
   ```
   TELEGRAM_BOT_TOKEN=your_bot_token_here
   ```

2. Place your Google Calendar `credentials.json` in the project root

3. Customize `config/practice_config.json` with your practice details:
   - Name, address, phone
   - Office hours
   - Service durations
   - Closed days

### Running the Bot

```bash
python bot.py
```

On first run, a browser window will open for Google OAuth authentication. After authorization, the bot will start listening for messages.

## Usage

1. Open Telegram and search for your bot
2. Send `/start` to begin
3. Use the interactive buttons to:
   - Schedule a new appointment
   - View pricing/location
   - Contact staff

## Configuration

### Practice Hours

Edit `config/practice_config.json`:

```json
{
  "hours": {
    "monday": {"start": "09:00", "end": "17:00", "lunch_start": "13:00", "lunch_end": "14:00"},
    "tuesday": {"start": "09:00", "end": "17:00", "lunch_start": "13:00", "lunch_end": "14:00"},
    ...
  }
}
```

### Services

```json
{
  "rules": {
    "services": {
      "dentist": {"duration": 60, "name": "Dentist"},
      "general": {"duration": 30, "name": "General Consultation"}
    }
  }
}
```

## Development

### Adding New Features

- **Handlers**: Add new handlers in `handlers/` directory
- **Services**: Add business logic in `services/` directory
- **Models**: Define data structures in `models/schemas.py`

### State Management

User sessions are managed in-memory via `services/state.py`. For production, consider implementing persistent storage.

## License

MIT License - feel free to use this project for your own practice or as a starting point for customization.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
