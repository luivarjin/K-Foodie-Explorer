
import pandas as pd
from pathlib import Path

from filters import load_restaurants

DATA_PATH = Path(__file__).resolve().parent / "data" / "restaurants_integrated.csv"


def save_restaurants(df):
    """Save the restaurant database to CSV."""

    df.to_csv(DATA_PATH, index=False, encoding="utf-8-sig")


def add_restaurant(
    name,
    category,
    road_address,
    english_name="",
    english_category="",
    english_address=""
):
    """Add a restaurant after checking for duplicates."""

    # Clean user input
    name = name.strip()
    category = category.strip()
    road_address = road_address.strip()

    # Validate required fields
    if not name:
        raise ValueError("Restaurant name is required.")

    if not category:
        raise ValueError("Cuisine category is required.")

    if not road_address:
        raise ValueError("Street address is required.")

    # Load existing database
    df = load_restaurants()

    # Normalize text for duplicate comparison
    existing_names = (
        df["restaurant_name"]
        .fillna("")
        .str.strip()
        .str.casefold()
    )

    existing_addresses = (
        df["road_address"]
        .fillna("")
        .str.strip()
        .str.casefold()
    )

    new_name = name.casefold()
    new_address = road_address.casefold()

    # Check whether both name and address already exist
    duplicate = (
        (existing_names == new_name)
        & (existing_addresses == new_address)
    )

    if duplicate.any():
        raise ValueError(
            "This restaurant already exists in the database."
        )

    # Create a new empty row with the existing database columns
    new_restaurant = {
        column: ""
        for column in df.columns
    }

    # Fill in restaurant information
    new_restaurant.update({
        "restaurant_name": name,
        "category": category,
        "road_address": road_address,
        "display_address": road_address,
        "english_name": english_name.strip(),
        "english_category": english_category.strip(),
        "english_address": english_address.strip(),
        "business_status": "User Added",
        "english_name_source": "User Added"
    })

    # Add new row
    new_row = pd.DataFrame([new_restaurant])

    updated_df = pd.concat(
        [df, new_row],
        ignore_index=True
    )

    # Save updated database
    save_restaurants(updated_df)

    return updated_df
