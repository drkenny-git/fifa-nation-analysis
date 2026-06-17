import pandas as pd
import os
from scraper import scrape_player
import analysis
import report

# --- Configuration (edit here to change the analysis) ---
CSV_PATH = "data/male_players.csv"
SCRAPED_PATH = "data/nations_updated.csv"

MAIN_NATION = "Ecuador"
COMPARISON_NATIONS = ["Germany", "Côte d'Ivoire", "Curaçao"]

# --- Scraping configuration ---
# Set to True to scrape updated FC26 stats from EA Sports website
# Set to False to use the raw Kaggle dataset as-is
SCRAPE_UPDATED_STATS = True

# Maximum players per position per nation (takes the top N by OVR)
MAX_PLAYERS_PER_POSITION = 4

# --- Load dataset ---
df = pd.read_csv(CSV_PATH, index_col=0)
print(f"Total players in dataset: {len(df)}")

# --- Filter selected nations (excluding goalkeepers) ---
all_nations = [MAIN_NATION] + COMPARISON_NATIONS

df_filtered = df[
    (df['Nation'].isin(all_nations)) &
    (df['Position'] != 'GK')
].copy()

# --- Keep top MAX_PLAYERS_PER_POSITION per nation per position ---
df_filtered = (
    df_filtered
    .sort_values('OVR', ascending=False)
    .groupby(['Nation', 'Position'])
    .apply(lambda x: x.head(MAX_PLAYERS_PER_POSITION), include_groups=False)
    .reset_index(level=['Nation', 'Position'])
)

print(f"Players to analyze (top {MAX_PLAYERS_PER_POSITION} per position per nation): {len(df_filtered)}")
print(df_filtered['Nation'].value_counts())

# --- Load or scrape data ---
if not SCRAPE_UPDATED_STATS:
    # Use raw Kaggle data directly
    print("\nUsing raw Kaggle dataset (no scraping)")
    df_final = df_filtered.copy()

elif os.path.exists(SCRAPED_PATH):
    # Scraping enabled but file already exists — skip scraping
    print("\nScraped file already exists, loading data...")
    df_final = pd.read_csv(SCRAPED_PATH, index_col=0)
    print(f"Players loaded: {len(df_final)}")

else:
    # Scraping enabled and no file found — run scraper
    print("\nStarting scraping...")
    results = []

    for i, (idx, row) in enumerate(df_filtered.iterrows()):
        print(f"[{i+1}/{len(df_filtered)}] {row['Name']} ({row['Nation']})")
        try:
            scraped = scrape_player(row['url'])

            if scraped is None:
                # Page returned 404 — keep original CSV data unchanged
                print(f"  404 — keeping original data")
                data = row.to_dict()
                data['updated'] = False
            else:
                # Start with original row data, then overwrite with scraped values
                data = row.to_dict()
                data.update(scraped)
                data['updated'] = True

        except Exception as e:
            print(f"  Error: {e} — keeping original data")
            data = row.to_dict()
            data['updated'] = False

        results.append(data)

    df_final = pd.DataFrame(results)
    df_final.to_csv(SCRAPED_PATH)
    print(f"\nSaved to {SCRAPED_PATH}")
    print(f"Total players: {len(df_final)}")
    print(f"Updated: {df_final['updated'].sum()} / {len(df_final)}")

# --- Clean final dataframe ---

# Remove any nation not in our selection (e.g. Turkey slipping through)
df_final = df_final[df_final['Nation'].isin(all_nations)].copy()

# Drop columns not needed for analysis
COLS_TO_DROP = [
    'Unnamed: 0', 'Rank', 'url', 'play style',
    'GK Diving', 'GK Handling', 'GK Kicking', 'GK Positioning', 'GK Reflexes'
]
df_final = df_final.drop(columns=[c for c in COLS_TO_DROP if c in df_final.columns])

print(f"\nAfter cleanup:")
print(f"Total players: {len(df_final)}")
print(f"Nations: {df_final['Nation'].value_counts().to_dict()}")
print(f"Columns ({len(df_final.columns)}): {list(df_final.columns)}")


# --- Position category mapping ---
def get_category(position):
    if position in analysis.DEFENSIVE_POSITIONS:
        return 'Defense'
    elif position in analysis.OFFENSIVE_POSITIONS:
        return 'Attack'
    else:
        return None

# Add category column and remove GK / unknown positions
df_final['Category'] = df_final['Position'].apply(get_category)
df_final = df_final[df_final['Category'].notna()].copy()

print(f"\nPlayers by category:")
print(df_final.groupby(['Nation', 'Category'])['Name'].count().unstack())


# --- Analysis 1: Main nation squad overview ---
print(f"\n=== Analysis 1: {MAIN_NATION} squad overview ===")
overview_charts = analysis.run_squad_overview(df_final, MAIN_NATION, top_n=10)
for path in overview_charts:
    print(f"  Chart saved: {path}")

# --- Analysis 2: Technical profile by position and category ---
print(f"\n=== Analysis 2: {MAIN_NATION} technical profile ===")
technical_charts = analysis.run_technical_analysis(df_final, MAIN_NATION)
for path in technical_charts:
    print(f"  Chart saved: {path}")

# --- Analysis 3: Nation comparison ---
print(f"\n=== Analysis 3: {MAIN_NATION} vs rivals ===")
comparison_charts = analysis.run_nation_comparison(df_final, MAIN_NATION, COMPARISON_NATIONS)
for path in comparison_charts:
    print(f"  Chart saved: {path}")

# --- Excel report ---
print(f"\n=== Generating Excel report ===")
charts = {
    "overview":    overview_charts,
    "technical":   technical_charts,
    "comparison":  comparison_charts,
}
report_path = report.generate_report(df_final, MAIN_NATION, COMPARISON_NATIONS, charts)
print(f"  Report saved: {report_path}")

