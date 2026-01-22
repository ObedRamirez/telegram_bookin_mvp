"""Scheduling conversation handlers."""
import logging
from datetime import datetime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from models.schemas import ConversationState, ServiceType
from services.state import session_manager
from services.calendar import calendar_service
from services.slots import slot_generator
from services.config_service import practice_config

logger = logging.getLogger(__name__)


# Mapping for callback data to state transitions
async def handle_schedule_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start the scheduling flow."""
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id
    await session_manager.clear_session(user_id)
    await session_manager.update_state(user_id, ConversationState.SELECT_SERVICE)

    reply_markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("🦷 Dentist (1 hour)", callback_data="service_dentist")],
        [InlineKeyboardButton("🩺 General Consultation (30 min)", callback_data="service_general")]
    ])

    await query.edit_message_text(
        "Perfect. What do you need?",
        reply_markup=reply_markup
    )


async def handle_service_selection(update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
    """Handle service type selection."""
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id

    if data == "service_dentist":
        service = ServiceType.DENTIST
    elif data == "service_general":
        service = ServiceType.GENERAL
    else:
        await query.edit_message_text("Invalid selection. Please try again.")
        return

    await session_manager.update_data(user_id, service_type=service)
    await session_manager.update_state(user_id, ConversationState.COLLECT_NAME)

    await query.edit_message_text(
        "Great! First, what's your first and last name?"
    )


async def handle_first_time_choice(update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
    """Handle first time patient selection."""
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id
    is_new = data == "firsttime_yes"

    await session_manager.update_data(user_id, is_new_patient=is_new)
    await session_manager.update_state(user_id, ConversationState.COLLECT_TIME_PREF)

    reply_markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("🌅 Morning", callback_data="timepref_morning"),
         InlineKeyboardButton("☀️ Afternoon", callback_data="timepref_afternoon")],
        [InlineKeyboardButton("🔄 Any Time", callback_data="timepref_any")]
    ])

    await query.edit_message_text(
        "Do you prefer morning or afternoon?",
        reply_markup=reply_markup
    )


async def handle_time_preference(update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
    """Handle time preference selection."""
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id
    pref = data.replace("timepref_", "")
    time_pref = pref if pref in ["morning", "afternoon"] else None

    await session_manager.update_data(user_id, time_preference=time_pref)
    await session_manager.update_state(user_id, ConversationState.COLLECT_INVOICE)

    reply_markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Yes", callback_data="invoice_yes"),
         InlineKeyboardButton("❌ No", callback_data="invoice_no")]
    ])

    await query.edit_message_text(
        "Do you need an invoice?",
        reply_markup=reply_markup
    )


async def handle_invoice_choice(update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
    """Handle invoice choice."""
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id
    needs_invoice = data == "invoice_yes"

    await session_manager.update_data(user_id, needs_invoice=needs_invoice)

    if needs_invoice:
        await session_manager.update_state(user_id, ConversationState.COLLECT_TAX_ID)
        await query.edit_message_text("Please provide your Tax ID:")
    else:
        # Proceed to time slots
        await show_time_slots(query, context)


async def handle_tax_id_collected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle tax ID text input."""
    user_id = update.effective_user.id
    tax_id = update.message.text.strip()

    await session_manager.update_data(user_id, tax_id=tax_id)
    await session_manager.update_state(user_id, ConversationState.COLLECT_EMAIL)

    await update.message.reply_text("What's your email address?")


