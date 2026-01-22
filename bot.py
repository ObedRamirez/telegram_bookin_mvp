"""Main Telegram bot entry point."""
import asyncio
import logging
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes
)

from services.state import session_manager, ConversationState
from services.calendar import calendar_service
from services.config_service import practice_config
from services.slots import slot_generator

# Import handler functions
import handlers.schedule as schedule_handlers
import handlers.callbacks as callback_handlers
import handlers.info as info_handlers
import handlers.reminders as reminder_handlers

# Load environment variables
load_dotenv()

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


# Callback data constants
CALLBACK_SCHEDULE = "schedule"
CALLBACK_RESCHEDULE = "reschedule"
CALLBACK_CANCEL = "cancel"
CALLBACK_PRICING = "pricing"
CALLBACK_LOCATION = "location"
CALLBACK_HUMAN = "human"
BACK_TO_MAIN = "back_to_main"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command - show main menu."""
    user_id = update.effective_user.id
    await session_manager.clear_session(user_id)

    greeting = practice_config.get_message('greeting', "Hi! How can I help you today?")

    keyboard = [
        [InlineKeyboardButton("📅 Schedule", callback_data=CALLBACK_SCHEDULE)],
        [InlineKeyboardButton("🔄 Reschedule", callback_data=CALLBACK_RESCHEDULE)],
        [InlineKeyboardButton("❌ Cancel", callback_data=CALLBACK_CANCEL)],
        [InlineKeyboardButton("💰 Pricing", callback_data=CALLBACK_PRICING)],
        [InlineKeyboardButton("📍 Location", callback_data=CALLBACK_LOCATION)],
        [InlineKeyboardButton("👤 Speak with Human", callback_data=CALLBACK_HUMAN)]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.message:
        await update.message.reply_text(greeting, reply_markup=reply_markup)


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle inline button callbacks."""
    query = update.callback_query
    await query.answer()

    data = query.data

    # Main menu buttons
    if data == CALLBACK_SCHEDULE:
        await schedule_handlers.handle_schedule_start(update, context)
    elif data == CALLBACK_PRICING:
        await info_handlers.handle_pricing(update, context)
    elif data == CALLBACK_LOCATION:
        await info_handlers.handle_location(update, context)
    elif data == CALLBACK_HUMAN:
        await info_handlers.handle_human_handoff(update, context)
    elif data == BACK_TO_MAIN:
        # Show main menu again
        await query.edit_message_text(
            practice_config.get_message('greeting'),
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📅 Schedule", callback_data=CALLBACK_SCHEDULE)],
                [InlineKeyboardButton("🔄 Reschedule", callback_data=CALLBACK_RESCHEDULE)],
                [InlineKeyboardButton("❌ Cancel", callback_data=CALLBACK_CANCEL)],
                [InlineKeyboardButton("💰 Pricing", callback_data=CALLBACK_PRICING)],
                [InlineKeyboardButton("📍 Location", callback_data=CALLBACK_LOCATION)],
                [InlineKeyboardButton("👤 Speak with Human", callback_data=CALLBACK_HUMAN)]
            ])
        )

    # Scheduling flow callbacks
    elif data.startswith("service_"):
        await schedule_handlers.handle_service_selection(update, context, data)
    elif data.startswith("firsttime_"):
        await schedule_handlers.handle_first_time_choice(update, context, data)
    elif data.startswith("timepref_"):
        await schedule_handlers.handle_time_preference(update, context, data)
    elif data.startswith("invoice_"):
        await schedule_handlers.handle_invoice_choice(update, context, data)
    elif data.startswith("time_"):
        await callback_handlers.handle_time_selection(update, context, data)
    elif data.startswith("confirm_"):
        await callback_handlers.handle_confirm_booking(update, context, data)
    elif data.startswith("reminder_"):
        await callback_handlers.handle_reminder_choice(update, context, data)


async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle text messages based on user state."""
    user_id = update.effective_user.id
    session = await session_manager.get_session(user_id)
    state = session.state

    if state == ConversationState.COLLECT_NAME:
        await schedule_handlers.handle_name_collected(update, context)
    elif state == ConversationState.COLLECT_PHONE:
        await schedule_handlers.handle_phone_collected(update, context)
    elif state == ConversationState.COLLECT_TAX_ID:
        await schedule_handlers.handle_tax_id_collected(update, context)
    elif state == ConversationState.COLLECT_EMAIL:
        await schedule_handlers.handle_email_collected(update, context)
    else:
        # Unknown state or no active conversation
        await update.message.reply_text(
            "Please use /start to begin, or select an option from the menu."
        )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    """Log errors caused by updates."""
    logger.error(f"Exception while handling an update: {context.error}", exc_info=context.error)


def main():
    """Start the bot."""
    # Get bot token from environment
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN not found in environment variables")
        return

    # Authenticate with Google Calendar
    if not calendar_service.authenticate():
        logger.error("Failed to authenticate with Google Calendar")
        return

    calendar_service.set_timezone(practice_config.timezone)

    # Create the Application
    application = Application.builder().token(token).build()

    # Add handlers
    application.add_handler(CommandHandler("start", start))

    # Add callback query handler for all buttons
    application.add_handler(CallbackQueryHandler(button_callback))

    # Add text message handler for conversation input
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_message))

    # Add error handler
    application.add_error_handler(error_handler)

    # Schedule reminder jobs
    application.job_queue.run_repeating(
        reminder_handlers.schedule_reminder_jobs,
        interval=3600,  # Check every hour
        first=10
    )

    # Start the bot
    logger.info("Starting bot...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
