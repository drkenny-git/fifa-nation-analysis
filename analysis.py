"""Analysis & visualization functions for the FIFA nation comparison project.

Each function receives the already-filtered/cleaned dataframe, saves a PNG chart
into the output directory and returns the saved file path. The same PNGs are later
embedded into the Excel report, so chart generation lives here (not in main.py).
"""

import os
import re
import numpy as np
import pandas as pd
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


# ---------------------------------------------------------------------------
# Analysis 2 — Technical profile by position and category (main nation only)
# ---------------------------------------------------------------------------

MAIN_STATS = ["PAC", "SHO", "PAS", "DRI", "DEF", "PHY"]

DEFENSIVE_POSITIONS = ["CB", "LB", "RB", "LWB", "RWB", "CDM"]
OFFENSIVE_POSITIONS = ["CM", "CAM", "LM", "RM", "ST", "CF", "LW", "RW"]


def get_category(position):
    if position in DEFENSIVE_POSITIONS:
        return "Defense"
    if position in OFFENSIVE_POSITIONS:
        return "Attack"
    return None


def plot_radar_by_category(df, nation):
    """Two side-by-side radar charts: average MAIN_STATS for Defense and Attack."""
    data = df[df["Nation"] == nation]
    categories = ["Defense", "Attack"]
    colors = ["steelblue", "tomato"]

    angles = np.linspace(0, 2 * np.pi, len(MAIN_STATS), endpoint=False).tolist()
    angles += angles[:1]  # close the polygon

    fig, axes = plt.subplots(1, 2, figsize=(12, 6),
                             subplot_kw={"projection": "polar"})
    fig.suptitle(f"{nation} — Attribute Radar by Category", fontsize=15, fontweight="bold", y=1.02)

    for ax, category, color in zip(axes, categories, colors):
        subset = data[data["Category"] == category][MAIN_STATS].mean()
        values = subset.tolist() + subset.tolist()[:1]

        ax.set_theta_offset(np.pi / 2)
        ax.set_theta_direction(-1)
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(MAIN_STATS, fontsize=11, fontweight="bold")
        ax.set_ylim(0, 100)
        ax.set_yticks([20, 40, 60, 80, 100])
        ax.set_yticklabels(["20", "40", "60", "80", "100"], fontsize=7, color="grey")

        ax.plot(angles, values, color=color, linewidth=2)
        ax.fill(angles, values, color=color, alpha=0.25)
        ax.set_title(category, fontsize=13, fontweight="bold", pad=15, color=color)

        # Annotate values
        for angle, val, label in zip(angles[:-1], subset, MAIN_STATS):
            ax.text(angle, val + 5, f"{val:.0f}", ha="center", va="center",
                    fontsize=9, color=color, fontweight="bold")

    plt.tight_layout()
    return _save(fig, nation, "radar_by_category")


def plot_attributes_by_category(df, nation):
    """Grouped bar chart: Defense vs Attack average for each of the 6 main stats."""
    data = df[df["Nation"] == nation]
    summary = (
        data.groupby("Category")[MAIN_STATS]
        .mean()
        .reset_index()
        .melt(id_vars="Category", var_name="Stat", value_name="Average")
    )
    # Preserve stat order
    summary["Stat"] = pd.Categorical(summary["Stat"], categories=MAIN_STATS, ordered=True)
    summary = summary.sort_values("Stat")

    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(data=summary, x="Stat", y="Average", hue="Category",
                palette={"Defense": "steelblue", "Attack": "tomato"}, ax=ax)

    for container in ax.containers:
        ax.bar_label(container, fmt="%.1f", padding=3, fontsize=9, fontweight="bold")

    ax.set_title(f"{nation} — Average Attributes: Defense vs Attack")
    ax.set_xlabel("Attribute")
    ax.set_ylabel("Average Value")
    ax.set_ylim(0, 105)
    ax.legend(title="Category")

    return _save(fig, nation, "attributes_by_category")


