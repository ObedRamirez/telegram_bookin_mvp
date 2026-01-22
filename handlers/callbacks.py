"""Callback query handlers for inline buttons."""
import logging
from datetime import datetime, timedelta

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from models.schemas import ConversationState, ServiceType
from services.state import session_manager
from services.calendar import calendar_service
from services.slots import slot_generator
from services.config_service import practice_config

logger = logging.getLogger(__name__)


async def handle_time_selection(update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
    """Handle time slot selection."""
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id

    # Parse the selected time
    parts = data.split("_")
    if len(parts) < 3:
        await query.edit_message_text("Invalid selection. Please try again.")
        return

    time_iso = "_".join(parts[2:])
    try:
        selected_time = datetime.fromisoformat(time_iso)
    except ValueError:
        await query.edit_message_text("Invalid time format. Please try again.")
        return

    await session_manager.update_data(user_id, selected_time=selected_time)
    await session_manager.update_state(user_id, ConversationState.CONFIRM_DETAILS)

    # Get session data for confirmation
    session = await session_manager.get_session(user_id)
    appt_data = session.data

    # Build confirmation message
    service_name = practice_config.services[appt_data.service_type.value]['name']

    # Format the time for display
    import pytz
    tz = pytz.timezone(practice_config.timezone)
    localized = selected_time.astimezone(tz)
    time_str = localized.strftime('%A, %b %d at %I:%M %p')

    confirm_text = (
        f"📋 *Appointment Details*\n\n"
        f"👤 Name: {appt_data.first_name} {appt_data.last_name}\n"
        f"📱 Phone: {appt_data.phone}\n"
        f"🦷 Service: {service_name}\n"
        f"📅 Time: {time_str}\n"
    )

    if appt_data.is_new_patient:
        confirm_text += f"🆕 New Patient: Yes\n"

    if appt_data.needs_invoice:
        confirm_text += f"🧾 Invoice: Yes (Tax ID: {appt_data.tax_id})\n"

    confirm_text += f"\nIs this correct?"

    reply_markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Confirm", callback_data=f"confirm_yes_{time_iso}")],
        [InlineKeyboardButton("❌ Cancel", callback_data="confirm_no")]
    ])

    await query.edit_message_text(
        confirm_text,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )


async def handle_confirm_booking(update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
    """Handle booking confirmation."""
    query = update.callback_query
    await query.answer()

    if data == "confirm_no":
        await query.edit_message_text(
            "Booking cancelled. You can start over with /start"
        )
        user_id = query.from_user.id
        await session_manager.clear_session(user_id)
        return

    if not data.startswith("confirm_yes_"):
        return

    user_id = query.from_user.id
    session = await session_manager.get_session(user_id)
    appt_data = session.data

    # Parse time
    time_iso = data.replace("confirm_yes_", "")
    try:
        appt_time = datetime.fromisoformat(time_iso)
    except ValueError:
        await query.edit_message_text("Error processing time. Please try again.")
        return

    # Calculate end time
    duration = slot_generator.get_service_duration(appt_data.service_type)
    end_time = appt_time + timedelta(minutes=duration)

    # Build event details
    patient_type = "New Patient" if appt_data.is_new_patient else "Existing Patient"
    summary = f"{practice_config.services[appt_data.service_type.value]['name']} - {appt_data.first_name} {appt_data.last_name} ({patient_type})"

    description = (
        f"Phone: {appt_data.phone}\n"
        f"Patient Type: {patient_type}\n"
        f"Service: {appt_data.service_type.value}\n"
    )

    if appt_data.needs_invoice:
        description += f"Tax ID: {appt_data.tax_id}\nEmail: {appt_data.email}\n"

    # Create calendar event
    event_id = calendar_service.create_event(
        summary=summary,
        start_time=appt_time,
        end_time=end_time,
        description=description,
        location=f"{practice_config.name} - {practice_config.address}",
        calendar_id=practice_config.calendar_id
    )

    if not event_id:
        await query.edit_message_text(
            "Sorry, there was an error creating your appointment. "
            "Please try again or contact the office."
        )
        return

    await session_manager.set_event_id(user_id, event_id)

    # Ask about reminder
    reply_markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Yes", callback_data="reminder_yes"),
         InlineKeyboardButton("❌ No", callback_data="reminder_no")]
    ])

    # Format the time for display
    import pytz
    tz = pytz.timezone(practice_config.timezone)
    localized = appt_time.astimezone(tz)
    time_str = localized.strftime('%A, %b %d at %I:%M %p')

    await query.edit_message_text(
        f"Done ✅ Your appointment is set for *{time_str}*. "
        f"Would you like me to send you a reminder?",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

    await session_manager.update_state(user_id, ConversationState.COMPLETE)


async def handle_reminder_choice(update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
    """Handle reminder choice."""
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    session = await session_manager.get_session(user_id)

    wants_reminder = data == "reminder_yes"
    await session_manager.update_data(user_id, wants_reminder=wants_reminder)

    # Schedule reminders if requested
    if wants_reminder and session.data.selected_time:
        # This will be handled by the reminder scheduler
        pass

    if wants_reminder:
        message = "Great! I'll send you reminders 24 hours and 2 hours before your appointment."
    else:
        message = "No problem! Your appointment is confirmed."

    message += f"\n\n{practice_config.get_message('cancellation_policy')}"

    await query.edit_message_text(message)
    await session_manager.clear_session(user_id)
