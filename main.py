from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

import customtkinter as ctk
import pandas as pd
import matplotlib.patheffects as pe
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from report_generator import calculate_statistics
from filters import (
    load_restaurants,
    search_restaurants,
    filter_by_district,
    format_address,
    format_name,
    format_category,
    sort_restaurants,
)
from data_manager import add_restaurant

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

PAGE_SIZE = 100
BASE_DIR = Path(__file__).resolve().parent

BACKGROUND = "#FBF7F2"
WHITE = "#FFFFFF"
ALT_ROW = "#FCF8F3"
DARK_TEXT = "#2B2421"
GREY_TEXT = "#8A7F78"
RED = "#D9482B"
RED_HOVER = "#B93A22"
BEIGE = "#F3E7D7"
BEIGE_HOVER = "#EAD9C3"
GREEN = "#3E6B4F"
LINE = "#EFE6DA"

TITLE_FONT = ("Georgia", 30, "bold")
HEADING_FONT = ("Georgia", 20, "bold")
BODY_FONT = ("Helvetica", 13)
SMALL_FONT = ("Helvetica", 11)
BUTTON_FONT = ("Helvetica", 13, "bold")

DISTRICTS = [
    "All Districts",
    "Jongno-gu", "Jung-gu", "Yongsan-gu", "Seongdong-gu", "Gwangjin-gu",
    "Dongdaemun-gu", "Jungnang-gu", "Seongbuk-gu", "Gangbuk-gu", "Dobong-gu",
    "Nowon-gu", "Eunpyeong-gu", "Seodaemun-gu", "Mapo-gu", "Yangcheon-gu",
    "Gangseo-gu", "Guro-gu", "Geumcheon-gu", "Yeongdeungpo-gu", "Dongjak-gu",
    "Gwanak-gu", "Seocho-gu", "Gangnam-gu", "Songpa-gu", "Gangdong-gu",
]

SORT_OPTIONS = [
    "Default Order",
    "Restaurant Name (A-Z)",
    "Cuisine (A-Z)",
    "Location (A-Z)",
]

df = load_restaurants()
current_results = df.iloc[0:0].copy()
current_page = 1
visible_restaurants = {}

def clean_text(restaurant, column):
    """Return a column as clean text. Return an empty string if it is missing."""
    value = restaurant.get(column, "")

    if value is None:
        return ""

    text = str(value).strip()

    if text.lower() in ("", "nan", "none"):
        return ""

    return text


def get_name(restaurant):
    """Pick the best English name we have for a restaurant."""
    name = (
        clean_text(restaurant, "english_name_visit_seoul")
        or clean_text(restaurant, "english_name")
        or clean_text(restaurant, "restaurant_name")
    )
    return format_name(name)


def get_cuisine(restaurant):
    """Pick the best cuisine text we have for a restaurant."""
    cuisine = (
        clean_text(restaurant, "english_category")
        or clean_text(restaurant, "category")
    )
    if cuisine:
        return format_category(cuisine)
    return "Not available"


def get_address(restaurant):
    """Pick the best address we have for a restaurant."""
    address = (
        clean_text(restaurant, "english_address")
        or clean_text(restaurant, "english_road_address")
        or clean_text(restaurant, "display_address")
        or clean_text(restaurant, "road_address")
        or clean_text(restaurant, "lot_address")
    )
    if address:
        return format_address(address)
    return "Not available"

def show_details(restaurant):
    """Fill the details panel with one restaurant's info."""
    detail_name.configure(text=get_name(restaurant))
    detail_cuisine.configure(text=get_cuisine(restaurant))

    address_value.configure(text=get_address(restaurant))

    phone = clean_text(restaurant, "phone")
    phone_value.configure(text=phone or "Not available")

    hours = clean_text(restaurant, "opening_hours")
    hours_value.configure(text=hours or "Not available")

    menu = clean_text(restaurant, "representative_menu")
    menu_value.configure(text=menu or "Not available")


