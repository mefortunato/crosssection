#!/bin/sh
# Download the source files. usage: pipeline/fetch.sh WORK_DIR   (about 900 MB; keep it outside the repository)
set -eu
W="$1"; mkdir -p "$W/raw" "$W/pub"; A="https://www2.census.gov/programs-surveys/acs"
get() { curl -fsS --retry 4 -A "Mozilla/5.0" -o "$2" "$1"; }
get "$A/data/pums/2024/1-Year/csv_pus.zip" "$W/raw/csv_pus.zip"
get "$A/data/pums/2024/1-Year/csv_hus.zip" "$W/raw/csv_hus.zip"
get "$A/tech_docs/pums/estimates/pums_estimates_24.csv" "$W/pub/pums_estimates_24.csv"
for t in b01001 b05002 b07003 b08301 b08302 b08303 b12001 b12505 b14001 b15003 b15011 b21001 b25008 b25033 b27006 c24010; do
  get "$A/summary_file/2024/table-based-SF/data/1YRData/acsdt1y2024-$t.dat" "$W/pub/$t.dat"
done
