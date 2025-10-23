import os
import json
import asyncio
import threading
from datetime import datetime
from typing import Dict, Optional
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters
)

# Load environment variables
load_dotenv()

# Import scrapers
from como_tv_scraper import ComoTVScraper, ScraperConfig
from detail_scraper import ComoTVDetailScraper, DetailScraperConfig
from clean_data import clean_categories_csv, clean_details_csv


class ScraperBot:
    """Telegram Bot for Como TV Scraper Control"""

    def __init__(self):
        self.config = self.load_config()
        self.scraping_status = {
            "is_running": False,
            "type": None,
            "progress": 0,
            "total": 0,
            "current": "",
            "thread": None
        }

    def load_config(self) -> Dict:
        """Load bot configuration from environment variables"""
        config = {
            "telegram_token": os.getenv("TELEGRAM_BOT_TOKEN", ""),
            "proxy_url": os.getenv("PROXY_URL", ""),
            "proxy_enabled": os.getenv("PROXY_ENABLED", "true").lower() == "true",
            "language_code": os.getenv("LANGUAGE_CODE", "it-IT"),
            "category_start": int(os.getenv("CATEGORY_START", "1")),
            "category_end": int(os.getenv("CATEGORY_END", "1000"))
        }

        return config

    def save_config(self):
        """Save runtime config changes to .env file"""
        try:
            env_path = ".env"
            env_lines = []

            # Read existing .env if it exists
            if os.path.exists(env_path):
                with open(env_path, 'r') as f:
                    env_lines = f.readlines()

            # Update or add config values
            config_map = {
                "TELEGRAM_BOT_TOKEN": self.config['telegram_token'],
                "PROXY_URL": self.config['proxy_url'],
                "PROXY_ENABLED": str(self.config['proxy_enabled']).lower(),
                "LANGUAGE_CODE": self.config['language_code'],
                "CATEGORY_START": str(self.config['category_start']),
                "CATEGORY_END": str(self.config['category_end'])
            }

            updated_keys = set()
            for i, line in enumerate(env_lines):
                for key, value in config_map.items():
                    if line.startswith(f"{key}="):
                        env_lines[i] = f"{key}={value}\n"
                        updated_keys.add(key)
                        break

            # Add new keys that weren't in the file
            for key, value in config_map.items():
                if key not in updated_keys:
                    env_lines.append(f"{key}={value}\n")

            # Write back to .env
            with open(env_path, 'w') as f:
                f.writelines(env_lines)

        except Exception as e:
            print(f"Error saving config: {e}")

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start command handler"""
        keyboard = [
            [
                InlineKeyboardButton("📁 Scrape Categories", callback_data="scrape_categories"),
                InlineKeyboardButton("📄 Scrape Details", callback_data="scrape_details")
            ],
            [
                InlineKeyboardButton("🧹 Clean Data", callback_data="clean_data"),
                InlineKeyboardButton("📊 Status", callback_data="status")
            ],
            [
                InlineKeyboardButton("⚙️ Settings", callback_data="settings"),
                InlineKeyboardButton("📥 Download", callback_data="download")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        welcome_text = """
🤖 *Como TV Scraper Bot*

Welcome! I can help you scrape Como TV content.

*Current Config:*
🌍 Language: `{}`
🔒 Proxy: `{}`
📦 Categories: `{} - {}`