def clear_details():
    """Reset the details panel to its starting message."""
    detail_name.configure(text="Click a restaurant to see more")
    detail_cuisine.configure(text="Cuisine not listed")
    address_value.configure(text="Not available")
    phone_value.configure(text="Not available")
    hours_value.configure(text="Not available")
    menu_value.configure(text="Not available")


def on_row_selected(event=None):
    """Run when someone clicks a row in the table."""
    selected = restaurant_table.selection()
    if not selected:
        return

    restaurant = visible_restaurants.get(selected[0])
    if restaurant is None:
        return

    show_details(restaurant)

def run_search():
    """Read the search boxes, filter the data, and show the first page."""
    global current_results, current_page

    keyword = search_entry.get().strip()
    district = district_menu.get()

    if district == "All Districts":
        district = ""

    try:
        results = search_restaurants(df, keyword)
        results = filter_by_district(results, district)
        results = sort_restaurants(results, sort_menu.get())
    except Exception as error:
        messagebox.showerror("Search didn't work", f"Something went wrong:\n{error}")
        return

    current_results = results
    current_page = 1
    show_current_page()


def reset_filters():
    """Clear every search box and search again."""
    search_entry.delete(0, "end")
    district_menu.set("All Districts")
    sort_menu.set("Default Order")
    run_search()


def get_total_pages():
    """Work out how many pages the results need."""
    total = len(current_results)
    return (total + PAGE_SIZE - 1) // PAGE_SIZE


def go_to_next_page():
    """Move forward one page if there is one."""
    global current_page

    if current_page < get_total_pages():
        current_page += 1
        show_current_page()


def go_to_previous_page():
    """Move back one page if there is one."""
    global current_page

    if current_page > 1:
        current_page -= 1
        show_current_page()


def show_current_page():
    """Put the restaurants for the current page into the table."""
    global visible_restaurants

    restaurant_table.delete(*restaurant_table.get_children())
    visible_restaurants = {}
    clear_details()

    total = len(current_results)

    if total == 0:
        result_label.configure(text="Nothing matched that. Try a different word, or hit Reset.")
        page_label.configure(text="Page 0 of 0")
        previous_button.configure(state="disabled")
        next_button.configure(state="disabled")
        return

    pages = get_total_pages()
    start = (current_page - 1) * PAGE_SIZE
    end = min(start + PAGE_SIZE, total)
    page_rows = current_results.iloc[start:end]

    for row_number, (index, restaurant) in enumerate(page_rows.iterrows()):
        row_id = f"restaurant_{index}"

        if row_number % 2 == 0:
            row_color = "even"
        else:
            row_color = "odd"

        restaurant_table.insert(
            "",
            tk.END,
            iid=row_id,
            values=(get_name(restaurant), get_cuisine(restaurant), get_address(restaurant)),
            tags=(row_color,),
        )
        visible_restaurants[row_id] = restaurant

    result_label.configure(
        text=f"{total:,} restaurants. Showing {start + 1:,} to {end:,}."
    )
    page_label.configure(text=f"Page {current_page} of {pages}")

    if current_page == 1:
        previous_button.configure(state="disabled")
    else:
        previous_button.configure(state="normal")

    if current_page == pages:
        next_button.configure(state="disabled")
    else:
        next_button.configure(state="normal")

def make_button(parent, text, command, primary=False, **layout):
    """Make a rounded button. Primary buttons are red, the others are beige."""
    if primary:
        button_color = RED
        hover_color = RED_HOVER
        text_color = "#FFFFFF"
    else:
        button_color = BEIGE
        hover_color = BEIGE_HOVER
        text_color = DARK_TEXT

    button = ctk.CTkButton(
        parent,
        text=text,
        command=command,
        corner_radius=14,
        height=42,
        font=BUTTON_FONT,
        fg_color=button_color,
        hover_color=hover_color,
        text_color=text_color,
    )
    button.pack(**layout)
    return button

