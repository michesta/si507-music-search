"""Count tracks in the official Free Music Archive metadata ZIP."""

import argparse
import csv
from io import TextIOWrapper
from zipfile import ZipFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", help="path to fma_metadata.zip")
    args = parser.parse_args()

    with ZipFile(args.archive) as archive:
        with archive.open("fma_metadata/tracks.csv") as member:
            with TextIOWrapper(member, encoding="utf-8", newline="") as stream:
                rows = csv.reader(stream)
                groups = next(rows)
                fields = next(rows)
                columns = list(zip(groups, fields))
                if ("track", "title") not in columns or ("artist", "name") not in columns:
                    parser.error("FMA CSV is missing the expected track and artist fields")
                if next(rows)[0] != "track_id":
                    parser.error("FMA CSV is missing its track ID header")
                count = sum(1 for row in rows if row and row[0].isdigit())

    print(f"Loaded {count:,} FMA track records.")


if __name__ == "__main__":
    main()