def plot_position_heatmap(df, nation):
    """Heatmap: positions (rows) × main stats (columns), values = mean per position."""
    data = df[df["Nation"] == nation]
    pivot = (
        data.groupby("Position")[MAIN_STATS]
        .mean()
        .round(1)
    )

    # Sort rows: defensive positions first, then offensive
    ordered = [p for p in DEFENSIVE_POSITIONS + OFFENSIVE_POSITIONS if p in pivot.index]
    pivot = pivot.loc[ordered]

    fig, ax = plt.subplots(figsize=(10, max(5, 0.55 * len(pivot))))
    sns.heatmap(pivot, annot=True, fmt=".1f", cmap="Blues",
                linewidths=0.5, linecolor="white",
                vmin=40, vmax=90,
                cbar_kws={"label": "Average Value"},
                ax=ax)

    ax.set_title(f"{nation} — Attribute Heatmap by Position", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.tick_params(axis="x", labelsize=11, rotation=0)
    ax.tick_params(axis="y", labelsize=10, rotation=0)

    plt.tight_layout()
    return _save(fig, nation, "position_heatmap")


def run_technical_analysis(df, nation):
    """Analysis 2 — technical profile by position and category for the main nation."""
    setup_style()
    paths = [
        plot_radar_by_category(df, nation),
        plot_attributes_by_category(df, nation),
        plot_position_heatmap(df, nation),
    ]
    return paths


# ---------------------------------------------------------------------------
# Analysis 3 — Main nation vs rival nations comparison
# ---------------------------------------------------------------------------

MAIN_NATION_COLOR = "#F5A623"   # vivid amber — stands out against all rival palettes
RIVAL_PALETTE = "muted"

def _nation_palette(nations, main_nation):
    """Return a color dict: main nation in amber, rivals in muted tones."""
    rivals = [n for n in nations if n != main_nation]
    rival_colors = sns.color_palette(RIVAL_PALETTE, len(rivals))
    colors = {nation: color for nation, color in zip(rivals, rival_colors)}
    colors[main_nation] = MAIN_NATION_COLOR
    return colors


def plot_nation_attributes(df, main_nation, comparison_nations):
    """Grouped bar chart: average PAC/SHO/PAS/DRI/DEF/PHY per nation."""
    nations = [main_nation] + comparison_nations
    data = df[df["Nation"].isin(nations)]
    summary = (
        data.groupby("Nation")[MAIN_STATS]
        .mean()
        .reset_index()
        .melt(id_vars="Nation", var_name="Stat", value_name="Average")
    )
    summary["Stat"] = pd.Categorical(summary["Stat"], categories=MAIN_STATS, ordered=True)
    summary = summary.sort_values("Stat")

    palette = _nation_palette(nations, main_nation)

    fig, ax = plt.subplots(figsize=(12, 6))
    sns.barplot(data=summary, x="Stat", y="Average", hue="Nation",
                palette=palette, ax=ax)

    for container in ax.containers:
        ax.bar_label(container, fmt="%.1f", padding=2, fontsize=7, fontweight="bold")

    ax.set_title(f"{main_nation} vs Rivals — Average Attributes Comparison")
    ax.set_xlabel("Attribute")
    ax.set_ylabel("Average Value")
    ax.set_ylim(0, 105)
    ax.legend(title="Nation", bbox_to_anchor=(1.01, 1), loc="upper left")

    plt.tight_layout()
    return _save(fig, main_nation, "nation_attributes_comparison")


def plot_nation_radar(df, main_nation, comparison_nations):
    """Overlapping radar chart: one line per nation across MAIN_STATS."""
    nations = [main_nation] + comparison_nations
    data = df[df["Nation"].isin(nations)]
    palette = _nation_palette(nations, main_nation)

    angles = np.linspace(0, 2 * np.pi, len(MAIN_STATS), endpoint=False).tolist()
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw={"projection": "polar"})
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(MAIN_STATS, fontsize=11, fontweight="bold")
    ax.set_ylim(0, 100)
    ax.set_yticks([20, 40, 60, 80, 100])
    ax.set_yticklabels(["20", "40", "60", "80", "100"], fontsize=7, color="grey")

    for nation in nations:
        subset = data[data["Nation"] == nation][MAIN_STATS].mean()
        values = subset.tolist() + subset.tolist()[:1]
        color = palette[nation]
        lw = 3 if nation == main_nation else 1.5
        ax.plot(angles, values, color=color, linewidth=lw, label=nation)
        ax.fill(angles, values, color=color, alpha=0.08)

    ax.set_title("Nations — Attribute Radar Comparison",
                 fontsize=14, fontweight="bold", pad=20)
    ax.legend(loc="upper right", bbox_to_anchor=(1.35, 1.15), fontsize=10)

    plt.tight_layout()
    return _save(fig, main_nation, "nation_radar_comparison")


