# K-Foodie Explorer

K-Foodie Explorer is a Python desktop programm for searching and exploring Seoul restaurant records. It keeps the original CustomTkinter interface, restaurant search and filtering, paginated table, restaurant details panel, add-restaurant workflow, statistics window, charts, and coordinate map.

## Requirements

- Python 3.10 or newer
- A working Tk installation. On Ubuntu/Debian, install the operating-system package `python3-tk` if `tkinter` is not available.
- Python packages listed in `requirements.txt`

The ZIP intentionally does **not** include a virtual environment. The original `.venv` was created on macOS and contained absolute paths to the original computer, so it was not portable.

## Setup

From this project directory:

```bash
python3 -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

On Ubuntu/Debian, install Tk before creating or using the environment if necessary:

```bash
sudo apt-get install python3-tk
```

## Run the application

Run from any working directory with:

```bash
python /path/to/K-Foodie-Explorer/main.py
```

The program loads `data/restaurants_integrated.csv` using a path relative to the source files, so it does not depend on the terminal's current directory.

## Regenerate map data

`data/restaurants_map.csv` is included as a prepared dataset used by the statistics window. To rebuild it from the supplied source data:

```bash
python prepare_map_data.py
```

The script matches the integrated records to the government source coordinates, converts EPSG:2097 coordinates to WGS84 latitude/longitude, excludes ambiguous or unmatched records, and writes UTF-8 CSV output. It does not call an AI service.

## Regenerate reports

```bash
python report_generator.py
```

This refreshes the text report and chart images in `reports/` from the current integrated and map datasets. The map annotations in the desktop statistics view use the original Korean district names (for example, `강남구` and `종로구`).

## Data files

- `data/restaurants_integrated.csv` — primary application dataset, UTF-8 with BOM.
- `data/restaurants_map.csv` — prepared map coordinates, UTF-8 with BOM.
- `data/restaurants_raw.csv` — supplied Seoul government source data, CP949 encoded.
- `data/seoul_tourism_restaurants.csv` — supplied tourism restaurant data, CP949 encoded.
- `data/restaurants_verified_english.csv` — supplied verified English-information subset.
- `data/archive/` — supplied intermediate and comparison datasets retained for provenance and reproducibility.
- `reports/` — supplied/generated statistics reports and charts.

The primary dataset is Seoul-only and is not a nationwide restaurant database. It contains no complete ratings dataset, and menu, opening-hour, website, and phone availability varies by record. The application does not infer missing values.

## Verification

Run the included validation script from the project directory:

```bash
python validate_project.py
```

It checks Python syntax, required CSV headers and encodings, row counts, required fields, map coordinate bounds, district labels, and whether the generated report totals agree with the current data. It does not launch the GUI, because GUI launch requires a display and a local Tk installation.

The `test_osm.py` file from the source ZIP was not part of the application workflow: it performs an external OpenStreetMap/Overpass request and is not required to run K-Foodie Explorer. It is excluded from this final submission to keep the project self-contained and deterministic.

## Project files

- `main.py` — desktop GUI.
- `filters.py` — loading, searching, district filtering, formatting, and sorting.
- `data_manager.py` — duplicate checking and the add-restaurant workflow.
- `prepare_map_data.py` — reproducible coordinate matching and conversion.
- `report_generator.py` — statistics and chart generation.
- `validate_project.py` — offline submission checks.
- `requirements.txt` — runtime dependencies.
