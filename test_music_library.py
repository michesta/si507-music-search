"""Check catalog ingestion and compare both search modes with independent oracles."""

import csv
from io import StringIO
from itertools import product
from zipfile import ZipFile

import pytest

from catalog import Track, load_tracks
from search import NameIndex, name_key, scan_prefix


def build_index(names, attribute="title"):
    tracks = {index: Track(index, name, "Artist", "Rock")
              for index, name in enumerate(names, start=1)}
    return NameIndex(tracks, attribute)


def test_prefix_matches_scan():
    names = ["Ａlpha", "alpha", "Alpine", "Palmer", "Beta Alpha"]
    names += [f"al numbered {i:02d}" for i in range(15)]
    index = build_index(reversed(names))
    for query in ("  AL  ", "alpha", "al numbered", "pal", "bet", "zzz", "", " "):
        assert index.prefix(query) == scan_prefix(index.keys, query)
    assert index.prefix("alpha") == ("alpha",)
    assert len(index.track_ids["alpha"]) == 2
    assert len(index.prefix("al")) == 10
    assert index.prefix("beta") == ("beta alpha",)


def test_prefix_does_not_enumerate_catalog():
    class ForbidIteration:
        def __iter__(self):
            pytest.fail("Autocomplete scanned the complete catalog.")

    index = build_index(["Aaron", "Aaron Ross", "Zoo"])
    index.keys = ForbidIteration()
    assert index.prefix("AAR") == ("aaron", "aaron ross")
    assert index.prefix("not found") == ()


def edit_distance(left, right):
    """Independent full-matrix reference implementation for test inputs."""
    matrix = [[i + j if i == 0 or j == 0 else 0 for j in range(len(right) + 1)]
              for i in range(len(left) + 1)]
    for i, a in enumerate(left, 1):
        for j, b in enumerate(right, 1):
            matrix[i][j] = min(matrix[i - 1][j] + 1, matrix[i][j - 1] + 1,
                               matrix[i - 1][j - 1] + (a != b))
    return matrix[-1][-1]


@pytest.mark.parametrize("distance", [1, 2])
def test_fuzzy_matches_full_matrix(distance):
    names = ["Aaron", "Aron", "Aarons", "Aarom", "Aaxon", "Plainly different"]
    names += ["".join(letters) for size in (2, 3, 4)
              for letters in product("abc", repeat=size)]
    index = build_index(names)
    for query in ("  AARON ", "abc", "baa", "xyz", "aax", "acba"):
        expected = sorted((edit_distance(name_key(query), key), key) for key in index.keys)
        assert index.fuzzy(query, distance) == tuple(
            (cost, key) for cost, key in expected if cost <= distance
        )[:10]


def test_fuzzy_validation_and_short_queries():
    index = build_index(["Cat", "Café"])
    assert index.fuzzy("ca") == ()
    assert index.fuzzy("a" * 41) == ()
    assert index.fuzzy("cafe") == ((1, "café"),)
    with pytest.raises(ValueError):
        index.fuzzy("cat", 3)


def test_artist_postings_are_sorted_without_dropping_tracks():
    tracks = {4: Track(4, "Second", "AARON", "Rock"),
              1: Track(1, "First", "Aaron", "Rock")}
    index = NameIndex(tracks, "artist")
    assert index.prefix("aar") == ("aaron",)
    assert index.track_ids["aaron"] == (1, 4)
    assert index.labels["aaron"] == "Aaron"


def make_archive(tmp_path, rows):
    path = tmp_path / "metadata.zip"
    output = StringIO()
    writer = csv.writer(output)
    writer.writerows([
        ["", "artist", "track", "track"],
        ["", "name", "genre_top", "title"],
        ["track_id", "", "", ""],
        *rows,
    ])
    with ZipFile(path, "w") as archive:
        archive.writestr("fma_metadata/tracks.csv", output.getvalue())
    return path


def test_load_catalog(tmp_path):
    path = make_archive(tmp_path, [[2, " Café ", "", "Song, Part I"], [3, "", "Rock", "Other"]])
    assert load_tracks(path) == {2: Track(2, "Song, Part I", "Café", "Unspecified")}


def test_reject_duplicate_track_id(tmp_path):
    path = make_archive(tmp_path, [[2, "Artist", "Rock", "Song"], [2, "Artist", "Pop", "Other"]])
    with pytest.raises(ValueError, match="Duplicate track ID"):
        load_tracks(path)
