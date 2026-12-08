# Cube Rankings Explorer

Speedcubing rankings by country, continent or world, built from the official WCA results export.

https://marijavlajic.github.io/cube-rankings/

## What you can do

- Look at the rankings (single and average) for any event in any country, continent, or the whole world
- See the times for a given rank, e.g. what time corresponds to the 700th position in 2x2 in Germany
- Enter a time or a WCA ID and see where it would rank in a region/country of your choice

## How it works

* `index.html` is the page itself.
* `build.py` converts the official WCA TSV export into json files the html page loads.
* `.github/workflows/update.yml` is a GitHub Action that runs every day. It downloads the latest export, runs `build.py`
  and deploys the result to GitHub Pages. If the export looks wrong (new format, missing data, mismatched ranks),
  it does not update the data files and the old version remains online.
  
## Run it locally

    curl -L https://www.worldcubeassociation.org/export/results/v2/tsv -o export.zip
    mkdir export && unzip export.zip -d export
    python3 build.py export dist
    cp index.html dist/ && cd dist && python3 -m http.server 8000
    # open http://localhost:8000

## Data

This information is based on competition results owned and maintained
by the World Cube Association, published at
https://worldcubeassociation.org/results. The date of the data export is
shown at the bottom of the page.
