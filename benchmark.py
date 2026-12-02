"""Measure catalog scale and compare identical prefix-query results."""

import argparse
from statistics import median
from time import perf_counter
from timeit import repeat

from catalog import load_tracks
from search import MAX_SUGGESTIONS, NameIndex, name_key, scan_prefix


def scan_fuzzy(keys, query, max_distance):
    """Compare whole names individually, skipping impossible lengths."""
    matches = []
    initial = list(range(len(query) + 1))
    for key in keys:
        if abs(len(key) - len(query)) > max_distance:
            continue
        row = initial
        for depth, character in enumerate(key, start=1):
            previous = row
            row = [depth]
            for column, target in enumerate(query, start=1):
                row.append(min(row[-1] + 1, previous[column] + 1,
                               previous[column - 1] + (character != target)))
        if row[-1] <= max_distance:
            matches.append((row[-1], key))
    return tuple(sorted(matches)[:MAX_SUGGESTIONS])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    args = parser.parse_args()
    start = perf_counter()
    tracks = load_tracks(args.archive)
    after_load = perf_counter()
    index = NameIndex(tracks, "title")
    print(f"Catalog: {len(tracks):,} tracks, {len(index.keys):,} distinct title keys")
    print(f"Load: {after_load - start:.3f} s; title index build: {perf_counter() - after_load:.3f} s")
    for query in ("a", "zebra", "zzzzzz-no-match"):
        expected = scan_prefix(index.keys, query)
        if index.prefix(query) != expected:
            raise RuntimeError(f"Search results disagree for {query!r}")
        counts = []
        for search, iterations in (
            (lambda: index.prefix(query), 1000),
            (lambda: scan_prefix(index.keys, query), 30),
        ):
            counts.append(median(repeat(search, number=iterations, repeat=5)) / iterations)
        print(f"{query!r:20} {len(expected):2} results  "
              f"trie {counts[0] * 1e6:9.2f} μs  scan {counts[1] * 1e6:9.2f} μs")

    query = "zzzzzzzzzz"
    distance = 2
    for size in (10_000, len(index.keys)):
        subset = index.keys[:size]
        if size < len(index.keys):
            subset_keys = set(subset)
            sample = {track_id: track for track_id, track in tracks.items()
                      if name_key(track.title) in subset_keys}
            sample_index = NameIndex(sample, "title")
        else:
            sample_index = index
        scan = lambda: scan_fuzzy(subset, query, distance)
        trie = lambda: sample_index.fuzzy(query, distance)
        if trie() != scan():
            raise RuntimeError("Fuzzy result mismatch.")
        trie_ms = median(repeat(trie, number=1, repeat=5)) * 1000
        scan_ms = median(repeat(scan, number=1, repeat=5)) * 1000
        print(f"Fuzzy {size:,} names: trie {trie_ms:.2f} ms; scan {scan_ms:.2f} ms")


if __name__ == "__main__":
    main()
