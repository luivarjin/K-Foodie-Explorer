import pandas as pd
from collections import defaultdict
from pathlib import Path
from pyproj import Transformer

BASE_DIR = Path(__file__).resolve().parent
RAW_PATH = BASE_DIR / "data" / "restaurants_raw.csv"
APP_PATH = BASE_DIR / "data" / "restaurants_integrated.csv"
OUTPUT_PATH = BASE_DIR / "data" / "restaurants_map.csv"

SEOUL_DISTRICTS = {
    "강남구", "강동구", "강북구", "강서구", "관악구",
    "광진구", "구로구", "금천구", "노원구", "도봉구",
    "동대문구", "동작구", "마포구", "서대문구", "서초구",
    "성동구", "성북구", "송파구", "양천구", "영등포구",
    "용산구", "은평구", "종로구", "중구", "중랑구"
}

def normalize(value):
    return "".join(str(value).split()).casefold()

print("1. Loading original government data...")

raw = pd.read_csv(
    RAW_PATH,
    usecols=[
        "사업장명", "지번주소", "도로명주소",
        "좌표정보(X)", "좌표정보(Y)"
    ],
    dtype=str,
    encoding="cp949",
    encoding_errors="replace"
).fillna("")

raw["x"] = pd.to_numeric(raw["좌표정보(X)"], errors="coerce")
raw["y"] = pd.to_numeric(raw["좌표정보(Y)"], errors="coerce")

raw = raw[
    raw["x"].notna()
    & raw["y"].notna()
    & (raw["x"] != 0)
    & (raw["y"] != 0)
].copy()
raw = raw[["사업장명", "지번주소", "도로명주소", "x", "y"]]

print("2. Building coordinate lookup...")

coordinate_lookup = defaultdict(set)

for row in raw.itertuples(index=False):
    name = normalize(row[0])
    lot = normalize(row[1])
    road = normalize(row[2])
    coordinate = (row[3], row[4])

    if not name:
        continue

    if lot:
        coordinate_lookup[name + "|" + lot].add(coordinate)

    if road:
        coordinate_lookup[name + "|" + road].add(coordinate)

print("3. Loading application database...")

app = pd.read_csv(
    APP_PATH,
    dtype=str,
    encoding="utf-8-sig"
).fillna("")

results = []
ambiguous = 0
missing = 0

print("4. Matching restaurants...")

for row in app.itertuples(index=False):
    name = normalize(row.restaurant_name)
    road = normalize(row.road_address)
    lot = normalize(row.lot_address)

    candidates = set()

    if road:
        candidates.update(
            coordinate_lookup.get(name + "|" + road, set())
        )

    if lot:
        candidates.update(
            coordinate_lookup.get(name + "|" + lot, set())
        )

    if len(candidates) == 0:
        missing += 1
        continue

    if len(candidates) > 1:
        ambiguous += 1
        continue

    x, y = next(iter(candidates))

    address = str(row.display_address)
    district = ""

    for gu in SEOUL_DISTRICTS:
        if gu in address or gu in str(row.road_address) or gu in str(row.lot_address):
            district = gu
            break

    if not district:
        continue

    results.append({
        "restaurant_name": row.restaurant_name,
        "english_name": row.english_name,
        "category": row.category,
        "district": district,
        "display_address": address,
        "x": x,
        "y": y
    })

print("5. Converting coordinates to latitude and longitude...")

transformer = Transformer.from_crs(
    "EPSG:2097",
    "EPSG:4326",
    always_xy=True
)

map_df = pd.DataFrame(results)

if not map_df.empty:
    lon, lat = transformer.transform(
        map_df["x"].to_numpy(),
        map_df["y"].to_numpy()
    )

    map_df["longitude"] = lon
    map_df["latitude"] = lat

    map_df.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8-sig"
    )

print("\n--- MAP DATA REPORT ---")
print("Application restaurants:", len(app))
print("Safe matched records:", len(map_df))
print("Ambiguous records:", ambiguous)
print("Missing coordinate matches:", missing)
print("Excluded outside Seoul:", len(app) - len(map_df) - ambiguous - missing)
print("Output:", OUTPUT_PATH)