def open_add_window():
    """Open a small window with a form for adding a new restaurant."""
    global df

    add_window = ctk.CTkToplevel(root)
    add_window.title("Add a Restaurant")
    add_window.geometry("560x640")
    add_window.configure(fg_color=BACKGROUND)
    add_window.transient(root)
    add_window.grab_set()

    ctk.CTkLabel(
        add_window,
        text="Add a restaurant",
        font=HEADING_FONT,
        text_color=DARK_TEXT,
    ).pack(anchor="w", padx=28, pady=(24, 2))

    ctk.CTkLabel(
        add_window,
        text="New places show up in the list as soon as you save them.",
        font=SMALL_FONT,
        text_color=GREY_TEXT,
    ).pack(anchor="w", padx=28)

    form = ctk.CTkFrame(add_window, fg_color=WHITE, corner_radius=20)
    form.pack(fill="both", expand=True, padx=24, pady=18)

    field_list = [
        ("Restaurant name (required)", "name"),
        ("Cuisine (required)", "category"),
        ("Street address (required)", "address"),
        ("English name", "english_name"),
        ("English cuisine", "english_category"),
        ("English address", "english_address"),
    ]

    entries = {}

    for label_text, field_name in field_list:
        ctk.CTkLabel(
            form,
            text=label_text,
            font=SMALL_FONT,
            text_color=DARK_TEXT,
            anchor="w",
        ).pack(fill="x", padx=24, pady=(12, 4))

        entry = ctk.CTkEntry(
            form,
            height=40,
            corner_radius=12,
            fg_color=BACKGROUND,
            border_color=LINE,
            text_color=DARK_TEXT,
            font=BODY_FONT,
        )
        entry.pack(fill="x", padx=24)
        entries[field_name] = entry

    def save_restaurant():
        """Check the form and save the new restaurant."""
        global df

        values = {}
        for key, entry in entries.items():
            values[key] = entry.get().strip()

        if not (values["name"] and values["category"] and values["address"]):
            messagebox.showwarning(
                "Almost there",
                "We need a name, cuisine, and street address before saving.",
                parent=add_window,
            )
            return

        try:
            df = add_restaurant(
                name=values["name"],
                category=values["category"],
                road_address=values["address"],
                english_name=values["english_name"],
                english_category=values["english_category"],
                english_address=values["english_address"],
            )
            run_search()
            messagebox.showinfo("Saved", "Saved! It's in the list now.", parent=add_window)
            add_window.destroy()

        except Exception as error:
            messagebox.showerror("Couldn't save", str(error), parent=add_window)

    buttons_row = ctk.CTkFrame(form, fg_color="transparent")
    buttons_row.pack(fill="x", padx=24, pady=(24, 20))

    make_button(buttons_row, "Save restaurant", save_restaurant, primary=True, side="right")
    make_button(buttons_row, "Cancel", add_window.destroy, side="right", padx=(0, 10))

    entries["name"].focus_set()

def load_map_points():
    """Read the map file and keep only the points that are inside Seoul.

    Returns a table of points, or None if something is wrong with the file.
    """
    map_path = BASE_DIR / "data" / "restaurants_map.csv"

    if not map_path.is_file():
        messagebox.showerror(
            "Map file not found",
            "Couldn't find the map file (data/restaurants_map.csv).\n"
            "Run prepare_map_data.py first, then try again.",
        )
        return None

    map_df = pd.read_csv(map_path, encoding="utf-8-sig")

    required_columns = {"latitude", "longitude", "district"}
    if not required_columns.issubset(map_df.columns):
        messagebox.showerror(
            "Map file looks wrong",
            "The map file is missing one of these columns:\n"
            "latitude, longitude, district.",
        )
        return None

    map_df["latitude"] = pd.to_numeric(map_df["latitude"], errors="coerce")
    map_df["longitude"] = pd.to_numeric(map_df["longitude"], errors="coerce")
    map_df = map_df.dropna(subset=["latitude", "longitude"])

    inside_seoul = (
        map_df["latitude"].between(37.40, 37.72)
        & map_df["longitude"].between(126.70, 127.22)
    )
    map_df = map_df[inside_seoul].copy()

    if map_df.empty:
        messagebox.showerror(
            "No points to show",
            "The map file doesn't have any locations inside Seoul.",
        )
        return None

    return map_df




