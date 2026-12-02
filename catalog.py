"""Load and validate the Free Music Archive track catalog."""

import csv
from dataclasses import dataclass
from io import TextIOWrapper
from zipfile import ZipFile


@dataclass(frozen=True, slots=True)
class Track:
    """A single FMA recording with a positive ID and nonblank title and artist."""

    track_id: int
    title: str
    artist: str
    genre: str

    def __post_init__(self):
        if self.track_id <= 0 or not self.title.strip() or not self.artist.strip():
            raise ValueError("A track needs a positive ID, title, and artist.")


def load_tracks(path):
    """Return tracks by ID from the official metadata ZIP."""
    tracks = {}
    with ZipFile(path) as archive:
        with archive.open("fma_metadata/tracks.csv") as member:
            with TextIOWrapper(member, encoding="utf-8", newline="") as stream:
                rows = csv.reader(stream)
                groups = next(rows, [])
                fields = next(rows, [])
                columns = list(zip(groups, fields))
                try:
                    title = columns.index(("track", "title"))
                    artist = columns.index(("artist", "name"))
                    genre = columns.index(("track", "genre_top"))
                except ValueError as error:
                    raise ValueError("Missing required FMA metadata columns.") from error
                if next(rows, [])[:1] != ["track_id"]:
                    raise ValueError("Missing FMA track ID header.")
                last_column = max(title, artist, genre)
                for row in rows:
                    if len(row) <= last_column:
                        raise ValueError("Incomplete FMA metadata row.")
                    if not row[title].strip() or not row[artist].strip():
                        continue
                    track = Track(int(row[0]), row[title].strip(), row[artist].strip(),
                                  row[genre].strip() or "Unspecified")
                    if track.track_id in tracks:
                        raise ValueError(f"Duplicate track ID: {track.track_id}")
                    tracks[track.track_id] = track
    return tracks
