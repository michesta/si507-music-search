# Music Library Search specification

## 1. System claims

Users explore FMA metadata in three Streamlit modes. **Autocomplete** takes a nonblank title or artist prefix and returns up to ten distinct normalized-name matches in Python Unicode lexicographic order. **Typo-tolerant search** takes a title or artist name and a maximum edit distance of 1 or 2. It returns up to ten distinct names, including exact matches, in ascending order of (distance, normalized name). Edits are single-character insertions, deletions, or substitutions, each with cost one. The normalized fuzzy query must contain 3–40 characters. The app displays each name's total number of associated tracks and the first five IDs in ascending order. **Track details** takes an existing positive FMA track ID as decimal digits and displays that track's title, artist, top-level genre and ID. An absent ID produces a message.

A name key is formed by applying Unicode NFKC, case folding, then trimming and collapsing whitespace. Accents and punctuation can remain significant. Display labels use the spelling of the matching track with the lowest track ID. The index preserves all IDs sharing a key. Rankings depend on string order or distance. The app does not infer popularity or group artists by semantic identity.

## 2. Data contract

The sole source is [Free Music Archive by Defferrard et al.](https://github.com/mdeff/fma#data). The fetch script downloads and checks the publisher's SHA-1 for `fma_metadata.zip`. The loader reads the ZIP member `fma_metadata/tracks.csv` as UTF-8 CSV with a two-row column header and a separate track ID header. It reads the row ID, track title, artist name and top-level genre. It trims field whitespace, omits rows with a blank title or artist, and represents blank top-level genres as `Unspecified`. It expects positive integer IDs and rejects duplicates among retained rows. Names sharing a normalized key are indexed together. The tested archive contained 106,574 source rows with IDs, of which 106,573 were retained. No audio or playback service is required.

## 3. Data structure and algorithm decision

The app uses one trie each for title and artist names. Every non-root node stores up to ten lexicographically earliest descendant keys, inserted in sorted order when building the index. Repeated autocomplete queries can follow only the requested prefix and return these keys immediately. The alternative is to prepare the same sorted name keys and scan them for a prefix, stopping after ten hits or at end of input. Both approaches return exactly the same ordered result. For a missing prefix such as `zzzzzz-no-match`, the scan visits all 93,493 distinct title keys. The trie can stop at the first missing character transition. For common prefixes with early matches the scan can stop much sooner.

| Operation | Trie with ID maps | Sorted names with linear scan |
| --- | --- | --- |
| Build | Sort N track IDs and U unique names per field, then traverse S characters once | Same ID and name sorting, without trie construction |
| Autocomplete | O(q + k) expected, with k ≤ 10 | O(Uq + k) worst case, stopping once k reaches ten |
| Fuzzy search | O(Vq + M log M), where V is the number of trie nodes visited and M the number of matches | O(U + Sq + M log M) worst case after checking each name’s length |
| Track ID access | Expected O(1) using the ID dictionary | Same dictionary and bound |

N is the number of retained track records, U the number of distinct normalized keys in one field, S the total characters in those keys, q the normalized query length, and k the number of suggestions displayed. Sorting the IDs takes O(N log N). Sorting U names takes O(U log U) comparisons, each potentially linear in the longest key. Bounds treat dictionary operations as expected O(1) and exclude the common normalization step. Tie-break comparisons during fuzzy sorting can also inspect multiple characters. The trie adds O(S) nodes and up to ten key references per node. Fuzzy traversal computes one Levenshtein row per visited node and prunes a branch when the entire row exceeds the threshold. Its worst case may visit the entire trie.

**Evidence on the full FMA catalog.** Run `python benchmark.py data/fma_metadata.zip` to check result equality and repeat the timing measurements. One local run loaded 106,573 retained tracks and built a 93,493-key title index in 1.520 s after a 6.191 s load. Median per-query timings from five batches are below; exact times vary by machine.

| Title prefix | Returned names | Trie | Scan |
| --- | ---: | ---: | ---: |
| `a` | 10 | 0.33 μs | 93.35 μs |
| `zebra` | 3 | 0.46 μs | 3,375.39 μs |
| `zzzzzz-no-match` | 0 | 0.42 μs | 3,809.90 μs |

The benchmark also runs the same fuzzy query (`zzzzzzzzzz`, at most two edits) against two catalog sizes. The baseline skips names whose length makes a match impossible and calculates edit distance independently for other names. Both implementations returned the same results at each size.

| Distinct title keys | Trie fuzzy search | Length-filtered scan |
| --- | ---: | ---: |
| 10,000 | 3.97 ms | 30.01 ms |
| 93,493 | 18.51 ms | 322.45 ms |

For this query the naive fuzzy scan took over 0.3 seconds at full scale, while the trie reused distance rows across shared prefixes and completed in under 20 ms. These measurements describe that query and catalog; broad queries may need more work.

The test suite independently checks that prefix lookups do not enumerate the full catalog and compares fuzzy results with full-matrix Levenshtein calculations. The timing gain applies after the index is built; a single query may not justify the build cost.

## 4. Falsification line

If autocomplete returns a different ordered list of up to ten normalized keys than scanning the sorted unique names for the same normalized prefix, the search contract is broken.
