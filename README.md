# Music Library Search

A Streamlit app for exploring Free Music Archive tracks and artists. Use prefix autocomplete, typo-tolerant search, or track details by FMA ID.

## Run from a fresh clone

Use Python 3.11 or newer. The official metadata ZIP takes about 342 MiB of disk space. The app reads its CSV directly from the ZIP.

```sh
git clone https://github.com/michesta/si507-music-search.git
cd si507-music-search
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python fetch_data.py
python -m pytest -q
python -m streamlit run app.py
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`. If the app does not open automatically, visit the local URL printed by Streamlit.

Try **Artist → Name prefix `aaron`**, then **Typo-tolerant search → Artist → `awl`** with one edit. In **Track details**, enter ID **2** to inspect *Food* by AWOL.

## Verify the catalog and search decision

```sh
python preview.py data/fma_metadata.zip
python benchmark.py data/fma_metadata.zip
python -m pytest -q test_music_library.py::test_prefix_matches_scan
```

The preview counts raw track rows. The app and benchmark skip records with incomplete names. See [SPEC.md](SPEC.md) for exact behavior and benchmark results.

Data: [FMA, Defferrard et al. (ISMIR 2017)](https://github.com/mdeff/fma#data).