def draw_map(map_ax, map_df):
    """Draw restaurant locations with English district labels."""

    district_names_english = {
        "종로구": "Jongno-gu",
        "중구": "Jung-gu",
        "용산구": "Yongsan-gu",
        "성동구": "Seongdong-gu",
        "광진구": "Gwangjin-gu",
        "동대문구": "Dongdaemun-gu",
        "중랑구": "Jungnang-gu",
        "성북구": "Seongbuk-gu",
        "강북구": "Gangbuk-gu",
        "도봉구": "Dobong-gu",
        "노원구": "Nowon-gu",
        "은평구": "Eunpyeong-gu",
        "서대문구": "Seodaemun-gu",
        "마포구": "Mapo-gu",
        "양천구": "Yangcheon-gu",
        "강서구": "Gangseo-gu",
        "구로구": "Guro-gu",
        "금천구": "Geumcheon-gu",
        "영등포구": "Yeongdeungpo-gu",
        "동작구": "Dongjak-gu",
        "관악구": "Gwanak-gu",
        "서초구": "Seocho-gu",
        "강남구": "Gangnam-gu",
        "송파구": "Songpa-gu",
        "강동구": "Gangdong-gu",
    }

    map_ax.scatter(
        map_df["longitude"],
        map_df["latitude"],
        s=1,
        alpha=0.35
    )

    district_centers = (
        map_df.groupby("district")[["longitude", "latitude"]]
        .mean()
        .reset_index()
    )

    for _, row in district_centers.iterrows():
        korean_name = str(row["district"]).strip()
        english_name = district_names_english.get(
            korean_name, korean_name
        )

        map_ax.text(
            row["longitude"],
            row["latitude"],
            english_name,
            ha="center",
            va="center",
            fontsize=6.5,
            fontfamily="DejaVu Sans",
            fontweight="bold"
        )

def draw_cuisine_chart(category_ax, statistics):
    """Draw a bar chart of the 10 most common cuisines."""
    category_counts = statistics["category_counts"].head(10)

    if not category_counts.empty:
        category_ax.barh(
            category_counts.index[::-1],
            category_counts.values[::-1],
            color=GREEN,
            height=0.68,
        )

    category_ax.set_title("Top 10 cuisines", fontsize=12, fontweight="bold", pad=12, color=DARK_TEXT)
    category_ax.set_xlabel("Restaurants", color=GREY_TEXT, fontsize=9)
    category_ax.tick_params(axis="x", labelsize=8, colors=GREY_TEXT)
    category_ax.tick_params(axis="y", labelsize=8, colors=DARK_TEXT)
    category_ax.grid(axis="x", linestyle="--", alpha=0.25)
    category_ax.set_axisbelow(True)
    category_ax.spines[["top", "right", "left"]].set_visible(False)
    category_ax.spines["bottom"].set_color(LINE)


