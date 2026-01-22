"""Reminder system handlers."""
import logging
from datetime import datetime, timedelta

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from services.calendar import calendar_service
from services.config_service import practice_config

logger = logging.getLogger(__name__)


# Storage for reminder jobs
# Format: {user_id: {event_id: {job_id, reminder_time, appointment_time}}}
reminder_jobs = {}


async def schedule_reminder_jobs(context: ContextTypes.DEFAULT_TYPE):
    """Check for upcoming appointments and schedule reminders."""
    logger.info("Checking for appointments to remind...")

    try:
        # Get events in the next 48 hours
        now = datetime.now()
        events = calendar_service.get_upcoming_events(days=2)

        for event in events:
            event_id = event.get('id')
            if not event_id:
                continue

            start_str = event.get('start', {}).get('dateTime')
            if not start_str:
                continue

            try:
                appt_time = datetime.fromisoformat(start_str.replace('Z', '+00:00'))

                # Extract phone number from description to identify user
                description = event.get('description', '')
                phone_match = [line for line in description.split('\n') if 'Phone:' in line]
                if not phone_match:
                    continue

                # For MVP, we'll need to map phone to user_id
                # This would be stored in a real database
                # For now, skip or use a default

                # Schedule 24h reminder
                time_24h = appt_time - timedelta(hours=24)
                if time_24h > now and time_24h < now + timedelta(hours=1):
                    await send_reminder(context, event, phone=phone_match[0], hours=24)

                # Schedule 2h reminder
                time_2h = appt_time - timedelta(hours=2)
                if time_2h > now and time_2h < now + timedelta(hours=1):
                    await send_reminder(context, event, phone=phone_match[0], hours=2)

            except (ValueError, KeyError) as e:
                logger.error(f"Error processing event {event_id}: {e}")
                continue

    except Exception as e:
        logger.error(f"Error in schedule_reminder_jobs: {e}")


async def send_reminder(context: ContextTypes.DEFAULT_TYPE, event: dict, phone: str, hours: int):
    """Send a reminder message for an appointment."""
    # In a real implementation, we'd:
    # 1. Look up the user_id from the phone number
    # 2. Send the message to that user

    # For MVP, we'll log it
    title = event.get('summary', 'Appointment')
    start_str = event.get('start', {}).get('dateTime')
    appt_time = datetime.fromisoformat(start_str.replace('Z', '+00:00'))

    logger.info(f"Reminder ({hours}h): {title} at {appt_time} - Phone: {phone}")

    # TODO: Implement actual user lookup and message sending
    # This requires storing user_id -> phone mapping


async def handle_reminder_response(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle user response to reminder (confirm/reschedule/cancel)."""
    query = update.callback_query
    await query.answer()

    data = query.data

    if data.startswith("reminder_confirm_"):
        await query.edit_message_text("Thanks for confirming! See you then.")
    elif data.startswith("reminder_reschedule_"):
        await query.edit_message_text("To reschedule, please use /start and select Reschedule.")
    elif data.startswith("reminder_cancel_"):
        event_id = data.replace("reminder_cancel_", "")
        success = calendar_service.delete_event(event_id)
        if success:
            await query.edit_message_text("Your appointment has been cancelled.")
        else:
            await query.edit_message_text("Error cancelling appointment. Please contact the office.")
