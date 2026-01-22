"""Information handlers (pricing, location, human handoff)."""
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from services.config_service import practice_config


async def handle_pricing(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle pricing button."""
    query = update.callback_query
    await query.answer()

    pricing_text = practice_config.get_message('pricing')

    reply_markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("◀️ Back to Menu", callback_data="back_to_main")]
    ])

    await query.edit_message_text(
        pricing_text,
        reply_markup=reply_markup
    )


async def handle_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle location button."""
    query = update.callback_query
    await query.answer()

    location_text = practice_config.get_message('location')

    reply_markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("◀️ Back to Menu", callback_data="back_to_main")]
    ])

    await query.edit_message_text(
        location_text,
        reply_markup=reply_markup
    )


async def handle_human_handoff(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle human handoff button."""
    query = update.callback_query
    await query.answer()

    message = practice_config.get_message('human_handoff')

    reply_markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("◀️ Back to Menu", callback_data="back_to_main")]
    ])

    await query.edit_message_text(
        message,
        reply_markup=reply_markup
    )
