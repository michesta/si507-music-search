"""Index normalized names for prefix lookup and typo-tolerant search."""

from dataclasses import dataclass, field
from itertools import islice
from unicodedata import normalize


MAX_SUGGESTIONS = 10


def name_key(text):
    """Apply NFKC, case folding, and whitespace normalization."""
    return " ".join(normalize("NFKC", text).casefold().split())


@dataclass(slots=True)
class _Node:
    """A trie node with the first ten sorted keys below its prefix."""

    children: dict = field(default_factory=dict)
    first_keys: list = field(default_factory=list)
    terminal_key: str | None = None


class NameIndex:
    """Index one attribute. Each nonempty key maps to ascending unique track IDs."""

    def __init__(self, tracks, attribute):
        postings = {}
        self.labels = {}
        for track_id in sorted(tracks):
            label = getattr(tracks[track_id], attribute)
            key = name_key(label)
            if key:
                postings.setdefault(key, []).append(track_id)
                self.labels.setdefault(key, label)
        self.track_ids = {key: tuple(ids) for key, ids in postings.items()}
        self.keys = tuple(sorted(postings))
        self._root = _Node()
        for key in self.keys:
            node = self._root
            for character in key:
                child = node.children.get(character)
                if child is None:
                    child = _Node()
                    node.children[character] = child
                node = child
                if len(node.first_keys) < MAX_SUGGESTIONS:
                    node.first_keys.append(key)
            node.terminal_key = key

    def prefix(self, query):
        """Return at most ten matching keys in lexicographic order."""
        query = name_key(query)
        if not query:
            return ()
        node = self._root
        for character in query:
            node = node.children.get(character)
            if node is None:
                return ()
        return tuple(node.first_keys)

    def fuzzy(self, query, max_distance=1):
        """Return the first ten (distance, key) pairs for distance 1 or 2."""
        query = name_key(query)
        if max_distance not in (1, 2):
            raise ValueError("Edit distance must be 1 or 2.")
        if len(query) < 3 or len(query) > 40:
            return ()
        matches = []
        start_row = list(range(len(query) + 1))
        pending = [(character, child, start_row)
                   for character, child in self._root.children.items()]
        while pending:
            character, node, previous = pending.pop()
            current = [previous[0] + 1]
            for column, target in enumerate(query, start=1):
                current.append(min(
                    current[-1] + 1,
                    previous[column] + 1,
                    previous[column - 1] + (character != target),
                ))
            if min(current) > max_distance:
                continue
            if node.terminal_key is not None and current[-1] <= max_distance:
                matches.append((current[-1], node.terminal_key))
            pending.extend((letter, child, current)
                           for letter, child in node.children.items())
        return tuple(sorted(matches)[:MAX_SUGGESTIONS])


def scan_prefix(sorted_keys, query):
    """Reference scan with the same observable result as trie autocomplete."""
    query = name_key(query)
    if not query:
        return ()
    matches = (key for key in sorted_keys if key.startswith(query))
    return tuple(islice(matches, MAX_SUGGESTIONS))
