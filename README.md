# Cube Rankings Explorer

Rankings by country, continent or world for every current WCA event: ranking lists, "what is rank N?",
and "where would this time / this WCA ID rank in region X?".

This information is based on competition results owned and maintained by the World Cube Association,
published at https://worldcubeassociation.org/results.

## How it works

* `index.html` is the whole page. It loads small data files (`meta.json`, `persons.json`, `r_<event>_<s|a>.json`).
* `build.py` turns the official WCA TSV export into those data files (standard library only).
  It stops with an error if the export format changed, looks incomplete, or if its recomputed ranks
  disagree with the ones in the export, so a bad update never goes live.
* `.github/workflows/update.yml` runs every day: it downloads the newest export, runs `build.py`
  and deploys the result to GitHub Pages. The data files are built fresh each time and are not
  stored in the repository.

## Run it locally

    curl -L https://www.worldcubeassociation.org/export/results/v2/tsv -o export.zip
    mkdir export && unzip export.zip -d export
    python3 build.py export dist
    cp index.html dist/ && cd dist && python3 -m http.server 8000
    # open http://localhost:8000
