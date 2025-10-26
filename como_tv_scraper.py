import requests
import json
import csv
import time
import os
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


@dataclass
class ScraperConfig:
    """Configuration for ComoTV Scraper"""

    # API Configuration
    base_url: str = "https://login-tv.comofootball.com/boapi/v1/content/list"
    mac_address: str = os.getenv("COMO_TV_MAC_ADDRESS", "1093b627-e5da-4161-a128-6e81acc8a066")

    # Request Configuration
    timeout: int = 60  # Increased for slow proxy
    max_retries: int = 3
    retry_delay: int = 5  # Increased delay between retries

    # Rate Limiting
    delay_between_categories: float = 0.5
    delay_between_pages: float = 0.2

    # Proxy Configuration
    proxy_enabled: bool = os.getenv("PROXY_ENABLED", "true").lower() == "true"
    proxy_http: Optional[str] = os.getenv("PROXY_URL")
    proxy_https: Optional[str] = os.getenv("PROXY_URL")

    def get_proxies(self) -> Optional[Dict[str, str]]:
        """Get proxy configuration dictionary"""
        if not self.proxy_enabled:
            return None

        proxies = {}
        if self.proxy_http:
            proxies['http'] = self.proxy_http
        if self.proxy_https:
            proxies['https'] = self.proxy_https

        return proxies if proxies else None


