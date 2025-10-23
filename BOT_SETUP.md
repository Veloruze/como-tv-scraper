# Telegram Bot Setup Guide

## 🤖 Fitur Bot

Bot ini bisa control scraper Como TV langsung dari Telegram dengan fitur:

- ✅ Scrape categories (1-1000)
- ✅ Scrape content details dengan related content
- ✅ Clean duplicate data
- ✅ Download CSV files
- ✅ Set language code (it-IT / en_US)
- ✅ Toggle proxy on/off
- ✅ Real-time progress updates

## 📦 Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Create Telegram Bot

1. Open Telegram dan cari **@BotFather**
2. Send `/newbot`
3. Ikuti instruksi untuk set nama bot
4. Copy **Bot Token** yang diberikan

### 3. Configure Bot

Create a `.env` file based on `.env.example`:

```bash
cp .env.example .env
```

Edit `.env` file:

```env
# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here

# Proxy Configuration
PROXY_URL=http://username-country-it:password@rp.scrapegw.com:6060
PROXY_ENABLED=true

# Scraper Configuration
LANGUAGE_CODE=it-IT
CATEGORY_START=1
CATEGORY_END=1000

# Como TV API Configuration (optional)
COMO_TV_MAC_ADDRESS=1093b627-e5da-4161-a128-6e81acc8a066
```

**Important**:
- Replace `your_telegram_bot_token_here` with your actual bot token from @BotFather
- Update `PROXY_URL` if you have a proxy
- `.env` file is gitignored for security

## 🚀 Running the Bot

```bash
python telegram_bot.py
```

Output:
```
============================================================
🤖 Como TV Scraper Bot Started!
============================================================
Language: it-IT
Proxy: Enabled
============================================================

Bot is running... Press Ctrl+C to stop
```

## 📱 Using the Bot

### Start Bot
1. Open Telegram
2. Search for your bot name
3. Send `/start`

### Main Menu
Bot akan tampilkan menu dengan buttons:
- **📁 Scrape Categories** - Scrape category 1-1000
- **📄 Scrape Details** - Scrape detail dari categories
- **🧹 Clean Data** - Remove duplicates
- **📊 Status** - Check progress
- **⚙️ Settings** - Show current config
- **📥 Download** - Download CSV files

### Commands

#### Configuration
```
/setlang it-IT          # Set language to Italian
/setlang en_US          # Set language to English
/setproxy http://...    # Set proxy URL
/setrange 1 500         # Set category range
/toggleproxy            # Enable/disable proxy
```

#### Operations
```
/start                  # Show main menu
```

### Download Files

1. Tekan button **📥 Download**
2. Pilih file:
   - Categories (Raw)
   - Categories (Cleaned)
   - Details (Raw)
   - Details (Cleaned)
3. Bot akan send file ke chat

## 📊 Workflow

### 1. Scrape Categories
```
Button: 📁 Scrape Categories
↓
Bot scrapes categories 1-1000
↓
Auto-send: all_categories.csv
```

### 2. Clean Data
```
Button: 🧹 Clean Data
↓
Remove duplicates
↓
Creates: all_categories_cleaned.csv
```

### 3. Scrape Details
```
Button: 📄 Scrape Details
↓
Load from: all_categories_cleaned.csv
↓
Scrape details + related content
↓
Auto-send: content_details.csv
```

### 4. Download Results
```
Button: 📥 Download
↓
Choose file
↓
Bot sends CSV to Telegram
```

## ⚙️ Configuration Options

### Language Code
Supported:
- `it-IT` - Italian (Italy)
- `en_US` - English (US)

Affects API response language.

### Proxy
Format: `http://username:password@host:port`

Example:
```
http://user123:pass456@proxy.com:8080
```

### Category Range
- Default: 1 - 1000
- Can be customized via `/setrange`

## 🔧 Troubleshooting

### Bot Not Responding
1. Check if bot is running
2. Verify token in `.env` file
3. Check internet connection
4. Make sure `.env` file exists and is properly formatted

### Scraping Stuck
- Scraping runs in background thread
- Cannot be stopped safely
- Wait for completion or restart bot

### File Not Found
- Make sure to run scrapers first
- Check `output/` folder exists

### Proxy Errors
- Verify proxy URL format
- Test proxy connection
- Try disabling proxy with `/toggleproxy`

## 📝 Notes

- Bot loads config from `.env` file
- Runtime config changes are saved back to `.env`
- All CSV files saved to `output/` folder
- Bot can send files up to 50MB (Telegram limit)
- Progress updates sent automatically during scraping

## 🆘 Support

If you encounter issues:
1. Check bot logs in terminal
2. Verify all dependencies installed (`pip install -r requirements.txt`)
3. Ensure `.env` file exists with valid token
4. Ensure `output/` folder exists
5. Check proxy connection

## 🔐 Security

- **NEVER** share your bot token publicly
- **NEVER** commit `.env` file to git (already in `.gitignore`)
- `.env` file contains sensitive credentials
- Keep proxy credentials secure
- Use `.env.example` as template only (no real credentials)
