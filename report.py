"""Excel report generation for the FIFA nation comparison project."""

import os
from datetime import date

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from analysis import MAIN_STATS

# ── Palette ───────────────────────────────────────────────────────────────────
_NAVY     = "1A2C47"
_AMBER    = "F5A623"
_WHITE    = "FFFFFF"
_ALT      = "EEF2F7"
_SUBTEXT  = "5B6F8C"
_GREY_TAB = "888888"

_THIN = Side(style="thin",   color="C9D4E0")
_MED  = Side(style="medium", color="1A2C47")
_CELL_BDR  = Border(left=_THIN, right=_THIN, top=_THIN,  bottom=_THIN)
_OUTER_BDR = Border(left=_MED,  right=_MED,  top=_MED,   bottom=_MED)

OUTPUT_PATH = "output/report.xlsx"

# Chart display sizes (pixels)
_CW  = 900;  _CH  = 570     # standard landscape
_CWW = 1080                 # wide landscape (shares _CH height)
_CWS = 650;  _CHS = 650     # square (radar)

def _chart_rows(h):
    """Approximate Excel rows consumed by a chart of h pixels (at ~19px/row)."""
    return int(h / 19) + 3


# ── Cell helpers ──────────────────────────────────────────────────────────────

def _style(cell, bold=False, size=10, fg="1A2C47", bg=_WHITE,
           align_h="left", border=_CELL_BDR, wrap=False, italic=False):
    cell.font      = Font(bold=bold, italic=italic, size=size,
                          color=fg, name="Calibri")
    cell.fill      = PatternFill("solid", fgColor=bg)
    cell.alignment = Alignment(horizontal=align_h, vertical="center",
                               wrap_text=wrap)
    cell.border    = border


def _title_cell(ws, row, text, size=18):
    cell = ws.cell(row=row, column=1, value=text)
    cell.font = Font(bold=True, size=size, color=_NAVY, name="Calibri")
    cell.alignment = Alignment(vertical="center")
    ws.row_dimensions[row].height = int(size * 2.2)


def _section(ws, row, text, merge_to=None):
    """Amber section label. Returns next content row."""
    cell = ws.cell(row=row, column=1, value=f"  {text}")
    _style(cell, bold=True, size=11, fg=_NAVY, bg=_AMBER,
           align_h="left", border=_OUTER_BDR)
    if merge_to:
        for col in range(2, merge_to + 1):
            c = ws.cell(row=row, column=col, value="")
            c.fill = PatternFill("solid", fgColor=_AMBER)
        ws.merge_cells(start_row=row, start_column=1,
                       end_row=row, end_column=merge_to)
    ws.row_dimensions[row].height = 22
    return row + 2


def _table(ws, start_row, start_col, headers, rows, col_widths=None):
    """Write a styled table. Returns the row index after the last data row + 1."""
    sc = start_col

    # Header
    for ci, h in enumerate(headers):
        cell = ws.cell(row=start_row, column=sc + ci, value=h)
        _style(cell, bold=True, fg=_WHITE, bg=_NAVY, align_h="center",
               border=_CELL_BDR, size=10)
        if col_widths:
            ws.column_dimensions[get_column_letter(sc + ci)].width = col_widths[ci]
    ws.row_dimensions[start_row].height = 20

    # Rows
    for ri, row_data in enumerate(rows):
        r = start_row + 1 + ri
        bg = _ALT if ri % 2 == 1 else _WHITE
        for ci, val in enumerate(row_data):
            cell = ws.cell(row=r, column=sc + ci, value=val)
            _style(cell, fg=_NAVY, bg=bg, align_h="center", size=10)
        ws.row_dimensions[r].height = 17

    return start_row + 1 + len(rows) + 1


def _chart(ws, path, anchor, w, h):
    if not os.path.exists(path):
        return
    img = XLImage(path)
    img.width  = w
    img.height = h
    img.anchor = anchor
    ws.add_image(img)


def _no_gridlines(ws):
    ws.sheet_view.showGridLines = False


# ── Sheet builders ────────────────────────────────────────────────────────────

