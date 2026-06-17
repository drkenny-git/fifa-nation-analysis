import os

import pandas as pd

import analysis
import report
from scraper import scrape_player

# --- Configuration (edit here to change the analysis) ---
CSV_PATH    = "data/male_players.csv"
SCRAPED_PATH = "data/nations_updated.csv"

MAIN_NATION         = "Ecuador"
COMPARISON_NATIONS  = ["Germany", "Côte d'Ivoire", "Curaçao"]
SCRAPE_UPDATED_STATS = True
MAX_PLAYERS_PER_POSITION = 4

COLS_TO_DROP = [
    "Unnamed: 0", "Rank", "url", "play style",
    "GK Diving", "GK Handling", "GK Kicking", "GK Positioning", "GK Reflexes",
]


# --- Pipeline steps ---

def _load_and_filter(csv_path, all_nations, max_per_position):
    df = pd.read_csv(csv_path, index_col=0)
    print(f"Total players in dataset: {len(df)}")

    df = df[(df["Nation"].isin(all_nations)) & (df["Position"] != "GK")].copy()

    df = (
        df.sort_values("OVR", ascending=False)
        .groupby(["Nation", "Position"])
        .apply(lambda x: x.head(max_per_position), include_groups=False)
        .reset_index(level=["Nation", "Position"])
    )
    print(f"Players selected (top {max_per_position} per position): {len(df)}")
    return df


def _scrape_or_load(df_filtered, scraped_path, scrape_enabled):
    if not scrape_enabled:
        print("Using raw Kaggle dataset (scraping disabled)")
        return df_filtered.copy()

    if os.path.exists(scraped_path):
        print("Scraped file found — loading from cache")
        df = pd.read_csv(scraped_path, index_col=0)
        print(f"Players loaded: {len(df)}")
        return df

    print(f"Starting scraping ({len(df_filtered)} players)...")
    results = []
    for i, (_, row) in enumerate(df_filtered.iterrows()):
        print(f"  [{i+1}/{len(df_filtered)}] {row['Name']} ({row['Nation']})")
        try:
            scraped = scrape_player(row["url"])
            data = row.to_dict()
            if scraped is None:
                print("    404 — keeping original data")
                data["updated"] = False
            else:
                data.update(scraped)
                data["updated"] = True
        except Exception as e:
            print(f"    Error: {e} — keeping original data")
            data = row.to_dict()
            data["updated"] = False
        results.append(data)

    df = pd.DataFrame(results)
    df.to_csv(scraped_path)
    print(f"Saved to {scraped_path} — updated: {df['updated'].sum()}/{len(df)}")
    return df


def _clean(df, all_nations):
    df = df[df["Nation"].isin(all_nations)].copy()
    df = df.drop(columns=[c for c in COLS_TO_DROP if c in df.columns])
    df["Category"] = df["Position"].apply(analysis.get_category)
    df = df[df["Category"].notna()].copy()
    print(f"\nPlayers by category:")
    print(df.groupby(["Nation", "Category"])["Name"].count().unstack())
    return df


# --- Main ---

def main():
    all_nations = [MAIN_NATION] + COMPARISON_NATIONS

    df = _load_and_filter(CSV_PATH, all_nations, MAX_PLAYERS_PER_POSITION)
    df = _scrape_or_load(df, SCRAPED_PATH, SCRAPE_UPDATED_STATS)
    df = _clean(df, all_nations)

    print(f"\n=== Analysis 1: {MAIN_NATION} squad overview ===")
    overview_charts = analysis.run_squad_overview(df, MAIN_NATION, top_n=10)
    for path in overview_charts:
        print(f"  {path}")

    print(f"\n=== Analysis 2: {MAIN_NATION} technical profile ===")
    technical_charts = analysis.run_technical_analysis(df, MAIN_NATION)
    for path in technical_charts:
        print(f"  {path}")

    print(f"\n=== Analysis 3: {MAIN_NATION} vs rivals ===")
    comparison_charts = analysis.run_nation_comparison(df, MAIN_NATION, COMPARISON_NATIONS)
    for path in comparison_charts:
        print(f"  {path}")

    print(f"\n=== Generating Excel report ===")
    path = report.generate_report(df, MAIN_NATION, COMPARISON_NATIONS, {
        "overview":   overview_charts,
        "technical":  technical_charts,
        "comparison": comparison_charts,
    })
    print(f"  {path}")


if __name__ == "__main__":
    main()