def open_stats_window():
    """Open a window with summary numbers, a map, and a cuisine chart."""
    try:
        statistics = calculate_statistics(df)
    except Exception as error:
        messagebox.showerror("Statistics didn't load", f"Something went wrong:\n{error}")
        return

    map_df = load_map_points()
    if map_df is None:
        return

    stats_window = ctk.CTkToplevel(root)
    stats_window.title("K-Foodie Statistics")
    stats_window.geometry("1260x850")
    stats_window.minsize(1050, 720)
    stats_window.configure(fg_color=BACKGROUND)
    stats_window.transient(root)

    ctk.CTkLabel(
        stats_window,
        text="Restaurant statistics",
        font=HEADING_FONT,
        text_color=DARK_TEXT,
    ).pack(anchor="w", padx=28, pady=(22, 2))

    ctk.CTkLabel(
        stats_window,
        text="Where the restaurants are, and the cuisines you'll see most.",
        font=SMALL_FONT,
        text_color=GREY_TEXT,
    ).pack(anchor="w", padx=28)

    total = statistics["total_restaurants"]
    mapped_count = len(map_df)
    district_count = map_df["district"].nunique()
    not_on_map = max(total - mapped_count, 0)

    summary_items = [
        ("Restaurants in total", f"{total:,}"),
        ("Shown on the map", f"{mapped_count:,}"),
        ("Districts covered", f"{district_count}"),
        ("Not on the map yet", f"{not_on_map:,}"),
    ]

    summary_row = ctk.CTkFrame(stats_window, fg_color="transparent")
    summary_row.pack(fill="x", padx=22, pady=14)

    for column, (label_text, value_text) in enumerate(summary_items):
        card = ctk.CTkFrame(summary_row, fg_color=WHITE, corner_radius=20)
        card.grid(row=0, column=column, padx=6, sticky="nsew")
        summary_row.columnconfigure(column, weight=1)

        ctk.CTkLabel(
            card,
            text=value_text,
            font=("Georgia", 25, "bold"),
            text_color=DARK_TEXT,
        ).pack(anchor="w", padx=18, pady=(14, 0))

        ctk.CTkLabel(
            card,
            text=label_text,
            font=SMALL_FONT,
            text_color=GREY_TEXT,
        ).pack(anchor="w", padx=18, pady=(2, 14))

    chart_card = ctk.CTkFrame(stats_window, fg_color=WHITE, corner_radius=20)
    chart_card.pack(fill="both", expand=True, padx=22, pady=(0, 12))

    figure = Figure(figsize=(12, 6.1), dpi=100, facecolor=WHITE)
    grid = figure.add_gridspec(1, 2, width_ratios=[1.7, 1], wspace=0.34)
    map_ax = figure.add_subplot(grid[0, 0])
    category_ax = figure.add_subplot(grid[0, 1])

    draw_map(map_ax, map_df)
    draw_cuisine_chart(category_ax, statistics)

    figure.tight_layout(pad=2.4)

    canvas = FigureCanvasTkAgg(figure, master=chart_card)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(10, 0))

    toolbar = NavigationToolbar2Tk(canvas, chart_card, pack_toolbar=False)
    toolbar.update()
    toolbar.pack(side="bottom", fill="x", padx=10, pady=(0, 8))

    ctk.CTkLabel(
        stats_window,
        text=f"Showing {mapped_count:,} restaurants on the map. Drag or scroll to explore.",
        font=SMALL_FONT,
        text_color=GREY_TEXT,
    ).pack(anchor="w", padx=28, pady=(0, 10))

    make_button(
        stats_window,
        "Close",
        stats_window.destroy,
        side="bottom",
        anchor="e",
        padx=22,
        pady=(0, 18),
    )

root = ctk.CTk()
root.title("K-Foodie Explorer")
root.geometry("1320x900")
root.minsize(1080, 760)
root.configure(fg_color=BACKGROUND)

style = ttk.Style()
style.theme_use("clam")
style.configure(
    "Treeview",
    font=("Helvetica", 12),
    rowheight=44,
    background=WHITE,
    fieldbackground=WHITE,
    foreground=DARK_TEXT,
    borderwidth=0,
)
style.configure(
    "Treeview.Heading",
    font=("Helvetica", 11, "bold"),
    background=BEIGE,
    foreground=DARK_TEXT,
    padding=(10, 10),
    relief="flat",
)
style.map("Treeview", background=[("selected", RED)], foreground=[("selected", "#FFFFFF")])
style.map("Treeview.Heading", background=[("active", BEIGE_HOVER)])

header = ctk.CTkFrame(root, fg_color="transparent")
header.pack(fill="x", padx=32, pady=(24, 12))

title_area = ctk.CTkFrame(header, fg_color="transparent")
title_area.pack(side="left", fill="x", expand=True)

ctk.CTkLabel(
    title_area,
    text="K-Foodie Explorer",
    font=TITLE_FONT,
    text_color=DARK_TEXT,
).pack(anchor="w")

