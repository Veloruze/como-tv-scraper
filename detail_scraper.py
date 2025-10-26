import requests
import json
import csv
import time
import os
import threading
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass
from dotenv import load_dotenv
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor, as_completed

# Load environment variables
load_dotenv()


@dataclass
class DetailScraperConfig:
    """Configuration for ComoTV Detail Scraper"""

    # API Configuration
    base_url: str = "https://login-tv.comofootball.com/boapi/v1/content/detail"
    mac_address: str = "1093b627-e5da-4161-a128-6e81acc8a066"

    # Request Configuration
    timeout: int = 60  # Increased for slow proxy
    max_retries: int = 3
    retry_delay: int = 5  # Increased delay between retries

    # Rate Limiting
    delay_between_requests: float = 0.3

    # Threading Configuration
    max_workers: int = int(os.getenv("MAX_WORKERS", "4"))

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


class ComoTVDetailScraper:
    """Scraper for Como TV content details"""

    def __init__(self, config: Optional[DetailScraperConfig] = None):
        """
        Initialize the detail scraper

        Args:
            config: Scraper configuration (uses default if None)
        """
        self.config = config or DetailScraperConfig()
        self.headers = self._build_headers()

    def _build_headers(self) -> Dict[str, str]:
        """Build request headers"""
        return {
            "accept": "application/json, text/plain, */*",
            "accept-language": "en-US,en;q=0.9",
            "content-type": "application/json",
            "priority": "u=1, i",
            "sec-ch-ua": '"Google Chrome";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-site",
            "x-apiid": "wuAM4GpP",
            "x-apikey": "0a9a406b09714ddc34af30c5e66841e920e8a06b",
            "x-areacode": "3175395",
            "x-devicemodel": "Chrome 141.0.0.0",
            "x-devicetype": "pc",
            "x-languagecode": os.getenv("LANGUAGE_CODE", "it-IT"),
            "x-mac": self.config.mac_address,
            "x-profileid": "9ea7675faef04a0b94404413c9753647",
            "x-requesttoken": "k35nJE7ZIymPUFCQwTIU24OOLiPojDeV",
            "x-sign": "8F03AB439207526029949C8377C65F34",
            "x-tenantcode": "100090902883",
            "x-timestamp": str(int(datetime.now().timestamp() * 1000)),
            "x-timezone": "GMT+7",
            "x-token": "MTAwMDkwOTWJatfAyODgzIzc2MDk0I3BsY0RXSHd4alhaREU3djhOY3o3VGlPZUVMbzIjMjAyNS0xMC0yMyAxNTowNDowNA==",
            "x-version": "1.2.6"
        }

    def _build_payload(self, content_id: str) -> Dict:
        """Build request payload"""
        return {
            "contentId": content_id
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
                # Update timestamp for each request
                self.headers["x-timestamp"] = str(int(datetime.now().timestamp() * 1000))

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

    def get_content_detail(self, content_id: str) -> Optional[Dict]:
        """
        Get detailed information for a specific content

        Args:
            content_id: The content ID to get details for

        Returns:
            Dictionary containing the content details or None if failed
        """
        payload = self._build_payload(content_id)
        return self._make_request(payload)

    def get_related_content(self, content_id: str) -> Dict:
        """
        Get related content names for a specific content

        Args:
            content_id: The content ID

        Returns:
            Dictionary with RelatedCount and Related1-10 names
        """
        related_url = "https://login-tv.comofootball.com/boapi/v1/recommend/related"

        payload = {
            "mac": self.config.mac_address,
            "contentId": content_id,
            "isCache": True
        }

        proxies = self.config.get_proxies()

        # Initialize related data
        related_data = {"RelatedCount": 0}
        for i in range(1, 11):
            related_data[f"Related{i}"] = ""

        # Retry mechanism (max 3 attempts)
        for attempt in range(self.config.max_retries):
            try:
                self.headers["x-timestamp"] = str(int(datetime.now().timestamp() * 1000))

                response = requests.post(
                    related_url,
                    headers=self.headers,
                    json=payload,
                    timeout=self.config.timeout,
                    proxies=proxies
                )
                response.raise_for_status()
                result = response.json()

                # Extract related content names
                related_list = result.get("contents", [])[:10]  # Limit to 10
                related_data["RelatedCount"] = len(related_list)

                # Fill Related1 to Related10 with names
                for idx, item in enumerate(related_list, 1):
                    name = item.get("name", "")
                    related_data[f"Related{idx}"] = name

                return related_data

            except requests.exceptions.RequestException as e:
                if attempt < self.config.max_retries - 1:
                    # Retry with delay
                    time.sleep(self.config.retry_delay)
                # Continue to next attempt or fall through to return empty

        # All retries failed, return empty related data
        return related_data

    def extract_detail_data(self, response: Dict, content_id: str = "") -> Optional[Dict]:
        """
        Extract relevant data from detail response

        Args:
            response: API response containing content details
            content_id: Original content ID (for related content fetch)

        Returns:
            Dictionary with extracted detail data
        """
        if not response or not response.get("contentInfo"):
            return None

        detail = response["contentInfo"]

        # Extract categories
        categories = detail.get("categories", [])
        category_names = ", ".join([cat.get("name", "") for cat in categories])

        # Extract contentGradeDto name
        content_grade_dto = detail.get("contentGradeDto", {})
        content_grade_name = content_grade_dto.get("name", "")

        # Get related content
        related_data = {}
        if content_id:
            related_data = self.get_related_content(content_id)

        # Extract only required fields
        extracted = {
            "contentId": detail.get("contentId", ""),
            "name": detail.get("name", ""),
            "type": detail.get("type", ""),
            "templateModel": detail.get("templateModel", ""),
            "area": detail.get("area", ""),
            "contentGrade": content_grade_name,
            "description": detail.get("description", ""),
            "duration": detail.get("duration", 0),
            "categoryName": category_names,
            "watermarkId": detail.get("watermarkId", ""),
            "RelatedCount": related_data.get("RelatedCount", 0),
            "Related1": related_data.get("Related1", ""),
            "Related2": related_data.get("Related2", ""),
            "Related3": related_data.get("Related3", ""),
            "Related4": related_data.get("Related4", ""),
            "Related5": related_data.get("Related5", ""),
            "Related6": related_data.get("Related6", ""),
            "Related7": related_data.get("Related7", ""),
            "Related8": related_data.get("Related8", ""),
            "Related9": related_data.get("Related9", ""),
            "Related10": related_data.get("Related10", "")
        }

        return extracted

    def scrape_multiple_details(
        self,
        content_ids: List[str],
        output_file: str = "output/content_details.csv"
    ) -> Dict[str, int]:
        """
        Scrape details for multiple content IDs

        Args:
            content_ids: List of content IDs to scrape
            output_file: Output CSV file path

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
            "total": len(content_ids),
            "successful": 0,
            "failed": 0
        }

        print("\n" + "=" * 70)
        print(f"  🎬 DETAIL SCRAPING STARTED (THREADING ENABLED)")
        print("=" * 70)
        print(f"  📦 Total Items : {len(content_ids)}")
        print(f"  🧵 Workers     : {self.config.max_workers}")
        print(f"  🌐 Proxy      : {'Enabled ✓' if self.config.proxy_enabled else 'Disabled ✗'}")
        print(f"  🌍 Language   : {os.getenv('LANGUAGE_CODE', 'it-IT')}")
        print(f"  📁 Output     : {output_file}")
        print("=" * 70 + "\n")

        # Thread-safe lock for summary updates
        lock = threading.Lock()

        # Helper function to process single content
        def process_content(content_id: str) -> Optional[Dict]:
            try:
                result = self.get_content_detail(content_id)

                if result:
                    extracted = self.extract_detail_data(result, content_id)

                    if extracted:
                        with lock:
                            summary["successful"] += 1
                        return extracted
                    else:
                        with lock:
                            summary["failed"] += 1
                else:
                    with lock:
                        summary["failed"] += 1

            except Exception as e:
                with lock:
                    summary["failed"] += 1

            return None

        # Progress bar with custom format (thread-safe)
        pbar = tqdm(
            total=len(content_ids),
            desc="🔍 Scraping",
            unit="item",
            bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]',
            colour='green',
            ncols=100
        )

        # Use ThreadPoolExecutor for parallel scraping
        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            # Submit all tasks
            future_to_id = {executor.submit(process_content, cid): cid for cid in content_ids}

            # Process completed tasks
            for future in as_completed(future_to_id):
                content_id = future_to_id[future]

                try:
                    result = future.result()

                    if result:
                        with lock:
                            all_data.append(result)
                        pbar.set_postfix_str(f"✓ {result.get('name', 'Unknown')[:40]}")
                    else:
                        pbar.set_postfix_str(f"✗ Failed")

                except Exception as e:
                    pbar.set_postfix_str(f"✗ Error: {str(e)[:30]}")

                # Update progress bar
                with lock:
                    pbar.set_description(f"🔍 Scraping [{summary['successful']}✓ {summary['failed']}✗]")
                pbar.update(1)

                # Delay between requests (rate limiting)
                if self.config.delay_between_requests > 0:
                    time.sleep(self.config.delay_between_requests / self.config.max_workers)

        pbar.close()

        # Save results
        self._print_summary(all_data, output_file, summary)

        if all_data:
            self.save_to_csv(all_data, output_file)

        return summary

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
                fieldnames = list(data[0].keys()) if data else []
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

    def _print_summary(self, all_data: List[Dict], output_file: str, summary: Dict[str, int]):
        """Print scraping summary"""
        print("=" * 50)

        if all_data:
            print("DETAIL SCRAPING COMPLETE!")
        else:
            print("NO DETAILS FOUND")

        print("=" * 50)
        print(f"Total content IDs: {summary['total']}")
        print(f"Successful: {summary['successful']}")
        print(f"Failed: {summary['failed']}")

        if all_data:
            print(f"Output file: {output_file}")

        print("=" * 50)


def load_content_ids_from_csv(csv_file: str) -> List[str]:
    """
    Load content IDs from existing category CSV

    Args:
        csv_file: Path to CSV file with contentId column

    Returns:
        List of content IDs
    """
    content_ids = []

    try:
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if 'contentId' in row:
                    content_ids.append(row['contentId'])

        print(f"Loaded {len(content_ids)} content IDs from {csv_file}")

    except Exception as e:
        print(f"Error loading CSV: {e}")

    return content_ids


def main():
    """Example usage"""

    # Configuration loaded from .env
    config = DetailScraperConfig()

    scraper = ComoTVDetailScraper(config)

    # Load content IDs from cleaned category CSV
    content_ids = load_content_ids_from_csv("output/all_categories_cleaned.csv")

    if content_ids:
        # Scrape all content details
        scraper.scrape_multiple_details(
            content_ids=content_ids,
            output_file="output/content_details.csv"
        )
    else:
        print("No content IDs found to scrape!")
        print("Please run como_tv_scraper.py first to generate all_categories.csv")


if __name__ == "__main__":
    main()