Choose an option below:
        """.format(
            self.config['language_code'],
            'Enabled' if self.config['proxy_enabled'] else 'Disabled',
            self.config['category_start'],
            self.config['category_end']
        )

        await update.message.reply_text(
            welcome_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

    async def button_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle button callbacks"""
        query = update.callback_query
        await query.answer()

        data = query.data

        if data == "scrape_categories":
            await self.handle_scrape_categories(query, context)
        elif data == "scrape_details":
            await self.handle_scrape_details(query, context)
        elif data == "clean_data":
            await self.handle_clean_data(query, context)
        elif data == "status":
            await self.handle_status(query, context)
        elif data == "settings":
            await self.handle_settings(query, context)
        elif data == "download":
            await self.handle_download_menu(query, context)
        elif data.startswith("download_"):
            await self.handle_download_file(query, context, data)
        elif data == "stop_scraping":
            await self.handle_stop(query, context)

    async def handle_scrape_categories(self, query, context):
        """Handle category scraping"""
        if self.scraping_status["is_running"]:
            await query.edit_message_text("⚠️ Scraping is already running! Use /stop to cancel.")
            return

        await query.edit_message_text(
            f"🚀 Starting category scraping...\n"
            f"Range: {self.config['category_start']} - {self.config['category_end']}\n\n"
            f"This will take a while. I'll notify you when done!"
        )

        # Run scraping in background thread
        thread = threading.Thread(
            target=self.run_category_scraping,
            args=(query.message.chat_id, context.bot)
        )
        thread.start()
        self.scraping_status["thread"] = thread

    def run_category_scraping(self, chat_id, bot):
        """Run category scraping (blocking)"""
        self.scraping_status["is_running"] = True
        self.scraping_status["type"] = "categories"

        try:
            # Configure scraper
            config = ScraperConfig(
                proxy_enabled=self.config['proxy_enabled'],
                proxy_http=self.config['proxy_url'],
                proxy_https=self.config['proxy_url']
            )

            scraper = ComoTVScraper(config)

            # Update headers with language code
            scraper.headers["x-languagecode"] = self.config['language_code']

            # Run scraping
            summary = scraper.scan_all_categories(
                start_id=self.config['category_start'],
                end_id=self.config['category_end'],
                output_file="output/all_categories.csv"
            )

            # Send completion message
            asyncio.run(self.send_message(
                bot, chat_id,
                f"✅ *Category scraping complete!*\n\n"
                f"Total: {summary['total_categories']}\n"
                f"Success: {summary['successful']}\n"
                f"Failed: {summary['failed']}\n"
                f"Items: {summary['total_items']}\n\n"
                f"File: output/all_categories.csv"
            ))

            # Send file
            asyncio.run(self.send_file(bot, chat_id, "output/all_categories.csv"))

        except Exception as e:
            asyncio.run(self.send_message(
                bot, chat_id,
                f"❌ Error during scraping:\n`{str(e)}`"
            ))

        finally:
            self.scraping_status["is_running"] = False

    async def handle_scrape_details(self, query, context):
        """Handle detail scraping"""
        if self.scraping_status["is_running"]:
            await query.edit_message_text("⚠️ Scraping is already running! Use /stop to cancel.")
            return

        # Check if categories CSV exists
        if not os.path.exists("output/all_categories_cleaned.csv"):
            await query.edit_message_text(
                "⚠️ No categories found!\n\n"
                "Please run:\n"
                "1. Scrape Categories first\n"
                "2. Clean Data\n"
                "3. Then scrape details"
            )
            return

        await query.edit_message_text(
            "🚀 Starting detail scraping...\n\n"
            "This will take a while. I'll send updates!"
        )

        # Run scraping in background thread
        thread = threading.Thread(
            target=self.run_detail_scraping,
            args=(query.message.chat_id, context.bot)
        )
        thread.start()
        self.scraping_status["thread"] = thread

    def run_detail_scraping(self, chat_id, bot):
        """Run detail scraping (blocking)"""
        self.scraping_status["is_running"] = True
        self.scraping_status["type"] = "details"

        try:
            # Configure scraper
            config = DetailScraperConfig(
                proxy_enabled=self.config['proxy_enabled'],
                proxy_http=self.config['proxy_url'],
                proxy_https=self.config['proxy_url']
            )

            scraper = ComoTVDetailScraper(config)

            # Update headers with language code
            scraper.headers["x-languagecode"] = self.config['language_code']

            # Load content IDs
            from detail_scraper import load_content_ids_from_csv
            content_ids = load_content_ids_from_csv("output/all_categories_cleaned.csv")

            if not content_ids:
                asyncio.run(self.send_message(bot, chat_id, "❌ No content IDs found!"))
                return

            # Run scraping
            summary = scraper.scrape_multiple_details(
                content_ids=content_ids,
                output_file="output/content_details.csv"
            )

            # Send completion message
            asyncio.run(self.send_message(
                bot, chat_id,
                f"✅ *Detail scraping complete!*\n\n"
                f"Total: {summary['total']}\n"
                f"Success: {summary['successful']}\n"
                f"Failed: {summary['failed']}\n\n"
                f"File: output/content_details.csv"
            ))

            # Send file
            asyncio.run(self.send_file(bot, chat_id, "output/content_details.csv"))

        except Exception as e:
            asyncio.run(self.send_message(
                bot, chat_id,
                f"❌ Error during scraping:\n`{str(e)}`"
            ))

        finally:
            self.scraping_status["is_running"] = False

    async def handle_clean_data(self, query, context):
        """Handle data cleaning"""
        await query.edit_message_text("🧹 Cleaning data...")

        try:
            # Clean categories
            if os.path.exists("output/all_categories.csv"):
                clean_categories_csv()
                msg = "✅ Categories cleaned!\n\n"
            else:
                msg = "⚠️ No categories CSV found!\n\n"

            # Clean details
            if os.path.exists("output/content_details.csv"):
                clean_details_csv()
                msg += "✅ Details cleaned!"
            else:
                msg += "⚠️ No details CSV found!"

            await query.edit_message_text(msg)

        except Exception as e:
            await query.edit_message_text(f"❌ Error cleaning data:\n`{str(e)}`")

    async def handle_status(self, query, context):
        """Show scraping status"""
        if self.scraping_status["is_running"]:
            status_text = f"""
📊 *Scraping Status*

Type: `{self.scraping_status['type']}`
Status: 🔄 Running
Progress: {self.scraping_status['progress']}/{self.scraping_status['total']}

Use /stop to cancel
            """
        else:
            status_text = "✅ No scraping in progress"

        await query.edit_message_text(status_text, parse_mode='Markdown')

    async def handle_settings(self, query, context):
        """Show settings menu"""
        settings_text = f"""
⚙️ *Current Settings*

🌍 Language: `{self.config['language_code']}`
🔒 Proxy: `{'Enabled' if self.config['proxy_enabled'] else 'Disabled'}`
📦 Category Range: `{self.config['category_start']} - {self.config['category_end']}`

*Change Settings:*
/setlang <code> - Set language (it-IT or en_US)
/setproxy <url> - Set proxy URL
/setrange <start> <end> - Set category range
/toggleproxy - Enable/disable proxy
        """

        await query.edit_message_text(settings_text, parse_mode='Markdown')

    async def handle_download_menu(self, query, context):
        """Show download menu"""
        keyboard = [
            [InlineKeyboardButton("📁 Categories (Raw)", callback_data="download_categories")],
            [InlineKeyboardButton("📁 Categories (Cleaned)", callback_data="download_categories_clean")],
            [InlineKeyboardButton("📄 Details (Raw)", callback_data="download_details")],
            [InlineKeyboardButton("📄 Details (Cleaned)", callback_data="download_details_clean")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text("📥 Choose file to download:", reply_markup=reply_markup)

    async def handle_download_file(self, query, context, data):
        """Handle file download"""
        file_map = {
            "download_categories": "output/all_categories.csv",
            "download_categories_clean": "output/all_categories_cleaned.csv",
            "download_details": "output/content_details.csv",
            "download_details_clean": "output/content_details_cleaned.csv"
        }

        file_path = file_map.get(data)

        if not file_path or not os.path.exists(file_path):
            await query.edit_message_text("❌ File not found!")
            return

        await query.edit_message_text("📤 Uploading file...")

        try:
            await context.bot.send_document(
                chat_id=query.message.chat_id,
                document=open(file_path, 'rb'),
                filename=os.path.basename(file_path)
            )
            await query.edit_message_text("✅ File sent!")
        except Exception as e:
            await query.edit_message_text(f"❌ Error sending file:\n`{str(e)}`")

    async def handle_stop(self, query, context):
        """Stop current scraping"""
        if not self.scraping_status["is_running"]:
            await query.edit_message_text("⚠️ No scraping in progress")
            return

        # Note: Thread stopping is not safe, better to let it finish
        await query.edit_message_text(
            "⚠️ Scraping cannot be stopped safely.\n"
            "Please wait for it to complete."
        )

    async def setlang(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Set language code"""
        if len(context.args) != 1:
            await update.message.reply_text("Usage: /setlang <code>\nExample: /setlang it-IT or /setlang en_US")
            return

        lang = context.args[0]
        self.config['language_code'] = lang
        self.save_config()

        await update.message.reply_text(f"✅ Language set to: `{lang}`", parse_mode='Markdown')

    async def setproxy(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Set proxy URL"""
        if len(context.args) != 1:
            await update.message.reply_text("Usage: /setproxy <url>")
            return

        proxy_url = context.args[0]
        self.config['proxy_url'] = proxy_url
        self.save_config()

        await update.message.reply_text(f"✅ Proxy updated!", parse_mode='Markdown')

    async def setrange(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Set category range"""
        if len(context.args) != 2:
            await update.message.reply_text("Usage: /setrange <start> <end>\nExample: /setrange 1 1000")
            return

        try:
            start = int(context.args[0])
            end = int(context.args[1])

            self.config['category_start'] = start
            self.config['category_end'] = end
            self.save_config()

            await update.message.reply_text(f"✅ Category range set to: `{start} - {end}`", parse_mode='Markdown')
        except ValueError:
            await update.message.reply_text("❌ Invalid numbers!")

    async def toggleproxy(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Toggle proxy on/off"""
        self.config['proxy_enabled'] = not self.config['proxy_enabled']
        self.save_config()

        status = "Enabled" if self.config['proxy_enabled'] else "Disabled"
        await update.message.reply_text(f"✅ Proxy: `{status}`", parse_mode='Markdown')

    async def send_message(self, bot, chat_id, text):
        """Send message helper"""
        await bot.send_message(chat_id=chat_id, text=text, parse_mode='Markdown')

    async def send_file(self, bot, chat_id, file_path):
        """Send file helper"""
        if os.path.exists(file_path):
            await bot.send_document(
                chat_id=chat_id,
                document=open(file_path, 'rb'),
                filename=os.path.basename(file_path)
            )


def main():
    """Main bot entry point"""
    bot = ScraperBot()

    # Check if token is configured
    if not bot.config.get('telegram_token'):
        print("=" * 60)
        print("❌ TELEGRAM TOKEN NOT CONFIGURED!")
        print("=" * 60)
        print("\n1. Get token from @BotFather on Telegram")
        print("2. Create a .env file based on .env.example")
        print("3. Add your token: TELEGRAM_BOT_TOKEN=your_token_here")
        print("\n4. Run this script again\n")
        print("=" * 60)
        return

    # Create application
    app = Application.builder().token(bot.config['telegram_token']).build()

    # Add handlers
    app.add_handler(CommandHandler("start", bot.start))
    app.add_handler(CommandHandler("setlang", bot.setlang))
    app.add_handler(CommandHandler("setproxy", bot.setproxy))
    app.add_handler(CommandHandler("setrange", bot.setrange))
    app.add_handler(CommandHandler("toggleproxy", bot.toggleproxy))
    app.add_handler(CallbackQueryHandler(bot.button_handler))

    print("=" * 60)
    print("🤖 Como TV Scraper Bot Started!")
    print("=" * 60)
    print(f"Language: {bot.config['language_code']}")
    print(f"Proxy: {'Enabled' if bot.config['proxy_enabled'] else 'Disabled'}")
    print("=" * 60)
    print("\nBot is running... Press Ctrl+C to stop\n")

    # Start bot
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