ctk.CTkLabel(
    title_area,
    text="Find places to eat across Seoul",
    font=BODY_FONT,
    text_color=GREY_TEXT,
).pack(anchor="w", pady=(2, 0))

make_button(header, "Add restaurant", open_add_window, primary=True, side="right")
make_button(header, "Statistics", open_stats_window, side="right", padx=(0, 10))

body = ctk.CTkFrame(root, fg_color="transparent")
body.pack(fill="both", expand=True, padx=32, pady=(0, 24))
body.columnconfigure(0, weight=3, uniform="column")
body.columnconfigure(1, weight=2, uniform="column")
body.rowconfigure(0, weight=1)

left = ctk.CTkFrame(body, fg_color="transparent")
left.grid(row=0, column=0, sticky="nsew", padx=(0, 18))
left.columnconfigure(0, weight=1)
left.rowconfigure(2, weight=1)

search_card = ctk.CTkFrame(left, fg_color=WHITE, corner_radius=20)
search_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
search_card.columnconfigure(0, weight=1)
search_card.columnconfigure(1, weight=1)

search_entry = ctk.CTkEntry(
    search_card,
    placeholder_text="Search by name, cuisine, or area",
    height=44,
    corner_radius=14,
    fg_color=BACKGROUND,
    border_color=LINE,
    text_color=DARK_TEXT,
    font=BODY_FONT,
)
search_entry.grid(row=0, column=0, columnspan=4, sticky="ew", padx=18, pady=(18, 10))

district_menu = ctk.CTkOptionMenu(
    search_card,
    values=DISTRICTS,
    height=40,
    corner_radius=12,
    fg_color=BACKGROUND,
    button_color=BEIGE,
    button_hover_color=BEIGE_HOVER,
    text_color=DARK_TEXT,
    dropdown_fg_color=WHITE,
    dropdown_text_color=DARK_TEXT,
    font=BODY_FONT,
    dropdown_font=BODY_FONT,
)
district_menu.set("All Districts")
district_menu.grid(row=1, column=0, sticky="ew", padx=(18, 8), pady=(0, 10))

sort_menu = ctk.CTkOptionMenu(
    search_card,
    values=SORT_OPTIONS,
    height=40,
    corner_radius=12,
    fg_color=BACKGROUND,
    button_color=BEIGE,
    button_hover_color=BEIGE_HOVER,
    text_color=DARK_TEXT,
    dropdown_fg_color=WHITE,
    dropdown_text_color=DARK_TEXT,
    font=BODY_FONT,
    dropdown_font=BODY_FONT,
)
sort_menu.set("Default Order")
sort_menu.grid(row=1, column=1, sticky="ew", padx=(0, 8), pady=(0, 10))

ctk.CTkButton(
    search_card,
    text="Search",
    command=run_search,
    fg_color=RED,
    hover_color=RED_HOVER,
    corner_radius=12,
    height=40,
    font=BUTTON_FONT,
).grid(row=1, column=2, padx=(0, 8), pady=(0, 10))

ctk.CTkButton(
    search_card,
    text="Reset",
    command=reset_filters,
    fg_color=BEIGE,
    hover_color=BEIGE_HOVER,
    text_color=DARK_TEXT,
    corner_radius=12,
    height=40,
    font=BUTTON_FONT,
).grid(row=1, column=3, padx=(0, 18), pady=(0, 10))

result_label = ctk.CTkLabel(
    left,
    text="Type something above and hit Search to find restaurants.",
    font=("Helvetica", 13, "bold"),
    text_color=DARK_TEXT,
    anchor="w",
)
result_label.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 8))

table_card = ctk.CTkFrame(left, fg_color=WHITE, corner_radius=20)
table_card.grid(row=2, column=0, sticky="nsew")

table_frame = tk.Frame(table_card, bg=WHITE)
table_frame.pack(fill="both", expand=True, padx=14, pady=14)
table_frame.columnconfigure(0, weight=1)
table_frame.rowconfigure(0, weight=1)

