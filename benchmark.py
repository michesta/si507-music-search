"""Measure catalog scale and compare identical prefix-query results."""

import argparse
from statistics import median
from time import perf_counter
from timeit import repeat

from catalog import load_tracks
from search import NameIndex, scan_prefix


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


if __name__ == "__main__":
    main()
