import csv
import os
from typing import List, Dict, Set


def load_csv(filename: str) -> List[Dict]:
    """
    Load CSV file into list of dictionaries

    Args:
        filename: Path to CSV file

    Returns:
        List of dictionaries
    """
    data = []

    try:
        with open(filename, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            data = list(reader)
        print(f"✓ Loaded {len(data)} rows from {filename}")
    except FileNotFoundError:
        print(f"✗ File not found: {filename}")
    except Exception as e:
        print(f"✗ Error loading CSV: {e}")

    return data


def save_csv(data: List[Dict], filename: str, fieldnames: List[str] = None) -> bool:
    """
    Save data to CSV file

    Args:
        data: List of dictionaries
        filename: Output filename
        fieldnames: List of field names (uses keys from first row if None)

    Returns:
        True if successful
    """
    if not data:
        print("✗ No data to save")
        return False

    try:
        if fieldnames is None:
            fieldnames = list(data[0].keys())

        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)

        print(f"✓ Saved {len(data)} rows to {filename}")
        return True

    except Exception as e:
        print(f"✗ Error saving CSV: {e}")
        return False


def remove_duplicates_by_content_id(data: List[Dict]) -> List[Dict]:
    """
    Remove duplicate rows based on contentId
    Keeps the first occurrence

    Args:
        data: List of dictionaries with 'contentId' field

    Returns:
        Cleaned list without duplicates
    """
    seen_ids: Set[str] = set()
    cleaned_data = []
    duplicate_count = 0

    for row in data:
        content_id = row.get('contentId', '')

        if content_id and content_id not in seen_ids:
            seen_ids.add(content_id)
            cleaned_data.append(row)
        else:
            duplicate_count += 1

    print(f"  Removed {duplicate_count} duplicate contentId(s)")

    return cleaned_data


def remove_duplicates_by_title(data: List[Dict]) -> List[Dict]:
    """
    Remove duplicate rows based on title
    Keeps the first occurrence

    Args:
        data: List of dictionaries with 'title' or 'name' field

    Returns:
        Cleaned list without duplicates
    """
    seen_titles: Set[str] = set()
    cleaned_data = []
    duplicate_count = 0

    for row in data:
        # Try both 'title' and 'name' fields
        title = row.get('title', '') or row.get('name', '')

        if title and title not in seen_titles:
            seen_titles.add(title)
            cleaned_data.append(row)
        else:
            duplicate_count += 1

    print(f"  Removed {duplicate_count} duplicate title(s)")

    return cleaned_data


def remove_duplicates_combined(data: List[Dict]) -> List[Dict]:
    """
    Remove duplicates based on both contentId AND title
    A row is kept only if both contentId and title are unique

    Args:
        data: List of dictionaries

    Returns:
        Cleaned list without duplicates
    """
    seen_combinations: Set[tuple] = set()
    cleaned_data = []
    duplicate_count = 0

    for row in data:
        content_id = row.get('contentId', '')
        title = row.get('title', '') or row.get('name', '')

        # Create a tuple of (contentId, title) for uniqueness check
        combination = (content_id, title)

        if combination not in seen_combinations and (content_id or title):
            seen_combinations.add(combination)
            cleaned_data.append(row)
        else:
            duplicate_count += 1

    print(f"  Removed {duplicate_count} duplicate combination(s)")

    return cleaned_data


def remove_empty_rows(data: List[Dict]) -> List[Dict]:
    """
    Remove rows where contentId or title/name is empty

    Args:
        data: List of dictionaries

    Returns:
        Cleaned list without empty rows
    """
    cleaned_data = []
    empty_count = 0

    for row in data:
        content_id = row.get('contentId', '').strip()
        title = (row.get('title', '') or row.get('name', '')).strip()

        if content_id and title:
            cleaned_data.append(row)
        else:
            empty_count += 1

    print(f"  Removed {empty_count} empty row(s)")

    return cleaned_data


def clean_categories_csv(
    input_file: str = "output/all_categories.csv",
    output_file: str = "output/all_categories_cleaned.csv"
) -> bool:
    """
    Clean categories CSV by removing duplicates and empty rows

    Args:
        input_file: Input CSV file path
        output_file: Output cleaned CSV file path

    Returns:
        True if successful
    """
    print("=" * 50)
    print("CLEANING CATEGORIES DATA")
    print("=" * 50)

    # Load data
    data = load_csv(input_file)
    if not data:
        return False

    original_count = len(data)
    print(f"\nOriginal rows: {original_count}")

    # Clean data
    print("\nCleaning steps:")
    data = remove_empty_rows(data)
    data = remove_duplicates_by_content_id(data)

    cleaned_count = len(data)
    removed_count = original_count - cleaned_count

    # Save cleaned data
    print(f"\nFinal rows: {cleaned_count}")
    print(f"Total removed: {removed_count} ({removed_count/original_count*100:.1f}%)")

    success = save_csv(data, output_file)

    if success:
        print("\n" + "=" * 50)
        print("CLEANING COMPLETE!")
        print("=" * 50)

    return success


def clean_details_csv(
    input_file: str = "output/content_details.csv",
    output_file: str = "output/content_details_cleaned.csv"
) -> bool:
    """
    Clean details CSV by removing duplicates and empty rows

    Args:
        input_file: Input CSV file path
        output_file: Output cleaned CSV file path

    Returns:
        True if successful
    """
    print("=" * 50)
    print("CLEANING DETAILS DATA")
    print("=" * 50)

    # Load data
    data = load_csv(input_file)
    if not data:
        return False

    original_count = len(data)
    print(f"\nOriginal rows: {original_count}")

    # Clean data
    print("\nCleaning steps:")
    data = remove_empty_rows(data)
    data = remove_duplicates_by_content_id(data)

    cleaned_count = len(data)
    removed_count = original_count - cleaned_count

    # Save cleaned data
    print(f"\nFinal rows: {cleaned_count}")
    print(f"Total removed: {removed_count} ({removed_count/original_count*100:.1f}%)")

    success = save_csv(data, output_file)

    if success:
        print("\n" + "=" * 50)
        print("CLEANING COMPLETE!")
        print("=" * 50)

    return success


def main():
    """Clean both categories and details CSV files"""

    # Check if output directory exists
    if not os.path.exists("output"):
        print("✗ Output directory not found!")
        print("  Run como_tv_scraper.py first to generate data.")
        return

    # Clean categories
    if os.path.exists("output/all_categories.csv"):
        clean_categories_csv()
        print()
    else:
        print("⚠ all_categories.csv not found, skipping...\n")

    # Clean details
    if os.path.exists("output/content_details.csv"):
        clean_details_csv()
    else:
        print("⚠ content_details.csv not found, skipping...")


if __name__ == "__main__":
    main()
