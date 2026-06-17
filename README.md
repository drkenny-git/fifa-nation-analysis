# FIFA Nation Comparison Analysis

Configurable analysis that compares a **main nation** against **one or more rival
nations** using EA Sports FC 26 player data. The project scrapes the latest ratings
from the EA Sports website and generates a professional Excel report with charts
and summaries.

The analysis is **not tied to any specific tournament or group** — pick any main
nation and any set of comparison nations available in the dataset.

## What this project does

- Filters players for the selected nations from the EA FC dataset (goalkeepers excluded)
- Keeps the top *N* players per position per nation
- Scrapes updated FC 26 ratings from the EA Sports website using Playwright
- Runs three analyses: squad overview, technical profile by position, and nation comparison
- Exports a professional Excel report with embedded charts and data tables

## Project structure

```
fifa-ecuador-analysis/
├── data/
│   ├── male_players.csv        # Kaggle EA FC dataset (download manually, not committed)
│   └── nations_updated.csv     # Scraped + merged dataset (generated, not committed)
├── output/
│   ├── charts/                 # PNG charts generated per run (not committed)
│   └── report.xlsx             # Final Excel report (not committed)
├── main.py                     # Entry point: configuration and pipeline orchestration
├── analysis.py                 # Chart generation for all three analyses
├── scraper.py                  # Playwright scraper for EA Sports FC 26 ratings
├── report.py                   # Excel report builder (OpenPyXL)
└── requirements.txt
```

## Installation

```bash
pip install -r requirements.txt
playwright install chromium
```

## Dataset

Download the EA FC dataset from Kaggle and place it inside `data/` as `male_players.csv`:

https://www.kaggle.com/datasets/nyagami/ea-sports-fc-25-database-ratings-and-stats

## Configuration

All parameters live at the top of `main.py`. Only these lines need to be edited:

```python
MAIN_NATION              = "Ecuador"                        # primary nation
COMPARISON_NATIONS       = ["Germany", "Côte d'Ivoire"]    # one or more rivals
SCRAPE_UPDATED_STATS     = True     # False = use raw Kaggle data as-is
MAX_PLAYERS_PER_POSITION = 4        # top N players per position per nation
```

Nation names must match exactly as they appear in the `Nation` column of the CSV.

> Once `data/nations_updated.csv` is generated, scraping is skipped automatically
> on subsequent runs. Delete that file to force a re-scrape.

## Usage

```bash
python main.py
```

The script prints progress to the console and writes all outputs to `output/`.

## Output: Excel report

The generated `output/report.xlsx` contains five sheets:

| Sheet | Contents |
|---|---|
| **Summary** | Nations analyzed, player counts, OVR statistics |
| **Squad Overview** | Top players, age distribution, leagues (Ecuador) |
| **Technical Profile** | Radar and heatmap by position/category (Ecuador) |
| **Nation Comparison** | Attribute and OVR comparison across all nations |
| **Player Data** | Full filtered dataset with auto-filter |

## Screenshot

![Excel report — Summary sheet](screenshot.png)

## Tech stack

- Python 3.13
- **Pandas** — data filtering, merging, analysis
- **Playwright** — web scraping (headless=False to avoid bot detection)
- **Matplotlib / Seaborn** — chart generation
- **OpenPyXL** — Excel report generation
