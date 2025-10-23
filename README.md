# Como TV Scraper

Scraper untuk mengambil data konten dari Como TV berdasarkan kategori dengan dukungan proxy dan retry mechanism.

## Fitur

- ✅ Scrape konten dari category 1-1000
- ✅ Proxy support (HTTP/HTTPS)
- ✅ Automatic retry mechanism (3x)
- ✅ Rate limiting protection
- ✅ Export ke single CSV file
- ✅ Progress tracking
- ✅ Error handling

## Instalasi

```bash
# Clone repository atau download files
cd Como\ TV\ Scraper

# Install dependencies
pip install -r requirements.txt
```

## Konfigurasi

### Tanpa Proxy

```python
from como_tv_scraper import ComoTVScraper, ScraperConfig

config = ScraperConfig()
scraper = ComoTVScraper(config)
```

### Dengan Proxy

```python
config = ScraperConfig(
    proxy_enabled=True,
    proxy_http="http://username:password@host:port",
    proxy_https="http://username:password@host:port"
)
scraper = ComoTVScraper(config)
```

### Custom Configuration

```python
config = ScraperConfig(
    # Retry settings
    max_retries=5,
    retry_delay=3,
    timeout=60,

    # Rate limiting
    delay_between_categories=1.0,
    delay_between_pages=0.5,

    # Proxy
    proxy_enabled=True,
    proxy_http="http://user:pass@proxy:port"
)
```

## Penggunaan

### Basic Usage

Edit `como_tv_scraper.py` di fungsi `main()` lalu jalankan:

```bash
python como_tv_scraper.py
```

### Custom Range

```python
from como_tv_scraper import ComoTVScraper, ScraperConfig

config = ScraperConfig()
scraper = ComoTVScraper(config)

# Scan category 1-100
scraper.scan_all_categories(
    start_id=1,
    end_id=100,
    output_file="output/categories_1_100.csv"
)
```

### Single Category

```python
# Scrape single category
data = scraper.scrape_category_all_pages(
    category_id="223",
    page_size=20
)

# Save to CSV
scraper.save_to_csv(data, "output/category_223.csv")
```

## Output

File CSV akan tersimpan di folder `output/` dengan format:

```csv
categoryId,categoryName,title,contentId
223,Discover Como,DISCOVER COMO | JOURNEY TO SINIGAGLIA,0861ba1a-0726-4072-a9e0-3796787009df
223,Discover Como,DISCOVER COMO | ICONIC SPOTS ON THE LAKE,43949fa2-7640-40d4-8262-451ad763e434
```

## Detail Scraper

Untuk mendapatkan informasi detail dari setiap content:

```bash
python detail_scraper.py
```

Script akan:
1. Load content IDs dari `output/all_categories.csv`
2. Fetch detail untuk setiap content ID
3. Save ke `output/content_details.csv`

### Detail Fields

CSV output akan berisi:
- `contentId`, `name`, `description`
- `duration`, `releaseDate`
- `director`, `actor`
- `type`, `mediaType`, `contentGrade`
- `score`, `star`
- `poster`, `background`
- `episodeTotal`, `episodeUpdated`
- `categoryName`, `categoryId`

## Data Cleaning

Membersihkan data dari duplicate contentId dan rows kosong:

```bash
python clean_data.py
```

Script akan:
1. Remove duplicate berdasarkan `contentId`
2. Remove rows dengan title/contentId kosong
3. Generate file cleaned:
   - `output/all_categories_cleaned.csv`
   - `output/content_details_cleaned.csv`

Cleaning otomatis detect file yang ada dan skip yang tidak ada.

## Struktur Project

```
Como TV Scraper/
├── .gitignore
├── como_tv_scraper.py          # Category list scraper
├── detail_scraper.py           # Content detail scraper
├── clean_data.py               # Data cleaning utility
├── requirements.txt            # Python dependencies
├── README.md                   # Documentation
└── output/                     # Output folder (CSV files)
    ├── all_categories.csv           # Raw category data
    ├── all_categories_cleaned.csv   # Cleaned category data
    ├── content_details.csv          # Raw detail data
    └── content_details_cleaned.csv  # Cleaned detail data
```

## Troubleshooting

### Connection Errors

Jika terjadi error koneksi (DNS, timeout, dll):
- Script akan otomatis retry 3x
- Pastikan koneksi internet stabil
- Coba gunakan proxy jika ada blocking

### Rate Limiting

Jika terlalu banyak request:
- Increase `delay_between_categories` (default: 0.5s)
- Increase `delay_between_pages` (default: 0.2s)

### Proxy Issues

- Pastikan format proxy benar: `http://username:password@host:port`
- Test proxy dengan curl: `curl -x http://user:pass@proxy:port https://google.com`

## Progress Output

```
Starting scan of categories 1 to 1000...
Proxy enabled: True

[1/1000] Scanning category 1...
  Scraping page 0...
  No data found

[223/1000] Scanning category 223...
  Scraping page 0...
  Scraping page 1...
  Found 93 items

==================================================
SCAN COMPLETE!
==================================================
Total categories scanned: 1000
Successful: 45
Failed/Empty: 955
Total items collected: 5420
Output file: output/all_categories.csv
==================================================
```

## Requirements

- Python 3.8+
- requests >= 2.31.0

## License

MIT License
