import os
import re
from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure

from filters import load_restaurants, DISTRICTS

BASE_DIR = Path(__file__).resolve().parent
REPORT_FOLDER = BASE_DIR / "reports"
MAP_FILE = BASE_DIR / "data" / "restaurants_map.csv"

SEOUL_LAT_MIN, SEOUL_LAT_MAX = 37.40, 37.72
SEOUL_LON_MIN, SEOUL_LON_MAX = 126.70, 127.22

BACKGROUND = "#FBF7F2"
WHITE = "#FFFFFF"
DARK_TEXT = "#2B2421"
GREY_TEXT = "#8A7F78"
RED = "#D9482B"
GREEN = "#3E6B4F"
LINE = "#EFE6DA"

def has_korean(text):
    """Return True if the text contains Korean letters."""
    return bool(re.search(r"[가-힣]", str(text)))

KOREAN_TO_ENGLISH = {}
for key, value in DISTRICTS.items():
    if has_korean(key):
        KOREAN_TO_ENGLISH[key] = value
    else:
        KOREAN_TO_ENGLISH[value] = key

KOREAN_DISTRICTS = list(KOREAN_TO_ENGLISH.keys())

ENGLISH_CATEGORIES = {
    "한식": "Korean",
    "기타": "Other",
    "호프/통닭": "Pub / Chicken",
    "경양식": "Western",
    "분식": "Street Food",
    "일식": "Japanese",
    "중국식": "Chinese",
    "외국음식전문점(인도,태국등)": "International",
    "정종/대포집/소주방": "Traditional Pubs",
    "통닭(치킨)": "Fried Chicken",
    "패스트푸드": "Fast Food",
    "뷔페식": "Buffet",
    "까페": "Cafe",
    "기타 휴게음식점": "Other Food Services",
}

def prepare_data():
    """Load the restaurants and drop any row that has no name."""
    df = load_restaurants()
    names = df["restaurant_name"].fillna("").str.strip()
    return df[names != ""].copy()


def filled_mask(df, column):
    """Return True for every row where the column has real text in it."""
    if column not in df.columns:
        return pd.Series(False, index=df.index)

    text = df[column].fillna("").astype(str).str.strip()
    return (text != "") & (text.str.lower() != "nan")


def count_filled(df, column):
    """Count how many rows have text in the column."""
    return int(filled_mask(df, column).sum())


def percentage(count, total):
    """Turn a count into a percentage of the total."""
    if total == 0:
        return 0
    return count / total * 100

def get_district_counts(df):
    """Count restaurants per Seoul district, using English names."""
    if "display_address" not in df.columns:
        return pd.Series(dtype="int64")

    found = (
        df["display_address"]
        .fillna("")
        .str.extract(r"([가-힣]+구)", expand=False)
    )

    found = found[found.isin(KOREAN_DISTRICTS)]

    counts = (
        found.value_counts()
        .reindex(KOREAN_DISTRICTS, fill_value=0)
        .sort_values(ascending=False)
    )

    counts.index = [KOREAN_TO_ENGLISH[name] for name in counts.index]
    return counts


def get_category_counts(df):
    """Count restaurants per cuisine, using English names."""
    if "category" not in df.columns:
        return pd.Series(dtype="int64")

    categories = df["category"].fillna("").str.strip()
    categories = categories[categories != ""]

    english = categories.map(lambda name: ENGLISH_CATEGORIES.get(name, name))
    return english.value_counts()


def calculate_statistics(df):
    """Work out all the numbers for the report and the statistics window."""
    total = len(df)

    district_counts = get_district_counts(df)
    category_counts = get_category_counts(df)

    phone_count = count_filled(df, "phone")
    menu_count = count_filled(df, "representative_menu")
    hours_count = count_filled(df, "opening_hours")
    website_count = count_filled(df, "website")
    english_name_count = count_filled(df, "english_name")

    contact_mask = filled_mask(df, "phone") | filled_mask(df, "website")
    contact_count = int(contact_mask.sum())

    data_coverage = pd.Series({
        "Phone Numbers": phone_count,
        "Representative Menus": menu_count,
        "Opening Hours": hours_count,
        "Websites": website_count,
        "English Names": english_name_count,
    })

    unassigned = total - int(district_counts.sum())

    average_per_district = float(district_counts.mean()) if len(district_counts) else 0

    return {
        "total_restaurants": total,
        "district_counts": district_counts,
        "category_counts": category_counts,
        "average_per_district": average_per_district,
        "unassigned_district_records": unassigned,
        "phone_count": phone_count,
        "menu_count": menu_count,
        "hours_count": hours_count,
        "website_count": website_count,
        "english_name_count": english_name_count,
        "contact_count": contact_count,
        "data_coverage": data_coverage,
        "phone_percentage": percentage(phone_count, total),
        "menu_percentage": percentage(menu_count, total),
        "hours_percentage": percentage(hours_count, total),
        "website_percentage": percentage(website_count, total),
        "english_name_percentage": percentage(english_name_count, total),
        "contact_percentage": percentage(contact_count, total),
    }