def plot_top_players_by_nation(df, main_nation, comparison_nations, top_n=5):
    """Horizontal bars: top N players by OVR for each nation, shown side by side."""
    nations = [main_nation] + comparison_nations
    palette = _nation_palette(nations, main_nation)

    fig, axes = plt.subplots(1, len(nations), figsize=(5 * len(nations), 6),
                             sharey=False)
    if len(nations) == 1:
        axes = [axes]

    fig.suptitle(f"Top {top_n} Players by OVR per Nation",
                 fontsize=14, fontweight="bold")

    for ax, nation in zip(axes, nations):
        top = (
            df[df["Nation"] == nation]
            .sort_values("OVR", ascending=False)
            .head(top_n)
        )
        color = palette[nation]
        bars = ax.barh(top["Name"], top["OVR"], color=color)
        ax.bar_label(bars, padding=3, fontsize=9, fontweight="bold")
        ax.set_title(nation, fontsize=11, fontweight="bold", color=color)
        ax.set_xlim(60, 100)
        ax.invert_yaxis()
        ax.set_xlabel("OVR")
        ax.tick_params(axis="y", labelsize=9)

    plt.tight_layout()
    return _save(fig, main_nation, "top_players_by_nation")


def plot_ovr_defense_vs_attack(df, main_nation, comparison_nations):
    """Grouped bar chart: average OVR of Defense vs Attack players per nation."""
    nations = [main_nation] + comparison_nations
    data = df[df["Nation"].isin(nations)]

    summary = (
        data.groupby(["Nation", "Category"])["OVR"]
        .mean()
        .reset_index()
    )
    # Preserve nation order: main nation first
    summary["Nation"] = pd.Categorical(summary["Nation"], categories=nations, ordered=True)
    summary = summary.sort_values("Nation")

    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(data=summary, x="Nation", y="OVR", hue="Category",
                palette={"Defense": "steelblue", "Attack": "tomato"}, ax=ax)

    for container in ax.containers:
        ax.bar_label(container, fmt="%.1f", padding=3, fontsize=9, fontweight="bold")

    ax.set_title("Defense vs Attack Average OVR by Nation")
    ax.set_xlabel("")
    ax.set_ylabel("Average OVR")
    ax.set_ylim(60, 90)
    ax.legend(title="Category")
    ax.tick_params(axis="x", labelsize=10)

    plt.tight_layout()
    return _save(fig, main_nation, "ovr_defense_vs_attack")


def run_nation_comparison(df, main_nation, comparison_nations):
    """Analysis 3 — all nations comparison charts."""
    setup_style()
    paths = [
        plot_nation_attributes(df, main_nation, comparison_nations),
        plot_nation_radar(df, main_nation, comparison_nations),
        plot_top_players_by_nation(df, main_nation, comparison_nations),
        plot_ovr_defense_vs_attack(df, main_nation, comparison_nations),
    ]
    return paths