class ComoTVScraper:
    """Scraper for Como TV content categories"""

    def __init__(self, config: Optional[ScraperConfig] = None):
        """
        Initialize the scraper

        Args:
            config: Scraper configuration (uses default if None)
        """
        self.config = config or ScraperConfig()
        self.headers = self._build_headers()

    def _build_headers(self) -> Dict[str, str]:
        """Build request headers"""
        return {
            "accept": "application/json, text/plain, */*",
            "accept-language": "en-US,en;q=0.5",
            "content-type": "application/json",
            "priority": "u=1, i",
            "sec-ch-ua": '"Brave";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-site",
            "sec-gpc": "1",
            "x-apiid": "wuAM4GpP",
            "x-apikey": "0a9a406b09714ddc34af30c5e66841e920e8a06b",
            "x-areacode": "1643084",
            "x-devicemodel": "Chrome 141.0.0.0",
            "x-devicetype": "pc",
            "x-languagecode": os.getenv("LANGUAGE_CODE", "it-IT"),
            "x-mac": self.config.mac_address,
            "x-profileid": "9ea7675faef04a0b94404413c9753647",
            "x-requesttoken": "vKiDQfgUcs3Ez7IrGShLv2JAFgTgM6Oz",
            "x-sign": "F0241430C23A8F6833EF8DEA6F506484",
            "x-tenantcode": "100090902883",
            "x-timestamp": str(int(datetime.now().timestamp() * 1000)),
            "x-timezone": "GMT+7",
            "x-token": "MTAwMDkwOTprxmpAyODgzIzc2MDk0I3BsY0RXSHd4alhaREU3djhOY3o3VGlPZUVMbzIjMjAyNS0xMC0xNCAxNjozMDozMA==",
            "x-version": "1.2.6",
            "Referer": "https://tv.comofootball.com/"
        }

    def _build_payload(self, category_id: str, page: int, page_size: int, media_type: str) -> Dict:
        """Build request payload"""
        return {
            "categoryId": category_id,
            "mac": self.config.mac_address,
            "page": page,
            "pageSize": page_size,
            "mediaType": media_type,
            "isCache": True
        }

    def _make_request(self, payload: Dict) -> Optional[Dict]:
        """
        Make HTTP request with retry mechanism

        Args:
            payload: Request payload

        Returns:
            Response JSON or None if failed
        """
        proxies = self.config.get_proxies()

        for attempt in range(self.config.max_retries):
            try:
                response = requests.post(
                    self.config.base_url,
                    headers=self.headers,
                    json=payload,
                    timeout=self.config.timeout,
                    proxies=proxies
                )
                response.raise_for_status()
                return response.json()

            except requests.exceptions.RequestException as e:
                if attempt < self.config.max_retries - 1:
                    print(f"  Retry {attempt + 1}/{self.config.max_retries} after {type(e).__name__}")
                    time.sleep(self.config.retry_delay)
                else:
                    print(f"  Failed after {self.config.max_retries} attempts: {type(e).__name__}")
                    return None

    def scrape_category(
        self,
        category_id: str,
        page: int = 0,
        page_size: int = 20,
        media_type: str = "vod"
    ) -> Optional[Dict]:
        """
        Scrape content from a specific category

        Args:
            category_id: The category ID to scrape
            page: Page number (default: 0)
            page_size: Number of items per page (default: 20)
            media_type: Type of media (default: "vod")

        Returns:
            Dictionary containing the API response or None if failed
        """
        payload = self._build_payload(category_id, page, page_size, media_type)
        return self._make_request(payload)

    def extract_content_data(self, response: Dict) -> List[Dict]:
        """
        Extract categoryId, categoryName, title and contentId from API response

        Args:
            response: API response containing contents

        Returns:
            List of dictionaries with extracted data
        """
        if not response or not response.get("contents"):
            return []

        category_id = response.get("categoryId", "")
        category_name = response.get("categoryName", "")

        extracted_data = []
        for content in response["contents"]:
            extracted_data.append({
                "categoryId": category_id,
                "categoryName": category_name,
                "title": content.get("name", ""),
                "contentId": content.get("contentId", "")
            })

        return extracted_data

    def scrape_category_all_pages(
        self,
        category_id: str,
        page_size: int = 20,
        max_pages: Optional[int] = None
    ) -> List[Dict]:
        """
        Scrape all pages from a single category

        Args:
            category_id: Category ID to scrape
            page_size: Items per page
            max_pages: Maximum pages to scrape (None for all)

        Returns:
            List of all extracted content data
        """
        all_data = []
        page = 0

        while True:
            if max_pages and page >= max_pages:
                break

            print(f"  Scraping page {page}...")
            result = self.scrape_category(category_id, page, page_size)

            if not result:
                break

            extracted = self.extract_content_data(result)
            if not extracted:
                break

            all_data.extend(extracted)
            page += 1

            # Delay between pages
            if self.config.delay_between_pages > 0:
                time.sleep(self.config.delay_between_pages)

        return all_data

    def save_to_csv(self, data: List[Dict], filename: str) -> bool:
        """
        Save data to CSV file

        Args:
            data: List of dictionaries to save
            filename: Output CSV filename

        Returns:
            True if successful, False otherwise
        """
        if not data:
            print("  No data to save")
            return False

        try:
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                fieldnames = ['categoryId', 'categoryName', 'title', 'contentId']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(data)
                print(f"  CSV saved to {filename}")
                return True

        except Exception as e:
            print(f"  Error saving to CSV: {e}")
            return False

    def save_to_json(self, data: Dict | List, filename: str) -> bool:
        """
        Save data to JSON file

        Args:
            data: Data to save
            filename: Output filename

        Returns:
            True if successful, False otherwise
        """
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"Data saved to {filename}")
            return True

        except Exception as e:
            print(f"Error saving to file: {e}")
            return False

    def scan_all_categories(
        self,
        start_id: int = 1,
        end_id: int = 1000,
        output_file: str = "output/all_categories.csv",
        page_size: int = 20
    ) -> Dict[str, int]:
        """
        Scan multiple category IDs and combine all into one CSV file

        Args:
            start_id: Starting category ID
            end_id: Ending category ID (inclusive)
            output_file: Output CSV file path
            page_size: Items per page

        Returns:
            Summary dictionary with statistics
        """
        # Ensure output directory exists
        output_dir = os.path.dirname(output_file)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
            print(f"Created directory: {output_dir}\n")

        all_data = []
        summary = {
            "total_categories": 0,
            "successful": 0,
            "failed": 0,
            "total_items": 0
        }

        print(f"Starting scan of categories {start_id} to {end_id}...")
        print(f"Proxy enabled: {self.config.proxy_enabled}\n")

        for cat_id in range(start_id, end_id + 1):
            print(f"[{cat_id}/{end_id}] Scanning category {cat_id}...")

            try:
                category_data = self.scrape_category_all_pages(cat_id, page_size)
                summary["total_categories"] += 1

                if category_data:
                    all_data.extend(category_data)
                    summary["successful"] += 1
                    summary["total_items"] += len(category_data)
                    print(f"  Found {len(category_data)} items")
                else:
                    summary["failed"] += 1
                    print(f"  No data found")

            except Exception as e:
                print(f"  Error processing category {cat_id}: {e}")
                summary["failed"] += 1

            # Delay between categories
            if cat_id < end_id and self.config.delay_between_categories > 0:
                time.sleep(self.config.delay_between_categories)

            print()  # Empty line for readability

        # Save results
        self._print_summary(all_data, output_file, summary)

        if all_data:
            self.save_to_csv(all_data, output_file)

        return summary

    def _print_summary(self, all_data: List[Dict], output_file: str, summary: Dict[str, int]):
        """Print scan summary"""
        print("=" * 50)

        if all_data:
            print("SCAN COMPLETE!")
        else:
            print("NO DATA FOUND")

        print("=" * 50)
        print(f"Total categories scanned: {summary['total_categories']}")
        print(f"Successful: {summary['successful']}")
        print(f"Failed/Empty: {summary['failed']}")
        print(f"Total items collected: {summary['total_items']}")

        if all_data:
            print(f"Output file: {output_file}")

        print("=" * 50)


def main():
    """Example usage"""

    # Configuration loaded from .env
    config = ScraperConfig()

    scraper = ComoTVScraper(config)

    # Get category range from .env
    start_id = int(os.getenv("CATEGORY_START", "1"))
    end_id = int(os.getenv("CATEGORY_END", "1000"))

    # Scan all categories
    scraper.scan_all_categories(
        start_id=start_id,
        end_id=end_id,
        output_file="output/all_categories.csv"
    )


if __name__ == "__main__":
    main()
