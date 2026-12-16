"""
fetch_data.py - read the Microsoft Frames data set and save one clean table.

Input:  DATA/frames.json (or a compressed DATA/frames.json.gz), downloaded from Microsoft Research.
        The Microsoft licence does not allow sharing the data set, so it is NOT in the GitHub
        repository (see .gitignore). Download it yourself and put it in the DATA folder.
Output: DATA/dialogues.csv   (one row per conversation, only the derived numbers)

Run it:  python fetch_data.py
"""

from pathlib import Path

from app_model.frames_loader import FramesLoader

DATA_FOLDER = Path(__file__).parent / "DATA"
SOURCE = DATA_FOLDER / "frames.json"
if not SOURCE.exists() and (DATA_FOLDER / "frames.json.gz").exists():
    SOURCE = DATA_FOLDER / "frames.json.gz"
OUTPUT = DATA_FOLDER / "dialogues.csv"

# Optional: a direct download link for the file. Used only if the file above is missing.
DOWNLOAD_URL = None


if __name__ == "__main__":
    loader = FramesLoader(SOURCE, url=DOWNLOAD_URL)
    try:
        table = loader.run()
    except (FileNotFoundError, ValueError) as error:
        print("Could not load the data:", error)
    else:
        FramesLoader.save_csv(table, OUTPUT)
        print(table.head())
        print("\nReport:")
        for key, value in loader.report.items():
            print(f"  {key}: {value}")
        print(f"\nSaved {len(table)} rows to {OUTPUT}")
