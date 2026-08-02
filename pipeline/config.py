"""
Config for the W&G Baird sales analytics pipeline.
"""

from pathlib import Path

# 1Paths
DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "sample_data.xlsx"
SHEET_NAME = "Master Plain (Anon)"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"

# Wizard-related confg
DEDUP_FIELDS = ["Product Type", "Industry", "Work Type", "Rep", "Region"]
#merge decision path
MERGE_DECISIONS_PATH = Path(__file__).resolve().parent.parent / "data" / "category_merge_decisions.json"

# Product Type normalisation
PRODUCT_TYPE_MERGES = {
    "Books/Educational Books": "Educational Books",            
    "Certficates": "Certificates",                              
    "Miscellaneous-ask advice": "Miscellaneous -ask advice",    
}
PRODUCT_TYPE_UNSPECIFIED = "Unspecified"  

BUILTIN_MERGES = {
    "Product Type": PRODUCT_TYPE_MERGES,
    "Industry": {},
    "Work Type": {},
    "Rep": {},
    "Region": {},
}
# general label for missing values
CATEGORICAL_UNSPECIFIED_LABEL = "Unspecified"

# binding Type recode (blank binding type is considered outsourced)
BINDING_TYPE_BLANK_LABEL = "Outsourced / Non In-House Finished"

# --- Column rename (typo fix only)
COLUMN_RENAMES = {
    "Puchases": "Purchases",
}

# Currency
# The dataset mixes Stg and Euro cash values. Two views are built, deliberately, rather than picking one:

CURRENCY_COL = "Currency"
FX_GBP_PER_EUR = 1 / 1.1708  # -> EUR amount * this = GBP equivalent
FX_RATE_NOTE = (
    "1 EUR = {:.4f} GBP (snapshot rate, 25 Jul 2026, eurochange.co.uk). "
    "Applied as a single fixed rate across the whole date range -- a "
    "simplification, not a date-matched historical conversion."
).format(FX_GBP_PER_EUR)


# Schema validation
REQUIRED_COLUMNS = [
    "Title", "CustomerID", "Customer Name", "Job Status", "SalesIn", "SalesOut",
    "Ship date", "Quantity", "Sell Price", "Mup%", "VA Amount", "Purchases",
    "AmtInv", "Rep", "Region", "Industry", "Work Type", "Product Type",
    "Binding Type", "Currency",
]

RECOGNISED_CURRENCIES = {"stg", "euro"}

# Job Status 
CLOSED_STATUS = "z-Closed"