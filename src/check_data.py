"""A first look at the raw data: are the nine Olist files there, and how big are they?

Run it with the Run Python File button (the triangle, top right), or from the
project folder with:

    python src/check_data.py

This file is made to be run on its own with that button, so it does not use
`from src.config ...` (run that way, Python would look for `src` inside the
`src` folder and fail). It finds the data by itself.
"""

from pathlib import Path

import pandas as pd

# The project folder is one level above this file's folder (src/).
PROJECT = Path(__file__).resolve().parent.parent
RAW = PROJECT / "data" / "raw"

FILES = [
    "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_customers_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "olist_geolocation_dataset.csv",
    "product_category_name_translation.csv",
]


def check_data(raw=RAW, files=FILES):
    """Print the number of rows and columns of each raw file.

    Args:
        raw (Path): The folder with the raw CSV files.
        files (list[str]): The file names expected in that folder.

    Raises:
        SystemExit: If any file is missing, with a message saying which and where to put it.
    """
    missing = [name for name in files if not (raw / name).exists()]
    if missing:
        raise SystemExit(
            f"Missing in {raw}:\n  " + "\n  ".join(missing)
            + "\nDownload the Olist data set (see references/README.md) into data/raw/"
        )

    for name in files:
        df = pd.read_csv(raw / name)
        print(f"{name:<42} {len(df):>9,} rows  {len(df.columns):>3} columns")


if __name__ == "__main__":
    check_data()