restaurant_table = ttk.Treeview(
    table_frame,
    columns=("name", "category", "address"),
    show="headings",
    selectmode="browse",
)
restaurant_table.heading("name", text="Restaurant", anchor="w")
restaurant_table.heading("category", text="Cuisine", anchor="w")
restaurant_table.heading("address", text="Location", anchor="w")
restaurant_table.column("name", width=260, minwidth=180, anchor="w")
restaurant_table.column("category", width=190, minwidth=120, anchor="w")
restaurant_table.column("address", width=520, minwidth=240, anchor="w")
restaurant_table.tag_configure("even", background=WHITE)
restaurant_table.tag_configure("odd", background=ALT_ROW)

vertical_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=restaurant_table.yview)
horizontal_scrollbar = ttk.Scrollbar(table_frame, orient="horizontal", command=restaurant_table.xview)
restaurant_table.configure(
    yscrollcommand=vertical_scrollbar.set,
    xscrollcommand=horizontal_scrollbar.set,
)

restaurant_table.grid(row=0, column=0, sticky="nsew")
vertical_scrollbar.grid(row=0, column=1, sticky="ns")
horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
restaurant_table.bind("<<TreeviewSelect>>", on_row_selected)

pager = ctk.CTkFrame(left, fg_color="transparent")
pager.grid(row=3, column=0, sticky="ew", pady=(12, 0))

previous_button = make_button(pager, "Previous", go_to_previous_page, side="left")
previous_button.configure(state="disabled")

page_label = ctk.CTkLabel(pager, text="Page 0 of 0", font=BODY_FONT, text_color=GREY_TEXT)
page_label.pack(side="left", expand=True)

next_button = make_button(pager, "Next", go_to_next_page, side="right")
next_button.configure(state="disabled")

details_card = ctk.CTkFrame(body, fg_color=WHITE, corner_radius=24)
details_card.grid(row=0, column=1, sticky="nsew")

details_content = ctk.CTkFrame(details_card, fg_color="transparent")
details_content.pack(fill="both", expand=True, padx=24, pady=24)

detail_name = ctk.CTkLabel(
    details_content,
    text="Click a restaurant to see more",
    font=HEADING_FONT,
    text_color=DARK_TEXT,
    wraplength=380,
    justify="left",
    anchor="w",
)
detail_name.pack(fill="x")

detail_cuisine = ctk.CTkLabel(
    details_content,
    text="Cuisine not listed",
    font=SMALL_FONT,
    text_color=DARK_TEXT,
    fg_color=BEIGE,
    corner_radius=10,
    padx=12,
    pady=4,
)
detail_cuisine.pack(anchor="w", pady=(8, 14))

info_box = ctk.CTkFrame(details_content, fg_color=BACKGROUND, corner_radius=16)
info_box.pack(fill="x")


def make_info_row(parent, title):
    """Make one row in the info box: a small grey title and the value under it."""
    row = ctk.CTkFrame(parent, fg_color="transparent")
    row.pack(fill="x", padx=16, pady=(10, 0))

    ctk.CTkLabel(row, text=title, font=SMALL_FONT, text_color=GREY_TEXT, anchor="w").pack(fill="x")

    value = ctk.CTkLabel(
        row,
        text="Not available",
        font=BODY_FONT,
        text_color=DARK_TEXT,
        anchor="w",
        justify="left",
        wraplength=340,
    )
    value.pack(fill="x", pady=(2, 10))
    return value


address_value = make_info_row(info_box, "Location")
phone_value = make_info_row(info_box, "Phone")
hours_value = make_info_row(info_box, "Opening hours")
menu_value = make_info_row(info_box, "Representative menu")

root.bind("<Return>", lambda event: run_search())
root.bind("<Control-f>", lambda event: search_entry.focus_set())
root.bind("<Escape>", lambda event: reset_filters())

run_search()
search_entry.focus_set()

root.mainloop()
