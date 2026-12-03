import csv
import re
import time
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright

# so pei was tricky for the project. this code was supposed to search the register and input all the fields into a csv 

BASE = "https://www.princeedwardisland.ca"
SEARCH_URL = (
    BASE
    + "/en/feature/search-the-pei-register-of-heritage-places/"
    + "#/service/HeritagePlace/HeritagePlaceSearch"
)

DETAIL_PREFIX = (
    BASE
    + "/en/feature/search-the-pei-register-of-heritage-places/"
    + "#/service/HeritagePlace/HeritagePlaceView;id="
)

OUTPUT = Path("PEI_REGISTER_COMPLETE.csv")
ERRORS = Path("PEI_REGISTER_ERRORS.csv")

PYTHON_DELAY = 0.7

FIELDS = [
    "Name",
    "Address",
    "Community",
    "Structure Type",
    "Recognition",
    "Recognition Date",
    "Construction Dates",
    "Description of Place",
    "Heritage Value",
    "Character-Defining Elements",
    "File Number",
]

def get_record_ids(page):
   
    ids = []
    links = page.locator('a[href*="HeritagePlaceView"]')

    for i in range(links.count()):
        href = links.nth(i).get_attribute("href") or ""
        match = re.search(r"HeritagePlaceView;id=(\d+)", href)

        if match and match.group(1) not in ids:
            ids.append(match.group(1))

    return ids


def find_next_control(page):
    """ew."""
    selectors = "a:visible, button:visible, input:visible"

    for i in range(page.locator(selectors).count()):
        el = page.locator(selectors).nth(i)

        text = (el.inner_text() or "").strip().lower()
        aria = (el.get_attribute("aria-label") or "").lower()
        title = (el.get_attribute("title") or "").lower()
        value = (el.get_attribute("value") or "").lower()

        label = " ".join([text, aria, title, value])

        if any(word in label for word in [
            "next", "›", "»", "→", "suivant"
        ]):
            if "previous" not in label and "prev" not in label:
                return el

    return None


def extract_detail(page, record_id):
    """IS THIS HACKING THE GOVERNMENT -not if its publicly availiable milica ur not that cool-"""
    url = DETAIL_PREFIX + record_id

    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_timeout(2500)

    
    try:
        page.get_by_text("Construction Dates", exact=True).wait_for(
            timeout=8000
        )
    except Exception:
        pass

    body_text = page.locator("body").inner_text()

    result = {
        "PEI Record ID": record_id,
        "PEI Listing URL": url,
        "Full Listing Text": body_text,
        "Scrape Status": "OK",
    }

    for table in page.locator("table").all():
        for row in table.locator("tr").all():
            cells = row.locator("th, td").all()

            if len(cells) >= 2:
                label = cells[0].inner_text().strip().rstrip(":")
                value = " ".join(
                    cell.inner_text().strip() for cell in cells[1:]
                ).strip()

                if label and value:
                    result[label] = value

  #i learned python bc it was the easiest originally and im kinda in an unhealthy relationship with her, all the things we've done together honestly
    for field in FIELDS:
        result.setdefault(field, "")

    return result


def save_rows(rows):
    columns = [
        "PEI Record ID",
        "PEI Listing URL",
        *FIELDS,
        "Full Listing Text",
        "Scrape Status",
    ]

    with OUTPUT.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

def main():
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(
            "http://127.0.0.1:9222"
        )

        context = browser.contexts[0]

    
        search_page = None

        for tab in context.pages:
            if "HeritagePlaceSearch" in tab.url:
                search_page = tab
                break

        if search_page is None:
            search_page = context.new_page()
            search_page.goto(
                SEARCH_URL,
                wait_until="domcontentloaded"
            )
            search_page.wait_for_timeout(5000)

        print("\nPEI REGISTER SCRAPER")
        print("Search page:", search_page.url)

        all_ids = []
        visited_pages = set()

        while True:
            search_page.wait_for_timeout(1500)

            current_ids = get_record_ids(search_page)
            new_ids = [x for x in current_ids if x not in all_ids]

            all_ids.extend(new_ids)

            print(
                f"Search page: {len(visited_pages) + 1} | "
                f"New IDs: {len(new_ids)} | "
                f"Total collected: {len(all_ids)}"
            )

            page_signature = tuple(current_ids)

            if not current_ids:
                print("WARNING: No listing links found on this page.")
                break

            if page_signature in visited_pages:
                print("Repeated results page detected; stopping.")
                break

            visited_pages.add(page_signature)

            next_control = find_next_control(search_page)

            if next_control is None:
                print("No recognizable Next control found.")
                break

            try:
                next_control.click(timeout=3000)
                search_page.wait_for_timeout(2000)

                new_page_ids = get_record_ids(search_page)

                if tuple(new_page_ids) == page_signature:
                    print("Next control did not change the results.")
                    break

            except Exception as e:
                print("Could not advance pagination:", e)
                break

        print("\nTOTAL UNIQUE LISTING IDS:", len(all_ids))

        if len(all_ids) == 0:
            print("STOPPED: No IDs were collected.")
            return

        detail_page = context.new_page()
        rows = []
        errors = []

        for number, record_id in enumerate(all_ids, start=1):
            print(
                f"[{number}/{len(all_ids)}] "
                f"Scraping record {record_id}..."
            )

            try:
                record = extract_detail(detail_page, record_id)
                rows.append(record)

                print(
                    "   ",
                    record.get("Name", ""),
                    "|",
                    record.get("Community", ""),
                )

            except Exception as e:
                print("    ERROR:", str(e))

                errors.append({
                    "PEI Record ID": record_id,
                    "Error": str(e),
                })

            # Save after every record, so progress is not lost.
            save_rows(rows)

            if errors:
                with ERRORS.open(
                    "w", newline="", encoding="utf-8-sig"
                ) as f:
                    writer = csv.DictWriter(
                        f,
                        fieldnames=["PEI Record ID", "Error"]
                    )
                    writer.writeheader()
                    writer.writerows(errors)

            time.sleep(PYTHON_DELAY)

        print("\n--------------------------------")
        print("SCRAPING FINISHED")
        print("Records collected:", len(all_ids))
        print("Records successfully scraped:", len(rows))
        print("Errors:", len(errors))
        print("Output:", OUTPUT.resolve())

        if len(all_ids) < 661:
            print(
                "\nIMPORTANT: Fewer than 661 IDs were collected. "
                "The search pagination may need adjustment. "
                "The CSV contains only the records actually found."
            )

        # i cried a lot trying to figure out how to get data from this website it kept triggering capatcha and i couldnt do it fast enough
        detail_page.close()


if __name__ == "__main__":
    main()

# the pei gov probably thought some robot was getting in but it was just me failing at coding