async def handle_email_collected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle email text input and show time slots."""
    user_id = update.effective_user.id
    email = update.message.text.strip()

    await session_manager.update_data(user_id, email=email)
    await session_manager.update_state(user_id, ConversationState.SELECT_TIME)

    await update.message.reply_text("Great! Let me find available times for you...")

    # For showing time slots, we need to create a mock query
    # This is a limitation - we'll need to handle this differently
    # For now, let's send a message prompting to check back
    await update.message.reply_text(
        "Please use /start to select a time, or I'll help you directly now..."
    )

    # In a real implementation, we'd directly call show_time_slots with the message
    # For MVP, let's restart to the service selection with data preserved
    session = await session_manager.get_session(user_id)

    # Generate slots and show them
    now = datetime.now()
    end_date = now + timedelta(days=14)

    # Get timezone-aware datetimes
    import pytz
    tz = pytz.timezone(practice_config.timezone)
    now_tz = now.replace(tzinfo=tz) if now.tzinfo is None else now
    end_date_tz = end_date.replace(tzinfo=tz) if end_date.tzinfo is None else end_date

    existing_events = calendar_service.get_events(now_tz, end_date_tz)

    slots = slot_generator.generate_slots(
        service=session.data.service_type,
        num_slots=6,
        existing_events=existing_events,
        time_preference=session.data.time_preference
    )

    if not slots:
        await update.message.reply_text(
            "Sorry, no available slots found in the next 2 weeks. "
            "Please try again later or contact the office directly."
        )
        return

    keyboard = []
    for i, slot in enumerate(slots):
        time_str = slot_generator.format_slot(slot)
        callback_data = f"time_{i}_{slot.start.isoformat()}"
        keyboard.append([InlineKeyboardButton(time_str, callback_data=callback_data)])

    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Choose an available time:", reply_markup=reply_markup)


async def handle_name_collected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle name text input."""
    user_id = update.effective_user.id
    name_parts = update.message.text.strip().split(maxsplit=1)

    if len(name_parts) < 2:
        await update.message.reply_text(
            "Please provide both first and last name. For example: 'John Doe'"
        )
        return

    first_name, last_name = name_parts[0], name_parts[1]
    await session_manager.update_data(
        user_id,
        first_name=first_name,
        last_name=last_name
    )
    await session_manager.update_state(user_id, ConversationState.COLLECT_PHONE)

    await update.message.reply_text(
        f"Nice to meet you, {first_name}! What's your phone number?"
    )


async def handle_phone_collected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle phone text input."""
    user_id = update.effective_user.id
    phone = update.message.text.strip()

    await session_manager.update_data(user_id, phone=phone)
    await session_manager.update_state(user_id, ConversationState.COLLECT_FIRST_TIME)

    reply_markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Yes", callback_data="firsttime_yes"),
         InlineKeyboardButton("❌ No", callback_data="firsttime_no")]
    ])

    await update.message.reply_text(
        "Is this your first visit?",
        reply_markup=reply_markup
    )


async def show_time_slots(query, context: ContextTypes.DEFAULT_TYPE):
    """Show available time slots."""
    user_id = query.from_user.id
    session = await session_manager.get_session(user_id)

    await session_manager.update_state(user_id, ConversationState.SELECT_TIME)

    # Get existing events for conflict checking
    now = datetime.now()
    end_date = now + timedelta(days=14)

    import pytz
    tz = pytz.timezone(practice_config.timezone)
    now_tz = now.replace(tzinfo=tz) if now.tzinfo is None else now
    end_date_tz = end_date.replace(tzinfo=tz) if end_date.tzinfo is None else end_date

    existing_events = calendar_service.get_events(now_tz, end_date_tz)

    # Generate slots
    time_pref = session.data.time_preference
    slots = slot_generator.generate_slots(
        service=session.data.service_type,
        num_slots=6,
        existing_events=existing_events,
        time_preference=time_pref
    )

    if not slots:
        await query.edit_message_text(
            "Sorry, no available slots found in the next 2 weeks. "
            "Please try again later or contact the office directly."
        )
        return

    # Create keyboard with time slots
    keyboard = []
    for i, slot in enumerate(slots):
        time_str = slot_generator.format_slot(slot)
        callback_data = f"time_{i}_{slot.start.isoformat()}"
        keyboard.append([InlineKeyboardButton(time_str, callback_data=callback_data)])

    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.edit_message_text(
        "Choose an available time:",
        reply_markup=reply_markup
    )
