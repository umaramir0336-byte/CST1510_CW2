"""
frames_loader.py - turn the raw Frames JSON file into one clean table.

Flow:  load_raw()  ->  to_dialogues()  ->  to_table()  ->  clean()  ->  save_csv()
run() does all five in order and keeps a small report of what was dropped and why.
"""

import gzip
import json
from pathlib import Path

import pandas as pd
import requests

from app_model.dialogue import Dialogue

# Values outside these ranges are typing mistakes or jokes in the raw data
# (e.g. n_adults "12339", a budget of "0.0042") and are set to missing.
VALID_RANGES = {
    "budget": (100, 100000),
    "n_adults": (1, 20),
    "last_offer_price": (1, 100000),
    "user_rating": (1, 5),
}


class FramesLoader:
    """Loads the Frames data set from a local file (or a URL) and tidies it."""

    def __init__(self, source_path, url=None):
        self.source_path = Path(source_path)
        self.url = url                    # optional: where to download the file if it is missing
        self.raw = []                     # the list of raw dialogue dictionaries
        self.dialogues = []               # the same data as Dialogue objects
        self.report = {}                  # counts of what happened, shown to the user

    # ---- 1. get the raw data -----------------------------------------------------

    def load_raw(self):
        """Read the JSON file (.json or .json.gz). Download it first if it is missing."""
        if not self.source_path.exists():
            if not self.url:
                raise FileNotFoundError(f"{self.source_path} not found and no download URL was given.")
            self.download()
        opener = gzip.open if self.source_path.suffix == ".gz" else open
        with opener(self.source_path, "rt", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, list):
            raise ValueError("Expected a list of dialogues at the top of the file.")
        self.raw = data
        self.report["raw_dialogues"] = len(data)
        return data

    def download(self):
        """Save the file from self.url to self.source_path."""
        response = requests.get(self.url, timeout=30)
        response.raise_for_status()                    # 404 / 500 become an error here
        self.source_path.parent.mkdir(parents=True, exist_ok=True)
        self.source_path.write_bytes(response.content)

    # ---- 2. raw dictionaries -> Dialogue objects ----------------------------------------

    def to_dialogues(self):
        """Make one Dialogue per raw entry. Broken entries are skipped and counted."""
        self.dialogues = []
        skipped = 0
        for item in self.raw:
            try:
                self.dialogues.append(Dialogue(item))
            except ValueError:
                skipped += 1
        self.report["skipped_broken"] = skipped
        return self.dialogues

    # ---- 3. objects -> table -----------------------------------------------------------

    def to_table(self):
        return pd.DataFrame([dialogue.to_row() for dialogue in self.dialogues])

    # ---- 4. clean the table ------------------------------------------------------------

    def clean(self, df):
        """Fix types and remove bad rows."""
        before = len(df)
        df = df.drop_duplicates(subset="dialogue_id")
        self.report["duplicates_removed"] = before - len(df)

        before = len(df)
        df = df.dropna(subset=["destination"])        # a trip with no destination is no use
        self.report["no_destination_removed"] = before - len(df)

        for column in ["origin", "destination", "start_date"]:
            df[column] = df[column].fillna("Unknown").astype(str).str.strip().str.title()

        # numbers outside a sensible range become missing rather than wrong
        out_of_range = 0
        for column, (low, high) in VALID_RANGES.items():
            df[column] = pd.to_numeric(df[column], errors="coerce")
            bad = df[column].notna() & ~df[column].between(low, high)
            out_of_range += int(bad.sum())
            df.loc[bad, column] = None
        self.report["out_of_range_set_missing"] = out_of_range
        df["n_adults"] = df["n_adults"].astype("Int64")       # whole numbers that may be missing

        self.report["clean_rows"] = len(df)
        self.report["missing_budget"] = int(df["budget"].isna().sum())
        return df.reset_index(drop=True)

    # ---- 5. save -----------------------------------------------------------------

    @staticmethod
    def save_csv(df, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(path, index=False)

    def run(self):
        """All the steps in order. Returns the clean table."""
        self.load_raw()
        self.to_dialogues()
        return self.clean(self.to_table())