def _summary(wb, df, main_nation, comparison_nations):
    ws = wb.active
    ws.title = "Summary"
    ws.sheet_properties.tabColor = _NAVY
    _no_gridlines(ws)

    # Decorative top band
    for col in range(1, 20):
        cell = ws.cell(row=1, column=col, value="")
        cell.fill = PatternFill("solid", fgColor=_NAVY)
    ws.row_dimensions[1].height = 8

    # Titles
    _title_cell(ws, 2, f"FIFA Nation Analysis — {main_nation}", size=20)
    ws.row_dimensions[2].height = 40

    rivals_str = "  ·  ".join(comparison_nations)
    cell = ws.cell(row=3, column=1, value=f"vs  {rivals_str}")
    cell.font = Font(italic=True, size=13, color=_SUBTEXT, name="Calibri")
    cell.alignment = Alignment(vertical="center")
    ws.row_dimensions[3].height = 24

    cell = ws.cell(row=4, column=1,
                   value=f"Generated: {date.today().strftime('%B %d, %Y')}")
    cell.font = Font(size=10, color="AAAAAA", name="Calibri")
    cell.alignment = Alignment(vertical="center")
    ws.row_dimensions[4].height = 20
    ws.row_dimensions[5].height = 14

    # Nations table
    row = _section(ws, 6, "NATIONS ANALYZED")
    nations = [main_nation] + comparison_nations
    rows_data = []
    for n in nations:
        nd = df[df["Nation"] == n]
        rows_data.append([
            n,
            len(nd),
            len(nd[nd["Category"] == "Defense"]),
            len(nd[nd["Category"] == "Attack"]),
            f"{nd['OVR'].mean():.1f}",
        ])
    row = _table(ws, row, 1,
                 ["Nation", "Players", "Defenders", "Attackers", "Avg OVR"],
                 rows_data, col_widths=[24, 11, 13, 13, 11])
    ws.row_dimensions[row].height = 14

    # OVR stats table
    row = _section(ws, row + 1, "OVR STATISTICS BY NATION")
    rows2 = []
    for n in nations:
        nd = df[df["Nation"] == n]["OVR"]
        rows2.append([n, int(nd.min()), int(nd.max()),
                      f"{nd.mean():.1f}", f"{nd.std():.1f}"])
    _table(ws, row, 1,
           ["Nation", "Min OVR", "Max OVR", "Avg OVR", "Std Dev"],
           rows2, col_widths=[24, 11, 11, 11, 11])

    # Default widths for unused columns
    for i in range(1, 20):
        letter = get_column_letter(i)
        if ws.column_dimensions[letter].width == 0:
            ws.column_dimensions[letter].width = 10


def _squad_overview(wb, df, main_nation, chart_paths):
    ws = wb.create_sheet("Squad Overview")
    ws.sheet_properties.tabColor = "2E75B6"
    _no_gridlines(ws)

    for col in range(1, 20):
        ws.cell(row=1, column=col).fill = PatternFill("solid", fgColor="2E75B6")
    ws.row_dimensions[1].height = 8

    _title_cell(ws, 2, f"{main_nation} — Squad Overview")
    ws.row_dimensions[3].height = 12

    row = 4

    # Chart: top OVR
    row = _section(ws, row, "TOP PLAYERS BY OVERALL RATING")
    if len(chart_paths) > 0:
        _chart(ws, chart_paths[0], f"A{row}", _CW, _CH)
        row += _chart_rows(_CH)

    # Data table: top 10
    row = _section(ws, row, "TOP 10 PLAYERS — DETAIL")
    top10 = (df[df["Nation"] == main_nation]
             .sort_values("OVR", ascending=False)
             .head(10)[["Name", "Position", "OVR", "Age", "Team", "League"]])
    rows_data = [list(r) for r in top10.itertuples(index=False)]
    row = _table(ws, row, 1,
                 ["Name", "Position", "OVR", "Age", "Team", "League"],
                 rows_data, col_widths=[30, 11, 8, 8, 26, 28])
    ws.row_dimensions[row].height = 12

    # Chart: age distribution
    row = _section(ws, row + 1, "SQUAD AGE DISTRIBUTION")
    if len(chart_paths) > 1:
        _chart(ws, chart_paths[1], f"A{row}", _CW, _CH)
        row += _chart_rows(_CH)

    # Chart: leagues
    row = _section(ws, row, "PLAYERS BY LEAGUE")
    if len(chart_paths) > 2:
        _chart(ws, chart_paths[2], f"A{row}", _CW, _CH)


def _technical_profile(wb, df, main_nation, chart_paths):
    ws = wb.create_sheet("Technical Profile")
    ws.sheet_properties.tabColor = "217346"
    _no_gridlines(ws)

    for col in range(1, 20):
        ws.cell(row=1, column=col).fill = PatternFill("solid", fgColor="217346")
    ws.row_dimensions[1].height = 8

    _title_cell(ws, 2, f"{main_nation} — Technical Profile by Position")
    ws.row_dimensions[3].height = 12

    row = 4

    # Chart: radar
    row = _section(ws, row, "ATTRIBUTE RADAR — DEFENSE VS ATTACK", merge_to=5)
    if len(chart_paths) > 0:
        _chart(ws, chart_paths[0], f"A{row}", _CWW, _CH)
        row += _chart_rows(_CH)

    # Data table: avg stats by category
    row = _section(ws, row, "AVERAGE ATTRIBUTES BY CATEGORY", merge_to=5)
    avg = (df[df["Nation"] == main_nation]
           .groupby("Category")[MAIN_STATS].mean().round(1))
    headers = ["Category"] + MAIN_STATS
    rows_data = [[cat] + [f"{avg.loc[cat, s]:.1f}" for s in MAIN_STATS]
                 for cat in avg.index if cat in avg.index]
    row = _table(ws, row, 1, headers, rows_data,
                 col_widths=[14] + [9] * len(MAIN_STATS))
    ws.row_dimensions[row].height = 12

    # Chart: attributes bar chart
    row = _section(ws, row + 1, "ATTRIBUTES COMPARISON — DEFENSE VS ATTACK", merge_to=5)
    if len(chart_paths) > 1:
        _chart(ws, chart_paths[1], f"A{row}", _CW, _CH)
        row += _chart_rows(_CH)

    # Chart: position heatmap
    row = _section(ws, row, "ATTRIBUTE HEATMAP BY POSITION", merge_to=5)
    if len(chart_paths) > 2:
        _chart(ws, chart_paths[2], f"A{row}", _CW, _CH)


