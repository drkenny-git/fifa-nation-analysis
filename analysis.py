"""Analysis & visualization functions for the FIFA nation comparison project.

Each function receives the already-filtered/cleaned dataframe, saves a PNG chart
into the output directory and returns the saved file path. The same PNGs are later
embedded into the Excel report, so chart generation lives here (not in main.py).
"""

import os
import re
import matplotlib.pyplot as plt
import seaborn as sns

# Output folder for all generated charts
CHARTS_DIR = "output/charts"

# Consistent visual identity across every chart (and the future Excel report)
PALETTE = "deep"
FIG_DPI = 150


def setup_style():
    """Apply a uniform seaborn/matplotlib theme to every chart."""
    sns.set_theme(style="whitegrid", palette=PALETTE)
    plt.rcParams.update({
        "figure.dpi": FIG_DPI,
        "savefig.dpi": FIG_DPI,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
        "axes.titlesize": 14,
        "axes.titleweight": "bold",
        "axes.labelsize": 11,
    })


def _slug(text):
    """Turn a nation name into a safe filename prefix (e.g. 'Côte d'Ivoire' -> 'cote_d_ivoire')."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)   # drop accents/punctuation
    return re.sub(r"[\s-]+", "_", text)


def _save(fig, nation, name):
    """Save a figure to CHARTS_DIR with a nation-prefixed filename and return its path."""
    os.makedirs(CHARTS_DIR, exist_ok=True)
    path = os.path.join(CHARTS_DIR, f"{_slug(nation)}_{name}.png")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_top_ovr(df, nation, top_n=10):
    """Horizontal bar chart of the top N players by OVR for the given nation."""
    data = (
        df[df["Nation"] == nation]
        .sort_values("OVR", ascending=False)
        .head(top_n)
    )

    fig, ax = plt.subplots(figsize=(9, 6))
    bars = sns.barplot(data=data, x="OVR", y="Name", hue="Name",
                       legend=False, ax=ax, orient="h")

    # Annotate each bar with its OVR value
    for container in bars.containers:
        ax.bar_label(container, padding=3, fontsize=10, fontweight="bold")

    ax.set_title(f"{nation} — Top {top_n} Players by Overall Rating")
    ax.set_xlabel("Overall Rating (OVR)")
    ax.set_ylabel("")
    ax.margins(x=0.10)  # room for the value labels

    return _save(fig, nation, "top_ovr")


def plot_age_distribution(df, nation):
    """Histogram of squad ages with a mean line for the given nation."""
    data = df[df["Nation"] == nation]
    mean_age = data["Age"].mean()

    fig, ax = plt.subplots(figsize=(9, 6))
    sns.histplot(data=data, x="Age", binwidth=2, kde=False, ax=ax)

    ax.axvline(mean_age, color="crimson", linestyle="--", linewidth=2)
    ax.text(mean_age, ax.get_ylim()[1] * 0.95, f" Avg: {mean_age:.1f} yrs",
            color="crimson", fontweight="bold", va="top")

    ax.set_title(f"{nation} — Squad Age Distribution")
    ax.set_xlabel("Age")
    ax.set_ylabel("Number of Players")

    return _save(fig, nation, "age_distribution")


def plot_leagues(df, nation):
    """Horizontal bar chart of how many players play in each league."""
    counts = (
        df[df["Nation"] == nation]["League"]
        .value_counts()
        .reset_index()
    )
    counts.columns = ["League", "Players"]

    fig, ax = plt.subplots(figsize=(9, max(5, 0.5 * len(counts))))
    bars = sns.barplot(data=counts, x="Players", y="League", hue="League",
                       legend=False, ax=ax, orient="h")

    for container in bars.containers:
        ax.bar_label(container, padding=3, fontsize=10, fontweight="bold")

    ax.set_title(f"{nation} — Players by League")
    ax.set_xlabel("Number of Players")
    ax.set_ylabel("")
    ax.margins(x=0.10)

    return _save(fig, nation, "leagues")


def run_squad_overview(df, nation, top_n=10):
    """Analysis 1 — generate all squad-overview charts for the main nation."""
    setup_style()
    paths = [
        plot_top_ovr(df, nation, top_n=top_n),
        plot_age_distribution(df, nation),
        plot_leagues(df, nation),
    ]
    return paths