def draw_cuisine_chart(category_ax, category_counts):
    """Draw a bar chart of the 10 most common cuisines."""
    top_ten = category_counts.head(10)

    if not top_ten.empty:
        category_ax.barh(
            top_ten.index[::-1].astype(str),
            top_ten.values[::-1],
            color=GREEN,
            height=0.68,
        )

    category_ax.set_title("Top 10 cuisines", fontsize=12, fontweight="bold",
                          pad=12, color=DARK_TEXT)
    category_ax.set_xlabel("Restaurants", color=GREY_TEXT, fontsize=9)
    category_ax.tick_params(axis="x", labelsize=8, colors=GREY_TEXT)
    category_ax.tick_params(axis="y", labelsize=8, colors=DARK_TEXT)
    category_ax.grid(axis="x", linestyle="--", alpha=0.25)
    category_ax.set_axisbelow(True)
    category_ax.spines[["top", "right", "left"]].set_visible(False)
    category_ax.spines["bottom"].set_color(LINE)

def draw_map(ax, map_df):
    """Draw restaurant locations on a simple Seoul map panel."""
    if map_df is None or map_df.empty:
        ax.set_title("Restaurant locations", color=DARK_TEXT)
        ax.text(0.5, 0.5, "No map data available", ha="center", va="center",
                transform=ax.transAxes, color=GREY_TEXT)
        ax.set_axis_off()
        return

    columns = {str(column).strip().lower(): column for column in map_df.columns}
    lat_col = next((columns[name] for name in ("latitude", "lat", "위도")
                    if name in columns), None)
    lon_col = next((columns[name] for name in ("longitude", "lon", "lng", "경도")
                    if name in columns), None)
    if lat_col is None or lon_col is None:
        ax.set_title("Restaurant locations", color=DARK_TEXT)
        ax.text(0.5, 0.5, "Map coordinates unavailable", ha="center", va="center",
                transform=ax.transAxes, color=GREY_TEXT)
        ax.set_axis_off()
        return

    points = map_df[[lat_col, lon_col]].apply(pd.to_numeric, errors="coerce").dropna()
    points = points[
        points[lat_col].between(SEOUL_LAT_MIN, SEOUL_LAT_MAX)
        & points[lon_col].between(SEOUL_LON_MIN, SEOUL_LON_MAX)
    ]
    ax.scatter(points[lon_col], points[lat_col], s=5, alpha=0.45,
               color=RED, edgecolors="none")
    ax.set_xlim(SEOUL_LON_MIN, SEOUL_LON_MAX)
    ax.set_ylim(SEOUL_LAT_MIN, SEOUL_LAT_MAX)
    ax.set_title("Restaurant locations", color=DARK_TEXT)
    ax.set_xlabel("Longitude", color=GREY_TEXT, fontsize=8)
    ax.set_ylabel("Latitude", color=GREY_TEXT, fontsize=8)
    ax.tick_params(labelsize=7, colors=GREY_TEXT)
    ax.grid(color=LINE, linewidth=0.7)
    ax.set_facecolor(BACKGROUND)


def load_map_points():
    """Load optional restaurant coordinates for the overview map."""
    if not os.path.isfile(MAP_FILE):
        return None

    try:
        return pd.read_csv(MAP_FILE)
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError):
        return None

