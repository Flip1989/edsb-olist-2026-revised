"""Paths and settings of the `src` pipeline, in ONE place.

Every file of the pipeline imports what it needs from here, so a path or a
setting is never typed by hand in two places. (`check_data.py` is run on its
own, with the Run button, so it finds the data by itself.)

The prediction moment is ORDER APPROVAL. The model may only use information
known at `order_approved_at`. Fields recorded later (carrier hand-off,
customer delivery, reviews) and `order_status` must never be used as
predictors; `order_status` is used only to select the population.

Attributes:
    PROJECT (Path): The project folder, the one that holds `src` and `data`.
    RAW (Path): The folder with the nine Olist CSV files, as received. Read only.
    INTERIM (Path): Half-way files made while cleaning.
    PROCESSED (Path): Clean tables made by the code.
    MODELS (Path): Trained models made by the code.
    GENERATED (Path): Reports and charts made by the code.
    RAW_FILES (dict[str, str]): Short table name -> CSV file name in `RAW`.
    SEED (int): The random seed for the whole project, so results can be reproduced.
"""

import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]


def load_env(path=PROJECT / ".env"):
    """Read settings from a `.env` file into the environment variables.

    Each line of the file looks like `NAME=value`. Lines that start with `#`
    and lines without `=` are skipped. A variable that already exists in the
    environment is NOT replaced, so a value set in the terminal wins.
    (Same function as in the class 3 practice project.)

    Args:
        path (Path): The file to read. If it does not exist, nothing happens.

    Returns:
        None. The values are stored in `os.environ`.
    """
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                name, value = line.split("=", 1)
                os.environ.setdefault(name.strip(), value.strip())


load_env()

RAW = PROJECT / "data" / "raw"
INTERIM = PROJECT / "data" / "interim"
PROCESSED = PROJECT / "data" / "processed"
MODELS = PROJECT / "models"
GENERATED = PROJECT / "reports" / "generated"

RAW_FILES = {
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

SEED = 42
