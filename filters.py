
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "restaurants_integrated.csv"

def format_address(address):
    """Format romanized Seoul addresses for display."""

    if not address:
        return ""

    words = str(address).split()

    replacements = {
        "seoulteukbyeolsi": "Seoul",
        "jongrogu": "Jongno-gu",
        "junggu": "Jung-gu",
        "yongsangu": "Yongsan-gu",
        "seongdonggu": "Seongdong-gu",
        "gwangjingu": "Gwangjin-gu",
        "dongdaemungu": "Dongdaemun-gu",
        "jungranggu": "Jungnang-gu",
        "seongbukgu": "Seongbuk-gu",
        "gangbukgu": "Gangbuk-gu",
        "dobonggu": "Dobong-gu",
        "nowongu": "Nowon-gu",
        "eunpyeonggu": "Eunpyeong-gu",
        "seodaemungu": "Seodaemun-gu",
        "mapogu": "Mapo-gu",
        "yangcheongu": "Yangcheon-gu",
        "gangseogu": "Gangseo-gu",
        "gurogu": "Guro-gu",
        "geumcheongu": "Geumcheon-gu",
        "yeongdeungpogu": "Yeongdeungpo-gu",
        "dongjakgu": "Dongjak-gu",
        "gwanakgu": "Gwanak-gu",
        "seochogu": "Seocho-gu",
        "gangnamgu": "Gangnam-gu",
        "songpagu": "Songpa-gu",
        "gangdonggu": "Gangdong-gu"
    }

    formatted_words = []

    for word in words:
        replacement = replacements.get(word.lower())

        if replacement:
            formatted_words.append(replacement)
        else:
            formatted_words.append(word.capitalize())

    return " ".join(formatted_words)


def format_name(name):
    """Capitalize romanized restaurant names for display."""

    if not name:
        return ""

    return str(name).strip().title()


def format_category(category):
    """Format cuisine names for display."""

    if not category:
        return ""

    return str(category).strip().title()

DISTRICTS = {
    "Jongno-gu": "종로구",
    "Jung-gu": "중구",
    "Yongsan-gu": "용산구",
    "Seongdong-gu": "성동구",
    "Gwangjin-gu": "광진구",
    "Dongdaemun-gu": "동대문구",
    "Jungnang-gu": "중랑구",
    "Seongbuk-gu": "성북구",
    "Gangbuk-gu": "강북구",
    "Dobong-gu": "도봉구",
    "Nowon-gu": "노원구",
    "Eunpyeong-gu": "은평구",
    "Seodaemun-gu": "서대문구",
    "Mapo-gu": "마포구",
    "Yangcheon-gu": "양천구",
    "Gangseo-gu": "강서구",
    "Guro-gu": "구로구",
    "Geumcheon-gu": "금천구",
    "Yeongdeungpo-gu": "영등포구",
    "Dongjak-gu": "동작구",
    "Gwanak-gu": "관악구",
    "Seocho-gu": "서초구",
    "Gangnam-gu": "강남구",
    "Songpa-gu": "송파구",
    "Gangdong-gu": "강동구"
}

def load_restaurants():
    """Load the integrated restaurant database."""

    if not DATA_PATH.is_file():
        raise FileNotFoundError(
            f"Main restaurant database not found: {DATA_PATH}"
        )

    return pd.read_csv(DATA_PATH, dtype=str).fillna("")

def search_restaurants(df, keyword):
    """Search restaurants by Korean or English name, cuisine, or address."""

    keyword = str(keyword).strip()

    if not keyword:
        return df.copy()

    keyword = " ".join(keyword.split())

    search_columns = [
        "restaurant_name",
        "english_name",
        "category",
        "english_category",
        "road_address",
        "lot_address",
        "display_address",
        "english_address"
    ]

    matching_rows = pd.Series(False, index=df.index)

    for column in search_columns:

        if column in df.columns:

            values = (
                df[column]
                .fillna("")
                .astype(str)
                .str.replace(r"\s+", " ", regex=True)
                .str.strip()
            )

            matching_rows |= values.str.contains(
                keyword,
                case=False,
                regex=False,
                na=False
            )

    return df[matching_rows].copy()

def filter_by_district(df, district):
    """Filter restaurants by English or Korean Seoul district name."""

    district = str(district).strip()

    if not district:
        return df.copy()

    korean_district = DISTRICTS.get(
        district,
        DISTRICTS.get(district.title(), district)
    )

    address_columns = [
        "display_address",
        "road_address",
        "lot_address",
        "english_address"
    ]

    matching_rows = pd.Series(False, index=df.index)

    for column in address_columns:

        if column in df.columns:

            matching_rows |= df[column].astype(str).str.contains(
                district,
                case=False,
                regex=False,
                na=False
            )

            if korean_district != district:

                matching_rows |= df[column].astype(str).str.contains(
                    korean_district,
                    case=False,
                    regex=False,
                    na=False
                )

    return df[matching_rows].copy()

def sort_restaurants(df, sort_option):
    """Sort restaurants by name, cuisine, or location."""

    sort_columns = {
        "Restaurant Name (A-Z)": "english_name",
        "Cuisine (A-Z)": "english_category",
        "Location (A-Z)": "english_address"
    }

    column = sort_columns.get(sort_option)

    if not column or column not in df.columns:
        return df.copy()

    return df.sort_values(
        by=column,
        key=lambda values: values.str.casefold(),
        na_position="last"
    ).copy()
