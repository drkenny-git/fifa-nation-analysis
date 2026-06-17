from playwright.sync_api import sync_playwright
import re
import time

# Mapping from HTML stat names to CSV column names (main stats only)
MAIN_STATS = {
    "Pace": "PAC",
    "Shooting": "SHO",
    "Passing": "PAS",
    "Dribbling": "DRI",
    "Defending": "DEF",
    "Physicality": "PHY",
}

def scrape_player(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)

        context = browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800},
        )

        page = context.new_page()
        response = page.goto(url, wait_until="domcontentloaded", timeout=30000)
        time.sleep(3)

        # --- Check for 404 or failed response ---
        if response is None or response.status == 404:
            browser.close()
            return None

        # --- Extract OVR via regex from h4 heading ---
        ovr_text = page.locator("h4").filter(has_text="overall rating").first.text_content()
        ovr_match = re.search(r"is (\d+)", ovr_text)
        ovr = int(ovr_match.group(1)) if ovr_match else None

        # --- Extract Age, Nation, League, Team from info panel ---
        panel = page.locator(".InformationPanel_panelInner__EwMSD")
        values = panel.locator("span.Typography_typography__BbhVA").all_text_contents()
        info = {
            "Age":    int(values[-4]),
            "Nation": values[-3],
            "League": values[-2],
            "Team":   values[-1],
        }

        # --- Extract all stats ---
        stat_labels = page.locator("span.Stat_label__1Hyo7").all_text_contents()
        stat_values = page.locator("span.Stat_value__sh6gl").all_text_contents()

        # Rename first occurrence of each main stat to its CSV key
        # This handles the duplicate "Dribbling" entry in the HTML
        renamed_labels = []
        seen_mains = set()
        for label in stat_labels:
            if label in MAIN_STATS and label not in seen_mains:
                renamed_labels.append(MAIN_STATS[label])
                seen_mains.add(label)
            else:
                renamed_labels.append(label)

        stats = dict(zip(renamed_labels, [int(v) for v in stat_values]))

        # --- Combine all extracted data ---
        result = {
            "OVR": ovr,
            **info,
            **stats,
        }

        browser.close()
        return result