def _nation_comparison(wb, df, main_nation, comparison_nations, chart_paths):
    ws = wb.create_sheet("Nation Comparison")
    ws.sheet_properties.tabColor = _AMBER
    _no_gridlines(ws)

    for col in range(1, 20):
        ws.cell(row=1, column=col).fill = PatternFill("solid", fgColor=_NAVY)
    ws.row_dimensions[1].height = 8

    rivals_str = "  ·  ".join(comparison_nations)
    _title_cell(ws, 2, f"{main_nation} vs Rivals — {rivals_str}")
    ws.row_dimensions[3].height = 12

    row = 4
    nations = [main_nation] + comparison_nations

    _CWS_X = int(_CWS * 1.2)   # radar width ×1.2
    _CWW_X = int(_CWW * 1.2)   # top players width ×1.2

    # Data table: avg stats by nation
    row = _section(ws, row, "AVERAGE ATTRIBUTES BY NATION", merge_to=3)
    avg = (df[df["Nation"].isin(nations)]
           .groupby("Nation")[MAIN_STATS].mean().round(1))
    idx = [n for n in nations if n in avg.index]
    headers = ["Nation"] + MAIN_STATS
    rows_data = [[n] + [f"{avg.loc[n, s]:.1f}" for s in MAIN_STATS] for n in idx]
    row = _table(ws, row, 1, headers, rows_data,
                 col_widths=[24] + [9] * len(MAIN_STATS))
    ws.row_dimensions[row].height = 12

    # Chart: nation attributes comparison
    row = _section(ws, row + 1, "ATTRIBUTE COMPARISON BY NATION", merge_to=3)
    if len(chart_paths) > 0:
        _chart(ws, chart_paths[0], f"A{row}", _CWW, _CH)
        row += _chart_rows(_CH)

    # Chart: radar overlay
    row = _section(ws, row, "RADAR — ALL NATIONS OVERLAID", merge_to=3)
    if len(chart_paths) > 1:
        _chart(ws, chart_paths[1], f"A{row}", _CWS_X, _CHS)
        row += _chart_rows(_CHS)

    # Chart: top players
    row = _section(ws, row, "TOP PLAYERS BY NATION", merge_to=3)
    if len(chart_paths) > 2:
        _chart(ws, chart_paths[2], f"A{row}", _CWW_X, _CH)
        row += _chart_rows(_CH)

    # Chart: defense vs attack OVR
    row = _section(ws, row, "DEFENSE VS ATTACK — AVERAGE OVR BY NATION", merge_to=3)
    if len(chart_paths) > 3:
        _chart(ws, chart_paths[3], f"A{row}", _CW, _CH)


def _player_data(wb, df):
    """Plain data dump — no styling, just auto-filter and frozen header."""
    ws = wb.create_sheet("Player Data")
    ws.sheet_properties.tabColor = _GREY_TAB

    cols = list(df.columns)
    for ci, col in enumerate(cols, start=1):
        cell = ws.cell(row=1, column=ci, value=col)
        cell.font = Font(bold=True, name="Calibri", size=10)

    for ri, (_, row_data) in enumerate(df.iterrows(), start=2):
        for ci, val in enumerate(row_data, start=1):
            ws.cell(row=ri, column=ci, value=val)

    ws.auto_filter.ref = ws.dimensions
    ws.freeze_panes = "A2"


# ── Entry point ───────────────────────────────────────────────────────────────

def generate_report(df, main_nation, comparison_nations, charts):
    """
    Build and save the Excel report.

    charts: dict with keys 'overview', 'technical', 'comparison',
            each a list of PNG paths from the corresponding run_*() call.
    """
    os.makedirs("output", exist_ok=True)
    wb = Workbook()

    _summary(wb, df, main_nation, comparison_nations)
    _squad_overview(wb, df, main_nation, charts.get("overview", []))
    _technical_profile(wb, df, main_nation, charts.get("technical", []))
    _nation_comparison(wb, df, main_nation, comparison_nations,
                       charts.get("comparison", []))
    _player_data(wb, df)

    wb.save(OUTPUT_PATH)
    return OUTPUT_PATH
