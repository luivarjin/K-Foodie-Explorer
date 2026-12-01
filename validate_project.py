from __future__ import annotations

import ast
import csv
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
REPORT = ROOT / "reports" / "Food_Report.txt"
EXPECTED_DISTRICTS = {
    "강남구", "강동구", "강북구", "강서구", "관악구", "광진구", "구로구",
    "금천구", "노원구", "도봉구", "동대문구", "동작구", "마포구", "서대문구",
    "서초구", "성동구", "성북구", "송파구", "양천구", "영등포구", "용산구",
    "은평구", "종로구", "중구", "중랑구",
}


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)
    print(f"OK: {message}")


def csv_header(path: Path, encoding: str = "utf-8-sig") -> list[str]:
    with path.open("r", encoding=encoding, newline="") as handle:
        return next(csv.reader(handle))


def main() -> None:
    for source in ("main.py", "filters.py", "data_manager.py", "prepare_map_data.py", "report_generator.py"):
        ast.parse((ROOT / source).read_text(encoding="utf-8"), filename=source)
    print("OK: Python source parses successfully")

    integrated_path = DATA / "restaurants_integrated.csv"
    map_path = DATA / "restaurants_map.csv"
    integrated = pd.read_csv(integrated_path, dtype=str, encoding="utf-8-sig").fillna("")
    mapped = pd.read_csv(map_path, dtype=str, encoding="utf-8-sig").fillna("")

    required = {
        "restaurant_name", "category", "road_address", "display_address",
        "english_name", "phone", "opening_hours", "representative_menu", "website",
    }
    check(required.issubset(integrated.columns), "integrated CSV has all application columns")
    check({"restaurant_name", "category", "district", "longitude", "latitude"}.issubset(mapped.columns), "map CSV has required coordinate columns")
    check(len(integrated) == 120077, f"integrated dataset has {len(integrated):,} records")
    check(len(mapped) == 109220, f"map dataset has {len(mapped):,} records")
    check(integrated["restaurant_name"].str.strip().ne("").all(), "integrated restaurant names are non-blank")
    check(integrated["display_address"].str.strip().ne("").all(), "integrated display addresses are non-blank")
    check(mapped["district"].isin(EXPECTED_DISTRICTS).all(), "map districts are Seoul district labels")

    coordinates = mapped[["longitude", "latitude"]].apply(pd.to_numeric, errors="coerce")
    check(coordinates.notna().all().all(), "all map coordinates are numeric")
    check(coordinates["longitude"].between(126.70, 127.22).all(), "all longitudes are within the Seoul validation bounds")
    check(coordinates["latitude"].between(37.40, 37.72).all(), "all latitudes are within the Seoul validation bounds")

    address_districts = integrated["display_address"].str.extract(r"([가-힣]+구)", expand=False)
    check(int(address_districts.notna().sum()) == 120076, "recognized address district count matches the dataset")
    check(int(integrated["phone"].str.strip().ne("").sum()) == 41528, "phone figure matches the dataset")
    check(int(integrated["english_name"].str.strip().ne("").sum()) == 120076, "English-name figure matches the dataset")

    check(REPORT.is_file(), "statistics report exists")
    report_text = REPORT.read_text(encoding="utf-8")
    check("Total restaurant records: 120,077" in report_text, "report total matches the dataset")
    check("Restaurants shown on the map: 109,220" in report_text, "report map total matches the dataset")
    print("Validation complete.")


if __name__ == "__main__":
    main()
