"""Streamlit interface for FMA autocomplete, fuzzy search, and track details."""

import os
from pathlib import Path
from zipfile import BadZipFile

import streamlit as st

from catalog import load_tracks
from search import NameIndex


@st.cache_resource
def open_catalog(path, modified_ns):
    """Reuse the read-only indexes until the archive changes."""
    tracks = load_tracks(path)
    return tracks, {
        "Track title": NameIndex(tracks, "title"),
        "Artist": NameIndex(tracks, "artist"),
    }


def show_matches(index, matches):
    """Display matching names and let the user inspect a matching track."""
    for key, distance in matches:
        ids = index.track_ids[key]
        suffix = "" if distance is None else f" · edit distance {distance}"
        st.write(f"**{index.labels[key]}** · {len(ids):,} track(s){suffix}")
        st.caption("Track IDs: " + ", ".join(map(str, ids[:5]))
                   + (" …" if len(ids) > 5 else ""))


def show_track(track):
    """Display the metadata fields supported by the catalog."""
    st.subheader(track.title)
    st.write(f"Artist: {track.artist}")
    st.write(f"Top-level genre: {track.genre}")
    st.caption(f"FMA track ID {track.track_id}")


def main():
    st.set_page_config(page_title="Music Library Search", page_icon="🎵")
    st.title("Music Library Search")
    st.markdown("Explore track metadata from the [Free Music Archive](https://github.com/mdeff/fma#data).")
    path = Path(os.environ.get("FMA_ARCHIVE", "data/fma_metadata.zip"))
    try:
        with st.spinner("Opening the catalog and building search indexes…"):
            tracks, indexes = open_catalog(str(path.resolve()), path.stat().st_mtime_ns)
    except FileNotFoundError:
        st.error("FMA metadata is missing. Run `python fetch_data.py`, then reload.")
        st.stop()
    except (OSError, BadZipFile, ValueError, KeyError) as error:
        st.error(f"Could not open the catalog: {error}")
        st.stop()
    st.caption(f"{len(tracks):,} searchable tracks")

    mode = st.segmented_control(
        "Explore by", ["Autocomplete", "Typo-tolerant search", "Track details"],
        default="Autocomplete", selection_mode="single",
    )
    if mode == "Track details":
        value = st.text_input("FMA track ID", value="2", max_chars=12).strip()
        track = tracks.get(int(value)) if value.isascii() and value.isdecimal() else None
        if track is None:
            st.info("Enter an existing track ID. Search results list IDs you can use here.")
        else:
            show_track(track)
    elif mode in ("Autocomplete", "Typo-tolerant search"):
        index = indexes[st.radio("Search field", list(indexes), horizontal=True)]
        if mode == "Autocomplete":
            query = st.text_input("Name prefix", placeholder="e.g. aaron")
            if query.strip():
                keys = index.prefix(query)
                if keys:
                    show_matches(index, ((key, None) for key in keys))
                else:
                    st.info("No matching names.")
        else:
            query = st.text_input("Name with a possible typo", max_chars=40, placeholder="e.g. awl")
            distance = st.radio("Maximum edits", [1, 2], horizontal=True)
            if query.strip():
                matches = index.fuzzy(query, distance)
                if matches:
                    show_matches(index, ((key, edits) for edits, key in matches))
                else:
                    st.info("No matches. Enter a name 3–40 characters long or try a different spelling.")


if __name__ == "__main__":
    main()