def save_bar_chart(data, title, xlabel, ylabel, filename, figsize):
    """Save a simple horizontal bar chart as a PNG file."""
    if data.empty:
        return None

    fig = Figure(figsize=figsize, dpi=150, facecolor=WHITE)
    ax = fig.add_subplot(1, 1, 1)

    ordered = data.sort_values()
    ax.barh(ordered.index.astype(str), ordered.values, color=RED)

    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)

    fig.tight_layout()
    path = REPORT_FOLDER / filename
    fig.savefig(path)
    return path


def save_overview_chart(stats, map_df):
    """Save one picture with the map on the left and cuisines on the right."""
    fig = Figure(figsize=(12, 6.1), dpi=150, facecolor=WHITE)
    grid = fig.add_gridspec(1, 2, width_ratios=[1.7, 1], wspace=0.34)

    draw_map(fig.add_subplot(grid[0, 0]), map_df)
    draw_cuisine_chart(fig.add_subplot(grid[0, 1]), stats["category_counts"])

    fig.tight_layout(pad=2.4)
    path = REPORT_FOLDER / "overview_map_and_cuisines.png"
    fig.savefig(path)
    return path


def make_charts(stats):
    """Save the bar charts for the report."""
    save_bar_chart(
        stats["district_counts"],
        "Restaurant Distribution by District",
        "Number of Restaurants",
        "District",
        "district_distribution.png",
        (12, 7),
    )

    save_bar_chart(
        stats["category_counts"].head(10),
        "Top 10 Restaurant Categories",
        "Number of Restaurants",
        "Cuisine Category",
        "category_distribution.png",
        (10, 6),
    )

    save_bar_chart(
        stats["data_coverage"],
        "Restaurant Information Availability",
        "Number of Restaurants",
        "Available Information",
        "data_coverage.png",
        (10, 6),
    )

def write_text_report(stats):
    """Write the statistics into a plain text file and return its path."""
    total = stats["total_restaurants"]
    lines = []

    lines.append("K-FOODIE RESTAURANT STATISTICS REPORT")
    lines.append("=" * 45)
    lines.append("")
    lines.append(f"Total restaurant records: {total:,}")
    lines.append(
        "Records without a recognized Seoul district: "
        f"{stats['unassigned_district_records']:,}"
    )
    lines.append(f"Restaurants shown on the map: {stats.get('mapped_count', 0):,}")
    lines.append("")

    lines.append("RESTAURANTS BY DISTRICT")
    lines.append("-" * 30)
    for district, count in stats["district_counts"].items():
        lines.append(f"{district}: {count:,} ({percentage(count, total):.2f}%)")

    lines.append("")
    lines.append("TOP 10 RESTAURANT CATEGORIES")
    lines.append("-" * 30)
    for category, count in stats["category_counts"].head(10).items():
        lines.append(f"{category}: {count:,} ({percentage(count, total):.2f}%)")

    lines.append("")
    lines.append("RESTAURANT DATA AVAILABILITY")
    lines.append("-" * 30)

    availability = [
        ("Phone numbers", "phone_count", "phone_percentage"),
        ("Representative menus", "menu_count", "menu_percentage"),
        ("Opening hours", "hours_count", "hours_percentage"),
        ("Websites", "website_count", "website_percentage"),
        ("English names", "english_name_count", "english_name_percentage"),
        ("Contact information", "contact_count", "contact_percentage"),
    ]

    for label, count_key, pct_key in availability:
        lines.append(
            f"{label}: {stats[count_key]:,} / {total:,} "
            f"({stats[pct_key]:.2f}%)"
        )

    lines.append("")
    lines.append("DATASET INFORMATION")
    lines.append("-" * 30)
    lines.append("The database contains Seoul restaurant records.")
    lines.append("It is not a nationwide restaurant database.")
    lines.append(
        "Customer ratings and verified menu prices are not "
        "available for the full dataset."
    )
    lines.append("Information availability varies between restaurant records.")

    path = REPORT_FOLDER / "Food_Report.txt"
    with path.open("w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")

    return path

def generate_report():
    """Build every chart and the text report. Returns the report path."""
    os.makedirs(REPORT_FOLDER, exist_ok=True)

    df = prepare_data()
    stats = calculate_statistics(df)

    map_df = load_map_points()
    stats["mapped_count"] = 0 if map_df is None else len(map_df)

    make_charts(stats)

    if map_df is not None:
        save_overview_chart(stats, map_df)

    return write_text_report(stats)


if __name__ == "__main__":
    print("Report saved to:", generate_report())
